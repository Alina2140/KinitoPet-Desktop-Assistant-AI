"""Integration-style tests for dialog handlers beyond the happy path."""

from content import dialogue as dlg
from content.dialog_registry import find_dialog_spec, handle_dialog_response


def test_handle_story_declined_clears_pending(mock_app):
    mock_app._pending_story = "A tale"
    spec = find_dialog_spec(dlg.STORY_QUESTIONS[0])
    handle_dialog_response(mock_app, spec, dlg.BUTTON_NOT_NOW)
    assert mock_app._pending_story is None
    mock_app.speak.assert_called_once()


def test_handle_story_accepted(mock_app):
    spec = find_dialog_spec(dlg.STORY_QUESTIONS[0])
    handle_dialog_response(mock_app, spec, dlg.BUTTON_SURE)
    mock_app.say_pending_story.assert_called_once()


def test_handle_browser_yes_opens_category_picker(mock_app):
    spec = find_dialog_spec(dlg.BROWSER_QUESTIONS[0])
    handle_dialog_response(mock_app, spec, dlg.BUTTON_YES)
    mock_app.ask_browser_category.assert_called_once()


def test_handle_browser_no_declines(mock_app):
    spec = find_dialog_spec(dlg.BROWSER_QUESTIONS[0])
    handle_dialog_response(mock_app, spec, dlg.BUTTON_NO)
    mock_app.speak.assert_called_once()


def test_handle_hug_yes(mock_app):
    spec = find_dialog_spec(dlg.HUG_QUESTIONS[0])
    handle_dialog_response(mock_app, spec, dlg.BUTTON_YES)
    mock_app.give_hug.assert_called_once()


def test_handle_music_player_yes(mock_app):
    spec = find_dialog_spec(dlg.MUSIC_PLAYER_QUESTIONS[0])
    handle_dialog_response(mock_app, spec, dlg.BUTTON_YES)
    mock_app.open_music_player.assert_called_once()


def test_handle_actions_show_player(mock_app):
    spec = find_dialog_spec(dlg.ACTIONS_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_SHOW_PLAYER)
    mock_app.open_music_player.assert_called_once()


def test_handle_main_menu_show_player(mock_app):
    spec = find_dialog_spec(dlg.MENU_PROMPT)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_SHOW_PLAYER)
    mock_app.open_music_player.assert_called_once()


def test_handle_color_text_response(mock_app):
    spec = find_dialog_spec(dlg.COLOR_QUESTION)
    handle_dialog_response(mock_app, spec, "blue")
    mock_app.speak.assert_called_once()
    assert "blue" in mock_app.speak.call_args[0][0]


def test_handle_game_okay_opens_game_picker(mock_app):
    spec = find_dialog_spec(dlg.GAME_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_OKAY)
    mock_app.offer_game_picker.assert_called_once()


def test_handle_menu_play_game(mock_app):
    spec = find_dialog_spec(dlg.ACTIONS_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_PLAY_GAME)
    mock_app.offer_game_picker.assert_called_once()


def test_handle_menu_opens_modes_submenu(mock_app):
    spec = find_dialog_spec(dlg.MENU_PROMPT)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_MODES)
    mock_app.speak.assert_called_once_with(
        dlg.MODES_MENU_QUESTION, 45, True, allow_in_focus=True
    )


def test_handle_menu_opens_settings_submenu(mock_app):
    spec = find_dialog_spec(dlg.MENU_PROMPT)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_SETTINGS)
    mock_app.speak.assert_called_once_with(dlg.SETTINGS_MENU_QUESTION, 45, True)


def test_handle_menu_opens_actions_submenu(mock_app):
    spec = find_dialog_spec(dlg.MENU_PROMPT)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_ACTIONS)
    mock_app.speak.assert_called_once_with(dlg.ACTIONS_MENU_QUESTION, 45, True)


def test_handle_menu_speaks_current_mood(mock_app):
    spec = find_dialog_spec(dlg.MENU_PROMPT)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_MOOD)
    mock_app.speak_current_mood.assert_called_once()


def test_handle_game_picker_opens_quick_games(mock_app):
    spec = find_dialog_spec(dlg.GAME_PICKER_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_QUICK_GAMES)
    mock_app.offer_quick_games.assert_called_once()


