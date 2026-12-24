"""QA contra una segunda fuente para el pipeline determinista de Databento.

La muestra se fija una sola vez con la regla de la especificación (sección 9.2)
y se archiva con su hash. Si no hay segunda fuente, el informe queda en
``PENDING``: un ``PENDING`` no es un ``PASS`` y el dataset no se acepta para el
backtest confirmatorio.
"""

from __future__ import annotations

import csv
import hashlib
import itertools
import math
import re
import statistics
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any, Iterable, Sequence

from ..timeutil import hm_to_minutes, timestamp_for
from .csv_data import parse_timestamp
from .databento_common import (
    PRICE_SCALE,
    ROOTS,
    SESSION_START_MINUTE,
    PipelineError,
    canonical_json_bytes,
    format_et_timestamp,
    ns_to_date_et,
    ns_to_et_minute,
    parse_price_int,
    parse_volume_int,
    sha256_bytes,
)
from .sessions import early_close_time

QA_SCHEMA = "databento-qa-v1"
QA_SEED = 20250102
DEFAULT_TICK = Decimal("0.25")
MAX_DISCREPANCIES = 100
_SECRET_RE = re.compile(r"db-[A-Za-z0-9]{20,}")


@dataclass(frozen=True, slots=True)
class QaBar:
    """Barra normalizada para comparar dos fuentes."""

    ts_ns: int
    session_date: date
    minute: int
    symbol: str
    open: int
    high: int
    low: int
    close: int
    volume: int
    contract: str
    expiry: date


def _ceil_tenth(count: int) -> int:
    return (count + 9) // 10


def select_qa_sample(
    sessions: Sequence[date],
    roll_sessions: Sequence[date] = (),
    early_closes: Sequence[date] = (),
    *,
    seed: int = QA_SEED,
) -> dict[str, Any]:
    """Muestra determinista de la sección 9.2, sin duplicados y con hash."""
    ordered = sorted(set(sessions))
    if not ordered:
        raise PipelineError("No hay sesiones para construir la muestra QA")
    selected: set[date] = set()
    selected.update(roll_sessions)
    selected.update(early_closes)
    selected.add(ordered[0])
    selected.add(ordered[-1])
    months: dict[tuple[int, int], date] = {}
    for day in ordered:
        months.setdefault((day.year, day.month), day)
    selected.update(months.values())
    remaining = [day for day in ordered if day not in selected]
    ranked = sorted(
        remaining,
        key=lambda day: hashlib.sha256(
            f"databento-qa-v1|{seed}|{day.isoformat()}".encode()
        ).hexdigest(),
    )
    selected.update(ranked[: _ceil_tenth(len(remaining))])
    final = sorted(selected)
    payload = {"seed": seed, "sessions": [day.isoformat() for day in final]}
    return {
        "seed": seed,
        "count": len(final),
        "sessions": payload["sessions"],
        "sha256": sha256_bytes(canonical_json_bytes(payload)),
        "selection_rule": (
            "rolls + cierres anticipados + primera/última + una por mes + "
            "ceil(10% restantes) por SHA256('databento-qa-v1|<seed>|<fecha>')"
        ),
    }


