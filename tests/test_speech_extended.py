import threading
from unittest.mock import MagicMock, patch

import pytest

from kinito.speech import SpeechMixin


class SpeechStub(SpeechMixin):
    pass


@pytest.fixture
def speech():
    stub = SpeechStub()
    stub.talking = False
    stub._awaiting_response = False
    stub._bubble_close_timer = None
    stub.root = MagicMock()
    stub.root.after = MagicMock()
    stub.root.after_cancel = MagicMock()
    stub.play_mp3 = MagicMock()
    return stub


@pytest.mark.parametrize(
    "prompt,width",
    [
        ("", 15),
        ("What is your favorite color?", 22),
        ("x" * 120, 40),
    ],
)
def test_get_entry_char_width_bounds(speech, prompt, width):
    assert speech.get_entry_char_width(prompt) <= 40
    assert speech.get_entry_char_width(prompt) >= 15


def test_is_busy_with_speech_when_talking(speech):
    speech.talking = True
    assert speech._is_busy_with_speech() is True


def test_is_busy_when_awaiting_response(speech):
    speech._awaiting_response = True
    assert speech._is_busy_with_speech() is True


def test_is_busy_when_memory_question_pending(speech):
    from kinito.memory.questions import MemoryQuestion

    speech._pending_memory_question = MemoryQuestion("Tea or coffee?", "textbox", "drink")
    assert speech._is_busy_with_speech() is True


def test_load_available_voices_empty_without_balcon(speech):
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr("kinito.speech.os.path.isfile", lambda p: False)
        voices = speech._load_available_voices()
    assert voices == set()


def test_cancel_bubble_close_timer(speech):
    speech._bubble_close_timer = 99
    speech._cancel_bubble_close_timer()
    speech.root.after_cancel.assert_called_once_with(99)
    assert speech._bubble_close_timer is None


def test_speak_stops_speech_accompaniment_after_tts(speech):
    speech._speech_epoch = 0
    speech._speech_lock = threading.Lock()
    speech._run_tts = MagicMock()
    speech.stop_speech_accompaniment_music = MagicMock()
    speech._start_speech_accompaniment = MagicMock()
    speech._focus_mode = False

    speech.speak("poem line", show_bubble=False, wait_for_tts=True)

    speech.stop_speech_accompaniment_music.assert_called_once()


@pytest.mark.parametrize("whisper", [True, False])
def test_poem_sprite_mode(speech, whisper):
    speech._speech_epoch = 0
    speech._speech_lock = threading.Lock()
    speech._run_tts = MagicMock(return_value=True)
    voices = speech.VOICE_WHISPER_CANDIDATES if whisper else speech.VOICE_NORMAL_CANDIDATES

    speech.speak("poem line", long_bubble=True, voice_candidates=voices)
    speech._speech_thread.join(timeout=2)

    assert not speech._speech_thread.is_alive()
    assert speech._talk_sprite_mode == ("standing" if whisper else "talking")


@pytest.mark.parametrize("menu", [True, False])
def test_menu_cancels_quick_game_but_game_question_keeps_it(speech, menu):
    from content import dialogue as dlg
    from kinito.features.games import GamesMixin

    speech._speech_epoch = 0
    speech._speech_lock = threading.Lock()
    speech._run_tts = MagicMock(return_value=True)
    speech._number_guess_target = 42
    speech._cancel_quick_game = lambda: GamesMixin._cancel_quick_game(speech)
    speech.speak(dlg.MENU_PROMPT if menu else dlg.NUMBER_GUESS_QUESTION)
    speech._speech_thread.join(timeout=2)

    assert not speech._speech_thread.is_alive()
    assert speech._number_guess_target == (None if menu else 42)


def test_user_closing_bubble_cancels_quick_game(speech):
    from kinito.features.games import GamesMixin

    speech._number_guess_target = 42
    speech._cancel_quick_game = lambda: GamesMixin._cancel_quick_game(speech)
    speech.close_speech_bubble = MagicMock()
    speech.user_close_speech_bubble()
    assert speech._number_guess_target is None
    speech.close_speech_bubble.assert_called_once()


