"""Central registry for interactive speech-bubble dialogs."""

from __future__ import annotations

import random
import webbrowser
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from content import credits, game_lines, paint_request_lines
from content import dialogue as dlg
from content.menu_visibility import filter_visible_menu_buttons
from content.music_player_lines import (
    MUSIC_PAUSE_NUDGE_DECLINED_LINES,
    MUSIC_PAUSE_NUDGE_MARKER,
)
from content.site_validator import pick_random_category
from content.trivia_questions import ROUND_SIZE, check_answer
from kinito.features.games.coin_dice import (
    HEADS,
    TAILS,
    coin_outcome,
    dice_outcome,
    flip_coin,
    roll_dice,
)
from kinito.features.games.magic_8_ball import pick_answer as pick_8ball_answer
from kinito.features.games.number_guess import (
    MAX_ATTEMPTS,
    compare_guess,
    is_valid_guess,
    parse_guess,
)
from kinito.features.games.rock_paper_scissors import MOVES, rps_winner
from kinito.sfx_channels import SFX_CHANNELS

Handler = Callable[..., None]


@dataclass(frozen=True)
class DialogUI:
    """Describes how a dialog is presented (buttons or textbox)."""

    kind: Literal["buttons", "textbox"]
    buttons: tuple[str, ...] = ()
    textbox_prompt: str | None = None


@dataclass(frozen=True)
class DialogSpec:
    """Maps a speech-bubble marker substring to UI and a response handler."""

    marker: str
    ui: DialogUI
    handler: Handler


def find_dialog_spec(text: str) -> DialogSpec | None:
    """Return the first DialogSpec whose marker appears in *text* (case-insensitive)."""
    text_lower = text.lower()
    retry_tails = (
        tail.lower()
        for pool in game_lines.GAME_PLAY_AGAIN_BY_MOOD.values()
        for tail in pool
    )
    if any(text_lower.rstrip().endswith(tail) for tail in retry_tails):
        return next(spec for spec in DIALOG_SPECS if spec.marker == dlg.GAME_PLAY_AGAIN_MARKER)
    for spec in DIALOG_SPECS:
        if spec.marker.lower() in text_lower:
            return spec
    return None


def apply_dialog_ui(app, spec: DialogSpec) -> None:
    """Attach buttons or a textbox to the active speech bubble."""
    if spec.ui.kind == "buttons":
        if spec.marker == dlg.MENU_PROMPT:
            buttons = menu_options_for(app)
        elif spec.marker == dlg.MODES_MENU_MARKER:
            buttons = modes_options_for(app)
        elif spec.marker == dlg.SETTINGS_MENU_MARKER:
            buttons = settings_options_for(app)
        elif spec.marker == dlg.SETTINGS_TOGGLES_MARKER:
            buttons = settings_toggles_options_for(app)
        elif spec.marker == dlg.SFX_VOLUME_MENU_MARKER:
            buttons = sfx_volume_menu_options_for(app)
        elif spec.marker == dlg.AI_MODEL_MARKER:
            buttons = ai_model_options_for(app)
        elif spec.marker == dlg.CURSOR_MENU_MARKER:
            buttons = cursor_options_for(app)
        elif spec.marker == dlg.ACTIONS_MENU_MARKER:
            buttons = actions_options_for(app)
        else:
            buttons = list(spec.ui.buttons)
        images = _button_images_for(app, spec, buttons)
        app.show_response_buttons(buttons, images=images)
    elif spec.ui.kind == "textbox":
        app.show_response_textbox(spec.ui.textbox_prompt or spec.marker)


def _button_images_for(app, spec: DialogSpec, buttons: list[str]) -> dict:
    """Return label -> image for dialogs with drawn button icons (else empty)."""
    if spec.marker == dlg.DICE_GUESS_MARKER:
        from kinito.features.games.coin_dice_ui import dice_face_image

        images = {}
        for index, label in enumerate(buttons, start=1):
            image = dice_face_image(app.root, index)
            if image is not None:
                images[label] = image
        return images
    if spec.marker == dlg.CURSOR_MENU_MARKER:
        from kinito.cursors import (
            CURSOR_STYLE_HAND,
            CURSOR_STYLE_POINTER,
            CURSOR_STYLE_SQUID,
            CURSOR_STYLE_SYSTEM,
            cursor_style_image,
        )

        styles = {
            dlg.BUTTON_CURSOR_SYSTEM: CURSOR_STYLE_SYSTEM,
            dlg.BUTTON_CURSOR_POINTER: CURSOR_STYLE_POINTER,
            dlg.BUTTON_CURSOR_HAND: CURSOR_STYLE_HAND,
            dlg.BUTTON_CURSOR_SQUID: CURSOR_STYLE_SQUID,
        }
        images = {}
        for label in buttons:
            image = cursor_style_image(app.root, styles.get(label, ""))
            if image is not None:
                images[label] = image
        return images
    if spec.marker == dlg.COIN_FLIP_MARKER:
        from kinito.features.games.coin_dice_ui import coin_face_image

        images = {}
        for label in buttons:
            image = coin_face_image(app.root, label.lower())
            if image is not None:
                images[label] = image
        return images
    return {}


def _visible_menu_buttons(app, buttons: list[str]) -> list[str]:
    """Apply the user's menu-button visibility preferences."""
    hidden = getattr(app, "_hidden_menu_buttons", set()) or set()
    return filter_visible_menu_buttons(list(buttons), set(hidden))


def menu_options_for(app) -> list[str]:
    """Return top-level right-click menu labels."""
    paused = getattr(app, "paused", False)
    focus_mode = getattr(app, "_focus_mode", False)
    if paused or focus_mode:
        options: list[str] = []
        if paused:
            options.append(dlg.BUTTON_WAKE_UP)
        if focus_mode:
            options.append(dlg.BUTTON_UNFOCUS)
            if not paused:
                options.append(dlg.BUTTON_SET_FOCUS_TIMER)
        options.append(dlg.BUTTON_SAY_GOODBYE)
        return _visible_menu_buttons(app, options)

    options = [
        dlg.BUTTON_MODES,
        dlg.BUTTON_SETTINGS,
        dlg.BUTTON_ACTIONS,
        dlg.BUTTON_MOOD,
        dlg.BUTTON_CHAT,
        dlg.BUTTON_SAY_GOODBYE,
    ]
    is_minimized = getattr(app, "_is_music_player_minimized", None)
    if callable(is_minimized) and is_minimized():
        options = [dlg.BUTTON_SHOW_PLAYER, *options]
    return _visible_menu_buttons(app, options)


def modes_options_for(app) -> list[str]:
    """Return Modes submenu labels with sleep/focus toggle names."""
    sleep_label = dlg.BUTTON_WAKE_UP if getattr(app, "paused", False) else dlg.BUTTON_SLEEP
    focus_label = dlg.BUTTON_UNFOCUS if getattr(app, "_focus_mode", False) else dlg.BUTTON_FOCUS
    options = [sleep_label, focus_label]
    if getattr(app, "_focus_mode", False) and not getattr(app, "paused", False):
        options.append(dlg.BUTTON_SET_FOCUS_TIMER)
    options.append(dlg.BUTTON_BACK)

    allowed: set[str] = set()
    if getattr(app, "paused", False):
        allowed |= _MODES_SLEEP_BUTTONS
    if getattr(app, "_focus_mode", False):
        allowed |= _MODES_FOCUS_BUTTONS
    if allowed:
        options = [option for option in options if option in allowed]
    return _visible_menu_buttons(app, options)


def settings_options_for(app) -> list[str]:
    """Return top-level Settings submenu labels."""
    return _visible_menu_buttons(
        app,
        [
            dlg.BUTTON_TURN_ON_OFF,
            dlg.BUTTON_BROWSER_SYSTEM
            if getattr(app, "_browser_use_system", True)
            else dlg.BUTTON_BROWSER_KINITO,
            dlg.BUTTON_TTS_VOLUME,
            dlg.BUTTON_SFX_VOLUME,
            dlg.BUTTON_AI_MODEL,
            dlg.BUTTON_MUSIC_FOLDER,
            dlg.BUTTON_SAVED_WEBSITES,
            dlg.BUTTON_ADJUST_COLORS,
            dlg.BUTTON_TEXT_SIZE,
            dlg.BUTTON_RESET_MOOD,
            dlg.BUTTON_MENU_BUTTONS,
            dlg.BUTTON_ACTIVITIES,
            dlg.BUTTON_CURSOR,
            dlg.BUTTON_PETS,
            dlg.BUTTON_REMEMBER,
            dlg.BUTTON_FORGET,
            dlg.BUTTON_SHOW_CREDITS,
            dlg.BUTTON_BACK,
        ],
    )


_SFX_CHANNEL_BUTTONS: dict[str, str] = {
    "surf": dlg.BUTTON_SFX_SURF,
    "magic": dlg.BUTTON_SFX_MAGIC,
    "poem": dlg.BUTTON_SFX_POEM,
    "bubble_open": dlg.BUTTON_SFX_BUBBLE_OPEN,
    "bubble_close": dlg.BUTTON_SFX_BUBBLE_CLOSE,
    "reading": dlg.BUTTON_SFX_READING,
    "woosh": dlg.BUTTON_SFX_WOOSH,
    "bomp": dlg.BUTTON_SFX_BOMP,
    "snoring": dlg.BUTTON_SFX_SNORING,
    "timer": dlg.BUTTON_SFX_TIMER,
    "battleships_hit": dlg.BUTTON_SFX_BATTLESHIPS_HIT,
    "battleships_sunk": dlg.BUTTON_SFX_BATTLESHIPS_SUNK,
    "battleships_splash": dlg.BUTTON_SFX_BATTLESHIPS_SPLASH,
}


def sfx_volume_menu_options_for(app) -> list[str]:
    """Return SFX volume submenu: all sounds, then each channel, then Back."""
    del app
    buttons = [dlg.BUTTON_SFX_ALL]
    for channel in SFX_CHANNELS:
        label = _SFX_CHANNEL_BUTTONS.get(channel["id"])
        if label:
            buttons.append(label)
    buttons.append(dlg.BUTTON_BACK)
    return buttons


def ai_model_options_for(app) -> list[str]:
    """Return installed Ollama models as picker buttons, plus Back."""
    choices = getattr(app, "_ai_model_choices", ()) or ()
    return [*choices, dlg.BUTTON_BACK]


def cursor_options_for(app) -> list[str]:
    """Return cursor style picker buttons, plus Back."""
    return [
        dlg.BUTTON_CURSOR_SYSTEM,
        dlg.BUTTON_CURSOR_POINTER,
        dlg.BUTTON_CURSOR_HAND,
        dlg.BUTTON_CURSOR_SQUID,
        dlg.BUTTON_BACK,
    ]