def normalize_secondary_csv(
    path: Path,
    *,
    timestamp_mode: str = "start",
) -> list[QaBar]:
    """Lee una fuente secundaria ya normalizada al esquema del CSV del proyecto.

    ``timestamp_mode="close"`` desplaza un minuto al inicio de la barra y queda
    documentado en el informe de QA.
    """
    if timestamp_mode not in {"start", "close"}:
        raise PipelineError(f"timestamp_mode inválido: {timestamp_mode!r}")
    if not path.exists():
        raise PipelineError(f"No existe la fuente secundaria: {path}")
    rows: list[QaBar] = []
    seen: set[tuple[date, str, int]] = set()
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise PipelineError("La fuente secundaria no tiene cabecera")
        fields = {name.strip().lower(): name for name in reader.fieldnames}
        required = {
            "timestamp",
            "symbol",
            "open",
            "high",
            "low",
            "close",
            "volume",
            "contract",
            "expiry",
        }
        missing = sorted(required - set(fields))
        if missing:
            raise PipelineError(
                "La fuente secundaria no tiene las columnas requeridas: "
                + ", ".join(missing)
            )
        for line, raw in enumerate(reader, start=2):
            if not raw:
                continue
            try:
                symbol = str(raw[fields["symbol"]] or "").strip().upper()
                if symbol not in ROOTS:
                    raise PipelineError(f"Línea {line}: símbolo desconocido {symbol!r}")
                ts = parse_timestamp(str(raw[fields["timestamp"]] or ""), line)
                if timestamp_mode == "close":
                    ts -= 60
                ts_ns = ts * 1_000_000_000
                session_date = ns_to_date_et(ts_ns)
                minute = ns_to_et_minute(ts_ns)
                open_ = parse_price_int(raw[fields["open"]], f"línea {line} open")
                high = parse_price_int(raw[fields["high"]], f"línea {line} high")
                low = parse_price_int(raw[fields["low"]], f"línea {line} low")
                close = parse_price_int(raw[fields["close"]], f"línea {line} close")
                volume = parse_volume_int(raw[fields["volume"]], f"línea {line} volume")
                contract = str(raw[fields["contract"]] or "").strip().upper()
                expiry = date.fromisoformat(str(raw[fields["expiry"]] or "").strip())
            except (ValueError, KeyError) as exc:
                raise PipelineError(f"Fuente secundaria inválida en línea {line}: {exc}") from None
            if not contract:
                raise PipelineError(f"Línea {line}: contract vacío")
            if min(open_, high, low, close) <= 0:
                raise PipelineError(f"Línea {line}: precios no positivos")
            if high < max(open_, close) or low > min(open_, close):
                raise PipelineError(f"Línea {line}: OHLC incoherente")
            if volume < 0:
                raise PipelineError(f"Línea {line}: volumen negativo")
            key = (session_date, symbol, minute)
            if key in seen:
                raise PipelineError(
                    f"Línea {line}: duplicado para {symbol} en "
                    f"{session_date.isoformat()} {minute // 60:02d}:{minute % 60:02d}"
                )
            seen.add(key)
            rows.append(
                QaBar(
                    ts_ns=ts_ns,
                    session_date=session_date,
                    minute=minute,
                    symbol=symbol,
                    open=open_,
                    high=high,
                    low=low,
                    close=close,
                    volume=volume,
                    contract=contract,
                    expiry=expiry,
                )
            )
    rows.sort(key=lambda bar: (bar.ts_ns, ROOTS.index(bar.symbol)))
    return rows


def _expected_minutes(day: date) -> list[int]:
    close = hm_to_minutes(early_close_time(day) or "16:00")
    return list(range(SESSION_START_MINUTE, close))


def _minute_text(minute: int) -> str:
    return f"{minute // 60:02d}:{minute % 60:02d}"


def _tick_for(contract: str, tick_by_contract: dict[str, Decimal] | None) -> Decimal:
    if tick_by_contract and contract in tick_by_contract:
        return tick_by_contract[contract]
    return DEFAULT_TICK


def _price_ticks(primary: int, secondary: int, tick: Decimal) -> Decimal:
    return Decimal(primary - secondary) / (tick * Decimal(PRICE_SCALE))


def _nearest_rank(values: Sequence[Decimal], percentile: float) -> Decimal:
    if not values:
        return Decimal(0)
    ordered = sorted(values)
    index = max(0, math.ceil(percentile * len(ordered)) - 1)
    return ordered[index]


def _relative_error(primary: int, secondary: int) -> Decimal:
    if primary == 0:
        return Decimal(0) if secondary == 0 else Decimal(1)
    return abs(Decimal(primary - secondary)) / Decimal(primary)


def _add_discrepancy(
    items: list[dict[str, Any]],
    *,
    classification: str,
    timestamp: str | None,
    symbol: str | None,
    contract: str | None,
    primary: Any,
    secondary: Any,
    detail: str,
) -> None:
    if len(items) >= MAX_DISCREPANCIES:
        return
    items.append(
        {
            "classification": classification,
            "timestamp": timestamp,
            "symbol": symbol,
            "contract": contract,
            "primary": primary,
            "secondary": secondary,
            "detail": detail,
        }
    )


