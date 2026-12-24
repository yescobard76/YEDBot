"""Pipeline determinista de Databento (especificación v1.0).

Implementa el contrato de ``docs/ESPECIFICACION_PIPELINE_DATABENTO.md``:

1. Descarga ``definition`` y ``ohlcv-1m`` de ``GLBX.MDP3`` con el cliente
   oficial (import perezoso; el paquete ``databento`` es opcional) y archiva
   los DBN crudos en ``data/real/databento/raw/<snapshot_id>/``.
2. Selecciona los contratos trimestrales esperados, conserva el vencimiento
   con timestamp, calcula la sesión de roll y construye el mapa
   ``(instrument_id, session_date) -> contrato canónico``.
3. Normaliza las barras a la ventana RTH en ET, descarta y cuenta lo que queda
   fuera, rellena solo minutos aislados y escribe CSV, rellenos y resumen de
   forma atómica.
4. Valida con ``server.market.csv_data`` y emite el manifiesto de procedencia
   con hashes de contenido y de manifiesto.

La clave de API se lee solo de la variable de entorno indicada (por defecto
``DATABENTO_API_KEY``) y nunca se escribe en archivos, logs ni manifiesto.

Uso::

    python -m server.market.databento_pipeline --help
    python -m server.market.databento_pipeline --start 2027-01-04 --evaluated-sessions 335
"""

from __future__ import annotations

import argparse
import copy
import csv
import importlib.metadata
import itertools
import json
import math
import os
import platform
import re
import shutil
import sys
import tempfile
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any, Callable, Iterable, Sequence

from ..config import BASE_DIR
from ..timeutil import hm_to_minutes, timestamp_for
from .contracts import CODE_MONTHS, MONTH_CODES, default_expiry
from .csv_data import REQUIRED_SYMBOLS, inspect_csv
from .databento_common import (
    NS_PER_DAY,
    NS_PER_MINUTE,
    NS_PER_SECOND,
    OHLCV_1M_RTYPE,
    PRICE_SCALE,
    ROOTS,
    SESSION_START_MINUTE,
    UNDEF_TIMESTAMP,
    PipelineError,
    as_ns,
    canonical_json_bytes,
    format_et_timestamp,
    format_ns_et,
    format_ns_utc,
    format_price,
    format_volume,
    json_safe,
    normalize_action,
    normalize_instrument_class,
    normalize_rtype,
    ns_to_date_et,
    ns_to_date_utc,
    ns_to_et_minute,
    parse_price_int,
    parse_volume_int,
    sha256_bytes,
    sha256_file,
    utc_now_iso,
)
from .databento_qa import (
    QA_SEED,
    QaBar,
    build_qa_pending_report,
    build_qa_secondary_meta,
    evaluate_qa,
    fill_keys_from_rows,
    normalize_secondary_csv,
    qa_bar_from_row,
    qa_primary_meta,
    select_qa_sample,
)
from .sessions import early_close_time, is_trading_day

SPEC_VERSION = "1.0"
PIPELINE_VERSION = "1.0.0"
PROVENANCE_SCHEMA = "databento-provenance-v1"
SUMMARY_SCHEMA = "databento-pipeline-summary-v1"
DOWNLOAD_SCHEMA = "databento-download-v1"
AUDIT_SCHEMA = "databento-definitions-audit-v1"
SNAPSHOT_SCHEMA = "databento-snapshot-v1"
DATASET = "GLBX.MDP3"
DEFINITION_LEAD_DAYS = 365
DEFINITION_TAIL_DAYS = 45
MAX_FLAT_FILLED_BARS = 570
MAX_FILL_PROPORTION = Decimal("0.001")
DEFAULT_START = date(2025, 1, 10)
DEFAULT_END = date(2026, 10, 30)
DEFAULT_DEV_END = date(2026, 6, 30)
DEFAULT_HOLDOUT_START = date(2026, 7, 1)
DEFAULT_QA_SEED = QA_SEED
CONTRACT_RE = re.compile(r"^(MNQ|NQ|ES)([HMUZ])([0-9]{1,2})$")
QUARTER_MONTHS = (3, 6, 9, 12)
DEFAULT_OUT = Path("data/real/bars_mnq_nq_es_1m.csv")
DEFAULT_RAW_ROOT = Path("data/real/databento/raw")
DEFAULT_VALIDATOR_OUT = Path("reports/backtest/databento_validator.json")
DEFAULT_PROVENANCE_OUT = Path("reports/backtest/databento_provenance.json")
DEFAULT_QA_OUT = Path("reports/backtest/databento_qa.json")
DEFAULT_AUDIT_OUT = Path("reports/backtest/databento_definitions_audit.json")


# ---------------------------------------------------------------------------
# Contratos esperados y consultas
# ---------------------------------------------------------------------------


def roll_out(expiry: date) -> date:
    """Sesión de roll: primera sesión hábil con fecha >= ``expiry - 8 días``."""
    day = expiry - timedelta(days=8)
    while not is_trading_day(day):
        day += timedelta(days=1)
    return day


def _quarterly_contracts(start_year: int, end_year: int) -> list[tuple[int, int, date, date]]:
    items: list[tuple[int, int, date, date]] = []
    for year in range(start_year, end_year + 1):
        for month in QUARTER_MONTHS:
            expiry = default_expiry(year, month)
            items.append((year, month, expiry, roll_out(expiry)))
    return items


def expected_contracts_for_range(start: date, end: date) -> tuple[str, ...]:
    """Códigos canónicos de los contratos activos en ``[start, end]``.

    Para el rango del protocolo (2025-01-10 → 2026-10-30) devuelve los 24
    contratos H25..Z26 (8 por raíz). Para rangos nuevos como H-RETR33
    (2027-01-04 → 2028-05-10) devuelve los trimestrales que cubren el rango.
    """
    if start > end:
        raise PipelineError("start no puede ser posterior a end")
    first_year = start.year - 1
    last_year = end.year + 2
    while True:
        items = _quarterly_contracts(first_year, last_year)
        active_start = next((item for item in items if item[3] >= start), None)
        active_end = next((item for item in items if item[3] >= end), None)
        if active_start is not None and active_end is not None:
            break
        last_year += 2
    selected = [
        item
        for item in items
        if active_start[3] <= item[3] <= active_end[3]
    ]
    codes: list[str] = []
    for root in ROOTS:
        for year, month, _expiry, _roll in selected:
            codes.append(f"{root}{CODE_MONTHS[month]}{year % 100:02d}")
    return tuple(codes)


def build_definition_request(start: date, end: date, dataset: str = DATASET) -> dict[str, Any]:
    """Consulta de ``definition`` con la ventana fija de la especificación."""
    request_start = start - timedelta(days=DEFINITION_LEAD_DAYS)
    request_end = end + timedelta(days=DEFINITION_TAIL_DAYS)
    return {
        "dataset": dataset,
        "schema": "definition",
        "stype_in": "parent",
        "symbols": [f"{root}.FUT" for root in ROOTS],
        "stype_out": "instrument_id",
        "symbol_field": "raw_symbol",
        "start": f"{request_start.isoformat()}T00:00:00Z",
        "end": f"{request_end.isoformat()}T00:00:00Z",
        "encoding": "dbn",
        "compression": "zstd",
        "limit": None,
    }


def build_bars_request(
    start: date,
    end: date,
    raw_symbols: Sequence[str],
    dataset: str = DATASET,
) -> dict[str, Any]:
    """Consulta de ``ohlcv-1m`` para los contratos individuales resueltos."""
    if not raw_symbols:
        raise PipelineError("La consulta de barras necesita al menos un raw_symbol")
    return {
        "dataset": dataset,
        "schema": "ohlcv-1m",
        "stype_in": "raw_symbol",
        "symbols": list(raw_symbols),
        "stype_out": "instrument_id",
        "symbol_field": "raw_symbol",
        "start": f"{start.isoformat()}T00:00:00Z",
        "end": f"{(end + timedelta(days=1)).isoformat()}T00:00:00Z",
        "encoding": "dbn",
        "compression": "zstd",
        "limit": None,
    }


def _api_params(query: dict[str, Any]) -> dict[str, Any]:
    keys = (
        "dataset",
        "schema",
        "stype_in",
        "symbols",
        "stype_out",
        "start",
        "end",
        "encoding",
        "compression",
    )
    params = {key: query[key] for key in keys if key in query}
    if query.get("limit") is not None:
        params["limit"] = query["limit"]
    return params


# ---------------------------------------------------------------------------
# Definiciones, vencimientos y rolls
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class DefinitionVersion:
    source_record_index: int
    ts_recv_ns: int
    ts_event_ns: int
    instrument_id: int
    raw_symbol: str
    canonical_contract: str
    action: str
    instrument_class: str
    security_type: str | None
    expiration_ns: int
    activation_ns: int | None
    min_price_increment: int | None
    currency: str | None
    exchange: str | None
    underlying: str | None
    contract_multiplier: str | None
    raw_hash: str


@dataclass(frozen=True, slots=True)
class DefinitionGroup:
    instrument_id: int
    versions: tuple[DefinitionVersion, ...]
    last_effective: DefinitionVersion
    last_version: DefinitionVersion
    deleted_at_ns: int | None
    raw_symbols: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ContractDefinition:
    code: str
    root: str
    month: int
    year: int
    raw_symbols: tuple[str, ...]
    groups: tuple[DefinitionGroup, ...]
    expiration_ns: int
    expiration_utc: str
    expiration_et: str
    expiration_date_utc: date
    expiration_date_et: date
    expiration_precision: str
    expiry_date: date
    activation_ns: int | None
    roll_date: date
    min_price_increment: int | None
    currency: str | None
    exchange: str | None
    underlying: str | None
    contract_multiplier: str | None


@dataclass(slots=True)
class DefinitionSet:
    expected_codes: tuple[str, ...]
    contracts: dict[str, ContractDefinition]
    audit_records: list[dict[str, Any]]
    kept_records: list[dict[str, Any]]
    counts: dict[str, int]
    warnings: list[dict[str, str]]
    raw_symbol_to_code: dict[str, str]


def _record_symbol(record: dict[str, Any]) -> str:
    raw = record.get("raw_symbol")
    if raw is None or (isinstance(raw, float) and math.isnan(raw)):
        raw = record.get("symbol")
    if raw is None:
        return ""
    return str(raw).strip().upper()


def _canonical_from_raw(raw_symbol: str) -> tuple[str, str, int, int] | None:
    match = CONTRACT_RE.fullmatch(raw_symbol)
    if not match:
        return None
    root, month_code, year_digits = match.groups()
    month = MONTH_CODES[month_code]
    year = 2020 + int(year_digits) if len(year_digits) == 1 else 2000 + int(year_digits)
    code = f"{root}{CODE_MONTHS[month]}{year % 100:02d}"
    return code, root, month, year


def _parse_instrument_id(value: Any) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, float):
        if not math.isfinite(value) or value != int(value):
            return None
        value = int(value)
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    if number < 0 or number > 0xFFFFFFFF:
        return None
    return number


def _optional_str(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, float) and math.isnan(value):
        return None
    text = str(value).strip()
    return text or None


def _optional_price_int(value: Any) -> int | None:
    if value is None:
        return None
    if isinstance(value, float) and math.isnan(value):
        return None
    try:
        return parse_price_int(value, "min_price_increment")
    except PipelineError:
        return None


def _expiry_fields(
    expiration_ns: int,
    code: str,
    year: int,
    month: int,
) -> dict[str, Any]:
    if expiration_ns == UNDEF_TIMESTAMP or expiration_ns <= 0:
        raise PipelineError(f"{code}: expiration inválido ({expiration_ns})")
    expiration_utc = format_ns_utc(expiration_ns)
    expiration_et = format_ns_et(expiration_ns)
    date_utc = ns_to_date_utc(expiration_ns)
    date_et = ns_to_date_et(expiration_ns)
    if expiration_ns % NS_PER_DAY == 0:
        precision = "date"
        expiry_date = date_utc
    else:
        precision = "timestamp"
        expiry_date = date_et
    if (expiry_date.year, expiry_date.month) != (year, month):
        raise PipelineError(
            f"{code}: expiry_date {expiry_date.isoformat()} no pertenece al mes "
            f"{year}-{month:02d} del contrato"
        )
    return {
        "expiration_utc": expiration_utc,
        "expiration_et": expiration_et,
        "expiration_date_utc": date_utc,
        "expiration_date_et": date_et,
        "expiration_precision": precision,
        "expiry_date": expiry_date,
    }


def _audit_entry(
    index: int,
    record: dict[str, Any],
    raw_symbol: str,
    reason: str,
) -> dict[str, Any]:
    return {
        "source_record_index": index,
        "raw_symbol": raw_symbol,
        "instrument_id": json_safe(record.get("instrument_id")),
        "security_update_action": json_safe(record.get("security_update_action")),
        "instrument_class": json_safe(record.get("instrument_class")),
        "ts_recv_ns": json_safe(record.get("ts_recv")),
        "ts_event_ns": json_safe(record.get("ts_event")),
        "expiration_ns": json_safe(record.get("expiration")),
        "activation_ns": json_safe(record.get("activation")),
        "raw_hash": sha256_bytes(canonical_json_bytes(json_safe(record))),
        "reason": reason,
    }