def test_number_guess_guesses_shown_above_entry(speech):
    from content import dialogue as dlg

    speech._number_guess_guesses = [10, 30]
    speech._focus_bubble_entry = MagicMock()
    speech._create_bubble_button = MagicMock(return_value=MagicMock())
    with patch("kinito.speech.tk") as fake_tk:
        speech._add_textbox_row(MagicMock(), dlg.NUMBER_GUESS_QUESTION)

    texts = [call.kwargs.get("text") for call in fake_tk.Label.call_args_list]
    assert "Guessed: 10, 30" in texts


def test_number_guess_guesses_label_only_for_number_guess(speech):
    from content import dialogue as dlg

    speech._number_guess_guesses = [10]
    speech._focus_bubble_entry = MagicMock()
    speech._create_bubble_button = MagicMock(return_value=MagicMock())
    with patch("kinito.speech.tk") as fake_tk:
        speech._add_textbox_row(MagicMock(), "Something else entirely")
        speech._number_guess_guesses = []
        speech._add_textbox_row(MagicMock(), dlg.NUMBER_GUESS_QUESTION)

    texts = [call.kwargs.get("text") for call in fake_tk.Label.call_args_list]
    assert not any(text and "Guessed:" in text for text in texts)


def test_speak_starts_accompaniment_after_interrupt(speech):
    speech._speech_epoch = 0
    speech._speech_lock = threading.Lock()
    speech._run_tts = MagicMock()
    speech._start_speech_accompaniment = MagicMock()
    speech.interrupt_speech = MagicMock()
    speech._focus_mode = False
    scheduled = []

    def capture_after(delay, callback):
        scheduled.append((delay, callback))
        return delay

    speech.root.after = MagicMock(side_effect=capture_after)

    speech.speak(
        "poem line",
        show_bubble=False,
        wait_for_tts=True,
        speech_accompaniment_path="poem.mp3",
        speech_accompaniment_volume=0.6,
    )

    speech.interrupt_speech.assert_called_once()
    assert scheduled
    delay, callback = scheduled[0]
    assert delay == 350
    callback()
    speech._start_speech_accompaniment.assert_called_once_with("poem.mp3", 0.6)


def test_speak_whisper_forwards_accompaniment(speech):
    speech.speak = MagicMock()

    speech.speak_whisper(
        "poem line",
        long_bubble=True,
        speech_accompaniment_path="music.mp3",
        speech_accompaniment_volume=0.4,
    )

    speech.speak.assert_called_once_with(
        "poem line",
        pitch=25,
        slow=False,
        voice_candidates=speech.VOICE_WHISPER_CANDIDATES,
        long_bubble=True,
        speech_accompaniment_path="music.mp3",
        speech_accompaniment_volume=0.4,
    )


def test_speak_whisper_accepts_accompaniment_kwargs(speech):
    speech._speech_epoch = 0
    speech._speech_lock = threading.Lock()
    speech._run_tts = MagicMock(return_value=True)

    speech.speak_whisper(
        "poem line",
        long_bubble=True,
        speech_accompaniment_path="music.mp3",
        speech_accompaniment_volume=0.4,
    )
    speech._speech_thread.join(timeout=2)

    assert not speech._speech_thread.is_alive()


def test_interrupt_speech_stops_speech_accompaniment(speech):
    speech._speech_epoch = 0
    speech._next_speech_epoch = MagicMock(side_effect=lambda: setattr(speech, "_speech_epoch", 1))
    speech._stop_active_tts = MagicMock()
    speech._cancel_bubble_close_timer = MagicMock()
    speech.talking = True
    speech.stop_speech_accompaniment_music = MagicMock()

    speech.interrupt_speech()

    speech.stop_speech_accompaniment_music.assert_called_once()
