from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from content import dialogue as dlg
from kinito.speech import SpeechMixin, choose_speech_bubble_side
from kinito.tts_text import normalize_text_for_tts


class SpeechStub(SpeechMixin):
    def __init__(self):
        self._speech_epoch = 0
        self._awaiting_response = False


@pytest.fixture
def speech():
    return SpeechStub()


@pytest.mark.parametrize(
    "kwargs,expected",
    [
        # Fits above → above
        (
            {
                "kinito_y": 300,
                "kinito_h": 100,
                "bubble_h": 80,
                "min_y": 0,
                "max_y": 2000,
            },
            "above",
        ),
        # Does not fit above, fits below → below
        (
            {
                "kinito_y": 40,
                "kinito_h": 100,
                "bubble_h": 80,
                "min_y": 0,
                "max_y": 2000,
            },
            "below",
        ),
        # Neither fits; more space below → below
        (
            {
                "kinito_y": 100,
                "kinito_h": 50,
                "bubble_h": 200,
                "min_y": 0,
                "max_y": 150,
            },
            "below",
        ),
        # Neither fits; equal space → above (tie)
        (
            {
                "kinito_y": 125,
                "kinito_h": 50,
                "bubble_h": 200,
                "min_y": 0,
                "max_y": 100,
            },
            "above",
        ),
    ],
)
def test_choose_speech_bubble_side_basic(kwargs, expected):
    assert choose_speech_bubble_side(**kwargs) == expected


def test_choose_speech_bubble_side_hysteresis_stays_below_near_threshold():
    # above_y = 100 - 80 - 12 = 8; fits_above True but not comfortably (min_y+12=12)
    side = choose_speech_bubble_side(
        kinito_y=100,
        kinito_h=100,
        bubble_h=80,
        min_y=0,
        max_y=2000,
        current_side="below",
        gap=12,
        hysteresis_px=12,
    )
    assert side == "below"


def test_choose_speech_bubble_side_hysteresis_flips_above_when_clear():
    # above_y = 120 - 80 - 12 = 28 >= 0 + 12 → comfortable
    side = choose_speech_bubble_side(
        kinito_y=120,
        kinito_h=100,
        bubble_h=80,
        min_y=0,
        max_y=2000,
        current_side="below",
        gap=12,
        hysteresis_px=12,
    )
    assert side == "above"


def test_choose_speech_bubble_side_stays_above_while_it_still_fits():
    side = choose_speech_bubble_side(
        kinito_y=92,
        kinito_h=100,
        bubble_h=80,
        min_y=0,
        max_y=2000,
        current_side="above",
        gap=12,
        hysteresis_px=12,
    )
    # above_y = 92 - 80 - 12 = 0 → still fits
    assert side == "above"

@pytest.mark.parametrize(
    "text,expected",
    [
        ("", 1500),
        ("x" * 10, 1500),
        ("x" * 100, 1500),
    ],
)
def test_bubble_close_delay_short(speech, text, expected):
    assert speech._bubble_close_delay_after_tts(text) == expected


def test_bubble_style_uses_game_colors(speech):
    assert speech.BUBBLE_BG == "#FFF8E7"
    assert speech.BUBBLE_BORDER == "#000000"


def test_redraw_bubble_shell_pads_bottom_when_tail_is_on_top(speech):
    speech._speech_bubble_side = "below"
    speech.speech_bubble = MagicMock()
    speech.speech_bubble.winfo_exists.return_value = True
    speech.speech_bubble.winfo_rootx.return_value = 100
    speech.root = MagicMock()
    speech.root.winfo_rootx.return_value = 180
    speech.root.winfo_rooty.return_value = 40
    speech.root.winfo_width.return_value = 120
    speech._speech_bubble_body = MagicMock()
    speech._speech_bubble_body.winfo_reqwidth.return_value = 120
    speech._speech_bubble_body.winfo_reqheight.return_value = 40
    speech._speech_bubble_canvas = MagicMock()
    speech._speech_bubble_body_window = 1
    speech._has_active_speech_bubble = MagicMock(return_value=True)

    with patch("kinito.speech.draw_bubble_shell") as draw:
        speech._redraw_bubble_shell()

    speech._speech_bubble_canvas.configure.assert_called()
    kwargs = speech._speech_bubble_canvas.configure.call_args.kwargs
    # content 40 + 2*(8+1)=58 body + tail 12 = 70 panel; pad 1*2 + 1 = 3 → 73
    assert kwargs["height"] == 73
    assert draw.call_args.kwargs["tail_side"] == "top"


def test_update_bubble_tail_redraws_shell(speech):
    speech.speech_bubble = MagicMock()
    speech.speech_bubble.winfo_exists.return_value = True
    speech.speech_bubble.winfo_rootx.return_value = 100
    speech.root = MagicMock()
    speech.root.winfo_rootx.return_value = 180
    speech.root.winfo_rooty.return_value = 400
    speech.root.winfo_width.return_value = 120
    speech._speech_bubble_body = MagicMock()
    speech._speech_bubble_body.winfo_reqwidth.return_value = 120
    speech._speech_bubble_body.winfo_reqheight.return_value = 40
    speech._speech_bubble_canvas = MagicMock()
    speech._speech_bubble_body_window = 1
    speech._redraw_bubble_shell = MagicMock()

    speech._update_bubble_tail()

    speech._redraw_bubble_shell.assert_called_once()