def test_handle_game_picker_opens_board_games(mock_app):
    spec = find_dialog_spec(dlg.GAME_PICKER_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_BOARD_GAMES)
    mock_app.offer_board_games.assert_called_once()


def test_handle_game_picker_back_opens_actions(mock_app):
    spec = find_dialog_spec(dlg.GAME_PICKER_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_BACK)
    mock_app.speak.assert_called_once_with(dlg.ACTIONS_MENU_QUESTION, 45, True)


def test_handle_browser_category_back_opens_actions(mock_app):
    spec = find_dialog_spec(dlg.BROWSER_CATEGORY_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_BACK)
    mock_app.speak.assert_called_once_with(dlg.ACTIONS_MENU_QUESTION, 45, True)


def test_handle_board_games_tic_tac_toe(mock_app):
    spec = find_dialog_spec(dlg.BOARD_GAMES_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_GAME_TIC_TAC_TOE)
    mock_app.start_tic_tac_toe.assert_called_once()


def test_handle_board_games_snake(mock_app):
    spec = find_dialog_spec(dlg.BOARD_GAMES_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_GAME_SNAKE)
    mock_app.start_snake.assert_called_once()


def test_handle_board_games_tetris(mock_app):
    spec = find_dialog_spec(dlg.BOARD_GAMES_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_GAME_TETRIS)
    mock_app.start_tetris.assert_called_once()


def test_handle_board_games_connect_four(mock_app):
    spec = find_dialog_spec(dlg.BOARD_GAMES_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_GAME_CONNECT_FOUR)
    mock_app.start_connect_four.assert_called_once()


def test_handle_board_games_hangman(mock_app):
    spec = find_dialog_spec(dlg.BOARD_GAMES_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_GAME_HANGMAN)
    mock_app.start_hangman.assert_called_once()


def test_handle_board_games_minesweeper(mock_app):
    spec = find_dialog_spec(dlg.BOARD_GAMES_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_GAME_MINESWEEPER)
    mock_app.start_minesweeper.assert_called_once()


def test_handle_board_games_color_guess(mock_app):
    spec = find_dialog_spec(dlg.BOARD_GAMES_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_GAME_COLOR_GUESS)
    mock_app.start_color_guess.assert_called_once()


def test_handle_board_games_sudoku(mock_app):
    spec = find_dialog_spec(dlg.BOARD_GAMES_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_GAME_SUDOKU)
    mock_app.start_sudoku.assert_called_once()


def test_handle_board_games_back(mock_app):
    spec = find_dialog_spec(dlg.BOARD_GAMES_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_BACK)
    mock_app.offer_game_picker.assert_called_once()


def test_handle_quick_games_coin_dice(mock_app):
    spec = find_dialog_spec(dlg.QUICK_GAMES_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_GAME_COIN_DICE)
    mock_app.start_coin_dice.assert_called_once()


def test_handle_coin_flip_offers_play_again(mock_app):
    spec = find_dialog_spec(dlg.COIN_FLIP_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_HEADS)
    mock_app.speak.assert_called_once()
    spoken = mock_app.speak.call_args[0][0]
    assert dlg.GAME_PLAY_AGAIN_MARKER.lower() in spoken.lower()


def test_handle_play_again_restarts_coin_directly(mock_app):
    handle_dialog_response(mock_app, find_dialog_spec(dlg.COIN_FLIP_QUESTION), dlg.BUTTON_HEADS)
    spec = find_dialog_spec(mock_app.speak.call_args.args[0])
    assert spec.marker == dlg.GAME_PLAY_AGAIN_MARKER
    mock_app.speak.reset_mock()
    handle_dialog_response(mock_app, spec, dlg.BUTTON_PLAY_AGAIN)
    mock_app.speak.assert_called_once_with(dlg.COIN_FLIP_QUESTION, 45, True)
    mock_app.start_coin_dice.assert_not_called()


def test_handle_play_again_restarts_dice_directly(mock_app):
    handle_dialog_response(mock_app, find_dialog_spec(dlg.DICE_GUESS_QUESTION), dlg.DICE_CHOICES[0])
    spec = find_dialog_spec(mock_app.speak.call_args.args[0])
    assert spec.marker == dlg.GAME_PLAY_AGAIN_MARKER
    mock_app.speak.reset_mock()
    handle_dialog_response(mock_app, spec, dlg.BUTTON_PLAY_AGAIN)
    mock_app.speak.assert_called_once_with(dlg.DICE_GUESS_QUESTION, 45, True)
    mock_app.start_coin_dice.assert_not_called()


