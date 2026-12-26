"""Tests for the PWA manifest and icons."""

from __future__ import annotations

import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "frontend" / "public"
MANIFEST = PUBLIC / "manifest.json"
INDEX = ROOT / "frontend" / "index.html"


def _png_size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def test_manifest_fields() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert manifest["name"] == "YEDBot"
    assert manifest["short_name"] == "YEDBot"
    assert manifest["start_url"] == "/"
    assert manifest["display"] == "standalone"
    assert manifest["theme_color"] == "#0b2233"
    assert manifest["background_color"] == "#0b2233"


def test_manifest_icons_exist_with_right_size() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    icons = manifest["icons"]
    purposes = {(icon["sizes"], icon.get("purpose")) for icon in icons}
    assert ("192x192", "any") in purposes
    assert ("512x512", "any") in purposes
    assert ("512x512", "maskable") in purposes
    for icon in icons:
        assert icon["type"] == "image/png"
        path = PUBLIC / icon["src"].lstrip("/")
        assert path.is_file(), path
        width, height = _png_size(path)
        assert f"{width}x{height}" == icon["sizes"]


def test_apple_touch_icon_is_180() -> None:
    assert _png_size(PUBLIC / "icons" / "apple-touch-icon.png") == (180, 180)


def test_favicon_ico_has_16_32_48() -> None:
    data = (PUBLIC / "favicon.ico").read_bytes()
    assert data[:4] == b"\x00\x00\x01\x00"
    count = struct.unpack("<H", data[4:6])[0]
    sizes = {(data[6 + i * 16] or 256, data[7 + i * 16] or 256) for i in range(count)}
    assert {(16, 16), (32, 32), (48, 48)} <= sizes


def test_favicon_svg_uses_the_new_logo() -> None:
    svg = (PUBLIC / "favicon.svg").read_text(encoding="utf-8")
    for color in ("#0b2233", "#5cc7ff", "#f2a900"):
        assert color in svg


def test_index_links_manifest_and_theme() -> None:
    html = INDEX.read_text(encoding="utf-8")
    assert 'rel="manifest" href="/manifest.json"' in html
    assert 'name="theme-color"' in html
    assert 'rel="apple-touch-icon" sizes="180x180" href="/icons/apple-touch-icon.png"' in html
    assert (PUBLIC / "icons" / "apple-touch-icon.png").is_file()
