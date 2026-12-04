"""Tests for the Paint feature: dialogs, save path, tools, gallery."""

from __future__ import annotations

import os
from unittest.mock import MagicMock, patch

import pytest
from PIL import Image

from content import dialogue as dlg
from content import llm_prompts as prompts
from content import paint_lines
from content.dialog_registry import find_dialog_spec, handle_dialog_response
from kinito.assets import ensure_user_media_directories
from kinito.features.paint import PaintMixin, PaintWindow, _hex_to_rgb


def test_gallery_and_detail_stay_hidden_until_ready_and_close_keeps_gallery(tmp_path):
    import tkinter as tk

    from kinito.tk_toplevels import reveal_staged_toplevel

    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("No display for Tk")
    try:
        root.withdraw()
        path = str(tmp_path / "painting.png")
        Image.new("RGB", (100, 80), "red").save(path)
        app = PaintMixin()
        app.root = root
        revealed = []

        def reveal(window, **kwargs):
            assert window.state() == "withdrawn"
            assert window.winfo_children()
            assert window.winfo_width() > 1
            revealed.append(window)
            reveal_staged_toplevel(window, **kwargs)

        with patch("kinito.features.paint.reveal_staged_toplevel", side_effect=reveal):
            app._show_paint_gallery([path])
            gallery = app._paint_gallery_window
            root.update()
            for _ in range(2):
                app._open_painting_detail(path)
                root.update()
                detail = app._paint_detail_window
                with patch.object(app, "_show_paint_gallery") as rebuild:
                    detail.tk.call(detail.protocol("WM_DELETE_WINDOW"))
                    root.update()
                    rebuild.assert_not_called()
                assert app._paint_gallery_window is gallery
                assert gallery.winfo_exists()
                assert app._paint_detail_window is None
        assert len(revealed) == 3
    finally:
        root.destroy()


@pytest.mark.parametrize("with_thumbnail", [True, False])
def test_gallery_entire_tile_opens_correct_painting(tmp_path, with_thumbnail):
    import tkinter as tk

    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("No display for Tk")
    try:
        root.withdraw()
        paths = [str(tmp_path / f"painting_{index}.png") for index in range(2)]
        for path in paths:
            Image.new("RGB", (20, 20), "red").save(path)
        app = PaintMixin()
        app.root = root
        app._open_painting_detail = MagicMock()
        with patch("kinito.features.paint.apply_window_icon"):
            if with_thumbnail:
                app._show_paint_gallery(paths)
            else:
                with patch("kinito.features.paint._thumbnail_photo", return_value=None):
                    app._show_paint_gallery(paths)
        root.update()

        def descendants(widget):
            for child in widget.winfo_children():
                yield child
                yield from descendants(child)

        labels = [widget for widget in descendants(app._paint_gallery_window)
                  if isinstance(widget, tk.Label) and widget.cget("text") in
                  {os.path.basename(path) for path in paths}]
        assert len(labels) == 2
        for label, path in zip(labels, paths, strict=True):
            for widget in (label, label.master):
                app._open_painting_detail.reset_mock()
                widget.event_generate("<Button-1>", x=1, y=1)
                root.update()
                app._open_painting_detail.assert_called_once_with(path)
            app._open_painting_detail.reset_mock()
            button = next(widget for widget in label.master.winfo_children()
                          if isinstance(widget, tk.Button))
            button.invoke()
            app._open_painting_detail.assert_called_once_with(path)
    finally:
        root.destroy()


def test_painting_preview_scales_without_cropping_or_degrading():
    from types import SimpleNamespace

    from kinito.features.paint import _painting_preview

    original = Image.new("RGB", (800, 400), "red")
    with (
        patch("kinito.features.paint.tk.Canvas") as canvas_cls,
        patch("kinito.features.paint.ImageTk.PhotoImage") as photo,
    ):
        canvas = _painting_preview(MagicMock(), original)
        resize = canvas.bind.call_args.args[1]
        for width, height, expected in (
            (200, 200, (200, 100)),
            (100, 30, (60, 30)),
            (600, 400, (600, 300)),
            (1600, 1000, (1600, 800)),
        ):
            resize(SimpleNamespace(width=width, height=height))
            assert photo.call_args.args[0].size == expected
            canvas.coords.assert_called_with(canvas.create_image.return_value, width / 2, height / 2)
        assert canvas is canvas_cls.return_value
    assert original.size == (800, 400)