def test_bubble_button_style_matches_bubble_palette(speech):
    options = speech._bubble_button_options()
    assert options["bg"] == speech.BUBBLE_BTN_BG
    assert options["fg"] == speech.BUBBLE_FG
    assert options["chamfer"] == speech.BUBBLE_BTN_CHAMFER
    assert speech.BUBBLE_BTN_BG != speech.BUBBLE_BG
    assert speech.BUBBLE_ENTRY_BG.lower() != speech.BUBBLE_TRANSPARENT_BG.lower()


def test_show_response_textbox_uses_bubble_body(speech):
    from unittest.mock import MagicMock

    speech._has_active_speech_bubble = MagicMock(return_value=True)
    speech._speech_bubble_body = MagicMock()
    speech._speech_bubble_body.winfo_exists.return_value = True
    speech._add_textbox_row = MagicMock()
    speech._fit_speech_bubble_to_content = MagicMock()
    speech._schedule_speech_bubble_position = MagicMock()
    speech._speech_bubble_reveal_delay_ms = MagicMock(return_value=0)
    speech.root = MagicMock()

    speech.show_response_textbox("Answer:")

    speech._add_textbox_row.assert_called_once_with(speech._speech_bubble_body, "Answer:")
    speech.root.after.assert_called_once()


def test_bubble_tail_aims_at_kinito_when_bubble_is_offset(speech):
    speech.speech_bubble = MagicMock()
    speech.speech_bubble.winfo_exists.return_value = True
    speech.speech_bubble.winfo_rootx.return_value = 0
    speech.root = MagicMock()
    speech.root.winfo_rootx.return_value = 300
    speech.root.winfo_rooty.return_value = 400
    speech.root.winfo_width.return_value = 100
    speech.img_normal = MagicMock(width=100)

    center_x = speech._bubble_tail_center_x(200)

    assert center_x == 188


def test_position_speech_bubble_uses_tracked_kinito_coords_while_dragging(speech):
    speech.is_dragging = True
    speech._speech_bubble_ready = True
    speech.root = MagicMock()
    speech.root.winfo_rootx.return_value = 50
    speech.root.winfo_rooty.return_value = 60
    speech.root.winfo_height.return_value = 100
    speech.x = 500
    speech.y = 300
    speech.speech_bubble = MagicMock()
    speech.speech_bubble.winfo_exists.return_value = True
    speech.speech_bubble.winfo_width.return_value = 120
    speech.speech_bubble.winfo_height.return_value = 80
    speech.speech_bubble.winfo_reqwidth.return_value = 120
    speech.speech_bubble.winfo_reqheight.return_value = 80
    speech.root.winfo_width.return_value = 100
    speech.img_normal = MagicMock(width=100, height=100)
    speech.get_screen_bounds = MagicMock(return_value=(0, 0, 2000, 2000))
    speech._update_bubble_tail = MagicMock()

    speech.position_speech_bubble()

    speech.speech_bubble.geometry.assert_called_once_with("120x80+490+208")
    assert speech._speech_bubble_side == "above"


def test_position_speech_bubble_prefers_live_window_coords(speech):
    speech.is_dragging = False
    speech.moving = False
    speech._speech_bubble_ready = True
    speech.root = MagicMock()
    speech.root.winfo_rootx.return_value = 800
    speech.root.winfo_rooty.return_value = 400
    speech.root.winfo_height.return_value = 100
    speech.x = 100
    speech.y = 100
    speech.speech_bubble = MagicMock()
    speech.speech_bubble.winfo_exists.return_value = True
    speech.speech_bubble.winfo_width.return_value = 120
    speech.speech_bubble.winfo_height.return_value = 80
    speech.speech_bubble.winfo_reqwidth.return_value = 120
    speech.speech_bubble.winfo_reqheight.return_value = 80
    speech.root.winfo_width.return_value = 100
    speech.img_normal = MagicMock(width=100, height=100)
    speech.get_screen_bounds = MagicMock(return_value=(0, 0, 2000, 2000))
    speech._update_bubble_tail = MagicMock()

    speech.position_speech_bubble()

    speech.speech_bubble.geometry.assert_called_once_with("120x80+790+308")


def test_position_speech_bubble_flips_below_when_above_does_not_fit(speech):
    speech._speech_bubble_ready = True
    speech.root = MagicMock()
    speech.root.winfo_rootx.return_value = 400
    speech.root.winfo_rooty.return_value = 40
    speech.root.winfo_width.return_value = 100
    speech.root.winfo_height.return_value = 100
    speech.img_normal = MagicMock(width=100, height=100)
    speech.speech_bubble = MagicMock()
    speech.speech_bubble.winfo_exists.return_value = True
    speech.speech_bubble.winfo_width.return_value = 120
    speech.speech_bubble.winfo_height.return_value = 80
    speech.speech_bubble.winfo_reqwidth.return_value = 120
    speech.speech_bubble.winfo_reqheight.return_value = 80
    # above_y = 40 - 80 - 12 = -52 < min_y=0 → flip below
    speech.get_screen_bounds = MagicMock(return_value=(0, 0, 2000, 2000))
    speech._update_bubble_tail = MagicMock()

    speech.position_speech_bubble()

    # below_y = 40 + 100 + 12 = 152
    speech.speech_bubble.geometry.assert_called_once_with("120x80+390+152")
    assert speech._speech_bubble_side == "below"