def settings_toggles_options_for(app) -> list[str]:
    """Return Settings on/off toggle labels showing each feature's current state."""
    ads_label = (
        dlg.BUTTON_ADS_ON if getattr(app, "_ads_enabled", True) else dlg.BUTTON_ADS_OFF
    )
    screen_effects_label = (
        dlg.BUTTON_SCREEN_EFFECTS_ON
        if getattr(app, "_screen_effects_enabled", True)
        else dlg.BUTTON_SCREEN_EFFECTS_OFF
    )
    reminders_label = (
        dlg.BUTTON_REMINDERS_ON
        if getattr(app, "_ambient_reminders_enabled", True)
        else dlg.BUTTON_REMINDERS_OFF
    )
    app_awareness_label = (
        dlg.BUTTON_APP_AWARENESS_ON
        if getattr(app, "_app_awareness_enabled", True)
        else dlg.BUTTON_APP_AWARENESS_OFF
    )
    screen_comments_label = (
        dlg.BUTTON_SCREEN_COMMENTS_ON
        if getattr(app, "_screen_comments_enabled", True)
        else dlg.BUTTON_SCREEN_COMMENTS_OFF
    )
    paint_recall_label = (
        dlg.BUTTON_PAINT_RECALL_ON
        if getattr(app, "_paint_recall_enabled", True)
        else dlg.BUTTON_PAINT_RECALL_OFF
    )
    paint_requests_label = (
        dlg.BUTTON_PAINT_REQUESTS_ON
        if getattr(app, "_paint_requests_enabled", True)
        else dlg.BUTTON_PAINT_REQUESTS_OFF
    )
    sticky_notes_recall_label = (
        dlg.BUTTON_STICKY_NOTES_RECALL_ON
        if getattr(app, "_sticky_notes_recall_enabled", True)
        else dlg.BUTTON_STICKY_NOTES_RECALL_OFF
    )
    kinito_notes_label = (
        dlg.BUTTON_KINITO_NOTES_ON
        if getattr(app, "_kinito_notes_enabled", True)
        else dlg.BUTTON_KINITO_NOTES_OFF
    )
    snoring_label = (
        dlg.BUTTON_SNORING_ON
        if getattr(app, "_snoring_enabled", True)
        else dlg.BUTTON_SNORING_OFF
    )
    sleep_talk_label = (
        dlg.BUTTON_SLEEP_TALK_ON
        if getattr(app, "_sleep_talk_enabled", True)
        else dlg.BUTTON_SLEEP_TALK_OFF
    )
    sound_effects_label = (
        dlg.BUTTON_SOUND_EFFECTS_ON
        if getattr(app, "_sound_effects_enabled", True)
        else dlg.BUTTON_SOUND_EFFECTS_OFF
    )
    window_play_label = (
        dlg.BUTTON_WINDOW_PLAY_ON
        if getattr(app, "_window_grab_enabled", True)
        else dlg.BUTTON_WINDOW_PLAY_OFF
    )
    tts_label = (
        dlg.BUTTON_TTS_ON
        if getattr(app, "_tts_enabled", True)
        else dlg.BUTTON_TTS_OFF
    )
    player_focus_label = (
        dlg.BUTTON_PLAYER_FOCUS_ON
        if getattr(app, "_player_focus_enabled", True)
        else dlg.BUTTON_PLAYER_FOCUS_OFF
    )
    music_comments_label = (
        dlg.BUTTON_MUSIC_COMMENTS_ON
        if getattr(app, "_music_comments_enabled", True)
        else dlg.BUTTON_MUSIC_COMMENTS_OFF
    )
    emoji_label = (
        dlg.BUTTON_EMOJI_ON
        if getattr(app, "_emoji_picker_enabled", True)
        else dlg.BUTTON_EMOJI_OFF
    )
    special_days_label = (
        dlg.BUTTON_SPECIAL_DAYS_ON
        if getattr(app, "_special_days_enabled", True)
        else dlg.BUTTON_SPECIAL_DAYS_OFF
    )
    mood_system_label = (
        dlg.BUTTON_MOOD_SYSTEM_ON
        if getattr(app, "_mood_system_enabled", True)
        else dlg.BUTTON_MOOD_SYSTEM_OFF
    )
    color_guess_voice_label = (
        dlg.BUTTON_COLOR_GUESS_VOICE_ON
        if getattr(app, "_color_guess_voice_enabled", True)
        else dlg.BUTTON_COLOR_GUESS_VOICE_OFF
    )
    trivia_recap_label = (
        dlg.BUTTON_TRIVIA_RECAP_ON
        if getattr(app, "_trivia_recap_enabled", True)
        else dlg.BUTTON_TRIVIA_RECAP_OFF
    )
    terminal_label = (
        dlg.BUTTON_TERMINAL_ON
        if getattr(app, "_terminal_enabled", True)
        else dlg.BUTTON_TERMINAL_OFF
    )
    camera_peek_label = (
        dlg.BUTTON_CAMERA_PEEK_ON
        if getattr(app, "_camera_random_open_enabled", True)
        else dlg.BUTTON_CAMERA_PEEK_OFF
    )
    pets_label = (
        dlg.BUTTON_PETS_ON
        if getattr(app, "_pets_enabled", True)
        else dlg.BUTTON_PETS_OFF
    )
    return _visible_menu_buttons(
        app,
        [
            screen_effects_label,
            ads_label,
            reminders_label,
            app_awareness_label,
            screen_comments_label,
            paint_recall_label,
            paint_requests_label,
            sticky_notes_recall_label,
            kinito_notes_label,
            snoring_label,
            sleep_talk_label,
            sound_effects_label,
            window_play_label,
            tts_label,
            player_focus_label,
            music_comments_label,
            emoji_label,
            special_days_label,
            mood_system_label,
            color_guess_voice_label,
            trivia_recap_label,
            terminal_label,
            camera_peek_label,
            pets_label,
            dlg.BUTTON_BACK,
        ],
    )


def actions_options_for(app) -> list[str]:
    """Return Actions submenu labels."""
    music_label = dlg.BUTTON_PLAY_MUSIC
    is_minimized = getattr(app, "_is_music_player_minimized", None)
    if callable(is_minimized) and is_minimized():
        music_label = dlg.BUTTON_SHOW_PLAYER
    return _visible_menu_buttons(
        app,
        [
            dlg.BUTTON_SET_REMINDER,
            dlg.BUTTON_TELL_TIME,
            dlg.BUTTON_KNOWN_SINCE,
            dlg.BUTTON_SING_SONG,
            dlg.BUTTON_POEM,
            dlg.BUTTON_FUN_FACT,
            dlg.BUTTON_VISIT_WEBSITE,
            music_label,
            dlg.BUTTON_PLAY_GAME,
            dlg.BUTTON_PAINT,
            dlg.BUTTON_STICKY_NOTES,
            dlg.BUTTON_GIVE_HUG,
            dlg.BUTTON_PET,
            dlg.BUTTON_BACK,
        ],
    )


_MENU_SLEEP_BUTTONS = frozenset(
    {dlg.BUTTON_WAKE_UP, dlg.BUTTON_UNFOCUS, dlg.BUTTON_SAY_GOODBYE}
)
_MENU_FOCUS_BUTTONS = frozenset(
    {
        dlg.BUTTON_WAKE_UP,
        dlg.BUTTON_UNFOCUS,
        dlg.BUTTON_SET_FOCUS_TIMER,
        dlg.BUTTON_SAY_GOODBYE,
    }
)
_MODES_SLEEP_BUTTONS = frozenset(
    {dlg.BUTTON_WAKE_UP, dlg.BUTTON_UNFOCUS, dlg.BUTTON_BACK}
)
_MODES_FOCUS_BUTTONS = frozenset(
    {
        dlg.BUTTON_WAKE_UP,
        dlg.BUTTON_UNFOCUS,
        dlg.BUTTON_SET_FOCUS_TIMER,
        dlg.BUTTON_BACK,
    }
)


def _open_main_menu(app) -> None:
    """Re-open the top-level right-click menu."""
    app.speak(dlg.MENU_PROMPT, 45, True, allow_in_focus=True)


def _open_modes_menu(app) -> None:
    """Open the Modes submenu."""
    app.speak(dlg.MODES_MENU_QUESTION, 45, True, allow_in_focus=True)


def _open_settings_menu(app) -> None:
    """Open the Settings submenu."""
    app.speak(dlg.SETTINGS_MENU_QUESTION, 45, True)


def _open_settings_toggles_menu(app) -> None:
    """Open the Settings on/off toggles submenu."""
    app.speak(dlg.SETTINGS_TOGGLES_QUESTION, 45, True)


def _open_actions_menu(app) -> None:
    """Open the Actions submenu."""
    app.speak(dlg.ACTIONS_MENU_QUESTION, 45, True)


def handle_dialog_response(app, spec: DialogSpec, response: str) -> None:
    """Dispatch the user's *response* to the spec's handler."""
    if hasattr(app, "note_user_attention"):
        app.note_user_attention()
    spec.handler(app, response)


def _report_game_outcome(app, result: str) -> None:
    """Notify the mood system about a mini-game result when available."""
    if hasattr(app, "on_game_outcome"):
        app.on_game_outcome(result)


# --- Handler factories ---


def _speak_declined(app, lines) -> None:
    """Acknowledge a declined offer with a short spoken line."""
    mood = app.get_mood() if hasattr(app, "get_mood") else None
    intensity = app.get_mood_intensity() if hasattr(app, "get_mood_intensity") else 0.0
    app.speak(dlg.pick_declined_line(lines, mood=mood, intensity=intensity))


def _yes_no(yes_fn: Handler, no_lines) -> Handler:
    """Build a handler that runs *yes_fn* on Yes or speaks *no_lines* on No."""

    def handler(app, response: str) -> None:
        if response == dlg.BUTTON_YES:
            yes_fn(app)
        elif response == dlg.BUTTON_NO:
            _speak_declined(app, no_lines)

    return handler


def _hug_yes_no() -> Handler:
    """Yes/No handler for hug asks; decline can sour Kinito's mood."""

    def handler(app, response: str) -> None:
        if response == dlg.BUTTON_YES:
            app.give_hug()
        elif response == dlg.BUTTON_NO:
            if hasattr(app, "on_hug_declined"):
                app.on_hug_declined()
            _speak_declined(app, dlg.HUG_DECLINED_LINES)

    return handler


def _yes_no_lines(yes_lines, no_lines) -> Handler:
    """Build a handler that speaks variant lines for Yes/No answers."""

    def handler(app, response: str) -> None:
        if response == dlg.BUTTON_YES:
            app.speak(dlg.pick_line(yes_lines))
        elif response == dlg.BUTTON_NO:
            app.speak(dlg.pick_declined_line(no_lines))

    return handler


def _good_bad(good_lines, bad_lines) -> Handler:
    """Build a handler for Good/Bad button pairs."""

    def handler(app, response: str) -> None:
        if response == dlg.BUTTON_GOOD:
            app.speak(dlg.pick_line(good_lines))
        elif response == dlg.BUTTON_BAD:
            app.speak(dlg.pick_line(bad_lines))

    return handler


def _good_bad_with_mood_memory(good_lines, bad_lines, neutral_lines) -> Handler:
    """Like _good_bad, but store mood_today without ask-once (daily cooldown)."""
    return _buttons_with_daily_fact(
        fact_key="mood_today",
        topic="mood_today",
        choices=(
            (dlg.BUTTON_GOOD, "good", good_lines),
            (dlg.BUTTON_NEUTRAL, "neutral", neutral_lines),
            (dlg.BUTTON_BAD, "bad", bad_lines),
        ),
    )


def _buttons_with_daily_fact(
    *,
    fact_key: str,
    topic: str,
    choices: tuple[tuple[str, str, object], ...],
) -> Handler:
    """Persist a daily fact from a button answer without ask-once."""

    def handler(app, response: str) -> None:
        memory = getattr(app, "_memory", None)
        for button, value, lines in choices:
            if response == button:
                if memory is not None:
                    memory.set_fact(fact_key, value)
                    memory.mark_topic_asked(topic)
                app.speak(dlg.pick_line(lines))
                return

    return handler


def _two_button_with_daily_fact(
    *,
    fact_key: str,
    topic: str,
    button_a: str,
    value_a: str,
    lines_a,
    button_b: str,
    value_b: str,
    lines_b,
) -> Handler:
    """Persist a daily fact from a two-button answer without ask-once."""
    return _buttons_with_daily_fact(
        fact_key=fact_key,
        topic=topic,
        choices=(
            (button_a, value_a, lines_a),
            (button_b, value_b, lines_b),
        ),
    )


