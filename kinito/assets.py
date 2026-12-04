"""Paths to sprites, sounds, and the optional TTS engine (balcon / pyttsx3)."""

import math
import os

try:
    import pyttsx3

    engine = pyttsx3.init()
except Exception:
    engine = None

script_directory = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
assets_directory = os.path.join(script_directory, "gameAssets")
sprites_directory = os.path.join(assets_directory, "sprites")
sprites_standing_directory = os.path.join(sprites_directory, "Standing")
sprites_crouching_directory = os.path.join(sprites_directory, "Crouching")
sprites_reading_directory = os.path.join(sprites_directory, "Reading")
sprites_reading_default_directory = os.path.join(
    sprites_reading_directory, "IdleGreen"
)
sprites_reading_glasses_directory = os.path.join(sprites_directory, "ReadingGlasses")
sprites_reading_glasses_default_directory = os.path.join(
    sprites_reading_glasses_directory, "IdleGlassesGreen"
)
sprites_magic_directory = os.path.join(sprites_directory, "Magic")
sprites_dizzy_directory = os.path.join(sprites_directory, "Dizzy")
sprites_surfing_directory = os.path.join(sprites_directory, "Surfing")
sprites_sleeping_directory = os.path.join(sprites_directory, "Sleeping")
sprites_talking_directory = os.path.join(sprites_directory, "Talking")
sprites_thinking_directory = os.path.join(sprites_directory, "Thinking")
sprites_hugging_directory = os.path.join(sprites_directory, "Hugging")
sprites_hand_directory = os.path.join(sprites_directory, "Hand")
sprites_drag_directory = os.path.join(sprites_directory, "Drag")
sprites_blushing_directory = os.path.join(sprites_directory, "Blushing")
icons_directory = os.path.join(assets_directory, "icons")
music_player_directory = os.path.join(assets_directory, "musicPlayer")
sounds_directory = os.path.join(assets_directory, "sounds")
secret_images_directory = os.path.join(assets_directory, "secretImages")
programs_directory = os.path.join(assets_directory, "programs")
ads_directory = os.path.join(assets_directory, "ads")
websites_directory = os.path.join(assets_directory, "websites")
user_media_directory = os.path.join(assets_directory, "userMedia")
paintings_directory = os.path.join(user_media_directory, "paintings")
sticky_notes_directory = os.path.join(user_media_directory, "sticky_notes")
emojis_directory = os.path.join(assets_directory, "emojis")
minis_directory = os.path.join(assets_directory, "minis")
emoji_sheet_path = os.path.join(emojis_directory, "emojis.png")
emoji_catalog_path = os.path.join(emojis_directory, "catalog.json")
crash_directory = os.path.join(assets_directory, "crash")
cursors_directory = os.path.join(assets_directory, "cursors")
balconexe_directory = os.path.join(programs_directory, "balcon.exe")

SPRITE_NORMAL_DEFAULT = "KinitoNormal.png"
SPRITE_CROUCHING_DEFAULT = "KinitoCrouching.png"

# 8-way look directions derived from standing sprite filenames.
LOOK_DIRECTION_CENTER = "center"
LOOK_DIRECTIONS = (
    LOOK_DIRECTION_CENTER,
    "left",
    "right",
    "top",
    "bottom",
    "top_left",
    "top_right",
    "bottom_left",
    "bottom_right",
)

_STANDING_DIRECTION_SUFFIXES: dict[str, str] = {
    "": LOOK_DIRECTION_CENTER,
    "Left": "left",
    "Right": "right",
    "Top": "top",
    "Bottom": "bottom",
    "TopLeft": "top_left",
    "TopRight": "top_right",
    "BottomLeft": "bottom_left",
    "BottomRight": "bottom_right",
}