def test_quick_game_retries_work_with_every_mood_suffix(mock_app, monkeypatch):
    from content import game_lines

    games = (
        (dlg.COIN_FLIP_QUESTION, dlg.BUTTON_HEADS),
        (dlg.DICE_GUESS_QUESTION, dlg.DICE_CHOICES[0]),
        (dlg.RPS_QUESTION, dlg.BUTTON_ROCK),
        (dlg.NUMBER_GUESS_QUESTION, "50"),
    )
    for pool in game_lines.GAME_PLAY_AGAIN_BY_MOOD.values():
        for suffix in pool:
            monkeypatch.setattr(game_lines, "pick_game_play_again_suffix", lambda app, tail=suffix: tail)
            for question, answer in games:
                mock_app._number_guess_target = 50
                mock_app._number_guess_attempts = 0
                handle_dialog_response(mock_app, find_dialog_spec(question), answer)
                result = mock_app.speak.call_args.args[0]
                assert result.endswith(suffix)
                retry = find_dialog_spec(result)
                assert retry is not None, result
                assert retry.marker == dlg.GAME_PLAY_AGAIN_MARKER
                assert retry.ui.buttons == (dlg.BUTTON_PLAY_AGAIN, dlg.BUTTON_BACK)
                handle_dialog_response(mock_app, retry, dlg.BUTTON_PLAY_AGAIN)


def test_handle_play_again_back_opens_quick_games(mock_app):
    spec = find_dialog_spec(dlg.GAME_PLAY_AGAIN_SUFFIX)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_BACK)
    mock_app.offer_quick_games.assert_called_once()


def test_handle_magic_8_ball_empty_reprompts(mock_app):
    spec = find_dialog_spec(dlg.MAGIC_8_BALL_QUESTION)
    handle_dialog_response(mock_app, spec, "   ")
    assert mock_app.speak.call_count == 2


def test_handle_magic_8_ball_answer(mock_app):
    spec = find_dialog_spec(dlg.MAGIC_8_BALL_QUESTION)
    handle_dialog_response(mock_app, spec, "Will I win?")
    mock_app.speak.assert_called_once()
    spoken = mock_app.speak.call_args[0][0]
    assert "Will I win?" in spoken
    assert dlg.GAME_PLAY_AGAIN_MARKER.lower() in spoken.lower()


def test_handle_true_false_correct_advances(mock_app):
    from content.trivia_questions import TriviaQuestion

    mock_app._trivia_current = TriviaQuestion("The sky is blue.", True)
    mock_app._trivia_score = 0
    mock_app._trivia_round = 0
    spec = find_dialog_spec("True or false: The sky is blue.")
    handle_dialog_response(mock_app, spec, dlg.BUTTON_TRUE)
    assert mock_app._trivia_score == 1
    feedback_call = mock_app.speak.call_args_list[0]
    assert feedback_call.kwargs.get("skip_ai") is True
    mock_app._ask_next_trivia.assert_called_once()


def test_handle_true_false_round_end_offers_play_again(mock_app):
    from content.trivia_questions import ROUND_SIZE, TriviaQuestion

    mock_app._trivia_current = TriviaQuestion("The sky is blue.", True)
    mock_app._trivia_score = ROUND_SIZE - 1
    mock_app._trivia_round = ROUND_SIZE - 1
    mock_app._trivia_pack = "animals"
    spec = find_dialog_spec("True or false: The sky is blue.")
    handle_dialog_response(mock_app, spec, dlg.BUTTON_TRUE)
    spoken = mock_app.speak.call_args[0][0]
    assert dlg.GAME_PLAY_AGAIN_MARKER.lower() in spoken.lower()
    assert mock_app._play_again_restart is not None
    mock_app._play_again_restart(mock_app)
    mock_app.start_true_false_pack.assert_called_once_with("animals")


