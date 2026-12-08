"""Mini-games mixin: game picker and individual game launchers."""

from content import dialogue as dlg
from content.trivia_questions import ROUND_SIZE
from kinito.features.games.battleships_ui import BattleshipsGame
from kinito.features.games.color_guess_ui import ColorGuessGame
from kinito.features.games.connect_four import ConnectFourGame
from kinito.features.games.hangman import HangmanGame
from kinito.features.games.memory_ui import MemoryGame
from kinito.features.games.minesweeper_ui import MinesweeperGame
from kinito.features.games.number_guess import new_secret_number
from kinito.features.games.scores import GameScoresStore
from kinito.features.games.snake_ui import SnakeGame
from kinito.features.games.sudoku_ui import SudokuGame
from kinito.features.games.tetris_ui import TetrisGame
from kinito.features.games.tic_tac_toe import TicTacToeGame


class GamesMixin:
    """Offer and launch built-in mini-games."""

    def _init_game_scores(self) -> None:
        """Load persistent mini-game highscores (call from app __init__)."""
        self._game_scores = GameScoresStore()

    def game_scores(self) -> GameScoresStore:
        """Return the game-scores store, creating it lazily if needed."""
        store = getattr(self, "_game_scores", None)
        if store is None:
            store = GameScoresStore()
            self._game_scores = store
        return store

    def offer_game_picker(self):
        """Ask the user which mini-game to play."""
        if self._is_busy_with_speech():
            return
        if hasattr(self, "note_user_attention"):
            self.note_user_attention()
        self.speak(dlg.GAME_PICKER_QUESTION, 45, True)

    def offer_quick_games(self):
        """Show the quick-games submenu."""
        if self._is_busy_with_speech():
            return
        self.speak(dlg.QUICK_GAMES_QUESTION, 45, True)

    def offer_board_games(self):
        """Show the board-games submenu."""
        if self._is_busy_with_speech():
            return
        self.speak(dlg.BOARD_GAMES_QUESTION, 45, True)

    _GAME_LINE_DEFER_POLL_MS = 100
    _GAME_LINE_DEFER_MAX_POLLS = 600

    def speak_game_line(self, line, *, show_bubble=True, defer_if_speaking=False):
        """Speak a game comment with TTS and show Kinito's speech bubble."""
        if defer_if_speaking and self._is_busy_with_speech():
            self.root.after(
                self._GAME_LINE_DEFER_POLL_MS,
                lambda: self._schedule_speak_game_line_when_idle(
                    line,
                    show_bubble=show_bubble,
                ),
            )
            return
        self.speak(line, show_bubble=show_bubble, skip_ai=True)

    def _schedule_speak_game_line_when_idle(
        self,
        line,
        *,
        show_bubble=True,
        poll_count=0,
    ) -> None:
        """Speak *line* once current speech finishes (used when closing a game)."""
        if not self._is_busy_with_speech():
            self.speak(line, show_bubble=show_bubble, skip_ai=True)
            return
        if poll_count >= self._GAME_LINE_DEFER_MAX_POLLS:
            return
        self.root.after(
            self._GAME_LINE_DEFER_POLL_MS,
            lambda: self._schedule_speak_game_line_when_idle(
                line,
                show_bubble=show_bubble,
                poll_count=poll_count + 1,
            ),
        )

    def is_color_guess_voice_enabled(self) -> bool:
        """Return whether Color Guess should speak a line on correct picks."""
        return bool(getattr(self, "_color_guess_voice_enabled", True))

    def toggle_color_guess_voice(self) -> None:
        """Enable or disable spoken Color Guess win commentary."""
        self._color_guess_voice_enabled = not self.is_color_guess_voice_enabled()
        if hasattr(self, "_persist_settings"):
            self._persist_settings()
        lines = (
            dlg.COLOR_GUESS_VOICE_ON_LINES
            if self._color_guess_voice_enabled
            else dlg.COLOR_GUESS_VOICE_OFF_LINES
        )
        self.speak(dlg.pick_line(lines), skip_ai=True)

    def is_trivia_recap_enabled(self) -> bool:
        """Return whether True or False rounds end with a list of all answers."""
        return bool(getattr(self, "_trivia_recap_enabled", True))

    def toggle_trivia_recap(self) -> None:
        """Enable or disable the answer recap after a True or False round."""
        self._trivia_recap_enabled = not self.is_trivia_recap_enabled()
        if hasattr(self, "_persist_settings"):
            self._persist_settings()
        lines = (
            dlg.TRIVIA_RECAP_ON_LINES
            if self._trivia_recap_enabled
            else dlg.TRIVIA_RECAP_OFF_LINES
        )
        self.speak(dlg.pick_line(lines), skip_ai=True)

    def _is_game_active(self) -> bool:
        """Return True while any mini-game is in progress."""
        window = getattr(self, "_game_window", None)
        if window is not None:
            try:
                if window.winfo_exists():
                    return True
                self._game_window = None
            except Exception:
                self._game_window = None

        if getattr(self, "_number_guess_target", None) is not None:
            return True

        if getattr(self, "_trivia_current", None) is not None:
            return True

        trivia_round = getattr(self, "_trivia_round", 0)
        trivia_used = getattr(self, "_trivia_used", None)
        return bool(trivia_round < ROUND_SIZE and trivia_used)

    def _cancel_quick_game(self):
        """Clear in-bubble game state when leaving or switching games."""
        self._number_guess_target = None
        self._number_guess_attempts = 0
        self._number_guess_guesses = []
        self._trivia_current = None
        self._trivia_round = 0
        self._trivia_used = set()
        self._trivia_history = []
        self._play_again_restart = None

    def _ensure_single_game_window(self):
        """Close any open game window so only one game runs at a time."""
        self._cancel_quick_game()
        window = getattr(self, "_game_window", None)
        if window is not None:
            try:
                if window.winfo_exists():
                    self._game_window = None
                    window.destroy()
            except Exception:
                self._game_window = None

    def start_tic_tac_toe(self):
        """Open a tic-tac-toe game window."""
        if hasattr(self, "note_user_attention"):
            self.note_user_attention()
        self.root.after(0, lambda: TicTacToeGame(self).open())

    def start_rock_paper_scissors(self):
        """Start a rock-paper-scissors round in the speech bubble."""
        if hasattr(self, "note_user_attention"):
            self.note_user_attention()
        self.speak(dlg.RPS_QUESTION, 45, True)

    def start_number_guess(self):
        """Start a number-guessing round."""
        if hasattr(self, "note_user_attention"):
            self.note_user_attention()
        self._number_guess_target = new_secret_number()
        self._number_guess_attempts = 0
        self._number_guess_guesses = []
        self.speak(dlg.NUMBER_GUESS_QUESTION, 45, True)

    def start_memory(self):
        """Offer Memory board-size choices before opening the game."""
        if self._is_busy_with_speech():
            return
        if hasattr(self, "note_user_attention"):
            self.note_user_attention()
        self.speak(dlg.MEMORY_SIZE_QUESTION, 45, True)

    def start_memory_with_pairs(self, pair_count: int | None = None):
        """Open a memory card game window with *pair_count* pairs."""
        if hasattr(self, "note_user_attention"):
            self.note_user_attention()
        count = pair_count
        self.root.after(0, lambda: MemoryGame(self, pair_count=count).open())

    def start_coin_dice(self):
        """Start the coin-and-dice quick game."""
        if hasattr(self, "note_user_attention"):
            self.note_user_attention()
        self.speak(dlg.COIN_DICE_QUESTION, 45, True)

    def start_magic_8_ball(self):
        """Start a Magic 8-Ball question round."""
        if hasattr(self, "note_user_attention"):
            self.note_user_attention()
        self.speak(dlg.MAGIC_8_BALL_QUESTION, 45, True)

    def start_true_false(self):
        """Offer thematic trivia packs for true-or-false."""
        if self._is_busy_with_speech():
            return
        if hasattr(self, "note_user_attention"):
            self.note_user_attention()
        self.speak(dlg.TRIVIA_PACK_QUESTION, 45, True)

    def start_true_false_pack(self, pack: str | None = None):
        """Start a true-or-false trivia round for *pack* (mixed if None)."""
        from content.trivia_questions import PACK_MIXED, is_valid_pack

        if hasattr(self, "note_user_attention"):
            self.note_user_attention()
        chosen = pack if is_valid_pack(pack) else PACK_MIXED
        self._trivia_pack = chosen
        self._trivia_score = 0
        self._trivia_round = 0
        self._trivia_used = set()
        self._trivia_history = []
        self._ask_next_trivia()

    def _ask_next_trivia(self):
        """Ask the next true-or-false question in the current round."""
        from content.trivia_questions import pick_random_question

        if self._trivia_round >= ROUND_SIZE:
            return
        pack = getattr(self, "_trivia_pack", None)
        question = pick_random_question(self._trivia_used, pack=pack)
        self._trivia_used.add(question)
        self._trivia_current = question
        prompt = f"True or false: {question.statement}"
        self.speak(prompt, 45, True, skip_ai=True)

    def start_battleships(self):
        """Open a mini battleships game window."""
        if hasattr(self, "note_user_attention"):
            self.note_user_attention()
        self.root.after(0, lambda: BattleshipsGame(self).open())

    def start_snake(self):
        """Open a snake game window."""
        if hasattr(self, "note_user_attention"):
            self.note_user_attention()
        self.root.after(0, lambda: SnakeGame(self).open())

    def start_tetris(self):
        """Open a tetris game window."""
        if hasattr(self, "note_user_attention"):
            self.note_user_attention()
        self.root.after(0, lambda: TetrisGame(self).open())

    def start_connect_four(self):
        """Open a Connect Four game window."""
        if hasattr(self, "note_user_attention"):
            self.note_user_attention()
        self.root.after(0, lambda: ConnectFourGame(self).open())

    def start_hangman(self):
        """Open a hangman game window."""
        if hasattr(self, "note_user_attention"):
            self.note_user_attention()
        self.root.after(0, lambda: HangmanGame(self).open())

    def start_minesweeper(self):
        """Open a minesweeper game window."""
        if hasattr(self, "note_user_attention"):
            self.note_user_attention()
        self.root.after(0, lambda: MinesweeperGame(self).open())

    def start_color_guess(self):
        """Open a color guessing game window."""
        if hasattr(self, "note_user_attention"):
            self.note_user_attention()
        self.root.after(0, lambda: ColorGuessGame(self).open())

    def start_sudoku(self):
        """Open a sudoku game window."""
        if hasattr(self, "note_user_attention"):
            self.note_user_attention()
        self.root.after(0, lambda: SudokuGame(self).open())
