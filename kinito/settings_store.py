"""File-backed settings for toggles that should survive app restarts."""

from __future__ import annotations

import json
import os
import threading
from collections.abc import Iterable
from typing import Any

from kinito.assets import user_media_directory
from kinito.colors import normalize_hex_color
from kinito.memory.store import _write_text_atomic
from kinito.websites import normalize_saved_websites

SETTINGS_VERSION = 1
SETTINGS_FILENAME = "settings.json"

DEFAULT_BOOL_SETTINGS: dict[str, bool] = {
    "screen_effects_enabled": True,
    "ads_enabled": True,
    "ambient_reminders_enabled": True,
    "app_awareness_enabled": True,
    "screen_comments_enabled": True,
    "paint_recall_enabled": True,
    "paint_requests_enabled": True,
    "sticky_notes_recall_enabled": True,
    "kinito_notes_enabled": True,
    "snoring_enabled": True,
    "sleep_talk_enabled": True,
    "sound_effects_enabled": True,
    "window_grab_enabled": True,
    "camera_random_open_enabled": True,
    "pets_enabled": True,
    "pets_spawn_at_startup": False,
    "tts_enabled": True,
    "player_focus_enabled": True,
    "music_comments_enabled": True,
    "music_shuffle": False,
    "special_days_enabled": True,
    "emoji_picker_enabled": True,
    "mood_system_enabled": True,
    "color_guess_voice_enabled": True,
    "trivia_recap_enabled": True,
    "terminal_enabled": True,
    "browser_use_system": True,
    "tetris_grid_enabled": False,
    "battleships_sfx_hit_enabled": True,
    "battleships_sfx_sunk_enabled": True,
    "battleships_sfx_splash_enabled": True,
}

# Integer settings (clamped on load/save).
DEFAULT_INT_SETTINGS: dict[str, int] = {
    "tts_volume": 100,
    "sfx_volume": 100,
    "music_volume": 75,
    "text_size": 10,
    "pets_max_count": 1,
}

# Color settings (#rrggbb); invalid values fall back to the default.
DEFAULT_COLOR_SETTINGS: dict[str, str] = {
    "snake_color": "#22c55e",
    "chat_name_color": "#6a25eb",
    "connect_four_color": "#7c3aed",
    "tic_tac_toe_color": "#7c3aed",
    "battleships_color": "#7c3aed",
    "tetris_color": "rainbow",
}

TTS_VOLUME_MIN = 0
TTS_VOLUME_MAX = 100
TTS_VOLUME_DEFAULT = 100

SFX_VOLUME_MIN = 0
SFX_VOLUME_MAX = 100
SFX_VOLUME_DEFAULT = 100

MUSIC_VOLUME_MIN = 0
MUSIC_VOLUME_MAX = 100
MUSIC_VOLUME_DEFAULT = 75

TEXT_SIZE_MIN = 8
TEXT_SIZE_MAX = 24
TEXT_SIZE_DEFAULT = 10

PETS_MAX_COUNT_MIN = 1
PETS_MAX_COUNT_MAX = 3
PETS_MAX_COUNT_DEFAULT = 1

# Back-compat alias used by older tests/imports.
DEFAULT_SETTINGS = DEFAULT_BOOL_SETTINGS

HIDDEN_MENU_BUTTONS_KEY = "hidden_menu_buttons"
MUSIC_FOLDER_KEY = "music_folder"
SFX_CHANNEL_VOLUMES_KEY = "sfx_channel_volumes"
ACTIVITY_WEIGHTS_KEY = "activity_weights"
OLLAMA_MODEL_KEY = "ollama_model"
CURSOR_STYLE_KEY = "cursor_style"
PET_ENABLED_SPRITES_KEY = "pet_enabled_sprites"
PET_STARTUP_SPRITES_KEY = "pet_startup_sprites"


def clamp_tts_volume(value: int | float) -> int:
    """Clamp TTS volume to the supported 0–100 range."""
    try:
        volume = int(round(float(value)))
    except (TypeError, ValueError):
        return TTS_VOLUME_DEFAULT
    return max(TTS_VOLUME_MIN, min(TTS_VOLUME_MAX, volume))