def test_handle_true_false_round_end_recaps_answers(mock_app):
    from content.trivia_questions import ROUND_SIZE, TriviaQuestion

    earlier = [TriviaQuestion(f"Fact number {i}.", i % 2 == 0) for i in range(ROUND_SIZE - 1)]
    mock_app._trivia_history = list(earlier)
    mock_app._trivia_current = TriviaQuestion("Sharks are mammals.", False)
    mock_app._trivia_score = 0
    mock_app._trivia_round = ROUND_SIZE - 1
    spec = find_dialog_spec("True or false: Sharks are mammals.")
    handle_dialog_response(mock_app, spec, dlg.BUTTON_TRUE)
    spoken = mock_app.speak.call_args[0][0]
    lines = spoken.split("\n")
    assert "Fact number 0: true." in lines
    assert "Fact number 1: false." in lines
    assert "Sharks are mammals: false." in lines
    assert lines[-1] == dlg.GAME_PLAY_AGAIN_SUFFIX
    assert len(mock_app._trivia_history) == ROUND_SIZE
    assert find_dialog_spec(spoken).marker == dlg.GAME_PLAY_AGAIN_MARKER


def test_handle_true_false_round_end_skips_recap_when_disabled(mock_app):
    from content.trivia_questions import ROUND_SIZE, TriviaQuestion

    mock_app.is_trivia_recap_enabled.return_value = False
    mock_app._trivia_history = []
    mock_app._trivia_current = TriviaQuestion("Sharks are mammals.", False)
    mock_app._trivia_score = 0
    mock_app._trivia_round = ROUND_SIZE - 1
    spec = find_dialog_spec("True or false: Sharks are mammals.")
    handle_dialog_response(mock_app, spec, dlg.BUTTON_TRUE)
    spoken = mock_app.speak.call_args[0][0]
    assert "Sharks are mammals" not in spoken
    assert dlg.GAME_PLAY_AGAIN_MARKER.lower() in spoken.lower()


def test_trivia_recap_toggle_lines_do_not_open_dialogs():
    for line in dlg.TRIVIA_RECAP_ON_LINES + dlg.TRIVIA_RECAP_OFF_LINES:
        assert find_dialog_spec(line) is None


def test_handle_true_false_records_history(mock_app):
    from content.trivia_questions import TriviaQuestion

    question = TriviaQuestion("The sky is blue.", True)
    mock_app._trivia_history = []
    mock_app._trivia_current = question
    mock_app._trivia_score = 0
    mock_app._trivia_round = 0
    spec = find_dialog_spec("True or false: The sky is blue.")
    handle_dialog_response(mock_app, spec, dlg.BUTTON_FALSE)
    assert mock_app._trivia_history == [question]


def test_handle_trivia_pack_animals(mock_app):
    from content.trivia_questions import PACK_ANIMALS

    spec = find_dialog_spec(dlg.TRIVIA_PACK_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_TRIVIA_ANIMALS)
    mock_app.start_true_false_pack.assert_called_once_with(PACK_ANIMALS)


def test_handle_trivia_pack_back_opens_quick_games(mock_app):
    spec = find_dialog_spec(dlg.TRIVIA_PACK_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_BACK)
    mock_app.offer_quick_games.assert_called_once()


def test_handle_memory_size_opens_game(mock_app):
    spec = find_dialog_spec(dlg.MEMORY_SIZE_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_MEMORY_PAIRS_12)
    mock_app.start_memory_with_pairs.assert_called_once_with(12)


def test_handle_memory_size_back_opens_board_games(mock_app):
    spec = find_dialog_spec(dlg.MEMORY_SIZE_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_BACK)
    mock_app.offer_board_games.assert_called_once()


def test_handle_quick_games_true_false_opens_pack_picker(mock_app):
    spec = find_dialog_spec(dlg.QUICK_GAMES_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_GAME_TRUE_FALSE)
    mock_app.start_true_false.assert_called_once()


def test_handle_tts_volume_soft(mock_app):
    question = dlg.TTS_VOLUME_QUESTION.format(volume=100)
    spec = find_dialog_spec(question)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_TTS_VOLUME_SOFT)
    mock_app.set_tts_volume.assert_called_once_with(dlg.TTS_VOLUME_SOFT)