def test_position_speech_bubble_flips_back_above_with_hysteresis(speech):
    speech._speech_bubble_ready = True
    speech._speech_bubble_side = "below"
    speech.root = MagicMock()
    speech.root.winfo_rootx.return_value = 400
    speech.root.winfo_rooty.return_value = 200
    speech.root.winfo_width.return_value = 100
    speech.root.winfo_height.return_value = 100
    speech.img_normal = MagicMock(width=100, height=100)
    speech.speech_bubble = MagicMock()
    speech.speech_bubble.winfo_exists.return_value = True
    speech.speech_bubble.winfo_width.return_value = 120
    speech.speech_bubble.winfo_height.return_value = 80
    speech.speech_bubble.winfo_reqwidth.return_value = 120
    speech.speech_bubble.winfo_reqheight.return_value = 80
    speech.get_screen_bounds = MagicMock(return_value=(0, 0, 2000, 2000))
    speech._update_bubble_tail = MagicMock()

    speech.position_speech_bubble()

    # above_y = 200 - 80 - 12 = 108 >= min_y + hysteresis → flip back above
    speech.speech_bubble.geometry.assert_called_once_with("120x80+390+108")
    assert speech._speech_bubble_side == "above"


def test_fit_speech_bubble_to_content_preserves_screen_position(speech):
    speech.speech_bubble = MagicMock()
    speech.speech_bubble.winfo_exists.return_value = True
    speech.speech_bubble.winfo_reqwidth.return_value = 360
    speech.speech_bubble.winfo_reqheight.return_value = 180
    speech.speech_bubble.winfo_rootx.return_value = 420
    speech.speech_bubble.winfo_rooty.return_value = 210
    speech.speech_bubble.state.return_value = "normal"
    speech._has_active_speech_bubble = MagicMock(return_value=True)
    speech._redraw_bubble_shell = MagicMock()

    speech._fit_speech_bubble_to_content()

    speech.speech_bubble.geometry.assert_called_once_with("360x180+420+210")


def test_move_speech_bubble_with_kinito_uses_dynamic_placement(speech):
    speech._speech_bubble_ready = True
    speech.root = MagicMock()
    speech.root.winfo_width.return_value = 100
    speech.root.winfo_height.return_value = 100
    speech.img_normal = MagicMock(width=100, height=100)
    speech.speech_bubble = MagicMock()
    speech.speech_bubble.winfo_exists.return_value = True
    speech.speech_bubble.winfo_width.return_value = 120
    speech.speech_bubble.winfo_height.return_value = 80
    speech.speech_bubble.winfo_reqwidth.return_value = 120
    speech.speech_bubble.winfo_reqheight.return_value = 80
    speech.get_screen_bounds = MagicMock(return_value=(0, 0, 2000, 2000))
    speech._update_bubble_tail = MagicMock()

    speech._move_speech_bubble_with_kinito(500, 300)

    # above: 300 - 80 - 12 = 208, centered x = 500 + 50 - 60 = 490
    speech.speech_bubble.geometry.assert_called_once_with("120x80+490+208")
    assert speech._speech_bubble_side == "above"


def test_move_speech_bubble_with_kinito_flips_below_near_top(speech):
    speech._speech_bubble_ready = True
    speech.root = MagicMock()
    speech.root.winfo_width.return_value = 100
    speech.root.winfo_height.return_value = 100
    speech.img_normal = MagicMock(width=100, height=100)
    speech.speech_bubble = MagicMock()
    speech.speech_bubble.winfo_exists.return_value = True
    speech.speech_bubble.winfo_width.return_value = 120
    speech.speech_bubble.winfo_height.return_value = 80
    speech.speech_bubble.winfo_reqwidth.return_value = 120
    speech.speech_bubble.winfo_reqheight.return_value = 80
    speech.get_screen_bounds = MagicMock(return_value=(0, 0, 2000, 2000))
    speech._update_bubble_tail = MagicMock()

    speech._move_speech_bubble_with_kinito(500, 30)

    # above does not fit; below_y = 30 + 100 + 12 = 142
    speech.speech_bubble.geometry.assert_called_once_with("120x80+490+142")
    assert speech._speech_bubble_side == "below"

@pytest.mark.parametrize(
    "text,expected",
    [
        ("", 3500),
        ("x" * 50, 3500),
        ("x" * 62, 3980),
        ("x" * 100, 5500),
        ("x" * 500, 5500),
        ("x" * 2000, 5500),
    ],
)
def test_bubble_close_delay_poem(speech, text, expected):
    assert speech._bubble_close_delay_after_tts(text, long_read=True) == expected


def test_run_tts_uses_balcon_when_available(speech):
    speech._available_voices = {"Eddie"}
    speech._tts_volume = 100
    process = MagicMock(returncode=0)
    process.communicate.return_value = ("", "")
    with (
        patch("kinito.speech.os.path.isfile", return_value=True),
        patch(
            "kinito.speech.subprocess.Popen",
            return_value=process,
        ) as popen,
        patch.object(speech, "_play_tts_wav", return_value=True) as play_wav,
    ):
        assert speech._run_tts("Hello") is True
        popen.assert_called_once()
        command = popen.call_args.args[0]
        assert "-i" in command
        assert "-w" not in command
        assert "-t" not in command
        assert process.communicate.call_args.kwargs["input"] == normalize_text_for_tts("Hello")
        play_wav.assert_not_called()


