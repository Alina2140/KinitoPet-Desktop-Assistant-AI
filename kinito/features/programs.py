"""Desktop shortcuts, secret images, reminders, and window tricks."""

import os
import random
import re
import time
import tkinter as tk
from datetime import datetime
from tkinter import Label, Toplevel

import pyautogui
from PIL import Image, ImageTk

from content import dialogue as dlg
from content import llm_prompts as prompts
from kinito.assets import secret_images_directory, timer_file_path
from kinito.tk_timers import cancel_after, schedule_after
from kinito.tk_toplevels import (
    create_staged_toplevel,
    pin_assistant_screen_position,
    reveal_staged_toplevel,
    schedule_assistant_position_restore,
)
from kinito.window_icon import apply_window_icon
from kinito.window_targets import list_monitor_rects, random_fully_visible_origin


class ProgramsMixin:
    """Launch programs, show images, set timers, and report the time."""

    _REMINDER_COUNTDOWN_GAP = 10
    _REMINDER_COUNTDOWN_BOTTOM_MARGIN = 4

    def setup_reminder_countdown_button(self):
        """Create the on-screen countdown button (hidden until a timer runs)."""
        self._reminder_end_at = None
        self._reminder_tick_timer = None
        self._reminder_countdown_btn = tk.Button(
            self.root,
            text="0:00",
            font=("Arial", 9, "bold"),
            relief=tk.RIDGE,
            bd=1,
            padx=4,
            pady=1,
            bg="#d9d9d9",
            activebackground="#d9d9d9",
            highlightthickness=0,
            command=self._open_reminder_controls,
        )

    def setup_focus_timer_countdown_button(self):
        """Create the on-screen focus-timer button (hidden until a focus countdown runs)."""
        self._focus_timer_end_at = None
        self._focus_timer_tick_timer = None
        self._focus_timer_id = 0
        self._focus_timer_countdown_btn = tk.Button(
            self.root,
            text="0:00",
            font=("Arial", 9, "bold"),
            relief=tk.RIDGE,
            bd=1,
            padx=4,
            pady=1,
            bg="#c8d9ef",
            activebackground="#c8d9ef",
            highlightthickness=0,
            command=self.open_focus_timer_controls,
        )

    _DURATION_PART_RE = re.compile(
        r"(\d+)\s*(h|hrs?|hours?|m|mins?|minutes?|s|secs?|seconds?)",
        re.IGNORECASE,
    )

    @staticmethod
    def _parse_reminder_duration(duration_text: str) -> int | None:
        """Return seconds parsed from *duration_text*, or None if invalid.

        Accepts ``MM:SS`` / ``H:MM:SS`` clock formats, h/m/s suffixes such
        as ``1h 30m`` or ``45s``, and a bare number meaning minutes.
        """
        text = str(duration_text).strip()
        if not text:
            return None

        if ":" in text:
            parts = text.split(":")
            if not (2 <= len(parts) <= 3) or not all(
                part.isdigit() for part in parts
            ):
                return None
            values = [int(part) for part in parts]
            hours, minutes, seconds = (
                (0, values[0], values[1]) if len(values) == 2 else tuple(values)
            )
            if minutes >= 60 or seconds >= 60:
                return None
            total = hours * 3600 + minutes * 60 + seconds
            return total if total > 0 else None

        matches = ProgramsMixin._DURATION_PART_RE.findall(text)
        if matches:
            total = 0
            for amount, unit in matches:
                value = int(amount)
                unit = unit.lower()
                if unit.startswith("h"):
                    total += value * 3600
                elif unit.startswith("s"):
                    total += value
                else:
                    total += value * 60
            return total if total > 0 else None

        digits = [char for char in text if char.isdigit()]
        if not digits:
            return None
        value = int("".join(digits))
        return value * 60 if value > 0 else None

    @staticmethod
    def format_reminder_countdown(total_seconds: int) -> str:
        """Format *total_seconds* as M:SS or H:MM:SS for the countdown button."""
        total_seconds = max(0, total_seconds)
        hours, remainder = divmod(total_seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        if hours:
            return f"{hours}:{minutes:02d}:{seconds:02d}"
        return f"{minutes}:{seconds:02d}"

    def _reminder_seconds_left(self) -> int:
        end_at = getattr(self, "_reminder_end_at", None)
        if end_at is None:
            return 0
        return max(0, int(end_at - time.monotonic()))

    def _reminder_is_active(self) -> bool:
        return self._reminder_seconds_left() > 0

    def _update_reminder_countdown_button(self):
        """Refresh countdown label text from the remaining time."""
        button = getattr(self, "_reminder_countdown_btn", None)
        if button is None:
            return
        try:
            button.config(text=self.format_reminder_countdown(self._reminder_seconds_left()))
        except tk.TclError:
            pass

    def _sprite_display_height(self) -> int:
        """Return the visible sprite height in pixels."""
        if hasattr(self, "_sprite_pixel_size"):
            return self._sprite_pixel_size()[1]
        img = getattr(self, "img_normal", None)
        return max(getattr(img, "height", 0), 1)

    def _reminder_countdown_window_height(self) -> int:
        """Return the assistant window height needed for sprite + active controls."""
        return self._assistant_controls_window_height()

    def _control_button_height(self, button) -> int:
        """Return the requested height for a control button, with a safe fallback."""
        if button is None:
            return 22
        try:
            self.root.update_idletasks()
            return button.winfo_reqheight()
        except tk.TclError:
            return 22

    def _assistant_controls_active(self) -> bool:
        """Return True while reminder or focus-timer controls should be visible."""
        return self._reminder_is_active() or self._focus_timer_is_active()

    def _assistant_controls_window_height(self) -> int:
        """Return the assistant window height needed for sprite + control buttons."""
        height = self._sprite_display_height()
        gap = self._REMINDER_COUNTDOWN_GAP
        margin = self._REMINDER_COUNTDOWN_BOTTOM_MARGIN
        reminder_btn = getattr(self, "_reminder_countdown_btn", None)
        focus_btn = getattr(self, "_focus_timer_countdown_btn", None)
        if self._reminder_is_active():
            height += gap + self._control_button_height(reminder_btn)
        if self._focus_timer_is_active():
            height += gap + self._control_button_height(focus_btn)
        return height + margin

    def _sync_assistant_controls_layout(self):
        """Resize the window and place reminder/focus buttons under the sprite."""
        reminder_btn = getattr(self, "_reminder_countdown_btn", None)
        focus_btn = getattr(self, "_focus_timer_countdown_btn", None)
        reminder_active = self._reminder_is_active()
        focus_active = self._focus_timer_is_active()

        for active, button in (
            (reminder_active, reminder_btn),
            (focus_active, focus_btn),
        ):
            if not active and button is not None:
                try:
                    if button.winfo_ismapped():
                        button.place_forget()
                except tk.TclError:
                    pass

        if not self._assistant_controls_active():
            self._restore_window_after_assistant_controls()
            return

        try:
            self.root.update_idletasks()
            if not getattr(self, "_assistant_controls_extended", False):
                if hasattr(self, "_sprite_pixel_size"):
                    self._assistant_controls_prev_height = self._sprite_pixel_size()[1]
                else:
                    self._assistant_controls_prev_height = max(
                        self.root.winfo_height(), 1
                    )
                self._assistant_controls_extended = True
            width = (
                self._sprite_pixel_size()[0]
                if hasattr(self, "_sprite_pixel_size")
                else max(self.root.winfo_width(), self._window_screen_size()[0], 1)
            )
            target_h = self._assistant_controls_window_height()
            x = getattr(self, "x", self.root.winfo_x())
            y = getattr(self, "y", self.root.winfo_y())
            self.root.geometry(f"{width}x{target_h}+{x}+{y}")

            y = self._sprite_display_height() + self._REMINDER_COUNTDOWN_GAP
            if reminder_active and reminder_btn is not None:
                self._update_reminder_countdown_button()
                reminder_btn.place(relx=0.5, y=y, anchor="n")
                y += self._control_button_height(reminder_btn) + self._REMINDER_COUNTDOWN_GAP
            if focus_active and focus_btn is not None:
                self._update_focus_timer_countdown_button()
                focus_btn.place(relx=0.5, y=y, anchor="n")
        except tk.TclError:
            pass

    def _extend_window_for_reminder_countdown(self):
        """Reserve space below the sprite for on-screen assistant controls."""
        self._sync_assistant_controls_layout()

    def _restore_window_after_assistant_controls(self):
        """Shrink the assistant window after all control buttons are hidden."""
        if not getattr(self, "_assistant_controls_extended", False):
            return
        try:
            self.root.update_idletasks()
            if hasattr(self, "_sprite_pixel_size"):
                width, sprite_h = self._sprite_pixel_size()
            else:
                width = max(self.root.winfo_width(), 1)
                sprite_h = self._sprite_display_height()
            height = getattr(self, "_assistant_controls_prev_height", None)
            if height is None:
                height = sprite_h
            x = getattr(self, "x", self.root.winfo_x())
            y = getattr(self, "y", self.root.winfo_y())
            self.root.geometry(f"{width}x{height}+{x}+{y}")
        except tk.TclError:
            pass
        finally:
            self._assistant_controls_extended = False
            self._assistant_controls_prev_height = None

    def _restore_window_after_reminder_countdown(self):
        """Shrink the assistant window after the countdown is hidden."""
        self._restore_window_after_assistant_controls()

    def _show_reminder_countdown_button(self):
        """Show the countdown button centered under Kinito's sprite."""
        self._sync_assistant_controls_layout()

    def _hide_reminder_countdown_button(self):
        """Hide the countdown button when no timer is running."""
        self._sync_assistant_controls_layout()

    def _clear_reminder(self):
        """Stop the active reminder and hide the countdown button."""
        if getattr(self, "_reminder_end_at", None) is not None:
            self._reminder_id = getattr(self, "_reminder_id", 0) + 1
        self._reminder_end_at = None
        cancel_after(self.root, self, "_reminder_tick_timer")
        self._hide_reminder_countdown_button()

    def _start_reminder(self, total_seconds: int):
        """Begin or replace a reminder countdown for *total_seconds*."""
        self._reminder_id = getattr(self, "_reminder_id", 0) + 1
        self._reminder_end_at = time.monotonic() + total_seconds
        self._show_reminder_countdown_button()
        self._schedule_reminder_tick()

    def _schedule_reminder_tick(self):
        """Update the countdown once per second until the reminder fires."""
        cancel_after(self.root, self, "_reminder_tick_timer")
        if not getattr(self, "_running", True):
            return
        if self._reminder_end_at is None:
            return
        try:
            if not self.root.winfo_exists():
                return
        except tk.TclError:
            return

        remaining = self._reminder_seconds_left()
        if remaining <= 0:
            self._reminder_end_at = None
            self._hide_reminder_countdown_button()
            self._fire_reminder()
            return

        self._update_reminder_countdown_button()
        schedule_after(
            self.root,
            self,
            "_reminder_tick_timer",
            1000,
            self._reminder_tick,
        )

    def _reminder_tick(self):
        """Single countdown tick; reschedule while time remains."""
        self._reminder_tick_timer = None
        self._schedule_reminder_tick()

    def _open_reminder_controls(self):
        """Open cancel/adjust options for the running reminder."""
        if not self._reminder_is_active():
            return
        self.speak(dlg.REMINDER_MANAGE_PROMPT, 45, True)

    def cancel_reminder(self):
        """Cancel the running reminder."""
        if self._reminder_end_at is None:
            return
        self._clear_reminder()
        self.speak(dlg.pick_line(dlg.REMINDER_CANCELLED_LINES))

    def _focus_timer_seconds_left(self) -> int:
        end_at = getattr(self, "_focus_timer_end_at", None)
        if end_at is None:
            return 0
        return max(0, int(end_at - time.monotonic()))

    def _focus_timer_is_active(self) -> bool:
        return self._focus_timer_seconds_left() > 0

    def _update_focus_timer_countdown_button(self):
        """Refresh focus-timer label text from the remaining time."""
        button = getattr(self, "_focus_timer_countdown_btn", None)
        if button is None:
            return
        try:
            button.config(text=self.format_reminder_countdown(self._focus_timer_seconds_left()))
        except tk.TclError:
            pass

    def _clear_focus_timer(self):
        """Stop the active focus timer and hide the countdown button."""
        if getattr(self, "_focus_timer_end_at", None) is not None:
            self._focus_timer_id = getattr(self, "_focus_timer_id", 0) + 1
        self._focus_timer_end_at = None
        cancel_after(self.root, self, "_focus_timer_tick_timer")
        self._sync_assistant_controls_layout()

    def _start_focus_timer(self, total_seconds: int):
        """Begin or replace a focus countdown for *total_seconds*."""
        self._focus_timer_id = getattr(self, "_focus_timer_id", 0) + 1
        self._focus_timer_end_at = time.monotonic() + total_seconds
        self._sync_assistant_controls_layout()
        self._schedule_focus_timer_tick()

    def _schedule_focus_timer_tick(self):
        """Update the focus countdown once per second until it ends."""
        cancel_after(self.root, self, "_focus_timer_tick_timer")
        if not getattr(self, "_running", True):
            return
        if self._focus_timer_end_at is None:
            return
        try:
            if not self.root.winfo_exists():
                return
        except tk.TclError:
            return

        remaining = self._focus_timer_seconds_left()
        if remaining <= 0:
            self._focus_timer_end_at = None
            self._sync_assistant_controls_layout()
            self._fire_focus_timer()
            return

        self._update_focus_timer_countdown_button()
        schedule_after(
            self.root,
            self,
            "_focus_timer_tick_timer",
            1000,
            self._focus_timer_tick,
        )

    def _focus_timer_tick(self):
        """Single focus-countdown tick; reschedule while time remains."""
        self._focus_timer_tick_timer = None
        self._schedule_focus_timer_tick()

    def open_focus_timer_controls(self):
        """Open set/manage options for the focus timer."""
        if not getattr(self, "_focus_mode", False):
            return
        if self._focus_timer_is_active():
            self.speak(dlg.FOCUS_TIMER_MANAGE_PROMPT, 45, True, allow_in_focus=True)
            return
        self.speak(dlg.FOCUS_TIMER_MINUTES_PROMPT, 45, True, allow_in_focus=True)

    def set_focus_timer(self, duration):
        """Start a focus-mode countdown for the given duration."""
        if not getattr(self, "_focus_mode", False):
            return
        parsed = self._parse_reminder_duration(duration)
        if parsed is None:
            self.speak(
                dlg.pick_line(dlg.REMINDER_INVALID_LINES),
                45,
                True,
                allow_in_focus=True,
            )
            return

        self._start_focus_timer(parsed)
        self.speak(
            dlg.pick_line(dlg.FOCUS_TIMER_SET_LINES),
            allow_in_focus=True,
            skip_ai=True,
        )

    def adjust_focus_timer(self, duration):
        """Replace the running focus timer with a new duration."""
        if not getattr(self, "_focus_mode", False):
            return
        parsed = self._parse_reminder_duration(duration)
        if parsed is None:
            self.speak(
                dlg.pick_line(dlg.REMINDER_INVALID_LINES),
                45,
                True,
                allow_in_focus=True,
            )
            return

        self._start_focus_timer(parsed)
        self.speak(
            dlg.pick_line(dlg.FOCUS_TIMER_ADJUSTED_LINES),
            allow_in_focus=True,
            skip_ai=True,
        )

    def cancel_focus_timer(self):
        """Cancel the running focus timer without leaving focus mode."""
        if getattr(self, "_focus_timer_end_at", None) is None:
            return
        self._clear_focus_timer()
        self.speak(
            dlg.pick_line(dlg.FOCUS_TIMER_CANCELLED_LINES),
            allow_in_focus=True,
            skip_ai=True,
        )

    def _fire_focus_timer(self):
        """End focus mode when the focus countdown finishes."""
        if not self._running:
            return
        if not getattr(self, "_focus_mode", False):
            return
        self._focus_mode = False
        self.play_sfx(timer_file_path)
        self.speak(dlg.pick_line(dlg.FOCUS_TIMER_DONE_LINES), skip_ai=True)

    def _launch_shortcut(self, shortcut_path):
        """Open a Windows .lnk shortcut; return True on success."""
        try:
            os.startfile(shortcut_path)
            return True
        except OSError:
            return False

    def play_random_program(self):
        """Launch a random desktop shortcut or explain why none was found."""
        desktop_path = os.path.join(os.path.expanduser("~"), "Desktop")

        try:
            if os.path.exists(desktop_path) and os.path.isdir(desktop_path):
                shortcut_files = [
                    file for file in os.listdir(desktop_path) if file.endswith(".lnk")
                ]
                if shortcut_files:
                    selected_shortcut = random.choice(shortcut_files)
                    if self._launch_shortcut(os.path.join(desktop_path, selected_shortcut)):
                        return
                else:
                    self.speak(dlg.pick_line(dlg.NO_DESKTOP_SHORTCUTS_LINES))
                    self.speak_random_question()
                    return

            onedrive_path = os.path.join(os.path.expanduser("~"), "OneDrive", "Desktop")
            if os.path.exists(onedrive_path) and os.path.isdir(onedrive_path):
                onedrive_shortcuts = [
                    file for file in os.listdir(onedrive_path) if file.endswith(".lnk")
                ]
                if onedrive_shortcuts:
                    selected_shortcut = random.choice(onedrive_shortcuts)
                    if self._launch_shortcut(os.path.join(onedrive_path, selected_shortcut)):
                        return
                self.speak(dlg.pick_line(dlg.NO_ONEDRIVE_SHORTCUTS_LINES))
                self.speak_random_question()
                return

            self.speak(dlg.pick_line(dlg.DESKTOP_NOT_FOUND_LINES))
            self.speak_random_question()
        except OSError:
            self.speak(dlg.pick_line(dlg.DESKTOP_NOT_FOUND_LINES))
            self.speak_random_question()

    def minimize_current_window(self):
        """Send Win+Down to minimize the active window."""
        try:
            pyautogui.hotkey("winleft", "down")
        except (OSError, pyautogui.FailSafeException):
            pass

    def show_image(self):
        """Pick a random image from secretImages and display it."""
        secret_images_folder = secret_images_directory

        if os.path.exists(secret_images_folder) and os.path.isdir(secret_images_folder):
            image_files = [
                file
                for file in os.listdir(secret_images_folder)
                if file.endswith((".jpg", ".jpeg", ".png"))
            ]

            if image_files:
                selected_image = random.choice(image_files)
                image_path = os.path.join(secret_images_folder, selected_image)
                self.show_image_window(image_path)
            else:
                self.speak(dlg.pick_line(dlg.NO_SECRET_IMAGES_LINES))
                self.speak_random_question()
        else:
            self.speak(dlg.pick_line(dlg.SECRET_IMAGES_NOT_FOUND_LINES))
            self.speak_random_question()

    @staticmethod
    def _bind_image_click_regions(label, click_regions) -> None:
        """Wire invisible hotspots (normalized image fractions) onto *label*.

        Regions are (x0, y0, x1, y1, callback) fractions of the displayed image;
        since they are resolved against the label's own pixels they stay aligned
        wherever the popup is dragged.
        """

        def _hit_region(event):
            width = max(1, label.winfo_width())
            height = max(1, label.winfo_height())
            fx, fy = event.x / width, event.y / height
            for x0, y0, x1, y1, callback in click_regions:
                if x0 <= fx <= x1 and y0 <= fy <= y1:
                    return callback
            return None

        def _on_click(event):
            callback = _hit_region(event)
            if callback is not None:
                callback()

        def _on_motion(event):
            label.configure(cursor="hand2" if _hit_region(event) else "")

        label.bind("<Button-1>", _on_click)
        label.bind("<Motion>", _on_motion)
        label.bind("<Leave>", lambda _event: label.configure(cursor=""))

    def show_popup_image(
        self,
        image_path,
        *,
        width=None,
        height=None,
        x=None,
        y=None,
        title="KinitoPET",
        on_close=None,
        modal=False,
        max_width_ratio=0.7,
        max_height_ratio=0.7,
        min_long_edge=None,
        random_position=False,
        click_regions=None,
    ):
        """Show *image_path* in a topmost popup sized to the image (or a fixed box).

        When *min_long_edge* is set, tiny images are upscaled so their longer side
        reaches at least that many pixels (still clamped to the screen fit ratios).
        When *random_position* is True and *x*/*y* are omitted, place the popup
        at a random fully-visible spot on any monitor (like ambient nudges).
        """
        try:
            img = Image.open(image_path)
        except OSError:
            if on_close is not None:
                on_close()
            return

        self.root.update_idletasks()
        query = getattr(self, "_query_primary_screen_rect", None)
        if callable(query):
            screen_x, screen_y, screen_w, screen_h = query()
        else:
            screen_x = self.root.winfo_vrootx()
            screen_y = self.root.winfo_vrooty()
            screen_w = self.root.winfo_vrootwidth()
            screen_h = self.root.winfo_vrootheight()

        img_w, img_h = img.size
        if width is None or height is None:
            max_w = max(int(screen_w * max_width_ratio), 1)
            max_h = max(int(screen_h * max_height_ratio), 1)
            scale_fit = min(max_w / max(img_w, 1), max_h / max(img_h, 1))
            if min_long_edge is not None:
                needed = float(min_long_edge) / max(img_w, img_h, 1)
                scale = min(scale_fit, max(1.0, needed))
            else:
                scale = min(1.0, scale_fit)
            width = max(1, int(img_w * scale))
            height = max(1, int(img_h * scale))
            if scale != 1.0:
                img = img.resize((width, height), Image.Resampling.LANCZOS)
        elif img.size != (width, height):
            # Keep the requested window size; fit the image inside without stretching.
            scale = min(width / max(img_w, 1), height / max(img_h, 1))
            fitted_w = max(1, int(img_w * scale))
            fitted_h = max(1, int(img_h * scale))
            if (fitted_w, fitted_h) != img.size:
                img = img.resize((fitted_w, fitted_h), Image.Resampling.LANCZOS)

        pin = getattr(self, "_pin_assistant_screen_position", None)
        pinned = pin() if callable(pin) else pin_assistant_screen_position(self)
        popup = create_staged_toplevel(self.root)
        popup.title(title)
        apply_window_icon(popup)
        popup.configure(bg="black")
        try:
            # Slimmer caption; avoid transient() — it relocates overrideredirect parents.
            popup.wm_attributes("-toolwindow", True)
        except tk.TclError:
            pass

        tk_img = ImageTk.PhotoImage(img)
        label = Label(popup, image=tk_img, bd=0, highlightthickness=0, bg="black")
        label.image = tk_img
        label.pack(fill="both", expand=True)

        if click_regions:
            self._bind_image_click_regions(label, click_regions)

        if x is None or y is None:
            if random_position:
                fallback = None
                virtual = getattr(self, "_query_virtual_screen_rect", None)
                if callable(virtual):
                    try:
                        fallback = virtual()
                    except Exception:
                        fallback = None
                if fallback is None:
                    try:
                        fallback = (
                            int(self.root.winfo_vrootx()),
                            int(self.root.winfo_vrooty()),
                            int(self.root.winfo_vrootwidth()),
                            int(self.root.winfo_vrootheight()),
                        )
                    except tk.TclError:
                        fallback = (screen_x, screen_y, screen_w, screen_h)
                monitors = list_monitor_rects(fallback=fallback)
                x, y = random_fully_visible_origin(
                    width,
                    height,
                    monitors=monitors,
                    margin=16,
                )
            else:
                center = getattr(self, "_centered_origin_on_primary", None)
                if callable(center):
                    x, y = center(width, height)
                else:
                    x = screen_x + (screen_w - width) // 2
                    y = screen_y + (screen_h - height) // 2

        def _handle_close():
            if on_close is not None:
                on_close()
            try:
                popup.destroy()
            except tk.TclError:
                pass

        popup.protocol("WM_DELETE_WINDOW", _handle_close)
        # Detach Win32 owner so large ads cannot drag Kinito; brief restores
        # undo the create/reveal teleport without freezing him afterward.
        reveal_staged_toplevel(
            popup,
            geometry=f"{width}x{height}+{int(x)}+{int(y)}",
            noactivate=not modal,
        )
        schedule_assistant_position_restore(self, *pinned)
        if modal:
            popup.wait_window(popup)

    def show_image_window(self, image_path):
        """Show *image_path* in a modal window and freeze mouse until closed."""
        try:
            img = Image.open(image_path)
        except OSError:
            self.speak(dlg.pick_line(dlg.NO_SECRET_IMAGES_LINES))
            self.speak_random_question()
            return

        image_window = Toplevel(self.root)
        image_window.title("Image.png From: KinitoPET")
        apply_window_icon(image_window)
        image_window.geometry("800x600")

        tk_img = ImageTk.PhotoImage(img)
        label = Label(image_window, image=tk_img)
        label.image = tk_img
        label.pack(fill="both", expand="yes")

        vroot_x = self.root.winfo_vrootx()
        vroot_y = self.root.winfo_vrooty()
        vroot_w = self.root.winfo_vrootwidth()
        vroot_h = self.root.winfo_vrootheight()
        center = getattr(self, "_centered_origin_on_primary", None)
        if callable(center):
            x, y = center(800, 600)
        else:
            x = vroot_x + (vroot_w - 800) // 2
            y = vroot_y + (vroot_h - 600) // 2
        image_window.geometry(f"800x600+{x}+{y}")

        image_window.wait_window(image_window)
        self.unfreeze_mouse()

    def freeze_mouse(self):
        """Block mouse motion events on the assistant root (used during image reveal)."""
        self.root.bind("<Motion>", lambda event: "break")

    def unfreeze_mouse(self):
        """Restore normal mouse motion handling."""
        self.root.unbind("<Motion>")

    def set_reminder(self, duration):
        """Start a background timer for the given duration."""
        parsed = self._parse_reminder_duration(duration)
        if parsed is None:
            self.speak(dlg.pick_line(dlg.REMINDER_INVALID_LINES), 45, True)
            return

        self._start_reminder(parsed)
        self.speak(dlg.pick_line(dlg.REMINDER_SET_LINES))

    def adjust_reminder(self, duration):
        """Replace the running reminder with a new duration."""
        parsed = self._parse_reminder_duration(duration)
        if parsed is None:
            self.speak(dlg.pick_line(dlg.REMINDER_INVALID_LINES), 45, True)
            return

        self._start_reminder(parsed)
        self.speak(dlg.pick_line(dlg.REMINDER_ADJUSTED_LINES))

    def _fire_reminder(self):
        """Play the timer sound and speak the reminder-done line."""
        if not self._running:
            return
        self.play_sfx(timer_file_path)
        line = dlg.pick_line(dlg.REMINDER_DONE_LINES)
        if getattr(self, "_chat_mode", False):
            self._conversation.add_assistant(line)
            self.append_chat_message(prompts.CHAT_ASSISTANT_LABEL, line)
            self.queue_chat_notification(line)
            return
        self.speak(line)

    def print_current_datetime(self):
        """Speak the current local date and time together."""
        current_datetime = datetime.now()
        formatted_time = current_datetime.strftime("%H:%M")
        formatted_date = current_datetime.strftime("%A, %B %d").replace(" 0", " ")
        self.speak(
            dlg.pick_line(dlg.TIME_RESPONSES).format(
                time=formatted_time,
                date=formatted_date,
            )
        )