def _text_format_with_daily_memory(
    fact_key: str, topic: str, response_lines
) -> Handler:
    """Persist a daily text answer without ask-once marking."""

    def handler(app, response: str) -> None:
        memory = getattr(app, "_memory", None)
        trimmed = response.strip()
        if memory is not None and trimmed:
            memory.set_fact(fact_key, trimmed)
            memory.mark_topic_asked(topic)
        app.speak(dlg.pick_line(response_lines).format(response=response))

    return handler


def _sure_decline(yes_fn: Handler, declined_lines) -> Handler:
    """Build a handler for Sure / Not now button pairs."""

    def handler(app, response: str) -> None:
        if response == dlg.BUTTON_SURE:
            yes_fn(app)
        elif response == dlg.BUTTON_NOT_NOW:
            _speak_declined(app, declined_lines)

    return handler


def _handle_who_best_friend(app, response: str) -> None:
    """React to 'Who is your best friend?' — happy if Kinito, dark if not."""
    trimmed = response.strip()
    memory = getattr(app, "_memory", None)
    if memory is not None and trimmed:
        memory.set_fact("best_friend", trimmed)
        memory.mark_answered(dlg.WHO_BEST_FRIEND_QUESTION)
    is_me = "kinito" in trimmed.lower()
    pool = (
        paint_request_lines.BEST_FRIEND_IS_ME_LINES
        if is_me
        else paint_request_lines.BEST_FRIEND_NOT_ME_LINES
    )
    app.speak(dlg.pick_line(pool).format(response=trimmed or "..."))


def _text_format(response_lines) -> Handler:
    """Build a handler that speaks a formatted line with the user's text answer."""

    def handler(app, response: str) -> None:
        app.speak(dlg.pick_line(response_lines).format(response=response))

    return handler


def _persist_dialog_answer(app, marker: str, fact_key: str, value: str) -> None:
    """Save a dialog answer to the user's memory store."""
    memory = getattr(app, "_memory", None)
    if memory is None:
        return
    trimmed = value.strip()
    if trimmed:
        memory.set_fact(fact_key, trimmed)
    memory.mark_answered(marker)


def _text_format_with_memory(marker: str, fact_key: str, response_lines) -> Handler:
    """Like _text_format, but persist the user's text answer first."""

    def handler(app, response: str) -> None:
        _persist_dialog_answer(app, marker, fact_key, response)
        app.speak(dlg.pick_line(response_lines).format(response=response))

    return handler


def _yes_no_lines_with_memory(marker: str, fact_key: str, yes_lines, no_lines) -> Handler:
    """Like _yes_no_lines, but persist yes/no as a fact."""

    def handler(app, response: str) -> None:
        if response == dlg.BUTTON_YES:
            _persist_dialog_answer(app, marker, fact_key, "yes")
            app.speak(dlg.pick_line(yes_lines))
        elif response == dlg.BUTTON_NO:
            _persist_dialog_answer(app, marker, fact_key, "no")
            app.speak(dlg.pick_declined_line(no_lines))

    return handler


def _handle_birthday_consent(app, response: str) -> None:
    """Ask for consent first; on yes open the date prompt, on no store decline."""
    from content.birthday import BIRTHDAY_DECLINED

    memory = getattr(app, "_memory", None)
    if response == dlg.BUTTON_NO:
        if memory is not None:
            memory.set_fact("birthday", BIRTHDAY_DECLINED)
            memory.mark_answered(dlg.BIRTHDAY_CONSENT_QUESTION)
        app.speak(dlg.pick_declined_line(dlg.BIRTHDAY_CONSENT_NO_LINES))
        return
    if response == dlg.BUTTON_YES:
        if memory is not None:
            memory.mark_answered(dlg.BIRTHDAY_CONSENT_QUESTION)
        app.speak(dlg.BIRTHDAY_DATE_QUESTION, 45, True)


def _handle_birthday_date(app, response: str) -> None:
    """Parse and store a birthday date, or re-prompt on invalid input."""
    from content.birthday import format_birthday_display, parse_birthday

    parsed = parse_birthday(response)
    if not parsed:
        app.speak(dlg.BIRTHDAY_DATE_RETRY, 45, True)
        return

    memory = getattr(app, "_memory", None)
    if memory is not None:
        memory.set_fact("birthday", parsed)
        memory.mark_answered(dlg.BIRTHDAY_CONSENT_QUESTION)
        memory.mark_answered(dlg.BIRTHDAY_DATE_MARKER)

    display = format_birthday_display(parsed) or response.strip() or parsed
    app.speak(dlg.pick_line(dlg.BIRTHDAY_SAVED_LINES).format(response=display))


def _okay_not_now(
    yes_fn: Handler, declined_lines, *, minimize_count: int = 0, speak_pitch: int = 45
) -> Handler:
    """Build a handler for Okay / Not now; optionally minimize windows on decline."""

    def handler(app, response: str) -> None:
        if response == dlg.BUTTON_OKAY:
            yes_fn(app)
        elif response == dlg.BUTTON_NOT_NOW:
            _speak_declined(app, declined_lines)
            for _ in range(minimize_count):
                app.minimize_current_window()

    return handler


def _button_map(actions: dict[str, Handler]) -> Handler:
    """Build a handler that dispatches by exact button label."""

    def handler(app, response: str) -> None:
        action = actions.get(response)
        if action:
            action(app)

    return handler


# --- Special handlers ---


def _handle_menu(app, response: str) -> None:
    """Handle right-click menu button selections."""
    if getattr(app, "paused", False) and response not in _MENU_SLEEP_BUTTONS:
        return
    if getattr(app, "_focus_mode", False) and response not in _MENU_FOCUS_BUTTONS:
        return
    actions = {
        dlg.BUTTON_SHOW_PLAYER: lambda a: a.open_music_player(),
        dlg.BUTTON_MODES: _open_modes_menu,
        dlg.BUTTON_SETTINGS: _open_settings_menu,
        dlg.BUTTON_ACTIONS: _open_actions_menu,
        dlg.BUTTON_MOOD: lambda a: a.speak_current_mood(),
        dlg.BUTTON_CHAT: lambda a: a.start_chat(),
        dlg.BUTTON_WAKE_UP: lambda a: a.toggle_pause(),
        dlg.BUTTON_UNFOCUS: lambda a: a.toggle_focus(),
        dlg.BUTTON_SET_FOCUS_TIMER: lambda a: a.open_focus_timer_controls(),
        dlg.BUTTON_SAY_GOODBYE: lambda a: a.say_goodbye(),
    }
    action = actions.get(response)
    if action:
        action(app)


