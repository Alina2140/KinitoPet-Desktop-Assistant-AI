import os

import pytest

from kinito import assets


@pytest.mark.parametrize("name", ["Jade", "Kinito", "Sam"])
def test_mini_sprite_nested_catalog(tmp_path, monkeypatch, name):
    monkeypatch.setattr(assets, "minis_directory", str(tmp_path))
    looking = tmp_path / name / f"{name}Looking"
    sleeping = tmp_path / name / f"{name}Sleeping"
    looking.mkdir(parents=True)
    sleeping.mkdir()
    for suffix in ("", "Blink", "Top", "Bottom", "Left", "Right",
                   "TopLeft", "TopRight", "BottomLeft", "BottomRight"):
        (looking / f"mini{name}{suffix}.png").touch()
    (sleeping / f"mini{name}Sleep.png").touch()
    (tmp_path / f"mini{name}.png").touch()
    catalog = assets.list_mini_sprites()
    assert len(catalog) == 1
    sprite = catalog[0]
    assert sprite["id"] == name.lower()
    assert sprite["path"] == str(looking / f"mini{name}.png")
    assert sprite["blink_path"] == str(looking / f"mini{name}Blink.png")
    assert sprite["sleep_path"] == str(sleeping / f"mini{name}Sleep.png")
    assert len(sprite["look_paths"]) == 9
    assert sprite["look_paths"]["top_left"] == str(
        looking / f"mini{name}TopLeft.png"
    )


def test_project_mini_sprite_catalog():
    catalog = assets.list_mini_sprites()
    assert [sprite["id"] for sprite in catalog] == ["jade", "kinito", "sam"]
    for sprite in catalog:
        assert set(sprite["look_paths"]) == {
            "center", "top", "bottom", "left", "right", "top_left",
            "top_right", "bottom_left", "bottom_right",
        }
        assert all(os.path.isfile(sprite[field]) for field in (
            "path", "sleep_path", "blink_path"
        ))
        assert all(os.path.isfile(path) for path in sprite["look_paths"].values())


def test_mini_sprite_flat_fallback_and_orphan(tmp_path, monkeypatch):
    monkeypatch.setattr(assets, "minis_directory", str(tmp_path))
    for filename in ("miniJade.png", "miniJadeBlink.png", "miniJadeTop.png",
                     "miniSamSleep.png", "miniSamRight.png"):
        (tmp_path / filename).touch()
    catalog = assets.list_mini_sprites()
    assert [sprite["id"] for sprite in catalog] == ["jade"]
    assert catalog[0]["sleep_path"] == ""
    assert catalog[0]["look_paths"]["top"].endswith("miniJadeTop.png")


def test_assets_directory_is_under_project_root():
    assert assets.assets_directory.endswith("gameAssets")
    assert os.path.isabs(assets.assets_directory)


@pytest.mark.parametrize(
    "directory_attr,relative_path",
    [
        ("sprites_directory", os.path.join("gameAssets", "sprites")),
        ("icons_directory", os.path.join("gameAssets", "icons")),
        ("music_player_directory", os.path.join("gameAssets", "musicPlayer")),
        ("sounds_directory", os.path.join("gameAssets", "sounds")),
        ("secret_images_directory", os.path.join("gameAssets", "secretImages")),
        ("programs_directory", os.path.join("gameAssets", "programs")),
        ("ads_directory", os.path.join("gameAssets", "ads")),
        ("websites_directory", os.path.join("gameAssets", "websites")),
        ("crash_directory", os.path.join("gameAssets", "crash")),
    ],
)
def test_asset_subdirectories(directory_attr, relative_path):
    directory = getattr(assets, directory_attr)
    assert directory.endswith(relative_path)
    assert os.path.isabs(directory)
    assert assets.assets_directory in directory