def test_run_balcon_process_hides_console_on_windows(speech):
    process = MagicMock(returncode=0)
    process.communicate.return_value = ("", "")
    with (
        patch("kinito.speech.os.name", "nt"),
        patch("kinito.speech.subprocess.CREATE_NO_WINDOW", 0x08000000, create=True),
        patch("kinito.speech.subprocess.Popen", return_value=process) as popen,
    ):
        ok, _stderr = speech._run_balcon_process("Eddie", "Hello", 45)
    assert ok is True
    assert popen.call_args.kwargs["creationflags"] == 0x08000000


def test_run_tts_soft_volume_renders_wav(speech):
    speech._available_voices = {"Eddie"}
    speech._tts_volume = 40
    process = MagicMock(returncode=0)
    process.communicate.return_value = ("", "")
    with (
        patch("kinito.speech.os.path.isfile", return_value=True),
        patch("kinito.speech.subprocess.Popen", return_value=process) as popen,
        patch.object(speech, "_play_tts_wav", return_value=True) as play_wav,
    ):
        assert speech._run_tts("Hello") is True
    command = popen.call_args.args[0]
    assert "-w" in command
    play_wav.assert_called_once()


def test_run_tts_accepts_nonzero_returncode_after_playback(speech):
    """Don't cascade to another voice just because balcon returned non-zero."""
    speech._available_voices = {"Eddie", "Microsoft Zira Desktop"}
    speech._tts_volume = 100
    process = MagicMock(returncode=1)
    process.communicate.return_value = ("", "")
    with (
        patch("kinito.speech.os.path.isfile", return_value=True),
        patch("kinito.speech.subprocess.Popen", return_value=process) as popen,
    ):
        assert speech._run_tts("Hello") is True
    popen.assert_called_once()
    assert popen.call_args.args[0][2] == "Eddie"


def test_run_tts_tries_next_voice_when_voice_missing(speech):
    speech._available_voices = {"Eddie", "Peter"}
    speech._tts_volume = 100
    missing = MagicMock(returncode=1)
    missing.communicate.return_value = ("", "Error: voice not selected")
    ok = MagicMock(returncode=0)
    ok.communicate.return_value = ("", "")
    with (
        patch("kinito.speech.os.path.isfile", return_value=True),
        patch("kinito.speech.subprocess.Popen", side_effect=[missing, ok]) as popen,
    ):
        assert speech._run_tts("Hello") is True
    assert popen.call_count == 2
    assert popen.call_args_list[0].args[0][2] == "Eddie"
    assert popen.call_args_list[1].args[0][2] == "Peter"


def test_run_tts_system_fallback_only_without_truvoice(speech):
    speech._available_voices = {"Microsoft Zira Desktop"}
    speech._tts_volume = 100
    process = MagicMock(returncode=0)
    process.communicate.return_value = ("", "")
    with (
        patch("kinito.speech.os.path.isfile", return_value=True),
        patch("kinito.speech.subprocess.Popen", return_value=process) as popen,
    ):
        assert speech._run_tts("Hello") is True
    assert popen.call_args.args[0][2] == "Microsoft Zira Desktop"


def test_run_tts_passes_quoted_text_via_stdin(speech):
    speech._available_voices = {"Eddie"}
    speech._tts_volume = 100
    process = MagicMock(returncode=0)
    process.communicate.return_value = ("", "")
    quoted = 'Play "Duck, Duck, Goose" now'
    with (
        patch("kinito.speech.os.path.isfile", return_value=True),
        patch("kinito.speech.subprocess.Popen", return_value=process),
    ):
        assert speech._run_tts(quoted) is True
    assert process.communicate.call_args.kwargs["input"] == normalize_text_for_tts(quoted)


def test_run_tts_falls_back_to_pyttsx3(speech):
    speech._available_voices = set()
    with (
        patch("kinito.speech.os.path.isfile", return_value=False),
        patch.object(speech, "_run_pyttsx3_fallback", return_value=True) as fallback,
    ):
        assert speech._run_tts("Hello") is True
        fallback.assert_called_once_with(normalize_text_for_tts("Hello"))


def test_run_tts_aborts_after_interrupt_without_next_voice(speech):
    """Killed balcon must not retry the same line with another voice."""
    speech._available_voices = {"Eddie", "Peter"}
    speech._tts_volume = 100
    speech._speech_epoch = 1
    process = MagicMock(returncode=1)

    def communicate_and_interrupt(*_args, **_kwargs):
        speech._speech_epoch = 2
        return ("", "")

    process.communicate.side_effect = communicate_and_interrupt

    with (
        patch("kinito.speech.os.path.isfile", return_value=True),
        patch(
            "kinito.speech.subprocess.Popen",
            return_value=process,
        ) as popen,
        patch.object(speech, "_play_tts_wav", return_value=True) as play_wav,
    ):
        assert speech._run_tts("Hello", speech_epoch=1) is False

    popen.assert_called_once()
    play_wav.assert_not_called()


def test_scale_wav_pcm_softens_int16():
    samples = np.array([10000, -10000, 0], dtype=np.int16)
    scaled = SpeechMixin._scale_wav_pcm(samples, 0.4)
    assert scaled.dtype == np.int16
    assert int(scaled[0]) == 4000
    assert int(scaled[1]) == -4000
    assert int(scaled[2]) == 0