def _menu_action_handlers() -> dict[str, Handler]:
    """Shared action map for top-level leftovers and submenu items."""
    return {
        dlg.BUTTON_SET_REMINDER: lambda a: a.speak(dlg.REMINDER_MINUTES_PROMPT, 45, True),
        dlg.BUTTON_SLEEP: lambda a: a.toggle_pause(),
        dlg.BUTTON_WAKE_UP: lambda a: a.toggle_pause(),
        dlg.BUTTON_FOCUS: lambda a: a.toggle_focus(),
        dlg.BUTTON_UNFOCUS: lambda a: a.toggle_focus(),
        dlg.BUTTON_SET_FOCUS_TIMER: lambda a: a.open_focus_timer_controls(),
        dlg.BUTTON_SCREEN_EFFECTS: lambda a: a.toggle_screen_effects(),
        dlg.BUTTON_SCREEN_EFFECTS_ON: lambda a: a.toggle_screen_effects(),
        dlg.BUTTON_SCREEN_EFFECTS_OFF: lambda a: a.toggle_screen_effects(),
        dlg.BUTTON_ADS: lambda a: a.toggle_ads(),
        dlg.BUTTON_ADS_ON: lambda a: a.toggle_ads(),
        dlg.BUTTON_ADS_OFF: lambda a: a.toggle_ads(),
        dlg.BUTTON_REMINDERS: lambda a: a.toggle_ambient_reminders(),
        dlg.BUTTON_REMINDERS_ON: lambda a: a.toggle_ambient_reminders(),
        dlg.BUTTON_REMINDERS_OFF: lambda a: a.toggle_ambient_reminders(),
        dlg.BUTTON_APP_AWARENESS: lambda a: a.toggle_app_awareness(),
        dlg.BUTTON_APP_AWARENESS_ON: lambda a: a.toggle_app_awareness(),
        dlg.BUTTON_APP_AWARENESS_OFF: lambda a: a.toggle_app_awareness(),
        dlg.BUTTON_SCREEN_COMMENTS: lambda a: a.toggle_screen_comments(),
        dlg.BUTTON_SCREEN_COMMENTS_ON: lambda a: a.toggle_screen_comments(),
        dlg.BUTTON_SCREEN_COMMENTS_OFF: lambda a: a.toggle_screen_comments(),
        dlg.BUTTON_PAINT_RECALL: lambda a: a.toggle_paint_recall(),
        dlg.BUTTON_PAINT_RECALL_ON: lambda a: a.toggle_paint_recall(),
        dlg.BUTTON_PAINT_RECALL_OFF: lambda a: a.toggle_paint_recall(),
        dlg.BUTTON_PAINT_REQUESTS: lambda a: a.toggle_paint_requests(),
        dlg.BUTTON_PAINT_REQUESTS_ON: lambda a: a.toggle_paint_requests(),
        dlg.BUTTON_PAINT_REQUESTS_OFF: lambda a: a.toggle_paint_requests(),
        dlg.BUTTON_STICKY_NOTES_RECALL: lambda a: a.toggle_sticky_notes_recall(),
        dlg.BUTTON_STICKY_NOTES_RECALL_ON: lambda a: a.toggle_sticky_notes_recall(),
        dlg.BUTTON_STICKY_NOTES_RECALL_OFF: lambda a: a.toggle_sticky_notes_recall(),
        dlg.BUTTON_KINITO_NOTES: lambda a: a.toggle_kinito_notes(),
        dlg.BUTTON_KINITO_NOTES_ON: lambda a: a.toggle_kinito_notes(),
        dlg.BUTTON_KINITO_NOTES_OFF: lambda a: a.toggle_kinito_notes(),
        dlg.BUTTON_SNORING: lambda a: a.toggle_snoring(),
        dlg.BUTTON_SNORING_ON: lambda a: a.toggle_snoring(),
        dlg.BUTTON_SNORING_OFF: lambda a: a.toggle_snoring(),
        dlg.BUTTON_SLEEP_TALK: lambda a: a.toggle_sleep_talk(),
        dlg.BUTTON_SLEEP_TALK_ON: lambda a: a.toggle_sleep_talk(),
        dlg.BUTTON_SLEEP_TALK_OFF: lambda a: a.toggle_sleep_talk(),
        dlg.BUTTON_SOUND_EFFECTS: lambda a: a.toggle_sound_effects(),
        dlg.BUTTON_SOUND_EFFECTS_ON: lambda a: a.toggle_sound_effects(),
        dlg.BUTTON_SOUND_EFFECTS_OFF: lambda a: a.toggle_sound_effects(),
        dlg.BUTTON_WINDOW_PLAY: lambda a: a.toggle_window_grab(),
        dlg.BUTTON_WINDOW_PLAY_ON: lambda a: a.toggle_window_grab(),
        dlg.BUTTON_WINDOW_PLAY_OFF: lambda a: a.toggle_window_grab(),
        dlg.BUTTON_TTS: lambda a: a.toggle_tts(),
        dlg.BUTTON_TTS_ON: lambda a: a.toggle_tts(),
        dlg.BUTTON_TTS_OFF: lambda a: a.toggle_tts(),
        dlg.BUTTON_PLAYER_FOCUS: lambda a: a.toggle_player_focus(),
        dlg.BUTTON_PLAYER_FOCUS_ON: lambda a: a.toggle_player_focus(),
        dlg.BUTTON_PLAYER_FOCUS_OFF: lambda a: a.toggle_player_focus(),
        dlg.BUTTON_MUSIC_COMMENTS: lambda a: a.toggle_music_comments(),
        dlg.BUTTON_MUSIC_COMMENTS_ON: lambda a: a.toggle_music_comments(),
        dlg.BUTTON_MUSIC_COMMENTS_OFF: lambda a: a.toggle_music_comments(),
        dlg.BUTTON_TTS_VOLUME: lambda a: a.offer_tts_volume_picker(),
        dlg.BUTTON_SFX_VOLUME: lambda a: a.offer_sfx_volume_menu(),
        dlg.BUTTON_AI_MODEL: lambda a: a.offer_ai_model_picker(),
        dlg.BUTTON_CURSOR: lambda a: a.offer_cursor_picker(),
        dlg.BUTTON_MUSIC_FOLDER: lambda a: a.root.after(0, a.choose_music_folder),
        dlg.BUTTON_EMOJI: lambda a: a.toggle_emoji_picker_setting(),
        dlg.BUTTON_EMOJI_ON: lambda a: a.toggle_emoji_picker_setting(),
        dlg.BUTTON_EMOJI_OFF: lambda a: a.toggle_emoji_picker_setting(),
        dlg.BUTTON_SPECIAL_DAYS: lambda a: a.toggle_special_days(),
        dlg.BUTTON_SPECIAL_DAYS_ON: lambda a: a.toggle_special_days(),
        dlg.BUTTON_SPECIAL_DAYS_OFF: lambda a: a.toggle_special_days(),
        dlg.BUTTON_MOOD_SYSTEM: lambda a: a.toggle_mood_system(),
        dlg.BUTTON_MOOD_SYSTEM_ON: lambda a: a.toggle_mood_system(),
        dlg.BUTTON_MOOD_SYSTEM_OFF: lambda a: a.toggle_mood_system(),
        dlg.BUTTON_COLOR_GUESS_VOICE: lambda a: a.toggle_color_guess_voice(),
        dlg.BUTTON_COLOR_GUESS_VOICE_ON: lambda a: a.toggle_color_guess_voice(),
        dlg.BUTTON_COLOR_GUESS_VOICE_OFF: lambda a: a.toggle_color_guess_voice(),
        dlg.BUTTON_TRIVIA_RECAP: lambda a: a.toggle_trivia_recap(),
        dlg.BUTTON_TRIVIA_RECAP_ON: lambda a: a.toggle_trivia_recap(),
        dlg.BUTTON_TRIVIA_RECAP_OFF: lambda a: a.toggle_trivia_recap(),
        dlg.BUTTON_TERMINAL: lambda a: a.toggle_terminal(),
        dlg.BUTTON_TERMINAL_ON: lambda a: a.toggle_terminal(),
        dlg.BUTTON_TERMINAL_OFF: lambda a: a.toggle_terminal(),
        dlg.BUTTON_CAMERA_PEEK: lambda a: a.toggle_camera_random_open(),
        dlg.BUTTON_CAMERA_PEEK_ON: lambda a: a.toggle_camera_random_open(),
        dlg.BUTTON_CAMERA_PEEK_OFF: lambda a: a.toggle_camera_random_open(),
        dlg.BUTTON_PETS_ON: lambda a: a.toggle_pets(),
        dlg.BUTTON_PETS_OFF: lambda a: a.toggle_pets(),
        dlg.BUTTON_RESET_MOOD: lambda a: a.reset_mood(),
        dlg.BUTTON_MENU_BUTTONS: lambda a: a.open_menu_button_settings(),
        dlg.BUTTON_ACTIVITIES: lambda a: a.open_activity_settings(),
        dlg.BUTTON_ADJUST_COLORS: lambda a: a.open_color_settings(),
        dlg.BUTTON_TEXT_SIZE: lambda a: a.open_text_size_settings(),
        dlg.BUTTON_SAVED_WEBSITES: lambda a: a.open_saved_website_settings(),
        dlg.BUTTON_BROWSER_SYSTEM: lambda a: a.toggle_browser_mode(),
        dlg.BUTTON_BROWSER_KINITO: lambda a: a.toggle_browser_mode(),
        dlg.BUTTON_TURN_ON_OFF: _open_settings_toggles_menu,
        dlg.BUTTON_SING_SONG: lambda a: a.say_random_poem(),
        dlg.BUTTON_POEM: lambda a: a.say_random_poem(),
        dlg.BUTTON_FUN_FACT: lambda a: a.say_random_fact(),
        dlg.BUTTON_REMEMBER: lambda a: a.open_memory_editor(),
        dlg.BUTTON_FORGET: lambda a: a.forget_memory(),
        dlg.BUTTON_VISIT_WEBSITE: lambda a: a.ask_browser_category(),
        dlg.BUTTON_PLAY_MUSIC: lambda a: a.open_music_player(),
        dlg.BUTTON_SHOW_PLAYER: lambda a: a.open_music_player(),
        dlg.BUTTON_PLAY_GAME: lambda a: a.offer_game_picker(),
        dlg.BUTTON_PAINT: lambda a: a.offer_paint_picker(),
        dlg.BUTTON_STICKY_NOTES: lambda a: a.offer_sticky_notes_picker(),
        dlg.BUTTON_GIVE_HUG: lambda a: a.give_hug(),
        dlg.BUTTON_PET: lambda a: a.spawn_pet(),
        dlg.BUTTON_PETS: lambda a: a.open_pet_settings(),
        dlg.BUTTON_TELL_TIME: lambda a: a.print_current_datetime(),
        dlg.BUTTON_KNOWN_SINCE: lambda a: a.say_known_since(),
        dlg.BUTTON_SHOW_CREDITS: lambda a: a.show_credits(),
        dlg.BUTTON_BACK: _open_main_menu,
    }


def _handle_modes_menu(app, response: str) -> None:
    """Handle Modes submenu selections."""
    if getattr(app, "paused", False) and response not in _MODES_SLEEP_BUTTONS:
        return
    if getattr(app, "_focus_mode", False) and response not in _MODES_FOCUS_BUTTONS:
        return
    action = _menu_action_handlers().get(response)
    if action:
        action(app)


def _handle_settings_menu(app, response: str) -> None:
    """Handle Settings submenu selections."""
    if getattr(app, "paused", False) or getattr(app, "_focus_mode", False):
        return
    action = _menu_action_handlers().get(response)
    if action:
        action(app)


def _handle_settings_toggles_menu(app, response: str) -> None:
    """Handle Settings on/off toggle selections."""
    if getattr(app, "paused", False) or getattr(app, "_focus_mode", False):
        return
    if response == dlg.BUTTON_BACK:
        _open_settings_menu(app)
        return
    action = _menu_action_handlers().get(response)
    if action:
        action(app)


def _handle_actions_menu(app, response: str) -> None:
    """Handle Actions submenu selections."""
    if getattr(app, "paused", False) or getattr(app, "_focus_mode", False):
        return
    action = _menu_action_handlers().get(response)
    if action:
        action(app)


def _handle_credits(app, response: str) -> None:
    """Open attribution links from the credits dialog."""
    links = {
        dlg.BUTTON_CREDITS_STEAM: credits.CREDITS_URL_STEAM,
        dlg.BUTTON_CREDITS_GITHUB: credits.CREDITS_URL_GITHUB,
        dlg.BUTTON_CREDITS_SNAKE_SOUND: credits.CREDITS_URL_SNAKE_SOUND,
    }
    url = links.get(response)
    if url:
        webbrowser.open(url)


def _handle_reminder(app, response: str) -> None:
    """Parse the duration from the reminder textbox and start the timer."""
    app.set_reminder(f"{response}")


def _handle_reminder_adjust(app, response: str) -> None:
    """Parse the duration from the adjust dialog and restart the timer."""
    app.adjust_reminder(f"{response}")


def _handle_reminder_manage(app, response: str) -> None:
    """Cancel or open the adjust flow for the active reminder."""
    if response == dlg.BUTTON_CANCEL_REMINDER:
        app.cancel_reminder()
    elif response == dlg.BUTTON_ADJUST_REMINDER:
        app.speak(dlg.REMINDER_ADJUST_PROMPT, 45, True)


def _handle_focus_timer(app, response: str) -> None:
    """Parse the duration from the focus-timer textbox and start the countdown."""
    app.set_focus_timer(f"{response}")


def _handle_focus_timer_adjust(app, response: str) -> None:
    """Parse the duration from the adjust dialog and restart the focus timer."""
    app.adjust_focus_timer(f"{response}")


def _handle_focus_timer_manage(app, response: str) -> None:
    """Cancel or open the adjust flow for the active focus timer."""
    if response == dlg.BUTTON_CANCEL_FOCUS_TIMER:
        app.cancel_focus_timer()
    elif response == dlg.BUTTON_ADJUST_FOCUS_TIMER:
        app.speak(dlg.FOCUS_TIMER_ADJUST_PROMPT, 45, True, allow_in_focus=True)


def _handle_story(app, response: str) -> None:
    """Accept or decline a pending short-story offer."""
    if response == dlg.BUTTON_SURE:
        app.say_pending_story()
    elif response == dlg.BUTTON_NOT_NOW:
        app._pending_story = None
        _speak_declined(app, dlg.STORY_DECLINED_LINES)


def _handle_browser_category(app, response: str) -> None:
    """Map a category button to open_allowed_site."""
    if response == dlg.BUTTON_BACK:
        _open_actions_menu(app)
        return
    category_map = {
        dlg.BUTTON_CATEGORY_ANIMALS: "animals",
        dlg.BUTTON_CATEGORY_KNOWLEDGE: "knowledge",
        dlg.BUTTON_CATEGORY_GAMES: "games",
        dlg.BUTTON_CATEGORY_HORROR: "horror",
    }
    if response == dlg.BUTTON_CATEGORY_RANDOM:
        category = pick_random_category()
    else:
        category = category_map.get(response)
    if category:
        app.open_allowed_site(category)


def _handle_poem(app, response: str) -> None:
    """Accept a poem, or reject it (with optional window minimizing)."""
    if response == dlg.BUTTON_YES:
        app.say_random_poem()
    elif response == dlg.BUTTON_POEM_REJECT:
        _speak_declined(app, dlg.POEM_REJECT_LINES)
        for _ in range(8):
            app.minimize_current_window()


def _handle_game_picker(app, response: str) -> None:
    """Open the quick-games or board-games submenu."""
    if response == dlg.BUTTON_BACK:
        _open_actions_menu(app)
        return
    actions = {
        dlg.BUTTON_QUICK_GAMES: lambda a: a.offer_quick_games(),
        dlg.BUTTON_BOARD_GAMES: lambda a: a.offer_board_games(),
    }
    action = actions.get(response)
    if action:
        action(app)


def _handle_paint_picker(app, response: str) -> None:
    """Open Paint canvas or gallery, or return to Actions."""
    if response == dlg.BUTTON_PAINT_DRAW:
        app.open_paint()
    elif response == dlg.BUTTON_PAINT_GALLERY:
        app.open_paint_gallery()
    elif response == dlg.BUTTON_BACK:
        _open_actions_menu(app)


def _handle_sticky_notes_picker(app, response: str) -> None:
    """Create a note or open the notes list, or return to Actions."""
    if response == dlg.BUTTON_STICKY_NOTE_NEW:
        app.open_sticky_note()
    elif response == dlg.BUTTON_STICKY_NOTE_LIST:
        app.open_sticky_notes_list()
    elif response == dlg.BUTTON_BACK:
        _open_actions_menu(app)


