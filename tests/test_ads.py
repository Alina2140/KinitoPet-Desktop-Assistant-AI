"""Tests for ad popup click regions and the ad link opener."""

import os
from unittest.mock import MagicMock, patch

from kinito.assets import ads_directory, kinito_pet_url, list_image_files
from kinito.features.ads import AD_CLICK_REGIONS, AD_STEAM_URL, AdsMixin


class AdsStub(AdsMixin):
    pass


def test_ad_click_regions_cover_every_ad_image():
    files = {os.path.basename(path).lower() for path in list_image_files(ads_directory)}
    assert files
    assert files <= set(AD_CLICK_REGIONS)


def test_ad_click_regions_are_normalized_fractions():
    for rects in AD_CLICK_REGIONS.values():
        for x0, y0, x1, y1 in rects:
            assert 0.0 <= x0 < x1 <= 1.0
            assert 0.0 <= y0 < y1 <= 1.0


def test_open_ad_link_rolls_between_steam_and_website():
    stub = AdsStub()
    with (
        patch("kinito.features.ads.random.random", return_value=0.4),
        patch("kinito.features.ads.webbrowser.open") as open_url,
    ):
        stub._open_ad_link()
    open_url.assert_called_once_with(AD_STEAM_URL)

    with (
        patch("kinito.features.ads.random.random", return_value=0.6),
        patch("kinito.features.ads.webbrowser.open") as open_url,
    ):
        stub._open_ad_link()
    open_url.assert_called_once_with(kinito_pet_url)


def test_present_ad_popup_passes_click_regions(tmp_path):
    stub = AdsStub()
    stub._running = True
    stub.speak = MagicMock()
    stub.root = MagicMock()
    stub.show_popup_image = MagicMock()
    stub.get_mood = MagicMock(return_value=None)
    stub.get_mood_intensity = MagicMock(return_value=0.0)
    image_path = os.path.join(ads_directory, "Pinkkinitoad.webp")

    with patch("kinito.features.ads.random.random", return_value=1.0):
        stub._present_ad_popup(image_path)

    stub.root.after.call_args[0][1]()
    regions = stub.show_popup_image.call_args.kwargs["click_regions"]
    assert len(regions) == len(AD_CLICK_REGIONS["pinkkinitoad.webp"])
    for x0, y0, x1, y1, callback in regions:
        assert 0.0 <= x0 < x1 <= 1.0 and 0.0 <= y0 < y1 <= 1.0
        assert callback == stub._open_ad_link
