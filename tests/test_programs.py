from unittest.mock import MagicMock, patch

import pytest

from kinito.features.programs import ProgramsMixin


class ProgramsStub(ProgramsMixin):
    pass


@pytest.fixture
def programs():
    stub = ProgramsStub()
    stub.speak = MagicMock()
    stub.speak_random_question = MagicMock()
    stub._running = True
    stub._reminder_id = 0
    stub._focus_mode = False
    stub._focus_timer_id = 0
    stub.root = MagicMock()
    stub.root.winfo_exists.return_value = True
    stub.play_mp3 = MagicMock()
    stub.play_sfx = MagicMock()
    stub._reminder_countdown_btn = MagicMock()
    stub._reminder_countdown_btn.winfo_ismapped.return_value = False
    stub._reminder_end_at = None
    stub._focus_timer_countdown_btn = MagicMock()
    stub._focus_timer_countdown_btn.winfo_ismapped.return_value = False
    stub._focus_timer_end_at = None
    return stub


def test_timer_expiry_preserves_active_chat_and_speech(programs):
    programs._chat_mode = True
    programs._chat_generating = True
    programs.talking = True
    programs._conversation = MagicMock()
    programs.append_chat_message = MagicMock()
    programs.queue_chat_notification = MagicMock()
    programs._fire_reminder()
    programs.play_sfx.assert_called_once()
    programs.append_chat_message.assert_called_once()
    programs._conversation.add_assistant.assert_called_once()
    programs.queue_chat_notification.assert_called_once_with(programs.append_chat_message.call_args.args[1])
    programs.speak.assert_not_called()
    assert programs._chat_mode and programs._chat_generating and programs.talking


@pytest.mark.parametrize("method,starter,in_focus", [
    ("set_reminder", "_start_reminder", False),
    ("adjust_reminder", "_start_reminder", False),
    ("set_focus_timer", "_start_focus_timer", True),
    ("adjust_focus_timer", "_start_focus_timer", True),
])
def test_timer_confirmations_show_speech_bubble(programs, method, starter, in_focus):
    programs._focus_mode = in_focus
    with patch.object(programs, starter) as start:
        getattr(programs, method)("5")
    start.assert_called_once_with(300)
    programs.speak.assert_called_once()
    assert programs.speak.call_args.kwargs.get("show_bubble", True) is True
    if in_focus:
        assert programs.speak.call_args.kwargs["allow_in_focus"] is True


def test_set_reminder_invalid_input(programs):
    programs.set_reminder("no digits here")
    programs.speak.assert_called_once()


def test_set_reminder_starts_countdown(programs):
    with patch.object(programs, "_start_reminder") as start:
        programs.set_reminder("about 5 minutes please")
    start.assert_called_once_with(5 * 60)
    programs.speak.assert_called_once()


def test_format_reminder_countdown():
    assert ProgramsMixin.format_reminder_countdown(125) == "2:05"
    assert ProgramsMixin.format_reminder_countdown(3661) == "1:01:01"


def test_cancel_reminder_clears_timer(programs):
    programs._reminder_end_at = 999999.0
    with patch.object(programs, "_clear_reminder") as clear:
        programs.cancel_reminder()
    clear.assert_called_once()
    programs.speak.assert_called_once()


def test_adjust_reminder_restarts_timer(programs):
    with patch.object(programs, "_start_reminder") as start:
        programs.adjust_reminder("10")
    start.assert_called_once_with(10 * 60)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("10", 600),
        ("1:10", 70),
        ("0:45", 45),
        ("1:30:00", 5400),
        ("2:00:00", 7200),
        ("45s", 45),
        ("90m", 5400),
        ("1h 30m", 5400),
        ("1 hour 15 minutes", 4500),
        ("about 5 minutes please", 300),
        ("in 20 seconds", 20),
    ],
)
def test_parse_reminder_duration_accepts_formats(text, expected):
    assert ProgramsMixin._parse_reminder_duration(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "no digits here",
        "1:70",
        "1:2:3:4",
        "a:b",
        "0:00",
        "0",
        "",
        "   ",
    ],
)
def test_parse_reminder_duration_rejects_invalid(text):
    assert ProgramsMixin._parse_reminder_duration(text) is None