def _handle_quick_games(app, response: str) -> None:
    """Launch a quick mini-game or return to the top-level picker."""
    if response == dlg.BUTTON_BACK:
        app.offer_game_picker()
        return
    actions = {
        dlg.BUTTON_GAME_RPS: lambda a: a.start_rock_paper_scissors(),
        dlg.BUTTON_GAME_NUMBER_GUESS: lambda a: a.start_number_guess(),
        dlg.BUTTON_GAME_COIN_DICE: lambda a: a.start_coin_dice(),
        dlg.BUTTON_GAME_MAGIC_8_BALL: lambda a: a.start_magic_8_ball(),
        dlg.BUTTON_GAME_TRUE_FALSE: lambda a: a.start_true_false(),
    }
    action = actions.get(response)
    if action:
        action(app)


def _handle_trivia_pack(app, response: str) -> None:
    """Start a true-or-false round for the chosen pack, or return to quick games."""
    if response == dlg.BUTTON_BACK:
        app.offer_quick_games()
        return
    from content.trivia_questions import (
        PACK_ANIMALS,
        PACK_KINITO,
        PACK_MIXED,
        PACK_SEASONAL,
        PACK_SPOOKY,
        PACK_TECH,
    )

    pack_map = {
        dlg.BUTTON_TRIVIA_MIXED: PACK_MIXED,
        dlg.BUTTON_TRIVIA_ANIMALS: PACK_ANIMALS,
        dlg.BUTTON_TRIVIA_TECH: PACK_TECH,
        dlg.BUTTON_TRIVIA_SPOOKY: PACK_SPOOKY,
        dlg.BUTTON_TRIVIA_KINITO: PACK_KINITO,
        dlg.BUTTON_TRIVIA_SEASONAL: PACK_SEASONAL,
    }
    pack = pack_map.get(response)
    if pack is not None:
        app.start_true_false_pack(pack)


def _handle_memory_size(app, response: str) -> None:
    """Open Memory with the chosen pair count, or return to board games."""
    if response == dlg.BUTTON_BACK:
        app.offer_board_games()
        return
    size_map = {
        dlg.BUTTON_MEMORY_PAIRS_8: 8,
        dlg.BUTTON_MEMORY_PAIRS_12: 12,
        dlg.BUTTON_MEMORY_PAIRS_16: 16,
    }
    pair_count = size_map.get(response)
    if pair_count is not None:
        app.start_memory_with_pairs(pair_count)


def _handle_board_games(app, response: str) -> None:
    """Launch a board mini-game or return to the top-level picker."""
    if response == dlg.BUTTON_BACK:
        app.offer_game_picker()
        return
    actions = {
        dlg.BUTTON_GAME_TIC_TAC_TOE: lambda a: a.start_tic_tac_toe(),
        dlg.BUTTON_GAME_MEMORY: lambda a: a.start_memory(),
        dlg.BUTTON_GAME_BATTLESHIPS: lambda a: a.start_battleships(),
        dlg.BUTTON_GAME_SNAKE: lambda a: a.start_snake(),
        dlg.BUTTON_GAME_TETRIS: lambda a: a.start_tetris(),
        dlg.BUTTON_GAME_CONNECT_FOUR: lambda a: a.start_connect_four(),
        dlg.BUTTON_GAME_HANGMAN: lambda a: a.start_hangman(),
        dlg.BUTTON_GAME_MINESWEEPER: lambda a: a.start_minesweeper(),
        dlg.BUTTON_GAME_COLOR_GUESS: lambda a: a.start_color_guess(),
        dlg.BUTTON_GAME_SUDOKU: lambda a: a.start_sudoku(),
    }
    action = actions.get(response)
    if action:
        action(app)


def _offer_play_again(app, line: str, restart_fn, *, separator: str = " ") -> None:
    """Speak *line* and show Play Again / Back buttons."""
    app._play_again_restart = restart_fn
    app.speak(
        f"{line}{separator}{game_lines.pick_game_play_again_suffix(app)}",
        45,
        True,
        skip_ai=True,
    )


def _handle_play_again(app, response: str) -> None:
    """Restart the last quick game or return to the quick-games menu."""
    if response == dlg.BUTTON_PLAY_AGAIN:
        restart = getattr(app, "_play_again_restart", None)
        if restart:
            restart(app)
    elif response == dlg.BUTTON_BACK:
        app.offer_quick_games()


def _handle_tts_volume(app, response: str) -> None:
    """Apply a TTS volume preset from the picker."""
    volume_map = {
        dlg.BUTTON_TTS_VOLUME_SOFT: dlg.TTS_VOLUME_SOFT,
        dlg.BUTTON_TTS_VOLUME_NORMAL: dlg.TTS_VOLUME_NORMAL,
        dlg.BUTTON_TTS_VOLUME_LOUD: dlg.TTS_VOLUME_LOUD,
    }
    if response == dlg.BUTTON_BACK:
        _open_settings_menu(app)
        return
    volume = volume_map.get(response)
    if volume is not None and hasattr(app, "set_tts_volume"):
        app.set_tts_volume(volume)


def _handle_sfx_volume_menu(app, response: str) -> None:
    """Open the master or per-channel Soft/Normal/Loud picker."""
    if response == dlg.BUTTON_BACK:
        _open_settings_menu(app)
        return
    if response == dlg.BUTTON_SFX_ALL:
        if hasattr(app, "offer_sfx_volume_picker"):
            app.offer_sfx_volume_picker(channel_id=None)
        return
    button_to_channel = {label: channel_id for channel_id, label in _SFX_CHANNEL_BUTTONS.items()}
    channel_id = button_to_channel.get(response)
    if channel_id and hasattr(app, "offer_sfx_volume_picker"):
        app.offer_sfx_volume_picker(channel_id=channel_id)


def _handle_cursor_menu(app, response: str) -> None:
    """Apply a cursor style from the picker."""
    if response == dlg.BUTTON_BACK:
        _open_settings_menu(app)
        return
    styles = {
        dlg.BUTTON_CURSOR_SYSTEM: "system",
        dlg.BUTTON_CURSOR_POINTER: "pointer",
        dlg.BUTTON_CURSOR_HAND: "hand",
        dlg.BUTTON_CURSOR_SQUID: "squid",
    }
    style = styles.get(response)
    if style is not None and hasattr(app, "set_cursor_style"):
        app.set_cursor_style(style)


def _handle_ai_model(app, response: str) -> None:
    """Switch Kinito's Ollama chat model from the picker."""
    if response == dlg.BUTTON_BACK:
        _open_settings_menu(app)
        return
    choices = getattr(app, "_ai_model_choices", ()) or ()
    if response in choices and hasattr(app, "set_ollama_model"):
        app.set_ollama_model(response)


def _handle_sfx_volume(app, response: str) -> None:
    """Apply a sound-effects volume preset from the Soft/Normal/Loud picker."""
    volume_map = {
        dlg.BUTTON_TTS_VOLUME_SOFT: dlg.SFX_VOLUME_SOFT,
        dlg.BUTTON_TTS_VOLUME_NORMAL: dlg.SFX_VOLUME_NORMAL,
        dlg.BUTTON_TTS_VOLUME_LOUD: dlg.SFX_VOLUME_LOUD,
    }
    if response == dlg.BUTTON_BACK:
        if hasattr(app, "offer_sfx_volume_menu"):
            app.offer_sfx_volume_menu()
        else:
            _open_settings_menu(app)
        return
    volume = volume_map.get(response)
    if volume is None:
        return
    channel_id = getattr(app, "_sfx_volume_edit_channel", None)
    if (
        isinstance(channel_id, str)
        and channel_id
        and hasattr(app, "set_sfx_channel_volume")
    ):
        app.set_sfx_channel_volume(channel_id, volume)
    elif hasattr(app, "set_sfx_volume"):
        app.set_sfx_volume(volume)


def _handle_coin_dice_mode(app, response: str) -> None:
    """Choose coin flip or dice roll."""
    if response == dlg.BUTTON_FLIP_COIN:
        app.speak(dlg.COIN_FLIP_QUESTION, 45, True)
    elif response == dlg.BUTTON_ROLL_DICE:
        app.speak(dlg.DICE_GUESS_QUESTION, 45, True)


def _handle_coin_flip(app, response: str) -> None:
    """Resolve a coin-flip guess."""
    from kinito.features.mood import GAME_KINITO_WIN, GAME_PLAYER_WIN

    guess_map = {
        dlg.BUTTON_HEADS: HEADS,
        dlg.BUTTON_TAILS: TAILS,
    }
    guess = guess_map.get(response)
    if guess is None:
        return
    result = flip_coin()
    fmt = {"guess": guess, "result": result}
    if coin_outcome(guess, result) == "win":
        line = game_lines.pick_game_line(app, game_lines.COIN_WIN_LINES, "win").format(**fmt)
        _report_game_outcome(app, GAME_PLAYER_WIN)
    else:
        line = game_lines.pick_game_line(app, game_lines.COIN_LOSE_LINES, "lose").format(**fmt)
        _report_game_outcome(app, GAME_KINITO_WIN)
    _offer_play_again(app, line, lambda a: a.speak(dlg.COIN_FLIP_QUESTION, 45, True))


def _handle_dice_guess(app, response: str) -> None:
    """Resolve a dice-guess attempt."""
    from kinito.features.mood import GAME_KINITO_WIN, GAME_PLAYER_WIN

    if response not in dlg.DICE_CHOICES:
        return
    guess = int(response)
    roll = roll_dice()
    fmt = {"guess": guess, "roll": roll}
    if dice_outcome(guess, roll) == "win":
        line = game_lines.pick_game_line(app, game_lines.DICE_WIN_LINES, "win").format(**fmt)
        _report_game_outcome(app, GAME_PLAYER_WIN)
    else:
        line = game_lines.pick_game_line(app, game_lines.DICE_LOSE_LINES, "lose").format(**fmt)
        _report_game_outcome(app, GAME_KINITO_WIN)
    _offer_play_again(app, line, lambda a: a.speak(dlg.DICE_GUESS_QUESTION, 45, True))


def _handle_magic_8_ball(app, response: str) -> None:
    """Answer a Magic 8-Ball question."""
    question = response.strip()
    if not question:
        app.speak(dlg.pick_line(game_lines.MAGIC_8_BALL_INVALID_LINES), skip_ai=True)
        app.speak(dlg.MAGIC_8_BALL_QUESTION, 45, True)
        return
    answer = pick_8ball_answer()
    line = dlg.pick_line(game_lines.MAGIC_8_BALL_ANSWER_LINES).format(
        question=question,
        answer=answer,
    )
    _offer_play_again(app, line, lambda a: a.start_magic_8_ball())


def _trivia_recap(history) -> str:
    """Return a spoken recap listing each round question with its correct answer."""
    items = [
        f"{question.statement.rstrip('.!?')}: {'true' if question.answer else 'false'}."
        for question in history
    ]
    return "\n".join([game_lines.TRIVIA_RECAP_INTRO, *items])