@pytest.mark.parametrize(
    "path_attr,filename,parent_attr",
    [
        ("sprite_path_normal", "KinitoNormal.png", "sprites_standing_directory"),
        ("sprite_path_crouching", "KinitoCrouching.png", "sprites_crouching_directory"),
        ("sprite_path_idle", "IdleGreen.png", "sprites_reading_directory"),
        (
            "sprite_path_idle_page",
            "IdlePageGreen.png",
            "sprites_reading_directory",
        ),
        (
            "sprite_path_idle_page_2",
            "IdlePage2Green.png",
            "sprites_reading_directory",
        ),
        (
            "sprite_path_idle_left",
            "IdleLeftGreen.png",
            "sprites_reading_directory",
        ),
        (
            "sprite_path_idle_right",
            "IdleRightGreen.png",
            "sprites_reading_directory",
        ),
        (
            "sprite_path_idle_top",
            "IdleTopGreen.png",
            "sprites_reading_directory",
        ),
        (
            "sprite_path_idle_bottom",
            "IdleBottomGreen.png",
            "sprites_reading_directory",
        ),
        (
            "sprite_path_idle_left_top",
            "IdleLeftTopGreen.png",
            "sprites_reading_directory",
        ),
        (
            "sprite_path_idle_right_top",
            "IdleRightTopGreen.png",
            "sprites_reading_directory",
        ),
        (
            "sprite_path_idle_left_bottom",
            "IdleLeftBottomGreen.png",
            "sprites_reading_directory",
        ),
        (
            "sprite_path_idle_right_bottom",
            "IdleRightBottomGreen.png",
            "sprites_reading_directory",
        ),
        (
            "sprite_path_idle_glasses",
            "IdleGlassesGreen.png",
            "sprites_reading_glasses_directory",
        ),
        (
            "sprite_path_idle_glasses_page",
            "IdleGlassesPageGreen.png",
            "sprites_reading_glasses_directory",
        ),
        (
            "sprite_path_idle_glasses_page_2",
            "IdleGlassesPage2Green.png",
            "sprites_reading_glasses_directory",
        ),
        (
            "sprite_path_idle_glasses_left",
            "IdleGlassesLeftGreen.png",
            "sprites_reading_glasses_directory",
        ),
        (
            "sprite_path_idle_glasses_right",
            "IdleGlassesRightGreen.png",
            "sprites_reading_glasses_directory",
        ),
        (
            "sprite_path_idle_glasses_top",
            "IdleGlassesTopGreen.png",
            "sprites_reading_glasses_directory",
        ),
        (
            "sprite_path_idle_glasses_bottom",
            "IdleGlassesBottomGreen.png",
            "sprites_reading_glasses_directory",
        ),
        (
            "sprite_path_idle_glasses_left_top",
            "IdleGlassesLeftTopGreen.png",
            "sprites_reading_glasses_directory",
        ),
        (
            "sprite_path_idle_glasses_right_top",
            "IdleGlassesRightTopGreen.png",
            "sprites_reading_glasses_directory",
        ),
        (
            "sprite_path_idle_glasses_left_bottom",
            "IdleGlassesLeftBottomGreen.png",
            "sprites_reading_glasses_directory",
        ),
        (
            "sprite_path_idle_glasses_right_bottom",
            "IdleGlassesRightBottomGreen.png",
            "sprites_reading_glasses_directory",
        ),
        ("sprite_path_magic", "Magic.png", "sprites_magic_directory"),
        ("sprite_path_magic_2", "Magic2.png", "sprites_magic_directory"),
        ("sprite_path_dizzy", "Dizzy.png", "sprites_dizzy_directory"),
        ("sprite_path_dizzy_2", "Dizzy2.png", "sprites_dizzy_directory"),
        ("sprite_path_dizzy_3", "Dizzy3.png", "sprites_dizzy_directory"),
        ("sprite_path_surf_left", "KinitoSurfLeft.png", "sprites_surfing_directory"),
        ("sprite_path_surf_right", "KinitoSurfRight.png", "sprites_surfing_directory"),
        ("sprite_path_moving", "KinitoSurfRight.png", "sprites_surfing_directory"),
        ("sprite_path_drag_left", "KinitoDragLeft.png", "sprites_drag_directory"),
        ("sprite_path_drag_right", "KinitoDragRight.png", "sprites_drag_directory"),
        ("sprite_path_sleep", "Sleep.png", "sprites_sleeping_directory"),
        ("sprite_path_sleep1", "Sleep1.png", "sprites_sleeping_directory"),
        ("sprite_path_sleep2", "Sleep2.png", "sprites_sleeping_directory"),
        ("sprite_path_sleep3", "Sleep3.png", "sprites_sleeping_directory"),
        ("sprite_path_talking", "Talking.png", "sprites_talking_directory"),
        ("sprite_path_talking2", "Talking2.png", "sprites_talking_directory"),
        ("sprite_path_thinking", "Thinking.png", "sprites_thinking_directory"),
        ("sprite_path_thinking2", "Thinking2.png", "sprites_thinking_directory"),
        ("sprite_path_hug", "KinitoHug.png", "sprites_hugging_directory"),
        ("sprite_path_hug2", "KinitoHug2.png", "sprites_hugging_directory"),
        ("crash_image_path", "blueScreen.png", "crash_directory"),
        ("page_turn_file_path", "PageTurn.mp3", "sounds_directory"),
        ("snoring_file_path", "snoring.mp3", "sounds_directory"),
        ("icon_path", "Kinito.ico", "icons_directory"),
        ("icon_path_legacy", "Icon.ico", "icons_directory"),
        ("favicon_path", "Favicon.png", "icons_directory"),
        ("minesweeper_flag_icon_path", "flag.png", "icons_directory"),
        ("music_player_play_icon_path", "play.png", "music_player_directory"),
        ("music_player_pause_icon_path", "pause.png", "music_player_directory"),
        (
            "music_player_skip_backward_icon_path",
            "skip-backward.png",
            "music_player_directory",
        ),
        (
            "music_player_skip_forward_icon_path",
            "skip-forward.png",
            "music_player_directory",
        ),
        (
            "music_player_order_icon_path",
            "arrow-right.png",
            "music_player_directory",
        ),
        (
            "music_player_shuffle_icon_path",
            "shuffle.png",
            "music_player_directory",
        ),
        (
            "music_player_repeat_one_icon_path",
            "repeat-1.png",
            "music_player_directory",
        ),
        (
            "music_player_repeat_all_icon_path",
            "repeat.png",
            "music_player_directory",
        ),
        ("timer_file_path", "Timer.mp3", "sounds_directory"),
        ("stoptalk_file_path", "StopTalking.mp3", "sounds_directory"),
        ("woosh_file_path", "Woosh.mp3", "sounds_directory"),
        ("surf_file_path", "Surf.mp3", "sounds_directory"),
        ("bomp_file_path", "Bomp.mp3", "sounds_directory"),
        ("tune_file_path", "TinyTune.mp3", "sounds_directory"),
        ("newbeginnings_file_path", "NewBeginningsPoemEdit.mp3", "sounds_directory"),
        ("crunch_file_path", "crunch.wav", "sounds_directory"),
        ("balconexe_directory", "balcon.exe", "programs_directory"),
    ],
)
def test_asset_paths_point_to_expected_files(path_attr, filename, parent_attr):
    path = getattr(assets, path_attr)
    parent = getattr(assets, parent_attr)
    assert path.endswith(filename)
    assert parent in path