def test_gallery_and_recall_images_fit_resized_windows(tmp_path):
    import tkinter as tk

    import pytest

    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("No display for Tk")
    try:
        root.withdraw()
        path = tmp_path / "landscape.png"
        Image.new("RGB", (800, 400), "red").save(path)
        app = PaintMixin()
        app.root = root
        app._open_painting_detail(str(path))
        app._open_paint_recall_popup(str(path), title="Painting", on_close=lambda: None)
        for window in (app._paint_detail_window, app._paint_recall_popup):
            window.deiconify()
            root.update()
            preview = next(w for w in window.winfo_children() if isinstance(w, tk.Canvas))
            assert abs(preview.image.width() - preview.winfo_width()) <= 1
            assert abs(preview.image.height() - preview.winfo_height()) <= 1
            assert preview.cget("bg") == window.cget("bg")
            for geometry in ("260x180", "180x300", "560x500"):
                window.geometry(geometry)
                root.update()
                preview = next(w for w in window.winfo_children() if isinstance(w, tk.Canvas))
                assert preview.image.width() <= preview.winfo_width()
                assert preview.image.height() <= preview.winfo_height()
                assert abs(preview.image.width() - 2 * preview.image.height()) <= 1
    finally:
        root.destroy()


def test_paint_picker_dialog_registered():
    spec = find_dialog_spec(dlg.PAINT_PICKER_QUESTION)
    assert spec is not None
    assert spec.marker == dlg.PAINT_PICKER_MARKER
    assert dlg.BUTTON_PAINT_DRAW in spec.ui.buttons
    assert dlg.BUTTON_PAINT_GALLERY in spec.ui.buttons
    assert dlg.BUTTON_BACK in spec.ui.buttons


def test_handle_menu_paint_opens_picker(mock_app):
    spec = find_dialog_spec(dlg.ACTIONS_MENU_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_PAINT)
    mock_app.offer_paint_picker.assert_called_once()


def test_handle_paint_picker_draw(mock_app):
    spec = find_dialog_spec(dlg.PAINT_PICKER_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_PAINT_DRAW)
    mock_app.open_paint.assert_called_once()


def test_handle_paint_picker_gallery(mock_app):
    spec = find_dialog_spec(dlg.PAINT_PICKER_QUESTION)
    handle_dialog_response(mock_app, spec, dlg.BUTTON_PAINT_GALLERY)
    mock_app.open_paint_gallery.assert_called_once()


def test_paint_prompt_exists():
    assert isinstance(prompts.PAINT_PROMPT, str) and prompts.PAINT_PROMPT.strip()


def test_hex_to_rgb():
    assert _hex_to_rgb("#ff0000") == (255, 0, 0)
    assert _hex_to_rgb("#00ff00") == (0, 255, 0)


def test_ensure_user_media_creates_paintings(tmp_path, monkeypatch):
    media = tmp_path / "userMedia"
    paints = media / "paintings"
    monkeypatch.setattr("kinito.assets.user_media_directory", str(media))
    monkeypatch.setattr("kinito.assets.paintings_directory", str(paints))
    ensure_user_media_directories()
    assert paints.is_dir()


def test_paint_window_save_writes_png(tmp_path, monkeypatch):
    paints = tmp_path / "paintings"
    paints.mkdir()
    monkeypatch.setattr("kinito.features.paint.paintings_directory", str(paints))
    monkeypatch.setattr(
        "kinito.features.paint.ensure_user_media_directories", lambda: None
    )

    app = MagicMock()
    app.root = MagicMock()
    app.root.after = MagicMock(side_effect=lambda delay, fn, *a: fn(*a) if callable(fn) else None)
    app.speak_paint_line = MagicMock()
    app.window = MagicMock()

    window = PaintWindow(app)
    window.window = MagicMock()
    window._draw.ellipse((10, 10, 40, 40), fill=(0, 0, 0))
    path = window.save()

    assert path is not None
    assert os.path.isfile(path)
    assert path.endswith(".png")
    img = Image.open(path)
    assert img.size == (PaintWindow.CANVAS_W, PaintWindow.CANVAS_H)
    assert window._saved_name == os.path.basename(path)
    window.window.title.assert_called()
    title = window.window.title.call_args.args[0]
    assert title.endswith(" - Paint")
    assert window._saved_name in title
    app.speak_paint_line.assert_called()
    assert app.speak_paint_line.call_args.args[0] in paint_lines.PAINT_SAVE_LINES