def test_set_reminder_accepts_clock_duration(programs):
    with patch.object(programs, "_start_reminder") as start:
        programs.set_reminder("1:30:00")
    start.assert_called_once_with(5400)


def test_set_reminder_rejects_bad_duration(programs):
    with patch.object(programs, "_start_reminder") as start:
        programs.set_reminder("1:70")
    start.assert_not_called()
    programs.speak.assert_called_once()


def test_set_focus_timer_accepts_clock_duration(programs):
    programs._focus_mode = True
    with patch.object(programs, "_start_focus_timer") as start:
        programs.set_focus_timer("0:25")
    start.assert_called_once_with(25)


def test_launch_shortcut_returns_false_on_error(programs):
    with patch("kinito.features.programs.os.startfile", side_effect=OSError):
        assert programs._launch_shortcut("missing.lnk") is False


def test_show_reminder_countdown_places_below_sprite(programs):
    import time

    programs.panel = MagicMock()
    programs.panel.winfo_height.return_value = 180
    programs.img_normal = MagicMock(height=180)
    programs._window_screen_size = MagicMock(return_value=(120, 180))
    programs.root.winfo_width.return_value = 120
    programs.root.winfo_height.return_value = 180
    programs._reminder_countdown_btn.winfo_reqheight.return_value = 20
    programs._reminder_end_at = time.monotonic() + 300

    programs._show_reminder_countdown_button()

    programs._reminder_countdown_btn.place.assert_called_once()
    place_kwargs = programs._reminder_countdown_btn.place.call_args.kwargs
    assert place_kwargs["y"] == 190
    assert place_kwargs["anchor"] == "n"
    programs.root.geometry.assert_called_once()
    assert programs.root.geometry.call_args.args[0].startswith("120x214+")


def test_minimize_current_window_swallows_failsafe(programs):
    import pyautogui

    with patch(
        "kinito.features.programs.pyautogui.hotkey", side_effect=pyautogui.FailSafeException
    ):
        programs.minimize_current_window()


def test_set_focus_timer_requires_focus_mode(programs):
    programs._focus_mode = False
    with patch.object(programs, "_start_focus_timer") as start:
        programs.set_focus_timer("5")
    start.assert_not_called()


def test_set_focus_timer_starts_countdown(programs):
    programs._focus_mode = True
    with patch.object(programs, "_start_focus_timer") as start:
        programs.set_focus_timer("about 5 minutes please")
    start.assert_called_once_with(5 * 60)
    programs.speak.assert_called_once()
    assert programs.speak.call_args.kwargs.get("allow_in_focus") is True


def test_cancel_focus_timer_clears_timer(programs):
    programs._focus_mode = True
    programs._focus_timer_end_at = 999999.0
    with patch.object(programs, "_clear_focus_timer") as clear:
        programs.cancel_focus_timer()
    clear.assert_called_once()
    programs.speak.assert_called_once()


def test_fire_focus_timer_exits_focus_mode(programs):
    programs._focus_mode = True
    programs._fire_focus_timer()
    assert programs._focus_mode is False
    programs.play_sfx.assert_called_once()
    programs.speak.assert_called_once()


def test_open_focus_timer_controls_prompts_to_set(programs):
    from content import dialogue as dlg

    programs._focus_mode = True
    programs.open_focus_timer_controls()
    programs.speak.assert_called_once_with(
        dlg.FOCUS_TIMER_MINUTES_PROMPT,
        45,
        True,
        allow_in_focus=True,
    )


def test_open_focus_timer_controls_opens_manage_when_active(programs):
    import time

    from content import dialogue as dlg

    programs._focus_mode = True
    programs._focus_timer_end_at = time.monotonic() + 120
    programs.open_focus_timer_controls()
    programs.speak.assert_called_once_with(
        dlg.FOCUS_TIMER_MANAGE_PROMPT,
        45,
        True,
        allow_in_focus=True,
    )