@pytest.mark.parametrize(
    "path_attr",
    [
        "sprite_path_normal",
        "sprite_path_crouching",
        "sprite_path_idle",
        "sprite_path_idle_bottom",
        "sprite_path_idle_glasses",
        "sprite_path_idle_glasses_bottom",
        "sprite_path_magic",
        "sprite_path_magic_2",
        "sprite_path_dizzy",
        "sprite_path_dizzy_2",
        "sprite_path_dizzy_3",
        "sprite_path_surf_left",
        "sprite_path_surf_right",
        "sprite_path_moving",
        "sprite_path_drag_left",
        "sprite_path_drag_right",
        "sprite_path_sleep",
        "sprite_path_sleep1",
        "sprite_path_sleep2",
        "sprite_path_sleep3",
        "sprite_path_talking",
        "sprite_path_talking2",
        "sprite_path_thinking",
        "sprite_path_thinking2",
        "sprite_path_hug",
        "sprite_path_hug2",
    ],
)
def test_sprite_paths_stay_under_sprites_directory(path_attr):
    path = getattr(assets, path_attr)
    assert path.startswith(assets.sprites_directory + os.sep)


@pytest.mark.parametrize(
    "path_attr",
    ["icon_path", "icon_path_legacy", "favicon_path", "minesweeper_flag_icon_path"],
)
def test_icon_paths_stay_under_icons_directory(path_attr):
    path = getattr(assets, path_attr)
    assert path.startswith(assets.icons_directory + os.sep)


@pytest.mark.parametrize(
    "path_attr",
    [
        "timer_file_path",
        "starttalk_file_path",
        "stoptalk_file_path",
        "woosh_file_path",
        "surf_file_path",
        "bomp_file_path",
        "tune_file_path",
        "newbeginnings_file_path",
        "page_turn_file_path",
        "snoring_file_path",
        "crunch_file_path",
    ],
)
def test_sound_paths_stay_under_sounds_directory(path_attr):
    path = getattr(assets, path_attr)
    assert path.startswith(assets.sounds_directory + os.sep)


def test_list_image_files_returns_sorted_paths(tmp_path):
    for name in ("b.png", "a.webp", "notes.txt"):
        (tmp_path / name).write_bytes(b"x")
    files = assets.list_image_files(str(tmp_path))
    assert len(files) == 2
    assert files[0].endswith("a.webp")
    assert files[1].endswith("b.png")


def test_list_hug_sprite_paths_prefers_numbered_frames(tmp_path, monkeypatch):
    for name in (
        "extra.png",
        "KinitoHug1.png",
        "KinitoHug2.png",
        "KinitoHug.png",
        "ignore.txt",
    ):
        (tmp_path / name).write_bytes(b"x")
    monkeypatch.setattr(assets, "sprites_hugging_directory", str(tmp_path))
    monkeypatch.setattr(assets, "sprite_path_hug", str(tmp_path / "KinitoHug.png"))
    monkeypatch.setattr(assets, "sprite_path_hug2", str(tmp_path / "KinitoHug2.png"))

    assert [os.path.basename(path) for path in assets.list_hug_sprite_paths()] == [
        "KinitoHug.png",
        "KinitoHug1.png",
        "extra.png",
        "KinitoHug2.png",
    ]