def _finalize_report(report: dict[str, Any]) -> dict[str, Any]:
    content_view = {key: value for key, value in report.items() if key != "hashes"}
    content_sha = sha256_bytes(canonical_json_bytes(content_view))
    report["hashes"] = {"content_sha256": content_sha}
    manifest_view = {key: value for key, value in report.items() if key != "hashes"}
    manifest_view["hashes"] = {"content_sha256": content_sha}
    report["hashes"]["manifest_sha256"] = sha256_bytes(canonical_json_bytes(manifest_view))
    return report


def build_qa_pending_report(
    *,
    primary_bars_path: str,
    primary_bars_sha256: str,
    primary_fills_path: str,
    primary_fills_sha256: str,
    sample: dict[str, Any],
    snapshot_id: str,
    reason: str | None = None,
) -> dict[str, Any]:
    """Informe PENDING cuando no hay segunda fuente disponible."""
    justification = reason or (
        "No hay segunda fuente independiente disponible; el dataset no se acepta "
        "para el backtest confirmatorio hasta que qa.status=PASS."
    )
    report: dict[str, Any] = {
        "schema_version": QA_SCHEMA,
        "status": "PENDING",
        "snapshot_id": snapshot_id,
        "primary": {
            "bars_path": primary_bars_path,
            "bars_sha256": primary_bars_sha256,
            "fills_path": primary_fills_path,
            "fills_sha256": primary_fills_sha256,
        },
        "secondary": None,
        "sample": sample,
        "counts": {
            "sessions": len(sample.get("sessions") or []),
            "bars_compared": 0,
            "by_session": {},
            "by_root": {},
            "by_contract": {},
        },
        "metrics": {f"QA{index}": None for index in range(1, 10)},
        "discrepancies": [],
        "decision": "PENDING",
        "justification": justification,
    }
    return _finalize_report(report)