def test_play_tts_wav_applies_configured_volume(speech):
    speech._tts_volume = 40
    speech._speech_epoch = 1
    samples = np.array([1000, -1000], dtype=np.int16)
    stream = MagicMock()
    stream.active = False

    with (
        patch("kinito.speech.os.path.isfile", return_value=True),
        patch("kinito.speech.os.path.getsize", return_value=128),
        patch.object(speech, "_load_wav_pcm", return_value=(samples, 22050)),
        patch("kinito.speech.sd.play") as play,
        patch("kinito.speech.sd.get_stream", return_value=stream),
    ):
        assert speech._play_tts_wav("voice.wav", speech_epoch=1) is True

    play.assert_called_once()
    played = play.call_args.args[0]
    assert played.dtype == np.int16
    assert int(played[0]) == 400
    assert play.call_args.args[1] == 22050


def test_play_tts_wav_applies_line_volume_scale_even_at_full_volume(speech):
    speech._tts_volume = 100
    speech._speech_volume_scale = 0.35
    speech._speech_epoch = 1
    samples = np.array([1000, -1000], dtype=np.int16)
    stream = MagicMock()
    stream.active = False

    with (
        patch("kinito.speech.os.path.isfile", return_value=True),
        patch("kinito.speech.os.path.getsize", return_value=128),
        patch.object(speech, "_load_wav_pcm", return_value=(samples, 22050)),
        patch("kinito.speech.sd.play") as play,
        patch("kinito.speech.sd.get_stream", return_value=stream),
    ):
        assert speech._play_tts_wav("voice.wav", speech_epoch=1) is True

    assert int(play.call_args.args[0][0]) == 350


def test_effective_tts_volume_scales_setting(speech):
    speech._tts_volume = 60
    assert speech._effective_tts_volume() == 60
    speech._speech_volume_scale = 0.5
    assert speech._effective_tts_volume() == 30
    speech._tts_volume = 100
    assert speech._effective_tts_volume() < 100


def test_stop_active_tts_stops_sounddevice(speech):
    speech._tts_sd_active = True
    speech._tts_process = None

    def _run_inline(target, **kwargs):
        target()
        return MagicMock()

    with (
        patch("kinito.speech.sd.stop") as stop,
        patch("kinito.speech.threading.Thread", side_effect=_run_inline),
    ):
        speech._stop_active_tts()
    stop.assert_called_once()
    assert speech._tts_sd_active is False


def test_run_tts_skips_pyttsx3_when_interrupted(speech):
    speech._speech_epoch = 2
    with (
        patch("kinito.speech.os.path.isfile", return_value=False),
        patch.object(speech, "_run_pyttsx3_fallback", return_value=True) as fallback,
    ):
        assert speech._run_tts("Hello", speech_epoch=1) is False
    fallback.assert_not_called()


def test_play_bubble_sfx_uses_play_sfx(speech):
    speech.play_sfx = MagicMock()
    speech._play_bubble_sfx("StartTalking.mp3")
    speech.play_sfx.assert_called_once_with("StartTalking.mp3")


def test_show_speech_bubble_ignores_stale_epoch(speech):
    speech._speech_epoch = 2
    speech.root = MagicMock()
    speech.play_sfx = MagicMock()
    speech._play_bubble_sfx = MagicMock()
    speech.create_wrapped_label = MagicMock(return_value=MagicMock())
    speech._schedule_speech_bubble_position = MagicMock()

    speech.show_speech_bubble("Hi", speech_epoch=1)

    speech._play_bubble_sfx.assert_not_called()
    speech._schedule_speech_bubble_position.assert_not_called()


def test_show_speech_bubble_survives_dialog_ui_failure(speech):
    """A failing dialog-UI hook must not strand the bubble invisible."""
    speech.root = MagicMock()
    speech.play_sfx = MagicMock()
    bubble = MagicMock()
    speech._new_speech_bubble_toplevel = MagicMock(return_value=bubble)
    speech._create_bubble_shell = MagicMock(return_value=MagicMock())
    speech.create_wrapped_label = MagicMock(return_value=MagicMock())
    speech._fit_speech_bubble_to_content = MagicMock()
    speech._schedule_speech_bubble_position = MagicMock()
    speech._pending_memory_question = None
    spec = MagicMock()

    with (
        patch("kinito.speech.find_dialog_spec", return_value=spec),
        patch("kinito.speech.apply_dialog_ui", side_effect=RuntimeError("boom")),
        patch("kinito.speech.tk.Frame", lambda *a, **k: MagicMock()),
    ):
        speech.show_speech_bubble("menu?", evergoaway=False, force=True)

    speech._schedule_speech_bubble_position.assert_called_once()
    assert speech._awaiting_response is True


def test_show_speech_bubble_creation_failure_leaves_no_ghost(speech):
    """If the Toplevel build fails, no invisible click-swallowing window stays."""
    speech.root = MagicMock()
    speech.play_sfx = MagicMock()
    speech._new_speech_bubble_toplevel = MagicMock(
        side_effect=RuntimeError("no window")
    )

    speech.show_speech_bubble("hi", evergoaway=False, force=True)

    assert speech.speech_bubble is None
    assert speech._speech_bubble_ready is False
    assert speech._has_active_speech_bubble() is False