sprite_path_normal = os.path.join(sprites_standing_directory, SPRITE_NORMAL_DEFAULT)
sprite_path_crouching = os.path.join(sprites_crouching_directory, SPRITE_CROUCHING_DEFAULT)
sprite_path_idle = os.path.join(sprites_reading_default_directory, "IdleGreen.png")
sprite_path_idle_page = os.path.join(
    sprites_reading_default_directory, "IdlePageGreen.png"
)
sprite_path_idle_page_2 = os.path.join(
    sprites_reading_default_directory, "IdlePage2Green.png"
)
sprite_path_idle_left = os.path.join(
    sprites_reading_default_directory, "IdleLeftGreen.png"
)
sprite_path_idle_right = os.path.join(
    sprites_reading_default_directory, "IdleRightGreen.png"
)
sprite_path_idle_top = os.path.join(
    sprites_reading_default_directory, "IdleTopGreen.png"
)
sprite_path_idle_bottom = os.path.join(
    sprites_reading_default_directory, "IdleBottomGreen.png"
)
sprite_path_idle_left_top = os.path.join(
    sprites_reading_default_directory, "IdleLeftTopGreen.png"
)
sprite_path_idle_right_top = os.path.join(
    sprites_reading_default_directory, "IdleRightTopGreen.png"
)
sprite_path_idle_left_bottom = os.path.join(
    sprites_reading_default_directory, "IdleLeftBottomGreen.png"
)
sprite_path_idle_right_bottom = os.path.join(
    sprites_reading_default_directory, "IdleRightBottomGreen.png"
)
sprite_path_idle_glasses = os.path.join(
    sprites_reading_glasses_default_directory, "IdleGlassesGreen.png"
)
sprite_path_idle_glasses_page = os.path.join(
    sprites_reading_glasses_default_directory, "IdleGlassesPageGreen.png"
)
sprite_path_idle_glasses_page_2 = os.path.join(
    sprites_reading_glasses_default_directory, "IdleGlassesPage2Green.png"
)
sprite_path_idle_glasses_left = os.path.join(
    sprites_reading_glasses_default_directory, "IdleGlassesLeftGreen.png"
)
sprite_path_idle_glasses_right = os.path.join(
    sprites_reading_glasses_default_directory, "IdleGlassesRightGreen.png"
)
sprite_path_idle_glasses_top = os.path.join(
    sprites_reading_glasses_default_directory, "IdleGlassesTopGreen.png"
)
sprite_path_idle_glasses_bottom = os.path.join(
    sprites_reading_glasses_default_directory, "IdleGlassesBottomGreen.png"
)
sprite_path_idle_glasses_left_top = os.path.join(
    sprites_reading_glasses_default_directory, "IdleGlassesLeftTopGreen.png"
)
sprite_path_idle_glasses_right_top = os.path.join(
    sprites_reading_glasses_default_directory, "IdleGlassesRightTopGreen.png"
)
sprite_path_idle_glasses_left_bottom = os.path.join(
    sprites_reading_glasses_default_directory, "IdleGlassesLeftBottomGreen.png"
)
sprite_path_idle_glasses_right_bottom = os.path.join(
    sprites_reading_glasses_default_directory, "IdleGlassesRightBottomGreen.png"
)
sprite_path_magic = os.path.join(sprites_magic_directory, "Magic.png")
sprite_path_magic_2 = os.path.join(sprites_magic_directory, "Magic2.png")
sprite_path_dizzy = os.path.join(sprites_dizzy_directory, "Dizzy.png")
sprite_path_dizzy_2 = os.path.join(sprites_dizzy_directory, "Dizzy2.png")
sprite_path_dizzy_3 = os.path.join(sprites_dizzy_directory, "Dizzy3.png")
sprite_path_surf_left = os.path.join(sprites_surfing_directory, "KinitoSurfLeft.png")
sprite_path_surf_right = os.path.join(sprites_surfing_directory, "KinitoSurfRight.png")
sprite_path_moving = sprite_path_surf_right
sprite_path_sleep = os.path.join(sprites_sleeping_directory, "Sleep.png")
sprite_path_sleep1 = os.path.join(sprites_sleeping_directory, "Sleep1.png")
sprite_path_sleep2 = os.path.join(sprites_sleeping_directory, "Sleep2.png")
sprite_path_sleep3 = os.path.join(sprites_sleeping_directory, "Sleep3.png")
sprite_path_sleep_peaking = os.path.join(sprites_sleeping_directory, "SleepPeaking.png")
sprite_path_talking = os.path.join(sprites_talking_directory, "Talking.png")
sprite_path_talking2 = os.path.join(sprites_talking_directory, "Talking2.png")
sprite_path_thinking = os.path.join(sprites_thinking_directory, "Thinking.png")
sprite_path_thinking2 = os.path.join(sprites_thinking_directory, "Thinking2.png")
sprite_path_hug = os.path.join(sprites_hugging_directory, "KinitoHug.png")
sprite_path_hug2 = os.path.join(sprites_hugging_directory, "KinitoHug2.png")
sprite_path_hand_left = os.path.join(sprites_hand_directory, "HandToLeft.png")
sprite_path_hand_right = os.path.join(sprites_hand_directory, "HandToRight.png")
sprite_path_drag_left = os.path.join(sprites_drag_directory, "KinitoDragLeft.png")
sprite_path_drag_right = os.path.join(sprites_drag_directory, "KinitoDragRight.png")
sprite_path_blush_left = os.path.join(sprites_blushing_directory, "KinitoBlushLeft.png")
sprite_path_blush_right = os.path.join(sprites_blushing_directory, "KinitoBlushRight.png")
sprite_path_blush_down = os.path.join(sprites_blushing_directory, "KinitoBlushDown.png")

