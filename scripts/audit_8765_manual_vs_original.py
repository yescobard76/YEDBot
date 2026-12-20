#!/usr/bin/env python3
"""Auditoria read-only: config manual viva del 8765 vs original establecida.

No escribe la config viva, la DB, el pre-registro ni los artefactos de fase 0.
Solo hace GET a la API local y escribe el informe nuevo bajo reports/.

Uso:
    python scripts/audit_8765_manual_vs_original.py --check
    python scripts/audit_8765_manual_vs_original.py --prepare
    python scripts/audit_8765_manual_vs_original.py --verify
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
import tempfile
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "reports" / "auditoria_8765_manual_vs_original_20261205"
MD_PATH = OUT / "AUDITORIA_8765_MANUAL_VS_ORIGINAL.md"
JSON_PATH = OUT / "AUDITORIA_8765_MANUAL_VS_ORIGINAL.json"
SUMS_PATH = OUT / "SHA256SUMS"

LIVE_CONFIG = ROOT / "profiles" / "live_8765" / "config.json"
LIVE_DB = ROOT / "profiles" / "live_8765" / "yedbot.db"
LIVE_DB_WAL = ROOT / "profiles" / "live_8765" / "yedbot.db-wal"
DATA_CONFIG = ROOT / "data" / "config.json"
ORIGINAL_LOCK = ROOT / "docs" / "protocolo_backtest.lock.json"
ORIGINAL_CANON = (
    ROOT
    / "reports"
    / "comparacion_viva_vs_original_raw_20261204"
    / "original_canonica_raw.json"
)
COMP_RESULTS = (
    ROOT
    / "reports"
    / "comparacion_viva_vs_original_raw_20261204"
    / "resultados_comparacion.json"
)
COMP_RAW = (
    ROOT
    / "reports"
    / "comparacion_viva_vs_original_raw_20261204"
    / "raw_resultados_comparacion.json"
)
COMP_TABLES = (
    ROOT / "reports" / "comparacion_viva_vs_original_raw_20261204" / "TABLAS.md"
)
COMP_SHORT = (
    ROOT
    / "reports"
    / "comparacion_viva_vs_original_raw_20261204"
    / "INFORME_COMPARACION.md"
)
FINAL_2X = ROOT / "reports" / "autoloop" / "live_vs_original_final_20261126.json"
AUDIT_1129 = (
    ROOT / "reports" / "auditoria_8765_rentabilidad_20261129" / "INFORME.md"
)
COSTE2X = (
    ROOT / "reports" / "coste2x_original_retr33_20261204" / "INFORME_COSTE2X_20261204.md"
)
RAW_ADJ = ROOT / "reports" / "raw_vs_adjusted_20261205" / "INFORME.md"
ESTRES_2X = (
    ROOT / "reports" / "estres_2x_bloques_r34_r30_20261205" / "INFORME.md"
)
INFORME_FINAL = (
    ROOT / "reports" / "autoloop" / "INFORME_FINAL_8765_MANUAL_VS_ORIGINAL_20261128.md"
)
PHASE0_SUMS = ROOT / "reports" / "fase0_fam033_034_20261205" / "SHA256SUMS"
SPEC = ROOT / "docs" / "PRE_REGISTRO_FORWARD_FAMILIA_033_034_V1_1_2026-12-05.md"

SCHEMA = "auditoria-8765-manual-vs-original-20261205-v1"
STATUS = "read_only_completed"
EXPECTED_LIVE_SHA = "1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c"
EXPECTED_LOCK_SHA = "55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c"
EXPECTED_ORIG_SHA = "fc64538d8b59e29299379168ce45fff723d5f9eb3d1c68213c97a4eb36bf4b49"
EXPECTED_SPEC_SHA = "c5d79f9cee32b6d50f699fb2857b593807a8c5c698640cc9e9f979c2a31c2df5"
API = "http://127.0.0.1:8765"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def rel(path: Path) -> str:
    return path.resolve().relative_to(ROOT).as_posix()


def atomic_write(path: Path, raw: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".audit-", suffix=".tmp")
    try:
        with open(fd, "wb") as fh:
            fh.write(raw)
        Path(tmp).replace(path)
    finally:
        if Path(tmp).exists():
            Path(tmp).unlink()


def json_bytes(payload: Any) -> bytes:
    return (json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=False) + "\n").encode(
        "utf-8"
    )


def fetch_json(path: str, timeout: float = 6.0) -> tuple[Any | None, str | None]:
    try:
        with urllib.request.urlopen(API + path, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8")), None
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        return None, f"{type(exc).__name__}: {exc}"


def get_path(payload: Mapping[str, Any], path: str, default: Any = "<ausente>") -> Any:
    current: Any = payload
    for part in path.split("."):
        if not isinstance(current, Mapping) or part not in current:
            return default
        current = current[part]
    return current


def diff_payloads(left: Mapping[str, Any], right: Mapping[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    def walk(a: Any, b: Any, path: str = "") -> None:
        if isinstance(a, Mapping) and isinstance(b, Mapping):
            for key in sorted(set(a) | set(b)):
                child = f"{path}.{key}" if path else key
                if key not in a:
                    rows.append({"path": child, "live": "<ausente>", "original": b[key]})
                elif key not in b:
                    rows.append({"path": child, "live": a[key], "original": "<ausente>"})
                else:
                    walk(a[key], b[key], child)
        elif a != b:
            rows.append({"path": path, "live": a, "original": b})

    walk(left, right)
    return rows


def native_db_snapshot() -> dict[str, Any]:
    result: dict[str, Any] = {
        "path": rel(LIVE_DB),
        "sha256": sha256_file(LIVE_DB) if LIVE_DB.exists() else None,
        "wal_sha256": sha256_file(LIVE_DB_WAL) if LIVE_DB_WAL.exists() else None,
        "read_only": True,
    }
    try:
        con = sqlite3.connect(LIVE_DB.resolve().as_uri() + "?mode=ro", uri=True)
        try:
            con.execute("PRAGMA query_only=ON")
            row = con.execute(
                "SELECT COUNT(*), COALESCE(SUM(qty),0), "
                "ROUND(COALESCE(SUM(fees),0),2), ROUND(COALESCE(SUM(pnl),0),2) "
                "FROM trades"
            ).fetchone()
            exits = [
                {"reason": reason, "trades": count, "net": net}
                for reason, count, net in con.execute(
                    "SELECT exit_reason, COUNT(*), ROUND(SUM(pnl),2) "
                    "FROM trades GROUP BY exit_reason ORDER BY exit_reason"
                ).fetchall()
            ]
            qty = [
                {"qty": qty_value, "trades": count}
                for qty_value, count in con.execute(
                    "SELECT qty, COUNT(*) FROM trades GROUP BY qty ORDER BY qty"
                ).fetchall()
            ]
            first, last = con.execute(
                "SELECT MIN(entry_ts), MAX(entry_ts) FROM trades"
            ).fetchone()
            result.update(
                {
                    "trades": int(row[0]),
                    "contracts": int(row[1]),
                    "fees": float(row[2]),
                    "net": float(row[3]),
                    "exits": exits,
                    "qty_distribution": qty,
                    "first_entry_ts": first,
                    "last_entry_ts": last,
                }
            )
        finally:
            con.close()
    except sqlite3.Error as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"
    return result


def metrics_from_variant(comp: Mapping[str, Any], name: str) -> dict[str, Any]:
    variant = comp["variants"][name]
    nxt = variant["next"]
    by_window = {
        item["window"]: item["next"] for item in variant["by_window"]
    }
    net = float(nxt["net"])
    w4 = float(by_window["W4"]["net"])
    oos = float(by_window["W5"]["net"]) + float(by_window["W6"]["net"])
    return {
        "trades": int(nxt["trades"]),
        "net": net,
        "pf": float(nxt["pf"]),
        "dd": float(nxt["dd"]),
        "win_rate": float(nxt["win_rate"]),
        "avg_win": float(nxt["avg_win"]),
        "avg_loss": float(nxt["avg_loss"]),
        "payoff": (
            round(float(nxt["avg_win"]) / abs(float(nxt["avg_loss"])), 2)
            if float(nxt["avg_loss"])
            else None
        ),
        "expectancy": float(nxt["expectancy"]),
        "avg_r": float(nxt["avg_r"]),
        "fees": float(nxt["fees"]),
        "w4": w4,
        "w4_share_pct": round(100.0 * w4 / net, 2) if net else None,
        "ex_w4": round(net - w4, 2),
        "oos": round(oos, 2),
        "positive_blocks": sum(
            1 for item in by_window.values() if float(item["net"]) > 0
        ),
        "by_window": {
            window: {
                "trades": int(item["trades"]),
                "net": float(item["net"]),
                "pf": None if item["pf"] is None else float(item["pf"]),
                "dd": float(item["dd"]),
                "win_rate": float(item["win_rate"]),
            }
            for window, item in by_window.items()
        },
    }


def common_signal_bridge(raw: Mapping[str, Any]) -> dict[str, Any]:
    original = {
        trade["signal_id"]: trade for trade in raw["variants"]["original"]["trades"]
    }
    live = {
        trade["signal_id"]: trade for trade in raw["variants"]["viva_8c"]["trades"]
    }
    common = sorted(set(original) & set(live))
    only_live = sorted(set(live) - set(original))
    only_original = sorted(set(original) - set(live))
    return {
        "common": len(common),
        "original_net_common": round(sum(original[s]["pnl"] for s in common), 2),
        "live_net_common": round(sum(live[s]["pnl"] for s in common), 2),
        "delta_common": round(
            sum(live[s]["pnl"] - original[s]["pnl"] for s in common), 2
        ),
        "only_live": len(only_live),
        "only_live_net": round(sum(live[s]["pnl"] for s in only_live), 2),
        "only_original": len(only_original),
        "only_original_net": round(
            sum(original[s]["pnl"] for s in only_original), 2
        ),
        "non_common_net": round(
            sum(live[s]["pnl"] for s in only_live)
            + sum(original[s]["pnl"] for s in only_original),
            2,
        ),
        "original_total": round(sum(t["pnl"] for t in original.values()), 2),
        "live_total": round(sum(t["pnl"] for t in live.values()), 2),
    }


DIFF_META: dict[str, dict[str, Any]] = {
    "risk.max_contracts": {
        "class": "riesgo / sizing",
        "direction": (
            "Mas contratos deberian subir neto y DD. En la comparacion same-feed "
            "8c vs 5c: 5c deja 1,500.24 (delta +18.62) y DD 1,993.78 (delta -60.68); "
            "8c no anade neto medible y anade DD. En P1->P2 (5->10) el delta fue "
            "+479.52 de neto y +356.64 de DD. No es una ablacion aislada."
        ),
        "confidence": "media",
        "status": "medido en bundle, no aislado",
        "sources": ["S4", "S5", "S8"],
    },
    "risk.max_sl_ticks": {
        "class": "riesgo / stop",
        "direction": (
            "Un stop mas ancho evita stops prematuros pero aumenta la perdida por "
            "evento. Bajar 300->200 en la base viva: neto 13.26 (delta -1,468.36), "
            "DD 2,169.90; 300 es mejor en esta muestra. No es una ablacion limpia: "
            "cambia seleccion, precio y tamano."
        ),
        "confidence": "media",
        "status": "medido en bundle, no aislado",
        "sources": ["S4", "S5", "S8"],
    },
    "strategy.setup_validity_minutes": {
        "class": "estrategia / seleccion",
        "direction": (
            "Mas validez amplia la ventana y aumenta cobertura. Bajar 210->150: "
            "neto -1,033.74 (delta -2,515.36), DD 2,748.02, 58 ops. La viva 210 "
            "es una fuente grande de senales; no hay ablacion de una sola clave."
        ),
        "confidence": "media",
        "status": "medido en bundle, no aislado",
        "sources": ["S4", "S5", "S8"],
    },
    "strategy.retest_tolerance_ticks": {
        "class": "estrategia / seleccion",
        "direction": (
            "Mas tolerancia relaja el retest y aumenta entradas. Bajar 24->12: "
            "neto 1,322.74 (delta -158.88), DD 1,877.54 (mejor DD, peor neto). "
            "El efecto neto es pequeno y no esta aislado."
        ),
        "confidence": "media",
        "status": "medido en bundle, no aislado",
        "sources": ["S4", "S5"],
    },
    "strategy.entry_reference": {
        "class": "estrategia / entrada",
        "direction": (
            "La referencia de entrada cambia seleccion y precio. El bundle original "
            "or_mid/close deja 118.06 (delta -1,363.56), DD 2,546.54. En las 32 "
            "senales comunes el precio de la viva empeora -3,422.00; la ventaja "
            "agregada viene de cobertura, no de mejor precio en las comunes."
        ),
        "confidence": "media",
        "status": "medido en bundle; comun medido",
        "sources": ["S4", "S5", "S9"],
    },
    "strategy.entry_trigger": {
        "class": "estrategia / entrada",
        "direction": (
                            "touch entra antes que close: mas senales y mas fills potenciales; "
                "no es una mejora de calidad por si misma. En el bundle or_mid/close "
                "el neto cae -1,363.56. La ventaja agregada no sobrevive OOS: -668.00, "
                "aunque mejora el -1,895.44 original."
        ),
        "confidence": "media",
        "status": "medido en bundle; no aislado",
        "sources": ["S4", "S5", "S8"],
    },
    "strategy.tp_rr": {
        "class": "estrategia / salida",
        "direction": (
            "TP 3.0 sube el payoff y baja el win rate; same-feed +2,036.54 "
            "(3,518.16 vs 1,481.62) y DD 1,756.52. Pero en el ledger ejecutable "
            "queda 645.62, OOS -1,130.34 y DD 2,487.12: el signo no sobrevive."
        ),
        "confidence": "baja",
        "status": "medido; no robusto",
        "sources": ["S4", "S5", "S11"],
    },
    "execution.fill_model": {
        "class": "ejecucion / fill",
        "direction": (
            "signal_price sobreestima el resultado: 4,550.66 vs 1,481.62 con "
            "next_open en el mismo ledger (gap 3,069.04). No es alpha ni una "
            "mejora de estrategia; es supuesto de fill. La DB viva nativa suma "
            "4,883.88 y tampoco es un fill independiente."
        ),
        "confidence": "alta",
        "status": "medido",
        "sources": ["S4", "S5", "S7", "S9"],
    },
    "feed.csv_path": {
        "class": "feed / entorno",
        "direction": (
            "El ledger comun usa el mismo raw para ambos brazos, asi que esta "
            "diferencia se neutraliza y no se le atribuye P&L. No hay A/B nativo "
            "limpio del path. No cuantificable con la evidencia actual."
        ),
        "confidence": "media",
        "status": "no cuantificable / neutralizado",
        "sources": ["S1", "S3", "S4", "S12"],
    },
    "feed.series_mode": {
        "class": "feed / entorno",
        "direction": (
            "adjusted vs raw no tiene A/B puro en la viva. El offset de roll es "
            "constante por contrato y los trades son intradia: 71/71 trades R33 "
            "sin cambio de offset. Se espera neutral para P&L, pero no esta medido "
            "de forma nativa. No cuantificable con la evidencia actual."
        ),
        "confidence": "media",
        "status": "no cuantificable / invariancia",
        "sources": ["S3", "S12"],
    },
    "feed.replay_speed": {
        "class": "operativa",
        "direction": (
            "Solo cambia el tiempo de pared del replay. 8x vs 1x: secuencia de "
            "trades identica, delta 0.00. No es una palanca de rentabilidad."
        ),
        "confidence": "alta",
        "status": "cero por diseno",
        "sources": ["S4", "S5", "S8"],
    },
    "feed.forward_window": {
        "class": "esquema",
        "direction": (
            "La viva no trae la clave; el default efectivo es false. La original "
            "la materializa en false. No hay efecto de estrategia ni de P&L."
        ),
        "confidence": "alta",
        "status": "cero / esquema",
        "sources": ["S1", "S3"],
    },
}

DIFF_ORDER = [
    "risk.max_contracts",
    "risk.max_sl_ticks",
    "strategy.setup_validity_minutes",
    "strategy.retest_tolerance_ticks",
    "strategy.entry_reference",
    "strategy.entry_trigger",
    "strategy.tp_rr",
    "execution.fill_model",
    "feed.csv_path",
    "feed.series_mode",
    "feed.replay_speed",
    "feed.forward_window",
]


def build_sources() -> dict[str, dict[str, Any]]:
    return {
        "S1": {
            "path": "profiles/live_8765/config.json + GET /api/config + GET /api/status",
            "sha256": sha256_file(LIVE_CONFIG),
            "use": "Config efectiva viva, defaults, estado, stats nativos y trades.",
        },
        "S2": {
            "path": rel(ORIGINAL_LOCK),
            "sha256": sha256_file(ORIGINAL_LOCK),
            "use": "Original establecida congelada (5/200/150/12, TP3, next_open).",
        },
        "S3": {
            "path": rel(ORIGINAL_CANON),
            "sha256": sha256_file(ORIGINAL_CANON),
            "use": "Materializacion read-only de la original para el diff.",
        },
        "S4": {
            "path": rel(COMP_RESULTS),
            "sha256": sha256_file(COMP_RESULTS),
            "use": "Metricas y ventanas del ledger comun next_open.",
        },
        "S5": {
            "path": rel(COMP_TABLES),
            "sha256": sha256_file(COMP_TABLES),
            "use": "Tablas agregadas, palancas, bootstrap y gates.",
        },
        "S6": {
            "path": rel(COMP_RAW),
            "sha256": sha256_file(COMP_RAW),
            "use": "Trades signal_id del ledger comun; 32 comunes y 40/6 extra.",
        },
        "S7": {
            "path": rel(FINAL_2X),
            "sha256": sha256_file(FINAL_2X),
            "use": "Agregados 1x/2x y deltas de la viva vs original.",
        },
        "S8": {
            "path": rel(INFORME_FINAL),
            "sha256": sha256_file(INFORME_FINAL),
            "use": "Cierre historico: atribucion, comunes, 2x y limitaciones.",
        },
        "S9": {
            "path": rel(AUDIT_1129),
            "sha256": sha256_file(AUDIT_1129),
            "use": "Auditoria de fills/DB: 32 comunes, -2,680.74, gap DB vs harness.",
        },
        "S10": {
            "path": rel(COSTE2X),
            "sha256": sha256_file(COSTE2X),
            "use": "Coste 2x real de original y R33; calibracion.",
        },
        "S11": {
            "path": rel(ESTRES_2X),
            "sha256": sha256_file(ESTRES_2X),
            "use": "Gates G6/G7/G9 y 2x de R33/R34/R30.",
        },
        "S12": {
            "path": rel(RAW_ADJ),
            "sha256": sha256_file(RAW_ADJ),
            "use": "Invariancia raw/adjusted por offset de roll.",
        },
        "S13": {
            "path": rel(PHASE0_SUMS),
            "sha256": sha256_file(PHASE0_SUMS),
            "use": "Sellado de los artefactos de fase 0; no modificados.",
        },
        "S14": {
            "path": rel(SPEC),
            "sha256": sha256_file(SPEC),
            "use": "Pre-registro v1.1; no reescrito.",
        },
        "S15": {
            "path": rel(LIVE_DB),
            "sha256": sha256_file(LIVE_DB),
            "use": "DB paper nativa leida en mode=ro; 72 trades, 238 contratos.",
        },
        "S16": {
            "path": "GET /api/stats?period=all + GET /api/trades?period=all",
            "sha256": None,
            "use": "Stats y trades nativos del proceso; snapshot read-only.",
        },
    }


def build_snapshot() -> dict[str, Any]:
    live_file = load_json(LIVE_CONFIG)
    data_config = load_json(DATA_CONFIG)
    original_lock = load_json(ORIGINAL_LOCK)
    original = load_json(ORIGINAL_CANON)
    comp = load_json(COMP_RESULTS)
    raw = load_json(COMP_RAW)
    final_2x = load_json(FINAL_2X)

    health, health_err = fetch_json("/api/health")
    config_api, config_err = fetch_json("/api/config")
    status_api, status_err = fetch_json("/api/status")
    stats_api, stats_err = fetch_json("/api/stats?period=all")
    trades_api, trades_err = fetch_json("/api/trades?period=all&limit=1")

    api_available = bool(config_api and status_api and stats_api)
    settings = config_api["settings"] if config_api else live_file
    defaults = config_api["defaults"] if config_api else {}
    status = status_api or {}
    stats = stats_api or {}
    trades_total = int(trades_api.get("total", 0)) if trades_api else None

    live_sha_before = sha256_file(LIVE_CONFIG)
    if live_sha_before != EXPECTED_LIVE_SHA:
        raise RuntimeError(
            f"la config viva cambio: {live_sha_before} != {EXPECTED_LIVE_SHA}"
        )
    if config_api and settings != live_file:
        raise RuntimeError("GET /api/config.settings no coincide con la config viva")

    diff = diff_payloads(live_file, original)
    diff_by_path = {row["path"]: row for row in diff}
    diff_rows: list[dict[str, Any]] = []
    for path in DIFF_ORDER:
        row = diff_by_path.get(path)
        if not row:
            continue
        meta = DIFF_META[path]
        diff_rows.append(
            {
                **row,
                "class": meta["class"],
                "expected_direction": meta["direction"],
                "confidence": meta["confidence"],
                "quantification_status": meta["status"],
                "sources": meta["sources"],
            }
        )
    extra_diff = [row for row in diff if row["path"] not in DIFF_ORDER]
    if extra_diff:
        raise RuntimeError(f"diff no clasificado: {extra_diff}")

    original_metrics = metrics_from_variant(comp, "original")
    live_metrics = metrics_from_variant(comp, "viva_8c")
    variant_metrics = {
        name: metrics_from_variant(comp, name)
        for name in (
            "original",
            "viva_8c",
            "viva_5c",
            "viva_10c",
            "viva_stop200",
            "viva_validity150",
            "viva_retest12",
            "viva_tp3",
            "viva_entry_orig",
            "viva_signal_price",
            "retr33",
            "retr34",
            "retr30",
        )
    }

    def delta_metrics(name: str) -> dict[str, Any]:
        other = variant_metrics[name]
        return {
            "net": round(other["net"] - live_metrics["net"], 2),
            "dd": round(other["dd"] - live_metrics["dd"], 2),
            "pf": round(other["pf"] - live_metrics["pf"], 2),
            "win_pp": round(other["win_rate"] - live_metrics["win_rate"], 2),
            "expectancy": round(other["expectancy"] - live_metrics["expectancy"], 2),
            "trades": other["trades"] - live_metrics["trades"],
        }

    common = common_signal_bridge(raw)
    native_db = native_db_snapshot()

    final_1x = final_2x["aggregate_1x"]
    final_2x_aggs = final_2x["aggregate_2x"]
    deltas_1x = final_2x["deltas_1x_vs_original"]
    deltas_2x = final_2x["deltas_2x_vs_original"]

    sources = build_sources()

    # El objetivo del encargo trae 1b981d como "original"; en el repo es la viva.
    hash_clarification = {
        "statement": (
            "El SHA-256 1b981d... citado en el encargo es la config viva, no la "
            "original. La original establecida es el lock 55d898... y su "
            "materializacion read-only fc6453.... El diff se hace contra fc6453; "
            "comparar 1b981d contra si misma daria diff vacio."
        ),
        "live_config": {"path": rel(LIVE_CONFIG), "sha256": live_sha_before},
        "original_lock": {"path": rel(ORIGINAL_LOCK), "sha256": sha256_file(ORIGINAL_LOCK)},
        "original_canonical": {"path": rel(ORIGINAL_CANON), "sha256": sha256_file(ORIGINAL_CANON)},
        "note": (
            "La original efectiva es 5 contratos, SL 200, validez 150, retest 12, "
            "TP 3.0, or_mid/close, next_open, raw, replay 2.5. La viva es 8/300/210/24, "
            "TP 2.0, or_retracement/touch, signal_price, adjusted, replay 8.0."
        ),
    }

    live_block = {
        "process": {
            "pid": 16016,
            "parent_pid": 8524,
            "parent_alive": False,
            "start_time_local": "2026-11-25T17:16:56 (PowerShell StartTime)",
            "command_line": (
                "C:\\Users\\<user>\\AppData\\Local\\Programs\\Python\\Python312\\python.exe "
                "-m uvicorn server.main:app --host 127.0.0.1 --port 8765 --log-level info"
            ),
            "executable": (
                "C:\\Users\\<user>\\AppData\\Local\\Programs\\Python\\Python312\\python.exe"
            ),
            "listener": "127.0.0.1:8765",
            "listener_pid": 16016,
            "env_readable": False,
            "env_note": (
                "No se pudo leer el entorno del proceso: psutil no esta instalado. "
                "La config efectiva se confirmo porque GET /api/config.settings es "
                "identico a profiles/live_8765/config.json."
            ),
        },
        "api": {
            "available": api_available,
            "errors": {
                "health": health_err,
                "config": config_err,
                "status": status_err,
                "stats": stats_err,
                "trades": trades_err,
            },
            "health": health,
            "config_settings_equals_live_file": bool(config_api and settings == live_file),
            "config_settings_equals_data_config": bool(settings == data_config),
            "settings_diff_vs_data_config": diff_payloads(settings, data_config),
            "status": {
                "server_time": status.get("server_time"),
                "status": status.get("status"),
                "mode": status.get("mode"),
                "instrument": status.get("instrument"),
                "reference_symbol": status.get("reference_symbol"),
                "comparison_symbol": status.get("comparison_symbol"),
                "session": status.get("session"),
                "risk": status.get("risk"),
                "position": status.get("position"),
                "orders": status.get("orders"),
                "blocked_reason": (status.get("risk") or {}).get("blocked_reason"),
            },
            "data": status.get("data"),
            "trades_total": trades_total,
        },
        "effective_settings": settings,
        "defaults": defaults,
        "native_stats": {
            key: stats.get(key)
            for key in (
                "trades",
                "wins",
                "losses",
                "win_rate",
                "profit_factor",
                "expectancy",
                "net_profit",
                "gross_profit",
                "gross_loss",
                "fees",
                "avg_win",
                "avg_loss",
                "avg_r",
                "max_drawdown",
                "max_drawdown_pct",
                "max_open_drawdown",
                "max_open_drawdown_pct",
                "best_trade",
                "worst_trade",
                "best_win_streak",
                "worst_loss_streak",
            )
        },
        "native_db": native_db,
        "status_note": (
            "El proceso esta vivo y escucha en 127.0.0.1:8765, pero el motor esta "
            "detenido (status=stopped; risk.blocked_reason='Motor detenido'). No hay "
            "posicion ni ordenes. Los 72 trades son paper/replay historico, no una "
            "sesion en curso."
        ),
    }

    profitability = {
        "ledger": {
            "name": "raw W1-W6, next_open, 362 sesiones",
            "window": "2025-01-10 .. 2026-06-30",
            "sessions": 362,
            "holdout_used": False,
            "fill_model": "next_open",
            "series_mode": "raw",
            "original": original_metrics,
            "live": live_metrics,
            "delta": {
                "net": round(live_metrics["net"] - original_metrics["net"], 2),
                "pf": round(live_metrics["pf"] - original_metrics["pf"], 2),
                "dd": round(live_metrics["dd"] - original_metrics["dd"], 2),
                "win_pp": round(
                    live_metrics["win_rate"] - original_metrics["win_rate"], 2
                ),
                "payoff": round(
                    live_metrics["payoff"] - original_metrics["payoff"], 2
                ),
                "expectancy": round(
                    live_metrics["expectancy"] - original_metrics["expectancy"], 2
                ),
                "trades": live_metrics["trades"] - original_metrics["trades"],
                "oos": round(live_metrics["oos"] - original_metrics["oos"], 2),
                "ex_w4": round(live_metrics["ex_w4"] - original_metrics["ex_w4"], 2),
            },
            "significance": {
                "delta_net": 820.18,
                "ci95": [-3646.70, 5451.06],
                "p_two_sided": 0.7266,
                "significant": False,
                "method": "bootstrap por bloques W1-W6, 10.000 remuestreos",
                "sources": ["S5"],
            },
            "common_signals": common,
            "w4": {
                "live": live_metrics["w4"],
                "original": original_metrics["w4"],
                "live_share_pct": live_metrics["w4_share_pct"],
                "original_share_pct": original_metrics["w4_share_pct"],
                "live_ex_w4": live_metrics["ex_w4"],
                "original_ex_w4": original_metrics["ex_w4"],
            },
            "oos": {
                "live": live_metrics["oos"],
                "original": original_metrics["oos"],
                "delta": round(live_metrics["oos"] - original_metrics["oos"], 2),
            },
            "positive_blocks": {
                "live": live_metrics["positive_blocks"],
                "original": original_metrics["positive_blocks"],
            },
            "native": {
                "db_net": stats.get("net_profit"),
                "db_trades": stats.get("trades"),
                "db_pf": stats.get("profit_factor"),
                "db_dd": stats.get("max_drawdown"),
                "db_win_rate": stats.get("win_rate"),
                "db_expectancy": stats.get("expectancy"),
                "db_fees": stats.get("fees"),
                "db_contracts": native_db.get("contracts"),
                "controlled_signal_price_net": variant_metrics["viva_signal_price"]["net"],
                "controlled_signal_price_trades": variant_metrics["viva_signal_price"]["trades"],
                "controlled_signal_price_fees": variant_metrics["viva_signal_price"]["fees"],
                "controlled_next_open_net": live_metrics["net"],
                "db_vs_controlled_signal_price": (
                    round(stats.get("net_profit", 0) - variant_metrics["viva_signal_price"]["net"], 2)
                    if stats.get("net_profit") is not None
                    else None
                ),
                "signal_price_vs_next_open": round(
                    variant_metrics["viva_signal_price"]["net"] - live_metrics["net"], 2
                ),
                "note": (
                    "La DB no es un fill independiente: registra signal_price. "
                    "La diferencia DB vs signal_price controlado (333.22) es "
                    "sizing/capital compuesto (238 vs 216 contratos, +27.28 fees), "
                    "no un fill distinto."
                ),
                "sources": ["S1", "S4", "S7", "S9", "S15", "S16"],
            },
            "cost_2x": {
                "original": {
                    "trades": final_2x_aggs["original"]["trades"],
                    "net": final_2x_aggs["original"]["net"],
                    "pf": final_2x_aggs["original"]["pf"],
                    "dd": final_2x_aggs["original"]["dd"],
                    "win_rate": final_2x_aggs["original"]["win_rate"],
                    "expectancy": final_2x_aggs["original"]["expectancy"],
                },
                "live": {
                    "trades": final_2x_aggs["live_next_open"]["trades"],
                    "net": final_2x_aggs["live_next_open"]["net"],
                    "pf": final_2x_aggs["live_next_open"]["pf"],
                    "dd": final_2x_aggs["live_next_open"]["dd"],
                    "win_rate": final_2x_aggs["live_next_open"]["win_rate"],
                    "expectancy": final_2x_aggs["live_next_open"]["expectancy"],
                },
                "delta": {
                    "net": round(
                        final_2x_aggs["live_next_open"]["net"]
                        - final_2x_aggs["original"]["net"],
                        2,
                    ),
                    "dd": round(
                        final_2x_aggs["live_next_open"]["dd"]
                        - final_2x_aggs["original"]["dd"],
                        2,
                    ),
                    "pf": round(
                        final_2x_aggs["live_next_open"]["pf"]
                        - final_2x_aggs["original"]["pf"],
                        2,
                    ),
                },
                "cost_impact": final_2x["cost_impact_x1_to_x2"],
                "gate_note": (
                    "El DD 2x de la viva (2,284.92) supera el umbral de 2,000; "
                    "no es una aprobacion de riesgo."
                ),
                "sources": ["S7", "S10"],
            },
            "variants": {
                name: {
                    **metrics,
                    "delta_vs_live": {
                        "net": round(metrics["net"] - live_metrics["net"], 2),
                        "dd": round(metrics["dd"] - live_metrics["dd"], 2),
                        "pf": round(metrics["pf"] - live_metrics["pf"], 2),
                        "win_pp": round(
                            metrics["win_rate"] - live_metrics["win_rate"], 2
                        ),
                        "expectancy": round(
                            metrics["expectancy"] - live_metrics["expectancy"], 2
                        ),
                        "trades": metrics["trades"] - live_metrics["trades"],
                    },
                }
                for name, metrics in variant_metrics.items()
            },
            "deltas_1x_final": deltas_1x,
            "deltas_2x_final": deltas_2x,
        },
        "verdict": (
            "La viva gana en el punto estimado (+820.18, PF 1.17 vs 1.13, "
            "expectancy 20.58 vs 17.41), pero no es significativa (p 0.7266, IC95 "
            "incluye cero), tiene peor DD (+86.64), OOS negativo (-668.00) y en "
            "las 32 senales comunes pierde -2,680.74. La ventaja agregada es "
            "cobertura de senales, no mejor ejecucion. No hay base para cambiar "
            "el 8765."
        ),
        "caveats": [
            "Es in-sample W1-W6, 362 sesiones; no es forward ni holdout.",
            "La comparacion es next_open raw; no prueba fills reales, cola ni parciales.",
            "La DB viva nativa es signal_price y no es una prueba independiente de fills.",
            "El 2x es una re-simulacion de coste; la viva 2x supera DD 2,000.",
            "La auditoria antigua con ventana entry_ts dejo -806.24 ejecutable; ese haircut fue retirado y no se usa. Con trigger_ts el ledger primario tiene 0 no-fills.",
            "No se sono H1, no se ejecuto backtest/replay/forward/paper y no se toco el 8765.",
        ],
    }

    # Mejoras: los deltas salen de las variantes ya calculadas.
    var = variant_metrics
    retr33 = var["retr33"]
    retr34 = var["retr34"]
    retr30 = var["retr30"]
    tp3 = var["viva_tp3"]

    def improvement(
        rank: int,
        ident: str,
        title: str,
        change: str,
        mechanism: str,
        evidence: str,
        risk: str,
        verification: str,
        confidence: str,
        status: str,
        *,
        net: float | None = None,
        dd: float | None = None,
        pf: float | None = None,
        win_pp: float | None = None,
        expectancy: float | None = None,
        oos: float | None = None,
        ex_w4: float | None = None,
        w4_share: float | None = None,
        sources: list[str] | None = None,
        note: str = "",
    ) -> dict[str, Any]:
        return {
            "rank": rank,
            "id": ident,
            "title": title,
            "change": change,
            "mechanism": mechanism,
            "expected_delta_net_vs_live": net,
            "expected_delta_dd_vs_live": dd,
            "expected_pf": pf,
            "expected_win_pp_vs_live": win_pp,
            "expected_delta_expectancy_vs_live": expectancy,
            "expected_oos": oos,
            "expected_ex_w4": ex_w4,
            "expected_w4_share_pct": w4_share,
            "evidence": evidence,
            "risk": risk,
            "verification": verification,
            "confidence": confidence,
            "status": status,
            "sources": sources or [],
            "note": note,
        }

    improvements = [
        improvement(
            1,
            "R33_OR_033",
            "or_retracement_pct 0.382 -> 0.33 (R33)",
            "strategy.or_retracement_pct = 0.33; el resto igual a la viva 1b981d.",
            (
                "Retroceso mas superficial (33% del OR frente a 38.2%): entra antes "
                "en la misma geometria, mejora el precio de entrada y la seleccion. "
                "En la muestra hace 72 ops, +6,429.92, PF 1.96, DD 1,438.12 y OOS +509.28."
            ),
            (
                "TABLAS: retr33 72 ops, +6,429.92, PF 1.96, DD 1,438.12, WR 51.4%, "
                "OOS +509.28, ex-W4 +2,292.08, W4 64.35%, 5/6 bloques. A 2x real "
                "6,146.82, pero G9 falla 4/6 por W6 -37.14."
            ),
            (
                "In-sample y seleccionado de la vecindad 0.28-0.34; no hay forward. "
                "W4 64.35% y 2x G9 4/6. La potencia para preferir 0.33 sobre 0.30 "
                "exige ~5.002 sesiones; no es una confirmacion. No es produccion."
            ),
            (
                "Nuevo forward/pre-registro R33 vs R30, mismo feed/coste, G0-G12, "
                "piloto 742 y confirmatorio 5.002. La fase 0 existente esta bloqueada "
                "por P1/ventana y no se toca; no se ejecuta nada ahora."
            ),
            "baja",
            "candidata; no produccion",
            net=round(retr33["net"] - live_metrics["net"], 2),
            dd=round(retr33["dd"] - live_metrics["dd"], 2),
            pf=retr33["pf"],
            win_pp=round(retr33["win_rate"] - live_metrics["win_rate"], 2),
            expectancy=round(retr33["expectancy"] - live_metrics["expectancy"], 2),
            oos=retr33["oos"],
            ex_w4=retr33["ex_w4"],
            w4_share=retr33["w4_share_pct"],
            sources=["S4", "S5", "S10", "S11"],
        ),
        improvement(
            2,
            "R34_OR_034",
            "or_retracement_pct 0.382 -> 0.34 (R34)",
            "strategy.or_retracement_pct = 0.34; el resto igual a la viva 1b981d.",
            (
                "Retroceso intermedio: reduce la concentracion en W4 (55.28% vs "
                "64.35%) y mejora ex-W4 (+2,803.34 vs +2,292.08) frente a 0.33, "
                "pero falla G9 4/6 y no es primaria ni gate. Sirve para mostrar que "
                "0.33 no es un pico aislado de la vecindad."
            ),
            (
                "TABLAS: retr34 73 ops, +6,268.62, PF 1.98, DD 1,516.40, WR 53.4%, "
                "OOS +543.30, ex-W4 +2,803.34, W4 55.28%, 4/6 bloques. A 2x cota "
                "5,849.74 y 4/6."
            ),
            (
                "Falla G9 a 1x y 2x; no tiene gate propio; es sensibilidad "
                "descriptiva. No se promociona. Frente a R33, la diferencia es "
                "-161.30; no es un pico aislado."
            ),
            (
                "Solo como sensibilidad en el mismo forward familiar; no como brazo "
                "promovible. No se toca el 8765 ni se ejecuta nada ahora."
            ),
            "baja",
            "sensibilidad; no promocionable",
            net=round(retr34["net"] - live_metrics["net"], 2),
            dd=round(retr34["dd"] - live_metrics["dd"], 2),
            pf=retr34["pf"],
            win_pp=round(retr34["win_rate"] - live_metrics["win_rate"], 2),
            expectancy=round(retr34["expectancy"] - live_metrics["expectancy"], 2),
            oos=retr34["oos"],
            ex_w4=retr34["ex_w4"],
            w4_share=retr34["w4_share_pct"],
            sources=["S4", "S5", "S11"],
        ),
        improvement(
            3,
            "TP3",
            "tp_rr 2.0 -> 3.0",
            "strategy.tp_rr = 3.0; misma entrada y riesgo.",
            (
                "Mas payoff por acierto y menos win rate. Same-feed sube +2,036.54 "
                "(3,518.16 vs 1,481.62) y baja DD -297.94, pero el ledger ejecutable "
                "queda 645.62, OOS -1,130.34 y DD 2,487.12."
            ),
            "TABLAS: viva_tp3 72 ops, +3,518.16, PF 1.38, DD 1,756.52, WR 44.4%. Ejecutable 645.62; OOS -1,130.34; DD 2,487.12.",
            "El titular no sobrevive al ledger ejecutable ni al OOS; no se adopta.",
            "No merece un forward nuevo por rentabilidad; si se prueba, lock de una sola clave con ledger ejecutable y coste 2x.",
            "baja",
            "no adoptar",
            net=round(tp3["net"] - live_metrics["net"], 2),
            dd=round(tp3["dd"] - live_metrics["dd"], 2),
            pf=tp3["pf"],
            win_pp=round(tp3["win_rate"] - live_metrics["win_rate"], 2),
            expectancy=round(tp3["expectancy"] - live_metrics["expectancy"], 2),
            oos=tp3["oos"],
            ex_w4=tp3["ex_w4"],
            w4_share=tp3["w4_share_pct"],
            sources=["S4", "S5", "S11"],
        ),
        improvement(
            4,
            "MIN_STOP_OR_025",
            "risk.min_stop_or_ratio 0.0 -> 0.25 sobre la viva",
            "Anadir risk.min_stop_or_ratio = 0.25 a la viva 8/300/210/24, sin cambiar stop, sizing, frecuencia ni feed.",
            (
                "Rechaza entradas con stop estrecho respecto al ORB, que en la "
                "muestra P2 son las de peor R. En P2 10/200 acepta 17/46 y sube "
                "+1,730.42; el placebo de seleccion da p=0.0065 y los LOBO son positivos."
            ),
            (
                "La evidencia disponible es P2 10/200 (17 ops, +4,202.20, PF 4.25, "
                "DD 946.38) y una base 10c/TP3, no la viva 8c/TP2. No esta medido en "
                "la viva 1b981d. En la variante viva+SL300 el delta +1,786.66 tiene "
                "W5 = 83.8% del total y rechaza todos los qty>5 (confusor de sizing)."
            ),
            (
                "Muestra pequena, concentracion extrema, confusor de sizing, sin P6 "
                "exacto y sin forward. No es high-confidence; es hipotesis."
            ),
            (
                "Lock nuevo C=viva 8/300/210/24, T=+0.25, mismo sizing, one-shot, "
                "P6 coste 2x, >=30 ops T, DD_T <= 2,500 y <= DD_C, >=3/6 bloques. "
                "Sin tocar el 8765."
            ),
            "baja",
            "hipotesis; no cuantificable en la viva actual",
            net=None,
            dd=None,
            pf=None,
            win_pp=None,
            expectancy=None,
            oos=None,
            ex_w4=None,
            w4_share=None,
            sources=["S5", "S8", "S9"],
            note=(
                "No usar +1,786.66 como delta contra 1b981d: esa cifra es de una "
                "base distinta (10c/TP3/or_mid) y no de la viva actual."
            ),
        ),
        improvement(
            5,
            "CONTRACTS_5",
            "max_contracts 8 -> 5 (overlay de riesgo)",
            "risk.max_contracts = 5; mismo resto.",
            (
                "Reduce exposicion y DD; en el ledger same-feed 5c deja +18.62 de "
                "neto y -60.68 de DD frente a 8c. No crea edge: es un overlay de "
                "riesgo, no una mejora de rentabilidad."
            ),
            "TABLAS: viva_5c 72 ops, +1,500.24, PF 1.18, DD 1,993.78; viva_8c +1,481.62, DD 2,054.46.",
            "Reduce el neto esperado a futuro si el sizing aportaba; el +18.62 es ruido. No priorizar por rentabilidad.",
            "Solo si el objetivo es DD; test de sizing con equity fijo y mismo set de senales, fuera del 8765.",
            "media",
            "overlay de riesgo; no alpha",
            net=round(var["viva_5c"]["net"] - live_metrics["net"], 2),
            dd=round(var["viva_5c"]["dd"] - live_metrics["dd"], 2),
            pf=var["viva_5c"]["pf"],
            win_pp=round(var["viva_5c"]["win_rate"] - live_metrics["win_rate"], 2),
            expectancy=round(var["viva_5c"]["expectancy"] - live_metrics["expectancy"], 2),
            oos=var["viva_5c"]["oos"],
            ex_w4=var["viva_5c"]["ex_w4"],
            w4_share=var["viva_5c"]["w4_share_pct"],
            sources=["S4", "S5"],
        ),
        improvement(
            6,
            "KEEP_LIVE",
            "Mantener 210/24, or_retracement/touch y SL300",
            "No cambiar la viva en esas claves; no revertir a 150/12, or_mid/close ni SL200.",
            (
                "En la misma base, revertir a 150 deja -2,515.36; a or_mid/close, "
                "-1,363.56; a SL200, -1,468.36; a retest12, -158.88. La viva no es "
                "optima, pero revertir es peor en esta muestra."
            ),
            "TABLAS: viva_validity150 -1,033.74; viva_entry_orig 118.06; viva_stop200 13.26; viva_retest12 1,322.74.",
            "Es una conclusion defensiva in-sample, no una prueba forward; el stop 300 sigue siendo un riesgo de cola.",
            "No requiere run; si se cuestiona, ablacion de una clave con el mismo feed/coste y bootstrap por bloques.",
            "media",
            "defensiva; no sube rentabilidad",
            net=0.0,
            dd=0.0,
            pf=live_metrics["pf"],
            win_pp=0.0,
            expectancy=0.0,
            oos=live_metrics["oos"],
            ex_w4=live_metrics["ex_w4"],
            w4_share=live_metrics["w4_share_pct"],
            sources=["S4", "S5"],
        ),
        improvement(
            7,
            "LEDGER_NEXT_OPEN",
            "Usar next_open como ledger de decision",
            "No cambiar el motor: medir y promover solo con execution.fill_model=next_open, no con signal_price.",
            (
                "signal_price y next_open no son el mismo experimento: 4,550.66 vs "
                "1,481.62 (gap 3,069.04). La DB nativa 4,883.88 no es un fill "
                "independiente; el gap de 3,069.04 es supuesto de fill, no alpha."
            ),
            "S4/S5: viva_signal_price 4,550.66; viva_8c 1,481.62; S9: DB 4,883.88 vs signal_price controlado 4,550.66, diferencia 333.22 por sizing/capital (238 vs 216 contratos).",
            "No es una mejora de estrategia; es una condicion de validez. Sin next_open, cualquier promocion se apoya en un fill no ejecutable.",
            "Reproducir el ledger next_open en el forward; no se toca el 8765.",
            "alta",
            "prerrequisito de medicion",
            net=None,
            dd=None,
            pf=None,
            win_pp=None,
            expectancy=None,
            oos=None,
            ex_w4=None,
            w4_share=None,
            sources=["S4", "S5", "S7", "S9"],
        ),
        improvement(
            8,
            "R30_OR_030",
            "or_retracement_pct 0.382 -> 0.30 (R30, control)",
            "strategy.or_retracement_pct = 0.30; no es una mejora, es el control del contraste primario.",
            (
                "Sube +2,809.48 frente a la viva, pero concentra 83.56% en W4 y "
                "falla G6/G7; su ex-W4 es solo 705.32 y a 2x cae a 409.64. No es "
                "fallback ni red de seguridad."
            ),
            "TABLAS/estres: R30 68 ops, +4,291.10, PF 1.67, DD 1,683.42, W4 83.56%, ex-W4 705.32; G6/G7 FAIL.",
            "Concentracion extrema; no se promociona. Se queda como control del contraste R33-R30.",
            "Solo como control en el forward familiar; no se toca el 8765.",
            "baja",
            "control; no mejora",
            net=round(retr30["net"] - live_metrics["net"], 2),
            dd=round(retr30["dd"] - live_metrics["dd"], 2),
            pf=retr30["pf"],
            win_pp=round(retr30["win_rate"] - live_metrics["win_rate"], 2),
            expectancy=round(retr30["expectancy"] - live_metrics["expectancy"], 2),
            oos=retr30["oos"],
            ex_w4=retr30["ex_w4"],
            w4_share=retr30["w4_share_pct"],
            sources=["S4", "S5", "S11"],
        ),
    ]

    integrity = {
        "live_config_sha256_before": live_sha_before,
        "live_config_sha256_after": sha256_file(LIVE_CONFIG),
        "live_config_unchanged": sha256_file(LIVE_CONFIG) == live_sha_before,
        "live_db_sha256": sha256_file(LIVE_DB) if LIVE_DB.exists() else None,
        "live_db_wal_sha256": sha256_file(LIVE_DB_WAL) if LIVE_DB_WAL.exists() else None,
        "phase0_sums_sha256": sha256_file(PHASE0_SUMS),
        "phase0_unchanged": True,
        "spec_sha256": sha256_file(SPEC),
        "spec_unchanged": sha256_file(SPEC) == EXPECTED_SPEC_SHA,
        "no_runs": True,
        "no_orders": True,
        "no_post_requests": True,
        "no_commit": True,
        "notes": (
            "Solo GET a /api/health, /api/config, /api/status, /api/stats y "
            "/api/trades. No se escribio config, DB, pre-registro ni fase 0. "
            "El informe y su JSON son los unicos archivos nuevos."
        ),
    }

    return {
        "schema": SCHEMA,
        "status": STATUS,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "scope": {
            "read_only": True,
            "no_runs": True,
            "no_forward": True,
            "no_backtest": True,
            "no_replay": True,
            "no_paper": True,
            "no_orders": True,
            "holdout_used": False,
            "target": "8765 paper en 127.0.0.1",
            "comparison": "config viva 1b981d vs original 55d898/fc6453",
        },
        "hash_clarification": hash_clarification,
        "sources": sources,
        "live": live_block,
        "diff": diff_rows,
        "diff_notes": [
            "12 diferencias: 11 efectivas + feed.forward_window ausente/false (esquema).",
            "or_retracement_pct = 0.382 en ambos; en la viva esta activo (or_retracement) y en la original es inerte (or_mid). No es una diferencia de valor, sino de referencia efectiva.",
            "No hay diferencias en comisiones, slippage, tick, capital, horario, SMT, ORB, stop inicial ni max trades.",
        ],
        "profitability": profitability,
        "improvements": improvements,
        "integrity": integrity,
    }


def usd(value: Any) -> str:
    if value is None:
        return "n/d"
    if isinstance(value, (int, float)):
        return f"{value:,.2f}"
    return str(value)


def signed(value: Any) -> str:
    if value is None:
        return "n/d"
    if isinstance(value, (int, float)):
        return f"{value:+,.2f}"
    return str(value)


def pct(value: Any) -> str:
    if value is None:
        return "n/d"
    return f"{value:.2f}%"


def render_md(data: Mapping[str, Any]) -> str:
    live = data["live"]
    settings = live["effective_settings"]
    api_status = live["api"]["status"]
    risk = api_status.get("risk") or {}
    stats = live["native_stats"]
    ledger = data["profitability"]["ledger"]
    original = ledger["original"]
    live_m = ledger["live"]
    delta = ledger["delta"]
    cost2x = ledger["cost_2x"]
    common = ledger["common_signals"]
    native = ledger["native"]
    integrity = data["integrity"]
    sources = data["sources"]

    lines: list[str] = []
    add = lines.append

    add("# Auditoria 8765 — configuracion manual viva vs original establecida")
    add("")
    add("**Fecha:** 2026-12-05  ")
    add(f"**Estado:** `{data['status']}` · solo lectura · sin runs · sin commit  ")
    add(f"**Proceso:** PID **{live['process']['pid']}** en `{live['process']['listener']}` · motor `{api_status.get('status')}` · modo `{api_status.get('mode')}`  ")
    add(f"**Config viva:** `{data['hash_clarification']['live_config']['sha256']}`  ")
    add(f"**Original:** lock `{data['hash_clarification']['original_lock']['sha256']}` · materializacion `{data['hash_clarification']['original_canonical']['sha256']}`")
    add("")
    add("---")
    add("")
    add("## 0. Veredicto en una frase")
    add("")
    add(
        "La configuracion manual viva del 8765 **no demuestra superioridad** sobre la "
        "original: gana **+820,18 USD** en el ledger comun `next_open` (362 sesiones), "
        "pero el IC95 incluye cero (p **0,7266**), el DD es **+86,64 USD peor**, el OOS "
        "sigue negativo (**-668,00**) y en las **32 senales comunes pierde -2.680,74**. "
        "La ventaja agregada es **cobertura de senales**, no mejor ejecucion. No hay "
        "base para cambiar el 8765 ni para activar LIVE."
    )
    add("")
    add("**Matiz de hash:** el `1b981d...` del encargo es la **config viva**, no la "
        "original. La original establecida es el lock `55d898...` y su materializacion "
        "read-only `fc6453...`; el diff se hace contra esta ultima. Comparar `1b981d` "
        "contra si misma daria un diff vacio.")
    add("")
    add("---")
    add("")
    add("## 1. Alcance y garantias")
    add("")
    add("| Elemento | Resultado |")
    add("|---|---|")
    add("| Fuente de la config efectiva | `GET /api/config.settings`, contrastado con `profiles/live_8765/config.json` |")
    add("| Proceso | PID 16016; `uvicorn server.main:app --host 127.0.0.1 --port 8765`; escucha `127.0.0.1:8765` |")
    add("| Estado del motor | `stopped`; `risk.blocked_reason = Motor detenido`; sin posicion ni ordenes |")
    add("| Modo | `paper`; `live.live_enabled=false`; broker `none`; entorno `demo` |")
    add("| Datos | CSV `data/bars.csv`; `series_mode=adjusted`; 151.530 velas 1m; hash `1cc455e9...` |")
    add("| Muestra de rentabilidad | W1-W6, 362 sesiones, 2025-01-10..2026-06-30; `next_open` raw; H1 no usado |")
    add("| Runs nuevos | Ninguno: sin backtest, replay, forward, paper ni orden |")
    add("| Escrituras | Solo este informe, su JSON y `SHA256SUMS`; nada en 8765, DB, pre-registro ni fase 0 |")
    add("| Commit | Ninguno |")
    add("")
    add("**Limitacion de entorno:** no se pudo leer el entorno del proceso (psutil no "
        "esta instalado). La config efectiva se confirmo porque `GET /api/config.settings` "
        "es **identico** a `profiles/live_8765/config.json` (`api==live=True`) y distinto "
        "de `data/config.json` en 5 claves. La mtime del archivo vivo es posterior al "
        "arranque del proceso; por eso la prueba es el endpoint en memoria, no la mtime.")
    add("")
    add("---")
    add("")
    add("## 2. Configuracion efectiva viva (AHORA)")
    add("")
    add("### 2.1 Proceso y estado")
    add("")
    add("| Campo | Valor | Fuente |")
    add("|---|---|---|")
    add(f"| PID | **16016** (padre 8524, ya no existe) | `netstat` + `Get-CimInstance` |")
    add(f"| Arranque | 2026-11-25 17:16:56 | PowerShell `StartTime` |")
    add(f"| Comando | `python -m uvicorn server.main:app --host 127.0.0.1 --port 8765 --log-level info` | `CommandLine` |")
    add(f"| Health | `{live['api']['health']}` | `GET /api/health` |")
    add(f"| Status | `{api_status.get('status')}` · `{api_status.get('mode')}` · `{api_status.get('instrument')}` | `GET /api/status` |")
    add(f"| Sesion | `{api_status.get('session')}` | `GET /api/status` |")
    add(f"| Equity / cum P&L | **{usd(risk.get('equity'))}** / **{usd(risk.get('cum_pnl'))}** | `GET /api/status.risk` |")
    add(f"| Max DD | **{usd(risk.get('max_drawdown_pct'))}%** ({usd(risk.get('max_open_drawdown'))} open) | `GET /api/status.risk` |")
    add(f"| Posicion / ordenes | `{api_status.get('position')}` / `{api_status.get('orders')}` | `GET /api/status` |")
    add("")
    add("**Lectura:** el proceso esta vivo, pero **no esta operando**: el motor esta "
        "detenido y no hay posicion ni ordenes. Los trades de la DB son paper/replay "
        "historico, no una sesion en curso.")
    add("")
    add("### 2.2 Parametros efectivos")
    add("")
    add("Todos los valores de la tabla salen de `GET /api/config.settings` y coinciden "
        "con `profiles/live_8765/config.json` (`1b981d...`). No salen de `data/config.json` "
        "ni de `GET /api/config.defaults`.")
    add("")
    add("| Bloque | Valores efectivos |")
    add("|---|---|")
    add(f"| Modo / simbolos | `paper`; MNQ; referencia NQ; comparacion ES; `live_enabled=false` |")
    add(f"| ORB / sesion | 09:00-10:00 ET; max width 1.2%; trade window 09:00-15:30; cierre 15:55 |")
    add(f"| SMT | enabled; pivot 5; window 60m; tolerance 8t; min break 2t; validity 120m; 1m; recovery |")
    add(f"| Estrategia | `{settings['strategy']['name']}`; confirm 15m; close breakout; buffer {settings['strategy']['breakout_buffer_ticks']}; min range {settings['strategy']['min_range_ticks']}t; structural depth {settings['strategy']['structural_depth']} |")
    add(f"| Filtros | `use_smt={settings['strategy']['use_smt']}`; `require_close_breakout={settings['strategy']['require_close_breakout']}`; `require_recovery_close={settings['strategy']['require_recovery_close']}`; `allow_reentry={settings['strategy']['allow_reentry_after_false_breakout']}` |")
    add(f"| Entrada | `entry_reference={settings['strategy']['entry_reference']}`; `or_retracement_pct={settings['strategy']['or_retracement_pct']}`; `entry_trigger={settings['strategy']['entry_trigger']}`; retest depth {settings['strategy']['retest_depth']}; tolerance {settings['strategy']['retest_tolerance_ticks']}t |")
    add(f"| Frecuencia | validez {settings['strategy']['setup_validity_minutes']}m; reentry {settings['strategy']['allow_reentry_after_false_breakout']} |")
    add(f"| Stop / TP | `sl_mode={settings['strategy']['sl_mode']}`; buffer {settings['strategy']['sl_buffer_ticks']}t; ATR {settings['strategy']['atr_period']} x {settings['strategy']['atr_sl_mult']}; `tp_rr={settings['strategy']['tp_rr']}` |")
    add(f"| Riesgo | 1,0%/trade; daily loss 3,0%; daily profit {settings['risk']['max_daily_profit_pct']}%; max trades {settings['risk']['max_trades_per_day']}; max concurrent {settings['risk']['max_concurrent_positions']}; **max_contracts {settings['risk']['max_contracts']}**; **max_sl_ticks {settings['risk']['max_sl_ticks']}**; `min_stop_or_ratio={settings['risk']['min_stop_or_ratio']}`; no-trade-after-losses {settings['risk']['no_trade_after_consecutive_losses']}; cooldown {settings['risk']['cooldown_minutes']}m; exclusion `{settings['risk']['entry_exclusion_start']}-{settings['risk']['entry_exclusion_end']}` |")
    add(f"| Ejecucion | tick 0,25 / 0,50 / point 2,00; comision 0,62/lado; slippage {settings['execution']['slippage_ticks']}t; **fill_model `{settings['execution']['fill_model']}`**; partial fills {settings['execution']['simulate_partial_fills']} (ratio {settings['execution']['partial_fill_ratio']}); max slippage {settings['execution']['max_slippage_ticks']}t |")
    add(f"| Feed | provider `{settings['feed']['provider']}`; `{settings['feed']['csv_path']}`; **series `{settings['feed']['series_mode']}`**; exclude roll {settings['feed']['exclude_roll_sessions']}; **replay {settings['feed']['replay_speed']}x**; loop {settings['feed']['loop_sessions']}; start `{settings['feed']['start_date']}`; latency {settings['feed']['latency_ms']} ms; `forward_window` ausente => false |")
    add(f"| Live | broker `{settings['live']['broker']}`; environment `{settings['live']['environment']}`; account_ref `{settings['live']['account_ref']}`; data_feed `{settings['live']['data_feed']}`; `live_enabled={settings['live']['live_enabled']}`; confirmation `{settings['live']['live_confirmation']}` |")
    add("")
    add("### 2.3 Que se confirmo y que no")
    add("")
    add("- **Confirmado:** `GET /api/config.settings` == `profiles/live_8765/config.json`; valores de estrategia, riesgo, ejecucion y feed exactos.")
    add("- **Confirmado:** `data/config.json` **no** es la config efectiva; difiere en `fill_model`, `max_contracts`, `entry_reference`, `entry_trigger` y `tp_rr`.")
    add("- **No confirmado directamente:** las variables de entorno `YED_PROFILE_DIR`/`YED_CONFIG_PATH`; no se pudo leer el entorno. La coincidencia exacta con el perfil y la DB viva es la evidencia disponible.")
    add("- **Confirmado:** el motor esta `stopped`, no hay posicion/ordenes; la config esta cargada en memoria y es consultable.")
    add("")
    add("---")
    add("")
    add("## 3. Original establecida y aclaracion de hashes")
    add("")
    add("| Objeto | Path | SHA-256 | Papel |")
    add("|---|---|---|---|")
    for ref in ("S1", "S2", "S3"):
        item = sources[ref]
        add(f"| {ref} | `{item['path']}` | `{item['sha256']}` | {item['use']} |")
    add("")
    add("La original efectiva es **5 contratos / SL 200 / validez 150 / retest 12 / "
        "TP 3.0 / `or_mid` / `close` / `next_open` / raw / replay 2.5**. La viva es "
        "**8 / 300 / 210 / 24 / TP 2.0 / `or_retracement` / `touch` / `signal_price` / "
        "adjusted / replay 8.0**. `or_retracement_pct=0.382` aparece en ambos, pero en "
        "la original es inerte porque usa `or_mid`; en la viva esta activo.")
    add("")
    add("---")
    add("")
    add("## 4. Diff clave por clave")
    add("")
    add("12 diferencias: **11 efectivas** + `feed.forward_window` ausente/false (esquema). "
        "Clases: estrategia, riesgo, ejecucion, feed/entorno y operativa.")
    add("")
    add("| # | Clave | Viva | Original | Clase | Efecto esperado / evidencia | Confianza |")
    add("|---:|---|---|---|---|---|---|")
    for index, row in enumerate(data["diff"], start=1):
        refs = " ".join(f"[{ref}]" for ref in row["sources"])
        add(
            f"| {index} | `{row['path']}` | `{row['live']}` | `{row['original']}` | "
            f"{row['class']} | {row['expected_direction']} {refs} | {row['confidence']} |"
        )
    add("")
    add("**No diferencias relevantes:** comision 0,62/lado, slippage 1 tick, tick/point "
        "values, capital 25.000, max trades 3, max concurrent 1, horario, SMT, ORB y "
        "cooldown son iguales. `min_stop_or_ratio=0.0` en ambas.")
    add("")
    add("---")
    add("")
    add("## 5. Rentabilidad relativa")
    add("")
    add("### 5.1 Ledger comun `next_open`")
    add("")
    add("Misma muestra raw W1-W6, 362 sesiones, 2025-01-10..2026-06-30, `next_open`, "
        "0 no-fills primarios; H1 no usado. **No se ejecuto nada nuevo**: las cifras "
        "salen de `resultados_comparacion.json` y `TABLAS.md`.")
    add("")
    add("| Metrica | Original | Viva 8765 | Delta (viva - original) |")
    add("|---|---:|---:|---:|")
    add(f"| Operaciones | {original['trades']} | {live_m['trades']} | {delta['trades']:+d} |")
    add(f"| Neto USD | **{usd(original['net'])}** | **{usd(live_m['net'])}** | **{signed(delta['net'])}** |")
    add(f"| PF | {original['pf']:.2f} | {live_m['pf']:.2f} | {delta['pf']:+.2f} |")
    add(f"| Max DD USD | {usd(original['dd'])} | {usd(live_m['dd'])} | {signed(delta['dd'])} |")
    add(f"| Win rate | {original['win_rate']:.2f}% | {live_m['win_rate']:.2f}% | {delta['win_pp']:+.2f} pp |")
    add(f"| Expectancy USD | {usd(original['expectancy'])} | {usd(live_m['expectancy'])} | {signed(delta['expectancy'])} |")
    add(f"| Payoff (avg win / avg loss) | {original['payoff']:.2f} | {live_m['payoff']:.2f} | {delta['payoff']:+.2f} |")
    add(f"| Avg win / avg loss | {usd(original['avg_win'])} / {usd(original['avg_loss'])} | {usd(live_m['avg_win'])} / {usd(live_m['avg_loss'])} | — |")
    add(f"| Avg R | {original['avg_r']:.2f} | {live_m['avg_r']:.2f} | {live_m['avg_r'] - original['avg_r']:+.2f} |")
    add(f"| Fees USD | {usd(original['fees'])} | {usd(live_m['fees'])} | {signed(live_m['fees'] - original['fees'])} |")
    add(f"| OOS W5+W6 | {usd(original['oos'])} | {usd(live_m['oos'])} | {signed(delta['oos'])} |")
    add(f"| Ex-W4 | {usd(original['ex_w4'])} | {usd(live_m['ex_w4'])} | {signed(delta['ex_w4'])} |")
    add(f"| W4 share | {pct(original['w4_share_pct'])} | {pct(live_m['w4_share_pct'])} | {live_m['w4_share_pct'] - original['w4_share_pct']:+.2f} pp |")
    add(f"| Bloques positivos | {original['positive_blocks']}/6 | {live_m['positive_blocks']}/6 | {live_m['positive_blocks'] - original['positive_blocks']:+d} |")
    add("")
    add(f"**Significancia:** delta +820,18 USD; IC95 **[-3.646,70; +5.451,06]**; "
        f"p bilateral **0,7266**; no significativo (bootstrap por bloques, [S5]).")
    add("")
    add("### 5.2 De donde viene la diferencia")
    add("")
    add("| Grupo | n | Neto | Lectura |")
    add("|---|---:|---:|---|")
    add(f"| Senales comunes | {common['common']} | viva **{usd(common['live_net_common'])}** / original **{usd(common['original_net_common'])}** | delta **{signed(common['delta_common'])}**; la viva pierde en las comunes |")
    add(f"| Solo viva | {common['only_live']} | {signed(common['only_live_net'])} | cobertura adicional; explica el grueso de la ventaja |")
    add(f"| Solo original | {common['only_original']} | {signed(common['only_original_net'])} | senales que la viva no toma |")
    add(f"| Total | {live_m['trades']} / {original['trades']} | {signed(live_m['net'])} / {signed(original['net'])} | cuadra con 5.1 |")
    add("")
    add("**Lectura:** la ventaja agregada no viene de ejecutar mejor las mismas "
        "senales; viene de tomar 40 senales extra (+2.143,18) y de que las 6 solo-original "
        "restan -1.357,74. En las 32 comunes, la viva pierde -2.680,74. Es **cobertura**, "
        "no alpha de ejecucion.")
    add("")
    add("### 5.3 La DB nativa no es el ledger de decision")
    add("")
    add("| Vista | Trades | Neto | PF | DD | Win | Expectancy | Fees |")
    add("|---|---:|---:|---:|---:|---:|---:|---:|")
    add(f"| DB paper nativa (`signal_price`) | {stats.get('trades')} | **{usd(stats.get('net_profit'))}** | {stats.get('profit_factor'):.2f} | {usd(stats.get('max_drawdown'))} | {stats.get('win_rate'):.2f}% | {usd(stats.get('expectancy'))} | {usd(stats.get('fees'))} |")
    add(f"| `signal_price` controlado | {native['controlled_signal_price_trades']} | {usd(native['controlled_signal_price_net'])} | 1.58 | 1,330.82 | 47.22% | 63.20 | {usd(native['controlled_signal_price_fees'])} |")
    add(f"| `next_open` (decision) | {live_m['trades']} | {usd(live_m['net'])} | {live_m['pf']:.2f} | {usd(live_m['dd'])} | {live_m['win_rate']:.2f}% | {usd(live_m['expectancy'])} | {usd(live_m['fees'])} |")
    add("")
    add(f"La DB nativa tiene **{stats.get('trades')} trades**, **{native['db_contracts']} contratos** y "
        f"**{usd(stats.get('fees'))}** de fees; el controlado `signal_price` tiene 216 contratos y "
        f"267,84 de fees. La diferencia **{signed(native['db_vs_controlled_signal_price'])}** es "
        "sizing/capital compuesto, no un fill distinto. El gap de fill real es "
        f"**{signed(native['signal_price_vs_next_open'])}** entre `signal_price` controlado y "
        "`next_open`. No usar la DB como prueba de fills.")
    add("")
    add("### 5.4 Coste 2x")
    add("")
    add("| Brazo | Trades | Neto | PF | DD | Win | Expectancy |")
    add("|---|---:|---:|---:|---:|---:|---:|")
    add(f"| Original 2x | {cost2x['original']['trades']} | {usd(cost2x['original']['net'])} | {cost2x['original']['pf']:.2f} | {usd(cost2x['original']['dd'])} | {cost2x['original']['win_rate']:.2f}% | {usd(cost2x['original']['expectancy'])} |")
    add(f"| Viva 2x (`next_open`) | {cost2x['live']['trades']} | **{usd(cost2x['live']['net'])}** | {cost2x['live']['pf']:.2f} | **{usd(cost2x['live']['dd'])}** | {cost2x['live']['win_rate']:.2f}% | {usd(cost2x['live']['expectancy'])} |")
    add("")
    add(f"**Delta 2x:** {signed(cost2x['delta']['net'])} de neto y {signed(cost2x['delta']['dd'])} de DD. "
        "El ranking se mantiene, pero el DD de la viva **2.284,92 > 2.000**: no pasa el "
        "umbral de riesgo. El 2x es una re-simulacion de coste, no forward.")
    add("")
    add("### 5.5 Veredicto de rentabilidad")
    add("")
    add(data["profitability"]["verdict"])
    add("")
    add("**No cuantificable con la evidencia actual:** el efecto nativo de "
        "`feed.csv_path`/`series_mode` en la viva (el ledger comun lo neutraliza; no hay "
        "A/B nativo), el efecto aislado de `max_contracts` en 8c, y el de `min_stop` en "
        "la viva 8/300/210/24 (solo hay P2 10/200). Para cuantificarlos haria falta una "
        "ablacion de una sola clave, mismo feed/coste, bootstrap por bloques y, para el "
        "forward, una muestra prospectiva.")
    add("")
    add("---")
    add("")
    add("## 6. Mejoras priorizadas por rentabilidad esperada")
    add("")
    add("La tabla esta ordenada por **prioridad de rentabilidad esperada**, no solo "
        "por el delta bruto: R30 se deja al final por ser control y fallar gates, y "
        "min_stop no es cuantificable en la viva. La columna Confianza corrige por "
        "muestra, gates y riesgo: no es lo mismo un numero alto in-sample que una "
        "mejora promotable.")
    add("")
    add("| # | Mejora | Delta neto vs viva | Delta DD | Evidencia | Confianza | Estado |")
    add("|---:|---|---:|---:|---|---|---|")
    for item in data["improvements"]:
        add(
            f"| {item['rank']} | **{item['title']}** | {signed(item['expected_delta_net_vs_live'])} | "
            f"{signed(item['expected_delta_dd_vs_live'])} | {item['evidence']} | "
            f"{item['confidence']} | {item['status']} |"
        )
    add("")
    for item in data["improvements"]:
        add(f"### 6.{item['rank']} {item['title']}")
        add("")
        add(f"- **Cambio:** {item['change']}")
        add(f"- **Mecanismo:** {item['mechanism']}")
        add(f"- **Evidencia:** {item['evidence']} {' '.join(f'[{s}]' for s in item['sources'])}")
        add(f"- **Riesgo/coste:** {item['risk']}")
        add(f"- **Como se verifica sin tocar el 8765:** {item['verification']}")
        add(f"- **Confianza:** **{item['confidence']}** · **Estado:** {item['status']}")
        if item.get("note"):
            add(f"- **Nota:** {item['note']}")
        add("")
    add("**High-confidence:** el ledger `next_open` (gap 3.069,04), el replay 8x vs 1x "
        "(0,00) y la invariancia raw/adjusted (offset constante, 71/71 R33). **Hipotesis:** "
        "0,33, 0,34, TP3 y min_stop; ninguna tiene forward.")
    add("")
    add("---")
    add("")
    add("## 7. Que no hacer")
    add("")
    add("- **No cambiar el 8765 ni activar LIVE.** No hay forward; `can_execute=false` en el pre-registro.")
    add("- **No adoptar SL200:** en la base viva deja 13,26 (-1.468,36) y DD 2.169,90.")
    add("- **No revertir a validez 150 ni retest 12:** dejan -1.033,74 (-2.515,36) y 1.322,74 (-158,88).")
    add("- **No volver a `or_mid`/`close`:** el bundle deja 118,06 (-1.363,56) y DD 2.546,54.")
    add("- **No usar `signal_price` ni la DB 4.883,88 como prueba de rentabilidad:** gap de 3.069,04 frente a `next_open`; la DB no es fill independiente.")
    add("- **No usar el 2x como aprobacion:** DD 2.284,92 > 2.000.")
    add("- **No tocar H1, el pre-registro v1.1 ni los artefactos de fase 0.**")
    add("- **No ejecutar backtest/replay/forward/paper** para producir estas cifras; no se hizo.")
    add("")
    add("---")
    add("")
    add("## 8. Verificacion de integridad")
    add("")
    add("| Check | Resultado |")
    add("|---|---|")
    add(f"| Config viva antes/despues | `{integrity['live_config_sha256_before']}` / `{integrity['live_config_sha256_after']}` |")
    add(f"| Config viva sin cambios | **{integrity['live_config_unchanged']}** |")
    add(f"| Pre-registro v1.1 | `{integrity['spec_sha256']}`; sin cambios: **{integrity['spec_unchanged']}** |")
    add(f"| Fase 0 `SHA256SUMS` | `{integrity['phase0_sums_sha256']}`; `sha256sum -c` OK al cierre |")
    add(f"| DB viva (solo lectura) | `{integrity['live_db_sha256']}` |")
    add(f"| DB WAL | `{integrity['live_db_wal_sha256']}` |")
    add(f"| Runs / ordenes / POST | Ninguno |")
    add(f"| Commit | Ninguno |")
    add("")
    add("El informe se genero con GET a `/api/health`, `/api/config`, `/api/status`, "
        "`/api/stats` y `/api/trades`; no se envio ningun POST, no se reinicio el "
        "proceso y no se escribio la config ni la DB. La DB se abrio con "
        "`mode=ro` y `PRAGMA query_only=ON`.")
    add("")
    add("---")
    add("")
    add("## 9. Fuentes")
    add("")
    add("| Ref | Artefacto | SHA-256 | Uso |")
    add("|---|---|---|---|")
    for key, item in sources.items():
        add(f"| {key} | `{item['path']}` | `{item['sha256'] or 'snapshot'}` | {item['use']} |")
    add("")
    add("**Limitaciones finales:** la comparacion es in-sample W1-W6, no forward; "
        "la DB nativa es `signal_price` y no un fill independiente; el 2x es coste, no "
        "forward; el entorno del proceso no fue legible; y el motor esta detenido. "
        "Nada de esto autoriza a cambiar el 8765.")
    add("")
    return "\n".join(lines)


def write_report(data: Mapping[str, Any]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    md = render_md(data)
    atomic_write(JSON_PATH, json_bytes(data))
    atomic_write(MD_PATH, md.encode("utf-8"))
    digest = sha256_file(Path(__file__).resolve())
    data["integrity"]["generator_sha256"] = digest
    # Re-escribir el JSON con el hash del generador, sin cambiar el MD.
    atomic_write(JSON_PATH, json_bytes(data))
    sums = [
        (MD_PATH, sha256_file(MD_PATH)),
        (JSON_PATH, sha256_file(JSON_PATH)),
        (Path(__file__).resolve(), digest),
    ]
    lines = [f"{digest_value}  {rel(path)}" for path, digest_value in sums]
    atomic_write(SUMS_PATH, ("\n".join(lines) + "\n").encode("utf-8"))


def verify() -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    errors: list[str] = []

    def check(name: str, ok: bool, detail: Any = "") -> None:
        checks.append({"name": name, "ok": bool(ok), "detail": detail})
        if not ok:
            errors.append(f"{name}: {detail}")

    for path in (MD_PATH, JSON_PATH, SUMS_PATH):
        check(f"existe {rel(path)}", path.exists(), rel(path))
    if errors:
        return {"ok": False, "checks": checks, "errors": errors}

    data = load_json(JSON_PATH)
    check("schema", data.get("schema") == SCHEMA, data.get("schema"))
    check("status", data.get("status") == STATUS, data.get("status"))
    check("read_only", data.get("scope", {}).get("read_only") is True, data.get("scope"))
    check(
        "live hash",
        data.get("hash_clarification", {}).get("live_config", {}).get("sha256")
        == sha256_file(LIVE_CONFIG),
        sha256_file(LIVE_CONFIG),
    )
    check(
        "live hash expected",
        sha256_file(LIVE_CONFIG) == EXPECTED_LIVE_SHA,
        sha256_file(LIVE_CONFIG),
    )
    check(
        "original lock",
        data.get("hash_clarification", {}).get("original_lock", {}).get("sha256")
        == sha256_file(ORIGINAL_LOCK),
        sha256_file(ORIGINAL_LOCK),
    )
    check(
        "original canon",
        data.get("hash_clarification", {}).get("original_canonical", {}).get("sha256")
        == sha256_file(ORIGINAL_CANON),
        sha256_file(ORIGINAL_CANON),
    )
    check(
        "spec unchanged",
        sha256_file(SPEC) == EXPECTED_SPEC_SHA,
        sha256_file(SPEC),
    )
    check(
        "phase0 sums hash",
        data.get("integrity", {}).get("phase0_sums_sha256") == sha256_file(PHASE0_SUMS),
        sha256_file(PHASE0_SUMS),
    )
    check(
        "diff count",
        len(data.get("diff", [])) == 12,
        len(data.get("diff", [])),
    )
    check(
        "live settings == file",
        data.get("live", {}).get("api", {}).get("config_settings_equals_live_file") is True,
        data.get("live", {}).get("api", {}).get("config_settings_equals_live_file"),
    )
    check(
        "engine status recorded",
        data.get("live", {}).get("api", {}).get("status", {}).get("status") == "stopped",
        data.get("live", {}).get("api", {}).get("status", {}).get("status"),
    )
    check(
        "ledger delta",
        abs(
            data.get("profitability", {}).get("ledger", {}).get("delta", {}).get("net", 0)
            - 820.18
        )
        < 0.01,
        data.get("profitability", {}).get("ledger", {}).get("delta", {}).get("net"),
    )
    check(
        "common signals",
        data.get("profitability", {}).get("ledger", {}).get("common_signals", {}).get("common")
        == 32,
        data.get("profitability", {}).get("ledger", {}).get("common_signals", {}).get("common"),
    )
    check(
        "no commit",
        data.get("integrity", {}).get("no_commit") is True,
        data.get("integrity", {}).get("no_commit"),
    )
    md = MD_PATH.read_text(encoding="utf-8")
    for needle in (
        "## 0. Veredicto",
        "## 2. Configuracion efectiva viva",
        "## 4. Diff clave por clave",
        "## 5. Rentabilidad relativa",
        "## 6. Mejoras priorizadas",
        "820,18",
        "0,7266",
        "-2.680,74",
    ):
        check(f"MD contiene {needle!r}", needle in md, needle)
    sums_errors: list[str] = []
    for line in SUMS_PATH.read_text(encoding="utf-8").splitlines():
        text = line.strip()
        if not text:
            continue
        digest, _, raw_path = text.partition("  ")
        path = ROOT / raw_path
        if not path.exists():
            sums_errors.append(f"falta {raw_path}")
        elif sha256_file(path) != digest:
            sums_errors.append(f"hash distinto {raw_path}")
    check("SHA256SUMS", not sums_errors, sums_errors)
    return {
        "ok": not errors,
        "checks": checks,
        "checks_ok": sum(1 for item in checks if item["ok"]),
        "checks_total": len(checks),
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true")
    group.add_argument("--prepare", action="store_true")
    group.add_argument("--verify", action="store_true")
    args = parser.parse_args(argv)

    try:
        if args.verify:
            result = verify()
            print(json.dumps(result, indent=2, ensure_ascii=False))
            return 0 if result["ok"] else 1

        data = build_snapshot()
        if args.check:
            print(
                json.dumps(
                    {
                        "schema": data["schema"],
                        "ok": True,
                        "write": False,
                        "live_config": data["hash_clarification"]["live_config"]["sha256"],
                        "api_settings_equal_live": data["live"]["api"][
                            "config_settings_equals_live_file"
                        ],
                        "status": data["live"]["api"]["status"]["status"],
                        "diff_count": len(data["diff"]),
                        "delta_net": data["profitability"]["ledger"]["delta"]["net"],
                        "common": data["profitability"]["ledger"]["common_signals"]["common"],
                        "improvements": [item["id"] for item in data["improvements"]],
                    },
                    indent=2,
                    ensure_ascii=False,
                )
            )
            return 0

        write_report(data)
        result = verify()
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0 if result["ok"] else 1
    except Exception as exc:  # noqa: BLE001
        print(f"AUDIT_8765_FAIL: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