def test_reveal_retries_on_unexpected_error(speech):
    speech.root = MagicMock()
    bubble = MagicMock()
    bubble.winfo_exists.return_value = True
    speech.speech_bubble = bubble
    speech._speech_bubble_ready = False
    speech._sync_kinito_screen_position = MagicMock(
        side_effect=ValueError("bad position")
    )

    speech._reveal_speech_bubble()

    speech.root.after.assert_called_once_with(
        SpeechMixin.BUBBLE_REVEAL_RETRY_MS, speech._reveal_speech_bubble
    )
    bubble.destroy.assert_not_called()
    assert speech.speech_bubble is bubble


def test_reveal_abandons_bubble_after_max_attempts(speech):
    speech.root = MagicMock()
    bubble = MagicMock()
    bubble.winfo_exists.return_value = True
    bubble._reveal_attempts = SpeechMixin.BUBBLE_REVEAL_MAX_ATTEMPTS - 1
    speech.speech_bubble = bubble
    speech._speech_bubble_ready = False
    speech._sync_kinito_screen_position = MagicMock(
        side_effect=ValueError("bad position")
    )

    speech._reveal_speech_bubble()

    speech.root.after.assert_not_called()
    bubble.destroy.assert_called_once()
    assert speech.speech_bubble is None
    assert speech._speech_bubble_ready is False


def test_schedule_speech_bubble_position_waits_before_reveal(speech):
    speech.root = MagicMock()
    speech._reveal_speech_bubble = MagicMock()

    speech._schedule_speech_bubble_position()

    assert speech.root.after.call_count == 2
    first_delay = speech.root.after.call_args_list[0][0][0]
    second_delay = speech.root.after.call_args_list[1][0][0]
    assert first_delay == SpeechMixin.BUBBLE_REVEAL_DELAY_MS
    assert second_delay == SpeechMixin.BUBBLE_REVEAL_DELAY_MS * 2


def test_speak_uses_lock(speech):
    speech._speech_lock = MagicMock()
    speech._speech_lock.acquire.return_value = True
    speech.root = MagicMock()
    speech._speech_epoch = 0
    speech._tts_process = None
    with (
        patch.object(speech, "_run_tts") as run_tts,
        patch.object(speech, "interrupt_speech") as interrupt,
    ):
        speech.speak("Hi", show_bubble=False, wait_for_tts=True)
    interrupt.assert_called_once()
    speech._speech_lock.acquire.assert_called_once_with(
        timeout=SpeechMixin.SPEECH_LOCK_TIMEOUT_S
    )
    speech._speech_lock.release.assert_called_once()
    run_tts.assert_called_once()


def test_speak_activates_pending_visuals_after_interrupt(speech):
    events = []
    speech._speech_lock = MagicMock()
    speech._speech_lock.acquire.return_value = True
    speech.root = MagicMock()
    speech._speech_epoch = 0
    speech._tts_process = None
    speech._activate_pending_visuals = MagicMock(
        side_effect=lambda: events.append("visuals")
    )
    with (
        patch.object(
            speech, "interrupt_speech", side_effect=lambda: events.append("interrupt")
        ) as interrupt,
        patch.object(
            speech,
            "_run_tts",
            side_effect=lambda *args, **kwargs: events.append("tts") or True,
        ),
    ):
        speech.speak("Hi", show_bubble=False, wait_for_tts=True)
    interrupt.assert_called_once()
    speech._activate_pending_visuals.assert_called_once()
    assert events == ["interrupt", "visuals", "tts"]


def test_close_speech_bubble_ends_hug_pose(speech):
    speech.root = MagicMock()
    speech._bubble_close_timer = None
    speech._response_timeout_generation = 0
    speech._response_timeout_timer = None
    speech._awaiting_response = False
    speech._pending_memory_question = None
    speech._preserve_sprite = False
    speech._talk_sprite_mode = "talking"
    speech._stop_active_tts = MagicMock()
    speech._has_active_speech_bubble = MagicMock(return_value=False)
    speech._hug_mode = True
    speech.talking = True
    speech.end_hug = MagicMock()

    speech._close_speech_bubble_impl()

    assert speech.talking is False
    speech.end_hug.assert_called_once()


def test_schedule_bubble_close_if_current_ignores_stale_epoch(speech):
    speech._speech_epoch = 2
    speech._active_bubble_epoch = 1
    speech._awaiting_response = False
    speech._schedule_bubble_close = MagicMock()
    speech._has_active_speech_bubble = MagicMock(return_value=True)
    speech._schedule_bubble_close_if_current(1, 1500)
    speech._schedule_bubble_close.assert_not_called()


def test_interrupt_speech_stops_active_tts_and_bumps_epoch(speech):
    speech._speech_epoch = 3
    speech._bubble_close_timer = 42
    speech.talking = True
    speech._cancel_bubble_close_timer = MagicMock()
    speech._stop_active_tts = MagicMock()
    speech._has_active_speech_bubble = MagicMock(return_value=False)

    speech.interrupt_speech()

    speech._stop_active_tts.assert_called_once()
    speech._cancel_bubble_close_timer.assert_called_once()
    assert speech._speech_epoch == 4
    assert speech.talking is False


def test_interrupt_speech_closes_orphan_bubble(speech):
    speech._speech_epoch = 1
    speech._cancel_bubble_close_timer = MagicMock()
    speech._stop_active_tts = MagicMock()
    speech._has_active_speech_bubble = MagicMock(return_value=True)
    speech._close_speech_bubble_impl = MagicMock()
    speech._chat_mode = False
    speech._awaiting_response = False

    speech.interrupt_speech()

    speech._close_speech_bubble_impl.assert_called_once()