# Prefer Kinito.ico (cache-busting name); Icon.ico kept as identical copy.
icon_path = os.path.join(icons_directory, "Kinito.ico")
icon_path_legacy = os.path.join(icons_directory, "Icon.ico")
favicon_path = os.path.join(icons_directory, "Favicon.png")
minesweeper_flag_icon_path = os.path.join(icons_directory, "flag.png")

music_player_play_icon_path = os.path.join(music_player_directory, "play.png")
music_player_pause_icon_path = os.path.join(music_player_directory, "pause.png")
music_player_skip_backward_icon_path = os.path.join(
    music_player_directory, "skip-backward.png"
)
music_player_skip_forward_icon_path = os.path.join(
    music_player_directory, "skip-forward.png"
)
music_player_order_icon_path = os.path.join(music_player_directory, "arrow-right.png")
music_player_shuffle_icon_path = os.path.join(music_player_directory, "shuffle.png")
music_player_repeat_one_icon_path = os.path.join(music_player_directory, "repeat-1.png")
music_player_repeat_all_icon_path = os.path.join(music_player_directory, "repeat.png")
music_player_volume_icon_path = os.path.join(music_player_directory, "volume.png")
music_player_list_icon_path = os.path.join(music_player_directory, "list.png")

crash_image_path = os.path.join(crash_directory, "blueScreen.png")
# (filename, transparent_overlay): opaque crash images cover the screen, the
# transparent overlay keeps the normal desktop visible behind the head.
CRASH_IMAGE_VARIANTS = (
    ("blueScreen.png", False),
    ("blueScreenKinito Head.png", False),
    ("creature.png", False),
    ("kinitoHead.png", True),
)
kinito_pet_url = "https://www.kinitopet.com/"

newbeginnings_file_path = os.path.join(sounds_directory, "NewBeginningsPoemEdit.mp3")
timer_file_path = os.path.join(sounds_directory, "Timer.mp3")
tune_file_path = os.path.join(sounds_directory, "TinyTune.mp3")
starttalk_file_path = os.path.join(sounds_directory, "StartTalking.mp3")
stoptalk_file_path = os.path.join(sounds_directory, "StopTalking.mp3")
woosh_file_path = os.path.join(sounds_directory, "Woosh.mp3")
surf_file_path = os.path.join(sounds_directory, "Surf.mp3")
bomp_file_path = os.path.join(sounds_directory, "Bomp.mp3")
page_turn_file_path = os.path.join(sounds_directory, "PageTurn.mp3")
snoring_file_path = os.path.join(sounds_directory, "snoring.mp3")
crunch_file_path = os.path.join(sounds_directory, "crunch.wav")
battleships_explosion_file_path = os.path.join(sounds_directory, "battleships_explosion.wav")
battleships_cannon_file_path = os.path.join(sounds_directory, "battleships_cannon.wav")
battleships_splash_file_path = os.path.join(sounds_directory, "battleships_splash.wav")

_IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp")


def ensure_user_media_directories():
    """Create gameAssets/userMedia (and paintings/, sticky_notes/) if needed."""
    os.makedirs(user_media_directory, exist_ok=True)
    os.makedirs(paintings_directory, exist_ok=True)
    os.makedirs(sticky_notes_directory, exist_ok=True)