def test_handle_tts_volume_back_opens_settings(mock_app):
    question = dlg.TTS_VOLUME_QUESTION.format(volume=70)
    spec = find_dialog_spec(question)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_BACK)
    mock_app.speak.assert_called()
    spoken = mock_app.speak.call_args[0][0]
    assert dlg.SETTINGS_MENU_MARKER.lower() in spoken.lower()


def test_handle_sfx_volume_soft(mock_app):
    question = dlg.SFX_VOLUME_QUESTION.format(volume=100)
    spec = find_dialog_spec(question)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_TTS_VOLUME_SOFT)
    mock_app.set_sfx_volume.assert_called_once_with(dlg.SFX_VOLUME_SOFT)


def test_handle_sfx_volume_back_opens_sfx_menu(mock_app):
    question = dlg.SFX_VOLUME_QUESTION.format(volume=70)
    spec = find_dialog_spec(question)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_BACK)
    mock_app.offer_sfx_volume_menu.assert_called_once()


def test_handle_sfx_volume_menu_all_opens_picker(mock_app):
    spec = find_dialog_spec(dlg.SFX_VOLUME_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_SFX_ALL)
    mock_app.offer_sfx_volume_picker.assert_called_once_with(channel_id=None)


def test_handle_sfx_volume_menu_surf_opens_channel_picker(mock_app):
    spec = find_dialog_spec(dlg.SFX_VOLUME_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_SFX_SURF)
    mock_app.offer_sfx_volume_picker.assert_called_once_with(channel_id="surf")


def test_handle_sfx_channel_volume_soft(mock_app):
    mock_app._sfx_volume_edit_channel = "reading"
    question = dlg.SFX_CHANNEL_VOLUME_QUESTION.format(label="Reading", volume=100)
    spec = find_dialog_spec(question)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_TTS_VOLUME_SOFT)
    mock_app.set_sfx_channel_volume.assert_called_once_with(
        "reading", dlg.SFX_VOLUME_SOFT
    )


def test_sfx_volume_question_does_not_match_tts_handler(mock_app):
    question = dlg.SFX_VOLUME_QUESTION.format(volume=40)
    spec = find_dialog_spec(question)
    assert spec is not None
    assert dlg.SFX_VOLUME_MARKER.lower() in spec.marker.lower()


def test_sfx_volume_menu_question_matches_menu_spec():
    spec = find_dialog_spec(dlg.SFX_VOLUME_MENU_QUESTION)
    assert spec is not None
    assert spec.marker == dlg.SFX_VOLUME_MENU_MARKER


def test_handle_ai_model_picks_model(mock_app):
    mock_app._ai_model_choices = ["llama3.1:8b", "llama3.2:3b"]
    question = dlg.AI_MODEL_QUESTION.format(model="llama3.1:8b")
    spec = find_dialog_spec(question)
    handle_dialog_response(mock_app, spec, "llama3.2:3b")
    mock_app.set_ollama_model.assert_called_once_with("llama3.2:3b")


def test_handle_ai_model_ignores_unknown_choice(mock_app):
    mock_app._ai_model_choices = ["llama3.1:8b"]
    spec = find_dialog_spec(dlg.AI_MODEL_QUESTION.format(model="llama3.1:8b"))
    handle_dialog_response(mock_app, spec, "not-a-model")
    mock_app.set_ollama_model.assert_not_called()


def test_handle_ai_model_back_opens_settings(mock_app):
    mock_app._ai_model_choices = []
    spec = find_dialog_spec(dlg.AI_MODEL_QUESTION.format(model="llama3.1:8b"))
    handle_dialog_response(mock_app, spec, dlg.BUTTON_BACK)
    spoken = mock_app.speak.call_args[0][0]
    assert dlg.SETTINGS_MENU_MARKER.lower() in spoken.lower()


def test_handle_settings_ai_model_opens_picker(mock_app):
    spec = find_dialog_spec(dlg.SETTINGS_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_AI_MODEL)
    mock_app.offer_ai_model_picker.assert_called_once()


def test_handle_settings_turn_on_off_opens_toggles(mock_app):
    spec = find_dialog_spec(dlg.SETTINGS_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_TURN_ON_OFF)
    spoken = mock_app.speak.call_args[0][0]
    assert dlg.SETTINGS_TOGGLES_MARKER.lower() in spoken.lower()


