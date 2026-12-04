"""Tetris game window with Canvas and after()-driven gravity loop."""

from __future__ import annotations

import tkinter as tk
from tkinter import Button, Canvas, Frame, Label

from content import game_lines
from kinito.colors import (
    RAINBOW_COLOR,
    brightness,
    lighten_hex,
    normalize_hex_color,
)
from kinito.features.games.base import open_game_window
from kinito.features.games.tetris import (
    COLS,
    PIECE_COLORS,
    ROWS,
    active_cells,
    cells_for,
    hard_drop,
    move,
    new_game,
    resolve_piece_colors,
    rotate,
    step,
    tick_delay_ms,
)

CELL_PX = 24
PAD = 2
NEXT_CELL = 18
BG_COLOR = "#1a1a2e"
LIGHT_BG_COLOR = lighten_hex(BG_COLOR, 0.15)
GRID_COLOR = "#16213e"
DEAD_COLOR = "#94a3b8"
GUIDE_COLOR = "#36364f"
DARK_THEME_BRIGHTNESS = 0.25


class TetrisGame:
    """Classic Tetris: arrows/WASD, hard drop on Down/S/Space, persistent highscore."""

    def __init__(self, app):
        self.app = app
        self.piece_colors = self._resolve_piece_colors()
        self.state = new_game(piece_colors=self.piece_colors)
        scores = app.game_scores() if hasattr(app, "game_scores") else None
        self.highscore = scores.tetris_highscore() if scores is not None else 0
        self.window = None
        self.canvas: Canvas | None = None
        self.next_canvas: Canvas | None = None
        self.status_label: Label | None = None
        self._running = False
        self._after_id = None
        self._announced_game_over = False
        settings = getattr(app, "_settings", None)
        self.show_grid = settings.get("tetris_grid_enabled", False) if settings is not None else False
        self._grid_var = None

    def open(self):
        """Open the tetris game window and start gravity."""
        board_w = COLS * CELL_PX + PAD * 2
        board_h = ROWS * CELL_PX + PAD * 2
        next_w = 4 * NEXT_CELL + PAD * 2 + 20
        win_w = board_w + next_w + 50
        win_h = board_h + 120

        self.window = open_game_window(
            self.app,
            "Tetris with Kinito",
            win_w,
            win_h,
            min_width=win_w - 20,
            min_height=win_h - 20,
        )

        main = Frame(self.window)
        main.pack(fill=tk.BOTH, expand=True)

        self.status_label = Label(main, text=self._status_text())
        self.status_label.pack(side=tk.TOP, pady=8)

        body = Frame(main)
        body.pack(fill=tk.BOTH, expand=True, padx=10)

        self.canvas = Canvas(
            body,
            width=board_w,
            height=board_h,
            bg=self.bg_color,
            highlightthickness=0,
        )
        self.canvas.pack(side=tk.LEFT, padx=(0, 10), pady=5)

        side = Frame(body)
        side.pack(side=tk.LEFT, fill=tk.Y, pady=5)
        Label(side, text="Next").pack(anchor=tk.W)
        self.next_canvas = Canvas(
            side,
            width=4 * NEXT_CELL + PAD * 2,
            height=4 * NEXT_CELL + PAD * 2,
            bg=self.bg_color,
            highlightthickness=0,
        )
        self.next_canvas.pack(anchor=tk.W)
        self._grid_var = tk.BooleanVar(master=self.window, value=self.show_grid)
        tk.Checkbutton(
            side, text="Grid lines", variable=self._grid_var,
            command=self._toggle_grid, takefocus=False,
        ).pack(anchor=tk.W, pady=(12, 0))

        Button(main, text="New Game", command=self._reset).pack(side=tk.BOTTOM, pady=(0, 10))

        # Bind only the Toplevel: Tk bindtags would otherwise fire both window and
        # canvas handlers (double rotate → I stays horizontal, T only flips up/down).
        self.window.bind("<KeyPress>", self._on_key)
        self.window.focus_force()

        original_close = getattr(self.window, "_kinito_close", None)

        def on_close():
            self._stop_loop()
            if original_close:
                original_close()

        self.window.protocol("WM_DELETE_WINDOW", on_close)
        self.window._kinito_close = on_close

        self._draw()
        self._start_loop()

    def _resolve_piece_colors(self) -> dict:
        """Return the per-piece palette for the current tetris color theme."""
        theme_getter = getattr(self.app, "tetris_color", None)
        theme = normalize_hex_color(
            theme_getter() if callable(theme_getter) else "rainbow",
            RAINBOW_COLOR,
        )
        # Dark single-color themes need a lighter board so the dark shades stay visible.
        self.bg_color = (
            LIGHT_BG_COLOR
            if theme != RAINBOW_COLOR and brightness(theme) < DARK_THEME_BRIGHTNESS
            else BG_COLOR
        )
        return resolve_piece_colors(theme)

    def _toggle_grid(self):
        self.show_grid = self._grid_var.get()
        settings = getattr(self.app, "_settings", None)
        if settings is not None:
            settings.update(tetris_grid_enabled=self.show_grid)
        self._draw_board()
        self.window.focus_set()

    def _status_text(self) -> str:
        score = self.state["score"]
        level = self.state["level"]
        lines = self.state["lines"]
        if not self.state["alive"]:
            return (
                f"Game over! Score: {score}. Level: {level}. Lines: {lines}. "
                f"Highscore: {self.highscore}. New Game to retry!"
            )
        return (
            f"Score: {score}  |  Level: {level}  |  Lines: {lines}  |  "
            f"Highscore: {self.highscore}"
        )

    def _on_key(self, event):
        if not self.state["alive"]:
            return
        key = event.keysym.lower()
        result = None
        if key in ("left", "a"):
            result = move(self.state, -1)
        elif key in ("right", "d"):
            result = move(self.state, 1)
        elif key in ("up", "w"):
            result = rotate(self.state)
        elif key in ("down", "s", "space"):
            # Instant drop (Down/S/Space); soft_drop remains available to the logic API.
            result = hard_drop(self.state)
        else:
            return

        self._draw()
        if self.status_label:
            self.status_label.config(text=self._status_text())
        if result == "dead":
            self._on_game_over()

    def _start_loop(self):
        self._running = True
        self._schedule_tick()

    def _stop_loop(self):
        self._running = False
        if self._after_id is not None and self.window is not None:
            try:
                self.window.after_cancel(self._after_id)
            except tk.TclError:
                pass
            self._after_id = None

    def _schedule_tick(self):
        if not self._running or self.window is None:
            return
        delay = tick_delay_ms(self.state["level"])
        self._after_id = self.window.after(delay, self._tick)

    def _tick(self):
        self._after_id = None
        if not self._running or self.window is None:
            return
        try:
            if not self.window.winfo_exists():
                self._running = False
                return
        except tk.TclError:
            self._running = False
            return

        if not self.state["alive"]:
            return

        result = step(self.state)
        self._draw()
        if self.status_label:
            self.status_label.config(text=self._status_text())

        if result == "dead":
            self._on_game_over()
            return

        self._schedule_tick()

    def _on_game_over(self):
        """Update highscore once and let Kinito comment."""
        if self._announced_game_over:
            return
        self._announced_game_over = True
        self._stop_loop()
        score = self.state["score"]
        level = self.state["level"]
        lines = self.state["lines"]
        is_new_high = False
        if hasattr(self.app, "game_scores"):
            is_new_high = self.app.game_scores().record_tetris_score(score)
            self.highscore = self.app.game_scores().tetris_highscore()
        elif score > self.highscore:
            self.highscore = score
            is_new_high = True
        if self.status_label:
            self.status_label.config(text=self._status_text())

        if is_new_high and score > 0:
            line = game_lines.pick_game_line(self.app, game_lines.TETRIS_NEW_HIGH_LINES, "win").format(
                score=score,
                highscore=self.highscore,
                level=level,
                lines=lines,
            )
            outcome = "player_win"
        else:
            line = game_lines.pick_game_line(self.app, game_lines.TETRIS_GAME_OVER_LINES, "lose").format(
                score=score,
                highscore=self.highscore,
                level=level,
                lines=lines,
            )
            outcome = "draw"
        if hasattr(self.app, "on_game_outcome"):
            self.app.on_game_outcome(outcome)
        self.app.speak_game_line(line)

    def _reset(self):
        """Start a fresh round; keep the persistent highscore."""
        self._stop_loop()
        self.piece_colors = self._resolve_piece_colors()
        self.state = new_game(piece_colors=self.piece_colors)
        self._announced_game_over = False
        if self.status_label:
            self.status_label.config(text=self._status_text())
        self._draw()
        self._start_loop()
        if self.window is not None:
            self.window.focus_force()

    def _cell_rect(self, x: int, y: int, cell: int = CELL_PX, pad: int = PAD) -> tuple[int, int, int, int]:
        left = pad + x * cell
        top = pad + y * cell
        return left + 1, top + 1, left + cell - 1, top + cell - 1

    def _draw(self):
        self._draw_board()
        self._draw_next()

    def _draw_board(self):
        if self.canvas is None:
            return
        self.canvas.delete("all")
        width = COLS * CELL_PX + PAD * 2
        height = ROWS * CELL_PX + PAD * 2
        bg = getattr(self, "bg_color", BG_COLOR)
        self.canvas.create_rectangle(0, 0, width, height, fill=bg, outline=GRID_COLOR)
        if self.show_grid:
            for x in range(COLS + 1):
                left = PAD + x * CELL_PX
                self.canvas.create_line(left, PAD, left, PAD + ROWS * CELL_PX, fill=GUIDE_COLOR)
            for y in range(ROWS + 1):
                top = PAD + y * CELL_PX
                self.canvas.create_line(PAD, top, PAD + COLS * CELL_PX, top, fill=GUIDE_COLOR)

        alive = self.state["alive"]
        for y, row in enumerate(self.state["board"]):
            for x, color in enumerate(row):
                if color is None:
                    continue
                fill = color if alive else DEAD_COLOR
                self.canvas.create_rectangle(
                    *self._cell_rect(x, y),
                    fill=fill,
                    outline="",
                )

        active = self.state["active"]
        piece_colors = getattr(self, "piece_colors", PIECE_COLORS)
        if active is not None:
            color = piece_colors[active["type"]] if alive else DEAD_COLOR
            for x, y in active_cells(self.state):
                if y < 0:
                    continue
                self.canvas.create_rectangle(
                    *self._cell_rect(x, y),
                    fill=color,
                    outline="",
                )

    def _draw_next(self):
        if self.next_canvas is None:
            return
        self.next_canvas.delete("all")
        size = 4 * NEXT_CELL + PAD * 2
        bg = getattr(self, "bg_color", BG_COLOR)
        self.next_canvas.create_rectangle(0, 0, size, size, fill=bg, outline=GRID_COLOR)
        piece_type = self.state["next_type"]
        color = getattr(self, "piece_colors", PIECE_COLORS)[piece_type]
        cells = cells_for(piece_type, 0, 0, 0)
        xs = [x for x, _y in cells]
        ys = [y for _x, y in cells]
        offset_x = (4 - (max(xs) - min(xs) + 1)) / 2 - min(xs)
        offset_y = (4 - (max(ys) - min(ys) + 1)) / 2 - min(ys)
        dx = offset_x * NEXT_CELL
        dy = offset_y * NEXT_CELL
        for x, y in cells:
            left, top, right, bottom = self._cell_rect(x, y, cell=NEXT_CELL)
            self.next_canvas.create_rectangle(
                left + dx,
                top + dy,
                right + dx,
                bottom + dy,
                fill=color,
                outline="",
            )