def clamp_sfx_volume(value: int | float) -> int:
    """Clamp sound-effects volume to the supported 0–100 range."""
    try:
        volume = int(round(float(value)))
    except (TypeError, ValueError):
        return SFX_VOLUME_DEFAULT
    return max(SFX_VOLUME_MIN, min(SFX_VOLUME_MAX, volume))


def clamp_music_volume(value: int | float) -> int:
    """Clamp music volume to the supported 0–100 range."""
    try:
        volume = int(round(float(value)))
    except (TypeError, ValueError):
        return MUSIC_VOLUME_DEFAULT
    return max(MUSIC_VOLUME_MIN, min(MUSIC_VOLUME_MAX, volume))


def clamp_pets_max_count(value: int | float) -> int:
    """Clamp the simultaneous pet count to the supported 1–3 range."""
    try:
        count = int(round(float(value)))
    except (TypeError, ValueError):
        return PETS_MAX_COUNT_DEFAULT
    return max(PETS_MAX_COUNT_MIN, min(PETS_MAX_COUNT_MAX, count))


def clamp_text_size(value: int | float) -> int:
    """Clamp the UI text size to the supported 8–24 range."""
    try:
        size = int(round(float(value)))
    except (TypeError, ValueError):
        return TEXT_SIZE_DEFAULT
    return max(TEXT_SIZE_MIN, min(TEXT_SIZE_MAX, size))


def settings_file_path(directory: str | None = None) -> str:
    """Return the path to the JSON settings file."""
    base = directory or user_media_directory
    return os.path.join(base, SETTINGS_FILENAME)