def test_handle_settings_toggles_back_opens_settings(mock_app):
    spec = find_dialog_spec(dlg.SETTINGS_TOGGLES_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_BACK)
    spoken = mock_app.speak.call_args[0][0]
    assert dlg.SETTINGS_MENU_MARKER.lower() in spoken.lower()


def test_game_picker_buttons_exclude_not_now():
    spec = find_dialog_spec(dlg.GAME_PICKER_QUESTION)
    assert dlg.BUTTON_NOT_NOW not in spec.ui.buttons


def test_handle_rps_rock(mock_app):
    spec = find_dialog_spec(dlg.RPS_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_ROCK)
    mock_app.speak.assert_called_once()
    retry = find_dialog_spec(mock_app.speak.call_args.args[0])
    assert retry.marker == dlg.GAME_PLAY_AGAIN_MARKER
    handle_dialog_response(mock_app, retry, dlg.BUTTON_PLAY_AGAIN)
    mock_app.start_rock_paper_scissors.assert_called_once()


def test_handle_number_guess_higher_reprompts(mock_app):
    mock_app._number_guess_target = 50
    mock_app._number_guess_attempts = 0
    spec = find_dialog_spec(dlg.NUMBER_GUESS_QUESTION)
    handle_dialog_response(mock_app, spec, "10")
    mock_app.speak.assert_called_once()
    spoken = mock_app.speak.call_args[0][0]
    assert dlg.NUMBER_GUESS_MARKER.lower() in spoken.lower()


def test_handle_number_guess_correct(mock_app):
    mock_app._number_guess_target = 50
    mock_app._number_guess_attempts = 0
    spec = find_dialog_spec(dlg.NUMBER_GUESS_QUESTION)
    handle_dialog_response(mock_app, spec, "50")
    mock_app.speak.assert_called_once()
    assert mock_app._number_guess_target is None
    retry = find_dialog_spec(mock_app.speak.call_args.args[0])
    assert retry.marker == dlg.GAME_PLAY_AGAIN_MARKER
    handle_dialog_response(mock_app, retry, dlg.BUTTON_PLAY_AGAIN)
    mock_app.start_number_guess.assert_called_once()


def test_number_guess_collects_only_valid_guesses(mock_app):
    mock_app._number_guess_target = 50
    mock_app._number_guess_attempts = 0
    mock_app._number_guess_guesses = []
    spec = find_dialog_spec(dlg.NUMBER_GUESS_QUESTION)

    handle_dialog_response(mock_app, spec, "banana")
    assert mock_app._number_guess_guesses == []

    handle_dialog_response(mock_app, spec, "10")
    handle_dialog_response(mock_app, spec, "30")
    assert mock_app._number_guess_guesses == [10, 30]


def test_number_guess_out_of_attempts_offers_retry(mock_app):
    from kinito.features.games.number_guess import MAX_ATTEMPTS

    mock_app._number_guess_target = 50
    mock_app._number_guess_attempts = MAX_ATTEMPTS - 1
    handle_dialog_response(mock_app, find_dialog_spec(dlg.NUMBER_GUESS_QUESTION), "10")
    assert mock_app._number_guess_target is None
    retry = find_dialog_spec(mock_app.speak.call_args.args[0])
    assert retry.marker == dlg.GAME_PLAY_AGAIN_MARKER
    handle_dialog_response(mock_app, retry, dlg.BUTTON_PLAY_AGAIN)
    mock_app.start_number_guess.assert_called_once()


def test_handle_joke_sure(mock_app):
    spec = find_dialog_spec(dlg.JOKE_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_SURE)
    mock_app.say_random_joke.assert_called_once()


def test_handle_menu_tell_time(mock_app):
    spec = find_dialog_spec(dlg.ACTIONS_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_TELL_TIME)
    mock_app.print_current_datetime.assert_called_once()


def test_handle_menu_known_since(mock_app):
    spec = find_dialog_spec(dlg.ACTIONS_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_KNOWN_SINCE)
    mock_app.say_known_since.assert_called_once()


def test_handle_menu_toggle_screen_effects(mock_app):
    spec = find_dialog_spec(dlg.SETTINGS_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_SCREEN_EFFECTS_ON)
    mock_app.toggle_screen_effects.assert_called_once()