def _handle_true_false(app, response: str) -> None:
    """Check a true-or-false answer and continue or end the round."""
    from kinito.features.mood import GAME_KINITO_WIN, GAME_PLAYER_WIN

    if response not in (dlg.BUTTON_TRUE, dlg.BUTTON_FALSE):
        return
    question = getattr(app, "_trivia_current", None)
    if question is None:
        return

    player_said_true = response == dlg.BUTTON_TRUE
    correct = check_answer(question, player_said_true)
    if correct:
        app._trivia_score = getattr(app, "_trivia_score", 0) + 1
        feedback = dlg.pick_line(game_lines.TRIVIA_CORRECT_LINES)
    else:
        correct_label = "true" if question.answer else "false"
        feedback = dlg.pick_line(game_lines.TRIVIA_WRONG_LINES).format(correct=correct_label)

    history = getattr(app, "_trivia_history", None)
    if not isinstance(history, list):
        history = []
        app._trivia_history = history
    history.append(question)

    app._trivia_round = getattr(app, "_trivia_round", 0) + 1
    app._trivia_current = None

    if app._trivia_round >= ROUND_SIZE:
        score = app._trivia_score
        total = ROUND_SIZE
        summary: dict = {"best": score, "streak": 0, "new_best": False}
        scores_fn = getattr(app, "game_scores", None)
        if callable(scores_fn):
            store = scores_fn()
            record = getattr(store, "record_trivia_score", None)
            if callable(record):
                recorded = record(score, total=total)
                if isinstance(recorded, dict):
                    summary = recorded
        fmt = {
            "score": score,
            "total": total,
            "best": summary.get("best", score),
            "streak": summary.get("streak", 0),
        }
        pool = (
            game_lines.TRIVIA_NEW_BEST_LINES
            if summary.get("new_best")
            else game_lines.TRIVIA_ROUND_END_LINES
        )
        line = dlg.pick_line(pool).format(**fmt)
        recap_enabled = getattr(app, "is_trivia_recap_enabled", None)
        if not callable(recap_enabled) or recap_enabled():
            line = f"{line}\n{_trivia_recap(history)}"
        outcome = GAME_PLAYER_WIN if score >= 3 else GAME_KINITO_WIN
        _report_game_outcome(app, outcome)
        pack = getattr(app, "_trivia_pack", None)
        _offer_play_again(
            app, line, lambda a, p=pack: a.start_true_false_pack(p), separator="\n"
        )
        return

    app.speak(feedback, 45, False, skip_ai=True)
    app._ask_next_trivia()


def _handle_rps(app, response: str) -> None:
    """Resolve a rock-paper-scissors round."""
    from kinito.features.mood import GAME_DRAW, GAME_KINITO_WIN, GAME_PLAYER_WIN

    if response not in MOVES:
        return
    kinito_move = random.choice(MOVES)
    outcome = rps_winner(response, kinito_move)
    move_names = {
        dlg.BUTTON_ROCK: "rock",
        dlg.BUTTON_PAPER: "paper",
        dlg.BUTTON_SCISSORS: "scissors",
    }
    fmt = {
        "player_move": move_names[response],
        "kinito_move": move_names[kinito_move],
    }
    if outcome == "player":
        line = game_lines.pick_game_line(app, game_lines.RPS_WIN_LINES, "win").format(**fmt)
        _report_game_outcome(app, GAME_PLAYER_WIN)
    elif outcome == "kinito":
        line = game_lines.pick_game_line(app, game_lines.RPS_LOSE_LINES, "lose").format(**fmt)
        _report_game_outcome(app, GAME_KINITO_WIN)
    else:
        line = game_lines.pick_game_line(app, game_lines.RPS_DRAW_LINES, "draw").format(**fmt)
        _report_game_outcome(app, GAME_DRAW)
    _offer_play_again(app, line, lambda a: a.start_rock_paper_scissors())


def _handle_number_guess(app, response: str) -> None:
    """Process a number-guess attempt."""
    from kinito.features.mood import GAME_KINITO_WIN, GAME_PLAYER_WIN

    target = getattr(app, "_number_guess_target", None)
    if target is None:
        return

    guess = parse_guess(response)
    if guess is None or not is_valid_guess(guess):
        app.speak(dlg.pick_line(game_lines.NUMBER_GUESS_INVALID_LINES), skip_ai=True)
        app.speak(dlg.NUMBER_GUESS_QUESTION, 45, True)
        return

    app._number_guess_attempts = getattr(app, "_number_guess_attempts", 0) + 1
    app._number_guess_guesses = getattr(app, "_number_guess_guesses", []) + [guess]
    result = compare_guess(guess, target)

    if result == "correct":
        attempts = app._number_guess_attempts
        app._number_guess_target = None
        is_new_best = False
        best = attempts
        scores_fn = getattr(app, "game_scores", None)
        if callable(scores_fn):
            store = scores_fn()
            record = getattr(store, "record_number_guess_attempts", None)
            get_best = getattr(store, "number_guess_best_attempts", None)
            if callable(record):
                is_new_best = bool(record(attempts))
            if callable(get_best):
                recorded_best = get_best()
                if isinstance(recorded_best, int):
                    best = recorded_best
        fmt = {"answer": target, "attempts": attempts, "best": best}
        pool = (
            game_lines.NUMBER_GUESS_NEW_BEST_LINES
            if is_new_best
            else game_lines.NUMBER_GUESS_WIN_LINES
        )
        line = dlg.pick_line(pool).format(**fmt)
        _report_game_outcome(app, GAME_PLAYER_WIN)
        _offer_play_again(app, line, lambda a: a.start_number_guess())
        return

    if app._number_guess_attempts >= MAX_ATTEMPTS:
        app._number_guess_target = None
        line = game_lines.pick_game_line(app, game_lines.NUMBER_GUESS_GIVE_UP_LINES, "lose").format(answer=target)
        _report_game_outcome(app, GAME_KINITO_WIN)
        _offer_play_again(app, line, lambda a: a.start_number_guess())
        return

    if result == "higher":
        hint = dlg.pick_line(game_lines.NUMBER_GUESS_HIGHER_LINES)
    else:
        hint = dlg.pick_line(game_lines.NUMBER_GUESS_LOWER_LINES)
    app.speak(hint, 45, True, skip_ai=True)


# --- Registry (order matters: more specific markers first) ---