def parse_definitions(
    records: Iterable[dict[str, Any]],
    expected_codes: Sequence[str],
) -> DefinitionSet:
    """Selecciona y valida los contratos trimestrales esperados (sección 3)."""
    expected = tuple(expected_codes)
    if not expected:
        raise PipelineError("No hay contratos esperados")
    expected_set = set(expected)
    audit_records: list[dict[str, Any]] = []
    kept_records: list[dict[str, Any]] = []
    versions: list[DefinitionVersion] = []
    counts = {
        "total": 0,
        "kept": 0,
        "out_of_scope_quarterly": 0,
        "ignored_non_quarterly": 0,
        "ignored_empty_symbol": 0,
    }
    warnings: list[dict[str, str]] = []

    for index, record in enumerate(records):
        counts["total"] += 1
        raw_symbol = _record_symbol(record)
        if not raw_symbol:
            counts["ignored_empty_symbol"] += 1
            audit_records.append(_audit_entry(index, record, raw_symbol, "empty_symbol"))
            continue
        parsed = _canonical_from_raw(raw_symbol)
        if parsed is None:
            counts["ignored_non_quarterly"] += 1
            audit_records.append(_audit_entry(index, record, raw_symbol, "non_quarterly"))
            continue
        code, root, month, year = parsed
        if code not in expected_set:
            counts["out_of_scope_quarterly"] += 1
            audit_records.append(
                _audit_entry(index, record, raw_symbol, "out_of_scope_quarterly")
            )
            continue

        instrument_class = normalize_instrument_class(record.get("instrument_class"))
        if instrument_class != "F":
            raise PipelineError(
                f"{code}: instrument_class {record.get('instrument_class')!r} no es futuro outright"
            )
        action = normalize_action(record.get("security_update_action"))
        instrument_id = _parse_instrument_id(record.get("instrument_id"))
        if instrument_id is None:
            raise PipelineError(f"{code}: instrument_id ausente o inválido")
        ts_recv_ns = as_ns(record.get("ts_recv"), f"{code} ts_recv")
        ts_event_ns = as_ns(record.get("ts_event"), f"{code} ts_event")
        expiration_ns = as_ns(record.get("expiration"), f"{code} expiration")
        activation_raw = record.get("activation")
        activation_ns: int | None = None
        if activation_raw is not None:
            candidate = as_ns(activation_raw, f"{code} activation")
            if candidate != UNDEF_TIMESTAMP and candidate > 0:
                activation_ns = candidate
        expiry = _expiry_fields(expiration_ns, code, year, month)
        if (
            activation_ns is not None
            and activation_ns % NS_PER_DAY != 0
            and expiration_ns <= activation_ns
        ):
            raise PipelineError(
                f"{code}: expiration {expiry['expiration_utc']} no es posterior a activation"
            )
        raw_hash = sha256_bytes(canonical_json_bytes(json_safe(record)))
        version = DefinitionVersion(
            source_record_index=index,
            ts_recv_ns=ts_recv_ns,
            ts_event_ns=ts_event_ns,
            instrument_id=instrument_id,
            raw_symbol=raw_symbol,
            canonical_contract=code,
            action=action,
            instrument_class=instrument_class,
            security_type=_optional_str(record.get("security_type")),
            expiration_ns=expiration_ns,
            activation_ns=activation_ns,
            min_price_increment=_optional_price_int(record.get("min_price_increment")),
            currency=_optional_str(record.get("currency")),
            exchange=_optional_str(record.get("exchange")),
            underlying=_optional_str(record.get("underlying")),
            contract_multiplier=_optional_str(
                record.get("contract_multiplier", record.get("original_contract_size"))
            ),
            raw_hash=raw_hash,
        )
        versions.append(version)
        counts["kept"] += 1
        kept_records.append(
            {
                "source_record_index": index,
                "raw_symbol": raw_symbol,
                "canonical_contract": code,
                "instrument_id": instrument_id,
                "action": action,
                "ts_recv_ns": ts_recv_ns,
                "ts_event_ns": ts_event_ns,
                "expiration_ns": expiration_ns,
                "activation_ns": activation_ns,
                "raw_hash": raw_hash,
            }
        )
        audit_records.append(_audit_entry(index, record, raw_symbol, "kept"))

    grouped: dict[tuple[str, int], list[DefinitionVersion]] = {}
    for version in versions:
        grouped.setdefault((version.canonical_contract, version.instrument_id), []).append(version)

    groups_by_code: dict[str, list[DefinitionGroup]] = {}
    for (code, instrument_id), group_versions in sorted(grouped.items()):
        expirations = {item.expiration_ns for item in group_versions}
        if len(expirations) != 1:
            raise PipelineError(
                f"{code} (id {instrument_id}): dos vencimientos distintos en el mismo grupo"
            )
        ordered = sorted(
            group_versions,
            key=lambda item: (item.ts_recv_ns, item.ts_event_ns, item.source_record_index),
        )
        last_am = next(
            (item for item in reversed(ordered) if item.action in {"A", "M"}),
            None,
        )
        if last_am is None:
            raise PipelineError(f"{code} (id {instrument_id}): grupo sin versión A/M")
        last_version = ordered[-1]
        deleted_at = last_version.ts_recv_ns if last_version.action == "D" else None
        groups_by_code.setdefault(code, []).append(
            DefinitionGroup(
                instrument_id=instrument_id,
                versions=tuple(ordered),
                last_effective=last_am,
                last_version=last_version,
                deleted_at_ns=deleted_at,
                raw_symbols=tuple(sorted({item.raw_symbol for item in ordered})),
            )
        )

    contracts: dict[str, ContractDefinition] = {}
    missing: list[str] = []
    for code in expected:
        groups = sorted(groups_by_code.get(code, []), key=lambda item: item.instrument_id)
        if not groups:
            missing.append(code)
            continue
        if all(group.deleted_at_ns is not None for group in groups):
            raise PipelineError(f"{code}: la última versión efectiva es D; no se puede usar")
        expirations = {group.last_effective.expiration_ns for group in groups}
        if len(expirations) != 1:
            raise PipelineError(f"{code}: dos vencimientos distintos entre grupos de instrument_id")
        expiration_ns = next(iter(expirations))
        parsed_code = _canonical_from_raw(groups[0].last_effective.raw_symbol)
        if parsed_code is None or parsed_code[0] != code:
            raise PipelineError(f"{code}: raw_symbol no corresponde al contrato")
        _code, root, month, year = parsed_code
        expiry = _expiry_fields(expiration_ns, code, year, month)
        latest = max(
            (group.last_effective for group in groups),
            key=lambda item: (item.ts_recv_ns, item.ts_event_ns, item.source_record_index),
        )
        activations = [
            group.last_effective.activation_ns
            for group in groups
            if group.last_effective.activation_ns is not None
        ]
        raw_symbols = tuple(
            sorted({symbol for group in groups for symbol in group.raw_symbols})
        )
        if expiry["expiration_precision"] == "date":
            warnings.append(
                {
                    "code": "EXPIRATION_DATE_PRECISION",
                    "context": (
                        f"{code}: expiration {expiry['expiration_utc']} solo tiene "
                        "precisión de fecha"
                    ),
                }
            )
        contracts[code] = ContractDefinition(
            code=code,
            root=root,
            month=month,
            year=year,
            raw_symbols=raw_symbols,
            groups=tuple(groups),
            expiration_ns=expiration_ns,
            expiration_utc=str(expiry["expiration_utc"]),
            expiration_et=str(expiry["expiration_et"]),
            expiration_date_utc=expiry["expiration_date_utc"],
            expiration_date_et=expiry["expiration_date_et"],
            expiration_precision=str(expiry["expiration_precision"]),
            expiry_date=expiry["expiry_date"],
            activation_ns=min(activations) if activations else None,
            roll_date=roll_out(expiry["expiry_date"]),
            min_price_increment=latest.min_price_increment,
            currency=latest.currency,
            exchange=latest.exchange,
            underlying=latest.underlying,
            contract_multiplier=latest.contract_multiplier,
        )

    if missing:
        raise PipelineError(
            "Faltan definiciones para contratos esperados: " + ", ".join(missing)
        )
    if len(contracts) != len(expected):
        raise PipelineError(
            f"Se esperaban {len(expected)} contratos y se encontraron {len(contracts)}"
        )
    for root in ROOTS:
        expected_root = [code for code in expected if code.startswith(root)]
        found_root = [code for code in contracts if contracts[code].root == root]
        if sorted(expected_root) != sorted(found_root):
            raise PipelineError(
                f"{root}: contratos encontrados {sorted(found_root)} != esperados {sorted(expected_root)}"
            )
    roll_dates_by_root: dict[str, list[date]] = {}
    for root in ROOTS:
        roll_dates_by_root[root] = sorted(
            {contract.roll_date for contract in contracts.values() if contract.root == root}
        )
    roots_with_contracts = [
        root for root in ROOTS if any(code.startswith(root) for code in expected)
    ]
    baseline_root = roots_with_contracts[0]
    baseline = roll_dates_by_root[baseline_root]
    for root in roots_with_contracts[1:]:
        if roll_dates_by_root[root] != baseline:
            raise PipelineError(
                f"Los rolls de {root} no coinciden con {baseline_root}: "
                f"{[d.isoformat() for d in roll_dates_by_root[root]]} != "
                f"{[d.isoformat() for d in baseline]}"
            )
    raw_symbol_to_code: dict[str, str] = {}
    for code, contract in contracts.items():
        raw_symbol_to_code[code] = code
        for symbol in contract.raw_symbols:
            raw_symbol_to_code[symbol] = code
    return DefinitionSet(
        expected_codes=expected,
        contracts=contracts,
        audit_records=audit_records,
        kept_records=kept_records,
        counts=counts,
        warnings=warnings,
        raw_symbol_to_code=raw_symbol_to_code,
    )


# ---------------------------------------------------------------------------
# Calendario, ventana de sesión y mapa de instrument_id
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class EarlyClose:
    date: date
    close: str
    bars_per_root: int


@dataclass(slots=True)
class SessionPlan:
    start: date
    end: date
    sessions: tuple[date, ...]
    evaluated: tuple[date, ...]
    roll_dates_by_root: dict[str, tuple[date, ...]]
    all_roll_dates_by_root: dict[str, tuple[date, ...]]
    roll_sessions: tuple[date, ...]
    early_closes: tuple[EarlyClose, ...]
    active_by_session: dict[date, dict[str, str]]
    instrument_map: dict[tuple[int, date], str]
    instrument_ids_by_contract: dict[str, dict[str, int]]
    id_sequences: dict[str, list[dict[str, Any]]]
    effective_activation: dict[tuple[date, str], int | None]
    effective_expiration: dict[tuple[date, str], int]
    counts: dict[str, Any]
    warnings: list[dict[str, str]]

    def close_minute(self, day: date) -> int:
        return hm_to_minutes(early_close_time(day) or "16:00")

    def expected_minutes(self, day: date) -> range:
        return range(SESSION_START_MINUTE, self.close_minute(day))


def _date_range(start: date, end: date) -> list[date]:
    days: list[date] = []
    day = start
    while day <= end:
        days.append(day)
        day += timedelta(days=1)
    return days