def test_handle_menu_toggle_terminal(mock_app):
    spec = find_dialog_spec(dlg.SETTINGS_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_TERMINAL_ON)
    mock_app.toggle_terminal.assert_called_once()


def test_handle_menu_toggle_ambient_reminders(mock_app):
    spec = find_dialog_spec(dlg.SETTINGS_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_REMINDERS_ON)
    mock_app.toggle_ambient_reminders.assert_called_once()


def test_handle_menu_toggle_app_awareness(mock_app):
    spec = find_dialog_spec(dlg.SETTINGS_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_APP_AWARENESS_ON)
    mock_app.toggle_app_awareness.assert_called_once()


def test_handle_menu_toggle_screen_comments(mock_app):
    spec = find_dialog_spec(dlg.SETTINGS_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_SCREEN_COMMENTS_ON)
    mock_app.toggle_screen_comments.assert_called_once()


def test_handle_menu_toggle_paint_recall(mock_app):
    spec = find_dialog_spec(dlg.SETTINGS_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_PAINT_RECALL_ON)
    mock_app.toggle_paint_recall.assert_called_once()


def test_handle_menu_toggle_snoring(mock_app):
    spec = find_dialog_spec(dlg.SETTINGS_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_SNORING_ON)
    mock_app.toggle_snoring.assert_called_once()


def test_handle_menu_toggle_sleep_talk(mock_app):
    spec = find_dialog_spec(dlg.SETTINGS_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_SLEEP_TALK_ON)
    mock_app.toggle_sleep_talk.assert_called_once()


def test_sleep_talk_lines_do_not_open_dialogs():
    for line in (
        dlg.SLEEP_TALK_LINES
        + dlg.NIGHTMARE_LINES
        + dlg.SLEEP_TALK_ON_LINES
        + dlg.SLEEP_TALK_OFF_LINES
    ):
        assert find_dialog_spec(line) is None


def test_sleep_talk_pools_are_large_and_unique():
    assert len(dlg.SLEEP_TALK_LINES) >= 18
    assert len(dlg.NIGHTMARE_LINES) >= 17
    combined = dlg.SLEEP_TALK_LINES + dlg.NIGHTMARE_LINES
    assert len(set(combined)) == len(combined)


def test_handle_menu_toggle_sound_effects(mock_app):
    spec = find_dialog_spec(dlg.SETTINGS_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_SOUND_EFFECTS_ON)
    mock_app.toggle_sound_effects.assert_called_once()


def test_handle_menu_toggle_window_play(mock_app):
    spec = find_dialog_spec(dlg.SETTINGS_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_WINDOW_PLAY_ON)
    mock_app.toggle_window_grab.assert_called_once()


def test_handle_menu_toggle_tts(mock_app):
    spec = find_dialog_spec(dlg.SETTINGS_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_TTS_ON)
    mock_app.toggle_tts.assert_called_once()


def test_handle_menu_toggle_player_focus(mock_app):
    spec = find_dialog_spec(dlg.SETTINGS_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_PLAYER_FOCUS_ON)
    mock_app.toggle_player_focus.assert_called_once()


def test_handle_menu_toggle_camera_peeks(mock_app):
    spec = find_dialog_spec(dlg.SETTINGS_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_CAMERA_PEEK_ON)
    mock_app.toggle_camera_random_open.assert_called_once()


def test_camera_random_open_lines_do_not_open_dialogs():
    for line in (
        dlg.CAMERA_RANDOM_OPEN_LINES
        + dlg.CAMERA_RANDOM_ON_LINES
        + dlg.CAMERA_RANDOM_OFF_LINES
    ):
        assert find_dialog_spec(line) is None


def test_handle_menu_toggle_music_comments(mock_app):
    spec = find_dialog_spec(dlg.SETTINGS_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_MUSIC_COMMENTS_ON)
    mock_app.toggle_music_comments.assert_called_once()


def test_handle_menu_toggle_emoji_picker(mock_app):
    spec = find_dialog_spec(dlg.SETTINGS_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_EMOJI_ON)
    mock_app.toggle_emoji_picker_setting.assert_called_once()


