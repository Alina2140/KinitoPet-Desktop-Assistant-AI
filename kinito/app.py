"""Main floating-assistant window: sprites, lifecycle, pause, and audio playback."""

import os
import queue
import random
import sys
import threading
import time
import tkinter as tk

import pygame
from PIL import Image, ImageTk

from content import dialogue as dlg
from content.goodbye_lines import pick_goodbye_line
from content.startup import pick_startup_line
from kinito.assets import (
    balconexe_directory,
    ensure_user_media_directories,
    list_hug_sprite_paths,
    list_mini_sprites,
    list_reading_color_variants,
    list_standing_sprite_paths,
    reading_direction_from_stem,
    sprite_path_blush_down,
    sprite_path_blush_left,
    sprite_path_blush_right,
    sprite_path_crouching,
    sprite_path_dizzy,
    sprite_path_dizzy_2,
    sprite_path_dizzy_3,
    sprite_path_drag_left,
    sprite_path_drag_right,
    sprite_path_hand_left,
    sprite_path_hand_right,
    sprite_path_hug,
    sprite_path_idle,
    sprite_path_idle_glasses,
    sprite_path_idle_glasses_page,
    sprite_path_idle_glasses_page_2,
    sprite_path_idle_page,
    sprite_path_idle_page_2,
    sprite_path_magic,
    sprite_path_magic_2,
    sprite_path_normal,
    sprite_path_sleep,
    sprite_path_sleep1,
    sprite_path_sleep2,
    sprite_path_sleep3,
    sprite_path_sleep_peaking,
    sprite_path_surf_left,
    sprite_path_surf_right,
    sprite_path_talking,
    sprite_path_talking2,
    sprite_path_thinking,
    sprite_path_thinking2,
    sprites_reading_directory,
    sprites_reading_glasses_directory,
    standing_direction_from_path,
)
from kinito.features.activity_settings import ActivitySettingsMixin
from kinito.features.ads import AdsMixin
from kinito.features.app_awareness import AppAwarenessMixin
from kinito.features.browser import BrowserMixin
from kinito.features.camera import CameraMixin
from kinito.features.color_settings import ColorSettingsMixin
from kinito.features.content import ContentMixin
from kinito.features.cursor_settings import CursorSettingsMixin
from kinito.features.fake_terminal import FakeTerminalMixin
from kinito.features.games import GamesMixin
from kinito.features.glitch import GlitchMixin
from kinito.features.hug import HugMixin
from kinito.features.llm import LLMMixin
from kinito.features.menu_settings import MenuSettingsMixin
from kinito.features.mood import MoodMixin
from kinito.features.music import MusicMixin
from kinito.features.nudges import NudgesMixin
from kinito.features.paint import PaintMixin
from kinito.features.pets import PetsMixin
from kinito.features.programs import ProgramsMixin
from kinito.features.screen_comments import ScreenCommentsMixin
from kinito.features.sticky_notes import StickyNotesMixin
from kinito.features.text_settings import TextSettingsMixin
from kinito.features.window_grab import WindowGrabMixin
from kinito.movement import MovementMixin
from kinito.settings_store import SettingsStore
from kinito.speech import SpeechMixin
from kinito.tk_timers import cancel_after, schedule_after
from kinito.window_icon import set_default_window_icon


def _open_sprite(path, fallback_path):
    """Load a sprite image, falling back to *fallback_path* if missing or unreadable."""
    for candidate in (path, fallback_path) if path != fallback_path else (path,):
        try:
            if os.path.isfile(candidate):
                return Image.open(candidate)
        except OSError:
            pass
        if candidate == path and path != fallback_path:
            print(f"Warning: missing sprite {path}, using fallback.", flush=True)
    print(
        f"Warning: sprite fallback unreadable ({fallback_path}); using placeholder.",
        flush=True,
    )
    return Image.new("RGBA", (1, 1), (0, 0, 0, 0))


def _scale_pil_sprite(img, scale: float):
    """Nearest-neighbor scale a PIL sprite (pixel art)."""
    if img is None:
        return Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    if abs(float(scale) - 1.0) < 0.02:
        return img
    size = getattr(img, "size", None)
    if not size or len(size) < 2:
        return img
    width, height = int(size[0]), int(size[1])
    return img.resize(
        (max(1, int(round(width * scale))), max(1, int(round(height * scale)))),
        Image.Resampling.NEAREST,
    )


def _photo_from_pil(img, scale: float = 1.0):
    """Build a Tk PhotoImage from *img*, optionally DPI-scaled."""
    return ImageTk.PhotoImage(_scale_pil_sprite(img, scale))


def _load_look_around_sprites(paths, *, default_path, fallback, scale: float = 1.0):
    """Load non-default look-around sprites for a standing pose."""
    look_sprites = []
    for path in paths:
        if path == default_path:
            continue
        img = _open_sprite(path, fallback)
        look_sprites.append(_photo_from_pil(img, scale))
    return tuple(look_sprites)


def _load_direction_sprites(
    paths,
    *,
    fallback,
    center_image,
    direction_from=standing_direction_from_path,
    scale: float = 1.0,
):
    """Map look-direction ids to PhotoImages from directional sprite filenames."""
    direction_sprites = {"center": _photo_from_pil(center_image, scale)}
    for path in paths:
        direction = direction_from(path)
        if direction is None or direction == "center":
            continue
        img = _open_sprite(path, fallback)
        direction_sprites[direction] = _photo_from_pil(img, scale)
    return direction_sprites


def _reading_scan_sprites(forward_sprite, direction_sprites):
    """Return (up, book, left-page, book, right-page) for the reading scan cycle."""
    book = direction_sprites.get("bottom") or forward_sprite
    left = direction_sprites.get("bottom_left") or book
    right = direction_sprites.get("bottom_right") or book
    return (forward_sprite, book, left, book, right)