def build_session_plan(
    definition_set: DefinitionSet,
    start: date,
    end: date,
    *,
    dev_end: date | None = None,
) -> SessionPlan:
    """Calendario, rolls, contrato activo y mapa ``(instrument_id, sesión)``."""
    contracts = definition_set.contracts
    sessions = tuple(day for day in _date_range(start, end) if is_trading_day(day))
    if not sessions:
        raise PipelineError(f"No hay sesiones de trading entre {start} y {end}")
    all_roll_dates_by_root: dict[str, tuple[date, ...]] = {}
    for root in ROOTS:
        all_roll_dates_by_root[root] = tuple(
            sorted(
                {
                    contract.roll_date
                    for contract in contracts.values()
                    if contract.root == root
                }
            )
        )
    baseline_all = all_roll_dates_by_root[ROOTS[0]]
    for root in ROOTS[1:]:
        if all_roll_dates_by_root[root] != baseline_all:
            raise PipelineError(
                f"Los rolls de {root} no coinciden con {ROOTS[0]}"
            )
    roll_sessions = tuple(day for day in baseline_all if start <= day <= end)
    roll_dates_by_root = {
        root: tuple(day for day in all_roll_dates_by_root[root] if start <= day <= end)
        for root in ROOTS
    }
    early_closes = tuple(
        EarlyClose(
            date=day,
            close=early_close_time(day) or "16:00",
            bars_per_root=hm_to_minutes(early_close_time(day) or "16:00")
            - SESSION_START_MINUTE,
        )
        for day in sessions
        if early_close_time(day) is not None
    )
    active_by_session: dict[date, dict[str, str]] = {}
    for day in sessions:
        per_root: dict[str, str] = {}
        for root in ROOTS:
            candidates = [
                contract
                for contract in contracts.values()
                if contract.root == root and contract.roll_date >= day
            ]
            if not candidates:
                raise PipelineError(f"{day.isoformat()}: no hay contrato activo para {root}")
            active = min(candidates, key=lambda item: (item.roll_date, item.code))
            per_root[root] = active.code
        active_by_session[day] = per_root

    instrument_map: dict[tuple[int, date], str] = {}
    instrument_ids_by_contract: dict[str, dict[str, int]] = {}
    effective_activation: dict[tuple[date, str], int | None] = {}
    effective_expiration: dict[tuple[date, str], int] = {}
    for day in sessions:
        close_ns = timestamp_for(day, early_close_time(day) or "16:00") * NS_PER_SECOND
        start_ns = timestamp_for(day, "09:00") * NS_PER_SECOND
        day_map: dict[int, str] = {}
        for code, contract in contracts.items():
            effective: list[tuple[DefinitionGroup, DefinitionVersion]] = []
            for group in contract.groups:
                versions_le = [
                    version for version in group.versions if version.ts_recv_ns <= close_ns
                ]
                if not versions_le:
                    continue
                last_version = versions_le[-1]
                if last_version.action == "D":
                    continue
                if (
                    last_version.activation_ns is not None
                    and last_version.activation_ns > start_ns
                ):
                    continue
                effective.append((group, last_version))
            if len(effective) > 1:
                ids = ", ".join(str(group.instrument_id) for group, _ in effective)
                raise PipelineError(
                    f"{day.isoformat()} {code}: dos instrument_id distintos resuelven al "
                    f"mismo contrato en la misma sesión ({ids})"
                )
            if len(effective) == 1:
                effective_group, effective_version = effective[0]
                instrument_id = effective_group.instrument_id
                existing = day_map.get(instrument_id)
                if existing is not None and existing != code:
                    raise PipelineError(
                        f"{day.isoformat()}: instrument_id {instrument_id} asociado a dos "
                        f"contratos ({existing} y {code})"
                    )
                day_map[instrument_id] = code
                instrument_map[(instrument_id, day)] = code
                instrument_ids_by_contract.setdefault(code, {})[day.isoformat()] = instrument_id
                effective_activation[(day, code)] = effective_version.activation_ns
                effective_expiration[(day, code)] = contract.expiration_ns
            elif active_by_session[day][contract.root] == code:
                raise PipelineError(
                    f"{day.isoformat()} {code}: contrato activo sin instrument_id efectivo"
                )

    id_sequences: dict[str, list[dict[str, Any]]] = {}
    for code, by_session in instrument_ids_by_contract.items():
        sequence: list[dict[str, Any]] = []
        for session_iso, instrument_id in sorted(by_session.items()):
            if sequence and sequence[-1]["instrument_id"] == instrument_id:
                sequence[-1]["to_session"] = session_iso
            else:
                sequence.append(
                    {
                        "instrument_id": instrument_id,
                        "from_session": session_iso,
                        "to_session": session_iso,
                    }
                )
        id_sequences[code] = sequence

    roll_set = set(roll_sessions)
    evaluated = tuple(day for day in sessions if day not in roll_set)
    bars_per_root = sum(
        hm_to_minutes(early_close_time(day) or "16:00") - SESSION_START_MINUTE
        for day in sessions
    )
    evaluated_bars_per_root = sum(
        hm_to_minutes(early_close_time(day) or "16:00") - SESSION_START_MINUTE
        for day in evaluated
    )
    resolved_dev_end = dev_end
    if resolved_dev_end is None and start == DEFAULT_START and end == DEFAULT_END:
        resolved_dev_end = DEFAULT_DEV_END
    development: dict[str, Any] | None = None
    holdout: dict[str, Any] | None = None
    if resolved_dev_end is not None:
        dev_sessions = [day for day in sessions if day <= resolved_dev_end]
        holdout_sessions = [day for day in sessions if day > resolved_dev_end]
        dev_evaluated = [day for day in evaluated if day <= resolved_dev_end]
        holdout_evaluated = [day for day in evaluated if day > resolved_dev_end]
        development = {
            "end": resolved_dev_end.isoformat(),
            "calendar_sessions": len(dev_sessions),
            "evaluated_sessions": len(dev_evaluated),
        }
        holdout = {
            "start": (resolved_dev_end + timedelta(days=1)).isoformat(),
            "calendar_sessions": len(holdout_sessions),
            "evaluated_sessions": len(holdout_evaluated),
        }
    counts: dict[str, Any] = {
        "calendar_sessions": len(sessions),
        "evaluated_sessions": len(evaluated),
        "roll_sessions": len(roll_sessions),
        "roll_events": len(roll_sessions) * len(ROOTS),
        "contracts": len(contracts),
        "contracts_per_root": {
            root: sum(1 for contract in contracts.values() if contract.root == root)
            for root in ROOTS
        },
        "bars_per_root": bars_per_root,
        "evaluated_bars_per_root": evaluated_bars_per_root,
        "total_minutes": bars_per_root * len(ROOTS),
        "early_closes": len(early_closes),
        "development": development,
        "holdout": holdout,
    }
    warnings = list(definition_set.warnings)
    for code, sequence in sorted(id_sequences.items()):
        if len(sequence) > 1:
            warnings.append(
                {
                    "code": "INSTRUMENT_ID_CHANGE",
                    "context": (
                        f"{code}: cambia de instrument_id entre sesiones "
                        f"({', '.join(str(item['instrument_id']) for item in sequence)})"
                    ),
                }
            )
    return SessionPlan(
        start=start,
        end=end,
        sessions=sessions,
        evaluated=evaluated,
        roll_dates_by_root=roll_dates_by_root,
        all_roll_dates_by_root=all_roll_dates_by_root,
        roll_sessions=roll_sessions,
        early_closes=early_closes,
        active_by_session=active_by_session,
        instrument_map=instrument_map,
        instrument_ids_by_contract=instrument_ids_by_contract,
        id_sequences=id_sequences,
        effective_activation=effective_activation,
        effective_expiration=effective_expiration,
        counts=counts,
        warnings=warnings,
    )


# ---------------------------------------------------------------------------
# Normalización de barras y relleno
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class BarRow:
    ts_ns: int
    session_date: date
    symbol: str
    open: int
    high: int
    low: int
    close: int
    volume: int
    contract: str
    expiry: date

    @property
    def minute(self) -> int:
        return ns_to_et_minute(self.ts_ns)


@dataclass(frozen=True, slots=True)
class FillRow:
    ts_ns: int
    symbol: str
    contract: str
    expiry: date
    previous_close: int


@dataclass(slots=True)
class BarNormalization:
    rows_by_session_root: dict[tuple[date, str], list[BarRow]]
    discarded: dict[str, int]
    duplicates: dict[str, int]
    total_records: int
    warnings: list[dict[str, str]]


def normalize_bars(
    records: Iterable[dict[str, Any]],
    definition_set: DefinitionSet,
    plan: SessionPlan,
    start: date,
    end: date,
) -> BarNormalization:
    """Filtra ventana ET, contrato activo y valida OHLC/duplicados (sección 4)."""
    discarded = {
        "premarket": 0,
        "afterhours": 0,
        "non_trading_day": 0,
        "inactive_contract": 0,
        "outside_range": 0,
    }
    duplicates = {"identical": 0, "conflicting": 0}
    rows_by_session_root: dict[tuple[date, str], list[BarRow]] = {}
    seen: dict[tuple[date, str, int], BarRow] = {}
    total = 0
    for index, record in enumerate(records):
        total += 1
        ts_ns = as_ns(record.get("ts_event"), f"barra {index} ts_event")
        if ts_ns % NS_PER_MINUTE != 0:
            raise PipelineError(
                f"barra {index}: ts_event no está alineado al minuto ({ts_ns})"
            )
        rtype_raw = record.get("rtype")
        if rtype_raw is None:
            raise PipelineError(f"barra {index}: falta rtype OHLCV-1m")
        if normalize_rtype(rtype_raw) != OHLCV_1M_RTYPE:
            raise PipelineError(
                f"barra {index}: rtype {rtype_raw!r} no es OHLCV-1m ({OHLCV_1M_RTYPE})"
            )
        instrument_id = _parse_instrument_id(record.get("instrument_id"))
        if instrument_id is None:
            raise PipelineError(f"barra {index}: instrument_id ausente o inválido")
        session_date = ns_to_date_et(ts_ns)
        minute = ns_to_et_minute(ts_ns)
        if session_date < start or session_date > end:
            discarded["outside_range"] += 1
            continue
        if not is_trading_day(session_date):
            discarded["non_trading_day"] += 1
            continue
        close_minute = plan.close_minute(session_date)
        if minute < SESSION_START_MINUTE:
            discarded["premarket"] += 1
            continue
        if minute >= close_minute:
            discarded["afterhours"] += 1
            continue
        code = plan.instrument_map.get((instrument_id, session_date))
        if code is None:
            raise PipelineError(
                f"barra {index}: instrument_id {instrument_id} no mapeado en la sesión "
                f"{session_date.isoformat()}"
            )
        contract = definition_set.contracts[code]
        raw_symbol = _record_symbol(record)
        if raw_symbol:
            parsed = _canonical_from_raw(raw_symbol)
            if parsed is None or parsed[0] != code:
                raise PipelineError(
                    f"barra {index}: raw_symbol {raw_symbol!r} no coincide con el contrato "
                    f"{code} del instrument_id {instrument_id}"
                )
        active_code = plan.active_by_session[session_date][contract.root]
        if code != active_code:
            discarded["inactive_contract"] += 1
            continue
        activation_ns = plan.effective_activation.get((session_date, code))
        if (
            activation_ns is not None
            and activation_ns % NS_PER_DAY != 0
            and ts_ns < activation_ns
        ):
            raise PipelineError(
                f"barra {index}: {code} anterior a activation en {session_date.isoformat()}"
            )
        expiration_ns = plan.effective_expiration[(session_date, code)]
        if contract.expiration_precision == "timestamp":
            if ts_ns > expiration_ns:
                raise PipelineError(
                    f"barra {index}: {code} posterior a expiration en {session_date.isoformat()}"
                )
        elif session_date > contract.expiry_date:
            raise PipelineError(
                f"barra {index}: {code} en sesión posterior a expiry_date "
                f"{contract.expiry_date.isoformat()}"
            )
        open_ = parse_price_int(record.get("open"), f"barra {index} open")
        high = parse_price_int(record.get("high"), f"barra {index} high")
        low = parse_price_int(record.get("low"), f"barra {index} low")
        close = parse_price_int(record.get("close"), f"barra {index} close")
        if min(open_, high, low, close) <= 0:
            raise PipelineError(f"barra {index}: precios no positivos")
        if high < max(open_, close) or low > min(open_, close):
            raise PipelineError(f"barra {index}: OHLC incoherente")
        volume = parse_volume_int(record.get("volume", 0), f"barra {index} volume")
        if volume < 0:
            raise PipelineError(f"barra {index}: volumen negativo")
        key = (session_date, contract.root, minute)
        existing = seen.get(key)
        if existing is not None:
            same = (
                existing.open == open_
                and existing.high == high
                and existing.low == low
                and existing.close == close
                and existing.volume == volume
                and existing.contract == code
                and existing.expiry == contract.expiry_date
            )
            if same:
                duplicates["identical"] += 1
                continue
            duplicates["conflicting"] += 1
            raise PipelineError(
                f"duplicado conflictivo para {contract.root} en "
                f"{session_date.isoformat()} {minute // 60:02d}:{minute % 60:02d}"
            )
        row = BarRow(
            ts_ns=ts_ns,
            session_date=session_date,
            symbol=contract.root,
            open=open_,
            high=high,
            low=low,
            close=close,
            volume=volume,
            contract=code,
            expiry=contract.expiry_date,
        )
        seen[key] = row
        rows_by_session_root.setdefault((session_date, contract.root), []).append(row)
    for rows in rows_by_session_root.values():
        rows.sort(key=lambda item: item.ts_ns)
    return BarNormalization(
        rows_by_session_root=dict(sorted(rows_by_session_root.items())),
        discarded=discarded,
        duplicates=duplicates,
        total_records=total,
        warnings=[],
    )


@dataclass(slots=True)
class FillResult:
    rows: list[BarRow]
    fills: list[FillRow]
    stats: dict[str, Any]


def _minute_label(minute: int) -> str:
    return f"{minute // 60:02d}:{minute % 60:02d}"