def test_handle_menu_toggle_special_days(mock_app):
    spec = find_dialog_spec(dlg.SETTINGS_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_SPECIAL_DAYS_ON)
    mock_app.toggle_special_days.assert_called_once()


def test_handle_menu_toggle_color_guess_voice(mock_app):
    spec = find_dialog_spec(dlg.SETTINGS_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_COLOR_GUESS_VOICE_ON)
    mock_app.toggle_color_guess_voice.assert_called_once()


def test_handle_menu_toggle_trivia_recap(mock_app):
    spec = find_dialog_spec(dlg.SETTINGS_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_TRIVIA_RECAP_OFF)
    mock_app.toggle_trivia_recap.assert_called_once()


def test_handle_menu_open_menu_buttons(mock_app):
    spec = find_dialog_spec(dlg.SETTINGS_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_MENU_BUTTONS)
    mock_app.open_menu_button_settings.assert_called_once()


def test_handle_menu_open_activities(mock_app):
    spec = find_dialog_spec(dlg.SETTINGS_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_ACTIVITIES)
    mock_app.open_activity_settings.assert_called_once()


def test_handle_menu_open_pet_settings(mock_app):
    spec = find_dialog_spec(dlg.SETTINGS_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_PETS)
    mock_app.open_pet_settings.assert_called_once()


def test_handle_menu_spawn_pet(mock_app):
    spec = find_dialog_spec(dlg.ACTIONS_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_PET)
    mock_app.spawn_pet.assert_called_once()


def test_handle_menu_open_adjust_colors(mock_app):
    spec = find_dialog_spec(dlg.SETTINGS_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_ADJUST_COLORS)
    mock_app.open_color_settings.assert_called_once()


def test_handle_menu_toggle_focus(mock_app):
    spec = find_dialog_spec(dlg.MODES_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_FOCUS)
    mock_app.toggle_focus.assert_called_once()


def test_handle_menu_wake_up(mock_app):
    spec = find_dialog_spec(dlg.MODES_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_WAKE_UP)
    mock_app.toggle_pause.assert_called_once()


def test_handle_menu_wake_up_allowed_during_sleep(mock_app):
    mock_app.paused = True
    spec = find_dialog_spec(dlg.MENU_PROMPT)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_WAKE_UP)
    mock_app.toggle_pause.assert_called_once()


def test_handle_menu_unfocus(mock_app):
    spec = find_dialog_spec(dlg.MODES_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_UNFOCUS)
    mock_app.toggle_focus.assert_called_once()


def test_handle_menu_blocked_during_focus_mode(mock_app):
    mock_app._focus_mode = True
    spec = find_dialog_spec(dlg.MENU_PROMPT)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_ACTIONS)
    mock_app.speak.assert_not_called()


def test_handle_menu_blocked_during_sleep(mock_app):
    mock_app.paused = True
    spec = find_dialog_spec(dlg.MENU_PROMPT)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_SETTINGS)
    mock_app.speak.assert_not_called()


def test_handle_menu_unfocus_allowed_during_focus_mode(mock_app):
    mock_app._focus_mode = True
    spec = find_dialog_spec(dlg.MENU_PROMPT)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_UNFOCUS)
    mock_app.toggle_focus.assert_called_once()


def test_handle_menu_goodbye_allowed_during_focus_mode(mock_app):
    mock_app._focus_mode = True
    spec = find_dialog_spec(dlg.MENU_PROMPT)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_SAY_GOODBYE)
    mock_app.say_goodbye.assert_called_once()


def test_handle_menu_goodbye_allowed_during_sleep(mock_app):
    mock_app.paused = True
    spec = find_dialog_spec(dlg.MENU_PROMPT)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_SAY_GOODBYE)
    mock_app.say_goodbye.assert_called_once()


def test_handle_menu_focus_timer_allowed_during_focus_mode(mock_app):
    mock_app._focus_mode = True
    spec = find_dialog_spec(dlg.MENU_PROMPT)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_SET_FOCUS_TIMER)
    mock_app.open_focus_timer_controls.assert_called_once()


def test_handle_submenu_back_reopens_main_menu(mock_app):
    spec = find_dialog_spec(dlg.SETTINGS_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_BACK)
    mock_app.speak.assert_called_once_with(
        dlg.MENU_PROMPT, 45, True, allow_in_focus=True
    )