@pytest.mark.skipif(
    not os.path.isdir(assets.sprites_standing_directory),
    reason="Standing sprites folder is not present in this checkout",
)
def test_list_standing_sprite_paths_puts_default_first():
    paths = assets.list_standing_sprite_paths(crouch=False)
    assert paths
    assert paths[0] == assets.sprite_path_normal
    assert len(paths) >= 2

    crouch_paths = assets.list_standing_sprite_paths(crouch=True)
    assert crouch_paths
    assert crouch_paths[0] == assets.sprite_path_crouching
    assert len(crouch_paths) >= 2


@pytest.mark.parametrize(
    "filename,direction",
    [
        ("KinitoNormal.png", "center"),
        ("KinitoNormalLeft.png", "left"),
        ("KinitoNormalRight.png", "right"),
        ("KinitoNormalTop.png", "top"),
        ("KinitoNormalBottom.png", "bottom"),
        ("KinitoNormalTopLeft.png", "top_left"),
        ("KinitoNormalTopRight.png", "top_right"),
        ("KinitoNormalBottomLeft.png", "bottom_left"),
        ("KinitoNormalBottomRight.png", "bottom_right"),
        ("KinitoCrouching.png", "center"),
        ("KinitoCrouchingLeft.png", "left"),
        ("KinitoCrouchingTopRight.png", "top_right"),
    ],
)
def test_standing_direction_from_path(filename, direction):
    assert assets.standing_direction_from_path(f"/sprites/{filename}") == direction


def test_standing_direction_from_path_rejects_unknown():
    assert assets.standing_direction_from_path("/sprites/Magic.png") is None


@pytest.mark.parametrize(
    "dx,dy,expected",
    [
        (0, 0, "center"),
        (10, 0, "center"),  # inside deadzone
        (100, 0, "right"),
        (-100, 0, "left"),
        (0, -100, "top"),
        (0, 100, "bottom"),
        (100, -100, "top_right"),
        (-100, 100, "bottom_left"),
    ],
)
def test_look_direction_from_delta(dx, dy, expected):
    assert assets.look_direction_from_delta(dx, dy, deadzone_px=40) == expected


@pytest.mark.skipif(
    not os.path.isdir(assets.assets_directory),
    reason="gameAssets folder is not present in this checkout",
)
def test_packaged_asset_files_exist_on_disk():
    expected_files = [
        assets.sprite_path_normal,
        assets.sprite_path_crouching,
        assets.sprite_path_idle,
        assets.sprite_path_idle_page,
        assets.sprite_path_idle_page_2,
        assets.sprite_path_idle_left,
        assets.sprite_path_idle_right,
        assets.sprite_path_idle_top,
        assets.sprite_path_idle_bottom,
        assets.sprite_path_idle_left_top,
        assets.sprite_path_idle_right_top,
        assets.sprite_path_idle_left_bottom,
        assets.sprite_path_idle_right_bottom,
        assets.sprite_path_idle_glasses,
        assets.sprite_path_idle_glasses_left,
        assets.sprite_path_idle_glasses_right,
        assets.sprite_path_idle_glasses_top,
        assets.sprite_path_idle_glasses_bottom,
        assets.sprite_path_idle_glasses_left_top,
        assets.sprite_path_idle_glasses_right_top,
        assets.sprite_path_idle_glasses_left_bottom,
        assets.sprite_path_idle_glasses_right_bottom,
        assets.sprite_path_idle_glasses_page,
        assets.sprite_path_idle_glasses_page_2,
        assets.sprite_path_magic_2,
        assets.sprite_path_dizzy,
        assets.sprite_path_dizzy_2,
        assets.sprite_path_dizzy_3,
        assets.sprite_path_drag_left,
        assets.sprite_path_drag_right,
        assets.crash_image_path,
        assets.page_turn_file_path,
        assets.icon_path,
        assets.icon_path_legacy,
        assets.favicon_path,
        assets.minesweeper_flag_icon_path,
        assets.timer_file_path,
        assets.starttalk_file_path,
        assets.balconexe_directory,
        assets.crunch_file_path,
    ]
    missing = [path for path in expected_files if not os.path.isfile(path)]
    assert missing == []


def test_crunch_sound_is_registered_as_sfx_channel():
    from kinito.sfx_channels import channel_by_id, channel_id_for_path

    assert channel_id_for_path(assets.crunch_file_path) == "crunch"
    assert channel_by_id("crunch")["path"] == assets.crunch_file_path
