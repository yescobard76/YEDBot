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
    assert manifest["name"]
    assert manifest["short_name"]
    assert manifest["start_url"] == "/"
    assert manifest["display"] == "standalone"
    assert manifest["theme_color"]
    assert manifest["background_color"]


def test_manifest_icons_exist_with_right_size() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    icons = manifest["icons"]
    sizes = {icon["sizes"] for icon in icons}
    assert "192x192" in sizes
    assert "512x512" in sizes
    assert any(icon.get("purpose") == "maskable" for icon in icons)
    for icon in icons:
        assert icon["type"] == "image/png"
        path = PUBLIC / icon["src"].lstrip("/")
        assert path.is_file(), path
        width, height = _png_size(path)
        assert f"{width}x{height}" == icon["sizes"]


def test_index_links_manifest_and_theme() -> None:
    html = INDEX.read_text(encoding="utf-8")
    assert 'rel="manifest" href="/manifest.json"' in html
    assert 'name="theme-color"' in html
    assert 'rel="apple-touch-icon"' in html
    assert (PUBLIC / "icons" / "apple-touch-icon.png").is_file()