def test_interrupt_speech_keeps_interactive_bubble(speech):
    speech._cancel_bubble_close_timer = MagicMock()
    speech._stop_active_tts = MagicMock()
    speech._has_active_speech_bubble = MagicMock(return_value=True)
    speech._close_speech_bubble_impl = MagicMock()
    speech._chat_mode = False
    speech._awaiting_response = True

    speech.interrupt_speech()

    speech._close_speech_bubble_impl.assert_not_called()


def test_interrupt_speech_keeps_chat_bubble(speech):
    speech._cancel_bubble_close_timer = MagicMock()
    speech._stop_active_tts = MagicMock()
    speech._has_active_speech_bubble = MagicMock(return_value=True)
    speech._close_speech_bubble_impl = MagicMock()
    speech._chat_mode = True

    speech.interrupt_speech()

    speech._close_speech_bubble_impl.assert_not_called()


def test_response_buttons_need_close_without_not_now(speech):
    assert speech._response_buttons_need_close([dlg.BUTTON_SURE, dlg.BUTTON_YES]) is True


def test_response_buttons_skip_close_with_not_now(speech):
    assert speech._response_buttons_need_close([dlg.BUTTON_SURE, dlg.BUTTON_NOT_NOW]) is False


def test_response_buttons_skip_close_with_no(speech):
    assert speech._response_buttons_need_close([dlg.BUTTON_YES, dlg.BUTTON_NO]) is False


def test_response_buttons_skip_close_with_poem_reject(speech):
    assert speech._response_buttons_need_close([dlg.BUTTON_YES, dlg.BUTTON_POEM_REJECT]) is False


def test_handle_response_interrupts_before_handler(speech):
    speech.interrupt_speech = MagicMock()
    speech.close_speech_bubble = MagicMock()
    speech.speech_bubble = MagicMock()
    speech.speech_bubble.wm_title.return_value = dlg.MENU_PROMPT
    speech._has_active_speech_bubble = MagicMock(return_value=True)

    with patch("kinito.speech.handle_dialog_response") as handle:
        speech.handle_response(dlg.BUTTON_FUN_FACT)

    speech.interrupt_speech.assert_called_once()
    speech.close_speech_bubble.assert_called_once()
    handle.assert_called_once()


def test_schedule_response_timeout_closes_unanswered_dialog(speech):
    speech._awaiting_response = True
    speech._has_active_speech_bubble = MagicMock(return_value=True)
    speech.close_speech_bubble = MagicMock()
    speech.root = MagicMock()

    speech._schedule_response_timeout()
    speech.root.after.assert_called_once_with(
        SpeechMixin.RESPONSE_TIMEOUT_MS,
        speech.root.after.call_args.args[1],
    )
    generation = speech._response_timeout_generation
    speech._on_response_timeout(generation)

    speech.close_speech_bubble.assert_called_once()


def test_response_timeout_ignores_stale_generation(speech):
    speech._awaiting_response = True
    speech._has_active_speech_bubble = MagicMock(return_value=True)
    speech.close_speech_bubble = MagicMock()
    speech._response_timeout_generation = 2

    speech._on_response_timeout(1)

    speech.close_speech_bubble.assert_not_called()


def test_close_speech_bubble_cancels_response_timeout(speech):
    speech._response_timeout_timer = 99
    speech._response_timeout_generation = 1
    speech.root = MagicMock()
    speech._has_active_speech_bubble = MagicMock(return_value=False)
    speech._stop_active_tts = MagicMock()

    speech._close_speech_bubble_impl()

    speech.root.after_cancel.assert_called_once_with(99)
    assert speech._response_timeout_generation == 2


@pytest.mark.parametrize(
    "text,question,expected",
    [
        ("You are awesome!", None, "talking"),
        ("Want a story?", None, "thinking"),
        ("Hello there.", False, "talking"),
        ("Guess a number!", True, "thinking"),
        (dlg.MENU_PROMPT, None, "thinking"),
    ],
)
def test_infer_talk_sprite_mode(speech, text, question, expected):
    assert speech._infer_talk_sprite_mode(text, question=question) == expected


def test_bubble_screen_size_ignores_inflated_winfo(speech):
    speech.speech_bubble = MagicMock()
    speech.speech_bubble.winfo_reqwidth.return_value = 200
    speech.speech_bubble.winfo_reqheight.return_value = 100
    speech.speech_bubble.winfo_width.return_value = 900
    speech.speech_bubble.winfo_height.return_value = 700

    assert speech._bubble_screen_size() == (200, 100)


def test_focus_bubble_entry_raises_after_focus(speech):
    entry = MagicMock()
    entry.winfo_exists.return_value = True
    entry.cget.return_value = "normal"
    entry.focus_get.return_value = None
    speech._speech_bubble_entry = entry
    speech._raise_active_speech_bubble = MagicMock()

    speech._focus_bubble_entry(force=True)

    entry.focus_set.assert_called_once()
    speech._raise_active_speech_bubble.assert_called_once()


def test_raise_active_speech_bubble_uses_keep_on_top(speech):
    speech._keep_assistant_on_top = MagicMock()
    speech._has_active_speech_bubble = MagicMock(return_value=True)
    speech._speech_bubble_ready = True

    speech._raise_active_speech_bubble()

    speech._keep_assistant_on_top.assert_called_once()


