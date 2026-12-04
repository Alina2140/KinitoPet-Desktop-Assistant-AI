"""Rare surprise ad popups from gameAssets/ads/."""

import os
import random
import threading
import time
import webbrowser

from content.ads_lines import pick_ad_surprise_line
from kinito.assets import ads_directory, kinito_pet_url, list_image_files

AD_STEAM_URL = "https://store.steampowered.com/app/2075070/KinitoPET/"

# Invisible click regions over the "Download now" / "Click here" artwork,
# as normalized image fractions (x0, y0, x1, y1), keyed by lowercase filename.
AD_CLICK_REGIONS: dict[str, tuple[tuple[float, float, float, float], ...]] = {
    "kinito_ad_(1).webp": ((0.08, 0.10, 0.92, 0.28),),
    "kinito_add_(2).webp": (
        (0.04, 0.74, 0.49, 0.99),
        (0.51, 0.74, 0.98, 0.99),
    ),
    "kinitolargead.webp": ((0.15, 0.43, 0.75, 0.68),),
    "pinkkinitoad.webp": (
        (0.10, 0.54, 0.45, 0.63),
        (0.10, 0.88, 0.58, 0.99),
    ),
    "pinkkinitoad2.webp": (
        (0.28, 0.12, 0.72, 0.18),
        (0.25, 0.39, 0.78, 0.45),
    ),
}


class AdsMixin:
    """Occasionally show a small ad window with feigned surprise."""

    AD_POPUP_CHANCE = 1 / 500
    AD_POPUP_COOLDOWN_SECONDS = 300
    AD_MIN_LONG_EDGE_PX = 340
    AD_COMMENT_CHANCE = 0.35

    def maybe_trigger_random_ad(self) -> bool:
        """Roll for a rare ad popup; schedule on the Tk main thread if it hits."""
        if not getattr(self, "_ads_enabled", True):
            return False
        if getattr(self, "_focus_mode", False):
            return False
        if getattr(self, "_is_game_active", lambda: False)():
            return False
        if self.paused or getattr(self, "_is_position_locked_by_user", lambda: self.is_dragging)() or self._camera_active or self._browser_active:
            return False
        last_at = getattr(self, "_last_ad_popup_at", 0.0)
        if last_at > 0 and time.monotonic() - last_at < self.AD_POPUP_COOLDOWN_SECONDS:
            return False
        ad_chance = self.AD_POPUP_CHANCE * getattr(
            self, "_activity_chance_mult", lambda _id: 1.0
        )("random_ad")
        if random.random() >= ad_chance:
            return False
        self._last_ad_popup_at = time.monotonic()
        self.root.after(0, self._show_random_ad_popup)
        return True

    def toggle_ads(self):
        """Enable or disable random ad popups."""
        from content import dialogue as dlg

        self._ads_enabled = not getattr(self, "_ads_enabled", True)
        if hasattr(self, "_persist_settings"):
            self._persist_settings()
        lines = dlg.ADS_ON_LINES if self._ads_enabled else dlg.ADS_OFF_LINES
        self.speak(dlg.pick_line(lines), skip_ai=True)

    def _show_random_ad_popup(self):
        """Open a small ad image window and optionally comment with mock surprise."""
        if not self._running:
            return
        images = list_image_files(ads_directory)
        if not images:
            return
        image_path = random.choice(images)
        threading.Thread(
            target=self._present_ad_popup,
            args=(image_path,),
            daemon=True,
        ).start()

    def _present_ad_popup(self, image_path):
        """Show the ad; sometimes speak a surprise line first."""
        if random.random() < self.AD_COMMENT_CHANCE:
            mood = self.get_mood() if hasattr(self, "get_mood") else None
            intensity = self.get_mood_intensity() if hasattr(self, "get_mood_intensity") else 0.0
            self.speak(pick_ad_surprise_line(mood, intensity))
            if not self._running:
                return
        click_regions = [
            (*rect, self._open_ad_link)
            for rect in AD_CLICK_REGIONS.get(
                os.path.basename(image_path).lower(), ()
            )
        ]
        self.root.after(
            0,
            lambda: self.show_popup_image(
                image_path,
                title="KinitoPET Ad",
                min_long_edge=self.AD_MIN_LONG_EDGE_PX,
                random_position=True,
                click_regions=click_regions,
            ),
        )

    def _open_ad_link(self) -> None:
        """50/50 chance: open the KinitoPET Steam page or the official website."""
        url = AD_STEAM_URL if random.random() < 0.5 else kinito_pet_url
        try:
            webbrowser.open(url)
        except webbrowser.Error:
            pass