def list_image_files(directory):
    """Return absolute paths to image files inside *directory*."""
    if not os.path.isdir(directory):
        return []
    files = []
    for name in os.listdir(directory):
        if name.lower().endswith(_IMAGE_EXTENSIONS):
            files.append(os.path.join(directory, name))
    return sorted(files)


def list_hug_sprite_paths() -> list[str]:
    """Return hug intro frames followed by the canonical held final frame."""
    paths = list_image_files(sprites_hugging_directory)
    ordered = [sprite_path_hug] if sprite_path_hug in paths else []
    ordered.extend(
        path for path in paths if path not in ordered and path != sprite_path_hug2
    )
    if sprite_path_hug2 in paths:
        ordered.append(sprite_path_hug2)
    return ordered


def list_mini_sprites() -> list[dict]:
    """Discover mini-pet sprites in gameAssets/minis (``mini<Name>.png``).

    Files ending in ``Sleep`` (e.g. ``miniJadeSleep.png``) are sleep variants of
    the sprite with the same stem, not standalone pets. Files ending in
    ``Blink`` (e.g. ``miniJadeBlink.png``) are blink variants used for the
    occasional eye-blink animation.
    Returns ``[{"id", "name", "path", "sleep_path", "blink_path"}]`` sorted by
    name.
    """
    sprites: dict[str, dict] = {}
    paths = list_image_files(minis_directory)
    if os.path.isdir(minis_directory):
        for name in sorted(os.listdir(minis_directory)):
            directory = os.path.join(minis_directory, name)
            if os.path.isdir(directory):
                paths.extend(list_image_files(os.path.join(directory, f"{name}Looking")))
                paths.extend(list_image_files(os.path.join(directory, f"{name}Sleeping")))
    directions = {
        "TopLeft": "top_left", "TopRight": "top_right",
        "BottomLeft": "bottom_left", "BottomRight": "bottom_right",
        "Top": "top", "Bottom": "bottom", "Left": "left", "Right": "right",
    }
    for path in paths:
        stem = os.path.splitext(os.path.basename(path))[0]
        if not stem.startswith("mini") or len(stem) <= len("mini"):
            continue
        key = stem[len("mini") :]
        variants = [("sleep", "sleep_path"), ("blink", "blink_path")]
        variants.extend((suffix.lower(), direction) for suffix, direction in directions.items())
        for suffix, field in variants:
            if key.lower().endswith(suffix) and len(key) > len(suffix):
                base = key[: -len(suffix)]
                entry = sprites.setdefault(
                    base.lower(),
                    {
                        "id": base.lower(),
                        "name": base.capitalize(),
                        "path": "",
                        "sleep_path": "",
                        "blink_path": "",
                    },
                )
                if field in ("sleep_path", "blink_path"):
                    entry[field] = path
                else:
                    entry.setdefault("look_paths", {})[field] = path
                break
        else:
            entry = sprites.setdefault(
                key.lower(),
                {
                    "id": key.lower(),
                    "name": key.capitalize(),
                    "path": "",
                    "sleep_path": "",
                    "blink_path": "",
                },
            )
            entry["path"] = path
            entry.setdefault("look_paths", {})["center"] = path
    return sorted(
        (entry for entry in sprites.values() if entry["path"]),
        key=lambda entry: entry["name"],
    )


def list_standing_sprite_paths(*, crouch: bool = False) -> list[str]:
    """Return standing (or crouch) sprite paths with the default variant first."""
    if crouch:
        directory = sprites_crouching_directory
        default_name = SPRITE_CROUCHING_DEFAULT
    else:
        directory = sprites_standing_directory
        default_name = SPRITE_NORMAL_DEFAULT

    paths = list_image_files(directory)
    if not paths:
        return []

    default_path = os.path.join(directory, default_name)
    ordered = []
    if default_path in paths:
        ordered.append(default_path)
    for path in paths:
        if path != default_path:
            ordered.append(path)
    return ordered