def fill_isolated_minutes(
    normalization: BarNormalization,
    plan: SessionPlan,
    *,
    max_flat: int = MAX_FLAT_FILLED_BARS,
    max_proportion: Decimal = MAX_FILL_PROPORTION,
) -> FillResult:
    """Rellena solo minutos aislados; huecos de 2+ minutos abortan (sección 5)."""
    rows: list[BarRow] = []
    fills: list[FillRow] = []
    missing_total = 0
    for day in plan.sessions:
        close_minute = plan.close_minute(day)
        expected = list(range(SESSION_START_MINUTE, close_minute))
        expected_set = set(expected)
        for root in ROOTS:
            bars = normalization.rows_by_session_root.get((day, root), [])
            if not bars:
                raise PipelineError(
                    f"{day.isoformat()} {root}: sesión sin velas; es un error de cobertura"
                )
            by_minute = {bar.minute: bar for bar in bars}
            unexpected = sorted(set(by_minute) - expected_set)
            if unexpected:
                raise PipelineError(
                    f"{day.isoformat()} {root}: velas fuera de la ventana operativa "
                    f"({', '.join(_minute_label(item) for item in unexpected[:5])})"
                )
            missing = [minute for minute in expected if minute not in by_minute]
            missing_total += len(missing)
            runs: list[list[int]] = []
            for minute in missing:
                if runs and minute == runs[-1][-1] + 1:
                    runs[-1].append(minute)
                else:
                    runs.append([minute])
            for run in runs:
                if len(run) > 1:
                    raise PipelineError(
                        f"{day.isoformat()} {root}: hueco de {len(run)} minutos consecutivos "
                        f"({_minute_label(run[0])} → {_minute_label(run[-1])}); no se rellena"
                    )
                if run[0] == SESSION_START_MINUTE:
                    raise PipelineError(
                        f"{day.isoformat()} {root}: falta el primer minuto de la sesión"
                    )
                previous = by_minute.get(run[0] - 1)
                if previous is None:
                    raise PipelineError(
                        f"{day.isoformat()} {root}: no hay cierre anterior para "
                        f"{_minute_label(run[0])}"
                    )
                ts_ns = timestamp_for(day, _minute_label(run[0])) * NS_PER_SECOND
                filled = BarRow(
                    ts_ns=ts_ns,
                    session_date=day,
                    symbol=root,
                    open=previous.close,
                    high=previous.close,
                    low=previous.close,
                    close=previous.close,
                    volume=0,
                    contract=previous.contract,
                    expiry=previous.expiry,
                )
                by_minute[run[0]] = filled
                fills.append(
                    FillRow(
                        ts_ns=ts_ns,
                        symbol=root,
                        contract=previous.contract,
                        expiry=previous.expiry,
                        previous_close=previous.close,
                    )
                )
            rows.extend(by_minute[minute] for minute in expected)
    rows.sort(key=lambda item: (item.ts_ns, ROOTS.index(item.symbol)))
    fills.sort(key=lambda item: (item.ts_ns, ROOTS.index(item.symbol), item.contract))
    by_fill_group: dict[tuple[date, str], list[int]] = {}
    for fill in fills:
        by_fill_group.setdefault((ns_to_date_et(fill.ts_ns), fill.symbol), []).append(
            ns_to_et_minute(fill.ts_ns)
        )
    for (day, root), minutes in by_fill_group.items():
        ordered = sorted(minutes)
        for first, second in itertools.pairwise(ordered):
            if second == first + 1:
                raise PipelineError(
                    f"{day.isoformat()} {root}: dos rellenos consecutivos "
                    f"({_minute_label(first)} y {_minute_label(second)})"
                )
    total_expected = int(plan.counts["total_minutes"])
    proportion = (
        Decimal(len(fills)) / Decimal(total_expected) if total_expected else Decimal(0)
    )
    if len(fills) > max_flat:
        raise PipelineError(
            f"Rellenos {len(fills)} superan el máximo permitido {max_flat}"
        )
    if proportion > max_proportion:
        raise PipelineError(
            f"Proporción de relleno {proportion:.9f} supera el máximo {max_proportion}"
        )
    stats: dict[str, Any] = {
        "filled_minutes": len(fills),
        "missing_minutes_before_fill": missing_total,
        "unfilled_gaps": 0,
        "first_minute_missing": 0,
        "total_expected_minutes": total_expected,
        "proportion": f"{proportion:.9f}",
        "max_allowed": max_flat,
        "max_proportion": str(max_proportion),
        "max_consecutive": 1,
    }
    return FillResult(rows=rows, fills=fills, stats=stats)


# ---------------------------------------------------------------------------
# Escritura CSV / JSON atómica
# ---------------------------------------------------------------------------