class FloatingAssistant(
    LLMMixin,
    SpeechMixin,
    GlitchMixin,
    FakeTerminalMixin,
    AdsMixin,
    NudgesMixin,
    WindowGrabMixin,
    ScreenCommentsMixin,
    PaintMixin,
    StickyNotesMixin,
    MenuSettingsMixin,
    ActivitySettingsMixin,
    CursorSettingsMixin,
    ColorSettingsMixin,
    TextSettingsMixin,
    MovementMixin,
    MoodMixin,
    HugMixin,
    ContentMixin,
    GamesMixin,
    MusicMixin,
    ProgramsMixin,
    CameraMixin,
    PetsMixin,
    BrowserMixin,
    AppAwarenessMixin,
):
    """Borderless desktop friend that combines speech, movement, and feature mixins."""

    STARTUP_REVEAL_DELAY_MS = 100
    GOODBYE_QUIT_EXTRA_MS = 1500
    AUTO_WAKE_NAP_SECONDS = (45, 120)
    SCREEN_EDGE_MARGIN = 10
    SCREEN_BOUNDS_WATCH_MS = 750
    # Asset pixels are authored for 96 DPI; scale up on denser monitors.
    SPRITE_BASE_DPI = 96

    def __init__(self, root, image_path=None):
        """Build the window, load sprites, and start background worker threads."""
        ensure_user_media_directories()
        self.root = root
        self.is_dragging = False
        self._speech_lock = threading.Lock()
        set_default_window_icon(self.root)
        self.root.overrideredirect(True)
        self.root.attributes("-transparentcolor", "white")
        self.root.configure(bg="white")
        self._sprite_draw_scale = 1.0
        self._sprite_fallback_path = sprite_path_normal

        fallback = sprite_path_normal
        self.img_normal = _open_sprite(sprite_path_normal, fallback)
        self.img_crouching = _open_sprite(sprite_path_crouching, fallback)
        self.img_idle = _open_sprite(sprite_path_idle, fallback)
        self.img_idle_page = _open_sprite(sprite_path_idle_page, fallback)
        self.img_idle_page_2 = _open_sprite(sprite_path_idle_page_2, fallback)
        self.img_idle_glasses = _open_sprite(sprite_path_idle_glasses, fallback)
        self.img_idle_glasses_page = _open_sprite(sprite_path_idle_glasses_page, fallback)
        self.img_idle_glasses_page_2 = _open_sprite(
            sprite_path_idle_glasses_page_2, fallback
        )
        self.img_magic = _open_sprite(sprite_path_magic, fallback)
        self.img_magic_2 = _open_sprite(sprite_path_magic_2, fallback)
        self.img_dizzy = _open_sprite(sprite_path_dizzy, fallback)
        self.img_dizzy_2 = _open_sprite(sprite_path_dizzy_2, fallback)
        self.img_dizzy_3 = _open_sprite(sprite_path_dizzy_3, fallback)
        self.img_surf_left = _open_sprite(sprite_path_surf_left, fallback)
        self.img_surf_right = _open_sprite(sprite_path_surf_right, fallback)
        self.img_sleep = _open_sprite(sprite_path_sleep, fallback)
        self.img_sleep1 = _open_sprite(sprite_path_sleep1, fallback)
        self.img_sleep2 = _open_sprite(sprite_path_sleep2, fallback)
        self.img_sleep3 = _open_sprite(sprite_path_sleep3, fallback)
        self.img_sleep_peaking = _open_sprite(sprite_path_sleep_peaking, fallback)
        self.img_talking = _open_sprite(sprite_path_talking, fallback)
        self.img_talking2 = _open_sprite(sprite_path_talking2, fallback)
        self.img_thinking = _open_sprite(sprite_path_thinking, fallback)
        self.img_thinking2 = _open_sprite(sprite_path_thinking2, fallback)
        self.img_hug_frames = [
            _open_sprite(path, fallback) for path in list_hug_sprite_paths()
        ] or [_open_sprite(sprite_path_hug, fallback)]
        self.img_hug = self.img_hug_frames[0]
        self.img_hug2 = self.img_hug_frames[-1]
        self.img_hand_left = _open_sprite(sprite_path_hand_left, fallback)
        self.img_hand_right = _open_sprite(sprite_path_hand_right, fallback)
        self.img_drag_left = _open_sprite(sprite_path_drag_left, fallback)
        self.img_drag_right = _open_sprite(sprite_path_drag_right, fallback)
        self.img_blush_left = _open_sprite(sprite_path_blush_left, fallback)
        self.img_blush_right = _open_sprite(sprite_path_blush_right, fallback)
        self.img_blush_down = _open_sprite(sprite_path_blush_down, fallback)
        self._surf_render_cache = {}
        self._surf_tk_image = None
        # Authored pixel size (96 DPI). Per-monitor awareness stops Windows from
        # bitmap-stretching; nearest-neighbor upscale looked huge/blocky on large screens.
        self._build_tk_sprites(1.0)

        self.panel = tk.Label(self.root, bg="white")
        self.panel.pack(side="top", anchor="n")
        self.change_sprite(self.tk_img_normal)
        self.setup_reminder_countdown_button()
        self.setup_focus_timer_countdown_button()
        self.setup_music_player()
        self._assistant_controls_extended = False
        self._last_window_dpi = None
        self._fixing_display_scale = False

        self.x = 0
        self.y = 0
        self.root.withdraw()
        self.root.after(0, self._place_at_screen_center)
        self.paused = False
        self.talking = False
        self.moving = False
        self.normalclosebubble = True
        self._running = True
        self._workers_started = False
        self._reminder_id = 0
        self._pending_story = None
        self._fancy_mode = False
        self._dizzy_mode = False
        self._reading_idle_active = False
        self._reading_idle_session = 0
        self._speech_accompaniment_active = False
        self._hug_mode = False
        self._camera_active = False
        self._camera_cap = None
        self._camera_window = None
        self._camera_label = None
        self._camera_line_timer = None
        self._camera_initial_check_id = None
        self._camera_frame_timer = None
        self._camera_feed_live = False
        self._camera_success_streak = 0
        self._camera_failed_reads = 0
        self._camera_open_line_spoken = False
        self._camera_dark = False
        self._camera_dark_streak = 0
        self._camera_bright_streak = 0
        self._pending_camera_lines = None
        self._camera_comment_timer = None
        self._browser_active = False
        self._browser_process = None
        self._browser_category = None
        self._hug_timer = None
        self._bubble_close_timer = None
        self._bubble_fade_timer = None
        self._speech_epoch = 0
        self._active_bubble_epoch = 0
        self._tts_process = None
        self._awaiting_response = False
        self._startup_complete = False
        self._allow_random_questions = False
        self._settings = SettingsStore()
        self._browser_use_system = self._settings.get("browser_use_system", True)
        self._init_game_scores()
        self._screen_effects_enabled = self._settings.get("screen_effects_enabled", True)
        self._ads_enabled = self._settings.get("ads_enabled", True)
        self._ambient_reminders_enabled = self._settings.get(
            "ambient_reminders_enabled", True
        )
        self._last_nudge_at = 0.0
        self._screen_comments_enabled = self._settings.get(
            "screen_comments_enabled", True
        )
        self._last_screen_comment_at = 0.0
        self._last_ad_popup_at = 0.0
        self._last_glitch_at = 0.0
        self._last_blue_screen_at = 0.0
        self._terminal_enabled = self._settings.get("terminal_enabled", True)
        self._last_terminal_at = 0.0
        self._terminal_window = None
        self._terminal_text = None
        self._terminal_timers = []
        self._terminal_lines = []
        self._terminal_line_index = 0
        self._terminal_char_index = 0
        self._paint_recall_enabled = self._settings.get("paint_recall_enabled", True)
        self._paint_requests_enabled = self._settings.get(
            "paint_requests_enabled", True
        )
        self._last_paint_recall_at = 0.0
        self._last_paint_request_at = 0.0
        self._paint_recall_popup = None
        self._sticky_notes_recall_enabled = self._settings.get(
            "sticky_notes_recall_enabled", True
        )
        self._last_sticky_notes_recall_at = 0.0
        self._kinito_notes_enabled = self._settings.get("kinito_notes_enabled", True)
        self._last_kinito_note_at = 0.0
        self._window_grab_enabled = self._settings.get("window_grab_enabled", True)
        self._camera_random_open_enabled = self._settings.get(
            "camera_random_open_enabled", True
        )
        self._last_camera_random_open_at = 0.0
        self._camera_quiet_open = False
        self._pets = []
        self._pets_enabled = self._settings.get("pets_enabled", True)
        self._pets_spawn_at_startup = self._settings.get(
            "pets_spawn_at_startup", False
        )
        self._pets_max_count = self._settings.get_int("pets_max_count", 1)
        self._pet_sprite_catalog = None
        self._pet_enabled_sprites = self._settings.get_pet_enabled_sprites(
            entry["id"] for entry in list_mini_sprites()
        )
        self._pet_startup_sprites = self._settings.get_pet_startup_sprites()
        self._pet_tick_timer = None
        self._pet_settings_window = None
        self._last_pet_spawn_at = 0.0
        self._last_pet_dismiss_at = 0.0
        self._last_window_grab_at = 0.0
        self._window_grab_active = False
        self._window_grab_state = None
        self._window_grab_timer = None
        self._hand_window = None
        self._hand_photo_ref = None
        self._tts_enabled = self._settings.get("tts_enabled", True)
        self._player_focus_enabled = self._settings.get("player_focus_enabled", True)
        self._music_comments_enabled = self._settings.get(
            "music_comments_enabled", True
        )
        self._tts_volume = self._settings.get_int("tts_volume", 100)
        self._sfx_volume = self._settings.get_int("sfx_volume", 100)
        self._sfx_channel_volumes = dict(self._settings.get_sfx_channel_volumes())
        self._sfx_volume_edit_channel: str | None = None
        self._music_volume = self._settings.get_int("music_volume", 75)
        self._music_folder = self._settings.get_music_folder()
        self._music_shuffle = bool(self._settings.get("music_shuffle", False))
        self._special_days_enabled = self._settings.get("special_days_enabled", True)
        self._emoji_picker_enabled = self._settings.get("emoji_picker_enabled", True)
        self._mood_system_enabled = self._settings.get("mood_system_enabled", True)
        self._color_guess_voice_enabled = self._settings.get(
            "color_guess_voice_enabled", True
        )
        self._trivia_recap_enabled = self._settings.get("trivia_recap_enabled", True)
        self._text_size = self._settings.get_int("text_size", 10)
        self._text_settings_window = None
        self._snake_color = self._settings.get_str("snake_color")
        self._chat_name_color = self._settings.get_str("chat_name_color")
        self._connect_four_color = self._settings.get_str("connect_four_color")
        self._tic_tac_toe_color = self._settings.get_str("tic_tac_toe_color")
        self._battleships_color = self._settings.get_str("battleships_color")
        self._tetris_color = self._settings.get_str("tetris_color", "rainbow")
        self._color_settings_window = None
        self._hidden_menu_buttons = self._settings.get_hidden_menu_buttons()
        self._menu_settings_window = None
        self._activity_weights = self._settings.get_activity_weights()
        self._activity_settings_window = None
        self._cursor_style = self._settings.get_cursor_style()
        self._init_app_awareness(
            enabled=self._settings.get("app_awareness_enabled", True)
        )
        self._snoring_enabled = self._settings.get("snoring_enabled", True)
        self._sleep_talk_enabled = self._settings.get("sleep_talk_enabled", True)
        self._sound_effects_enabled = self._settings.get("sound_effects_enabled", True)
        self._focus_mode = False
        self._preserve_sprite = False
        self._talk_sprite_mode = "talking"
        self._surf_facing = "right"
        self._glitch_window = None
        self._glitch_hide_timer = None
        self._glitch_tk_image = None
        self._crash_window = None
        self._crash_blackout_window = None
        self._crash_hide_timer = None
        self._crash_tk_image = None
        self._game_window = None
        self._paint_window = None
        self._paint_session = None
        self._paint_gallery_window = None
        self._paint_detail_window = None
        self._sticky_note_windows = {}
        self._sticky_notes_list_window = None
        self._auto_wake_timer = None
        self._bubble_position_timer = None
        self._screen_bounds_timer = None
        self._sfx_cache = {}
        self._last_virtual_screen_rect = None
        self._number_guess_target = None
        self._number_guess_attempts = 0
        self._number_guess_guesses = []
        self._available_voices = self._load_available_voices()
        self._init_llm()
        self._init_mood()
        self._ai_generating = False
        self._mouse_look_active = False
        self._mouse_look_crouch = False
        self._mouse_look_stance_until = 0.0
        self._mouse_follow_state = "idle"
        self._mouse_follow_long_range = False
        self._mouse_follow_ready_at = 0.0
        self._mouse_attention_timer = None
        self._mouse_think_timer = None
        self._mouse_look_direction = "center"
        self._dizzy_orbit_angle = None
        self._dizzy_orbit_accum = 0.0
        self._dizzy_orbit_started_at = 0.0
        self._dizzy_ready_at = 0.0
        self._last_snore_at = 0.0
        self._last_sleep_talk_at = 0.0
        self.root.wm_attributes("-topmost", True)

        self._log_optional_deps()
        self._start_worker_threads()
        self.root.bind("<Destroy>", self._on_destroy)
        self.root.bind("<Button-3>", self.ask_what_todo)

        self.is_dragging = False
        self._drag_moved = False
        self._throwing = False
        self._drag_samples = []
        self._drag_sprite_state = None
        self._drag_idle_timer = None
        self._drag_wiggle_timer = None
        self._drag_wiggle_index = 0
        self._drag_hold_reacted = False
        self._head_stroke_mode = False
        self._head_stroke_active_seconds = 0.0
        self._head_stroke_ready_at = 0.0
        self._head_stroke_started_at = 0.0
        self._head_stroke_last_t = None
        self._head_stroke_last_pointer = None
        self._head_stroke_blush_index = 0
        self._head_stroke_blush_timer = None
        self._throw_after_id = None
        self._throw_vx = 0.0
        self._throw_vy = 0.0
        self._throw_bounce_count = 0
        self._throw_last_t = 0.0
        self.mouse_click_offset_x = 0
        self.mouse_click_offset_y = 0
        self.setup_mouse_bindings()
        self._start_mouse_attention()
        self._apply_saved_cursor_style()
        self.root.after(300, self._schedule_startup_line)

    def _log_optional_deps(self):
        """Print availability of optional dependencies (pywebview, opencv, balcon, pyttsx3)."""
        status = {}
        for label, module in (("pywebview", "webview"), ("opencv", "cv2")):
            try:
                __import__(module)
                status[label] = "ok"
            except ImportError:
                status[label] = "missing"
        status["balcon"] = "ok" if os.path.isfile(balconexe_directory) else "missing"
        from kinito.assets import engine as tts_engine

        status["pyttsx3"] = "ok" if tts_engine is not None else "missing"
        ollama_status = "disabled"
        if getattr(self, "_llm_config", None) and self._llm_config.enabled:
            ollama_status = "ok" if self._ollama_client.is_available() else "unreachable"
        status["ollama"] = ollama_status
        try:
            from kinito.stt.voice_input import check_voice_input_available

            voice_ok, _err = check_voice_input_available()
            status["voice_stt"] = "ok" if voice_ok else "missing"
        except Exception:  # noqa: BLE001
            status["voice_stt"] = "missing"
        print(f"Kinito optional deps: {status}", flush=True)

    def _persist_settings(self) -> None:
        """Write current Settings toggles to disk so they survive restarts."""
        store = getattr(self, "_settings", None)
        if store is None:
            return
        store.update(
            screen_effects_enabled=bool(
                getattr(self, "_screen_effects_enabled", True)
            ),
            ads_enabled=bool(getattr(self, "_ads_enabled", True)),
            ambient_reminders_enabled=bool(
                getattr(self, "_ambient_reminders_enabled", True)
            ),
            app_awareness_enabled=bool(
                getattr(self, "_app_awareness_enabled", True)
            ),
            screen_comments_enabled=bool(
                getattr(self, "_screen_comments_enabled", True)
            ),
            paint_recall_enabled=bool(getattr(self, "_paint_recall_enabled", True)),
            paint_requests_enabled=bool(
                getattr(self, "_paint_requests_enabled", True)
            ),
            sticky_notes_recall_enabled=bool(
                getattr(self, "_sticky_notes_recall_enabled", True)
            ),
            kinito_notes_enabled=bool(getattr(self, "_kinito_notes_enabled", True)),
            snoring_enabled=bool(getattr(self, "_snoring_enabled", True)),
            sleep_talk_enabled=bool(getattr(self, "_sleep_talk_enabled", True)),
            sound_effects_enabled=bool(
                getattr(self, "_sound_effects_enabled", True)
            ),
            window_grab_enabled=bool(getattr(self, "_window_grab_enabled", True)),
            camera_random_open_enabled=bool(
                getattr(self, "_camera_random_open_enabled", True)
            ),
            tts_enabled=bool(getattr(self, "_tts_enabled", True)),
            player_focus_enabled=bool(getattr(self, "_player_focus_enabled", True)),
            music_comments_enabled=bool(
                getattr(self, "_music_comments_enabled", True)
            ),
            tts_volume=int(getattr(self, "_tts_volume", 100)),
            sfx_volume=int(getattr(self, "_sfx_volume", 100)),
            music_volume=int(getattr(self, "_music_volume", 75)),
            music_folder=str(getattr(self, "_music_folder", "") or ""),
            music_shuffle=bool(getattr(self, "_music_shuffle", False)),
            special_days_enabled=bool(getattr(self, "_special_days_enabled", True)),
            emoji_picker_enabled=bool(getattr(self, "_emoji_picker_enabled", True)),
            mood_system_enabled=bool(getattr(self, "_mood_system_enabled", True)),
            color_guess_voice_enabled=bool(
                getattr(self, "_color_guess_voice_enabled", True)
            ),
            trivia_recap_enabled=bool(getattr(self, "_trivia_recap_enabled", True)),
            text_size=int(getattr(self, "_text_size", 10)),
            pets_max_count=int(getattr(self, "_pets_max_count", 1)),
            pets_enabled=bool(getattr(self, "_pets_enabled", True)),
            pets_spawn_at_startup=bool(
                getattr(self, "_pets_spawn_at_startup", False)
            ),
            terminal_enabled=bool(getattr(self, "_terminal_enabled", True)),
            browser_use_system=bool(getattr(self, "_browser_use_system", True)),
            snake_color=self.snake_color(),
            chat_name_color=self.chat_name_color(),
            connect_four_color=self.connect_four_color(),
            tic_tac_toe_color=self.tic_tac_toe_color(),
            battleships_color=self.battleships_color(),
            tetris_color=self.tetris_color(),
        )
        store.set_sfx_channel_volumes(
            getattr(self, "_sfx_channel_volumes", {}) or {}
        )
        store.set_hidden_menu_buttons(getattr(self, "_hidden_menu_buttons", set()))
        store.set_activity_weights(getattr(self, "_activity_weights", {}) or {})
        if hasattr(store, "set_pet_enabled_sprites"):
            store.set_pet_enabled_sprites(
                getattr(self, "_pet_enabled_sprites", None)
            )

    def _schedule_startup_line(self):
        """Start the welcome speech in a background thread after a short delay."""
        threading.Thread(target=self._play_startup_line, daemon=True).start()

    def _play_startup_line(self):
        """Speak a welcome line; prefer birthday, met anniversary, special-day, then default."""
        try:
            line = None
            memory = getattr(self, "_memory", None)
            if memory is not None:
                from content import dialogue as dlg_local
                from content.birthday import (
                    birthday_age,
                    is_birthday_today,
                    pick_birthday_congrats_line,
                )
                from content.friendship import (
                    format_friendship_duration,
                    friendship_years,
                    is_met_anniversary_today,
                    pick_met_anniversary_line,
                )

                stored_birthday = memory.get_fact("birthday")
                if is_birthday_today(stored_birthday):
                    name = None
                    if hasattr(self, "pick_user_name"):
                        name = self.pick_user_name()
                    elif hasattr(self, "chat_user_label"):
                        name = self.chat_user_label()
                    line = pick_birthday_congrats_line(
                        dlg_local.BIRTHDAY_CONGRATS_LINES,
                        name=name,
                        age=birthday_age(stored_birthday),
                        pool_by_mood=dlg_local.BIRTHDAY_CONGRATS_BY_MOOD,
                        mood=self.get_mood() if hasattr(self, "get_mood") else None,
                        intensity=self.get_mood_intensity()
                        if hasattr(self, "get_mood_intensity")
                        else 0.0,
                    )
                # Record missed special days: occasions that fell on days the
                # app was not running since the last start.
                self._missed_special_days = []
                try:
                    import calendar
                    from datetime import date as _date
                    from datetime import timedelta

                    today = _date.today()
                    last_raw = memory.get_fact("last_active_date")
                    last_active = None
                    if last_raw:
                        try:
                            last_active = _date.fromisoformat(last_raw.strip()[:10])
                        except (ValueError, AttributeError):
                            last_active = None
                    if last_active is not None and last_active < today:
                        from content.birthday import birthday_month_day
                        from content.special_days import past_special_days

                        for occasion, ago in past_special_days(lookback_days=7):
                            day_date = today - timedelta(days=ago)
                            if last_active < day_date < today:
                                self._missed_special_days.append(
                                    (occasion.name, day_date.isoformat())
                                )
                        bparts = birthday_month_day(memory.get_fact("birthday"))
                        if bparts:
                            month, day = bparts
                            for year in (last_active.year, today.year):
                                if month == 2 and day == 29 and not calendar.isleap(year):
                                    occasion_date = _date(year, 2, 28)
                                else:
                                    occasion_date = _date(year, month, day)
                                if last_active < occasion_date < today:
                                    self._missed_special_days.append(
                                        ("your birthday", occasion_date.isoformat())
                                    )
                                    break
                        from content.friendship import parse_first_met

                        met = parse_first_met(memory.get_fact("first_met"))
                        if met is not None:
                            for year in (last_active.year, today.year):
                                try:
                                    occasion_date = _date(year, met.month, met.day)
                                except ValueError:
                                    occasion_date = _date(year, 2, 28)
                                if last_active < occasion_date < today:
                                    self._missed_special_days.append(
                                        ("our anniversary", occasion_date.isoformat())
                                    )
                                    break
                    memory.set_fact("last_active_date", today.isoformat())
                except Exception:
                    pass

                if not line:
                    stored_met = memory.get_fact("first_met")
                    if is_met_anniversary_today(stored_met):
                        years = friendship_years(stored_met)
                        if years is not None and years >= 1:
                            name = None
                            if hasattr(self, "pick_user_name"):
                                name = self.pick_user_name()
                            elif hasattr(self, "chat_user_label"):
                                name = self.chat_user_label()
                            duration = format_friendship_duration(stored_met) or (
                                "1 year" if years == 1 else f"{years} years"
                            )
                            line = pick_met_anniversary_line(
                                dlg_local.MET_ANNIVERSARY_LINES,
                                years=years,
                                name=name,
                                duration=duration,
                            )
            if not line and getattr(self, "_special_days_enabled", True):
                from content.special_days import pick_special_day_line

                line = pick_special_day_line()
            if not line:
                line = pick_startup_line(
                    self.get_mood() if hasattr(self, "get_mood") else None,
                    self.get_mood_intensity() if hasattr(self, "get_mood_intensity") else 0.0,
                )
            self.speak(line)
        finally:
            self._startup_complete = True
            if getattr(self, "_pets_spawn_at_startup", False) and hasattr(
                self, "_spawn_startup_pets"
            ):
                try:
                    self.root.after(0, self._spawn_startup_pets)
                except tk.TclError:
                    pass

    def _can_initiate_spontaneous_speech(self):
        """Return whether Kinito may ask questions or perform idle actions unprompted."""
        return (
            self._startup_complete
            and self._allow_random_questions
            and not getattr(self, "_focus_mode", False)
            and not self._player_sounds_muted()
            and not self._is_game_active()
            and not self.moving
            and not self._is_busy_with_speech()
        )

    def toggle_focus(self):
        """Toggle quiet focus mode: roam and animate only, no speech or features."""
        if self._focus_mode:
            self._focus_mode = False
            if hasattr(self, "_clear_focus_timer"):
                self._clear_focus_timer()
            self.speak(dlg.pick_line(dlg.FOCUS_OFF_LINES), skip_ai=True)
            return

        if hasattr(self, "note_user_attention"):
            self.note_user_attention(interrupt=True)
        self.interrupt_speech()
        self.close_speech_bubble()
        self.end_hug()
        if hasattr(self, "_stop_fancy_idle"):
            self._stop_fancy_idle()
        if hasattr(self, "_stop_dizzy_reaction"):
            self._stop_dizzy_reaction()
        self.hide_screen_glitch()
        self.hide_blue_screen()
        if hasattr(self, "_ensure_single_game_window"):
            self._ensure_single_game_window()
        if hasattr(self, "_ensure_single_paint_window"):
            self._ensure_single_paint_window()
        self.close_camera()
        self.close_browser()
        self._focus_mode = True
        self.speak(
            dlg.pick_line(dlg.FOCUS_ON_LINES),
            skip_ai=True,
            allow_in_focus=True,
        )

    @staticmethod
    def _windows_virtual_screen_rect():
        """Return (x, y, width, height) for the Windows virtual desktop, if available."""
        if sys.platform != "win32":
            return None
        try:
            import ctypes

            user32 = ctypes.windll.user32
            x = user32.GetSystemMetrics(76)  # SM_XVIRTUALSCREEN
            y = user32.GetSystemMetrics(77)  # SM_YVIRTUALSCREEN
            width = user32.GetSystemMetrics(78)  # SM_CXVIRTUALSCREEN
            height = user32.GetSystemMetrics(79)  # SM_CYVIRTUALSCREEN
            if width <= 0 or height <= 0:
                return None
            return x, y, width, height
        except (OSError, AttributeError, ValueError):
            return None

    def _query_virtual_screen_rect(self):
        """Return the combined virtual screen as (x, y, width, height)."""
        rect = self._windows_virtual_screen_rect()
        if rect is not None:
            return rect

        self.root.update_idletasks()
        x = self.root.winfo_vrootx()
        y = self.root.winfo_vrooty()
        width = self.root.winfo_vrootwidth()
        height = self.root.winfo_vrootheight()
        if width > 1 and height > 1:
            return x, y, width, height

        return 0, 0, self.root.winfo_screenwidth(), self.root.winfo_screenheight()

    def _query_primary_screen_rect(self):
        """Return the primary monitor as (x, y, width, height) for centering UI."""
        from kinito.window_targets import primary_monitor_rect

        try:
            fallback = (
                0,
                0,
                int(self.root.winfo_screenwidth()),
                int(self.root.winfo_screenheight()),
            )
        except tk.TclError:
            fallback = (0, 0, 1920, 1080)
        return primary_monitor_rect(fallback=fallback)

    def get_screen_bounds(self, window_w=None, window_h=None):
        """Return (min_x, min_y, max_x, max_y) for keeping a window on the virtual screen."""
        if window_w is None or window_h is None:
            measured_w, measured_h = self._window_screen_size()
            if window_w is None:
                window_w = measured_w
            if window_h is None:
                window_h = measured_h

        vroot_x, vroot_y, vroot_w, vroot_h = self._query_virtual_screen_rect()
        margin = self.SCREEN_EDGE_MARGIN

        min_x = vroot_x + margin
        min_y = vroot_y + margin
        max_x = vroot_x + vroot_w - window_w - margin
        max_y = vroot_y + vroot_h - window_h - margin
        return (
            min_x,
            min_y,
            max(min_x, max_x),
            max(min_y, max_y),
        )

    def _is_within_screen_bounds(self, x, y, bounds=None):
        """Return True when (*x*, *y*) lies inside the clamped desktop bounds."""
        if bounds is None:
            bounds = self.get_screen_bounds()
        min_x, min_y, max_x, max_y = bounds
        return min_x <= x <= max_x and min_y <= y <= max_y

    def _sprite_scale_for_dpi(self, dpi: int) -> float:
        """Return a draw scale for *dpi* (kept for tests / optional callers)."""
        base = float(getattr(self, "SPRITE_BASE_DPI", 96) or 96)
        return max(0.75, min(2.5, float(dpi) / base))

    def _build_tk_sprites(self, scale: float) -> None:
        """(Re)build all Tk PhotoImages from PIL masters at *scale*."""
        scale = float(scale)
        self._sprite_draw_scale = scale
        fallback = getattr(self, "_sprite_fallback_path", sprite_path_normal)

        def photo(img):
            return _photo_from_pil(img, scale)

        self.tk_img_normal = photo(self.img_normal)
        self.tk_img_crouching = photo(self.img_crouching)
        self._standing_look_sprites = _load_look_around_sprites(
            list_standing_sprite_paths(crouch=False),
            default_path=sprite_path_normal,
            fallback=fallback,
            scale=scale,
        )
        self._crouching_look_sprites = _load_look_around_sprites(
            list_standing_sprite_paths(crouch=True),
            default_path=sprite_path_crouching,
            fallback=fallback,
            scale=scale,
        )
        self._standing_dir_sprites = _load_direction_sprites(
            list_standing_sprite_paths(crouch=False),
            fallback=fallback,
            center_image=self.img_normal,
            scale=scale,
        )
        self._crouching_dir_sprites = _load_direction_sprites(
            list_standing_sprite_paths(crouch=True),
            fallback=fallback,
            center_image=self.img_crouching,
            scale=scale,
        )
        self.tk_img_idle = photo(self.img_idle)
        self.tk_img_idle_glasses = photo(self.img_idle_glasses)
        self.tk_img_magic = photo(self.img_magic)
        self.tk_img_magic_2 = photo(self.img_magic_2)
        self.tk_img_dizzy = photo(self.img_dizzy)
        self.tk_img_dizzy_2 = photo(self.img_dizzy_2)
        self.tk_img_dizzy_3 = photo(self.img_dizzy_3)
        self._reading_variants = self._build_reading_variants(
            sprites_reading_directory,
            prefix="Idle",
            default_center=self.img_idle,
            fallback=fallback,
            scale=scale,
        )
        self._reading_glasses_variants = self._build_reading_variants(
            sprites_reading_glasses_directory,
            prefix="IdleGlasses",
            default_center=self.img_idle_glasses,
            fallback=fallback,
            scale=scale,
        )
        default_reading = self._pick_reading_variant(self._reading_variants)
        default_glasses = self._pick_reading_variant(self._reading_glasses_variants)
        self._reading_dir_sprites = (
            default_reading["dir"] if default_reading else {"center": self.tk_img_idle}
        )
        self._reading_glasses_dir_sprites = (
            default_glasses["dir"]
            if default_glasses
            else {"center": self.tk_img_idle_glasses}
        )
        self._reading_sprites = (
            default_reading["scan"]
            if default_reading
            else _reading_scan_sprites(self.tk_img_idle, self._reading_dir_sprites)
        )
        self._reading_page_sprites = (
            default_reading["pages"]
            if default_reading
            else (photo(self.img_idle_page), photo(self.img_idle_page_2))
        )
        self._reading_glasses_sprites = (
            default_glasses["scan"]
            if default_glasses
            else _reading_scan_sprites(
                self.tk_img_idle_glasses, self._reading_glasses_dir_sprites
            )
        )
        self._reading_glasses_page_sprites = (
            default_glasses["pages"]
            if default_glasses
            else (
                photo(self.img_idle_glasses_page),
                photo(self.img_idle_glasses_page_2),
            )
        )
        self._magician_sprites = (self.tk_img_magic, self.tk_img_magic_2)
        self._magician_frame = 0
        self._dizzy_sprites = (
            self.tk_img_dizzy,
            self.tk_img_dizzy_2,
            self.tk_img_dizzy_3,
        )
        self._dizzy_frame = 0
        self.tk_img_surf_left = photo(
            MovementMixin._flatten_sprite_on_white(self.img_surf_left)
        )
        self.tk_img_surf_right = photo(
            MovementMixin._flatten_sprite_on_white(self.img_surf_right)
        )
        self.tk_img_sleep = photo(self.img_sleep)
        self.tk_img_sleep3 = photo(self.img_sleep3)
        self.tk_img_sleep2 = photo(self.img_sleep2)
        self.tk_img_sleep1 = photo(self.img_sleep1)
        self.tk_img_sleep_peaking = photo(self.img_sleep_peaking)
        self.tk_img_talking = photo(self.img_talking)
        self.tk_img_talking2 = photo(self.img_talking2)
        self.tk_img_thinking = photo(self.img_thinking)
        self.tk_img_thinking2 = photo(self.img_thinking2)
        self._hug_sprites = tuple(photo(image) for image in self.img_hug_frames)
        self.tk_img_hug = self._hug_sprites[0]
        self.tk_img_hug2 = self._hug_sprites[-1]
        self._hug_frame = 0
        self.tk_img_hand_left = photo(self.img_hand_left)
        self.tk_img_hand_right = photo(self.img_hand_right)
        self.tk_img_drag_left = photo(self.img_drag_left)
        self.tk_img_drag_right = photo(self.img_drag_right)
        self.tk_img_blush_left = photo(self.img_blush_left)
        self.tk_img_blush_right = photo(self.img_blush_right)
        self.tk_img_blush_down = photo(self.img_blush_down)
        cache = getattr(self, "_surf_render_cache", None)
        if isinstance(cache, dict):
            cache.clear()
        self._surf_tk_image = None

    def _build_reading_variants(
        self, directory, *, prefix, default_center, fallback, scale
    ):
        """Build {color: {"dir", "scan", "pages"}} from color-variant folders.

        Each subfolder of *directory* (e.g. ``IdleBlue``) is one book color;
        top-level files form the unnamed default variant. Missing sprites
        inherit *default_center* / the shared fallback like before.
        """

        def photo(img):
            return _photo_from_pil(img, scale)

        variants = {}
        for color, stems in list_reading_color_variants(directory).items():
            center_stem = prefix
            center_path = stems.get(center_stem)
            center_img = (
                _open_sprite(center_path, fallback) if center_path else default_center
            )
            dir_sprites = {"center": photo(center_img)}
            for stem, path in stems.items():
                direction = reading_direction_from_stem(stem)
                if direction is None or direction == "center":
                    continue
                dir_sprites[direction] = photo(_open_sprite(path, fallback))
            scan = _reading_scan_sprites(photo(center_img), dir_sprites)
            page_paths = [
                stems[s]
                for s in sorted(stems)
                if s.startswith(prefix) and s[len(prefix) :] in ("Page", "Page2")
            ]
            pages = tuple(photo(_open_sprite(p, fallback)) for p in page_paths[:2])
            variants[color or "default"] = {
                "dir": dir_sprites,
                "scan": scan,
                "pages": pages,
            }
        return variants

    @staticmethod
    def _pick_reading_variant(variants):
        """Prefer the Green variant (book's original color), then default."""
        if not variants:
            return None
        return (
            variants.get("Green")
            or variants.get("default")
            or variants[next(iter(sorted(variants)))]
        )

    def _sprite_pixel_size(self) -> tuple[int, int]:
        """Return the on-screen sprite size in pixels (DPI-scaled)."""
        img = getattr(self, "img_normal", None)
        scale = float(getattr(self, "_sprite_draw_scale", 1.0) or 1.0)
        sprite_w = int(round(int(getattr(img, "width", 0) or 0) * scale))
        sprite_h = int(round(int(getattr(img, "height", 0) or 0) * scale))
        panel = getattr(self, "panel", None)
        if panel is not None:
            try:
                req_w = int(panel.winfo_reqwidth() or 0)
                req_h = int(panel.winfo_reqheight() or 0)
                if req_w > 1:
                    sprite_w = max(sprite_w, req_w)
                if req_h > 1:
                    sprite_h = max(sprite_h, req_h)
            except tk.TclError:
                pass
        return max(sprite_w, 1), max(sprite_h, 1)
    def _expected_assistant_window_size(self) -> tuple[int, int]:
        """Return the client size the pet window should keep (sprite ± controls)."""
        width, height = self._sprite_pixel_size()
        if getattr(self, "_assistant_controls_extended", False) and hasattr(
            self, "_assistant_controls_window_height"
        ):
            try:
                height = max(int(self._assistant_controls_window_height()), height)
            except (TypeError, ValueError, tk.TclError):
                pass
        return width, height

    def _is_motion_busy(self) -> bool:
        """Return True while drag/throw/surf should not fight size or void recovery."""
        return bool(
            getattr(self, "is_dragging", False)
            or getattr(self, "_throwing", False)
            or getattr(self, "moving", False)
        )

    def _ensure_consistent_window_scale(self) -> None:
        """Pin the client size to the authored sprite size (no per-monitor rescale)."""
        if not getattr(self, "_running", True) or getattr(self, "_fixing_display_scale", False):
            return
        try:
            if not self.root.winfo_exists():
                return
        except tk.TclError:
            return

        from kinito.dpi import force_window_client_size, toplevel_hwnd, window_dpi

        hwnd = toplevel_hwnd(self.root)
        self._last_window_dpi = window_dpi(hwnd)

        # Never resize mid-drag/surf/throw — causes flicker + snaps.
        if self._is_motion_busy():
            return

        expected_w, expected_h = self._expected_assistant_window_size()
        try:
            self.root.update_idletasks()
            cur_w = max(int(self.root.winfo_width()), 1)
            cur_h = max(int(self.root.winfo_height()), 1)
        except (tk.TclError, TypeError, ValueError):
            return

        tol_w = max(8, expected_w // 10)
        tol_h = max(8, expected_h // 10)
        if abs(cur_w - expected_w) <= tol_w and abs(cur_h - expected_h) <= tol_h:
            return

        self._fixing_display_scale = True
        try:
            force_window_client_size(self.root, expected_w, expected_h, move=False)
        finally:
            self._fixing_display_scale = False

    def get_current_monitor_bounds(self, window_w=None, window_h=None, x=None, y=None):
        """Return origin bounds for the monitor under the window center.

        Useful for floor friction / landing checks. Movement clamping uses the
        union of all monitors via :meth:`clamp_position` instead.
        """
        from kinito.window_targets import monitor_rect_for_point, origin_bounds_on_rect

        if window_w is None or window_h is None:
            measured_w, measured_h = self._window_screen_size()
            if window_w is None:
                window_w = measured_w
            if window_h is None:
                window_h = measured_h
        if x is None:
            x = getattr(self, "x", 0)
        if y is None:
            y = getattr(self, "y", 0)
        cx = float(x) + float(window_w) * 0.5
        cy = float(y) + float(window_h) * 0.5
        rect = monitor_rect_for_point(cx, cy)
        return origin_bounds_on_rect(
            window_w,
            window_h,
            rect,
            margin=self.SCREEN_EDGE_MARGIN,
        )

    def _is_position_on_a_monitor(self, x, y, window_w=None, window_h=None) -> bool:
        """Return True when the window center sits on some real display."""
        from kinito.window_targets import window_center_on_any_monitor

        if window_w is None or window_h is None:
            measured_w, measured_h = self._window_screen_size()
            if window_w is None:
                window_w = measured_w
            if window_h is None:
                window_h = measured_h
        return window_center_on_any_monitor(x, y, window_w, window_h)

    def clamp_position_to_monitor(self, x, y):
        """Clamp onto the visible desktop (alias of :meth:`clamp_position`)."""
        return self.clamp_position(x, y)

    def _window_screen_size(self):
        """Measure the assistant window size in screen pixels."""
        self.root.update_idletasks()
        sprite_w, sprite_h = self._sprite_pixel_size()
        # Prefer designed sprite size when winfo_* is DPI-inflated after a
        # monitor hop; otherwise clamp/center math uses the stretched size.
        try:
            measured_w = max(
                int(self.root.winfo_width()),
                int(self.root.winfo_reqwidth()),
                1,
            )
            measured_h = max(
                int(self.root.winfo_height()),
                int(self.root.winfo_reqheight()),
                1,
            )
        except (tk.TclError, TypeError, ValueError):
            return sprite_w, sprite_h

        if getattr(self, "_assistant_controls_extended", False) and hasattr(
            self, "_assistant_controls_window_height"
        ):
            try:
                sprite_h = max(sprite_h, int(self._assistant_controls_window_height()))
            except (TypeError, ValueError, tk.TclError):
                pass

        if measured_w > sprite_w * 1.35 or measured_h > sprite_h * 1.35:
            return sprite_w, sprite_h
        return max(measured_w, sprite_w), max(measured_h, sprite_h)

    def _place_at_screen_center(self):
        """Position the friend at screen center, then reveal after a short delay."""
        if not self._running:
            return
        self.root.update_idletasks()
        self.root.update()
        self.x, self.y = self.center_position_on_screen()
        self.root.geometry(f"+{self.x}+{self.y}")
        self.root.after(self.STARTUP_REVEAL_DELAY_MS, self._reveal_startup_window)

    def _reveal_startup_window(self):
        """Show the assistant after startup positioning has settled."""
        if not self._running:
            return
        try:
            self.root.deiconify()
            self._keep_assistant_on_top()
        except tk.TclError:
            pass

    def _keep_assistant_on_top(self):
        """Re-assert always-on-top so Kinito stays above other windows."""
        if not getattr(self, "_running", True):
            return
        try:
            if not self.root.winfo_exists():
                return
            self.root.wm_attributes("-topmost", True)
            self.root.lift()
            self._force_window_topmost(self.root)
            if (
                self._has_active_speech_bubble()
                and getattr(self, "_speech_bubble_ready", False)
            ):
                bubble = getattr(self, "speech_bubble", None)
                if bubble is not None and bubble.winfo_exists():
                    bubble.wm_attributes("-topmost", True)
                    bubble.lift()
                    self._force_window_topmost(bubble)
            nudge = getattr(self, "_nudge_popup", None)
            if nudge is not None:
                try:
                    if nudge.winfo_exists():
                        nudge.wm_attributes("-topmost", True)
                        nudge.lift()
                        self._force_window_topmost(nudge)
                except tk.TclError:
                    pass
            # Screen effects must stay above Kinito/bubble among topmost peers.
            if hasattr(self, "_raise_screen_effect_overlays"):
                self._raise_screen_effect_overlays()
        except tk.TclError:
            pass

    @staticmethod
    def _force_window_topmost(window) -> None:
        """On Windows, restack *window* as TOPMOST without stealing focus."""
        if sys.platform != "win32":
            return
        try:
            import ctypes

            hwnd = int(window.winfo_id())
            parent = ctypes.windll.user32.GetParent(hwnd)
            if parent:
                hwnd = parent
            hwnd_topmost = -1
            swp_nomove = 0x0002
            swp_nosize = 0x0001
            swp_noactivate = 0x0010
            ctypes.windll.user32.SetWindowPos(
                hwnd,
                hwnd_topmost,
                0,
                0,
                0,
                0,
                swp_nomove | swp_nosize | swp_noactivate,
            )
        except (OSError, AttributeError, ValueError, TypeError, tk.TclError):
            pass

    def clamp_position(self, x, y, *, vx=None, vy=None, target=None):
        """Hybrid clamp for multi-monitor desktops.

        - Dragging: virtual-desktop fence only (smooth seams; void fix on release).
        - Throw / surf: allow brief transit through gaps when heading toward
          another monitor; bounce on dead-end voids (e.g. off a short screen).
        - Idle recovery (:meth:`ensure_on_screen`): hard center-on-monitor clamp.
        """
        # Stable sprite size while moving — winfo_* flickers across DPI hops.
        if self._is_motion_busy():
            window_w, window_h = self._sprite_pixel_size()
        else:
            window_w, window_h = self._window_screen_size()
        min_x, min_y, max_x, max_y = self.get_screen_bounds(window_w, window_h)

        def _virtual_fence(px, py):
            return (
                max(min_x, min(int(px), max_x)),
                max(min_y, min(int(py), max_y)),
            )

        if getattr(self, "is_dragging", False):
            return _virtual_fence(x, y)

        from kinito.window_targets import clamp_origin_for_movement

        if vx is None and getattr(self, "_throwing", False):
            vx = float(getattr(self, "_throw_vx", 0.0) or 0.0)
            vy = float(getattr(self, "_throw_vy", 0.0) or 0.0)
        if target is None:
            target = getattr(self, "_move_target", None)
        cx, cy = clamp_origin_for_movement(
            x,
            y,
            window_w,
            window_h,
            vx=float(vx or 0.0),
            vy=float(vy or 0.0),
            target=target,
            margin=self.SCREEN_EDGE_MARGIN,
        )
        return _virtual_fence(cx, cy)

    def _cancel_periodic_timers(self):
        """Stop recurring ``after`` loops (bubble follow, screen watch, camera frames)."""
        for attr in (
            "_bubble_position_timer",
            "_screen_bounds_timer",
            "_camera_frame_timer",
            "_camera_comment_timer",
            "_pet_tick_timer",
            "_reminder_tick_timer",
            "_focus_timer_tick_timer",
            "_throw_after_id",
            "_ai_generation_timer",
            "_ai_delivery_timer",
        ):
            cancel_after(self.root, self, attr)
        if hasattr(self, "_stop_mouse_attention"):
            self._stop_mouse_attention()
        if hasattr(self, "_clear_drag_sprite_state"):
            self._clear_drag_sprite_state()
        else:
            cancel_after(self.root, self, "_drag_idle_timer")
            cancel_after(self.root, self, "_drag_wiggle_timer")

    def ensure_on_screen(self):
        """Reposition the assistant if it drifted into a virtual-desktop void."""
        if not self._running or self._is_motion_busy():
            return

        self.root.update_idletasks()
        x = self.root.winfo_rootx()
        y = self.root.winfo_rooty()
        tracked_x = getattr(self, "x", x)
        tracked_y = getattr(self, "y", y)

        if not self._is_position_on_a_monitor(tracked_x, tracked_y):
            target_x, target_y = tracked_x, tracked_y
        elif not self._is_position_on_a_monitor(x, y):
            target_x, target_y = x, y
        else:
            return

        clamped_x, clamped_y = self.clamp_position(target_x, target_y)
        if clamped_x == x and clamped_y == y:
            self.x, self.y = clamped_x, clamped_y
            return

        self.x, self.y = clamped_x, clamped_y
        self.root.geometry(f"+{clamped_x}+{clamped_y}")
        if self._has_active_speech_bubble():
            self.position_speech_bubble()

    def _watch_screen_geometry(self):
        """Keep Kinito on-screen and on top when the desktop layout changes."""
        self._screen_bounds_timer = None
        if not getattr(self, "_running", True):
            return
        try:
            if not self.root.winfo_exists():
                return
        except tk.TclError:
            return
        try:
            current = self._query_virtual_screen_rect()
            self._last_virtual_screen_rect = current
            self._ensure_consistent_window_scale()
            self.ensure_on_screen()
            self._keep_assistant_on_top()
        except tk.TclError:
            pass
        schedule_after(
            self.root,
            self,
            "_screen_bounds_timer",
            self.SCREEN_BOUNDS_WATCH_MS,
            self._watch_screen_geometry,
        )

    def center_position_on_screen(self):
        """Return the top-left that centers the assistant on the primary monitor."""
        window_w, window_h = self._window_screen_size()
        return self._centered_origin_on_primary(window_w, window_h)

    def _centered_origin_on_primary(self, window_w: int, window_h: int) -> tuple[int, int]:
        """Return top-left coords that center a *window_w*×*window_h* on the primary monitor."""
        from kinito.window_targets import centered_origin_on_rect

        return centered_origin_on_rect(
            window_w,
            window_h,
            self._query_primary_screen_rect(),
        )

    def random_position_on_screen(self):
        """Pick a random position fully visible on some real monitor."""
        from kinito.window_targets import random_fully_visible_origin

        window_w, window_h = self._window_screen_size()
        return random_fully_visible_origin(
            window_w,
            window_h,
            margin=self.SCREEN_EDGE_MARGIN,
        )

    def toggle_pause(self):
        """Switch between sleep (paused) and awake state."""
        if self.paused:
            self.unpause()
        else:
            self.pause()

    def _cancel_auto_wake_timer(self):
        """Cancel a scheduled spontaneous wake-up."""
        if getattr(self, "_auto_wake_timer", None) is not None:
            try:
                self.root.after_cancel(self._auto_wake_timer)
            except (tk.TclError, ValueError):
                pass
            self._auto_wake_timer = None

    def pause(self, *, spontaneous=False):
        """Enter sleep mode with a nap line and sleep sprites."""
        self._cancel_auto_wake_timer()
        if hasattr(self, "on_sleep_start"):
            self.on_sleep_start(spontaneous=spontaneous)
        from content.mood_lines import PAUSE_BY_MOOD, lines_for_mood

        mood = self.get_mood() if hasattr(self, "get_mood") else None
        intensity = self.get_mood_intensity() if hasattr(self, "get_mood_intensity") else 0.0
        mood_lines = lines_for_mood(PAUSE_BY_MOOD, mood) if mood else None
        self.speak(
            dlg.pick_line_for_mood(dlg.PAUSE_LINES, mood=mood, intensity=intensity, mood_lines=mood_lines)
        )
        self.paused = True
        self._last_sleep_talk_at = time.monotonic()
        if spontaneous:
            delay_ms = random.randint(*self.AUTO_WAKE_NAP_SECONDS) * 1000
            self._auto_wake_timer = self.root.after(delay_ms, self._wake_from_spontaneous_nap)

    def _wake_from_spontaneous_nap(self):
        """Wake up after an idle nap if still sleeping."""
        self._auto_wake_timer = None
        if self.paused and self._running:
            self.unpause(spontaneous=True)

    def unpause(self, *, spontaneous=False):
        """Leave sleep mode and restore the normal sprite."""
        self._cancel_auto_wake_timer()
        self.paused = False
        self.change_sprite(self.tk_img_normal)
        if hasattr(self, "on_wake"):
            self.on_wake(spontaneous=spontaneous)
        from content.mood_lines import UNPAUSE_BY_MOOD, lines_for_mood

        mood = self.get_mood() if hasattr(self, "get_mood") else None
        intensity = self.get_mood_intensity() if hasattr(self, "get_mood_intensity") else 0.0
        mood_lines = lines_for_mood(UNPAUSE_BY_MOOD, mood) if mood else None
        self.speak(
            dlg.pick_line_for_mood(
                dlg.UNPAUSE_LINES, mood=mood, intensity=intensity, mood_lines=mood_lines
            )
        )

    def show_credits(self):
        """Show attribution for KinitoPET, the template repo, and third-party assets."""
        from content.credits import CREDITS_TEXT

        self.speak(
            CREDITS_TEXT,
            long_bubble=True,
            allow_in_focus=True,
            preserve_sprite=True,
        )

    def say_goodbye(self):
        """Shut down features, speak a farewell, then quit the application."""
        self._cancel_periodic_timers()
        self._cancel_auto_wake_timer()
        if hasattr(self, "_clear_reminder"):
            self._clear_reminder()
        if hasattr(self, "_clear_focus_timer"):
            self._clear_focus_timer()
        if hasattr(self, "stop_background_music"):
            self.stop_background_music()
        self.close_camera()
        self.close_browser()
        if hasattr(self, "_stop_pets"):
            self._stop_pets()
        self._ensure_single_game_window()
        if hasattr(self, "_ensure_single_paint_window"):
            self._ensure_single_paint_window()
        self.end_hug()
        self.hide_screen_glitch()
        self.hide_blue_screen()
        self._restore_cursor_on_exit()
        line = pick_goodbye_line(
            self.get_mood() if hasattr(self, "get_mood") else None,
            self.get_mood_intensity() if hasattr(self, "get_mood_intensity") else 0.0,
        )

        def run_goodbye():
            self.speak(line, show_bubble=True, wait_for_tts=True, allow_in_focus=True)
            self._running = False
            delay = self._bubble_close_delay_after_tts(line) + self.GOODBYE_QUIT_EXTRA_MS
            self.root.after(delay, self._quit_app)

        threading.Thread(target=run_goodbye, daemon=True).start()

    def _quit_app(self):
        """Close the speech bubble and destroy the Tk root."""
        self._running = False
        self.close_speech_bubble()
        try:
            self.root.quit()
            self.root.destroy()
        except tk.TclError:
            pass

    def _on_destroy(self, event=None):
        """Clean up camera, browser, and love bubble when the root window closes."""
        if event is not None and event.widget is not self.root:
            return
        self._running = False
        self._cancel_periodic_timers()
        self._cancel_auto_wake_timer()
        if hasattr(self, "_cancel_bubble_close_timer"):
            self._cancel_bubble_close_timer()
        if hasattr(self, "_clear_reminder"):
            self._clear_reminder()
        if hasattr(self, "_clear_focus_timer"):
            self._clear_focus_timer()
        if hasattr(self, "stop_background_music"):
            self.stop_background_music()
        self.close_camera()
        self.close_browser()
        if hasattr(self, "_stop_pets"):
            self._stop_pets()
        self._ensure_single_game_window()
        if hasattr(self, "_ensure_single_paint_window"):
            self._ensure_single_paint_window()
        if hasattr(self, "_close_all_sticky_notes"):
            self._close_all_sticky_notes()
        self.end_hug()
        self.hide_screen_glitch()
        self.hide_blue_screen()
        self._restore_cursor_on_exit()

    def _start_worker_threads(self):
        """Start movement, idle animation, and speech-bubble position update loops."""
        if self._workers_started:
            return
        self._workers_started = True
        threading.Thread(target=self.smooth_movement, daemon=True).start()
        threading.Thread(target=self.idle_animation, daemon=True).start()
        schedule_after(
            self.root,
            self,
            "_bubble_position_timer",
            100,
            self._update_speech_bubble_position,
        )
        schedule_after(
            self.root,
            self,
            "_screen_bounds_timer",
            self.SCREEN_BOUNDS_WATCH_MS,
            self._watch_screen_geometry,
        )

    def _submit_audio_task(self, fn) -> None:
        """Run *fn* on the dedicated audio worker — mixer calls can block."""
        worker = getattr(self, "_audio_worker", None)
        if worker is None or not worker.is_alive():
            self._audio_queue = queue.Queue()
            worker = threading.Thread(target=self._audio_worker_loop, daemon=True)
            self._audio_worker = worker
            worker.start()
        self._audio_queue.put(fn)

    def _audio_worker_loop(self) -> None:
        """Execute queued audio tasks; a wedged device must not stall the UI."""
        while True:
            fn = self._audio_queue.get()
            if fn is None:
                return
            try:
                fn()
            except Exception:
                pass

    def _ensure_mixer(self):
        """Initialize pygame mixer once with enough channels for music + SFX."""
        if not pygame.mixer.get_init():
            pygame.mixer.init()
            pygame.mixer.set_num_channels(12)

    def stop_background_music(self):
        """Stop any MP3 currently playing on the pygame music channel."""

        def _stop():
            try:
                if pygame.mixer.get_init():
                    pygame.mixer.music.stop()
            except pygame.error:
                pass

        self._submit_audio_task(_stop)
        if hasattr(self, "_on_background_music_stopped"):
            self._on_background_music_stopped()

    def stop_speech_accompaniment_music(self):
        """Stop poem/fancy background music once Kinito has finished speaking."""
        if not getattr(self, "_speech_accompaniment_active", False):
            return
        self._speech_accompaniment_active = False

        def _stop():
            try:
                if pygame.mixer.get_init():
                    pygame.mixer.music.stop()
            except pygame.error:
                pass

        self._submit_audio_task(_stop)

    def fade_speech_accompaniment_music(self, fade_ms):
        """Fade out poem/fancy background music instead of cutting it off."""
        if not getattr(self, "_speech_accompaniment_active", False):
            return
        self._speech_accompaniment_active = False

        def _fade():
            try:
                if pygame.mixer.get_init():
                    pygame.mixer.music.fadeout(int(fade_ms))
            except pygame.error:
                pass

        self._submit_audio_task(_fade)

    def _player_sounds_muted(self) -> bool:
        """True when Player Focus is on and the music player window is open."""
        check = getattr(self, "_player_focus_active", None)
        return callable(check) and bool(check())

    def toggle_sound_effects(self):
        """Enable or disable UI/game sound effects (speech TTS stays separate)."""
        from content import dialogue as dlg

        self._sound_effects_enabled = not getattr(self, "_sound_effects_enabled", True)
        if hasattr(self, "_persist_settings"):
            self._persist_settings()
        lines = (
            dlg.SOUND_EFFECTS_ON_LINES
            if self._sound_effects_enabled
            else dlg.SOUND_EFFECTS_OFF_LINES
        )
        self.speak(dlg.pick_line(lines), skip_ai=True)

    def get_sfx_volume(self) -> int:
        """Return the current master sound-effects volume in 0–100."""
        from kinito.settings_store import clamp_sfx_volume

        return clamp_sfx_volume(getattr(self, "_sfx_volume", 100))

    def get_sfx_channel_volume(self, channel_id: str) -> int:
        """Return one channel's volume (0–100); missing entries use the channel default."""
        from kinito.settings_store import clamp_sfx_volume
        from kinito.sfx_channels import SFX_CHANNEL_IDS, channel_default_volume

        if channel_id not in SFX_CHANNEL_IDS:
            return 100
        volumes = getattr(self, "_sfx_channel_volumes", None) or {}
        return clamp_sfx_volume(
            volumes.get(channel_id, channel_default_volume(channel_id))
        )

    def offer_sfx_volume_menu(self) -> None:
        """Open the SFX volume submenu (all sounds + per-effect entries)."""
        from content import dialogue as dlg

        self._sfx_volume_edit_channel = None
        self.speak(dlg.SFX_VOLUME_MENU_QUESTION, 45, True, skip_ai=True)

    def offer_sfx_volume_picker(self, channel_id: str | None = None) -> None:
        """Ask Soft/Normal/Loud for the master bus or one *channel_id*."""
        from content import dialogue as dlg
        from kinito.sfx_channels import channel_label

        self._sfx_volume_edit_channel = channel_id
        if channel_id:
            volume = self.get_sfx_channel_volume(channel_id)
            self.speak(
                dlg.SFX_CHANNEL_VOLUME_QUESTION.format(
                    label=channel_label(channel_id),
                    volume=volume,
                ),
                45,
                True,
                skip_ai=True,
            )
            return
        volume = self.get_sfx_volume()
        self.speak(
            dlg.SFX_VOLUME_QUESTION.format(volume=volume),
            45,
            True,
            skip_ai=True,
        )

    def set_sfx_volume(self, volume: int) -> None:
        """Set and persist master sound-effects volume, then confirm aloud."""
        from content import dialogue as dlg
        from kinito.settings_store import clamp_sfx_volume

        self._sfx_volume = clamp_sfx_volume(volume)
        self._sfx_volume_edit_channel = None
        if hasattr(self, "_persist_settings"):
            self._persist_settings()
        self.speak(
            dlg.pick_line(dlg.SFX_VOLUME_SET_LINES).format(volume=self._sfx_volume),
            skip_ai=True,
        )

    def set_sfx_channel_volume(self, channel_id: str, volume: int) -> None:
        """Set and persist one SFX channel volume, preview, then confirm aloud."""
        from content import dialogue as dlg
        from kinito.settings_store import clamp_sfx_volume
        from kinito.sfx_channels import channel_by_id, channel_label

        channel = channel_by_id(channel_id)
        if channel is None:
            return
        clamped = clamp_sfx_volume(volume)
        volumes = dict(getattr(self, "_sfx_channel_volumes", {}) or {})
        volumes[channel_id] = clamped
        self._sfx_channel_volumes = volumes
        self._sfx_volume_edit_channel = None
        if hasattr(self, "_persist_settings"):
            self._persist_settings()
        if channel["kind"] == "sfx":
            self.play_sfx(channel["path"], volume=1.0)
        self.speak(
            dlg.pick_line(dlg.SFX_CHANNEL_VOLUME_SET_LINES).format(
                label=channel_label(channel_id),
                volume=clamped,
            ),
            skip_ai=True,
        )

    def play_sfx(self, file_path, volume=1.0, *, respect_sfx_volume=True):
        """Play a short sound effect without interrupting background music."""
        if not getattr(self, "_sound_effects_enabled", True):
            return
        if getattr(self, "_player_kinito_muted", False):
            return
        if self._player_sounds_muted():
            return
        if not os.path.isfile(file_path):
            return

        def _play():
            try:
                from kinito.sfx_channels import channel_id_for_path

                self._ensure_mixer()
                if not hasattr(self, "_sfx_cache"):
                    self._sfx_cache = {}
                if file_path not in self._sfx_cache:
                    self._sfx_cache[file_path] = pygame.mixer.Sound(file_path)
                sound = self._sfx_cache[file_path]
                effective = float(volume)
                if respect_sfx_volume:
                    effective *= self.get_sfx_volume() / 100.0
                    channel_id = channel_id_for_path(file_path)
                    if channel_id:
                        effective *= self.get_sfx_channel_volume(channel_id) / 100.0
                sound.set_volume(max(0.0, min(1.0, effective)))
                sound.play()
            except (OSError, pygame.error):
                pass

        self._submit_audio_task(_play)

    def play_mp3(self, file_path, volume=1.0, *, speech_accompaniment=False):
        """Play an MP3 file via pygame mixer; silently skip missing or broken files."""
        if speech_accompaniment and (
            self._player_sounds_muted() or getattr(self, "_player_kinito_muted", False)
        ):
            return
        if not os.path.isfile(file_path):
            return
        self._speech_accompaniment_active = bool(speech_accompaniment)

        def _play():
            try:
                from kinito.sfx_channels import channel_id_for_path

                self._ensure_mixer()
                play_volume = float(volume)
                if speech_accompaniment:
                    # Poem / fancy tunes share the SFX master + per-channel dials.
                    play_volume *= self.get_sfx_volume() / 100.0
                    channel_id = channel_id_for_path(file_path)
                    if channel_id:
                        play_volume *= self.get_sfx_channel_volume(channel_id) / 100.0
                pygame.mixer.music.load(file_path)
                pygame.mixer.music.set_volume(max(0.0, min(1.0, play_volume)))
                pygame.mixer.music.play()
            except (OSError, pygame.error):
                pass

        self._submit_audio_task(_play)