class SettingsStore:
    """Load and persist assistant settings under gameAssets/userMedia/."""

    def __init__(self, directory: str | None = None) -> None:
        self._directory = directory or user_media_directory
        self._path = settings_file_path(self._directory)
        self._data: dict[str, Any] = self._empty_data()
        self._lock = threading.RLock()
        self.load()

    @staticmethod
    def _empty_data() -> dict[str, Any]:
        return {
            "version": SETTINGS_VERSION,
            **DEFAULT_BOOL_SETTINGS,
            **DEFAULT_INT_SETTINGS,
            **DEFAULT_COLOR_SETTINGS,
            HIDDEN_MENU_BUTTONS_KEY: [],
            MUSIC_FOLDER_KEY: "",
            SFX_CHANNEL_VOLUMES_KEY: {},
            ACTIVITY_WEIGHTS_KEY: {},
            OLLAMA_MODEL_KEY: "",
            CURSOR_STYLE_KEY: "system",
            PET_STARTUP_SPRITES_KEY: [],
            "saved_websites": [],
        }

    @staticmethod
    def _normalize_sfx_channel_volumes(raw: Any) -> dict[str, int]:
        """Keep only known channel ids with clamped 0–100 volumes."""
        from kinito.sfx_channels import SFX_CHANNEL_IDS

        if not isinstance(raw, dict):
            return {}
        cleaned: dict[str, int] = {}
        for key, value in raw.items():
            channel_id = str(key)
            if channel_id not in SFX_CHANNEL_IDS:
                continue
            cleaned[channel_id] = clamp_sfx_volume(
                value if value is not None else SFX_VOLUME_DEFAULT
            )
        return cleaned

    def load(self) -> None:
        """Load settings from disk, or start with defaults if missing/invalid."""
        if not os.path.isfile(self._path):
            self._data = self._empty_data()
            return
        try:
            with open(self._path, encoding="utf-8") as handle:
                raw = json.load(handle)
        except (OSError, json.JSONDecodeError, TypeError):
            self._data = self._empty_data()
            return
        if not isinstance(raw, dict):
            self._data = self._empty_data()
            return
        self._data = self._normalize_loaded(raw)

    def save(self) -> None:
        """Persist settings atomically."""
        with self._lock:
            os.makedirs(self._directory, exist_ok=True)
            payload = json.dumps(self._data, ensure_ascii=False, indent=2)
            _write_text_atomic(self._path, payload)

    def _normalize_loaded(self, raw: dict[str, Any]) -> dict[str, Any]:
        data = self._empty_data()
        for key in DEFAULT_BOOL_SETTINGS:
            value = raw.get(key, DEFAULT_BOOL_SETTINGS[key])
            data[key] = bool(value) if isinstance(value, bool) else DEFAULT_BOOL_SETTINGS[key]
        for key, default in DEFAULT_INT_SETTINGS.items():
            value = raw.get(key, default)
            if key == "tts_volume":
                data[key] = clamp_tts_volume(value if value is not None else default)
            elif key == "sfx_volume":
                data[key] = clamp_sfx_volume(value if value is not None else default)
            elif key == "music_volume":
                data[key] = clamp_music_volume(value if value is not None else default)
            elif key == "text_size":
                data[key] = clamp_text_size(value if value is not None else default)
            elif key == "pets_max_count":
                data[key] = clamp_pets_max_count(
                    value if value is not None else default
                )
            elif isinstance(value, bool):
                data[key] = default
            elif isinstance(value, int):
                data[key] = value
            elif isinstance(value, float) and value.is_integer():
                data[key] = int(value)
            else:
                data[key] = default
        for key, default in DEFAULT_COLOR_SETTINGS.items():
            data[key] = normalize_hex_color(raw.get(key), default)

        hidden = raw.get(HIDDEN_MENU_BUTTONS_KEY, [])
        if isinstance(hidden, list):
            data[HIDDEN_MENU_BUTTONS_KEY] = [
                str(item) for item in hidden if isinstance(item, str) and item
            ]
        else:
            data[HIDDEN_MENU_BUTTONS_KEY] = []
        folder = raw.get(MUSIC_FOLDER_KEY, "")
        data[MUSIC_FOLDER_KEY] = str(folder).strip() if isinstance(folder, str) else ""
        model = raw.get(OLLAMA_MODEL_KEY, "")
        data[OLLAMA_MODEL_KEY] = str(model).strip() if isinstance(model, str) else ""
        from kinito.cursors import normalize_cursor_style

        data[CURSOR_STYLE_KEY] = normalize_cursor_style(
            raw.get(CURSOR_STYLE_KEY, "system")
        )
        data[SFX_CHANNEL_VOLUMES_KEY] = self._normalize_sfx_channel_volumes(
            raw.get(SFX_CHANNEL_VOLUMES_KEY, {})
        )
        from content.activity_weights import normalize_activity_weights

        data[ACTIVITY_WEIGHTS_KEY] = normalize_activity_weights(
            raw.get(ACTIVITY_WEIGHTS_KEY, {})
        )
        data["saved_websites"] = normalize_saved_websites(raw.get("saved_websites", []), strict=False)
        if PET_ENABLED_SPRITES_KEY in raw and isinstance(
            raw.get(PET_ENABLED_SPRITES_KEY), str
        ):
            data[PET_ENABLED_SPRITES_KEY] = raw[PET_ENABLED_SPRITES_KEY]
        startup_sprites = raw.get(PET_STARTUP_SPRITES_KEY, [])
        if isinstance(startup_sprites, list):
            data[PET_STARTUP_SPRITES_KEY] = [
                str(item) for item in startup_sprites
                if isinstance(item, str) and item.strip()
            ]
        return data

    def get_saved_websites(self) -> list[dict]:
        with self._lock:
            return normalize_saved_websites(self._data.get("saved_websites", []))

    def set_saved_websites(self, websites: list[dict]) -> None:
        cleaned = normalize_saved_websites(websites)
        with self._lock:
            previous = self._data.get("saved_websites", [])
            self._data["saved_websites"] = cleaned
            try:
                self.save()
            except Exception:
                self._data["saved_websites"] = previous
                raise

    def get(self, key: str, default: bool | None = None) -> bool:
        """Return a boolean setting, falling back to *default* or built-in default."""
        if key in self._data and isinstance(self._data[key], bool):
            return self._data[key]
        if default is not None:
            return default
        return bool(DEFAULT_BOOL_SETTINGS.get(key, False))

    def get_int(self, key: str, default: int | None = None) -> int:
        """Return an integer setting, falling back to *default* or built-in default."""
        if key in self._data and isinstance(self._data[key], int) and not isinstance(
            self._data[key], bool
        ):
            value = self._data[key]
            if key == "tts_volume":
                return clamp_tts_volume(value)
            if key == "sfx_volume":
                return clamp_sfx_volume(value)
            if key == "music_volume":
                return clamp_music_volume(value)
            if key == "text_size":
                return clamp_text_size(value)
            if key == "pets_max_count":
                return clamp_pets_max_count(value)
            return value

        if default is not None:
            return int(default)
        return int(DEFAULT_INT_SETTINGS.get(key, 0))

    def get_str(self, key: str, default: str = "") -> str:
        """Return a string setting such as the music folder path."""
        value = self._data.get(key, default)
        if isinstance(value, str):
            return value
        return default

    def update(self, **values: Any) -> None:
        """Update known boolean/int/string settings and save immediately."""
        with self._lock:
            changed = False
            for key, value in values.items():
                if key in DEFAULT_BOOL_SETTINGS:
                    coerced = bool(value)
                    if self._data.get(key) != coerced:
                        self._data[key] = coerced
                        changed = True
                elif key in DEFAULT_INT_SETTINGS:
                    if key == "tts_volume":
                        coerced = clamp_tts_volume(value)
                    elif key == "sfx_volume":
                        coerced = clamp_sfx_volume(value)
                    elif key == "music_volume":
                        coerced = clamp_music_volume(value)
                    elif key == "text_size":
                        coerced = clamp_text_size(value)
                    elif key == "pets_max_count":
                        coerced = clamp_pets_max_count(value)
                    else:
                        try:
                            coerced = int(value)
                        except (TypeError, ValueError):
                            continue
                    if self._data.get(key) != coerced:
                        self._data[key] = coerced
                        changed = True
                elif key in DEFAULT_COLOR_SETTINGS:
                    current = self.get_str(key, DEFAULT_COLOR_SETTINGS[key])
                    coerced = normalize_hex_color(value, current)
                    if self._data.get(key) != coerced:
                        self._data[key] = coerced
                        changed = True
                elif key in (MUSIC_FOLDER_KEY, OLLAMA_MODEL_KEY):
                    coerced = str(value).strip() if value is not None else ""
                    if self._data.get(key) != coerced:
                        self._data[key] = coerced
                        changed = True
            if changed or not os.path.isfile(self._path):
                # save() re-acquires the same RLock.
                self.save()

    def get_hidden_menu_buttons(self) -> set[str]:
        """Return stable ids of menu buttons the user has hidden."""
        raw = self._data.get(HIDDEN_MENU_BUTTONS_KEY, [])
        if not isinstance(raw, list):
            return set()
        return {str(item) for item in raw if isinstance(item, str) and item}

    def set_hidden_menu_buttons(self, button_ids: Iterable[str]) -> None:
        """Persist the set of hidden menu button ids."""
        cleaned = sorted({str(item) for item in button_ids if str(item)})
        with self._lock:
            if self._data.get(HIDDEN_MENU_BUTTONS_KEY) == cleaned:
                return
            self._data[HIDDEN_MENU_BUTTONS_KEY] = cleaned
            self.save()

    def get_music_folder(self) -> str:
        """Return the persisted music playlist folder path."""
        return self.get_str(MUSIC_FOLDER_KEY, "")

    def set_music_folder(self, folder: str) -> None:
        """Persist the music playlist folder path."""
        self.update(**{MUSIC_FOLDER_KEY: folder})

    def get_ollama_model(self) -> str:
        """Return the persisted Ollama chat model ("" = env/default)."""
        return self.get_str(OLLAMA_MODEL_KEY, "")

    def set_ollama_model(self, model: str) -> None:
        """Persist the chosen Ollama chat model."""
        self.update(**{OLLAMA_MODEL_KEY: model})

    def get_cursor_style(self) -> str:
        """Return the persisted cursor style id ('system' = normal cursor)."""
        from kinito.cursors import normalize_cursor_style

        return normalize_cursor_style(self._data.get(CURSOR_STYLE_KEY, "system"))

    def set_cursor_style(self, style: str) -> None:
        """Persist the chosen cursor style id."""
        from kinito.cursors import normalize_cursor_style

        cleaned = normalize_cursor_style(style)
        with self._lock:
            if self._data.get(CURSOR_STYLE_KEY) == cleaned:
                return
            self._data[CURSOR_STYLE_KEY] = cleaned
            self.save()

    def get_sfx_channel_volumes(self) -> dict[str, int]:
        """Return per-sound SFX volumes (missing keys mean 100%)."""
        raw = self._data.get(SFX_CHANNEL_VOLUMES_KEY, {})
        return self._normalize_sfx_channel_volumes(raw)

    def set_sfx_channel_volume(self, channel_id: str, volume: int | float) -> None:
        """Persist one channel volume (0–100)."""
        from kinito.sfx_channels import SFX_CHANNEL_IDS

        channel_id = str(channel_id)
        if channel_id not in SFX_CHANNEL_IDS:
            return
        clamped = clamp_sfx_volume(volume)
        with self._lock:
            volumes = self._normalize_sfx_channel_volumes(
                self._data.get(SFX_CHANNEL_VOLUMES_KEY, {})
            )
            if volumes.get(channel_id) == clamped:
                return
            volumes[channel_id] = clamped
            self._data[SFX_CHANNEL_VOLUMES_KEY] = volumes
            self.save()

    def set_sfx_channel_volumes(self, volumes: dict[str, int] | None) -> None:
        """Replace the whole per-channel volume map."""
        cleaned = self._normalize_sfx_channel_volumes(volumes or {})
        with self._lock:
            if self._data.get(SFX_CHANNEL_VOLUMES_KEY) == cleaned:
                return
            self._data[SFX_CHANNEL_VOLUMES_KEY] = cleaned
            self.save()

    def get_pet_enabled_sprites(self, available_ids: Iterable[str]) -> set[str] | None:
        """Return enabled pet sprite ids; None means "all available" (default)."""
        raw = self._data.get(PET_ENABLED_SPRITES_KEY, None)
        available = {str(sprite_id) for sprite_id in available_ids}
        if raw is None:
            return None
        if not isinstance(raw, str) or not raw.strip():
            return set()
        return {part.strip().lower() for part in raw.split(",")} & available

    def set_pet_enabled_sprites(self, sprite_ids: Iterable[str] | None) -> None:
        """Persist the enabled pet sprite ids (None resets to "all")."""
        with self._lock:
            if sprite_ids is None:
                self._data.pop(PET_ENABLED_SPRITES_KEY, None)
            else:
                self._data[PET_ENABLED_SPRITES_KEY] = ",".join(
                    sorted({str(sprite_id).strip().lower() for sprite_id in sprite_ids})
                )
            self.save()

    def get_pet_startup_sprites(self) -> list[str]:
        """Return the pet sprite ids present at last shutdown (may repeat)."""
        raw = self._data.get(PET_STARTUP_SPRITES_KEY, [])
        if not isinstance(raw, list):
            return []
        return [str(item) for item in raw if isinstance(item, str) and item.strip()]

    def set_pet_startup_sprites(self, sprite_ids: Iterable[str]) -> None:
        """Persist which pet sprite ids were present at shutdown."""
        cleaned = [str(item).strip() for item in sprite_ids if str(item).strip()]
        with self._lock:
            if self._data.get(PET_STARTUP_SPRITES_KEY) == cleaned:
                return
            self._data[PET_STARTUP_SPRITES_KEY] = cleaned
            self.save()

    def get_activity_weights(self) -> dict[str, int]:
        """Return per-activity chance weights 0–100 (missing keys mean 100%)."""
        from content.activity_weights import normalize_activity_weights

        return normalize_activity_weights(self._data.get(ACTIVITY_WEIGHTS_KEY, {}))

    def set_activity_weights(self, weights: dict[str, int] | None) -> None:
        """Replace the whole per-activity weight map."""
        from content.activity_weights import normalize_activity_weights

        cleaned = normalize_activity_weights(weights or {})
        with self._lock:
            if self._data.get(ACTIVITY_WEIGHTS_KEY) == cleaned:
                return
            self._data[ACTIVITY_WEIGHTS_KEY] = cleaned
            self.save()