def evaluate_qa(
    *,
    primary_rows: Sequence[QaBar],
    primary_fills: Sequence[dict[str, Any]],
    secondary_rows: Sequence[QaBar],
    sample: dict[str, Any],
    roll_sessions: Sequence[date],
    early_closes: Sequence[date],
    primary_meta: dict[str, Any],
    secondary_meta: dict[str, Any],
    tick_by_contract: dict[str, Decimal] | None = None,
) -> dict[str, Any]:
    """Compara la fuente primaria contra la secundaria con las puertas QA1-QA9."""
    sample_sessions = [date.fromisoformat(item) for item in sample["sessions"]]
    sample_set = set(sample_sessions)
    primary_by_key = {
        (bar.session_date, bar.symbol, bar.minute): bar
        for bar in primary_rows
        if bar.session_date in sample_set
    }
    secondary_by_key = {
        (bar.session_date, bar.symbol, bar.minute): bar
        for bar in secondary_rows
        if bar.session_date in sample_set
    }
    secondary_filled = dict(secondary_by_key)
    secondary_missing_keys: set[tuple[date, str, int]] = set()
    secondary_unfillable: list[dict[str, Any]] = []
    for day in sample_sessions:
        expected_minutes = _expected_minutes(day)
        for symbol in ROOTS:
            observed = {
                minute: bar
                for (session, sym, minute), bar in secondary_by_key.items()
                if session == day and sym == symbol
            }
            missing = [minute for minute in expected_minutes if minute not in observed]
            runs: list[list[int]] = []
            for minute in missing:
                if runs and minute == runs[-1][-1] + 1:
                    runs[-1].append(minute)
                else:
                    runs.append([minute])
            for run in runs:
                if len(run) > 1 or run[0] == SESSION_START_MINUTE:
                    secondary_unfillable.append(
                        {
                            "session": day.isoformat(),
                            "symbol": symbol,
                            "minutes": [_minute_text(item) for item in run],
                        }
                    )
                    for minute in run:
                        secondary_missing_keys.add((day, symbol, minute))
                    continue
                for minute in run:
                    previous = observed.get(minute - 1)
                    if previous is None:
                        secondary_unfillable.append(
                            {
                                "session": day.isoformat(),
                                "symbol": symbol,
                                "minutes": [_minute_text(minute)],
                            }
                        )
                        secondary_missing_keys.add((day, symbol, minute))
                        continue
                    ts_ns = timestamp_for(day, _minute_text(minute)) * 1_000_000_000
                    secondary_filled[(day, symbol, minute)] = QaBar(
                        ts_ns=ts_ns,
                        session_date=day,
                        minute=minute,
                        symbol=symbol,
                        open=previous.close,
                        high=previous.close,
                        low=previous.close,
                        close=previous.close,
                        volume=0,
                        contract=previous.contract,
                        expiry=previous.expiry,
                    )
                    secondary_missing_keys.add((day, symbol, minute))
    discrepancies: list[dict[str, Any]] = []
    metrics: dict[str, Any] = {}

    # QA1: cobertura de sesiones y minutos.
    qa1_sessions: dict[str, Any] = {}
    qa1_ok = not secondary_unfillable
    for day in sample_sessions:
        expected_set = set(_expected_minutes(day))
        for symbol in ROOTS:
            p_minutes = {
                minute
                for (session, sym, minute) in primary_by_key
                if session == day and sym == symbol
            }
            s_raw_minutes = {
                minute
                for (session, sym, minute) in secondary_by_key
                if session == day and sym == symbol
            }
            s_minutes = {
                minute
                for (session, sym, minute) in secondary_filled
                if session == day and sym == symbol
            }
            missing_p = sorted(expected_set - p_minutes)
            extra_p = sorted(p_minutes - expected_set)
            missing_s = sorted(expected_set - s_minutes)
            extra_s = sorted(s_minutes - expected_set)
            ok = not (missing_p or extra_p or missing_s or extra_s)
            qa1_ok = qa1_ok and ok
            qa1_sessions[f"{day.isoformat()}|{symbol}"] = {
                "expected": len(expected_set),
                "primary": len(p_minutes),
                "secondary": len(s_minutes),
                "secondary_raw": len(s_raw_minutes),
                "secondary_filled": len(s_minutes) - len(s_raw_minutes),
                "missing_primary": len(missing_p),
                "extra_primary": len(extra_p),
                "missing_secondary": len(missing_s),
                "extra_secondary": len(extra_s),
                "ok": ok,
            }
            for minute in missing_p[:5]:
                _add_discrepancy(
                    discrepancies,
                    classification="QA1",
                    timestamp=f"{day.isoformat()} {_minute_text(minute)}",
                    symbol=symbol,
                    contract=None,
                    primary=None,
                    secondary="present",
                    detail="minuto faltante en la fuente primaria",
                )
            for minute in missing_s[:5]:
                _add_discrepancy(
                    discrepancies,
                    classification="QA1",
                    timestamp=f"{day.isoformat()} {_minute_text(minute)}",
                    symbol=symbol,
                    contract=None,
                    primary="present",
                    secondary=None,
                    detail="minuto faltante en la fuente secundaria",
                )
            for minute in extra_p[:5]:
                _add_discrepancy(
                    discrepancies,
                    classification="QA1",
                    timestamp=f"{day.isoformat()} {_minute_text(minute)}",
                    symbol=symbol,
                    contract=None,
                    primary="extra",
                    secondary=None,
                    detail="minuto extra en la fuente primaria",
                )
            for minute in extra_s[:5]:
                _add_discrepancy(
                    discrepancies,
                    classification="QA1",
                    timestamp=f"{day.isoformat()} {_minute_text(minute)}",
                    symbol=symbol,
                    contract=None,
                    primary=None,
                    secondary="extra",
                    detail="minuto extra en la fuente secundaria",
                )
    metrics["QA1"] = {
        "ok": qa1_ok,
        "sessions": len(sample_sessions),
        "session_roots": len(qa1_sessions),
        "unfillable_secondary": secondary_unfillable,
        "detail": qa1_sessions,
    }

    # QA2: contrato activo, expiry y rolls.
    qa2_mismatches = 0
    for key in sorted(set(primary_by_key) & set(secondary_filled)):
        p_bar = primary_by_key[key]
        s_bar = secondary_filled[key]
        if p_bar.contract != s_bar.contract or p_bar.expiry != s_bar.expiry:
            qa2_mismatches += 1
            _add_discrepancy(
                discrepancies,
                classification="QA2",
                timestamp=format_et_timestamp(p_bar.ts_ns),
                symbol=p_bar.symbol,
                contract=p_bar.contract,
                primary={"contract": p_bar.contract, "expiry": p_bar.expiry.isoformat()},
                secondary={"contract": s_bar.contract, "expiry": s_bar.expiry.isoformat()},
                detail="contrato o expiry distinto",
            )
    qa2_ok = qa2_mismatches == 0 and bool(primary_by_key) and bool(secondary_filled)
    metrics["QA2"] = {
        "ok": qa2_ok,
        "compared": len(set(primary_by_key) & set(secondary_filled)),
        "mismatches": qa2_mismatches,
    }

    # QA3: timestamps idénticos.
    qa3_mismatches = 0
    for day in sample_sessions:
        for symbol in ROOTS:
            p_stamps = {
                bar.ts_ns
                for bar in primary_by_key.values()
                if bar.session_date == day and bar.symbol == symbol
            }
            s_stamps = {
                bar.ts_ns
                for bar in secondary_filled.values()
                if bar.session_date == day and bar.symbol == symbol
            }
            if p_stamps != s_stamps:
                qa3_mismatches += 1
                _add_discrepancy(
                    discrepancies,
                    classification="QA3",
                    timestamp=day.isoformat(),
                    symbol=symbol,
                    contract=None,
                    primary=len(p_stamps),
                    secondary=len(s_stamps),
                    detail="instantes distintos entre fuentes",
                )
    qa3_ok = qa3_mismatches == 0 and bool(primary_by_key) and bool(secondary_filled)
    metrics["QA3"] = {"ok": qa3_ok, "mismatched_session_roots": qa3_mismatches}

    # QA4: precios OHLC en ticks.
    common_keys = sorted(set(primary_by_key) & set(secondary_filled))
    field_diffs: dict[str, list[Decimal]] = {
        "open": [],
        "close": [],
        "high": [],
        "low": [],
    }
    for key in common_keys:
        p_bar = primary_by_key[key]
        s_bar = secondary_filled[key]
        tick = _tick_for(p_bar.contract, tick_by_contract)
        for field in field_diffs:
            diff = _price_ticks(getattr(p_bar, field), getattr(s_bar, field), tick)
            field_diffs[field].append(diff)
            limit = Decimal(1) if field in {"open", "close"} else Decimal(2)
            if abs(diff) > limit:
                _add_discrepancy(
                    discrepancies,
                    classification="QA4",
                    timestamp=format_et_timestamp(p_bar.ts_ns),
                    symbol=p_bar.symbol,
                    contract=p_bar.contract,
                    primary=getattr(p_bar, field),
                    secondary=getattr(s_bar, field),
                    detail=f"{field} difiere {diff} ticks (tick={tick})",
                )
    qa4_ok = bool(common_keys)
    qa4_detail: dict[str, Any] = {}
    for field, diffs in field_diffs.items():
        abs_diffs = [abs(value) for value in diffs]
        count = len(abs_diffs)
        if count == 0:
            qa4_ok = False
            qa4_detail[field] = {"count": 0}
            continue
        within_1 = sum(1 for value in abs_diffs if value <= 1) / count
        within_2 = sum(1 for value in abs_diffs if value <= 2) / count
        max_abs = max(abs_diffs)
        mean_signed = sum(diffs, Decimal(0)) / Decimal(count)
        p999 = _nearest_rank(abs_diffs, 0.999)
        field_ok = (
            within_1 >= 0.999
            and max_abs <= 2
            and abs(mean_signed) <= Decimal("0.25")
            if field in {"open", "close"}
            else within_2 >= 0.999
            and max_abs <= 3
            and abs(mean_signed) <= Decimal("0.25")
        )
        qa4_ok = qa4_ok and field_ok
        qa4_detail[field] = {
            "count": count,
            "within_1_tick": round(within_1, 6),
            "within_2_ticks": round(within_2, 6),
            "max_abs_ticks": str(max_abs),
            "p99_9_ticks": str(p999),
            "mean_signed_ticks": str(mean_signed),
            "ok": field_ok,
        }
    metrics["QA4"] = {"ok": qa4_ok, "fields": qa4_detail}

    # QA5: volumen.
    qa5_ok = bool(common_keys)
    session_volume: dict[str, Any] = {}
    for day in sample_sessions:
        for symbol in ROOTS:
            p_total = sum(
                bar.volume
                for bar in primary_by_key.values()
                if bar.session_date == day and bar.symbol == symbol
            )
            s_total = sum(
                bar.volume
                for bar in secondary_filled.values()
                if bar.session_date == day and bar.symbol == symbol
            )
            rel = _relative_error(p_total, s_total)
            ok = rel <= Decimal("0.02")
            qa5_ok = qa5_ok and ok
            session_volume[f"{day.isoformat()}|{symbol}"] = {
                "primary": p_total,
                "secondary": s_total,
                "relative_error": str(rel),
                "ok": ok,
            }
            if not ok:
                _add_discrepancy(
                    discrepancies,
                    classification="QA5",
                    timestamp=day.isoformat(),
                    symbol=symbol,
                    contract=None,
                    primary=p_total,
                    secondary=s_total,
                    detail=f"volumen total difiere {rel:.4%}",
                )
    bar_errors: list[Decimal] = []
    for key in common_keys:
        p_bar = primary_by_key[key]
        s_bar = secondary_filled[key]
        rel = _relative_error(p_bar.volume, s_bar.volume)
        bar_errors.append(rel)
        if rel > Decimal("0.05"):
            _add_discrepancy(
                discrepancies,
                classification="QA5",
                timestamp=format_et_timestamp(p_bar.ts_ns),
                symbol=p_bar.symbol,
                contract=p_bar.contract,
                primary=p_bar.volume,
                secondary=s_bar.volume,
                detail=f"volumen por barra difiere {rel:.4%}",
            )
    median_error = statistics.median(bar_errors) if bar_errors else Decimal(1)
    qa5_ok = qa5_ok and median_error <= Decimal("0.05")
    metrics["QA5"] = {
        "ok": qa5_ok,
        "median_relative_error": str(median_error),
        "session_volume": session_volume,
    }

    # QA6: rellenos.
    primary_fill_keys = {
        (date.fromisoformat(str(item["session_date"])), str(item["symbol"]), int(item["minute"]))
        for item in primary_fills
        if date.fromisoformat(str(item["session_date"])) in sample_set
    }
    consecutive = 0
    by_session_root: dict[tuple[date, str], list[int]] = {}
    for day, symbol, minute in primary_fill_keys:
        by_session_root.setdefault((day, symbol), []).append(minute)
    for minutes in by_session_root.values():
        ordered_minutes = sorted(minutes)
        for first, second in itertools.pairwise(ordered_minutes):
            if second == first + 1:
                consecutive += 1
    qa6_ok = primary_fill_keys == secondary_missing_keys and consecutive == 0
    for day, symbol, minute in sorted(primary_fill_keys - secondary_missing_keys):
        _add_discrepancy(
            discrepancies,
            classification="QA6",
            timestamp=f"{day.isoformat()} {_minute_text(minute)}",
            symbol=symbol,
            contract=None,
            primary="filled",
            secondary="present",
            detail="relleno primario que la secundaria no marca como ausente",
        )
    for day, symbol, minute in sorted(secondary_missing_keys - primary_fill_keys):
        _add_discrepancy(
            discrepancies,
            classification="QA6",
            timestamp=f"{day.isoformat()} {_minute_text(minute)}",
            symbol=symbol,
            contract=None,
            primary="present",
            secondary="missing",
            detail="minuto ausente en la secundaria sin relleno primario",
        )
    metrics["QA6"] = {
        "ok": qa6_ok,
        "primary_fills": len(primary_fill_keys),
        "secondary_missing": len(secondary_missing_keys),
        "consecutive_fills": consecutive,
    }

    # QA7: agregados de sesión.
    qa7_ok = bool(common_keys)
    aggregates: dict[str, Any] = {}
    for day in sample_sessions:
        for symbol in ROOTS:
            p_bars = sorted(
                (
                    bar
                    for bar in primary_by_key.values()
                    if bar.session_date == day and bar.symbol == symbol
                ),
                key=lambda bar: bar.minute,
            )
            s_bars = sorted(
                (
                    bar
                    for bar in secondary_filled.values()
                    if bar.session_date == day and bar.symbol == symbol
                ),
                key=lambda bar: bar.minute,
            )
            if not p_bars or not s_bars:
                qa7_ok = False
                aggregates[f"{day.isoformat()}|{symbol}"] = {"ok": False, "detail": "sin barras"}
                continue
            tick = _tick_for(p_bars[-1].contract, tick_by_contract)
            close_diff = abs(_price_ticks(p_bars[-1].close, s_bars[-1].close, tick))
            high_diff = abs(
                _price_ticks(
                    max(bar.high for bar in p_bars), max(bar.high for bar in s_bars), tick
                )
            )
            low_diff = abs(
                _price_ticks(
                    min(bar.low for bar in p_bars), min(bar.low for bar in s_bars), tick
                )
            )
            p_volume = sum(bar.volume for bar in p_bars)
            s_volume = sum(bar.volume for bar in s_bars)
            volume_rel = _relative_error(p_volume, s_volume)
            ok = (
                close_diff <= 1
                and high_diff <= 2
                and low_diff <= 2
                and volume_rel <= Decimal("0.02")
            )
            qa7_ok = qa7_ok and ok
            aggregates[f"{day.isoformat()}|{symbol}"] = {
                "close_diff_ticks": str(close_diff),
                "high_diff_ticks": str(high_diff),
                "low_diff_ticks": str(low_diff),
                "volume_relative_error": str(volume_rel),
                "ok": ok,
            }
            if not ok:
                _add_discrepancy(
                    discrepancies,
                    classification="QA7",
                    timestamp=day.isoformat(),
                    symbol=symbol,
                    contract=p_bars[-1].contract,
                    primary={"close": p_bars[-1].close, "volume": p_volume},
                    secondary={"close": s_bars[-1].close, "volume": s_volume},
                    detail="agregado de sesión fuera de tolerancia",
                )
    metrics["QA7"] = {"ok": qa7_ok, "sessions": aggregates}

    # QA8: sesiones de roll y cierre anticipado presentes con ventana correcta.
    qa8_ok = True
    special = sorted(set(roll_sessions) | set(early_closes))
    qa8_detail: dict[str, Any] = {}
    for day in special:
        if day not in sample_set:
            continue
        expected_count = len(_expected_minutes(day))
        for symbol in ROOTS:
            p_count = sum(
                1
                for bar in primary_by_key.values()
                if bar.session_date == day and bar.symbol == symbol
            )
            s_count = sum(
                1
                for bar in secondary_filled.values()
                if bar.session_date == day and bar.symbol == symbol
            )
            ok = p_count == expected_count and s_count == expected_count
            qa8_ok = qa8_ok and ok
            qa8_detail[f"{day.isoformat()}|{symbol}"] = {
                "expected": expected_count,
                "primary": p_count,
                "secondary": s_count,
                "ok": ok,
            }
            if not ok:
                _add_discrepancy(
                    discrepancies,
                    classification="QA8",
                    timestamp=day.isoformat(),
                    symbol=symbol,
                    contract=None,
                    primary=p_count,
                    secondary=s_count,
                    detail="sesión especial con ventana incorrecta",
                )
    metrics["QA8"] = {"ok": qa8_ok, "sessions": qa8_detail}

    # QA9: procedencia de la QA.
    required_meta = ("source", "version", "raw_sha256", "downloaded_at_utc", "path")
    missing_meta = [
        key
        for key in required_meta
        if not str(secondary_meta.get(key) or "").strip()
    ]
    raw_sha = str(secondary_meta.get("raw_sha256") or "")
    sha_ok = bool(re.fullmatch(r"[0-9a-f]{64}", raw_sha))
    secret_hit = any(
        _SECRET_RE.search(str(value))
        for value in secondary_meta.values()
        if isinstance(value, str)
    )
    sample_ok = bool(sample.get("sha256")) and bool(sample.get("sessions"))
    qa9_ok = not missing_meta and sha_ok and not secret_hit and sample_ok
    metrics["QA9"] = {
        "ok": qa9_ok,
        "missing_fields": missing_meta,
        "raw_sha256_valid": sha_ok,
        "secret_detected": secret_hit,
        "sample_archived": sample_ok,
    }

    all_ok = all(bool(metrics[f"QA{index}"]["ok"]) for index in range(1, 10))
    status = "PASS" if all_ok else "FAIL"
    failed = [f"QA{index}" for index in range(1, 10) if not metrics[f"QA{index}"]["ok"]]
    by_session: dict[str, int] = {}
    by_root: dict[str, int] = {}
    by_contract: dict[str, int] = {}
    for key in common_keys:
        bar = primary_by_key[key]
        by_session[bar.session_date.isoformat()] = by_session.get(bar.session_date.isoformat(), 0) + 1
        by_root[bar.symbol] = by_root.get(bar.symbol, 0) + 1
        by_contract[bar.contract] = by_contract.get(bar.contract, 0) + 1
    report: dict[str, Any] = {
        "schema_version": QA_SCHEMA,
        "status": status,
        "primary": primary_meta,
        "secondary": secondary_meta,
        "sample": sample,
        "counts": {
            "sessions": len(sample_sessions),
            "bars_compared": len(common_keys),
            "by_session": by_session,
            "by_root": by_root,
            "by_contract": by_contract,
        },
        "metrics": metrics,
        "discrepancies": discrepancies,
        "decision": status,
        "justification": (
            "Todas las puertas QA1-QA9 pasan."
            if all_ok
            else "Puertas QA fallidas: " + ", ".join(failed)
        ),
    }
    return _finalize_report(report)


