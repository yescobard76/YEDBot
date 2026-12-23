"""End-to-end test for the backup card in Configuración → Avanzado."""

from __future__ import annotations

import zipfile
from pathlib import Path

from support import Dashboard, clear_expected_http_errors, click_nav, set_mode, wait_heading


def test_backup_card_downloads_and_restores(dashboard: Dashboard, tmp_path: Path) -> None:
    dashboard.open()
    page = dashboard.page
    set_mode(page, "Avanzado")
    wait_heading(page, "Inicio")
    click_nav(page, "Configuración")
    wait_heading(page, "Configuración")
    dashboard.wait_idle()

    page.locator(".tab-row button", has_text="Avanzado").click()
    page.get_by_text("Copia de seguridad", exact=True).wait_for(state="visible", timeout=10000)
    dashboard.wait_idle()

    download_button = page.get_by_role("button", name="Descargar copia", exact=True)
    assert download_button.is_visible()
    with page.expect_download() as download_info:
        download_button.click()
    download = download_info.value
    assert download.suggested_filename.startswith("yedbot-backup-")
    assert download.suggested_filename.endswith(".zip")
    zip_path = tmp_path / download.suggested_filename
    download.save_as(str(zip_path))

    with zipfile.ZipFile(zip_path) as archive:
        names = archive.namelist()
    assert "config.json" in names
    assert "manifest.json" in names

    page.get_by_text(f"Copia descargada: {download.suggested_filename}.").wait_for(
        state="visible", timeout=5000
    )

    page.locator('input[type="file"]').set_input_files(str(zip_path))
    page.get_by_text("Restaurar copia de seguridad", exact=True).wait_for(
        state="visible", timeout=5000
    )
    assert page.get_by_text("config.json.bak-<fecha>", exact=False).is_visible()

    with page.expect_response(
        lambda res: "/api/backup/restore" in res.url and res.status == 200
    ):
        page.get_by_role("button", name="Sí, restaurar", exact=True).click()
    page.get_by_text("Copia restaurada: config.json.", exact=False).wait_for(
        state="visible", timeout=5000
    )
    dashboard.wait_idle()
    dashboard.assert_clean("copia de seguridad")


def test_backup_restore_rejects_invalid_file(dashboard: Dashboard, tmp_path: Path) -> None:
    dashboard.open()
    page = dashboard.page
    set_mode(page, "Avanzado")
    wait_heading(page, "Inicio")
    click_nav(page, "Configuración")
    wait_heading(page, "Configuración")
    dashboard.wait_idle()

    page.locator(".tab-row button", has_text="Avanzado").click()
    page.get_by_text("Copia de seguridad", exact=True).wait_for(state="visible", timeout=10000)
    dashboard.wait_idle()
    card = page.locator("section.card").filter(
        has=page.locator(".card-title", has_text="Copia de seguridad")
    )

    invalid = tmp_path / "no-es-copia.zip"
    invalid.write_text("esto no es un zip", encoding="utf-8")
    page.locator('input[type="file"]').set_input_files(str(invalid))
    page.get_by_text("Restaurar copia de seguridad", exact=True).wait_for(
        state="visible", timeout=5000
    )
    with page.expect_response(lambda res: "/api/backup/restore" in res.url) as response_info:
        page.get_by_role("button", name="Sí, restaurar", exact=True).click()
    assert response_info.value.status == 400

    alert = card.locator('.banner.danger[role="alert"]')
    alert.wait_for(state="visible", timeout=5000)
    assert "El archivo no es un ZIP válido." in alert.inner_text()
    assert page.get_by_text("Copia restaurada", exact=False).count() == 0
    clear_expected_http_errors(dashboard, "/api/backup/restore")
    dashboard.wait_idle()
    dashboard.assert_clean("copia inválida")
