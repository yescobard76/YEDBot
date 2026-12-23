"""Contratos de futuros, ventanas forward y validación de sesiones vacías."""

from __future__ import annotations

from datetime import date

import pytest

from server.market.contracts import (
    ContractSpec,
    default_expiry,
    parse_contract,
    parse_expiry,
    roll_dates,
    select_active_contract,
)
from server.market.sessions import validate_sessions
from server.market.windows import (
    ForwardWindowError,
    guard_forward_day,
    guard_forward_window,
)


def test_parse_contract_accepts_symbol_root_and_infers_expiry() -> None:
    spec = parse_contract("mnqz26", "MNQ")
    assert spec.code == "MNQZ26"
    assert spec.root == "MNQ"
    assert spec.month == 12
    assert spec.year == 2026
    assert spec.month_code == "Z"
    assert spec.expiry == date(2026, 12, 18)

    bare = parse_contract("NQH27")
    assert bare.root == "NQ"
    assert bare.expiry == date(2027, 3, 19)


@pytest.mark.parametrize(
    ("code", "symbol", "message"),
    [
        ("", None, "contract vacío"),
        ("ESZ26", "MNQ", "no corresponde al símbolo"),
        ("MNQZ6", "MNQ", "inválido"),
        ("MNQAZ6", "MNQ", "inválido"),
        ("MNQZ2A", "MNQ", "mes F..Z"),
        ("MNQAZ26", "MNQ", "inválido"),
        ("ABCDEFZ26", None, "raíz no válida"),
        ("M1QZ26", None, "raíz no válida"),
    ],
)
def test_parse_contract_rejects_malformed_codes(code: str, symbol: str | None, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        parse_contract(code, symbol)


def test_parse_expiry_validates_iso_dates() -> None:
    assert parse_expiry("2026-12-18") == date(2026, 12, 18)
    with pytest.raises(ValueError, match="expiry vacío"):
        parse_expiry("  ")
    with pytest.raises(ValueError, match="expiry inválido"):
        parse_expiry("18/12/2026")


def test_default_expiry_moves_back_when_the_third_friday_is_a_holiday() -> None:
    assert default_expiry(2025, 4) == date(2025, 4, 17)
    assert default_expiry(2026, 12) == date(2026, 12, 18)
    with pytest.raises(ValueError, match="Mes de contrato inválido"):
        default_expiry(2026, 13)


def test_select_active_contract_uses_nearest_unexpired_and_breaks_ties_by_code() -> None:
    z26 = parse_contract("MNQZ26")
    h27 = parse_contract("MNQH27")
    assert select_active_contract([], date(2026, 12, 1)) is None
    assert select_active_contract([z26], date(2026, 12, 19)) is None
    assert select_active_contract([z26, h27], date(2026, 12, 18)) is z26
    assert select_active_contract([z26, h27], date(2026, 12, 21)) is h27

    same_expiry_a = ContractSpec("AAA", "AAA", 12, 2026, date(2026, 12, 18))
    same_expiry_b = ContractSpec("BBB", "BBB", 12, 2026, date(2026, 12, 18))
    assert select_active_contract([same_expiry_b, same_expiry_a], date(2026, 12, 1)) is same_expiry_a


def test_roll_dates_marks_the_first_session_with_a_new_active_contract() -> None:
    z26 = parse_contract("MNQZ26")
    h27 = parse_contract("MNQH27")
    sessions = [date(2026, 12, 17), date(2026, 12, 18), date(2026, 12, 21), date(2026, 12, 22)]
    assert roll_dates([z26, h27], sessions) == [date(2026, 12, 21)]
    assert roll_dates([z26, h27], [date(2026, 12, 21), date(2026, 12, 22)]) == []
    assert roll_dates([z26], [date(2026, 12, 18), date(2026, 12, 21)]) == [date(2026, 12, 21)]


def test_guard_forward_day_accepts_only_valid_forward_sessions() -> None:
    assert guard_forward_day("2026-12-01") == date(2026, 12, 1)
    assert guard_forward_day(date(2026, 12, 1)) == date(2026, 12, 1)


@pytest.mark.parametrize(
    ("value", "message"),
    [
        ("2026-13-40", "fecha inválida"),
        ("2026-07-15", "holdout sellado"),
        ("2025-06-03", "muestra prohibida W1-W6"),
        ("2024-06-03", "muestra prohibida EXTERNAL_2024"),
        ("2026-11-24", "muestra prohibida BURN_IN"),
        ("2026-11-20", "fuera de la ventana forward"),
        ("2029-12-03", "fuera de la ventana forward"),
        ("2026-12-05", "no es una sesión de trading"),
        ("2026-12-25", "no es una sesión de trading"),
    ],
)
def test_guard_forward_day_rejects_forbidden_dates(value: str, message: str) -> None:
    with pytest.raises(ForwardWindowError, match=message):
        guard_forward_day(value)


def test_guard_forward_window_validates_order_and_bounds() -> None:
    assert guard_forward_window("2026-12-01", "2026-12-04") == (
        date(2026, 12, 1),
        date(2026, 12, 4),
    )
    with pytest.raises(ForwardWindowError, match="no puede ser posterior"):
        guard_forward_window("2026-12-04", "2026-12-01")
    with pytest.raises(ForwardWindowError, match="fuera de la ventana forward"):
        guard_forward_day("2026-12-01", start=date(2026, 12, 2), end=date(2026, 12, 31))


def test_validate_sessions_reports_an_empty_dataset() -> None:
    report = validate_sessions([])
    assert report["ok"] is False
    assert report["sessions"] == []
    assert report["invalid_sessions"] == 0
    assert report["errors"] == ["No hay velas para validar sesiones"]