def qa_primary_meta(
    *,
    bars_path: str,
    bars_sha256: str,
    fills_path: str,
    fills_sha256: str,
) -> dict[str, Any]:
    return {
        "bars_path": bars_path,
        "bars_sha256": bars_sha256,
        "fills_path": fills_path,
        "fills_sha256": fills_sha256,
    }


def build_qa_secondary_meta(
    *,
    source: str,
    version: str,
    raw_sha256: str,
    downloaded_at_utc: str,
    path: str,
    timestamp_mode: str = "start",
) -> dict[str, Any]:
    return {
        "source": source,
        "version": version,
        "raw_sha256": raw_sha256,
        "downloaded_at_utc": downloaded_at_utc,
        "path": path,
        "timestamp_mode": timestamp_mode,
    }


def fill_keys_from_rows(fills: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Normaliza filas de relleno para la QA (fecha de sesión y minuto ET)."""
    result: list[dict[str, Any]] = []
    for item in fills:
        ts_ns = int(item["ts_ns"])
        result.append(
            {
                "ts_ns": ts_ns,
                "session_date": ns_to_date_et(ts_ns).isoformat(),
                "minute": ns_to_et_minute(ts_ns),
                "symbol": str(item["symbol"]),
                "contract": str(item["contract"]),
                "expiry": str(item["expiry"]),
                "previous_close": str(item["previous_close"]),
            }
        )
    return result


def qa_bar_from_row(row: dict[str, Any]) -> QaBar:
    """Convierte una fila serializable del pipeline a :class:`QaBar`."""
    return QaBar(
        ts_ns=int(row["ts_ns"]),
        session_date=date.fromisoformat(str(row["session_date"])),
        minute=int(row["minute"]),
        symbol=str(row["symbol"]),
        open=int(row["open"]),
        high=int(row["high"]),
        low=int(row["low"]),
        close=int(row["close"]),
        volume=int(row["volume"]),
        contract=str(row["contract"]),
        expiry=date.fromisoformat(str(row["expiry"])),
    )