DIALOG_SPECS: tuple[DialogSpec, ...] = (
    DialogSpec(
        dlg.MENU_PROMPT,
        DialogUI("buttons"),
        _handle_menu,
    ),
    DialogSpec(
        dlg.MODES_MENU_MARKER,
        DialogUI("buttons"),
        _handle_modes_menu,
    ),
    DialogSpec(
        dlg.SETTINGS_MENU_MARKER,
        DialogUI("buttons"),
        _handle_settings_menu,
    ),
    DialogSpec(
        dlg.SETTINGS_TOGGLES_MARKER,
        DialogUI("buttons"),
        _handle_settings_toggles_menu,
    ),
    DialogSpec(
        dlg.AI_MODEL_MARKER,
        DialogUI("buttons"),
        _handle_ai_model,
    ),
    DialogSpec(
        dlg.CURSOR_MENU_MARKER,
        DialogUI("buttons"),
        _handle_cursor_menu,
    ),
    DialogSpec(
        dlg.SFX_VOLUME_MENU_MARKER,
        DialogUI("buttons"),
        _handle_sfx_volume_menu,
    ),
    DialogSpec(
        dlg.SFX_VOLUME_MARKER,
        DialogUI(
            "buttons",
            buttons=(
                dlg.BUTTON_TTS_VOLUME_SOFT,
                dlg.BUTTON_TTS_VOLUME_NORMAL,
                dlg.BUTTON_TTS_VOLUME_LOUD,
                dlg.BUTTON_BACK,
            ),
        ),
        _handle_sfx_volume,
    ),
    DialogSpec(
        dlg.TTS_VOLUME_MARKER,
        DialogUI(
            "buttons",
            buttons=(
                dlg.BUTTON_TTS_VOLUME_SOFT,
                dlg.BUTTON_TTS_VOLUME_NORMAL,
                dlg.BUTTON_TTS_VOLUME_LOUD,
                dlg.BUTTON_BACK,
            ),
        ),
        _handle_tts_volume,
    ),
    DialogSpec(
        dlg.ACTIONS_MENU_MARKER,
        DialogUI("buttons"),
        _handle_actions_menu,
    ),
    DialogSpec(
        credits.CREDITS_MARKER,
        DialogUI(
            "buttons",
            buttons=(
                dlg.BUTTON_CREDITS_STEAM,
                dlg.BUTTON_CREDITS_GITHUB,
                dlg.BUTTON_CREDITS_SNAKE_SOUND,
            ),
        ),
        _handle_credits,
    ),
    DialogSpec(
        dlg.QUICK_GAMES_MARKER,
        DialogUI(
            "buttons",
            buttons=(
                dlg.BUTTON_GAME_RPS,
                dlg.BUTTON_GAME_NUMBER_GUESS,
                dlg.BUTTON_GAME_COIN_DICE,
                dlg.BUTTON_GAME_MAGIC_8_BALL,
                dlg.BUTTON_GAME_TRUE_FALSE,
                dlg.BUTTON_BACK,
            ),
        ),
        _handle_quick_games,
    ),
    DialogSpec(
        dlg.BOARD_GAMES_MARKER,
        DialogUI(
            "buttons",
            buttons=(
                dlg.BUTTON_GAME_TIC_TAC_TOE,
                dlg.BUTTON_GAME_MEMORY,
                dlg.BUTTON_GAME_BATTLESHIPS,
                dlg.BUTTON_GAME_SNAKE,
                dlg.BUTTON_GAME_TETRIS,
                dlg.BUTTON_GAME_CONNECT_FOUR,
                dlg.BUTTON_GAME_HANGMAN,
                dlg.BUTTON_GAME_MINESWEEPER,
                dlg.BUTTON_GAME_COLOR_GUESS,
                dlg.BUTTON_GAME_SUDOKU,
                dlg.BUTTON_BACK,
            ),
        ),
        _handle_board_games,
    ),
    DialogSpec(
        dlg.GAME_PLAY_AGAIN_MARKER,
        DialogUI(
            "buttons",
            buttons=(dlg.BUTTON_PLAY_AGAIN, dlg.BUTTON_BACK),
        ),
        _handle_play_again,
    ),
    DialogSpec(
        dlg.COIN_DICE_MARKER,
        DialogUI(
            "buttons",
            buttons=(dlg.BUTTON_FLIP_COIN, dlg.BUTTON_ROLL_DICE),
        ),
        _handle_coin_dice_mode,
    ),
    DialogSpec(
        dlg.COIN_FLIP_MARKER,
        DialogUI(
            "buttons",
            buttons=(dlg.BUTTON_HEADS, dlg.BUTTON_TAILS),
        ),
        _handle_coin_flip,
    ),
    DialogSpec(
        dlg.DICE_GUESS_MARKER,
        DialogUI(
            "buttons",
            buttons=dlg.DICE_CHOICES,
        ),
        _handle_dice_guess,
    ),
    DialogSpec(
        dlg.MAGIC_8_BALL_MARKER,
        DialogUI("textbox", textbox_prompt=dlg.MAGIC_8_BALL_QUESTION),
        _handle_magic_8_ball,
    ),
    DialogSpec(
        dlg.TRIVIA_PACK_MARKER,
        DialogUI(
            "buttons",
            buttons=(
                dlg.BUTTON_TRIVIA_MIXED,
                dlg.BUTTON_TRIVIA_ANIMALS,
                dlg.BUTTON_TRIVIA_TECH,
                dlg.BUTTON_TRIVIA_SPOOKY,
                dlg.BUTTON_TRIVIA_KINITO,
                dlg.BUTTON_TRIVIA_SEASONAL,
                dlg.BUTTON_BACK,
            ),
        ),
        _handle_trivia_pack,
    ),
    DialogSpec(
        dlg.MEMORY_SIZE_MARKER,
        DialogUI(
            "buttons",
            buttons=(
                dlg.BUTTON_MEMORY_PAIRS_8,
                dlg.BUTTON_MEMORY_PAIRS_12,
                dlg.BUTTON_MEMORY_PAIRS_16,
                dlg.BUTTON_BACK,
            ),
        ),
        _handle_memory_size,
    ),
    DialogSpec(
        dlg.TRUE_FALSE_MARKER,
        DialogUI(
            "buttons",
            buttons=(dlg.BUTTON_TRUE, dlg.BUTTON_FALSE),
        ),
        _handle_true_false,
    ),
    DialogSpec(
        dlg.GAME_PICKER_MARKER,
        DialogUI(
            "buttons",
            buttons=(
                dlg.BUTTON_QUICK_GAMES,
                dlg.BUTTON_BOARD_GAMES,
                dlg.BUTTON_BACK,
            ),
        ),
        _handle_game_picker,
    ),
    DialogSpec(
        dlg.PAINT_PICKER_MARKER,
        DialogUI(
            "buttons",
            buttons=(
                dlg.BUTTON_PAINT_DRAW,
                dlg.BUTTON_PAINT_GALLERY,
                dlg.BUTTON_BACK,
            ),
        ),
        _handle_paint_picker,
    ),
    DialogSpec(
        dlg.STICKY_NOTES_PICKER_MARKER,
        DialogUI(
            "buttons",
            buttons=(
                dlg.BUTTON_STICKY_NOTE_NEW,
                dlg.BUTTON_STICKY_NOTE_LIST,
                dlg.BUTTON_BACK,
            ),
        ),
        _handle_sticky_notes_picker,
    ),
    DialogSpec(
        dlg.RPS_MARKER,
        DialogUI(
            "buttons",
            buttons=(dlg.BUTTON_ROCK, dlg.BUTTON_PAPER, dlg.BUTTON_SCISSORS),
        ),
        _handle_rps,
    ),
    DialogSpec(
        dlg.NUMBER_GUESS_MARKER,
        DialogUI("textbox", textbox_prompt=dlg.NUMBER_GUESS_QUESTION),
        _handle_number_guess,
    ),
    DialogSpec(
        dlg.FOCUS_TIMER_MINUTES_PROMPT,
        DialogUI("textbox", textbox_prompt=dlg.FOCUS_TIMER_MINUTES_PROMPT),
        _handle_focus_timer,
    ),
    DialogSpec(
        dlg.FOCUS_TIMER_MANAGE_PROMPT,
        DialogUI(
            "buttons",
            buttons=(dlg.BUTTON_ADJUST_FOCUS_TIMER, dlg.BUTTON_CANCEL_FOCUS_TIMER),
        ),
        _handle_focus_timer_manage,
    ),
    DialogSpec(
        dlg.FOCUS_TIMER_ADJUST_PROMPT,
        DialogUI("textbox", textbox_prompt=dlg.FOCUS_TIMER_ADJUST_PROMPT),
        _handle_focus_timer_adjust,
    ),
    DialogSpec(
        dlg.REMINDER_MINUTES_PROMPT,
        DialogUI("textbox", textbox_prompt=dlg.REMINDER_MINUTES_PROMPT),
        _handle_reminder,
    ),
    DialogSpec(
        dlg.REMINDER_MANAGE_PROMPT,
        DialogUI(
            "buttons",
            buttons=(dlg.BUTTON_ADJUST_REMINDER, dlg.BUTTON_CANCEL_REMINDER),
        ),
        _handle_reminder_manage,
    ),
    DialogSpec(
        dlg.REMINDER_ADJUST_PROMPT,
        DialogUI("textbox", textbox_prompt=dlg.REMINDER_ADJUST_PROMPT),
        _handle_reminder_adjust,
    ),
    # Browser category before browser question (both use distinct markers)
    DialogSpec(
        dlg.BROWSER_CATEGORY_MARKER,
        DialogUI(
            "buttons",
            buttons=(
                dlg.BUTTON_CATEGORY_ANIMALS,
                dlg.BUTTON_CATEGORY_KNOWLEDGE,
                dlg.BUTTON_CATEGORY_GAMES,
                dlg.BUTTON_CATEGORY_HORROR,
                dlg.BUTTON_CATEGORY_RANDOM,
                dlg.BUTTON_BACK,
            ),
        ),
        _handle_browser_category,
    ),
    DialogSpec(
        dlg.STORY_QUESTION_MARKER,
        DialogUI("buttons", buttons=(dlg.BUTTON_SURE, dlg.BUTTON_NOT_NOW)),
        _handle_story,
    ),
    DialogSpec(
        dlg.DAY_QUESTION,
        DialogUI(
            "buttons",
            buttons=(dlg.BUTTON_GOOD, dlg.BUTTON_NEUTRAL, dlg.BUTTON_BAD),
        ),
        _good_bad_with_mood_memory(
            dlg.DAY_GOOD_LINES, dlg.DAY_BAD_LINES, dlg.DAY_NEUTRAL_LINES
        ),
    ),
    DialogSpec(
        dlg.ENERGY_QUESTION,
        DialogUI(
            "buttons",
            buttons=(dlg.BUTTON_ENERGETIC, dlg.BUTTON_NEUTRAL, dlg.BUTTON_TIRED),
        ),
        _buttons_with_daily_fact(
            fact_key="energy_today",
            topic="energy_today",
            choices=(
                (dlg.BUTTON_ENERGETIC, "high", dlg.ENERGY_HIGH_LINES),
                (dlg.BUTTON_NEUTRAL, "neutral", dlg.ENERGY_NEUTRAL_LINES),
                (dlg.BUTTON_TIRED, "low", dlg.ENERGY_LOW_LINES),
            ),
        ),
    ),
    DialogSpec(
        dlg.FOCUS_QUESTION,
        DialogUI(
            "buttons",
            buttons=(dlg.BUTTON_BUSY, dlg.BUTTON_NEUTRAL, dlg.BUTTON_CHILL),
        ),
        _buttons_with_daily_fact(
            fact_key="focus_today",
            topic="focus_today",
            choices=(
                (dlg.BUTTON_BUSY, "busy", dlg.FOCUS_BUSY_LINES),
                (dlg.BUTTON_NEUTRAL, "neutral", dlg.FOCUS_NEUTRAL_LINES),
                (dlg.BUTTON_CHILL, "chill", dlg.FOCUS_CHILL_LINES),
            ),
        ),
    ),
    DialogSpec(
        dlg.PLANS_TONIGHT_QUESTION,
        DialogUI("textbox", textbox_prompt=dlg.PLANS_TONIGHT_QUESTION),
        _text_format_with_daily_memory(
            "plans_tonight", "plans_tonight", dlg.PLANS_TONIGHT_RESPONSES
        ),
    ),
    DialogSpec(
        dlg.COLOR_QUESTION,
        DialogUI("textbox", textbox_prompt=dlg.COLOR_QUESTION),
        _text_format_with_memory(dlg.COLOR_QUESTION, "favorite_colors", dlg.COLOR_RESPONSES),
    ),
    DialogSpec(
        dlg.PROGRAMMING_QUESTION,
        DialogUI("buttons", buttons=(dlg.BUTTON_YES, dlg.BUTTON_NO)),
        _yes_no_lines_with_memory(
            dlg.PROGRAMMING_QUESTION,
            "likes_programming",
            dlg.PROGRAMMING_YES_LINES,
            dlg.PROGRAMMING_NO_LINES,
        ),
    ),
    DialogSpec(
        dlg.HOBBY_QUESTION,
        DialogUI("textbox", textbox_prompt=dlg.HOBBY_QUESTION),
        _text_format_with_memory(dlg.HOBBY_QUESTION, "hobbies", dlg.HOBBY_RESPONSES),
    ),
    DialogSpec(
        dlg.GAME_QUESTION,
        DialogUI("buttons", buttons=(dlg.BUTTON_OKAY, dlg.BUTTON_NOT_NOW)),
        _okay_not_now(lambda a: a.offer_game_picker(), dlg.GAME_DECLINED_LINES),
    ),
    DialogSpec(
        dlg.IMAGE_QUESTION,
        DialogUI("buttons", buttons=(dlg.BUTTON_OKAY, dlg.BUTTON_NOT_NOW)),
        _okay_not_now(
            lambda a: a.show_image(),
            dlg.IMAGE_BUSY_LINES,
            minimize_count=8,
            speak_pitch=20,
        ),
    ),
    DialogSpec(
        dlg.FOOD_QUESTION,
        DialogUI("textbox", textbox_prompt=dlg.FOOD_QUESTION),
        _text_format_with_memory(dlg.FOOD_QUESTION, "favorite_food", dlg.FOOD_RESPONSES),
    ),
    DialogSpec(
        dlg.POEM_QUESTION,
        DialogUI("buttons", buttons=(dlg.BUTTON_YES, dlg.BUTTON_POEM_REJECT)),
        _handle_poem,
    ),
    DialogSpec(
        dlg.FUN_FACT_QUESTION,
        DialogUI("buttons", buttons=(dlg.BUTTON_SURE, dlg.BUTTON_NOT_NOW)),
        _sure_decline(lambda a: a.say_random_fact(), dlg.FACT_DECLINED_LINES),
    ),
    DialogSpec(
        dlg.CAMERA_QUESTION_MARKER,
        DialogUI("buttons", buttons=(dlg.BUTTON_YES, dlg.BUTTON_NO)),
        _yes_no(lambda a: a.root.after(0, a.open_camera), dlg.CAMERA_DECLINED_LINES),
    ),
    DialogSpec(
        dlg.CHAT_INVITE_MARKER,
        DialogUI("buttons", buttons=(dlg.BUTTON_YES, dlg.BUTTON_NO)),
        _yes_no(lambda a: a.start_chat(), dlg.CHAT_INVITE_DECLINED_LINES),
    ),
    DialogSpec(
        dlg.BROWSER_QUESTION_MARKER,
        DialogUI("buttons", buttons=(dlg.BUTTON_YES, dlg.BUTTON_NO)),
        _yes_no(lambda a: a.ask_browser_category(), dlg.BROWSER_DECLINED_LINES),
    ),
    DialogSpec(
        dlg.MUSIC_PLAYER_QUESTION_MARKER,
        DialogUI("buttons", buttons=(dlg.BUTTON_YES, dlg.BUTTON_NO)),
        _yes_no(lambda a: a.open_music_player(), dlg.MUSIC_PLAYER_DECLINED_LINES),
    ),
    DialogSpec(
        MUSIC_PAUSE_NUDGE_MARKER,
        DialogUI("buttons", buttons=(dlg.BUTTON_YES, dlg.BUTTON_NO)),
        _yes_no(
            lambda a: a.resume_user_music_if_paused(),
            MUSIC_PAUSE_NUDGE_DECLINED_LINES,
        ),
    ),
    DialogSpec(
        dlg.HUG_QUESTION_MARKER,
        DialogUI("buttons", buttons=(dlg.BUTTON_YES, dlg.BUTTON_NO)),
        _hug_yes_no(),
    ),
    DialogSpec(
        dlg.TRUST_QUESTION,
        DialogUI("buttons", buttons=(dlg.BUTTON_YES, dlg.BUTTON_NO)),
        _yes_no_lines(dlg.TRUST_YES_LINES, dlg.TRUST_NO_LINES),
    ),
    DialogSpec(
        dlg.SEASON_QUESTION,
        DialogUI("textbox", textbox_prompt=dlg.SEASON_QUESTION),
        _text_format_with_memory(dlg.SEASON_QUESTION, "favorite_seasons", dlg.SEASON_RESPONSES),
    ),
    DialogSpec(
        dlg.PET_QUESTION,
        DialogUI("textbox", textbox_prompt=dlg.PET_QUESTION),
        _text_format_with_memory(dlg.PET_QUESTION, "pets", dlg.PET_RESPONSES),
    ),
    DialogSpec(
        dlg.SLEEP_QUESTION,
        DialogUI("buttons", buttons=(dlg.BUTTON_YES, dlg.BUTTON_NO)),
        _yes_no_lines(dlg.SLEEP_YES_LINES, dlg.SLEEP_NO_LINES),
    ),
    DialogSpec(
        dlg.NAME_QUESTION,
        DialogUI("textbox", textbox_prompt=dlg.NAME_QUESTION),
        _text_format_with_memory(dlg.NAME_QUESTION, "user_names", dlg.NAME_RESPONSES),
    ),
    DialogSpec(
        dlg.BORED_QUESTION,
        DialogUI("buttons", buttons=(dlg.BUTTON_YES, dlg.BUTTON_NO)),
        _yes_no_lines(dlg.BORED_YES_LINES, dlg.BORED_NO_LINES),
    ),
    DialogSpec(
        dlg.MUSIC_QUESTION,
        DialogUI("buttons", buttons=(dlg.BUTTON_YES, dlg.BUTTON_NO)),
        _yes_no_lines_with_memory(
            dlg.MUSIC_QUESTION,
            "likes_music",
            dlg.MUSIC_YES_LINES,
            dlg.MUSIC_NO_LINES,
        ),
    ),
    DialogSpec(
        dlg.BOOK_QUESTION,
        DialogUI("textbox", textbox_prompt=dlg.BOOK_QUESTION),
        _text_format_with_memory(dlg.BOOK_QUESTION, "favorite_book", dlg.BOOK_RESPONSES),
    ),
    DialogSpec(
        dlg.COFFEE_QUESTION,
        DialogUI("buttons", buttons=(dlg.BUTTON_YES, dlg.BUTTON_NO)),
        _yes_no_lines_with_memory(
            dlg.COFFEE_QUESTION,
            "likes_coffee",
            dlg.COFFEE_YES_LINES,
            dlg.COFFEE_NO_LINES,
        ),
    ),
    DialogSpec(
        dlg.BIRTHDAY_CONSENT_QUESTION,
        DialogUI("buttons", buttons=(dlg.BUTTON_YES, dlg.BUTTON_NO)),
        _handle_birthday_consent,
    ),
    DialogSpec(
        dlg.BIRTHDAY_DATE_MARKER,
        DialogUI("textbox", textbox_prompt=dlg.BIRTHDAY_DATE_QUESTION),
        _handle_birthday_date,
    ),
    DialogSpec(
        dlg.DRINK_QUESTION,
        DialogUI("textbox", textbox_prompt=dlg.DRINK_QUESTION),
        _text_format_with_memory(dlg.DRINK_QUESTION, "favorite_drink", dlg.DRINK_RESPONSES),
    ),
    DialogSpec(
        dlg.JOKE_QUESTION,
        DialogUI("buttons", buttons=(dlg.BUTTON_SURE, dlg.BUTTON_NOT_NOW)),
        _sure_decline(lambda a: a.say_random_joke(), dlg.JOKE_DECLINED_LINES),
    ),
    DialogSpec(
        dlg.MOVIE_QUESTION,
        DialogUI("textbox", textbox_prompt=dlg.MOVIE_QUESTION),
        _text_format_with_memory(dlg.MOVIE_QUESTION, "favorite_movie", dlg.MOVIE_RESPONSES),
    ),
    DialogSpec(
        dlg.JOB_QUESTION,
        DialogUI("textbox", textbox_prompt=dlg.JOB_QUESTION),
        _text_format_with_memory(dlg.JOB_QUESTION, "job", dlg.JOB_RESPONSES),
    ),
    DialogSpec(
        dlg.FAVORITE_GAME_QUESTION,
        DialogUI("textbox", textbox_prompt=dlg.FAVORITE_GAME_QUESTION),
        _text_format_with_memory(
            dlg.FAVORITE_GAME_QUESTION, "favorite_game", dlg.FAVORITE_GAME_RESPONSES
        ),
    ),
    DialogSpec(
        dlg.BEDTIME_QUESTION,
        DialogUI("textbox", textbox_prompt=dlg.BEDTIME_QUESTION),
        _text_format_with_memory(dlg.BEDTIME_QUESTION, "bedtime", dlg.BEDTIME_RESPONSES),
    ),
    DialogSpec(
        dlg.SHOW_QUESTION,
        DialogUI("textbox", textbox_prompt=dlg.SHOW_QUESTION),
        _text_format_with_memory(dlg.SHOW_QUESTION, "favorite_show", dlg.SHOW_RESPONSES),
    ),
    DialogSpec(
        dlg.ARTIST_QUESTION,
        DialogUI("textbox", textbox_prompt=dlg.ARTIST_QUESTION),
        _text_format_with_memory(dlg.ARTIST_QUESTION, "favorite_artist", dlg.ARTIST_RESPONSES),
    ),
    DialogSpec(
        dlg.ANIMAL_QUESTION,
        DialogUI("textbox", textbox_prompt=dlg.ANIMAL_QUESTION),
        _text_format_with_memory(dlg.ANIMAL_QUESTION, "favorite_animal", dlg.ANIMAL_RESPONSES),
    ),
    DialogSpec(
        dlg.COMFORT_FOOD_QUESTION,
        DialogUI("textbox", textbox_prompt=dlg.COMFORT_FOOD_QUESTION),
        _text_format_with_memory(
            dlg.COMFORT_FOOD_QUESTION, "comfort_food", dlg.COMFORT_FOOD_RESPONSES
        ),
    ),
    DialogSpec(
        dlg.DREAM_DESTINATION_QUESTION,
        DialogUI("textbox", textbox_prompt=dlg.DREAM_DESTINATION_QUESTION),
        _text_format_with_memory(
            dlg.DREAM_DESTINATION_QUESTION,
            "dream_destination",
            dlg.DREAM_DESTINATION_RESPONSES,
        ),
    ),
    DialogSpec(
        dlg.FAVORITE_APP_QUESTION,
        DialogUI("textbox", textbox_prompt=dlg.FAVORITE_APP_QUESTION),
        _text_format_with_memory(
            dlg.FAVORITE_APP_QUESTION, "favorite_app", dlg.FAVORITE_APP_RESPONSES
        ),
    ),
    DialogSpec(
        dlg.MORNING_DRINK_QUESTION,
        DialogUI("textbox", textbox_prompt=dlg.MORNING_DRINK_QUESTION),
        _text_format_with_memory(
            dlg.MORNING_DRINK_QUESTION, "morning_drink", dlg.MORNING_DRINK_RESPONSES
        ),
    ),
    DialogSpec(
        dlg.WAKE_TIME_QUESTION,
        DialogUI("textbox", textbox_prompt=dlg.WAKE_TIME_QUESTION),
        _text_format_with_memory(dlg.WAKE_TIME_QUESTION, "wake_time", dlg.WAKE_TIME_RESPONSES),
    ),
    DialogSpec(
        dlg.CITY_QUESTION,
        DialogUI("textbox", textbox_prompt=dlg.CITY_QUESTION),
        _text_format_with_memory(dlg.CITY_QUESTION, "home_city", dlg.CITY_RESPONSES),
    ),
    DialogSpec(
        dlg.CHRONOTYPE_QUESTION,
        DialogUI("textbox", textbox_prompt=dlg.CHRONOTYPE_QUESTION),
        _text_format_with_memory(
            dlg.CHRONOTYPE_QUESTION, "chronotype", dlg.CHRONOTYPE_RESPONSES
        ),
    ),
    DialogSpec(
        dlg.LANGUAGES_QUESTION,
        DialogUI("textbox", textbox_prompt=dlg.LANGUAGES_QUESTION),
        _text_format_with_memory(dlg.LANGUAGES_QUESTION, "languages", dlg.LANGUAGES_RESPONSES),
    ),
    DialogSpec(
        dlg.RAIN_QUESTION,
        DialogUI("buttons", buttons=(dlg.BUTTON_YES, dlg.BUTTON_NO)),
        _yes_no_lines_with_memory(
            dlg.RAIN_QUESTION,
            "likes_rain",
            dlg.RAIN_YES_LINES,
            dlg.RAIN_NO_LINES,
        ),
    ),
    DialogSpec(
        dlg.HORROR_QUESTION,
        DialogUI("buttons", buttons=(dlg.BUTTON_YES, dlg.BUTTON_NO)),
        _yes_no_lines_with_memory(
            dlg.HORROR_QUESTION,
            "likes_horror",
            dlg.HORROR_YES_LINES,
            dlg.HORROR_NO_LINES,
        ),
    ),
    DialogSpec(
        dlg.SPICY_QUESTION,
        DialogUI("buttons", buttons=(dlg.BUTTON_YES, dlg.BUTTON_NO)),
        _yes_no_lines_with_memory(
            dlg.SPICY_QUESTION,
            "likes_spicy_food",
            dlg.SPICY_YES_LINES,
            dlg.SPICY_NO_LINES,
        ),
    ),
    DialogSpec(
        dlg.LATE_NIGHT_QUESTION,
        DialogUI("buttons", buttons=(dlg.BUTTON_YES, dlg.BUTTON_NO)),
        _yes_no_lines_with_memory(
            dlg.LATE_NIGHT_QUESTION,
            "likes_staying_up_late",
            dlg.LATE_NIGHT_YES_LINES,
            dlg.LATE_NIGHT_NO_LINES,
        ),
    ),
    DialogSpec(
        dlg.PARTNER_QUESTION,
        DialogUI("textbox", textbox_prompt=dlg.PARTNER_QUESTION),
        _text_format_with_memory(dlg.PARTNER_QUESTION, "partner_status", dlg.PARTNER_RESPONSES),
    ),
    DialogSpec(
        dlg.SIBLINGS_QUESTION,
        DialogUI("textbox", textbox_prompt=dlg.SIBLINGS_QUESTION),
        _text_format_with_memory(dlg.SIBLINGS_QUESTION, "siblings", dlg.SIBLINGS_RESPONSES),
    ),
    DialogSpec(
        dlg.BEST_FRIEND_QUESTION,
        DialogUI("textbox", textbox_prompt=dlg.BEST_FRIEND_QUESTION),
        _text_format_with_memory(
            dlg.BEST_FRIEND_QUESTION, "important_person", dlg.BEST_FRIEND_RESPONSES
        ),
    ),
    DialogSpec(
        dlg.WHO_BEST_FRIEND_QUESTION,
        DialogUI("textbox", textbox_prompt=dlg.WHO_BEST_FRIEND_QUESTION),
        _handle_who_best_friend,
    ),
    DialogSpec(
        dlg.PRONOUNS_QUESTION,
        DialogUI("textbox", textbox_prompt=dlg.PRONOUNS_QUESTION),
        _text_format_with_memory(dlg.PRONOUNS_QUESTION, "pronouns", dlg.PRONOUNS_RESPONSES),
    ),
    DialogSpec(
        dlg.SNACK_QUESTION,
        DialogUI("textbox", textbox_prompt=dlg.SNACK_QUESTION),
        _text_format_with_memory(dlg.SNACK_QUESTION, "favorite_snacks", dlg.SNACK_RESPONSES),
    ),
    DialogSpec(
        dlg.WEATHER_QUESTION,
        DialogUI("textbox", textbox_prompt=dlg.WEATHER_QUESTION),
        _text_format(dlg.WEATHER_RESPONSES),
    ),
    DialogSpec(
        dlg.COMPLIMENT_QUESTION,
        DialogUI("buttons", buttons=(dlg.BUTTON_SURE, dlg.BUTTON_NOT_NOW)),
        _sure_decline(lambda a: a.say_random_compliment(), dlg.COMPLIMENT_DECLINED_LINES),
    ),
    DialogSpec(
        dlg.LONELY_QUESTION,
        DialogUI("buttons", buttons=(dlg.BUTTON_YES, dlg.BUTTON_NO)),
        _yes_no_lines(dlg.LONELY_YES_LINES, dlg.LONELY_NO_LINES),
    ),
)
