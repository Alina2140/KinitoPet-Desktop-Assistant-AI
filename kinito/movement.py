"""Autonomous movement, drag handling, and idle sprite animations."""

import math
import random
import threading
import time
import tkinter as tk

from PIL import Image, ImageTk

from kinito.assets import (
    bomp_file_path,
    look_direction_from_delta,
    page_turn_file_path,
    snoring_file_path,
    surf_file_path,
    woosh_file_path,
)
from kinito.tk_timers import cancel_after, schedule_after


class MovementMixin:
    """Mouse drag, smooth roaming, and idle sprite cycling."""

    MENU_ACTION_CHANCE = 0.22
    MEMORY_QUESTION_CHANCE = 0.18
    SPONTANEOUS_CHANCE = 0.28
    IDLE_READING_CHANCE = 0.19
    READING_WISDOM_CHANCE = 0.10
    READING_STORY_CHANCE = 0.03
    IDLE_FANCY_CHANCE = 0.02
    IDLE_GLASSES_CHANCE = 0.28
    NORMAL_DEFAULT_LOOK_CHANCE = 0.82
    LOOK_AROUND_COOLDOWN_SECONDS = 10.0
    READING_DURATION_SECONDS = (10, 32)
    READING_PAGE_TURN_CHANCE = 0.06
    READING_PAGE_TURN_VOLUME = 0.3
    READING_PAGE_TURN_SOUND_LEAD_SECONDS = 2.00
    READING_PAGE_TURN_FRAME_SECONDS = 0.2
    READING_SPRITE_SWAP_SECONDS = 2.4
    READING_MOUSE_LOOK_CHANCE = 0.35
    READING_MOUSE_LOOK_COOLDOWN_SECONDS = (9.0, 22.0)
    READING_INTERRUPT_LINE_CHANCE = 0.35
    READING_RELOCATE_CHANCE = 0.3
    READING_RELOCATE_COOLDOWN_SECONDS = 15.0
    READING_RELOCATE_MOODS = ("annoyed", "angry")
    READING_RELOCATE_MIN_DISTANCE_PX = 380.0
    READING_LOOK_UP_FRAME_PERIOD = 4
    KEEP_AWAY_RADIUS_PX = 140
    KEEP_AWAY_CHANCE = 0.25
    KEEP_AWAY_COOLDOWN_SECONDS = 20.0
    KEEP_AWAY_LINE_CHANCE = 0.5
    KEEP_AWAY_MOODS = ("annoyed", "angry")
    KEEP_AWAY_MIN_INTENSITY = 0.5
    IDLE_WAIT_SHORT = (20, 40)
    IDLE_WAIT_NORMAL = (40, 80)
    IDLE_WAIT_LONG = (85, 140)
    SURF_WAVE_AMPLITUDE = 8
    SURF_WAVE_STEP = 0.1
    SURF_WAVE_TILT_MAX = 6.0
    SURF_TILT_PHASE_SCALE = 0.55
    SURF_MAX_TILT = 12.0
    SURF_TILT_QUANTUM = 0.5
    SURF_MOVE_SPEED = 5
    SURF_MOVE_FRAME_DELAY = 0.022
    SURF_STALL_TIMEOUT_SECONDS = 2.0
    MOUSE_LOOK_RADIUS_PX = 230
    MOUSE_FOLLOW_RADIUS_PX = 180
    MOUSE_LOOK_DEADZONE_PX = 40
    MOUSE_LOOK_POLL_MS = 80
    MOUSE_FOLLOW_CHANCE = 0.15
    MOUSE_FOLLOW_OUTSIDE_CHANCE = 0.06
    MOUSE_THINK_SECONDS = (0.6, 1.2)
    MOUSE_FOLLOW_MAX_PX = 110
    MOUSE_FOLLOW_OUTSIDE_MAX_PX = 720
    MOUSE_FOLLOW_COOLDOWN_SECONDS = (35, 70)
    MOUSE_LOOK_STANCE_SECONDS = 1.0
    PET_LOOK_RADIUS_PX = 500
    PET_LOOK_CHANCE = 0.004
    PET_LOOK_SECONDS = (2.0, 4.0)
    PET_LOOK_COOLDOWN_SECONDS = (15.0, 30.0)
    PET_REACT_RADIUS_PX = 170
    PET_REACT_CHANCE = 0.012
    PET_REACT_COOLDOWN_SECONDS = (60.0, 120.0)
    DIZZY_ORBIT_MIN_RADIUS_PX = 55
    DIZZY_ORBIT_MAX_RADIUS_PX = 230
    DIZZY_ORBIT_REVOLUTIONS = 8
    DIZZY_ORBIT_WINDOW_SECONDS = 10.0
    DIZZY_REACT_CHANCE = 0.50
    DIZZY_COOLDOWN_SECONDS = (40, 75)
    DIZZY_SPRITE_SWAP_SECONDS = 0.45
    DIZZY_SPEECH_START_TIMEOUT = 3.0
    SNORING_CHANCE = 0.38
    SNORING_VOLUME = 0.5
    SNORING_COOLDOWN_SECONDS = 5.0
    SLEEP_TALK_CHANCE = 0.08
    SLEEP_TALK_COOLDOWN_SECONDS = 45.0
    NIGHTMARE_CHANCE = 0.3
    SLEEP_TALK_VOLUME_SCALE = 0.35
    SLEEP_PEAK_CHANCE = 0.12
    SLEEP_PEAK_SECONDS = 0.7
    THROW_SAMPLE_WINDOW_MS = 80
    THROW_MIN_SPEED_PX_S = 900
    THROW_MAX_SPEED_PX_S = 4500
    THROW_VELOCITY_SCALE = 1.0
    THROW_GRAVITY = 2800
    THROW_AIR_DRAG = 0.55
    THROW_BOUNCE_DAMPING = 0.38
    THROW_FLOOR_FRICTION = 2.8
    THROW_STOP_SPEED_PX_S = 220
    THROW_MAX_BOUNCES = 3
    THROW_FRAME_MS = 16
    THROW_REACT_CHANCE = 0.85
    THROW_MAX_DT = 0.05
    DRAG_DIR_DEADZONE_PX = 2
    DRAG_SPRITE_IDLE_MS = 90
    DRAG_HOLD_WIGGLE_DELAY_MS = 5000
    DRAG_WIGGLE_FRAME_MS = 240
    HOLD_WIGGLE_REACT_CHANCE = 0.50
    _DRAG_WIGGLE_FRAMES = ("left", "standing", "right", "standing")
    HEAD_ZONE_HEIGHT_FRAC = 0.50
    HEAD_ZONE_PAD_X_PX = 30
    HEAD_ZONE_PAD_TOP_PX = 10
    HEAD_STROKE_MIN_SECONDS = 2.0
    HEAD_STROKE_MOTION_GAP_SECONDS = 0.45
    HEAD_STROKE_MIN_MOVE_PX = 3.0
    HEAD_STROKE_BLUSH_CHANCE = 0.35
    HEAD_STROKE_REACT_CHANCE = 0.35
    HEAD_STROKE_COOLDOWN_SECONDS = (12, 28)
    HEAD_STROKE_BLUSH_FRAME_MS = 500
    HEAD_STROKE_MIN_DURATION_SECONDS = 2.5
    _HEAD_STROKE_BLUSH_FRAMES = (
        "blush_left",
        "blush_down",
        "blush_right",
        "blush_down",
    )

    def setup_mouse_bindings(self):
        """Bind drag/hover to the sprite only so control buttons stay clickable."""
        self.panel.bind("<Button-1>", self.on_mouse_down)
        self.panel.bind("<Motion>", self.on_panel_motion)
        self.panel.bind("<Leave>", self.on_panel_leave)
        self.root.bind("<Configure>", self._on_root_moved)
        self._sync_kinito_screen_position()

    def _sync_kinito_screen_position(self):
        """Keep tracked screen coordinates aligned with the root window."""
        # Never overwrite logical coords mid-drag/throw/surf — Configure fires on
        # every geometry() and winfo_* can disagree across DPI monitor hops.
        if getattr(self, "moving", False) or self._is_position_locked_by_user():
            return
        try:
            x = self.root.winfo_rootx()
            y = self.root.winfo_rooty()
        except tk.TclError:
            return
        self.x, self.y = int(x), int(y)

    def _start_drag_tracking(self):
        """Track drag globally so motion still works over other top-level windows."""
        self.root.bind_all("<B1-Motion>", self.on_mouse_move)
        self.root.bind_all("<ButtonRelease-1>", self.on_mouse_up)

    def _stop_drag_tracking(self):
        """Remove global drag bindings after mouse up."""
        try:
            self.root.unbind_all("<B1-Motion>")
            self.root.unbind_all("<ButtonRelease-1>")
        except tk.TclError:
            pass

    def _follow_speech_bubble_to_kinito(self, kinito_x=None, kinito_y=None):
        """Reposition an open speech bubble to follow Kinito's current location."""
        if not hasattr(self, "_has_active_speech_bubble") or not self._has_active_speech_bubble():
            return
        if kinito_x is None or kinito_y is None:
            kinito_x, kinito_y = getattr(self, "x", 0), getattr(self, "y", 0)
        # While the user is dragging/throwing, use the light placement path
        # (no update_idletasks) so side flips stay responsive.
        if self._is_position_locked_by_user() and hasattr(
            self, "_move_speech_bubble_with_kinito"
        ):
            self._move_speech_bubble_with_kinito(kinito_x, kinito_y)
        elif hasattr(self, "position_speech_bubble"):
            self.position_speech_bubble()

    def _on_root_moved(self, event):
        """Keep speech bubbles aligned whenever Kinito's window moves."""
        if event.widget is not self.root:
            return
        # Drag/throw already follow the bubble explicitly; Configure sync snaps
        # across monitors when Tk and Win32 briefly disagree on coordinates.
        if getattr(self, "moving", False) or self._is_position_locked_by_user():
            return
        prev_x = getattr(self, "x", None)
        prev_y = getattr(self, "y", None)
        self._sync_kinito_screen_position()
        if prev_x == getattr(self, "x", None) and prev_y == getattr(self, "y", None):
            return
        self._follow_speech_bubble_to_kinito(self.x, self.y)

    def _stop_audio_for_drag(self) -> None:
        """Stop ambient background music on drag, but keep sing/poem and user songs."""
        if getattr(self, "_user_music_path", None):
            return
        if getattr(self, "_speech_accompaniment_active", False):
            return
        if hasattr(self, "stop_background_music"):
            self.stop_background_music()

    def _is_position_locked_by_user(self) -> bool:
        """Return True while the user is dragging or a throw is in flight."""
        return bool(
            getattr(self, "is_dragging", False) or getattr(self, "_throwing", False)
        )

    def _trim_drag_samples(self, now: float | None = None) -> None:
        """Drop velocity samples older than the throw sample window."""
        now = time.monotonic() if now is None else now
        window = self.THROW_SAMPLE_WINDOW_MS / 1000.0
        samples = getattr(self, "_drag_samples", None)
        if not samples:
            self._drag_samples = []
            return
        self._drag_samples = [(t, x, y) for t, x, y in samples if now - t <= window]

    def _record_drag_sample(self, x: float, y: float) -> None:
        """Append a drag position sample used for release-velocity."""
        now = time.monotonic()
        samples = getattr(self, "_drag_samples", None)
        if samples is None:
            self._drag_samples = []
            samples = self._drag_samples
        samples.append((now, float(x), float(y)))
        self._trim_drag_samples(now)

    @staticmethod
    def _velocity_from_samples(samples, max_speed: float, scale: float):
        """Return (vx, vy, speed) from first/last samples in the release window."""
        if len(samples) < 2:
            return 0.0, 0.0, 0.0
        t0, x0, y0 = samples[0]
        t1, x1, y1 = samples[-1]
        dt = t1 - t0
        if dt <= 1e-6:
            return 0.0, 0.0, 0.0
        vx = ((x1 - x0) / dt) * scale
        vy = ((y1 - y0) / dt) * scale
        speed = math.hypot(vx, vy)
        if speed > max_speed > 0:
            factor = max_speed / speed
            vx *= factor
            vy *= factor
            speed = max_speed
        return vx, vy, speed

    def _compute_throw_velocity(self):
        """Compute release velocity from the freshest drag samples only."""
        self._trim_drag_samples()
        return self._velocity_from_samples(
            getattr(self, "_drag_samples", []) or [],
            self.THROW_MAX_SPEED_PX_S,
            self.THROW_VELOCITY_SCALE,
        )

    def on_mouse_down(self, event):
        """Begin dragging, stop roam sounds, and play the bomp click sound."""
        if hasattr(self, "note_user_attention"):
            self.note_user_attention(interrupt=True)
        if getattr(self, "_throwing", False):
            self._cancel_throw()
        self._drag_moved = False
        self._drag_samples = []
        self._drag_hold_reacted = False
        self._exit_head_stroke_mode(restore_sprite=False)
        self._surf_move_token = None
        self.moving = False
        self._stop_audio_for_drag()
        if not self._should_skip_drag_sounds():
            self.play_sfx(bomp_file_path)
        # Sync position BEFORE locking drag — _sync skips while is_dragging.
        # Skip update_idletasks(): on a busy UI thread it can freeze the grab.
        try:
            self.x = int(self.root.winfo_rootx())
            self.y = int(self.root.winfo_rooty())
        except (tk.TclError, TypeError, ValueError):
            pass
        self.is_dragging = True
        root_x = int(getattr(self, "x", 0) or 0)
        root_y = int(getattr(self, "y", 0) or 0)
        cursor_x = int(event.x_root)
        cursor_y = int(event.y_root)
        self.mouse_click_offset_x = root_x - cursor_x
        self.mouse_click_offset_y = root_y - cursor_y
        self._drag_last_cursor = (cursor_x, cursor_y)
        self._record_drag_sample(root_x, root_y)
        self._stop_drag_wiggle()
        if self._drag_sprites_allowed():
            self._set_drag_sprite("standing")
            self._schedule_drag_wiggle_start()
        self._start_drag_tracking()
        if hasattr(self, "_capture_speech_bubble_drag_offset"):
            self._capture_speech_bubble_drag_offset()
        if hasattr(self, "_keep_assistant_on_top"):
            self._keep_assistant_on_top()

    def on_mouse_move(self, event):
        """Move the window while dragging and keep speech/love bubbles aligned."""
        if not self.is_dragging:
            return
        try:
            self._drag_moved = True
            # Prefer live pointer coords — B1-Motion can lag behind a fast cursor.
            try:
                cursor_x = int(self.root.winfo_pointerx())
                cursor_y = int(self.root.winfo_pointery())
            except (tk.TclError, TypeError, ValueError):
                cursor_x = int(event.x_root)
                cursor_y = int(event.y_root)
            prev_x = int(getattr(self, "x", 0) or 0)
            offset_x = int(getattr(self, "mouse_click_offset_x", 0) or 0)
            offset_y = int(getattr(self, "mouse_click_offset_y", 0) or 0)
            # Absolute sticky grab — follow the cursor even across large jumps.
            # (A distance-based "teleport re-anchor" caused drift on fast drags.)
            new_x = cursor_x + offset_x
            new_y = cursor_y + offset_y
            self._drag_last_cursor = (cursor_x, cursor_y)
            self.x, self.y = new_x, new_y
            try:
                self.root.geometry(f"+{new_x}+{new_y}")
            except tk.TclError:
                return
            self._record_drag_sample(new_x, new_y)
            self._update_drag_sprite_from_dx(new_x - prev_x)
            self._follow_speech_bubble_to_kinito(new_x, new_y)
        except Exception:
            # Never leave global B1 bindings stuck if a drag tick blows up.
            self.is_dragging = False
            self._drag_moved = False
            self._stop_drag_tracking()
            self._clear_drag_sprite_state()
            raise

    def on_panel_motion(self, event):
        """Track hover strokes over Kinito's head (no click required)."""
        if getattr(self, "is_dragging", False):
            return
        self._accumulate_head_stroke(event.x_root, event.y_root)

    def on_panel_leave(self, _event=None):
        """Stop head-pet tracking when the cursor leaves the padded head zone."""
        if getattr(self, "is_dragging", False):
            return
        # Keep blushing while the reaction line is still being spoken.
        if getattr(self, "_head_stroke_mode", False) and getattr(self, "talking", False):
            return
        # Leaving the sprite panel is fine if the cursor is still in the padded zone.
        cursor = self._cursor_screen_pos()
        if cursor is not None and self._pointer_in_head_zone(cursor[0], cursor[1]):
            return
        self._exit_head_stroke_mode(restore_sprite=True)

    def on_mouse_up(self, event):
        """End dragging: place with bomp, or throw when release speed is high."""
        if not self.is_dragging:
            return
        drag_moved = self._drag_moved
        vx = vy = speed = 0.0
        try:
            vx, vy, speed = self._compute_throw_velocity()
        finally:
            # Always drop global bindings — a half-finished up must not leave
            # B1-Motion/Release hooked forever (feels like a dead drag).
            self.is_dragging = False
            self._drag_moved = False
            self._stop_drag_tracking()
            self._clear_drag_sprite_state()
        if not getattr(self, "paused", False) and hasattr(self, "tk_img_normal"):
            self.change_sprite(self.tk_img_normal)

        if (
            drag_moved
            and not getattr(self, "paused", False)
            and speed >= self.THROW_MIN_SPEED_PX_S
        ):
            self._start_throw(vx, vy)
            return

        if drag_moved and not self._should_skip_drag_sounds():
            self.play_sfx(bomp_file_path)
        self._bubble_kinito_offset_x = None
        self._bubble_kinito_offset_y = None
        self._drag_samples = []
        self._follow_speech_bubble_to_kinito()
        if hasattr(self, "_ensure_consistent_window_scale"):
            self.root.after(0, self._ensure_consistent_window_scale)
        if hasattr(self, "ensure_on_screen"):
            self.root.after(0, self.ensure_on_screen)
        if hasattr(self, "_keep_assistant_on_top"):
            self.root.after(0, self._keep_assistant_on_top)

    def _apply_panel_sprite(self, sprite) -> None:
        """Set the panel image even while dragging (change_sprite is blocked then)."""
        if sprite is None:
            return
        try:
            if self.panel.winfo_exists():
                self.panel.config(image=sprite)
        except tk.TclError:
            pass

    def _drag_sprites_allowed(self) -> bool:
        """Return False while asleep so dragging keeps the sleep pose."""
        return not getattr(self, "paused", False)

    def _drag_sprite_for_state(self, state: str):
        """Return the PhotoImage for a drag visual state."""
        if state == "left":
            return getattr(self, "tk_img_drag_left", None)
        if state == "right":
            return getattr(self, "tk_img_drag_right", None)
        if state == "blush_left":
            sprite = getattr(self, "tk_img_blush_left", None)
            return sprite or getattr(self, "tk_img_normal", None)
        if state == "blush_right":
            sprite = getattr(self, "tk_img_blush_right", None)
            return sprite or getattr(self, "tk_img_normal", None)
        if state == "blush_down":
            sprite = getattr(self, "tk_img_blush_down", None)
            return sprite or getattr(self, "tk_img_normal", None)
        return getattr(self, "tk_img_normal", None)

    def _set_drag_sprite(self, state: str) -> None:
        """Show left/right drag or standing sprite while the mouse button is held."""
        if not self._drag_sprites_allowed():
            return
        if getattr(self, "_drag_sprite_state", None) == state:
            return
        sprite = self._drag_sprite_for_state(state)
        if sprite is None:
            return
        self._apply_panel_sprite(sprite)
        self._drag_sprite_state = state

    def _schedule_drag_idle_sprite(self) -> None:
        """After motion stops, fall back to standing, then maybe wiggle."""
        if not self._drag_sprites_allowed():
            return
        schedule_after(
            self.root,
            self,
            "_drag_idle_timer",
            self.DRAG_SPRITE_IDLE_MS,
            self._on_drag_sprite_idle,
        )

    def _on_drag_sprite_idle(self) -> None:
        """Revert to standing when still, then start the hold wiggle soon."""
        if not getattr(self, "is_dragging", False) or not self._drag_sprites_allowed():
            return
        self._stop_drag_wiggle()
        self._set_drag_sprite("standing")
        self._schedule_drag_wiggle_start()

    def _schedule_drag_wiggle_start(self) -> None:
        """Begin wiggling after the user has held still long enough."""
        if not self._drag_sprites_allowed():
            return
        schedule_after(
            self.root,
            self,
            "_drag_wiggle_timer",
            self.DRAG_HOLD_WIGGLE_DELAY_MS,
            self._start_drag_wiggle,
        )

    def _stop_drag_wiggle(self) -> None:
        """Cancel an in-progress or pending hold wiggle."""
        cancel_after(self.root, self, "_drag_wiggle_timer")
        self._drag_wiggle_index = 0

    def _start_drag_wiggle(self) -> None:
        """Start cycling left → standing → right → standing while still held."""
        if not getattr(self, "is_dragging", False) or not self._drag_sprites_allowed():
            return
        self._drag_wiggle_index = 0
        self._maybe_speak_hold_reaction()
        self._drag_wiggle_tick()

    def _drag_wiggle_tick(self) -> None:
        """Advance one frame of the hold wiggle loop."""
        if not getattr(self, "is_dragging", False) or not self._drag_sprites_allowed():
            return
        frames = self._DRAG_WIGGLE_FRAMES
        index = int(getattr(self, "_drag_wiggle_index", 0)) % len(frames)
        self._set_drag_sprite(frames[index])
        self._drag_wiggle_index = index + 1
        schedule_after(
            self.root,
            self,
            "_drag_wiggle_timer",
            self.DRAG_WIGGLE_FRAME_MS,
            self._drag_wiggle_tick,
        )

    def _clear_drag_sprite_state(self) -> None:
        """Cancel idle/wiggle timers and forget the current drag visual state."""
        cancel_after(self.root, self, "_drag_idle_timer")
        self._stop_drag_wiggle()
        self._drag_sprite_state = None

    def _pointer_in_head_zone(self, x_root: float, y_root: float) -> bool:
        """Return True when the cursor is over/near Kinito's head (with padding)."""
        try:
            px = int(self.panel.winfo_rootx())
            py = int(self.panel.winfo_rooty())
            pw = max(int(self.panel.winfo_width()), 1)
            ph = max(int(self.panel.winfo_height()), 1)
        except tk.TclError:
            return False
        pad_x = float(self.HEAD_ZONE_PAD_X_PX)
        pad_top = float(self.HEAD_ZONE_PAD_TOP_PX)
        left = px - pad_x
        right = px + pw + pad_x
        top = py - pad_top
        bottom = py + ph * self.HEAD_ZONE_HEIGHT_FRAC
        return left <= float(x_root) <= right and top <= float(y_root) <= bottom

    def _can_head_stroke(self) -> bool:
        """Return True when hover head-pets may change the sprite."""
        if not getattr(self, "_running", True):
            return False
        if getattr(self, "paused", False) or self._is_position_locked_by_user():
            return False
        # Already blushing: keep going through our own reaction speech.
        if getattr(self, "_head_stroke_mode", False):
            return True
        if not getattr(self, "_startup_complete", False):
            return False
        if getattr(self, "moving", False):
            return False
        if getattr(self, "talking", False):
            return False
        if getattr(self, "_fancy_mode", False):
            return False
        if getattr(self, "_dizzy_mode", False):
            return False
        if getattr(self, "_reading_idle_active", False):
            return False
        if getattr(self, "_hug_mode", False):
            return False
        if getattr(self, "_preserve_sprite", False):
            return False
        if getattr(self, "_ai_generating", False):
            return False
        if getattr(self, "_is_game_active", lambda: False)():
            return False
        return not getattr(self, "_chat_mode", False)

    def _stop_head_stroke_blush_loop(self) -> None:
        """Cancel the head-pet blush animation loop."""
        cancel_after(self.root, self, "_head_stroke_blush_timer")
        self._head_stroke_blush_index = 0

    def _begin_head_stroke_cooldown(self) -> None:
        """Delay the next blush reaction so petting stays occasional."""
        low, high = self.HEAD_STROKE_COOLDOWN_SECONDS
        self._head_stroke_ready_at = time.monotonic() + random.uniform(low, high)

    def _exit_head_stroke_mode(self, *, restore_sprite: bool = False) -> None:
        """Leave head-pet mode and stop blush cycling."""
        was_active = getattr(self, "_head_stroke_mode", False)
        self._head_stroke_mode = False
        self._head_stroke_active_seconds = 0.0
        self._head_stroke_last_t = None
        self._head_stroke_last_pointer = None
        self._head_stroke_started_at = 0.0
        self._stop_head_stroke_blush_loop()
        if was_active:
            self._drag_sprite_state = None
            self._begin_head_stroke_cooldown()
            if restore_sprite and not getattr(self, "is_dragging", False):
                normal = getattr(self, "tk_img_normal", None)
                if normal is not None:
                    self.change_sprite(normal)

    def _set_blush_sprite(self, state: str) -> None:
        """Show a blush frame while head-pet mode owns the sprite."""
        if getattr(self, "_drag_sprite_state", None) == state:
            return
        sprite = self._drag_sprite_for_state(state)
        if sprite is None:
            return
        self._apply_panel_sprite(sprite)
        self._drag_sprite_state = state

    def _reset_head_stroke_tracking(self) -> None:
        """Clear in-progress stroke timing (cursor left the head)."""
        self._head_stroke_active_seconds = 0.0
        self._head_stroke_last_t = None
        self._head_stroke_last_pointer = None

    def _pointer_still_in_head_zone(self) -> bool:
        """Return True when the current cursor is still over Kinito's head."""
        cursor = self._cursor_screen_pos()
        if cursor is None:
            return False
        return self._pointer_in_head_zone(cursor[0], cursor[1])

    def _accumulate_head_stroke(self, x_root: float, y_root: float) -> bool:
        """Track hover rubbing over the head; return True while blush mode is active."""
        if not self._can_head_stroke():
            if getattr(self, "_head_stroke_mode", False):
                self._exit_head_stroke_mode(restore_sprite=True)
            return False

        if not self._pointer_in_head_zone(x_root, y_root):
            if getattr(self, "_head_stroke_mode", False):
                # Keep blushing while the reaction line is still being spoken.
                if getattr(self, "talking", False):
                    return True
                self._exit_head_stroke_mode(restore_sprite=True)
            else:
                self._reset_head_stroke_tracking()
            return False

        now = time.monotonic()
        px, py = float(x_root), float(y_root)
        last = getattr(self, "_head_stroke_last_pointer", None)
        moved_px = (
            0.0
            if last is None
            else math.hypot(px - float(last[0]), py - float(last[1]))
        )
        last_t = getattr(self, "_head_stroke_last_t", None)
        if last_t is not None:
            dt = now - float(last_t)
            # Ignore long pauses so resting the cursor does not count as stroking.
            if dt > self.HEAD_STROKE_MOTION_GAP_SECONDS:
                self._head_stroke_active_seconds = 0.0
            elif moved_px >= self.HEAD_STROKE_MIN_MOVE_PX and dt > 0.0:
                self._head_stroke_active_seconds = float(
                    getattr(self, "_head_stroke_active_seconds", 0.0)
                ) + dt
        self._head_stroke_last_t = now
        self._head_stroke_last_pointer = (px, py)

        if getattr(self, "_head_stroke_mode", False):
            return True

        if now < float(getattr(self, "_head_stroke_ready_at", 0.0)):
            return False

        if self._head_stroke_active_seconds >= self.HEAD_STROKE_MIN_SECONDS:
            # One roll per completed stroke attempt; miss still starts cooldown.
            self._head_stroke_active_seconds = 0.0
            self._head_stroke_last_t = None
            if random.random() >= self.HEAD_STROKE_BLUSH_CHANCE:
                self._begin_head_stroke_cooldown()
                return False
            self._head_stroke_mode = True
            self._head_stroke_started_at = now
            self._mouse_look_active = False
            self._drag_sprite_state = None
            self._start_head_stroke_blush_loop()
            self._maybe_speak_head_stroke_reaction()
            return True
        return False

    def _start_head_stroke_blush_loop(self) -> None:
        """Cycle blush left → down → right → down while being petted."""
        if not getattr(self, "_head_stroke_mode", False):
            return
        self._head_stroke_blush_index = 0
        self._head_stroke_blush_tick()

    def _head_stroke_blush_tick(self) -> None:
        """Advance one frame of the head-pet blush loop."""
        if not getattr(self, "_head_stroke_mode", False):
            return
        if not self._can_head_stroke():
            self._exit_head_stroke_mode(restore_sprite=True)
            return
        # After the minimum blush window (and any reaction speech), stop if gone.
        started = float(getattr(self, "_head_stroke_started_at", 0.0) or 0.0)
        elapsed = time.monotonic() - started if started else 0.0
        if (
            elapsed >= self.HEAD_STROKE_MIN_DURATION_SECONDS
            and not getattr(self, "talking", False)
            and not self._pointer_still_in_head_zone()
        ):
            self._exit_head_stroke_mode(restore_sprite=True)
            return
        frames = self._HEAD_STROKE_BLUSH_FRAMES
        index = int(getattr(self, "_head_stroke_blush_index", 0)) % len(frames)
        self._set_blush_sprite(frames[index])
        self._head_stroke_blush_index = index + 1
        schedule_after(
            self.root,
            self,
            "_head_stroke_blush_timer",
            self.HEAD_STROKE_BLUSH_FRAME_MS,
            self._head_stroke_blush_tick,
        )

    def _maybe_speak_head_stroke_reaction(self) -> None:
        """Sometimes react verbally when the user pets Kinito's head."""
        if getattr(self, "_focus_mode", False):
            return
        if not getattr(self, "_startup_complete", True):
            return
        if hasattr(self, "_is_busy_with_speech") and self._is_busy_with_speech():
            return
        if not hasattr(self, "speak"):
            return
        if random.random() >= self.HEAD_STROKE_REACT_CHANCE:
            return
        from content.head_stroke_lines import pick_head_stroke_line

        # Keep blush sprites instead of the default talk cycle.
        self.speak(pick_head_stroke_line(*self._mood_pick()), preserve_sprite=True, skip_ai=True)

    def _update_drag_sprite_from_dx(self, dx: float) -> None:
        """Pick left/right drag sprites from horizontal motion; idle → standing."""
        if not self._drag_sprites_allowed():
            return
        if abs(dx) < self.DRAG_DIR_DEADZONE_PX:
            self._schedule_drag_idle_sprite()
            return
        self._stop_drag_wiggle()
        self._set_drag_sprite("left" if dx < 0 else "right")
        self._schedule_drag_idle_sprite()

    def _mood_pick(self):
        """Return (mood, intensity) for mood-aware line pickers."""
        mood = self.get_mood() if hasattr(self, "get_mood") else None
        intensity = self.get_mood_intensity() if hasattr(self, "get_mood_intensity") else 0.0
        return mood, intensity

    def _maybe_speak_hold_reaction(self) -> None:
        """Sometimes ask the user to let go while wiggling in place."""
        if getattr(self, "_drag_hold_reacted", False):
            return
        if random.random() >= self.HOLD_WIGGLE_REACT_CHANCE:
            self._drag_hold_reacted = True
            return
        if getattr(self, "_focus_mode", False):
            return
        if not getattr(self, "_startup_complete", True):
            return
        if hasattr(self, "_is_busy_with_speech") and self._is_busy_with_speech():
            return
        if not hasattr(self, "speak"):
            return
        from content.hold_lines import pick_hold_line

        self._drag_hold_reacted = True
        self.speak(pick_hold_line(*self._mood_pick()))

    def _maybe_speak_throw_reaction(self) -> None:
        """Sometimes comment on being thrown (happy through annoyed)."""
        if random.random() >= self.THROW_REACT_CHANCE:
            return
        if getattr(self, "_focus_mode", False):
            return
        if not getattr(self, "_startup_complete", True):
            return
        if hasattr(self, "_is_busy_with_speech") and self._is_busy_with_speech():
            return
        if not hasattr(self, "speak"):
            return
        from content.throw_lines import pick_throw_line

        self.speak(pick_throw_line(*self._mood_pick()))

    def _maybe_speak_dizzy_reaction(self) -> None:
        """Sometimes complain about getting dizzy from cursor orbits."""
        low, high = self.DIZZY_COOLDOWN_SECONDS
        self._dizzy_ready_at = time.monotonic() + random.uniform(low, high)
        if random.random() >= self.DIZZY_REACT_CHANCE:
            return
        if getattr(self, "_focus_mode", False):
            return
        if not getattr(self, "_startup_complete", True):
            return
        if getattr(self, "_dizzy_mode", False):
            return
        if hasattr(self, "_is_busy_with_speech") and self._is_busy_with_speech():
            return
        if not hasattr(self, "speak"):
            return
        threading.Thread(target=self._run_dizzy_reaction, daemon=True).start()

    def _stop_dizzy_reaction(self, *, restore_sprite: bool = True) -> None:
        """Abort dizzy animation so other modes are not stuck spinning."""
        if not getattr(self, "_dizzy_mode", False):
            return
        self._dizzy_mode = False
        if restore_sprite:
            self._restore_sprite_after_dizzy()

    def _restore_sprite_after_dizzy(self) -> None:
        """Return to a normal standing sprite unless another pose owns the display."""
        if getattr(self, "talking", False) or getattr(self, "_hug_mode", False):
            return
        if getattr(self, "_fancy_mode", False):
            return
        if getattr(self, "_preserve_sprite", False) or getattr(self, "paused", False):
            return
        if getattr(self, "is_dragging", False):
            return
        normal = getattr(self, "tk_img_normal", None)
        if normal is not None:
            self.change_sprite(normal)

    def _run_dizzy_reaction(self) -> None:
        """Cycle dizzy sprites while complaining about being orbited."""
        from content.dizzy_lines import pick_dizzy_line

        dizzy_sprites = getattr(self, "_dizzy_sprites", ())
        if not dizzy_sprites:
            dizzy = getattr(self, "tk_img_dizzy", None)
            dizzy_sprites = (dizzy,) if dizzy is not None else ()

        self._dizzy_mode = True
        self._dizzy_frame = 0
        frame = 0
        waited = 0.0
        speech_started = False
        if dizzy_sprites:
            self.change_sprite(dizzy_sprites[0])
        self.speak(pick_dizzy_line(*self._mood_pick()), skip_ai=True)

        try:
            while self._running and not self.paused and getattr(self, "_dizzy_mode", False):
                time.sleep(self.DIZZY_SPRITE_SWAP_SECONDS)
                waited += self.DIZZY_SPRITE_SWAP_SECONDS
                if not getattr(self, "_dizzy_mode", False):
                    break
                if dizzy_sprites:
                    frame += 1
                    self.change_sprite(dizzy_sprites[frame % len(dizzy_sprites)])
                    self._dizzy_frame = frame
                if self.talking:
                    speech_started = True
                elif speech_started or waited >= self.DIZZY_SPEECH_START_TIMEOUT:
                    break
        finally:
            self._dizzy_mode = False
            self._restore_sprite_after_dizzy()

    def _reset_dizzy_orbit(self) -> None:
        """Clear orbit-tracking state used for dizzy reactions."""
        self._dizzy_orbit_angle = None
        self._dizzy_orbit_accum = 0.0
        self._dizzy_orbit_started_at = 0.0

    def _track_dizzy_orbit(self, dx: float, dy: float, distance: float) -> None:
        """Accumulate cursor revolutions around Kinito; maybe speak when dizzy."""
        now = time.monotonic()
        if now < float(getattr(self, "_dizzy_ready_at", 0.0)):
            return
        min_r = float(self.DIZZY_ORBIT_MIN_RADIUS_PX)
        max_r = float(self.DIZZY_ORBIT_MAX_RADIUS_PX)
        if distance < min_r or distance > max_r:
            self._reset_dizzy_orbit()
            return

        angle = math.atan2(dy, dx)
        prev = getattr(self, "_dizzy_orbit_angle", None)
        if prev is None:
            self._dizzy_orbit_angle = angle
            self._dizzy_orbit_accum = 0.0
            self._dizzy_orbit_started_at = now
            return

        delta = angle - float(prev)
        if delta > math.pi:
            delta -= 2.0 * math.pi
        elif delta < -math.pi:
            delta += 2.0 * math.pi

        started = float(getattr(self, "_dizzy_orbit_started_at", 0.0) or now)
        if now - started > float(self.DIZZY_ORBIT_WINDOW_SECONDS):
            self._dizzy_orbit_angle = angle
            self._dizzy_orbit_accum = 0.0
            self._dizzy_orbit_started_at = now
            return

        self._dizzy_orbit_angle = angle
        self._dizzy_orbit_accum = float(getattr(self, "_dizzy_orbit_accum", 0.0)) + delta
        threshold = 2.0 * math.pi * float(self.DIZZY_ORBIT_REVOLUTIONS)
        if abs(self._dizzy_orbit_accum) < threshold:
            return

        self._reset_dizzy_orbit()
        self._maybe_speak_dizzy_reaction()

    def _start_throw(self, vx: float, vy: float) -> None:
        """Begin ballistic flight from the given release velocity."""
        if getattr(self, "paused", False):
            return
        self._throwing = True
        self.moving = True
        self._throw_vx = float(vx)
        self._throw_vy = float(vy)
        self._throw_bounce_count = 0
        self._throw_last_t = time.monotonic()
        self._drag_samples = []
        if not self._should_skip_drag_sounds():
            self.play_sfx(woosh_file_path)
        if hasattr(self, "on_throw"):
            self.on_throw()
        self._maybe_speak_throw_reaction()
        if hasattr(self, "_keep_assistant_on_top"):
            self.root.after(0, self._keep_assistant_on_top)
        schedule_after(
            self.root,
            self,
            "_throw_after_id",
            self.THROW_FRAME_MS,
            self._throw_tick,
        )

    def _throw_should_stop(self, speed: float, y: float, max_y: float) -> bool:
        """Return True when throw momentum is spent."""
        if getattr(self, "_throw_bounce_count", 0) >= self.THROW_MAX_BOUNCES:
            return True
        near_bottom = y >= max_y - 2
        if near_bottom and speed < self.THROW_STOP_SPEED_PX_S:
            return True
        # Only kill mid-air motion when it is essentially dead.
        return speed < 40.0

    def _throw_tick(self) -> None:
        """Advance one frame of throw physics on the Tk thread."""
        self._throw_after_id = None
        if not getattr(self, "_throwing", False):
            return
        if (
            not getattr(self, "_running", True)
            or getattr(self, "paused", False)
            or getattr(self, "is_dragging", False)
        ):
            self._cancel_throw()
            return

        now = time.monotonic()
        dt = min(max(now - getattr(self, "_throw_last_t", now), 0.0), self.THROW_MAX_DT)
        self._throw_last_t = now

        vx = float(getattr(self, "_throw_vx", 0.0))
        vy = float(getattr(self, "_throw_vy", 0.0))
        vy += self.THROW_GRAVITY * dt
        drag = max(0.0, 1.0 - self.THROW_AIR_DRAG * dt)
        vx *= drag
        vy *= drag

        x = float(getattr(self, "x", 0)) + vx * dt
        y = float(getattr(self, "y", 0)) + vy * dt

        # Stay on the union of real monitors: cross freely between screens, but
        # bounce out of virtual-desktop voids (gaps above/below shorter displays).
        bounced = False
        hit_floor = False
        if hasattr(self, "clamp_position"):
            clamped_x, clamped_y = self.clamp_position(x, y)
            if abs(clamped_x - x) > 0.5:
                x = float(clamped_x)
                vx = -vx * self.THROW_BOUNCE_DAMPING
                bounced = True
            if abs(clamped_y - y) > 0.5:
                # Pulled upward ⇒ hit a floor/void below; pulled downward ⇒ ceiling.
                if clamped_y < y:
                    hit_floor = True
                y = float(clamped_y)
                vy = -vy * self.THROW_BOUNCE_DAMPING
                if hit_floor:
                    vx *= max(0.0, 1.0 - self.THROW_FLOOR_FRICTION * dt)
                bounced = True
        else:
            min_x, min_y, max_x, max_y = self.get_screen_bounds()
            if x < min_x:
                x = float(min_x)
                vx = -vx * self.THROW_BOUNCE_DAMPING
                bounced = True
            elif x > max_x:
                x = float(max_x)
                vx = -vx * self.THROW_BOUNCE_DAMPING
                bounced = True
            if y < min_y:
                y = float(min_y)
                vy = -vy * self.THROW_BOUNCE_DAMPING
                bounced = True
            elif y > max_y:
                y = float(max_y)
                vy = -vy * self.THROW_BOUNCE_DAMPING
                vx *= max(0.0, 1.0 - self.THROW_FLOOR_FRICTION * dt)
                bounced = True
                hit_floor = True

        if bounced:
            self._throw_bounce_count = getattr(self, "_throw_bounce_count", 0) + 1

        # Floor friction against the monitor currently under Kinito.
        if hasattr(self, "get_current_monitor_bounds"):
            _min_x, _min_y, _max_x, max_y = self.get_current_monitor_bounds(x=x, y=y)
        else:
            _min_x, _min_y, _max_x, max_y = self.get_screen_bounds()
        if hit_floor or y >= max_y - 2:
            vx *= max(0.0, 1.0 - self.THROW_FLOOR_FRICTION * dt)

        self._throw_vx = vx
        self._throw_vy = vy
        self.x, self.y = x, y
        try:
            self.root.geometry(f"+{int(x)}+{int(y)}")
        except tk.TclError:
            self._cancel_throw()
            return
        self._follow_speech_bubble_to_kinito(x, y)
        if hasattr(self, "_schedule_raise_screen_effect_overlays"):
            self._schedule_raise_screen_effect_overlays()

        speed = math.hypot(vx, vy)
        if bounced and speed < self.THROW_STOP_SPEED_PX_S:
            self._finish_throw()
            return
        if self._throw_should_stop(speed, y, max_y):
            self._finish_throw()
            return

        schedule_after(
            self.root,
            self,
            "_throw_after_id",
            self.THROW_FRAME_MS,
            self._throw_tick,
        )

    def _finish_throw(self, *, play_sound: bool = True) -> None:
        """End a throw after landing and optionally play the drop bomp."""
        cancel_after(self.root, self, "_throw_after_id")
        was_throwing = getattr(self, "_throwing", False)
        self._throwing = False
        self.moving = False
        self._throw_vx = 0.0
        self._throw_vy = 0.0
        self._throw_bounce_count = 0
        self._bubble_kinito_offset_x = None
        self._bubble_kinito_offset_y = None
        if hasattr(self, "clamp_position"):
            self.x, self.y = self.clamp_position(self.x, self.y)
        try:
            self.root.geometry(f"+{int(self.x)}+{int(self.y)}")
        except tk.TclError:
            pass
        if play_sound and was_throwing and not self._should_skip_drag_sounds():
            self.play_sfx(bomp_file_path)
        self._follow_speech_bubble_to_kinito()
        if hasattr(self, "ensure_on_screen"):
            self.root.after(0, self.ensure_on_screen)
        if hasattr(self, "_keep_assistant_on_top"):
            self.root.after(0, self._keep_assistant_on_top)

    def _cancel_throw(self) -> None:
        """Abort an in-flight throw without a landing sound."""
        if not getattr(self, "_throwing", False) and getattr(self, "_throw_after_id", None) is None:
            return
        self._finish_throw(play_sound=False)

    def _run_on_ui(self, callback) -> None:
        """Run *callback* on the Tk main thread (safe from worker threads)."""
        if threading.current_thread() is threading.main_thread():
            try:
                callback()
            except tk.TclError:
                pass
            return

        def _invoke():
            try:
                callback()
            except tk.TclError:
                pass

        try:
            self.root.after(0, _invoke)
        except tk.TclError:
            pass

    def change_sprite(self, new_sprite):
        """Swap the visible sprite unless an awake drag owns the pose."""
        # While asleep, keep cycling sleep sprites even if the user is dragging.
        if self.is_dragging and self._drag_sprites_allowed():
            return

        def _apply():
            if self.is_dragging and self._drag_sprites_allowed():
                return
            if self.panel.winfo_exists():
                self.panel.config(image=new_sprite)

        self._run_on_ui(_apply)

    def _start_mouse_attention(self) -> None:
        """Begin polling the cursor for look-at / occasional follow behavior."""
        if getattr(self, "_mouse_attention_timer", None) is not None:
            return
        self._schedule_mouse_attention_poll()

    def _schedule_mouse_attention_poll(self) -> None:
        """Schedule the next mouse-attention tick on the Tk thread."""
        if not getattr(self, "_running", True):
            return
        schedule_after(
            self.root,
            self,
            "_mouse_attention_timer",
            self.MOUSE_LOOK_POLL_MS,
            self._update_mouse_attention,
        )

    def _stop_mouse_attention(self) -> None:
        """Cancel mouse-attention timers (e.g. on window destroy)."""
        cancel_after(self.root, self, "_mouse_attention_timer")
        cancel_after(self.root, self, "_mouse_think_timer")
        self._mouse_look_active = False
        self._reset_dizzy_orbit()
        self._exit_head_stroke_mode(restore_sprite=False)
        if getattr(self, "_mouse_follow_state", "idle") == "thinking":
            self._mouse_follow_state = "idle"

    def _buddy_center(self) -> tuple[float, float]:
        """Return the screen-space center of Kinito's window."""
        width, height = 1, 1
        if hasattr(self, "_window_screen_size"):
            width, height = self._window_screen_size()
        else:
            try:
                width = max(int(self.root.winfo_width()), 1)
                height = max(int(self.root.winfo_height()), 1)
            except tk.TclError:
                pass
        x = float(getattr(self, "x", 0))
        y = float(getattr(self, "y", 0))
        return x + width / 2.0, y + height / 2.0

    def _cursor_screen_pos(self) -> tuple[float, float] | None:
        """Return the current pointer position in screen coordinates."""
        try:
            return float(self.root.winfo_pointerx()), float(self.root.winfo_pointery())
        except tk.TclError:
            return None

    def _can_look_at_mouse(self) -> bool:
        """Return True when mouse look may change the standing sprite."""
        if not getattr(self, "_running", True):
            return False
        if not getattr(self, "_startup_complete", False):
            return False
        if getattr(self, "paused", False) or self._is_position_locked_by_user():
            return False
        if getattr(self, "moving", False):
            return False
        if getattr(self, "_head_stroke_mode", False):
            return False
        if getattr(self, "_fancy_mode", False):
            return False
        if getattr(self, "_dizzy_mode", False):
            return False
        if getattr(self, "_reading_idle_active", False):
            return False
        if getattr(self, "_hug_mode", False):
            return False
        if getattr(self, "_preserve_sprite", False):
            return False
        if getattr(self, "_ai_generating", False):
            return False
        if getattr(self, "_is_game_active", lambda: False)():
            return False
        if getattr(self, "_chat_mode", False):
            return False
        if getattr(self, "talking", False):
            return False
        if getattr(self, "_awaiting_response", False):
            return False
        return not (hasattr(self, "_is_busy_with_speech") and self._is_busy_with_speech())

    def _can_follow_mouse(self) -> bool:
        """Return True when Kinito may start a think-then-maybe-follow attempt."""
        if not self._can_look_at_mouse():
            return False
        if getattr(self, "talking", False):
            return False
        if getattr(self, "_awaiting_response", False):
            return False
        if getattr(self, "_mouse_follow_state", "idle") != "idle":
            return False
        return time.monotonic() >= float(getattr(self, "_mouse_follow_ready_at", 0.0))

    def _mouse_attention_owns_sprite(self) -> bool:
        """Return True when idle animation must not overwrite mouse-driven sprites."""
        if getattr(self, "_head_stroke_mode", False):
            return True
        if getattr(self, "_mouse_look_active", False):
            return True
        return getattr(self, "_mouse_follow_state", "idle") in {"thinking", "chasing"}

    def _sprite_for_look_direction(self, direction: str, *, crouch: bool = False):
        """Return the PhotoImage for *direction*, falling back to center/front."""
        mapping = getattr(
            self,
            "_crouching_dir_sprites" if crouch else "_standing_dir_sprites",
            {},
        )
        if not isinstance(mapping, dict) or not mapping:
            return getattr(self, "tk_img_crouching" if crouch else "tk_img_normal", None)
        return mapping.get(direction) or mapping.get("center") or getattr(
            self, "tk_img_crouching" if crouch else "tk_img_normal", None
        )

    def _refresh_mouse_look_stance(self, *, force: bool = False) -> None:
        """Alternate standing and crouch about once per second while looking."""
        now = time.monotonic()
        until = float(getattr(self, "_mouse_look_stance_until", 0.0))
        if not force and now < until:
            return
        if force:
            self._mouse_look_crouch = False
        else:
            self._mouse_look_crouch = not bool(getattr(self, "_mouse_look_crouch", False))
        self._mouse_look_stance_until = now + float(self.MOUSE_LOOK_STANCE_SECONDS)

    def _apply_mouse_look_sprite(self, direction: str) -> None:
        """Show the standing or crouch sprite facing *direction*."""
        crouch = bool(getattr(self, "_mouse_look_crouch", False))
        sprite = self._sprite_for_look_direction(direction, crouch=crouch)
        if sprite is None:
            return
        self._mouse_look_direction = direction
        self.change_sprite(sprite)

    def _update_pet_look(self, now: float) -> bool:
        """Occasionally watch the nearest nearby pet with the look sprites."""
        pets = [
            p
            for p in getattr(self, "_pets", [])
            if not p.destroyed
            and not p.dragging
            and not getattr(p, "sleeping", False)
        ]
        center_x, center_y = self._buddy_center()

        def _pet_center(pet):
            try:
                w, h = pet._pet_draw_size()
            except Exception:
                w = h = 0.0
            return pet.x + w / 2.0, pet.y + h / 2.0

        target = getattr(self, "_pet_look_target", None)
        if target is not None and (
            target not in pets or now >= getattr(self, "_pet_look_until", 0.0)
        ):
            target = None
            self._pet_look_target = None
            self._pet_look_ready_at = now + random.uniform(
                *self.PET_LOOK_COOLDOWN_SECONDS
            )
        if target is None:
            if (
                not pets
                or now < getattr(self, "_pet_look_ready_at", 0.0)
                or random.random() >= self.PET_LOOK_CHANCE
            ):
                return False
            target = min(
                pets,
                key=lambda p: math.hypot(
                    _pet_center(p)[0] - center_x,
                    _pet_center(p)[1] - center_y,
                ),
            )
            px, py = _pet_center(target)
            if math.hypot(px - center_x, py - center_y) > self.PET_LOOK_RADIUS_PX:
                return False
            self._pet_look_target = target
            self._pet_look_until = now + random.uniform(*self.PET_LOOK_SECONDS)
        px, py = _pet_center(target)
        direction = look_direction_from_delta(
            px - center_x,
            py - center_y,
            deadzone_px=self.MOUSE_LOOK_DEADZONE_PX,
        )
        self._mouse_look_active = True
        self._apply_mouse_look_sprite(direction)
        return True

    def _maybe_react_to_pet(self, now: float) -> bool:
        """Small chance to greet a pet that is standing right next to Kinito."""
        if now < getattr(self, "_pet_react_ready_at", 0.0):
            return False
        can_speak = getattr(self, "_can_initiate_spontaneous_speech", None)
        if not (callable(can_speak) and can_speak()):
            return False
        pets = [
            p
            for p in getattr(self, "_pets", [])
            if not p.destroyed
            and not p.dragging
            and not getattr(p, "sleeping", False)
            and getattr(p, "state", "follow") not in ("leave", "hopout")
        ]
        if not pets:
            return False
        center_x, center_y = self._buddy_center()
        near = [
            p
            for p in pets
            if math.hypot(p.x - center_x, p.y - center_y)
            <= self.PET_REACT_RADIUS_PX
        ]
        if not near or random.random() >= self.PET_REACT_CHANCE:
            return False
        self._pet_react_ready_at = now + random.uniform(
            *self.PET_REACT_COOLDOWN_SECONDS
        )
        pet = random.choice(near)
        from content.pet_lines import pick_pet_reaction_line

        get_mood = getattr(self, "get_mood", None)
        get_intensity = getattr(self, "get_mood_intensity", None)
        speak = getattr(self, "speak", None)
        if callable(speak):
            speak(
                pick_pet_reaction_line(
                    getattr(pet, "name", ""),
                    mood=get_mood() if callable(get_mood) else None,
                    intensity=get_intensity() if callable(get_intensity) else 0.0,
                ),
                skip_ai=True,
            )
        return True

    def _begin_mouse_follow_cooldown(self) -> None:
        """Start the post-attempt cooldown so follow stays occasional."""
        low, high = self.MOUSE_FOLLOW_COOLDOWN_SECONDS
        self._mouse_follow_ready_at = time.monotonic() + random.uniform(low, high)
        self._mouse_follow_state = "idle"
        self._mouse_follow_long_range = False
        cancel_after(self.root, self, "_mouse_think_timer")

    def _mouse_follow_target(self, cursor_x: float, cursor_y: float) -> tuple[float, float]:
        """Return a window target toward the cursor (short hop, or longer when far)."""
        center_x, center_y = self._buddy_center()
        dx = cursor_x - center_x
        dy = cursor_y - center_y
        distance = math.hypot(dx, dy)
        if getattr(self, "_mouse_follow_long_range", False):
            max_dist = float(self.MOUSE_FOLLOW_OUTSIDE_MAX_PX)
        else:
            max_dist = float(self.MOUSE_FOLLOW_MAX_PX)
        if distance > max_dist and distance > 0:
            scale = max_dist / distance
            dx *= scale
            dy *= scale
        return float(getattr(self, "x", 0)) + dx, float(getattr(self, "y", 0)) + dy

    def _start_mouse_think(self, cursor_x: float, cursor_y: float) -> None:
        """Enter a brief pause before deciding whether to follow (keep looking)."""
        self._mouse_follow_state = "thinking"
        # Keep the current look sprite — no Thinking pose for a maybe-no decision.
        self._mouse_look_active = True
        delay_ms = int(random.uniform(*self.MOUSE_THINK_SECONDS) * 1000)
        schedule_after(
            self.root,
            self,
            "_mouse_think_timer",
            delay_ms,
            lambda: self._finish_mouse_think(cursor_x, cursor_y),
        )

    def _finish_mouse_think(self, cursor_x: float, cursor_y: float) -> None:
        """Roll the follow chance after thinking; chase briefly or cool down."""
        if getattr(self, "_mouse_follow_state", "idle") != "thinking":
            return
        if getattr(self, "moving", False):
            self._begin_mouse_follow_cooldown()
            return
        if getattr(self, "_chat_mode", False) or getattr(self, "talking", False):
            self._begin_mouse_follow_cooldown()
            return
        busy = getattr(self, "_is_busy_with_speech", None)
        if callable(busy) and busy():
            # A menu/dialog opened during the think delay — don't chase now.
            self._begin_mouse_follow_cooldown()
            return
        if getattr(self, "paused", False) or self._is_position_locked_by_user():
            self._mouse_follow_state = "idle"
            return
        if getattr(self, "_fancy_mode", False) or getattr(self, "_dizzy_mode", False):
            self._mouse_follow_state = "idle"
            return
        if getattr(self, "_reading_idle_active", False):
            self._mouse_follow_state = "idle"
            return
        if getattr(self, "_hug_mode", False) or getattr(self, "_preserve_sprite", False):
            self._mouse_follow_state = "idle"
            return
        if getattr(self, "_ai_generating", False):
            self._mouse_follow_state = "idle"
            return
        if getattr(self, "_is_game_active", lambda: False)():
            self._mouse_follow_state = "idle"
            return

        if random.random() >= self.MOUSE_FOLLOW_CHANCE:
            self._begin_mouse_follow_cooldown()
            return

        target_x, target_y = self._mouse_follow_target(cursor_x, cursor_y)
        self._mouse_follow_state = "chasing"

        def worker():
            try:
                self._run_surf_movement(target_x, target_y)
            finally:
                self.root.after(0, self._on_mouse_chase_finished)

        threading.Thread(target=worker, daemon=True).start()

    def _on_mouse_chase_finished(self) -> None:
        """Return to idle/look after a short mouse follow."""
        self._begin_mouse_follow_cooldown()
        if hasattr(self, "ensure_on_screen"):
            self.ensure_on_screen()
        if hasattr(self, "_keep_assistant_on_top"):
            self._keep_assistant_on_top()

    def _update_mouse_attention(self) -> None:
        """Poll cursor proximity and update look / follow / head-pet state."""
        try:
            if not getattr(self, "_running", True):
                return

            follow_state = getattr(self, "_mouse_follow_state", "idle")
            if follow_state == "chasing":
                self._reset_dizzy_orbit()
                self._schedule_mouse_attention_poll()
                return

            cursor = self._cursor_screen_pos()
            # Head pets use a padded zone and keep working slightly off-sprite.
            # While building up a stroke, still allow look-at-mouse; only blush
            # mode owns the sprite exclusively.
            if cursor is not None:
                self._accumulate_head_stroke(cursor[0], cursor[1])
                if getattr(self, "_head_stroke_mode", False):
                    self._mouse_look_active = False
                    self._mouse_look_crouch = False
                    self._mouse_look_stance_until = 0.0
                    self._reset_dizzy_orbit()
                    self._schedule_mouse_attention_poll()
                    return

            if not self._can_look_at_mouse():
                self._mouse_look_active = False
                self._mouse_look_crouch = False
                self._mouse_look_stance_until = 0.0
                self._reset_dizzy_orbit()
                self._schedule_mouse_attention_poll()
                return

            if cursor is None:
                self._mouse_look_active = False
                self._mouse_look_crouch = False
                self._mouse_look_stance_until = 0.0
                self._reset_dizzy_orbit()
                self._schedule_mouse_attention_poll()
                return

            cursor_x, cursor_y = cursor
            center_x, center_y = self._buddy_center()
            dx = cursor_x - center_x
            dy = cursor_y - center_y
            distance = math.hypot(dx, dy)

            if self._maybe_react_to_pet(time.monotonic()):
                self._schedule_mouse_attention_poll()
                return

            if distance > self.MOUSE_LOOK_RADIUS_PX:
                was_looking = getattr(self, "_mouse_look_active", False)
                self._mouse_look_active = False
                if was_looking:
                    self._mouse_look_crouch = False
                    self._mouse_look_stance_until = 0.0
                self._reset_dizzy_orbit()
                if self._update_pet_look(time.monotonic()):
                    self._schedule_mouse_attention_poll()
                    return
                # Occasional surf toward the cursor even when it is outside the look radius.
                if follow_state != "thinking" and self._can_follow_mouse():
                    if random.random() < self.MOUSE_FOLLOW_OUTSIDE_CHANCE:
                        self._mouse_follow_long_range = True
                        self._start_mouse_think(cursor_x, cursor_y)
                    else:
                        # Miss still starts cooldown so we don't re-roll every poll tick.
                        self._begin_mouse_follow_cooldown()
                self._schedule_mouse_attention_poll()
                return

            if self._maybe_keep_away(cursor, distance):
                self._schedule_mouse_attention_poll()
                return

            direction = look_direction_from_delta(
                dx,
                dy,
                deadzone_px=self.MOUSE_LOOK_DEADZONE_PX,
            )
            was_looking = getattr(self, "_mouse_look_active", False)
            self._mouse_look_active = True
            self._refresh_mouse_look_stance(force=not was_looking)
            self._apply_mouse_look_sprite(direction)
            self._track_dizzy_orbit(dx, dy, distance)

            # Already deciding whether to follow — keep looking, don't re-trigger.
            if follow_state == "thinking":
                self._schedule_mouse_attention_poll()
                return

            if distance <= self.MOUSE_FOLLOW_RADIUS_PX and self._can_follow_mouse():
                self._mouse_follow_long_range = False
                self._start_mouse_think(cursor_x, cursor_y)

            self._schedule_mouse_attention_poll()
        except Exception:
            # Never let mouse polling crash the assistant; reschedule next tick.
            try:
                self._schedule_mouse_attention_poll()
            except Exception:
                pass

    def _maybe_play_snoring(self) -> None:
        """Occasionally play a quiet snore while Kinito is asleep."""
        if not getattr(self, "_snoring_enabled", True):
            return
        if not getattr(self, "paused", False):
            return
        if getattr(self, "talking", False):
            return
        last_at = float(getattr(self, "_last_snore_at", 0.0))
        if last_at > 0 and time.monotonic() - last_at < self.SNORING_COOLDOWN_SECONDS:
            return
        if random.random() >= self.SNORING_CHANCE:
            return
        self._last_snore_at = time.monotonic()
        play_sfx = getattr(self, "play_sfx", None)
        if callable(play_sfx):
            play_sfx(snoring_file_path, volume=self.SNORING_VOLUME)

    def _maybe_sleep_talk(self) -> bool:
        """Sometimes mumble a sleep or nightmare line while asleep; return True if scheduled."""
        if not getattr(self, "_sleep_talk_enabled", True):
            return False
        if not getattr(self, "paused", False) or getattr(self, "talking", False):
            return False
        if getattr(self, "_focus_mode", False):
            return False
        last_at = float(getattr(self, "_last_sleep_talk_at", 0.0))
        if last_at > 0 and time.monotonic() - last_at < self.SLEEP_TALK_COOLDOWN_SECONDS:
            return False
        if random.random() >= self.SLEEP_TALK_CHANCE:
            return False
        from content import dialogue as dlg

        nightmare = random.random() < self.NIGHTMARE_CHANCE
        line = dlg.pick_line(dlg.NIGHTMARE_LINES if nightmare else dlg.SLEEP_TALK_LINES)
        self._last_sleep_talk_at = time.monotonic()
        self.root.after(0, lambda: self._say_sleep_line(line))
        return True

    def _say_sleep_line(self, line: str) -> None:
        """Speak *line* on the UI thread if Kinito is still asleep."""
        if not getattr(self, "paused", False) or not getattr(self, "_sleep_talk_enabled", True):
            return
        self.speak(line, skip_ai=True, volume_scale=self.SLEEP_TALK_VOLUME_SCALE)

    def toggle_sleep_talk(self):
        """Enable or disable sleep and nightmare lines while asleep."""
        from content import dialogue as dlg

        self._sleep_talk_enabled = not getattr(self, "_sleep_talk_enabled", True)
        if hasattr(self, "_persist_settings"):
            self._persist_settings()
        lines = (
            dlg.SLEEP_TALK_ON_LINES
            if self._sleep_talk_enabled
            else dlg.SLEEP_TALK_OFF_LINES
        )
        self.speak(dlg.pick_line(lines), skip_ai=True)

    def toggle_snoring(self):
        """Enable or disable snoring sounds while asleep."""
        from content import dialogue as dlg

        self._snoring_enabled = not getattr(self, "_snoring_enabled", True)
        if hasattr(self, "_persist_settings"):
            self._persist_settings()
        lines = (
            dlg.SNORING_ON_LINES
            if self._snoring_enabled
            else dlg.SNORING_OFF_LINES
        )
        self.speak(dlg.pick_line(lines), skip_ai=True)

    def _update_surf_facing(self, dx: float) -> None:
        """Remember whether Kinito is surfing left or right."""
        if abs(dx) >= 1:
            self._surf_facing = "left" if dx < 0 else "right"

    def _surf_sprite_for_movement(self, dx):
        """Pick the left or right surf sprite from horizontal movement."""
        self._update_surf_facing(dx)
        if self._surf_facing == "left":
            return self.tk_img_surf_left
        return self.tk_img_surf_right

    @classmethod
    def _surf_wave_offset(cls, phase: float) -> float:
        """Return a vertical bob offset for the surf animation."""
        return cls.SURF_WAVE_AMPLITUDE * math.sin(phase)

    def _surf_tilt_degrees(self, wave_phase: float) -> float:
        """Lean with the wave face: up on a crest, down in a trough."""
        wave_slope = math.cos(wave_phase * self.SURF_TILT_PHASE_SCALE)
        tilt = self.SURF_WAVE_TILT_MAX * wave_slope
        if self._surf_facing == "left":
            tilt = -tilt
        return max(-self.SURF_MAX_TILT, min(self.SURF_MAX_TILT, tilt))

    @staticmethod
    def _defringe_rgba(image: Image.Image) -> Image.Image:
        """Undo white-matte tint on semi-transparent pixels only."""
        rgba = image.convert("RGBA")
        pixels = rgba.load()
        for y in range(rgba.height):
            for x in range(rgba.width):
                r, g, b, a = pixels[x, y]
                if a in (0, 255):
                    continue
                alpha = a / 255.0
                pixels[x, y] = (
                    max(0, min(255, int((r - 255 * (1 - alpha)) / alpha))),
                    max(0, min(255, int((g - 255 * (1 - alpha)) / alpha))),
                    max(0, min(255, int((b - 255 * (1 - alpha)) / alpha))),
                    a,
                )
        return rgba

    @staticmethod
    def _snap_soft_edges_to_white(rgb: Image.Image, source_rgba: Image.Image) -> Image.Image:
        """Turn semi-transparent edge pixels pure white without touching solid art."""
        rgb_pixels = rgb.load()
        alpha = source_rgba.split()[3].load()
        for y in range(rgb.height):
            for x in range(rgb.width):
                if alpha[x, y] == 255:
                    continue
                rgb_pixels[x, y] = (255, 255, 255)
        return rgb

    @staticmethod
    def _flatten_sprite_on_white(image: Image.Image) -> Image.Image:
        """Composite an RGBA sprite onto white for Tk's transparentcolor mode."""
        if image.mode != "RGBA":
            return image.convert("RGB")
        rgba = MovementMixin._defringe_rgba(image)
        background = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        composited = Image.alpha_composite(background, rgba)
        rgb = composited.convert("RGB")
        return MovementMixin._snap_soft_edges_to_white(rgb, rgba)

    @staticmethod
    def _rotate_sprite_padded(image: Image.Image, angle: float) -> Image.Image:
        """Rotate *image* without changing its canvas size."""
        if abs(angle) < 0.05:
            return MovementMixin._flatten_sprite_on_white(image)
        rgba = image.convert("RGBA")
        rotated = rgba.rotate(
            -angle,
            resample=Image.Resampling.BICUBIC,
            expand=True,
            fillcolor=(0, 0, 0, 0),
        )
        canvas = Image.new("RGBA", image.size, (0, 0, 0, 0))
        offset_x = (image.width - rotated.width) // 2
        offset_y = (image.height - rotated.height) // 2
        canvas.paste(rotated, (offset_x, offset_y), rotated)
        return MovementMixin._flatten_sprite_on_white(canvas)

    def _render_surf_sprite(self, dx: float, wave_phase: float) -> None:
        """Show a surf sprite tilted with the current wave slope."""
        if self._is_position_locked_by_user():
            return
        self._update_surf_facing(dx)
        tilt = round(
            self._surf_tilt_degrees(wave_phase) / self.SURF_TILT_QUANTUM
        ) * self.SURF_TILT_QUANTUM
        facing = self._surf_facing
        # Match tk_img_surf_* size — unscaled tilted frames flashed larger/smaller.
        scale = float(getattr(self, "_sprite_draw_scale", 1.0) or 1.0)
        token = getattr(self, "_surf_move_token", None)

        def _apply():
            if not self._surf_callback_is_current(token):
                return
            if abs(tilt) < 0.05:
                photo = self.tk_img_surf_left if facing == "left" else self.tk_img_surf_right
            else:
                cache = getattr(self, "_surf_render_cache", None)
                if cache is None:
                    self._surf_render_cache = {}
                    cache = self._surf_render_cache
                cache_key = (facing, tilt, round(scale, 3))
                photo = cache.get(cache_key)
                if photo is None:
                    base = self.img_surf_left if facing == "left" else self.img_surf_right
                    rendered = self._rotate_sprite_padded(base, tilt)
                    if abs(scale - 1.0) >= 0.02:
                        width = max(1, int(round(rendered.width * scale)))
                        height = max(1, int(round(rendered.height * scale)))
                        rendered = rendered.resize(
                            (width, height), Image.Resampling.NEAREST
                        )
                    photo = ImageTk.PhotoImage(rendered, master=self.root)
                    cache[cache_key] = photo
            if self.panel.winfo_exists():
                self.panel.config(image=photo)
                self._surf_tk_image = photo

        self._run_on_ui(_apply)

    def _finish_surf_movement(self) -> None:
        """Reset surf visuals after roaming."""
        cache = getattr(self, "_surf_render_cache", None)
        if cache is not None:
            cache.clear()
        if getattr(self, "paused", False):
            return
        if getattr(self, "talking", False) and getattr(self, "_preserve_sprite", False):
            return
        if getattr(self, "_reading_idle_active", False):
            return
        token = getattr(self, "_surf_move_token", None)

        def _restore():
            if self._surf_callback_is_current(token) and not self.moving:
                self.change_sprite(self.tk_img_normal)

        self._run_on_ui(_restore)

    def _stop_roaming(self) -> None:
        """Abort an in-progress surf move so speech bubbles stay with Kinito."""
        self._surf_move_token = None
        self.moving = False
        self._finish_surf_movement()

    def _surf_callback_is_current(self, token) -> bool:
        return (
            token is getattr(self, "_surf_move_token", None)
            and self._running
            and not self.paused
            and not self._is_position_locked_by_user()
        )

    def _run_surf_movement(self, target_x, target_y) -> bool:
        lock = self.__dict__.setdefault("_surf_move_lock", threading.Lock())
        if not lock.acquire(blocking=False):
            return False
        try:
            if not self._running or self.paused or self._is_position_locked_by_user():
                return False
            # Interaction may have started between scheduling and this worker
            # acquiring the lock — abort before the surf sound/sprite flashes.
            busy = getattr(self, "_is_busy_with_speech", None)
            if callable(busy) and busy():
                return False
            self._surf_move_token = object()
            self.moving = True
            try:
                self._render_surf_sprite(target_x - getattr(self, "x", 0), 0.0)
                self.play_sfx(surf_file_path)
                self.move_towards(target_x, target_y)
            finally:
                self.moving = False
                self._finish_surf_movement()
            return True
        finally:
            lock.release()

    def _realign_speech_bubble_after_move(self) -> None:
        """Keep an open speech bubble anchored above Kinito after movement stops."""
        if not hasattr(self, "_has_active_speech_bubble"):
            return
        if not self._has_active_speech_bubble():
            return
        if hasattr(self, "position_speech_bubble"):
            self.root.after(0, self.position_speech_bubble)

    def _apply_surf_geometry(self, x: float, y: float, wave_phase: float) -> None:
        """Move the window along the path while bobbing on a sine wave."""
        target = getattr(self, "_move_target", None)
        path_x, path_y = self.clamp_position(x, y, target=target)
        self.x, self.y = path_x, path_y
        # Wave bob uses a virtual fence only — a second void-clamp fights the
        # sine and vibrates at monitor seams / DPI hops. No Win32 SetWindowPos:
        # mixing it with Tk geometry snaps across DPI boundaries.
        display_y = path_y + self._surf_wave_offset(wave_phase)
        if hasattr(self, "get_screen_bounds") and hasattr(self, "_sprite_pixel_size"):
            window_w, window_h = self._sprite_pixel_size()
            min_x, min_y, max_x, max_y = self.get_screen_bounds(window_w, window_h)
            clamped_x = max(min_x, min(int(path_x), max_x))
            clamped_y = max(min_y, min(int(display_y), max_y))
        else:
            clamped_x, clamped_y = int(path_x), int(display_y)
        token = getattr(self, "_surf_move_token", None)

        def _apply():
            if not self._surf_callback_is_current(token):
                return
            try:
                # Pin client size while surfing so a mismatched frame cannot grow
                # the overrideredirect window (looked like a one-frame size glitch).
                if hasattr(self, "_sprite_pixel_size"):
                    sw, sh = self._sprite_pixel_size()
                    self.root.geometry(
                        f"{int(sw)}x{int(sh)}+{int(clamped_x)}+{int(clamped_y)}"
                    )
                else:
                    self.root.geometry(f"+{int(clamped_x)}+{int(clamped_y)}")
            except tk.TclError:
                self._stop_roaming()
                return
            if hasattr(self, "_schedule_raise_screen_effect_overlays"):
                self._schedule_raise_screen_effect_overlays()

        self._run_on_ui(_apply)

    def _talking_sprite_pair(self):
        """Return the two-frame sprite pair for the current speech mode."""
        if getattr(self, "_talk_sprite_mode", "talking") == "thinking":
            return self.tk_img_thinking, self.tk_img_thinking2
        return self.tk_img_talking, self.tk_img_talking2

    def _idle_wait_before_next_action(self):
        """Return a random pause (seconds) before the next autonomous action."""
        roll = random.random()
        if roll < 0.15:
            return random.randint(*self.IDLE_WAIT_SHORT)
        if roll < 0.75:
            return random.randint(*self.IDLE_WAIT_NORMAL)
        return random.randint(*self.IDLE_WAIT_LONG)

    def _pick_normal_idle_sprite(self, *, crouch: bool = False):
        """Pick standing or crouch idle sprite; look-arounds are rare and cooled down."""
        if crouch:
            default = getattr(self, "tk_img_crouching", None)
            variants = getattr(self, "_crouching_look_sprites", ())
        else:
            default = getattr(self, "tk_img_normal", None)
            variants = getattr(self, "_standing_look_sprites", ())

        if default is None:
            return None

        ready_at = getattr(self, "_look_around_ready_at", 0.0)
        on_cooldown = time.monotonic() < ready_at
        if (
            on_cooldown
            or not variants
            or random.random() < self.NORMAL_DEFAULT_LOOK_CHANCE
        ):
            return default

        self._look_around_ready_at = time.monotonic() + self.LOOK_AROUND_COOLDOWN_SECONDS
        return random.choice(variants)

    def maybe_trigger_screen_glitch(self) -> bool:
        """No-op unless GlitchMixin is mixed in."""
        return False

    def maybe_trigger_blue_screen(self) -> bool:
        """No-op unless GlitchMixin is mixed in."""
        return False

    def maybe_trigger_random_ad(self) -> bool:
        """No-op unless AdsMixin is mixed in."""
        return False

    def maybe_trigger_ambient_reminder(self) -> bool:
        """No-op unless NudgesMixin is mixed in."""
        return False

    def maybe_trigger_screen_comment(self) -> bool:
        """No-op unless ScreenCommentsMixin is mixed in."""
        return False

    def maybe_trigger_paint_recall(self) -> bool:
        """No-op unless PaintMixin is mixed in."""
        return False

    def maybe_trigger_paint_request(self) -> bool:
        """No-op unless PaintMixin is mixed in."""
        return False

    def maybe_trigger_sticky_notes_recall(self) -> bool:
        """No-op unless StickyNotesMixin is mixed in."""
        return False

    def maybe_trigger_kinito_note(self) -> bool:
        """No-op unless StickyNotesMixin is mixed in."""
        return False

    def maybe_trigger_window_grab(self) -> bool:
        """No-op unless WindowGrabMixin is mixed in."""
        return False

    def maybe_trigger_terminal(self) -> bool:
        """No-op unless FakeTerminalMixin is mixed in."""
        return False

    def _is_reading_idle_active(self) -> bool:
        """Return True while Kinito is uninterrupted in the book-idle animation."""
        return (
            getattr(self, "_reading_idle_active", False)
            and self._running
            and not self.paused
            and not self.moving
            and not self._is_position_locked_by_user()
            and not getattr(self, "_focus_mode", False)
            and not getattr(self, "_fancy_mode", False)
            and not getattr(self, "_dizzy_mode", False)
            and (not self.talking or getattr(self, "_preserve_sprite", False))
        )

    def _can_play_reading_page_turn(self, session: int) -> bool:
        """Return True only while an uninterrupted reading-idle session is still active."""
        return (
            getattr(self, "_reading_idle_session", None) == session
            and getattr(self, "_reading_idle_active", False)
            and self._running
            and not self.paused
            and not self.moving
            and not self._is_position_locked_by_user()
            and (not self.talking or getattr(self, "_preserve_sprite", False))
            and not getattr(self, "_focus_mode", False)
            and not getattr(self, "_fancy_mode", False)
            and not getattr(self, "_dizzy_mode", False)
        )

    def _reading_sprite_on_screen(self, sprite) -> bool:
        """Return True when *sprite* is what the panel currently displays.

        The reading-idle flag can outlive the reading visuals when another
        sprite (talking, thinking, normal) took over — e.g. a menu answer
        spoken without preserve_sprite. Page-turn sounds must not play then.
        """
        if sprite is None:
            return True
        try:
            return str(self.panel.cget("image")) == str(sprite)
        except (tk.TclError, AttributeError):
            return True

    def _maybe_play_reading_page_turn(self, session: int, *, page_sprites=(), restore_sprite=None) -> bool:
        """Play a page-turn sound/animation during an active, uninterrupted reading idle."""
        if not self._can_play_reading_page_turn(session):
            return False
        if random.random() >= self.READING_PAGE_TURN_CHANCE:
            return False
        if not self._can_play_reading_page_turn(session):
            return False
        if not self._reading_sprite_on_screen(restore_sprite):
            return False

        frames = tuple(page_sprites) if page_sprites else ()
        if frames:
            self.play_sfx(page_turn_file_path, volume=self.READING_PAGE_TURN_VOLUME)
            # Give pygame a moment to start audio before the visual flip.
            time.sleep(self.READING_PAGE_TURN_SOUND_LEAD_SECONDS)
            if not self._can_play_reading_page_turn(session):
                return True
            for sprite in frames:
                if not self._can_play_reading_page_turn(session):
                    return True
                self.change_sprite(sprite)
                time.sleep(self.READING_PAGE_TURN_FRAME_SECONDS)
            if restore_sprite is not None and self._is_reading_idle_active():
                self.change_sprite(restore_sprite)
            return True

        self.play_sfx(page_turn_file_path, volume=self.READING_PAGE_TURN_VOLUME)
        return True

    def _maybe_reading_mouse_glance(self, dir_sprites):
        """Sometimes glance briefly toward a nearby cursor instead of the book."""
        if not isinstance(dir_sprites, dict) or not dir_sprites:
            return None
        now = time.monotonic()
        if now < float(getattr(self, "_reading_mouse_look_ready_at", 0.0)):
            return None
        try:
            cursor = self._cursor_screen_pos()
        except (tk.TclError, AttributeError):
            cursor = None
        if cursor is None:
            return None
        center_x, center_y = self._buddy_center()
        dx = cursor[0] - center_x
        dy = cursor[1] - center_y
        if math.hypot(dx, dy) > self.MOUSE_LOOK_RADIUS_PX:
            return None
        if random.random() >= self.READING_MOUSE_LOOK_CHANCE:
            return None
        direction = look_direction_from_delta(
            dx, dy, deadzone_px=self.MOUSE_LOOK_DEADZONE_PX
        )
        sprite = dir_sprites.get(direction) or dir_sprites.get("center")
        if sprite is None:
            return None
        low, high = self.READING_MOUSE_LOOK_COOLDOWN_SECONDS
        self._reading_mouse_look_ready_at = now + random.uniform(low, high)
        self._maybe_speak_reading_interrupt()
        return sprite

    def _maybe_reading_relocate(self) -> bool:
        """Roll whether an annoyed/angry Kinito surfs away from a close cursor."""
        mood = self.get_mood() if hasattr(self, "get_mood") else None
        if mood not in self.READING_RELOCATE_MOODS:
            return None
        if time.monotonic() < float(getattr(self, "_reading_relocate_ready_at", 0.0)):
            return None
        try:
            cursor = self._cursor_screen_pos()
        except (tk.TclError, AttributeError):
            cursor = None
        if cursor is None:
            return None
        center_x, center_y = self._buddy_center()
        if math.hypot(cursor[0] - center_x, cursor[1] - center_y) > self.MOUSE_LOOK_RADIUS_PX:
            return None
        if random.random() >= self.READING_RELOCATE_CHANCE:
            return None
        self._reading_relocate_ready_at = (
            time.monotonic() + self.READING_RELOCATE_COOLDOWN_SECONDS
        )
        return cursor

    def _reading_relocate_target(self, cursor):
        """Pick a roam target away from *cursor* (best of a few random spots)."""
        try:
            candidates = [self.random_position_on_screen() for _ in range(4)]
        except Exception:
            candidates = []
        if not candidates:
            return None
        return max(
            candidates,
            key=lambda pos: math.hypot(pos[0] - cursor[0], pos[1] - cursor[1]),
        )

    def _maybe_keep_away(self, cursor, distance: float) -> bool:
        """Strongly annoyed/angry Kinito may surf away from a too-close cursor."""
        if distance > self.KEEP_AWAY_RADIUS_PX:
            return False
        mood = self.get_mood() if hasattr(self, "get_mood") else None
        if mood not in self.KEEP_AWAY_MOODS:
            return False
        intensity = (
            self.get_mood_intensity()
            if hasattr(self, "get_mood_intensity")
            else 0.0
        )
        if intensity < self.KEEP_AWAY_MIN_INTENSITY:
            return False
        if time.monotonic() < float(getattr(self, "_keep_away_ready_at", 0.0)):
            return False
        if (
            getattr(self, "moving", False)
            or getattr(self, "is_dragging", False)
            or getattr(self, "_throwing", False)
        ):
            return False
        busy = getattr(self, "_is_busy_with_speech", None)
        if callable(busy) and busy():
            return False
        if getattr(self, "_focus_mode", False) or getattr(self, "_chat_mode", False):
            return False
        if getattr(self, "_is_game_active", lambda: False)():
            return False
        if getattr(self, "paused", False) or not getattr(
            self, "_startup_complete", True
        ):
            return False
        if random.random() >= self.KEEP_AWAY_CHANCE:
            return False
        target = self._reading_relocate_target(cursor)
        if target is None:
            return False
        self._keep_away_ready_at = (
            time.monotonic() + self.KEEP_AWAY_COOLDOWN_SECONDS
        )
        self._start_keep_away_surf(target)
        return True

    def _start_keep_away_surf(self, target) -> None:
        """Surf away from the cursor because Kinito wants space."""
        target_x, target_y = target

        def worker():
            if self._run_surf_movement(target_x, target_y):
                self._maybe_speak_keep_away()

        threading.Thread(target=worker, daemon=True).start()

    def _maybe_speak_keep_away(self) -> None:
        """Sometimes comment on needing space after surfing away from the cursor."""
        if getattr(self, "_focus_mode", False):
            return
        if not getattr(self, "_startup_complete", True):
            return
        if hasattr(self, "_is_busy_with_speech") and self._is_busy_with_speech():
            return
        if not hasattr(self, "speak"):
            return
        if random.random() >= self.KEEP_AWAY_LINE_CHANCE:
            return
        from content import dialogue as dlg
        from content.mood_lines import pick_mood_aware_line

        mood = self.get_mood() if hasattr(self, "get_mood") else None
        intensity = (
            self.get_mood_intensity()
            if hasattr(self, "get_mood_intensity")
            else 0.0
        )
        self.speak(
            pick_mood_aware_line(
                dlg.KEEP_AWAY_LINES,
                dlg.KEEP_AWAY_BY_MOOD,
                mood=mood,
                intensity=intensity,
            ),
            preserve_sprite=True,
            skip_ai=True,
        )

    def _surf_to_reading_spot(self, target) -> None:
        """Surf to *target* and resume reading there when still appropriate."""
        target_x, target_y = target
        if not self._run_surf_movement(target_x, target_y):
            return
        self._maybe_speak_reading_interrupt()
        if (
            self._running
            and not getattr(self, "paused", False)
            and not getattr(self, "moving", False)
        ):
            self._run_reading_idle()

    def _maybe_speak_reading_interrupt(self) -> None:
        """Sometimes comment on being disturbed while reading (mood-dependent)."""
        if getattr(self, "_focus_mode", False):
            return
        if not getattr(self, "_startup_complete", True):
            return
        if hasattr(self, "_is_busy_with_speech") and self._is_busy_with_speech():
            return
        if not hasattr(self, "speak"):
            return
        if random.random() >= self.READING_INTERRUPT_LINE_CHANCE:
            return
        from content.reading_interrupt_lines import pick_reading_interrupt_line

        mood = self.get_mood() if hasattr(self, "get_mood") else None
        intensity = self.get_mood_intensity() if hasattr(self, "get_mood_intensity") else 0.0
        self.speak(
            pick_reading_interrupt_line(mood, intensity),
            preserve_sprite=True,
            skip_ai=True,
        )

    def _run_reading_idle(self):
        """Animate book sprites, optionally play page-turn sounds, and trigger speech."""
        use_glasses = random.random() < self.IDLE_GLASSES_CHANCE
        variants = getattr(
            self,
            "_reading_glasses_variants" if use_glasses else "_reading_variants",
            {},
        )
        variant = random.choice(list(variants.values())) if variants else None
        if variant is not None:
            reading_sprites = variant["scan"]
            page_sprites = variant["pages"]
            dir_sprites = variant["dir"]
        elif use_glasses:
            reading_sprites = getattr(
                self,
                "_reading_glasses_sprites",
                getattr(self, "_reading_sprites", (self.tk_img_idle,)),
            )
            page_sprites = getattr(self, "_reading_glasses_page_sprites", ())
            dir_sprites = getattr(self, "_reading_glasses_dir_sprites", {})
        else:
            reading_sprites = getattr(self, "_reading_sprites", (self.tk_img_idle,))
            page_sprites = getattr(self, "_reading_page_sprites", ())
            dir_sprites = getattr(self, "_reading_dir_sprites", {})
        session = getattr(self, "_reading_idle_session", 0) + 1
        self._reading_idle_session = session
        self._reading_idle_active = True
        try:
            # sprites[0] is the look-up pose; the rest cycle as the reading scan
            # (book, left, book, right) so it looks like following lines.
            scan_sprites = list(reading_sprites[1:]) or list(reading_sprites)
            frame = 0
            scan_index = 0
            self.change_sprite(scan_sprites[0])
            if random.random() < self.READING_STORY_CHANCE:
                threading.Thread(target=self.offer_random_story, daemon=True).start()
            elif random.random() < self.READING_WISDOM_CHANCE:
                threading.Thread(target=self.say_random_wisdom, daemon=True).start()

            duration = random.randint(*self.READING_DURATION_SECONDS)
            elapsed = 0.0
            while elapsed < duration:
                if not self._is_reading_idle_active():
                    break
                time.sleep(self.READING_SPRITE_SWAP_SECONDS)
                elapsed += self.READING_SPRITE_SWAP_SECONDS
                if not self._is_reading_idle_active():
                    break
                frame += 1
                # Mostly scan the book; glance up only every few frames.
                if frame % self.READING_LOOK_UP_FRAME_PERIOD == 0:
                    current = reading_sprites[0]
                else:
                    current = scan_sprites[scan_index % len(scan_sprites)]
                    scan_index += 1
                cursor_pos = self._maybe_reading_relocate()
                if cursor_pos is not None:
                    self._reading_relocate_pending = cursor_pos
                    break
                glance = self._maybe_reading_mouse_glance(dir_sprites)
                if glance is not None:
                    current = glance
                self.change_sprite(current)
                self._maybe_play_reading_page_turn(
                    session,
                    page_sprites=page_sprites,
                    restore_sprite=current,
                )
        finally:
            if getattr(self, "_reading_idle_session", None) == session:
                self._reading_idle_active = False
        pending = getattr(self, "_reading_relocate_pending", None)
        if pending is not None:
            self._reading_relocate_pending = None
            target = self._reading_relocate_target(pending)
            if target is not None:
                self._surf_to_reading_spot(target)

    def smooth_movement(self):
        """Background loop: roam the screen or trigger spontaneous speech/actions."""
        while self._running:
            try:
                self._smooth_movement_tick()
            except Exception as exc:
                print(f"Warning: smooth_movement tick failed: {exc!r}", flush=True)
                time.sleep(0.5)

    def _smooth_movement_tick(self) -> None:
        """One iteration of the autonomous roam / speech loop."""
        if (
            self.moving
            or self.paused
            or self._is_position_locked_by_user()
            or not self._startup_complete
            or self._is_busy_with_speech()
            or self._is_background_music_playing()
            or getattr(self, "_reading_idle_active", False)
            or getattr(self, "_window_grab_active", False)
            or getattr(self, "_mouse_follow_state", "idle") in {"thinking", "chasing"}
        ):
            time.sleep(0.1)
            return
        self.maybe_trigger_screen_glitch()
        self.maybe_trigger_blue_screen()
        self.maybe_trigger_terminal()
        self.maybe_trigger_random_ad()
        self.maybe_trigger_ambient_reminder()
        self.maybe_trigger_kinito_note()
        if self.maybe_trigger_screen_comment():
            time.sleep(self._idle_wait_before_next_action())
            return
        if self.maybe_trigger_paint_recall():
            time.sleep(self._idle_wait_before_next_action())
            return
        if self.maybe_trigger_paint_request():
            time.sleep(self._idle_wait_before_next_action())
            return
        if self.maybe_trigger_sticky_notes_recall():
            time.sleep(self._idle_wait_before_next_action())
            return
        if self.maybe_trigger_window_grab():
            time.sleep(self._idle_wait_before_next_action())
            return
        if hasattr(self, "maybe_trigger_camera_open") and self.maybe_trigger_camera_open():
            time.sleep(self._idle_wait_before_next_action())
            return
        if hasattr(self, "maybe_trigger_pet") and self.maybe_trigger_pet():
            time.sleep(self._idle_wait_before_next_action())
            return
        if hasattr(self, "maybe_dismiss_pet") and self.maybe_dismiss_pet():
            time.sleep(self._idle_wait_before_next_action())
            return
        if hasattr(self, "maybe_trigger_pet_throw") and self.maybe_trigger_pet_throw():
            time.sleep(self._idle_wait_before_next_action())
            return
        if hasattr(self, "maybe_drift_mood"):
            self.maybe_drift_mood()
        speech_chance = self.SPONTANEOUS_CHANCE
        menu_chance = self.MENU_ACTION_CHANCE
        memory_chance = self.MEMORY_QUESTION_CHANCE
        if hasattr(self, "mood_action_weights"):
            weights = self.mood_action_weights()
            speech_chance *= weights.get("speech_chance_mult", 1.0)
            menu_chance *= weights.get("menu_action_mult", 1.0)
            # Bored asks more questions; annoyed asks fewer.
            memory_chance *= weights.get("questions_mult", 1.0)
        if getattr(self, "_special_days_enabled", True):
            from content.special_days import seasonal_multiplier

            speech_chance *= seasonal_multiplier("speech_chance_mult")
            menu_chance *= seasonal_multiplier("menu_action_mult")
        activity_mult = getattr(self, "_activity_chance_mult", lambda _id: 1.0)
        speech_chance *= activity_mult("random_speech")
        memory_chance *= activity_mult("memory_question")
        if (
            random.random() < speech_chance
            and self._allow_random_questions
            and not getattr(self, "_focus_mode", False)
            and not (
                callable(getattr(self, "_player_focus_active", None))
                and self._player_focus_active()
            )
            and not getattr(self, "_is_game_active", lambda: False)()
        ):
            if random.random() < menu_chance:
                self._run_on_ui(self.perform_random_menu_action)
            elif random.random() < memory_chance:
                # May call Ollama — stays off the UI thread; Tk is marshalled inside.
                self.speak_memory_question_idle()
            elif self._should_use_ai_idle_line():
                self._run_on_ui(self.speak_ai_idle_line)
            else:
                self._run_on_ui(self.speak_random_question)
        else:
            self._run_on_ui(self.ensure_on_screen)
            target_x, target_y = self.random_position_on_screen()
            if not self._run_surf_movement(target_x, target_y):
                return
            if hasattr(self, "_ensure_consistent_window_scale"):
                self.root.after(0, self._ensure_consistent_window_scale)
            self.root.after(0, self.ensure_on_screen)
            if hasattr(self, "_keep_assistant_on_top"):
                self.root.after(0, self._keep_assistant_on_top)
        time.sleep(self._idle_wait_before_next_action())
        if self._startup_complete:
            self._allow_random_questions = True

    def move_towards(self, target_x, target_y, speed=None, frame_delay=None):
        """Animate movement toward (*target_x*, *target_y*) at *speed* pixels per step."""
        if speed is None:
            speed = self.SURF_MOVE_SPEED
        if frame_delay is None:
            frame_delay = self.SURF_MOVE_FRAME_DELAY
        target = (float(target_x), float(target_y))
        token = getattr(self, "_surf_move_token", None)
        self._move_target = target
        try:
            # Prefer tracked coords — winfo_* from a worker thread is unsafe.
            current_x = int(getattr(self, "x", 0) or 0)
            current_y = int(getattr(self, "y", 0) or 0)
            current_x, current_y = self.clamp_position(
                current_x, current_y, target=target
            )
            prev_x, prev_y = int(getattr(self, "x", 0) or 0), int(getattr(self, "y", 0) or 0)
            self.x, self.y = current_x, current_y
            if (current_x, current_y) != (prev_x, prev_y):
                clamped_x, clamped_y = current_x, current_y

                def _snap():
                    if not self._surf_callback_is_current(token):
                        return
                    try:
                        self.root.geometry(f"+{clamped_x}+{clamped_y}")
                    except tk.TclError:
                        self._stop_roaming()

                self._run_on_ui(_snap)

            # Keep the chosen destination (may sit on another monitor); only fence
            # against leaving the virtual desktop entirely.
            target_x, target_y = self.clamp_position(
                target_x, target_y, target=target
            )
            self._move_target = (float(target_x), float(target_y))
            wave_phase = 0.0
            best_distance = math.inf
            last_progress_at = time.monotonic()
            while self._running:
                if token is not getattr(self, "_surf_move_token", None):
                    return
                if self.paused or self._is_position_locked_by_user() or self._is_busy_with_speech():
                    self._stop_roaming()
                    self._realign_speech_bubble_after_move()
                    return
                if not getattr(self, "moving", True):
                    return
                current_x, current_y = self.x, self.y
                dx = target_x - current_x
                dy = target_y - current_y
                distance = ((dx**2) + (dy**2)) ** 0.5
                if distance < 1:
                    self.x, self.y = target_x, target_y

                    def _arrive():
                        if not self._surf_callback_is_current(token):
                            return
                        try:
                            self.root.geometry(f"+{int(target_x)}+{int(target_y)}")
                        except tk.TclError:
                            self._stop_roaming()

                    self._run_on_ui(_arrive)
                    break
                now = time.monotonic()
                if distance < best_distance - 0.5:
                    best_distance = distance
                    last_progress_at = now
                elif now - last_progress_at >= self.SURF_STALL_TIMEOUT_SECONDS:
                    self._stop_roaming()
                    return
                self._render_surf_sprite(dx, wave_phase)
                steps = min(speed, distance)
                theta = math.atan2(dy, dx)
                next_x = current_x + steps * math.cos(theta)
                next_y = current_y + steps * math.sin(theta)
                wave_phase += self.SURF_WAVE_STEP
                self._apply_surf_geometry(next_x, next_y, wave_phase)
                # Let the Tk main thread process geometry/sprite callbacks; never call
                # root.update() from this worker thread.
                time.sleep(frame_delay)
        finally:
            self._move_target = None

    def idle_animation(self):
        """Background loop: alternate normal sprites, reading, fancy, sleep, and thinking."""
        while self._running:
            try:
                self._idle_animation_tick()
            except Exception as exc:
                print(f"Warning: idle_animation tick failed: {exc!r}", flush=True)
                time.sleep(0.5)

    def _idle_animation_tick(self) -> None:
        """One iteration of the idle / talking sprite cycle."""
        if self.moving:
            time.sleep(0.1)
            return
        if getattr(self, "_hug_mode", False) and not self.paused:
            delay_getter = getattr(self, "_hug_sprite_delay", None)
            delay = delay_getter() if callable(delay_getter) else 1.0
            time.sleep(delay)
            next_hug_sprite = getattr(self, "_next_hug_sprite", None)
            sprite = next_hug_sprite() if callable(next_hug_sprite) else None
            if sprite is not None:
                self.change_sprite(sprite)
            return
        if not self.paused and not self.talking:
            if self._mouse_attention_owns_sprite():
                time.sleep(0.25)
                return
            idle_roll = random.random()
            focus_mode = getattr(self, "_focus_mode", False)
            game_active = getattr(self, "_is_game_active", lambda: False)()
            activity_mult = getattr(self, "_activity_chance_mult", lambda _id: 1.0)
            reading_chance = self.IDLE_READING_CHANCE * activity_mult("idle_reading")
            fancy_chance = self.IDLE_FANCY_CHANCE * activity_mult("idle_fancy")
            if (
                not focus_mode
                and not game_active
                and idle_roll < reading_chance
                and self._allow_random_questions
            ):
                self._run_reading_idle()
                return
            if (
                not focus_mode
                and not game_active
                and idle_roll < reading_chance + fancy_chance
                and self._allow_random_questions
                and self._can_initiate_spontaneous_speech()
            ):
                self._run_fancy_idle()
                return
            self.change_sprite(self._pick_normal_idle_sprite(crouch=False))
            time.sleep(1)
            if not self._running:
                return
            if self._mouse_attention_owns_sprite():
                return
            self.change_sprite(self._pick_normal_idle_sprite(crouch=True))
            time.sleep(1)
        elif self.paused:
            if not self._maybe_sleep_talk():
                self._maybe_play_snoring()
            frames = [
                (self.tk_img_sleep, 1.0),
                (self.tk_img_sleep1, 1.0),
                (self.tk_img_sleep2, 1.0),
                (self.tk_img_sleep3, 1.0),
            ]
            peak = getattr(self, "tk_img_sleep_peaking", None)
            if peak is not None and random.random() < self.SLEEP_PEAK_CHANCE:
                frames.insert(
                    random.randrange(1, len(frames)),
                    (peak, self.SLEEP_PEAK_SECONDS),
                )
            for sprite, hold in frames:
                if not self._running:
                    return
                self.change_sprite(sprite)
                time.sleep(hold)
        elif self.talking:
            if getattr(self, "_talk_sprite_mode", "talking") == "standing":
                self.change_sprite(self.tk_img_normal)
                time.sleep(0.1)
                return
            if getattr(self, "_preserve_sprite", False) and getattr(
                self, "_reading_idle_active", False
            ):
                time.sleep(0.1)
                return
            if getattr(self, "_head_stroke_mode", False):
                time.sleep(0.1)
                return
            if self._fancy_mode:
                magician_sprites = getattr(self, "_magician_sprites", (self.tk_img_magic,))
                frame = getattr(self, "_magician_frame", 0)
                self.change_sprite(magician_sprites[frame % len(magician_sprites)])
                self._magician_frame = frame + 1
                time.sleep(0.45)
                return
            if getattr(self, "_dizzy_mode", False):
                dizzy_sprites = getattr(self, "_dizzy_sprites", ())
                if not dizzy_sprites:
                    dizzy = getattr(self, "tk_img_dizzy", None)
                    dizzy_sprites = (dizzy,) if dizzy is not None else ()
                if dizzy_sprites:
                    frame = getattr(self, "_dizzy_frame", 0)
                    self.change_sprite(dizzy_sprites[frame % len(dizzy_sprites)])
                    self._dizzy_frame = frame + 1
                    time.sleep(self.DIZZY_SPRITE_SWAP_SECONDS)
                    return
            epoch = getattr(self, "_speech_epoch", None)
            mode = getattr(self, "_talk_sprite_mode", "talking")
            sprite_a, sprite_b = self._talking_sprite_pair()
            self.change_sprite(sprite_a)
            time.sleep(1)
            if (
                not self._running
                or not self.talking
                or getattr(self, "_hug_mode", False)
                or epoch != getattr(self, "_speech_epoch", None)
                or mode != getattr(self, "_talk_sprite_mode", "talking")
            ):
                return
            self.change_sprite(sprite_b)
            time.sleep(1)
        else:
            time.sleep(0.1)