def write_bars_csv(path: Path, rows: Sequence[BarRow]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(
            [
                "timestamp",
                "symbol",
                "open",
                "high",
                "low",
                "close",
                "volume",
                "contract",
                "expiry",
            ]
        )
        for row in rows:
            writer.writerow(
                [
                    format_et_timestamp(row.ts_ns),
                    row.symbol,
                    format_price(row.open),
                    format_price(row.high),
                    format_price(row.low),
                    format_price(row.close),
                    format_volume(row.volume),
                    row.contract,
                    row.expiry.isoformat(),
                ]
            )


def write_fills_csv(path: Path, fills: Sequence[FillRow]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["timestamp", "symbol", "contract", "expiry", "previous_close"])
        for fill in fills:
            writer.writerow(
                [
                    format_et_timestamp(fill.ts_ns),
                    fill.symbol,
                    fill.contract,
                    fill.expiry.isoformat(),
                    format_price(fill.previous_close),
                ]
            )


def write_json_canonical(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_json_bytes(value))


# ---------------------------------------------------------------------------
# Validación con server.market.csv_data
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class ValidationResult:
    report: dict[str, Any]
    checks: list[dict[str, Any]]
    ok: bool


def _check(
    checks: list[dict[str, Any]],
    name: str,
    ok: bool,
    *,
    expected: Any = None,
    actual: Any = None,
) -> None:
    checks.append({"name": name, "ok": bool(ok), "expected": expected, "actual": actual})


def validate_csv(
    csv_path: Path,
    plan: SessionPlan,
    expected_contracts: Sequence[str],
    *,
    expected_roll_sessions: int | None = None,
    expected_roll_events: int | None = None,
    expected_early_closes: int | None = None,
) -> ValidationResult:
    """Ejecuta ``inspect_csv`` y exige las puertas de la sección 6.3."""
    report = inspect_csv(
        csv_path,
        REQUIRED_SYMBOLS,
        series_mode="raw",
        exclude_roll_sessions=True,
    )
    checks: list[dict[str, Any]] = []
    _check(checks, "validator.ok", bool(report.get("ok")), expected=True, actual=report.get("ok"))
    _check(
        checks,
        "validator.aligned",
        bool(report.get("aligned")),
        expected=True,
        actual=report.get("aligned"),
    )
    session_validation = report.get("session_validation") or {}
    _check(
        checks,
        "session_validation.invalid_sessions",
        int(session_validation.get("invalid_sessions") or 0) == 0,
        expected=0,
        actual=session_validation.get("invalid_sessions"),
    )
    _check(
        checks,
        "session_validation.missing_session_count",
        int(session_validation.get("missing_session_count") or 0) == 0,
        expected=0,
        actual=session_validation.get("missing_session_count"),
    )
    _check(
        checks,
        "session_validation.ok",
        bool(session_validation.get("ok")),
        expected=True,
        actual=session_validation.get("ok"),
    )
    _check(
        checks,
        "sessions.calendar",
        len(report.get("all_sessions") or []) == int(plan.counts["calendar_sessions"]),
        expected=plan.counts["calendar_sessions"],
        actual=len(report.get("all_sessions") or []),
    )
    _check(
        checks,
        "sessions.evaluated",
        len(report.get("sessions") or []) == int(plan.counts["evaluated_sessions"]),
        expected=plan.counts["evaluated_sessions"],
        actual=len(report.get("sessions") or []),
    )
    contracts_declared = sum(
        len(values) for values in (report.get("contracts") or {}).values() if isinstance(values, list)
    )
    _check(
        checks,
        "contracts.declared",
        contracts_declared == len(expected_contracts),
        expected=len(expected_contracts),
        actual=contracts_declared,
    )
    expiries = len(report.get("contract_expiries") or {})
    _check(
        checks,
        "contracts.expiries",
        expiries == len(expected_contracts),
        expected=len(expected_contracts),
        actual=expiries,
    )
    roll_sessions = report.get("roll_sessions") or []
    rolls = report.get("rolls") or []
    expected_rolls = (
        int(plan.counts["roll_sessions"])
        if expected_roll_sessions is None
        else expected_roll_sessions
    )
    expected_events = (
        int(plan.counts["roll_events"]) if expected_roll_events is None else expected_roll_events
    )
    _check(
        checks,
        "rolls.sessions",
        len(roll_sessions) == expected_rolls,
        expected=expected_rolls,
        actual=len(roll_sessions),
    )
    roll_events = sum(
        len(event.get("from") or {}) for event in rolls if isinstance(event, dict)
    )
    _check(
        checks,
        "rolls.events",
        roll_events == expected_events,
        expected=expected_events,
        actual=roll_events,
    )
    _check(
        checks,
        "bars.all_common",
        int(report.get("all_common_bars") or 0) == int(plan.counts["bars_per_root"]),
        expected=plan.counts["bars_per_root"],
        actual=report.get("all_common_bars"),
    )
    _check(
        checks,
        "bars.common",
        int(report.get("common_bars") or 0) == int(plan.counts["evaluated_bars_per_root"]),
        expected=plan.counts["evaluated_bars_per_root"],
        actual=report.get("common_bars"),
    )
    early_closes = session_validation.get("scheduled_early_close_sessions") or []
    expected_closes = (
        int(plan.counts["early_closes"])
        if expected_early_closes is None
        else expected_early_closes
    )
    _check(
        checks,
        "early_closes",
        len(early_closes) == expected_closes,
        expected=expected_closes,
        actual=len(early_closes),
    )
    _check(
        checks,
        "series_mode",
        report.get("series_mode") == "raw",
        expected="raw",
        actual=report.get("series_mode"),
    )
    _check(
        checks,
        "exclude_roll_sessions",
        report.get("exclude_roll_sessions") is True,
        expected=True,
        actual=report.get("exclude_roll_sessions"),
    )
    ok = all(item["ok"] for item in checks)
    return ValidationResult(report=report, checks=checks, ok=ok)


def _display_path(path: Path, root: Path) -> str:
    resolved = path.resolve()
    try:
        return resolved.relative_to(root.resolve()).as_posix()
    except ValueError:
        return str(resolved)


def normalize_validator_report(
    report: dict[str, Any],
    *,
    final_csv_path: Path,
    root: Path,
) -> dict[str, Any]:
    """Apunta el informe al CSV final y quita ``mtime`` (campo volátil)."""
    normalized = copy.deepcopy(report)
    display = _display_path(final_csv_path, root)
    normalized["path"] = display
    manifest = normalized.get("manifest")
    if isinstance(manifest, dict):
        manifest["path"] = display
        manifest["file_name"] = final_csv_path.name
        manifest.pop("mtime", None)
    return normalized


# ---------------------------------------------------------------------------
# Snapshot crudo
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class RawFile:
    name: str
    path: Path
    bytes: int
    sha256: str
    records: int
    downloaded_at_utc: str


@dataclass(slots=True)
class Snapshot:
    snapshot_id: str
    directory: Path
    queries: dict[str, Any]
    raw: dict[str, list[RawFile]]
    download: dict[str, Any]
    definition_records: list[dict[str, Any]]
    bar_records: list[dict[str, Any]]


def _query_identity(query: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in query.items() if key != "fragments"}


def _snapshot_id(queries: dict[str, Any], raw: dict[str, list[RawFile]]) -> str:
    payload = {
        "schema": SNAPSHOT_SCHEMA,
        "queries": {
            "definitions": _query_identity(queries["definitions"]),
            "bars": _query_identity(queries["bars"]),
        },
        "raw": {
            "definitions": [
                {"name": item.name, "bytes": item.bytes, "sha256": item.sha256}
                for item in raw["definitions"]
            ],
            "bars": [
                {"name": item.name, "bytes": item.bytes, "sha256": item.sha256}
                for item in raw["bars"]
            ],
        },
    }
    return sha256_bytes(canonical_json_bytes(payload))


def _records(value: Any) -> list[dict[str, Any]]:
    if value is None:
        return []
    if isinstance(value, dict):
        return [value]
    if hasattr(value, "to_dict") and not isinstance(value, (str, bytes)):
        try:
            records = value.to_dict("records")
        except TypeError:
            records = value.to_dict()
        if isinstance(records, dict):
            return [records]
        return [dict(item) if not isinstance(item, dict) else item for item in records]
    if isinstance(value, (list, tuple)):
        return [dict(item) if not isinstance(item, dict) else item for item in value]
    return [dict(item) if not isinstance(item, dict) else item for item in value]


def _store_records(store: Any) -> list[dict[str, Any]]:
    if store is None:
        return []
    if isinstance(store, (list, tuple)):
        return _records(store)
    if hasattr(store, "to_df"):
        try:
            frame = store.to_df(price_type="fixed", pretty_ts=False)
        except TypeError:
            frame = store.to_df()
        if hasattr(frame, "reset_index"):
            frame = frame.reset_index()
        return _records(frame)
    if hasattr(store, "records"):
        return _records(store.records)
    return _records(store)


def _store_raw_bytes(store: Any, dest: Path) -> None:
    if hasattr(store, "to_file"):
        try:
            store.to_file(dest)
        except TypeError:
            store.to_file(str(dest))
    elif hasattr(store, "raw"):
        dest.write_bytes(bytes(store.raw))
    elif isinstance(store, (bytes, bytearray)):
        dest.write_bytes(bytes(store))
    else:
        raise PipelineError("La respuesta de Databento no permite guardar los bytes crudos")
    if not dest.exists() or dest.stat().st_size == 0:
        raise PipelineError("El archivo crudo quedó vacío")


def _import_databento() -> Any:
    try:
        import databento as db
    except ImportError as exc:
        raise PipelineError(
            "Falta el paquete databento. Instálalo con: python -m pip install -e \".[data]\""
        ) from exc
    return db


def _read_dbn_records(path: Path) -> list[dict[str, Any]]:
    db = _import_databento()
    store = db.DBNStore.from_file(path)
    return _store_records(store)


def _databento_client_version() -> str | None:
    try:
        return importlib.metadata.version("databento")
    except importlib.metadata.PackageNotFoundError:
        return None


def _fragment_ranges(
    start_iso: str,
    end_iso: str,
    fragment_days: int | None,
) -> list[tuple[str, str]]:
    if fragment_days is None:
        return [(start_iso, end_iso)]
    if fragment_days <= 0:
        raise PipelineError("fragment_days debe ser positivo")
    start_day = date.fromisoformat(start_iso[:10])
    end_day = date.fromisoformat(end_iso[:10])
    ranges: list[tuple[str, str]] = []
    cursor = start_day
    while cursor < end_day:
        chunk_end = min(cursor + timedelta(days=fragment_days), end_day)
        ranges.append(
            (
                f"{cursor.isoformat()}T00:00:00Z",
                f"{chunk_end.isoformat()}T00:00:00Z",
            )
        )
        cursor = chunk_end
    if not ranges:
        ranges.append((start_iso, end_iso))
    return ranges


def _fetch_query(
    client: Any,
    query: dict[str, Any],
    temp_dir: Path,
    prefix: str,
    fragment_days: int | None,
    downloaded_at_utc: str,
) -> tuple[list[dict[str, Any]], list[RawFile], dict[str, Any]]:
    ranges = _fragment_ranges(str(query["start"]), str(query["end"]), fragment_days)
    records: list[dict[str, Any]] = []
    raw_files: list[RawFile] = []
    fragments: list[dict[str, Any]] = []
    for index, (frag_start, frag_end) in enumerate(ranges):
        params = _api_params(query)
        params["start"] = frag_start
        params["end"] = frag_end
        store = client.timeseries.get_range(**params)
        name = (
            f"{prefix}.dbn.zst"
            if len(ranges) == 1
            else f"{prefix}.part-{index:03d}.dbn.zst"
        )
        dest = temp_dir / name
        _store_raw_bytes(store, dest)
        frag_records = _store_records(store)
        records.extend(frag_records)
        raw_file = RawFile(
            name=name,
            path=dest,
            bytes=dest.stat().st_size,
            sha256=sha256_file(dest),
            records=len(frag_records),
            downloaded_at_utc=downloaded_at_utc,
        )
        raw_files.append(raw_file)
        fragments.append(
            {
                "index": index,
                "start": frag_start,
                "end": frag_end,
                "file": name,
                "bytes": raw_file.bytes,
                "sha256": raw_file.sha256,
                "records": raw_file.records,
            }
        )
    full_query = dict(query)
    full_query["fragments"] = fragments
    return records, raw_files, full_query


def _raw_file_dict(item: RawFile) -> dict[str, Any]:
    return {
        "name": item.name,
        "bytes": item.bytes,
        "sha256": item.sha256,
        "records": item.records,
        "downloaded_at_utc": item.downloaded_at_utc,
    }


def download_snapshot(
    client: Any,
    *,
    start: date,
    end: date,
    expected_codes: Sequence[str],
    raw_root: Path,
    dataset: str = DATASET,
    fragment_days: int | None = None,
    client_version: str | None = None,
    api_version: str = "v0",
    downloaded_at_utc: str | None = None,
    record_loader: Callable[[Path], list[dict[str, Any]]] | None = None,
) -> Snapshot:
    """Descarga definiciones y barras, y archiva el snapshot sin sobrescribir."""
    raw_root.mkdir(parents=True, exist_ok=True)
    downloaded_at = downloaded_at_utc or utc_now_iso()
    temp_dir = Path(tempfile.mkdtemp(prefix=".pending-", dir=raw_root))
    try:
        definition_query = build_definition_request(start, end, dataset)
        definition_records, definition_files, definition_full = _fetch_query(
            client, definition_query, temp_dir, "definitions", fragment_days, downloaded_at
        )
        definition_set = parse_definitions(definition_records, expected_codes)
        raw_symbols: list[str] = []
        for code in expected_codes:
            for symbol in definition_set.contracts[code].raw_symbols:
                if symbol not in raw_symbols:
                    raw_symbols.append(symbol)
        bars_query = build_bars_request(start, end, raw_symbols, dataset)
        bar_records, bar_files, bars_full = _fetch_query(
            client, bars_query, temp_dir, "bars", fragment_days, downloaded_at
        )
        write_json_canonical(temp_dir / "definitions.request.json", definition_full)
        write_json_canonical(temp_dir / "bars.request.json", bars_full)
        raw = {"definitions": definition_files, "bars": bar_files}
        queries = {"definitions": definition_full, "bars": bars_full}
        snapshot_id = _snapshot_id(queries, raw)
        download = {
            "schema": DOWNLOAD_SCHEMA,
            "snapshot_id": snapshot_id,
            "downloaded_at_utc": downloaded_at,
            "client": {"package": "databento", "version": client_version},
            "api_version": api_version,
            "endpoint": "historical.timeseries.get_range",
            "dataset": dataset,
            "queries": queries,
            "raw": {
                "definitions": [_raw_file_dict(item) for item in definition_files],
                "bars": [_raw_file_dict(item) for item in bar_files],
            },
        }
        write_json_canonical(temp_dir / "download.json", download)
        target = raw_root / snapshot_id
        if target.exists():
            existing = load_snapshot(target, record_loader=record_loader)
            if existing.snapshot_id != snapshot_id:
                raise PipelineError(
                    f"El snapshot {snapshot_id} ya existe con hashes distintos"
                )
            shutil.rmtree(temp_dir, ignore_errors=True)
            return existing
        os.replace(temp_dir, target)
        moved_raw = {
            "definitions": [
                RawFile(
                    name=item.name,
                    path=target / item.name,
                    bytes=item.bytes,
                    sha256=item.sha256,
                    records=item.records,
                    downloaded_at_utc=item.downloaded_at_utc,
                )
                for item in definition_files
            ],
            "bars": [
                RawFile(
                    name=item.name,
                    path=target / item.name,
                    bytes=item.bytes,
                    sha256=item.sha256,
                    records=item.records,
                    downloaded_at_utc=item.downloaded_at_utc,
                )
                for item in bar_files
            ],
        }
        return Snapshot(
            snapshot_id=snapshot_id,
            directory=target,
            queries=queries,
            raw=moved_raw,
            download=download,
            definition_records=definition_records,
            bar_records=bar_records,
        )
    except Exception:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise


def load_snapshot(
    snapshot_dir: Path,
    *,
    record_loader: Callable[[Path], list[dict[str, Any]]] | None = None,
) -> Snapshot:
    """Carga un snapshot local verificando hashes; nunca consulta la red."""
    snapshot_dir = Path(snapshot_dir)
    download_path = snapshot_dir / "download.json"
    if not download_path.exists():
        raise PipelineError(f"No existe download.json en {snapshot_dir}")
    try:
        download = json.loads(download_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise PipelineError(f"download.json inválido en {snapshot_dir}: {exc}") from None
    queries = download.get("queries")
    raw_meta = download.get("raw")
    if not isinstance(queries, dict) or not isinstance(raw_meta, dict):
        raise PipelineError("download.json sin queries/raw")
    loader = record_loader or _read_dbn_records
    raw_files: dict[str, list[RawFile]] = {"definitions": [], "bars": []}
    records: dict[str, list[dict[str, Any]]] = {"definitions": [], "bars": []}
    for section in ("definitions", "bars"):
        entries = raw_meta.get(section)
        if not isinstance(entries, list) or not entries:
            raise PipelineError(f"download.json sin archivos crudos de {section}")
        for entry in entries:
            name = str(entry.get("name") or "")
            path = snapshot_dir / name
            if not path.exists():
                raise PipelineError(f"Falta el archivo crudo {path}")
            actual_bytes = path.stat().st_size
            actual_sha = sha256_file(path)
            if actual_bytes != int(entry.get("bytes") or -1):
                raise PipelineError(
                    f"Tamaño crudo distinto para {name}: {actual_bytes} != {entry.get('bytes')}"
                )
            if actual_sha != entry.get("sha256"):
                raise PipelineError(
                    f"SHA-256 crudo distinto para {name}: {actual_sha} != {entry.get('sha256')}"
                )
            raw_files[section].append(
                RawFile(
                    name=name,
                    path=path,
                    bytes=actual_bytes,
                    sha256=actual_sha,
                    records=int(entry.get("records") or 0),
                    downloaded_at_utc=str(entry.get("downloaded_at_utc") or ""),
                )
            )
            records[section].extend(loader(path))
    expected_id = _snapshot_id(queries, raw_files)
    if download.get("snapshot_id") != expected_id:
        raise PipelineError(
            f"snapshot_id no coincide: download.json={download.get('snapshot_id')} "
            f"calculado={expected_id}"
        )
    if re.fullmatch(r"[0-9a-f]{64}", snapshot_dir.name) and snapshot_dir.name != expected_id:
        raise PipelineError(
            f"El directorio {snapshot_dir.name} no corresponde al snapshot_id {expected_id}"
        )
    return Snapshot(
        snapshot_id=expected_id,
        directory=snapshot_dir,
        queries=queries,
        raw=raw_files,
        download=download,
        definition_records=records["definitions"],
        bar_records=records["bars"],
    )


# ---------------------------------------------------------------------------
# Aceptación P1-P12
# ---------------------------------------------------------------------------


def _acceptance_checks(
    *,
    snapshot: Snapshot,
    definition_set: DefinitionSet,
    plan: SessionPlan,
    normalization: BarNormalization,
    fill_result: FillResult,
    validation: ValidationResult,
    qa_report: dict[str, Any],
    determinism_ok: bool | None,
) -> dict[str, Any]:
    checks: dict[str, Any] = {}
    source_ok = (
        snapshot.queries["definitions"].get("dataset") == DATASET
        and snapshot.queries["definitions"].get("schema") == "definition"
        and snapshot.queries["bars"].get("schema") == "ohlcv-1m"
        and snapshot.queries["bars"].get("stype_in") == "raw_symbol"
        and snapshot.queries["definitions"].get("stype_in") == "parent"
    )
    checks["P1"] = {"ok": source_ok, "detail": "GLBX.MDP3, definition + ohlcv-1m, contratos individuales"}
    expected_count = len(definition_set.expected_codes)
    p2_ok = (
        len(definition_set.contracts) == expected_count
        and all(
            sum(1 for c in definition_set.contracts.values() if c.root == root)
            == sum(1 for code in definition_set.expected_codes if code.startswith(root))
            for root in ROOTS
        )
        and bool(plan.instrument_map)
    )
    checks["P2"] = {"ok": p2_ok, "detail": f"{expected_count} contratos, IDs mapeados por sesión"}
    roll_dates = {root: list(plan.roll_dates_by_root[root]) for root in ROOTS}
    p3_ok = (
        all(len(values) == len(plan.roll_sessions) for values in roll_dates.values())
        and len({tuple(values) for values in roll_dates.values()}) == 1
        and all(c.expiration_ns > 0 for c in definition_set.contracts.values())
    )
    checks["P3"] = {"ok": p3_ok, "detail": "expiry con timestamp y rolls iguales entre raíces"}
    p4_ok = (
        plan.counts["calendar_sessions"] == len(plan.sessions)
        and plan.counts["evaluated_sessions"] == len(plan.evaluated)
        and plan.counts["early_closes"] == len(plan.early_closes)
    )
    checks["P4"] = {"ok": p4_ok, "detail": "calendario del proyecto y cierres anticipados"}
    p5_ok = (
        len(fill_result.rows) == int(plan.counts["total_minutes"])
        and normalization.duplicates["conflicting"] == 0
        and all(
            row.high >= max(row.open, row.close) and row.low <= min(row.open, row.close)
            for row in fill_result.rows
        )
    )
    checks["P5"] = {"ok": p5_ok, "detail": "cobertura, OHLC y sin duplicados conflictivos"}
    p6_ok = (
        fill_result.stats["unfilled_gaps"] == 0
        and fill_result.stats["first_minute_missing"] == 0
        and fill_result.stats["max_consecutive"] == 1
        and fill_result.stats["filled_minutes"] <= fill_result.stats["max_allowed"]
        and Decimal(fill_result.stats["proportion"]) <= Decimal(fill_result.stats["max_proportion"])
    )
    checks["P6"] = {"ok": p6_ok, "detail": "solo minutos aislados dentro de los límites"}
    checks["P7"] = {"ok": validation.ok, "detail": "validador csv_data con puertas 6.3"}
    raw_hashes_ok = all(
        item.sha256 == sha256_file(item.path)
        for section in snapshot.raw.values()
        for item in section
    )
    checks["P8"] = {"ok": raw_hashes_ok, "detail": "manifiesto y hashes de crudos/salidas"}
    checks["P9"] = {
        "ok": bool(determinism_ok),
        "status": "PASS" if determinism_ok else "PENDING",
        "detail": (
            "orden explícito, Decimal exacto y doble ejecución verificada"
            if determinism_ok
            else "doble ejecución no verificada; usa --check-determinism"
        ),
        "verified": determinism_ok,
    }
    qa_status = str(qa_report.get("status") or "PENDING")
    checks["P10"] = {"ok": qa_status == "PASS", "status": qa_status, "detail": "QA segunda fuente"}
    checks["P11"] = {
        "ok": False,
        "status": "PENDING",
        "detail": "confirmatory.freeze/verify no se ejecuta en esta fase; no se ejecuta el holdout",
    }
    checks["P12"] = {"ok": True, "detail": "cualquier puerta fallida aborta antes de publicar"}
    return checks


# ---------------------------------------------------------------------------
# Manifiesto de procedencia
# ---------------------------------------------------------------------------


def _contract_manifest(contract: ContractDefinition, plan: SessionPlan) -> dict[str, Any]:
    return {
        "canonical_contract": contract.code,
        "root": contract.root,
        "raw_symbols": list(contract.raw_symbols),
        "instrument_ids": [group.instrument_id for group in contract.groups],
        "instrument_ids_by_session": dict(
            sorted(plan.instrument_ids_by_contract.get(contract.code, {}).items())
        ),
        "instrument_id_sequence": plan.id_sequences.get(contract.code, []),
        "expiration_ns": contract.expiration_ns,
        "expiration_utc": contract.expiration_utc,
        "expiration_et": contract.expiration_et,
        "expiration_date_utc": contract.expiration_date_utc.isoformat(),
        "expiration_date_et": contract.expiration_date_et.isoformat(),
        "expiration_precision": contract.expiration_precision,
        "expiry_date": contract.expiry_date.isoformat(),
        "activation_ns": contract.activation_ns,
        "roll_date": contract.roll_date.isoformat(),
        "min_price_increment": contract.min_price_increment,
        "currency": contract.currency,
        "exchange": contract.exchange,
        "underlying": contract.underlying,
        "contract_multiplier": contract.contract_multiplier,
        "groups": [
            {
                "instrument_id": group.instrument_id,
                "raw_symbols": list(group.raw_symbols),
                "deleted_at_ns": group.deleted_at_ns,
                "last_effective": {
                    "source_record_index": group.last_effective.source_record_index,
                    "ts_recv_ns": group.last_effective.ts_recv_ns,
                    "ts_event_ns": group.last_effective.ts_event_ns,
                    "action": group.last_effective.action,
                    "raw_symbol": group.last_effective.raw_symbol,
                    "raw_hash": group.last_effective.raw_hash,
                },
                "versions": [
                    {
                        "source_record_index": version.source_record_index,
                        "ts_recv_ns": version.ts_recv_ns,
                        "ts_event_ns": version.ts_event_ns,
                        "action": version.action,
                        "raw_symbol": version.raw_symbol,
                        "raw_hash": version.raw_hash,
                    }
                    for version in group.versions
                ],
            }
            for group in contract.groups
        ],
    }


def _sessions_manifest(plan: SessionPlan, fill_result: FillResult) -> dict[str, Any]:
    counts_by_session: dict[str, dict[str, int]] = {}
    for row in fill_result.rows:
        bucket = counts_by_session.setdefault(row.session_date.isoformat(), {})
        bucket[row.symbol] = bucket.get(row.symbol, 0) + 1
    return {
        "start": plan.start.isoformat(),
        "end": plan.end.isoformat(),
        "calendar_sessions": plan.counts["calendar_sessions"],
        "evaluated_sessions": plan.counts["evaluated_sessions"],
        "roll_sessions": plan.counts["roll_sessions"],
        "development": plan.counts["development"],
        "holdout": plan.counts["holdout"],
        "early_closes": [
            {
                "date": item.date.isoformat(),
                "close": item.close,
                "bars_per_root": item.bars_per_root,
            }
            for item in plan.early_closes
        ],
        "sessions": [day.isoformat() for day in plan.sessions],
        "evaluated": [day.isoformat() for day in plan.evaluated],
        "roll_session_dates": [day.isoformat() for day in plan.roll_sessions],
        "counts_by_session": dict(sorted(counts_by_session.items())),
    }


def _bars_manifest(normalization: BarNormalization, fill_result: FillResult) -> dict[str, Any]:
    rows_by_root = {
        root: sum(1 for row in fill_result.rows if row.symbol == root) for root in ROOTS
    }
    return {
        "rows_by_root": rows_by_root,
        "rows_total": len(fill_result.rows),
        "discarded": dict(normalization.discarded),
        "duplicates": dict(normalization.duplicates),
        "unfilled_gaps": fill_result.stats["unfilled_gaps"],
        "first_minute_missing": fill_result.stats["first_minute_missing"],
        "missing_minutes_before_fill": fill_result.stats["missing_minutes_before_fill"],
        "filled_minutes": fill_result.stats["filled_minutes"],
        "source_records": normalization.total_records,
    }


def _fills_manifest(
    fill_result: FillResult,
    *,
    path: str,
    sha256: str,
    bytes_count: int,
) -> dict[str, Any]:
    return {
        "path": path,
        "sha256": sha256,
        "bytes": bytes_count,
        "count": fill_result.stats["filled_minutes"],
        "proportion": fill_result.stats["proportion"],
        "max_allowed": fill_result.stats["max_allowed"],
        "max_proportion": fill_result.stats["max_proportion"],
        "max_consecutive": fill_result.stats["max_consecutive"],
        "minutes": [
            {
                "timestamp": format_et_timestamp(fill.ts_ns),
                "symbol": fill.symbol,
                "contract": fill.contract,
                "expiry": fill.expiry.isoformat(),
                "previous_close": format_price(fill.previous_close),
            }
            for fill in fill_result.fills
        ],
    }


def _raw_manifest(snapshot: Snapshot, root: Path) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for section in ("definitions", "bars"):
        files = [
            {
                "name": item.name,
                "path": _display_path(item.path, root),
                "bytes": item.bytes,
                "sha256": item.sha256,
                "records": item.records,
                "downloaded_at_utc": item.downloaded_at_utc,
            }
            for item in snapshot.raw[section]
        ]
        result[section] = {
            "path": _display_path(snapshot.directory, root),
            "files": files,
        }
    return result


def _validation_manifest(
    validator_report: dict[str, Any],
    *,
    path: str,
    sha256: str,
    bytes_count: int,
) -> dict[str, Any]:
    session_validation = validator_report.get("session_validation") or {}
    contracts = validator_report.get("contracts") or {}
    rolls = validator_report.get("rolls") or []
    return {
        "path": path,
        "sha256": sha256,
        "bytes": bytes_count,
        "ok": bool(validator_report.get("ok")),
        "aligned": bool(validator_report.get("aligned")),
        "dataset_id": validator_report.get("dataset_id"),
        "series_id": validator_report.get("series_id"),
        "file_hash": validator_report.get("file_hash"),
        "counts": {
            "all_sessions": len(validator_report.get("all_sessions") or []),
            "sessions": len(validator_report.get("sessions") or []),
            "contracts": sum(
                len(values) for values in contracts.values() if isinstance(values, list)
            ),
            "expiries": len(validator_report.get("contract_expiries") or {}),
            "roll_sessions": len(validator_report.get("roll_sessions") or []),
            "roll_events": sum(
                len(event.get("from") or {}) for event in rolls if isinstance(event, dict)
            ),
            "all_common_bars": validator_report.get("all_common_bars"),
            "common_bars": validator_report.get("common_bars"),
            "early_closes": len(session_validation.get("scheduled_early_close_sessions") or []),
        },
        "errors": list(validator_report.get("errors") or []),
        "warnings": list(validator_report.get("warnings") or []),
        "volatile_fields_excluded": ["manifest.mtime"],
    }


def _qa_manifest(
    qa_report: dict[str, Any],
    *,
    path: str,
    sha256: str,
    bytes_count: int,
) -> dict[str, Any]:
    return {
        "status": qa_report.get("status"),
        "path": path,
        "sha256": sha256,
        "bytes": bytes_count,
        "secondary": qa_report.get("secondary"),
        "sample": qa_report.get("sample"),
        "metrics": qa_report.get("metrics"),
        "decision": qa_report.get("decision"),
        "justification": qa_report.get("justification"),
    }


def _code_hash() -> str:
    from ..confirmatory import compute_code_hash

    code_sha, _files = compute_code_hash(BASE_DIR, [BASE_DIR / "server"])
    return code_sha


def build_provenance_manifest(
    *,
    snapshot: Snapshot,
    definition_set: DefinitionSet,
    plan: SessionPlan,
    normalization: BarNormalization,
    fill_result: FillResult,
    validator_report: dict[str, Any],
    qa_report: dict[str, Any],
    acceptance: dict[str, Any],
    root: Path,
    outputs: dict[str, dict[str, Any]],
    validator_info: dict[str, Any],
    qa_info: dict[str, Any],
    audit_info: dict[str, Any],
    created_at_utc: str | None = None,
    warnings: Sequence[dict[str, str]] = (),
) -> dict[str, Any]:
    """Construye el manifiesto ``databento-provenance-v1`` con sus hashes."""
    definitions_manifest = {
        "expected": len(definition_set.expected_codes),
        "found": len(definition_set.contracts),
        "per_root": plan.counts["contracts_per_root"],
        "contracts": list(definition_set.expected_codes),
        "selection_rules": {
            "regex": CONTRACT_RE.pattern,
            "roots": list(ROOTS),
            "quarters": ["H", "M", "U", "Z"],
            "year_normalization": "1 dígito -> 2020+d; 2 dígitos -> 2000+dd",
            "out_of_scope_quarterly": "descartado y contado, no es error",
            "grouping": "(canonical_contract, instrument_id)",
            "version_order": "(ts_recv_ns, ts_event_ns, source_record_index)",
        },
        "source_records": {
            "total": definition_set.counts["total"],
            "kept": definition_set.counts["kept"],
            "out_of_scope_quarterly": definition_set.counts["out_of_scope_quarterly"],
            "ignored_non_quarterly": definition_set.counts["ignored_non_quarterly"],
            "ignored_empty_symbol": definition_set.counts["ignored_empty_symbol"],
            "hashes": [
                {
                    "source_record_index": item["source_record_index"],
                    "raw_symbol": item["raw_symbol"],
                    "canonical_contract": item["canonical_contract"],
                    "instrument_id": item["instrument_id"],
                    "raw_hash": item["raw_hash"],
                }
                for item in definition_set.kept_records
            ],
        },
        "audit": audit_info,
    }
    manifest: dict[str, Any] = {
        "schema_version": PROVENANCE_SCHEMA,
        "snapshot_id": snapshot.snapshot_id,
        "created_at_utc": created_at_utc or utc_now_iso(),
        "pipeline": {
            "spec_version": SPEC_VERSION,
            "pipeline_version": PIPELINE_VERSION,
            "code_sha256": _code_hash(),
            "code_version": _code_hash(),
            "code_version_kind": "sha256-tree-v1",
            "python_version": platform.python_version(),
            "databento_client": (
                snapshot.download.get("client") or {}
            ).get("version"),
        },
        "source": {
            "provider": "databento",
            "dataset": snapshot.download.get("dataset"),
            "endpoint": snapshot.download.get("endpoint"),
            "definition_schema": "definition",
            "bar_schema": "ohlcv-1m",
            "encoding": "dbn",
            "compression": "zstd",
            "api_version": snapshot.download.get("api_version"),
        },
        "queries": snapshot.queries,
        "raw": _raw_manifest(snapshot, root),
        "definitions": definitions_manifest,
        "contracts": [
            _contract_manifest(definition_set.contracts[code], plan)
            for code in definition_set.expected_codes
        ],
        "rolls": {
            "by_root": {
                root_name: [day.isoformat() for day in plan.roll_dates_by_root[root_name]]
                for root_name in ROOTS
            },
            "all_by_root": {
                root_name: [day.isoformat() for day in plan.all_roll_dates_by_root[root_name]]
                for root_name in ROOTS
            },
            "equal_across_roots": True,
            "roll_sessions": [day.isoformat() for day in plan.roll_sessions],
            "excluded_sessions": [day.isoformat() for day in plan.roll_sessions],
            "roll_events": plan.counts["roll_events"],
        },
        "sessions": _sessions_manifest(plan, fill_result),
        "bars": _bars_manifest(normalization, fill_result),
        "fills": _fills_manifest(
            fill_result,
            path=outputs["fills"]["path"],
            sha256=outputs["fills"]["sha256"],
            bytes_count=outputs["fills"]["bytes"],
        ),
        "outputs": outputs,
        "validation": _validation_manifest(
            validator_report,
            path=validator_info["path"],
            sha256=validator_info["sha256"],
            bytes_count=validator_info["bytes"],
        ),
        "qa": _qa_manifest(
            qa_report,
            path=qa_info["path"],
            sha256=qa_info["sha256"],
            bytes_count=qa_info["bytes"],
        ),
        "acceptance": acceptance,
        "confirmatory": {
            "dataset_manifest_path": "reports/backtest/dataset_manifest.json",
            "required_hashes": {
                "bars_csv_sha256": outputs["bars"]["sha256"],
                "fills_csv_sha256": outputs["fills"]["sha256"],
                "databento_qa_sha256": qa_info["sha256"],
                "validator_sha256": validator_info["sha256"],
            },
            "provenance_sha256_rule": (
                "SHA-256 de los bytes de este archivo; se calcula al construir "
                "dataset_manifest.json con confirmatory_manifest_hashes()"
            ),
        },
        "hashes": {},
        "warnings": list(warnings),
    }
    content_view = copy.deepcopy(manifest)
    content_view.pop("created_at_utc", None)
    content_view["hashes"] = {}
    content_sha = sha256_bytes(canonical_json_bytes(content_view))
    manifest["hashes"]["content_sha256"] = content_sha
    manifest_view = copy.deepcopy(manifest)
    manifest_view["hashes"].pop("manifest_sha256", None)
    manifest["hashes"]["manifest_sha256"] = sha256_bytes(canonical_json_bytes(manifest_view))
    return manifest


def confirmatory_manifest_hashes(
    *,
    provenance_path: Path,
    bars_path: Path,
    fills_path: Path,
    qa_path: Path,
    validator_path: Path,
) -> dict[str, str]:
    """Hashes que el manifiesto confirmatorio debe incluir (sección 7.5)."""
    return {
        "bars_csv_sha256": sha256_file(bars_path),
        "fills_csv_sha256": sha256_file(fills_path),
        "databento_provenance_sha256": sha256_file(provenance_path),
        "databento_qa_sha256": sha256_file(qa_path),
        "validator_sha256": sha256_file(validator_path),
    }


# ---------------------------------------------------------------------------
# Orquestación
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class PipelineResult:
    snapshot: Snapshot
    definition_set: DefinitionSet
    plan: SessionPlan
    fill_result: FillResult
    validation: ValidationResult
    qa_report: dict[str, Any]
    summary: dict[str, Any]
    manifest: dict[str, Any]
    paths: dict[str, Path]
    acceptance: dict[str, Any]


def _resolve_path(root: Path, value: Path | None, default: Path) -> Path:
    if value is None:
        return (root / default).resolve()
    return value if value.is_absolute() else (root / value).resolve()


def _outputs_dict(
    *,
    root: Path,
    bars_path: Path,
    fills_path: Path,
    summary_path: Path,
    bars_sha: str,
    fills_sha: str,
    summary_sha: str,
    bars_bytes: int,
    fills_bytes: int,
    summary_bytes: int,
    rows: int,
    fills_count: int,
) -> dict[str, dict[str, Any]]:
    return {
        "bars": {
            "path": _display_path(bars_path, root),
            "bytes": bars_bytes,
            "sha256": bars_sha,
            "rows": rows,
        },
        "fills": {
            "path": _display_path(fills_path, root),
            "bytes": fills_bytes,
            "sha256": fills_sha,
            "rows": fills_count,
        },
        "summary": {
            "path": _display_path(summary_path, root),
            "bytes": summary_bytes,
            "sha256": summary_sha,
            "rows": None,
        },
    }


def _build_summary(
    *,
    snapshot: Snapshot,
    definition_set: DefinitionSet,
    plan: SessionPlan,
    normalization: BarNormalization,
    fill_result: FillResult,
    acceptance: dict[str, Any],
    qa_report: dict[str, Any],
    bars_sha: str,
    fills_sha: str,
    validator_sha: str,
    qa_sha: str,
) -> dict[str, Any]:
    return {
        "schema_version": SUMMARY_SCHEMA,
        "snapshot_id": snapshot.snapshot_id,
        "start": plan.start.isoformat(),
        "end": plan.end.isoformat(),
        "expected_contracts": len(definition_set.expected_codes),
        "contracts": [
            {
                "code": code,
                "raw_symbols": list(definition_set.contracts[code].raw_symbols),
                "expiry": definition_set.contracts[code].expiry_date.isoformat(),
                "roll_date": definition_set.contracts[code].roll_date.isoformat(),
            }
            for code in definition_set.expected_codes
        ],
        "rolls": {
            root: [day.isoformat() for day in plan.roll_dates_by_root[root]] for root in ROOTS
        },
        "sessions": {
            "calendar": plan.counts["calendar_sessions"],
            "evaluated": plan.counts["evaluated_sessions"],
            "roll_sessions": plan.counts["roll_sessions"],
            "early_closes": [
                {
                    "date": item.date.isoformat(),
                    "close": item.close,
                    "bars_per_root": item.bars_per_root,
                }
                for item in plan.early_closes
            ],
            "development": plan.counts["development"],
            "holdout": plan.counts["holdout"],
        },
        "bars": _bars_manifest(normalization, fill_result),
        "fills": {
            "count": fill_result.stats["filled_minutes"],
            "proportion": fill_result.stats["proportion"],
            "max_allowed": fill_result.stats["max_allowed"],
            "max_proportion": fill_result.stats["max_proportion"],
            "max_consecutive": fill_result.stats["max_consecutive"],
        },
        "outputs": {
            "bars_sha256": bars_sha,
            "fills_sha256": fills_sha,
            "validator_sha256": validator_sha,
            "qa_sha256": qa_sha,
        },
        "acceptance": {
            key: (value.get("ok") if isinstance(value, dict) else value)
            for key, value in acceptance.items()
        },
        "qa_status": qa_report.get("status"),
        "accepted_for_confirmatory": bool(
            acceptance.get("P10", {}).get("ok") and acceptance.get("P11", {}).get("ok")
        ),
    }


def _build_audit(
    definition_set: DefinitionSet,
    plan: SessionPlan,
) -> dict[str, Any]:
    return {
        "schema_version": AUDIT_SCHEMA,
        "expected_codes": list(definition_set.expected_codes),
        "counts": dict(definition_set.counts),
        "records": definition_set.audit_records,
        "groups": [
            {
                "canonical_contract": code,
                "instrument_id": group.instrument_id,
                "raw_symbols": list(group.raw_symbols),
                "deleted_at_ns": group.deleted_at_ns,
                "last_effective": {
                    "source_record_index": group.last_effective.source_record_index,
                    "ts_recv_ns": group.last_effective.ts_recv_ns,
                    "ts_event_ns": group.last_effective.ts_event_ns,
                    "action": group.last_effective.action,
                    "raw_symbol": group.last_effective.raw_symbol,
                    "raw_hash": group.last_effective.raw_hash,
                },
                "versions": [
                    {
                        "source_record_index": version.source_record_index,
                        "ts_recv_ns": version.ts_recv_ns,
                        "ts_event_ns": version.ts_event_ns,
                        "action": version.action,
                        "raw_symbol": version.raw_symbol,
                        "raw_hash": version.raw_hash,
                    }
                    for version in group.versions
                ],
            }
            for code in definition_set.expected_codes
            for group in definition_set.contracts[code].groups
        ],
        "instrument_ids_by_session": {
            code: dict(sorted(plan.instrument_ids_by_contract.get(code, {}).items()))
            for code in definition_set.expected_codes
        },
    }


def run_pipeline(
    *,
    start: date,
    end: date,
    root: Path | None = None,
    raw_root: Path | None = None,
    out: Path | None = None,
    fills_out: Path | None = None,
    summary_out: Path | None = None,
    validator_out: Path | None = None,
    provenance_out: Path | None = None,
    qa_out: Path | None = None,
    audit_out: Path | None = None,
    expected_codes: Sequence[str] | None = None,
    dataset: str = DATASET,
    api_key_env: str = "DATABENTO_API_KEY",
    client: Any | None = None,
    snapshot_id: str | None = None,
    fragment_days: int | None = None,
    dev_end: date | None = None,
    allow_overwrite: bool = False,
    check_determinism: bool = False,
    max_flat_filled_bars: int = MAX_FLAT_FILLED_BARS,
    max_fill_proportion: Decimal = MAX_FILL_PROPORTION,
    qa_secondary: Path | None = None,
    qa_secondary_meta: dict[str, Any] | None = None,
    qa_timestamp_mode: str = "start",
    record_loader: Callable[[Path], list[dict[str, Any]]] | None = None,
    client_version: str | None = None,
) -> PipelineResult:
    """Ejecuta el pipeline completo y publica las salidas solo si pasan las puertas."""
    if start > end:
        raise PipelineError("start no puede ser posterior a end")
    if not is_trading_day(start):
        raise PipelineError(f"{start.isoformat()} no es una sesión de trading")
    if not is_trading_day(end):
        raise PipelineError(f"{end.isoformat()} no es una sesión de trading")
    root_path = (root or BASE_DIR).resolve()
    raw_root_path = _resolve_path(root_path, raw_root, DEFAULT_RAW_ROOT)
    final_paths = {
        "bars": _resolve_path(root_path, out, DEFAULT_OUT),
        "fills": _resolve_path(
            root_path,
            fills_out,
            DEFAULT_OUT.with_name(DEFAULT_OUT.stem + "_fills.csv"),
        ),
        "summary": _resolve_path(
            root_path,
            summary_out,
            DEFAULT_OUT.with_name(DEFAULT_OUT.stem + "_summary.json"),
        ),
        "validator": _resolve_path(root_path, validator_out, DEFAULT_VALIDATOR_OUT),
        "provenance": _resolve_path(root_path, provenance_out, DEFAULT_PROVENANCE_OUT),
        "qa": _resolve_path(root_path, qa_out, DEFAULT_QA_OUT),
        "audit": _resolve_path(root_path, audit_out, DEFAULT_AUDIT_OUT),
    }
    if not allow_overwrite:
        existing = [path for path in final_paths.values() if path.exists()]
        if existing:
            raise PipelineError(
                "La salida final ya existe y no se sobrescribe silenciosamente: "
                + ", ".join(str(path) for path in existing)
            )
    codes = tuple(expected_codes) if expected_codes is not None else expected_contracts_for_range(start, end)
    if snapshot_id is not None:
        snapshot = load_snapshot(raw_root_path / snapshot_id, record_loader=record_loader)
        expected_definition = build_definition_request(start, end, dataset)
        expected_bars = build_bars_request(start, end, ["x"], dataset)
        if (
            snapshot.queries["definitions"].get("start") != expected_definition["start"]
            or snapshot.queries["definitions"].get("end") != expected_definition["end"]
            or snapshot.queries["bars"].get("start") != expected_bars["start"]
            or snapshot.queries["bars"].get("end") != expected_bars["end"]
        ):
            raise PipelineError("El snapshot no corresponde a la ventana solicitada")
    else:
        if client is None:
            api_key = os.environ.get(api_key_env, "").strip()
            if not api_key:
                raise PipelineError(
                    f"Falta {api_key_env}. Exporta la clave de Databento o usa --snapshot-id."
                )
            db = _import_databento()
            client = db.Historical(api_key)
        snapshot = download_snapshot(
            client,
            start=start,
            end=end,
            expected_codes=codes,
            raw_root=raw_root_path,
            dataset=dataset,
            fragment_days=fragment_days,
            client_version=client_version or _databento_client_version(),
            downloaded_at_utc=utc_now_iso(),
            record_loader=record_loader,
        )
    if allow_overwrite and final_paths["provenance"].exists():
        try:
            existing_manifest = json.loads(
                final_paths["provenance"].read_text(encoding="utf-8")
            )
        except (OSError, ValueError):
            existing_manifest = {}
        if (
            existing_manifest.get("snapshot_id") == snapshot.snapshot_id
            and (existing_manifest.get("pipeline") or {}).get("pipeline_version")
            == PIPELINE_VERSION
        ):
            raise PipelineError(
                "Mismo snapshot y misma versión del pipeline: no se sobrescribe; "
                "usa --check-determinism para verificar P9"
            )
    definition_set = parse_definitions(snapshot.definition_records, codes)
    plan = build_session_plan(definition_set, start, end, dev_end=dev_end)
    normalization = normalize_bars(snapshot.bar_records, definition_set, plan, start, end)
    fill_result = fill_isolated_minutes(
        normalization,
        plan,
        max_flat=max_flat_filled_bars,
        max_proportion=max_fill_proportion,
    )
    for path in final_paths.values():
        path.parent.mkdir(parents=True, exist_ok=True)
    temp_dir = Path(tempfile.mkdtemp(prefix=".pipeline-", dir=final_paths["bars"].parent))
    try:
        temp_csv = temp_dir / "bars.csv"
        temp_fills = temp_dir / "fills.csv"
        write_bars_csv(temp_csv, fill_result.rows)
        write_fills_csv(temp_fills, fill_result.fills)
        validation = validate_csv(
            temp_csv,
            plan,
            codes,
            expected_roll_sessions=int(plan.counts["roll_sessions"]),
            expected_roll_events=int(plan.counts["roll_events"]),
            expected_early_closes=int(plan.counts["early_closes"]),
        )
        if not validation.ok:
            failed = [item for item in validation.checks if not item["ok"]]
            detail = "; ".join(
                f"{item['name']} (esperado={item['expected']!r}, actual={item['actual']!r})"
                for item in failed[:8]
            )
            raise PipelineError(f"El CSV no pasó la validación: {detail}")
        validator_report = normalize_validator_report(
            validation.report, final_csv_path=final_paths["bars"], root=root_path
        )
        temp_validator = temp_dir / "validator.json"
        write_json_canonical(temp_validator, validator_report)
        validator_sha = sha256_file(temp_validator)
        validator_bytes = temp_validator.stat().st_size
        audit = _build_audit(definition_set, plan)
        temp_audit = temp_dir / "audit.json"
        write_json_canonical(temp_audit, audit)
        audit_sha = sha256_file(temp_audit)
        audit_bytes = temp_audit.stat().st_size
        bars_sha = sha256_file(temp_csv)
        fills_sha = sha256_file(temp_fills)
        bars_bytes = temp_csv.stat().st_size
        fills_bytes = temp_fills.stat().st_size
        sample = select_qa_sample(
            plan.sessions,
            plan.roll_sessions,
            [item.date for item in plan.early_closes],
            seed=DEFAULT_QA_SEED,
        )
        primary_meta = qa_primary_meta(
            bars_path=_display_path(final_paths["bars"], root_path),
            bars_sha256=bars_sha,
            fills_path=_display_path(final_paths["fills"], root_path),
            fills_sha256=fills_sha,
        )
        if qa_secondary is None:
            qa_report = build_qa_pending_report(
                primary_bars_path=primary_meta["bars_path"],
                primary_bars_sha256=bars_sha,
                primary_fills_path=primary_meta["fills_path"],
                primary_fills_sha256=fills_sha,
                sample=sample,
                snapshot_id=snapshot.snapshot_id,
            )
        else:
            secondary_rows = normalize_secondary_csv(
                qa_secondary, timestamp_mode=qa_timestamp_mode
            )
            primary_rows: list[QaBar] = [
                qa_bar_from_row(
                    {
                        "ts_ns": row.ts_ns,
                        "session_date": row.session_date.isoformat(),
                        "minute": row.minute,
                        "symbol": row.symbol,
                        "open": row.open,
                        "high": row.high,
                        "low": row.low,
                        "close": row.close,
                        "volume": row.volume,
                        "contract": row.contract,
                        "expiry": row.expiry.isoformat(),
                    }
                )
                for row in fill_result.rows
            ]
            primary_fills = fill_keys_from_rows(
                [
                    {
                        "ts_ns": fill.ts_ns,
                        "symbol": fill.symbol,
                        "contract": fill.contract,
                        "expiry": fill.expiry.isoformat(),
                        "previous_close": format_price(fill.previous_close),
                    }
                    for fill in fill_result.fills
                ]
            )
            meta = build_qa_secondary_meta(
                source=str((qa_secondary_meta or {}).get("source") or ""),
                version=str((qa_secondary_meta or {}).get("version") or ""),
                raw_sha256=str((qa_secondary_meta or {}).get("raw_sha256") or ""),
                downloaded_at_utc=str((qa_secondary_meta or {}).get("downloaded_at_utc") or ""),
                path=_display_path(qa_secondary, root_path),
                timestamp_mode=qa_timestamp_mode,
            )
            tick_by_contract: dict[str, Decimal] = {}
            for code, contract in definition_set.contracts.items():
                if contract.min_price_increment and contract.min_price_increment > 0:
                    tick_by_contract[code] = Decimal(contract.min_price_increment) / Decimal(
                        PRICE_SCALE
                    )
            qa_report = evaluate_qa(
                primary_rows=primary_rows,
                primary_fills=primary_fills,
                secondary_rows=secondary_rows,
                sample=sample,
                roll_sessions=plan.roll_sessions,
                early_closes=[item.date for item in plan.early_closes],
                primary_meta=primary_meta,
                secondary_meta=meta,
                tick_by_contract=tick_by_contract,
            )
            if qa_report.get("status") == "FAIL":
                raise PipelineError(
                    "QA FAIL: "
                    + str(qa_report.get("justification") or "revisa databento_qa.json")
                )
        temp_qa = temp_dir / "qa.json"
        write_json_canonical(temp_qa, qa_report)
        qa_sha = sha256_file(temp_qa)
        qa_bytes = temp_qa.stat().st_size
        acceptance = _acceptance_checks(
            snapshot=snapshot,
            definition_set=definition_set,
            plan=plan,
            normalization=normalization,
            fill_result=fill_result,
            validation=validation,
            qa_report=qa_report,
            determinism_ok=True if check_determinism else None,
        )
        hard_failed = [
            key
            for key in ("P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "P12")
            if not acceptance[key]["ok"]
        ]
        if hard_failed:
            raise PipelineError("Puertas duras fallidas: " + ", ".join(hard_failed))
        summary = _build_summary(
            snapshot=snapshot,
            definition_set=definition_set,
            plan=plan,
            normalization=normalization,
            fill_result=fill_result,
            acceptance=acceptance,
            qa_report=qa_report,
            bars_sha=bars_sha,
            fills_sha=fills_sha,
            validator_sha=validator_sha,
            qa_sha=qa_sha,
        )
        temp_summary = temp_dir / "summary.json"
        write_json_canonical(temp_summary, summary)
        summary_sha = sha256_file(temp_summary)
        summary_bytes = temp_summary.stat().st_size
        outputs = _outputs_dict(
            root=root_path,
            bars_path=final_paths["bars"],
            fills_path=final_paths["fills"],
            summary_path=final_paths["summary"],
            bars_sha=bars_sha,
            fills_sha=fills_sha,
            summary_sha=summary_sha,
            bars_bytes=bars_bytes,
            fills_bytes=fills_bytes,
            summary_bytes=summary_bytes,
            rows=len(fill_result.rows),
            fills_count=len(fill_result.fills),
        )
        validator_info = {
            "path": _display_path(final_paths["validator"], root_path),
            "sha256": validator_sha,
            "bytes": validator_bytes,
        }
        qa_info = {
            "path": _display_path(final_paths["qa"], root_path),
            "sha256": qa_sha,
            "bytes": qa_bytes,
        }
        audit_info = {
            "path": _display_path(final_paths["audit"], root_path),
            "sha256": audit_sha,
            "bytes": audit_bytes,
        }
        warnings = list(plan.warnings)
        warnings.append(
            {
                "code": "STYPE_OUT_INSTRUMENT_ID",
                "context": (
                    "Databento solo admite stype_out=instrument_id para stype_in=parent "
                    "y stype_in=raw_symbol; el raw_symbol se lee de cada registro "
                    "(symbol_field=raw_symbol)."
                ),
            }
        )
        manifest = build_provenance_manifest(
            snapshot=snapshot,
            definition_set=definition_set,
            plan=plan,
            normalization=normalization,
            fill_result=fill_result,
            validator_report=validator_report,
            qa_report=qa_report,
            acceptance=acceptance,
            root=root_path,
            outputs=outputs,
            validator_info=validator_info,
            qa_info=qa_info,
            audit_info=audit_info,
            warnings=warnings,
        )
        temp_provenance = temp_dir / "provenance.json"
        write_json_canonical(temp_provenance, manifest)
        if check_determinism:
            snapshot_again = load_snapshot(snapshot.directory, record_loader=record_loader)
            definition_again = parse_definitions(snapshot_again.definition_records, codes)
            plan_again = build_session_plan(definition_again, start, end, dev_end=dev_end)
            normalization_again = normalize_bars(
                snapshot_again.bar_records, definition_again, plan_again, start, end
            )
            fill_again = fill_isolated_minutes(
                normalization_again,
                plan_again,
                max_flat=max_flat_filled_bars,
                max_proportion=max_fill_proportion,
            )
            temp_csv_again = temp_dir / "bars_again.csv"
            temp_fills_again = temp_dir / "fills_again.csv"
            write_bars_csv(temp_csv_again, fill_again.rows)
            write_fills_csv(temp_fills_again, fill_again.fills)
            if (
                sha256_file(temp_csv_again) != bars_sha
                or sha256_file(temp_fills_again) != fills_sha
            ):
                raise PipelineError("P9: la segunda ejecución produjo CSV/fills distintos")
            validation_again = validate_csv(
                temp_csv_again,
                plan_again,
                codes,
                expected_roll_sessions=int(plan_again.counts["roll_sessions"]),
                expected_roll_events=int(plan_again.counts["roll_events"]),
                expected_early_closes=int(plan_again.counts["early_closes"]),
            )
            if not validation_again.ok:
                raise PipelineError("P9: la segunda ejecución no pasó la validación")
            validator_again = normalize_validator_report(
                validation_again.report, final_csv_path=final_paths["bars"], root=root_path
            )
            temp_validator_again = temp_dir / "validator_again.json"
            write_json_canonical(temp_validator_again, validator_again)
            if sha256_file(temp_validator_again) != validator_sha:
                raise PipelineError("P9: el informe del validador cambió entre ejecuciones")
            summary_again = _build_summary(
                snapshot=snapshot_again,
                definition_set=definition_again,
                plan=plan_again,
                normalization=normalization_again,
                fill_result=fill_again,
                acceptance=acceptance,
                qa_report=qa_report,
                bars_sha=bars_sha,
                fills_sha=fills_sha,
                validator_sha=validator_sha,
                qa_sha=qa_sha,
            )
            temp_summary_again = temp_dir / "summary_again.json"
            write_json_canonical(temp_summary_again, summary_again)
            if sha256_file(temp_summary_again) != summary_sha:
                raise PipelineError("P9: el summary cambió entre ejecuciones")
            manifest_again = build_provenance_manifest(
                snapshot=snapshot_again,
                definition_set=definition_again,
                plan=plan_again,
                normalization=normalization_again,
                fill_result=fill_again,
                validator_report=validator_again,
                qa_report=qa_report,
                acceptance=acceptance,
                root=root_path,
                outputs=outputs,
                validator_info=validator_info,
                qa_info=qa_info,
                audit_info=audit_info,
                warnings=warnings,
            )
            if (
                manifest_again["hashes"]["content_sha256"]
                != manifest["hashes"]["content_sha256"]
            ):
                raise PipelineError("P9: content_sha256 distinto entre ejecuciones")
        os.replace(temp_csv, final_paths["bars"])
        os.replace(temp_fills, final_paths["fills"])
        os.replace(temp_summary, final_paths["summary"])
        os.replace(temp_validator, final_paths["validator"])
        os.replace(temp_audit, final_paths["audit"])
        os.replace(temp_qa, final_paths["qa"])
        os.replace(temp_provenance, final_paths["provenance"])
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)
    return PipelineResult(
        snapshot=snapshot,
        definition_set=definition_set,
        plan=plan,
        fill_result=fill_result,
        validation=validation,
        qa_report=qa_report,
        summary=summary,
        manifest=manifest,
        paths=final_paths,
        acceptance=acceptance,
    )


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _end_for_evaluated_sessions(start: date, count: int) -> date:
    if count <= 0:
        raise PipelineError("--evaluated-sessions debe ser positivo")
    items = _quarterly_contracts(start.year - 1, start.year + 4)
    roll_dates = {item[3] for item in items}
    day = start
    seen = 0
    last = start
    while seen < count:
        if is_trading_day(day):
            last = day
            if day not in roll_dates:
                seen += 1
        day += timedelta(days=1)
    return last


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Pipeline determinista de Databento: descarga definition + ohlcv-1m, "
            "normaliza a ET, rellena minutos aislados, valida con csv_data y "
            "emite el manifiesto de procedencia."
        )
    )
    parser.add_argument("--start", type=date.fromisoformat, default=DEFAULT_START)
    parser.add_argument("--end", type=date.fromisoformat, default=None)
    parser.add_argument(
        "--evaluated-sessions",
        type=int,
        default=None,
        help=(
            "Calcula --end a partir de --start contando sesiones evaluadas "
            "(sin rolls). Para H-RETR33 usa 335 con --start 2027-01-04."
        ),
    )
    parser.add_argument("--dev-end", type=date.fromisoformat, default=None)
    parser.add_argument("--dataset", default=DATASET)
    parser.add_argument("--api-key-env", default="DATABENTO_API_KEY")
    parser.add_argument("--snapshot-id", default=None)
    parser.add_argument("--raw-root", type=Path, default=None)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--fills-out", type=Path, default=None)
    parser.add_argument("--summary", type=Path, default=None)
    parser.add_argument("--validator-out", type=Path, default=None)
    parser.add_argument("--provenance-out", type=Path, default=None)
    parser.add_argument("--qa-out", type=Path, default=None)
    parser.add_argument("--audit-out", type=Path, default=None)
    parser.add_argument("--fragment-days", type=int, default=None)
    parser.add_argument("--allow-overwrite", action="store_true")
    parser.add_argument("--check-determinism", action="store_true")
    parser.add_argument("--qa-secondary", type=Path, default=None)
    parser.add_argument("--qa-source", default=None)
    parser.add_argument("--qa-version", default=None)
    parser.add_argument("--qa-raw-sha256", default=None)
    parser.add_argument("--qa-downloaded-at", default=None)
    parser.add_argument(
        "--qa-timestamp-mode",
        choices=["start", "close"],
        default="start",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    start: date = args.start
    if args.end is not None and args.evaluated_sessions is not None:
        parser.error("usa --end o --evaluated-sessions, no ambos")
    if args.evaluated_sessions is not None:
        try:
            end = _end_for_evaluated_sessions(start, args.evaluated_sessions)
        except PipelineError as exc:
            parser.error(str(exc))
    elif args.end is not None:
        end = args.end
    elif start == DEFAULT_START:
        end = DEFAULT_END
    else:
        parser.error("indica --end o --evaluated-sessions")
    if args.snapshot_id is None:
        api_key = os.environ.get(args.api_key_env, "").strip()
        if not api_key:
            raise SystemExit(
                f"Falta {args.api_key_env}. Exporta la clave de Databento o usa "
                "--snapshot-id para reprocesar un snapshot local."
            )
    qa_meta: dict[str, Any] | None = None
    if args.qa_secondary is not None:
        qa_meta = {
            "source": args.qa_source,
            "version": args.qa_version,
            "raw_sha256": args.qa_raw_sha256,
            "downloaded_at_utc": args.qa_downloaded_at,
        }
    try:
        result = run_pipeline(
            start=start,
            end=end,
            raw_root=args.raw_root,
            out=args.out,
            fills_out=args.fills_out,
            summary_out=args.summary,
            validator_out=args.validator_out,
            provenance_out=args.provenance_out,
            qa_out=args.qa_out,
            audit_out=args.audit_out,
            dataset=args.dataset,
            api_key_env=args.api_key_env,
            snapshot_id=args.snapshot_id,
            fragment_days=args.fragment_days,
            dev_end=args.dev_end,
            allow_overwrite=args.allow_overwrite,
            check_determinism=args.check_determinism,
            qa_secondary=args.qa_secondary,
            qa_secondary_meta=qa_meta,
            qa_timestamp_mode=args.qa_timestamp_mode,
        )
    except PipelineError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(
        f"Snapshot: {result.snapshot.snapshot_id} | contratos: "
        f"{len(result.definition_set.contracts)} | sesiones: "
        f"{result.plan.counts['calendar_sessions']} calendario / "
        f"{result.plan.counts['evaluated_sessions']} evaluadas | filas: "
        f"{len(result.fill_result.rows)} | rellenos: "
        f"{len(result.fill_result.fills)} ({result.fill_result.stats['proportion']})"
    )
    print(f"CSV: {result.paths['bars']}")
    print(f"Rellenos: {result.paths['fills']}")
    print(f"Resumen: {result.paths['summary']}")
    print(f"Validador: {result.paths['validator']}")
    print(f"Procedencia: {result.paths['provenance']}")
    print(f"QA: {result.paths['qa']} ({result.qa_report.get('status')})")
    if result.qa_report.get("status") != "PASS":
        print(
            "Aviso: qa.status != PASS; el dataset no se acepta para el backtest "
            "confirmatorio hasta completar la QA contra una segunda fuente."
        )
    return 0


if __name__ == "__main__":  # pragma: no cover - CLI
    raise SystemExit(main())