@pytest.fixture
def staged_speech(speech):
    speech._has_active_speech_bubble = MagicMock(return_value=True)
    speech._speech_bubble_ready = False
    speech._sync_kinito_screen_position = MagicMock()
    speech._fit_speech_bubble_to_content = MagicMock()
    speech._bubble_screen_size = MagicMock(return_value=(220, 140))
    speech.position_speech_bubble = MagicMock()
    speech._focus_bubble_entry = MagicMock()
    speech._raise_active_speech_bubble = MagicMock()
    speech._raise_screen_effect_overlays = MagicMock()
    speech.root = MagicMock()
    speech.speech_bubble = MagicMock()
    return speech


def test_reveal_speech_bubble_prepaints_off_screen(staged_speech):
    speech = staged_speech
    bubble = speech.speech_bubble
    speech._reveal_speech_bubble()

    assert bubble.geometry.call_count >= 1
    bubble.geometry.assert_any_call(f"220x140{speech.BUBBLE_OFF_SCREEN_GEOMETRY}")
    bubble.deiconify.assert_called_once()
    # Prefer update_idletasks over update() to avoid nested event-loop freezes.
    assert bubble.update_idletasks.call_count >= 1
    bubble.update.assert_not_called()
    assert speech._speech_bubble_ready is False
    assert not any(call.args == ("-alpha", 1.0) for call in bubble.attributes.call_args_list)
    speech._focus_bubble_entry.assert_not_called()
    delay, finish = speech.root.after.call_args.args
    assert delay == speech.BUBBLE_PAINT_SETTLE_MS
    finish()
    assert speech._speech_bubble_ready is True
    assert speech._fit_speech_bubble_to_content.call_count >= 2
    speech.position_speech_bubble.assert_called_once_with(force=True)
    bubble.attributes.assert_any_call("-alpha", 0.0)
    bubble.attributes.assert_any_call("-alpha", 1.0)
    speech._raise_screen_effect_overlays.assert_called_once()
    speech._focus_bubble_entry.assert_called_once_with(force=True)
    speech._raise_active_speech_bubble.assert_called_once()


def test_pending_paint_does_not_restart_reveal(staged_speech):
    speech = staged_speech
    speech._reveal_speech_bubble()
    finish = speech.root.after.call_args.args[1]
    speech._reveal_speech_bubble()
    speech.root.after.assert_called_once()
    speech.speech_bubble.deiconify.assert_called_once()
    finish()
    speech.speech_bubble.attributes.reset_mock()
    finish()
    speech.speech_bubble.attributes.assert_not_called()
    speech._focus_bubble_entry.assert_called_once_with(force=True)


def test_stale_paint_cannot_reveal_replacement_bubble(staged_speech):
    speech = staged_speech
    speech._reveal_speech_bubble()
    old = speech.speech_bubble
    finish = speech.root.after.call_args.args[1]
    replacement = MagicMock()
    speech.speech_bubble = replacement
    speech._speech_bubble_paint_pending = replacement
    speech._speech_bubble_paint_timer = "replacement-timer"
    old.attributes.reset_mock()
    finish()
    old.attributes.assert_not_called()
    replacement.attributes.assert_not_called()
    assert speech._speech_bubble_paint_pending is replacement
    assert speech._speech_bubble_paint_timer == "replacement-timer"
    assert speech._speech_bubble_ready is False
    speech._focus_bubble_entry.assert_not_called()


def test_closing_bubble_cancels_pending_paint(staged_speech):
    speech = staged_speech
    speech._reveal_speech_bubble()
    timer = speech._speech_bubble_paint_timer
    finish = speech.root.after.call_args.args[1]
    speech._close_speech_bubble_impl(stop_tts=False)
    speech.root.after_cancel.assert_any_call(timer)
    assert speech._speech_bubble_paint_timer is None
    assert speech._speech_bubble_paint_pending is None
    speech.speech_bubble.attributes.reset_mock()
    finish()
    speech.speech_bubble.attributes.assert_not_called()
    assert speech._speech_bubble_ready is False


def test_failed_paint_retries_without_leaving_pending_state(staged_speech):
    import tkinter as tk

    speech = staged_speech
    speech._reveal_speech_bubble()
    finish = speech.root.after.call_args.args[1]
    speech.speech_bubble.update_idletasks.side_effect = tk.TclError("paint failed")
    finish()
    assert speech._speech_bubble_ready is False
    assert speech._speech_bubble_paint_pending is None
    speech.root.after.assert_called_with(speech.BUBBLE_REVEAL_RETRY_MS, speech._reveal_speech_bubble)
    speech._focus_bubble_entry.assert_not_called()


def test_reveal_speech_bubble_skips_offscreen_when_already_ready(speech):
    speech._has_active_speech_bubble = MagicMock(return_value=True)
    speech._speech_bubble_ready = True
    speech.position_speech_bubble = MagicMock()
    speech.speech_bubble = MagicMock()

    speech._reveal_speech_bubble()

    speech.speech_bubble.deiconify.assert_not_called()
    speech.position_speech_bubble.assert_called_once_with(force=True)


def test_position_speech_bubble_waits_until_ready(speech):
    speech.speech_bubble = MagicMock()
    speech.speech_bubble.winfo_exists.return_value = True
    speech._speech_bubble_ready = False
    speech.root = MagicMock()

    speech.position_speech_bubble()

    speech.speech_bubble.geometry.assert_not_called()