def standing_direction_from_path(path: str) -> str | None:
    """Return a look-direction id from a standing/crouch sprite filename, or None."""
    stem = os.path.splitext(os.path.basename(path))[0]
    # Longer crouching prefix must be checked before standing "KinitoNormal".
    for prefix in ("KinitoCrouching", "KinitoNormal"):
        if stem.startswith(prefix):
            suffix = stem[len(prefix) :]
            return _STANDING_DIRECTION_SUFFIXES.get(suffix)
    return None


# Reading sprite suffixes use <Side><Vertical> order (IdleLeftTop) instead of
# the standing <Vertical><Side> order (KinitoNormalTopLeft).
_READING_DIRECTION_SUFFIXES: dict[str, str] = {
    "": LOOK_DIRECTION_CENTER,
    "Left": "left",
    "Right": "right",
    "Top": "top",
    "Bottom": "bottom",
    "LeftTop": "top_left",
    "RightTop": "top_right",
    "LeftBottom": "bottom_left",
    "RightBottom": "bottom_right",
}


def reading_direction_from_stem(stem: str, color: str = "") -> str | None:
    """Return a look-direction id from a reading sprite stem, or None.

    *color* is stripped from the end first (e.g. "IdleLeftGreen" + "Green"
    -> "IdleLeft"), so color-variant filenames map like the originals.
    """
    if color and stem.endswith(color):
        stem = stem[: -len(color)]
    # "IdleGlasses" must be checked before "Idle".
    for prefix in ("IdleGlasses", "Idle"):
        if stem.startswith(prefix):
            return _READING_DIRECTION_SUFFIXES.get(stem[len(prefix) :])
    return None


def reading_direction_from_path(path: str) -> str | None:
    """Return a look-direction id from a reading sprite filename, or None."""
    stem = os.path.splitext(os.path.basename(path))[0]
    return reading_direction_from_stem(stem)


def list_reading_color_variants(directory: str) -> dict[str, dict[str, str]]:
    """Map color name -> {canonical_stem: image path} for reading sprites.

    Subfolders named ``Idle<Color>`` (or ``IdleGlasses<Color>``) each define a
    book-color variant; the color suffix is stripped from file stems so
    ``IdleLeftBlue.png`` lands under canonical stem ``IdleLeft``. Top-level
    image files land under the ``""`` (default) variant.
    """
    variants: dict[str, dict[str, str]] = {}
    if not os.path.isdir(directory):
        return variants
    default: dict[str, str] = {}
    for name in sorted(os.listdir(directory)):
        path = os.path.join(directory, name)
        if os.path.isfile(path):
            if name.lower().endswith(_IMAGE_EXTENSIONS):
                default[os.path.splitext(name)[0]] = path
            continue
        if not os.path.isdir(path):
            continue
        if name.startswith("IdleGlasses"):
            color = name[len("IdleGlasses") :]
        elif name.startswith("Idle"):
            color = name[len("Idle") :]
        else:
            color = name
        stems = variants.setdefault(color, {})
        for file_name in sorted(os.listdir(path)):
            file_path = os.path.join(path, file_name)
            if not file_name.lower().endswith(_IMAGE_EXTENSIONS):
                continue
            stem = os.path.splitext(file_name)[0]
            if color and stem.endswith(color):
                stem = stem[: -len(color)]
            stems[stem] = file_path
    if default:
        variants.setdefault("", default)
    return variants


def look_direction_from_delta(dx: float, dy: float, *, deadzone_px: float) -> str:
    """Map a screen-space delta (y down) to an 8-way look direction."""
    if math.hypot(dx, dy) <= deadzone_px:
        return LOOK_DIRECTION_CENTER
    # atan2: 0=right, +90=down, ±180=left, -90=up (screen coordinates).
    degrees = math.degrees(math.atan2(dy, dx))
    if -22.5 <= degrees < 22.5:
        return "right"
    if 22.5 <= degrees < 67.5:
        return "bottom_right"
    if 67.5 <= degrees < 112.5:
        return "bottom"
    if 112.5 <= degrees < 157.5:
        return "bottom_left"
    if degrees >= 157.5 or degrees < -157.5:
        return "left"
    if -157.5 <= degrees < -112.5:
        return "top_left"
    if -112.5 <= degrees < -67.5:
        return "top"
    return "top_right"