@pytest.mark.parametrize("subject_id,prefix", [
    (None, "paint"), ("me", "kinito"), ("best_friend", "best_friend"),
    ("happiness", "happiness"), ("sadness", "sadness"),
    ("us", "the_two_of_us"), ("fear", "biggest_fear"),
])
def test_paint_save_names_requested_subject(tmp_path, monkeypatch, subject_id, prefix):
    monkeypatch.setattr("kinito.features.paint.paintings_directory", str(tmp_path))
    monkeypatch.setattr("kinito.features.paint.ensure_user_media_directories", lambda: None)
    subject = {"id": subject_id, "title": "request"} if subject_id else None
    window = PaintWindow(MagicMock(), subject=subject)
    window.window = MagicMock()
    window._speak_subject_reaction = MagicMock()
    path = window.save()
    assert os.path.basename(path).startswith(f"{prefix}_")
    assert os.path.isfile(path)
    with Image.open(path) as saved:
        assert saved.info.get("kinito_paint_subject") == subject_id
    assert window._saved_name == os.path.basename(path)
    window.window.title.assert_called_with(f"{window._saved_name} - Paint")
    if subject_id:
        window._speak_subject_reaction.assert_called_once_with(path)


def test_paint_window_tools_and_stamp():
    app = MagicMock()
    window = PaintWindow(app)
    window.canvas = MagicMock()
    window._set_tool("pencil")
    window._set_tip("circle", 10)
    window._set_color("#ff0000")
    window._stamp(50, 50)
    window.canvas.create_oval.assert_called()
    pixel = window._image.getpixel((50, 50))
    assert pixel == (255, 0, 0)


def test_paint_window_eraser_uses_white():
    app = MagicMock()
    window = PaintWindow(app)
    window.canvas = MagicMock()
    window._set_color("#000000")
    window._draw.rectangle((0, 0, 20, 20), fill=(0, 0, 0))
    window._set_tool("eraser")
    window._stamp(10, 10)
    assert window._image.getpixel((10, 10)) == (255, 255, 255)


def test_brush_cursor_uses_black_and_white_outlines():
    app = MagicMock()
    window = PaintWindow(app)
    window.canvas = MagicMock()
    window._cursor_xy = (40, 40)
    window._set_tool("pencil")
    window._set_tip("circle", 10)
    window._redraw_brush_cursor()
    outlines = [call.kwargs.get("outline") for call in window.canvas.create_oval.call_args_list]
    assert "white" in outlines
    assert "black" in outlines
    window.canvas.delete.assert_called_with("brush_cursor")


def test_brush_cursor_stays_on_top_after_stamp():
    app = MagicMock()
    window = PaintWindow(app)
    window.canvas = MagicMock()
    window._cursor_xy = (20, 20)
    window._redraw_brush_cursor()
    window.canvas.tag_raise.reset_mock()
    window._stamp(20, 20)
    window.canvas.tag_raise.assert_called_with("brush_cursor")


def test_brush_cursor_hidden_when_leaving_canvas():
    app = MagicMock()
    window = PaintWindow(app)
    window.canvas = MagicMock()
    window._cursor_xy = (10, 10)
    window._drawing = False
    window._on_cursor_leave(MagicMock())
    assert window._cursor_xy is None
    window.canvas.delete.assert_called_with("brush_cursor")


def test_paint_window_commit_shapes():
    app = MagicMock()
    window = PaintWindow(app)
    window.canvas = MagicMock()
    window._set_color("#0000ff")

    window._set_shape_tool("line", 10)
    window._commit_shape(0, 0, 30, 30)
    window.canvas.create_line.assert_called()
    assert window._tool == "line"
    assert window._tip_size == 10

    window._set_shape_tool("circle", 16)
    window._commit_shape(5, 5, 40, 40)
    window.canvas.create_oval.assert_called()
    assert window._tip_size == 16

    window._set_shape_tool("rect", 4)
    window._commit_shape(5, 5, 40, 40)
    window.canvas.create_rectangle.assert_called()
    assert window._tip_size == 4


def test_paint_commit_shapes_reversed_drag():
    """PIL rejects inverted boxes; dragging up/left must still commit."""
    app = MagicMock()
    window = PaintWindow(app)
    window.canvas = MagicMock()
    window._set_color("#00ff00")

    window._set_shape_tool("circle", 10)
    window._commit_shape(40, 40, 5, 10)  # right→left, bottom→top
    window.canvas.create_oval.assert_called_with(5, 10, 40, 40, outline="#00ff00", width=3)
    # Outline pixel near the normalized box edge should be green.
    assert window._image.getpixel((5, 25)) == (0, 255, 0)

    window._set_shape_tool("rect", 10)
    window._commit_shape(50, 5, 10, 40)
    window.canvas.create_rectangle.assert_called_with(
        10, 5, 50, 40, outline="#00ff00", width=3
    )


def test_paint_shape_tip_switches_back_to_pencil():
    app = MagicMock()
    window = PaintWindow(app)
    window._set_shape_tool("line", 10)
    assert window._tool == "line"
    window._set_tip("circle", 10)
    assert window._tool == "pencil"
    assert window._tip_shape == "circle"
    assert window._tip_size == 10


def test_paint_tool_defs_exclude_shapes():
    from kinito.features.paint import _SHAPE_TIP_SPECS, _TOOL_DEFS

    tool_ids = [t for t, _ in _TOOL_DEFS]
    assert tool_ids == ["eraser", "pencil", "spray", "fill"]
    shape_tools = {t for t, _, _ in _SHAPE_TIP_SPECS}
    assert shape_tools == {"line", "circle", "rect"}
    assert all(
        sum(1 for t, _, _ in _SHAPE_TIP_SPECS if t == shape) == 3
        for shape in ("line", "circle", "rect")
    )


def test_tool_icon_images():
    from kinito.features.paint import _TOOL_DEFS, _TOOL_ICON_SIZE, _tool_icon_image

    for tool_id, _ in _TOOL_DEFS:
        icon = _tool_icon_image(tool_id)
        assert icon.size == (_TOOL_ICON_SIZE, _TOOL_ICON_SIZE)
        assert icon.mode == "RGBA"
        alpha = icon.split()[-1]
        assert alpha.getextrema()[1] > 0


def test_paint_fill_floods_region():
    app = MagicMock()
    window = PaintWindow(app)
    window.canvas = MagicMock()
    window._set_color("#ff0000")
    # Closed black box on white canvas; fill inside should turn red.
    window._draw.rectangle((10, 10, 40, 40), outline=(0, 0, 0))
    window._set_tool("fill")
    with patch.object(window, "_sync_canvas_from_image") as sync:
        window._flood_fill_at(25, 25)
        sync.assert_called_once()
    assert window._image.getpixel((25, 25)) == (255, 0, 0)
    assert window._image.getpixel((0, 0)) == (255, 255, 255)


def test_paint_fill_tip_switches_to_pencil():
    app = MagicMock()
    window = PaintWindow(app)
    window._set_tool("fill")
    window._set_tip("rect", 4)
    assert window._tool == "pencil"
    assert window._tip_shape == "rect"

def test_spray_uses_tip_size_and_throttles():
    app = MagicMock()
    window = PaintWindow(app)
    window.canvas = MagicMock()
    window._set_tool("spray")
    window._set_tip("circle", 4)
    window._set_color("#000000")

    with patch.object(window, "_stamp") as stamp:
        window._spray_at(50, 50)
        first_calls = stamp.call_count
        assert 1 <= first_calls <= 3
        # Same spot / tiny move should be throttled away.
        stamp.reset_mock()
        window._spray_at(51, 50)
        assert stamp.call_count == 0
        # Farther move sprays again.
        window._spray_at(80, 50)
        assert stamp.call_count >= 1


class _GamesStub:
    def _is_game_active(self):
        return False


class _PaintHost(PaintMixin, _GamesStub):
    def __init__(self):
        self.root = MagicMock()
        self.root.after = MagicMock(
            side_effect=lambda delay, fn, *a: fn(*a) if callable(fn) else None
        )
        self.speak = MagicMock()
        self._paint_window = None
        self._paint_session = None
        self._paint_gallery_window = None
        self._paint_detail_window = None
        self.show_popup_image = MagicMock()


def test_speak_paint_line_uses_ai_hint():
    host = _PaintHost()
    host.speak_paint_line("Nice strokes!")
    host.speak.assert_called_once_with("Nice strokes!", ai_hint=prompts.PAINT_PROMPT)


def test_offer_paint_picker_speaks_question():
    host = _PaintHost()
    host.offer_paint_picker()
    host.speak.assert_called_once_with(dlg.PAINT_PICKER_QUESTION, 45, True)


def test_open_paint_gallery_empty(tmp_path, monkeypatch):
    paints = tmp_path / "paintings"
    paints.mkdir()
    monkeypatch.setattr("kinito.features.paint.paintings_directory", str(paints))
    monkeypatch.setattr(
        "kinito.features.paint.ensure_user_media_directories", lambda: None
    )
    host = _PaintHost()
    host.open_paint_gallery()
    assert host.speak.call_args.args[0] in paint_lines.PAINT_GALLERY_EMPTY_LINES
    assert host.speak.call_args.kwargs.get("ai_hint") == prompts.PAINT_PROMPT


def test_open_paint_gallery_with_files(tmp_path, monkeypatch):
    paints = tmp_path / "paintings"
    paints.mkdir()
    sample = paints / "paint_test.png"
    Image.new("RGB", (8, 8), "red").save(sample)

    monkeypatch.setattr("kinito.features.paint.paintings_directory", str(paints))
    monkeypatch.setattr(
        "kinito.features.paint.ensure_user_media_directories", lambda: None
    )

    host = _PaintHost()
    with patch.object(host, "_show_paint_gallery") as show:
        host.open_paint_gallery()
        show.assert_called_once()
        paths = show.call_args.args[0]
        assert any(p.endswith("paint_test.png") for p in paths)
    assert host.speak.call_args.args[0] in paint_lines.PAINT_GALLERY_OPEN_LINES


def test_is_game_active_when_paint_open():
    host = _PaintHost()
    fake = MagicMock()
    fake.winfo_exists.return_value = True
    host._paint_window = fake
    assert host._is_paint_active() is True
    assert host._is_game_active() is True
    assert host._is_paint_only_active() is True


def test_is_paint_only_active_false_when_real_game():
    class _BusyGame(_GamesStub):
        def _is_game_active(self):
            return True

    class Host(PaintMixin, _BusyGame):
        def __init__(self):
            self._paint_window = MagicMock()
            self._paint_window.winfo_exists.return_value = True

    host = Host()
    assert host._is_paint_active() is True
    assert host._is_paint_only_active() is False


def test_delete_painting_removes_file(tmp_path, monkeypatch):
    paints = tmp_path / "paintings"
    paints.mkdir()
    sample = paints / "paint_delete_me.png"
    Image.new("RGB", (8, 8), "blue").save(sample)
    monkeypatch.setattr("kinito.features.paint.paintings_directory", str(paints))
    monkeypatch.setattr(
        "kinito.features.paint.ensure_user_media_directories", lambda: None
    )

    host = _PaintHost()
    assert sample.is_file()
    os.remove(sample)
    assert host._list_painting_paths() == []


def test_paint_mixin_on_floating_assistant():
    from kinito.app import FloatingAssistant
    from kinito.features.paint import PaintMixin

    assert issubclass(FloatingAssistant, PaintMixin)
    assert hasattr(FloatingAssistant, "offer_paint_picker")
    assert hasattr(FloatingAssistant, "open_paint")
    assert hasattr(FloatingAssistant, "open_paint_gallery")
    assert hasattr(FloatingAssistant, "speak_paint_line")
    assert hasattr(FloatingAssistant, "_is_paint_only_active")


def test_sanitize_painting_filename():
    from kinito.features.paint import sanitize_painting_filename

    assert sanitize_painting_filename("My Cool Art") == "My Cool Art.png"
    assert sanitize_painting_filename("friendship!!") == "friendship.png"
    assert sanitize_painting_filename("  already.png  ") == "already.png"
    assert sanitize_painting_filename("../secret") == "secret.png"
    assert sanitize_painting_filename("   ") is None
    assert sanitize_painting_filename("???") is None


def test_rename_painting_file(tmp_path, monkeypatch):
    paints = tmp_path / "paintings"
    paints.mkdir()
    sample = paints / "paint_old.png"
    Image.new("RGB", (8, 8), "green").save(sample)
    monkeypatch.setattr("kinito.features.paint.paintings_directory", str(paints))
    monkeypatch.setattr(
        "kinito.features.paint.ensure_user_media_directories", lambda: None
    )

    from kinito.features.paint import sanitize_painting_filename

    new_name = sanitize_painting_filename("Axolotl Friends")
    assert new_name == "Axolotl Friends.png"
    new_path = paints / new_name
    os.rename(sample, new_path)
    host = _PaintHost()
    paths = host._list_painting_paths()
    assert any(p.endswith("Axolotl Friends.png") for p in paths)
    assert not sample.exists()


def test_thumbnail_helper(tmp_path):
    from kinito.features.paint import _THUMB_SIZE, _thumbnail_image

    sample = tmp_path / "thumb.png"
    Image.new("RGB", (40, 30), "green").save(sample)
    thumb = _thumbnail_image(str(sample))
    assert thumb is not None
    assert thumb.size == _THUMB_SIZE
    assert _thumbnail_image(str(tmp_path / "missing.png")) is None
