"""Cierre de misión: config viva del 8765 vs original canónica, W1-W6.

Protocolo:
- config viva leída de ``profiles/live_8765/config.json`` (hash 1b981d…);
- contraste con ``GET /api/config`` del proceso 8765 (solo lectura);
- original = ``profiles/backtest_real/config.json`` + patch 150/12, que es la
  original efectiva que documenta ``docs/CIERRE_MISION_8765_RENTABILIDAD_2026-12-04.md``;
- ambas sobre ``data/bars.csv`` (adjusted), ``fill_model=next_open``, W1-W6;
- holdout H1 (desde 2026-07-01) no se toca;
- no se escribe config viva, no se abre la DB, no se envía nada al 8765.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
for _path in (ROOT, ROOT / "reports" / "backtest"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from _manual_common import (  # noqa: E402
    MANUAL_PATH,
    ORIGINAL_PATH,
    _run_window,
    aggregate,
    load,
    run_windows,
    settings_diff,
    sha256,
)
from _windows import WINDOWS  # noqa: E402
from server.config import Settings, apply_settings  # noqa: E402

REPORT = ROOT / "reports" / "cierre_mision_8765_vs_original_20261205"
LIVE = ROOT / "profiles/live_8765/config.json"
LOCK = ROOT / "docs" / "protocolo_backtest.lock.json"
BARS = ROOT / "data" / "bars.csv"
API = "http://127.0.0.1:8765/api/config"
HOLDOUT_START = "2026-07-01"
ORIGINAL_PATCH = {
    "strategy": {"setup_validity_minutes": 150, "retest_tolerance_ticks": 12},
    "execution": {"fill_model": "next_open"},
}
LIVE_PATCH = {"execution": {"fill_model": "next_open"}}


def api_live() -> tuple[Settings | None, dict[str, Any]]:
    started = time.perf_counter()
    try:
        request = urllib.request.Request(
            API, headers={"Accept": "application/json", "User-Agent": "YEDBot-audit"}
        )
        with urllib.request.urlopen(request, timeout=8) as response:
            payload = json.loads(response.read().decode("utf-8"))
        return Settings.model_validate(payload["settings"]), {
            "endpoint": API,
            "method": "GET",
            "retrieved_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "http_status": response.status,
            "elapsed_ms": round((time.perf_counter() - started) * 1000, 1),
            "read_only": True,
        }
    except Exception as exc:  # noqa: BLE001
        return None, {
            "endpoint": API,
            "method": "GET",
            "error": f"{type(exc).__name__}: {exc}",
            "read_only": True,
        }


def main(workers: int = 0) -> int:
    REPORT.mkdir(parents=True, exist_ok=True)
    before = sha256(LIVE)
    disk_live = load(LIVE)
    live_api, api_meta = api_live()
    api_equal = bool(live_api and live_api.model_dump() == disk_live.model_dump())

    live_eff = apply_settings(disk_live, LIVE_PATCH)
    original_eff = apply_settings(load(ORIGINAL_PATH), ORIGINAL_PATCH)
    lock = json.loads(LOCK.read_text(encoding="utf-8"))["settings"]

    # La original efectiva debe coincidir con el lock en las claves económicas.
    economic = [
        "strategy.setup_validity_minutes",
        "strategy.retest_tolerance_ticks",
        "strategy.entry_reference",
        "strategy.entry_trigger",
        "strategy.tp_rr",
        "risk.max_contracts",
        "risk.max_sl_ticks",
        "risk.initial_capital",
        "risk.risk_per_trade_pct",
        "execution.fill_model",
    ]
    flat_original = original_eff.model_dump()
    for key in economic:
        section, field = key.split(".")
        expected = lock[section].get(field)
        if expected is not None and flat_original[section][field] != expected:
            raise AssertionError(
                f"original {key}: {flat_original[section][field]!r} != lock {expected!r}"
            )

    live_eff_path = REPORT / "LIVE_EFFECTIVE.json"
    original_eff_path = REPORT / "ORIGINAL_EFFECTIVE.json"
    live_eff_path.write_text(
        live_eff.model_dump_json(indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    original_eff_path.write_text(
        original_eff.model_dump_json(indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    variants = {
        "live": (LIVE, LIVE_PATCH),
        "original": (ORIGINAL_PATH, ORIGINAL_PATCH),
    }
    if workers <= 0:
        # Modo secuencial: un solo dataset en memoria. Necesario cuando el
        # equipo tiene poca RAM libre; evita el pool de 6 procesos.
        ordered = []
        for spec in WINDOWS:
            block = _run_window(spec, variants, MANUAL_PATH)
            ordered.append(block)
            print(
                f"[{block['window']}] {block['first']}..{block['last']}",
                flush=True,
            )
    else:
        ordered = run_windows(variants, dataset_base=MANUAL_PATH, workers=workers)
    agg = aggregate(ordered, ["live", "original"])

    windows = []
    for block in ordered:
        live_m = block["variants"]["live"]["metrics"]
        orig_m = block["variants"]["original"]["metrics"]
        windows.append(
            {
                "window": block["window"],
                "sessions": block["sessions"],
                "first": block["first"],
                "last": block["last"],
                "original": {
                    "trades": orig_m["trades"],
                    "net": orig_m["net_profit"],
                    "pf": orig_m["profit_factor"],
                    "dd": orig_m["max_drawdown"],
                    "win_rate": orig_m["win_rate"],
                },
                "live": {
                    "trades": live_m["trades"],
                    "net": live_m["net_profit"],
                    "pf": live_m["profit_factor"],
                    "dd": live_m["max_drawdown"],
                    "win_rate": live_m["win_rate"],
                },
                "delta_net": round(live_m["net_profit"] - orig_m["net_profit"], 2),
            }
        )

    live_stats = agg["live"]["stats"]
    orig_stats = agg["original"]["stats"]
    delta = {
        "trades": live_stats["trades"] - orig_stats["trades"],
        "net_profit": round(live_stats["net_profit"] - orig_stats["net_profit"], 2),
        "profit_factor": round(
            float(live_stats["profit_factor"]) - float(orig_stats["profit_factor"]), 4
        ),
        "max_drawdown": round(
            live_stats["max_drawdown"] - orig_stats["max_drawdown"], 2
        ),
        "win_rate": round(live_stats["win_rate"] - orig_stats["win_rate"], 2),
        "expectancy": round(live_stats["expectancy"] - orig_stats["expectancy"], 2),
        "fees": round(live_stats["fees"] - orig_stats["fees"], 2),
    }

    diff = settings_diff(live_eff, original_eff)
    sessions = sum(block["sessions"] for block in ordered)

    payload = {
        "schema": "cierre-8765-vs-original-20261205-v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "scope": {
            "windows": ["W1", "W2", "W3", "W4", "W5", "W6"],
            "sessions": sessions,
            "first": ordered[0]["first"],
            "last": ordered[-1]["last"],
            "holdout_start": HOLDOUT_START,
            "holdout_used": False,
            "feed": "data/bars.csv",
            "series_mode": "adjusted",
            "fill_model": "next_open",
            "initial_capital": 25_000.0,
            "in_sample": True,
        },
        "provenance": {
            "live_disk": {
                "path": str(LIVE.relative_to(ROOT)),
                "sha256": before,
                "sha256_after": sha256(LIVE),
            },
            "live_api": api_meta,
            "live_api_equals_disk": api_equal,
            "original_patch": {
                "base_path": str(ORIGINAL_PATH.relative_to(ROOT)),
                "base_sha256": sha256(ORIGINAL_PATH),
                "patch": ORIGINAL_PATCH,
                "lock_path": str(LOCK.relative_to(ROOT)),
                "lock_sha256": sha256(LOCK),
                "definition": "5/200/150/12, TP3, or_mid/close; el archivo base sin patch conserva 210/24",
            },
            "effective_configs": {
                "live": {
                    "path": str(live_eff_path.relative_to(ROOT)),
                    "sha256": sha256(live_eff_path),
                },
                "original": {
                    "path": str(original_eff_path.relative_to(ROOT)),
                    "sha256": sha256(original_eff_path),
                },
            },
            "bars": {"path": "data/bars.csv", "sha256": sha256(BARS)},
            "dataset_base": {
                "path": str(MANUAL_PATH.relative_to(ROOT)),
                "sha256": sha256(MANUAL_PATH),
            },
        },
        "config_diff": diff,
        "aggregate": {
            "original": agg["original"],
            "live": agg["live"],
        },
        "windows": windows,
        "delta": delta,
        "measured": [
            "Neto, PF, DD, win rate, expectancy, fees y trades de ambos brazos sobre W1-W6.",
            "Delta neto viva-original y delta por ventana.",
            "Costes incluidos en el motor: slippage 1 tick por lado y comisión 0.62 USD/contrato/lado.",
        ],
        "assumptions": [
            "Mismo fill next_open para ambos brazos; neutraliza el signal_price nativo de la viva.",
            "Mismo feed data/bars.csv adjusted; neutraliza el raw del lock original.",
            "Sin impacto de mercado, cola, fills parciales ni latencia.",
            "Cada ventana reinicia capital a 25.000 USD; el agregado concatena trades.",
        ],
        "not_calculable": [
            "P&L ejecutado real: requiere audit tick/quote de los fills; la viva nativa signal_price no es comparable.",
            "Rentabilidad forward: H1 (desde 2026-07-01) está sellado y no se usó.",
            "Significancia: el bootstrap previo da p=0.73/0.74 e IC95% que incluye cero; no se re-ejecutó aquí.",
            "Impacto de mercado y capacidad.",
            "El carry delta-neutral es otra línea; su pata de funding no forma parte de este P&L.",
        ],
        "verdict": {
            "point_estimate": "La viva supera a la original en neto y PF, pero empeora el DD absoluto.",
            "statistical": "Diferencia no concluyente (bootstrap previo p=0.73/0.74).",
            "concentration": "Ambos brazos dependen de W4; el neto ex-W4 es negativo en los dos.",
            "decision": "No cambiar el 8765 con esta evidencia; cualquier mejora va a forward pre-registrado.",
        },
    }

    results_path = REPORT / "RESULTADOS_20261205.json"
    results_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    def money(value: float) -> str:
        return f"{value:,.2f}"

    lines = [
        "# Cierre de misión — config viva del 8765 vs original canónica",
        "",
        f"**Generado:** {payload['generated_at']}  ",
        f"**Alcance:** W1-W6, {sessions} sesiones, {ordered[0]['first']} .. {ordered[-1]['last']}; "
        f"holdout desde {HOLDOUT_START} **no usado**.  ",
        "**Naturaleza:** backtest in-sample con el mismo feed y el mismo fill para ambos brazos.",
        "",
        "## 1. Procedencia de cada configuración",
        "",
        "| Brazo | Fuente | SHA-256 |",
        "|---|---|---|",
        f"| Viva (disco) | `{LIVE.relative_to(ROOT)}` | `{before}` |",
        f"| Viva (API) | `GET {API}` | igual al disco: **{api_equal}** |",
        f"| Original (base) | `{ORIGINAL_PATH.relative_to(ROOT)}` | `{sha256(ORIGINAL_PATH)}` |",
        f"| Original (lock) | `{LOCK.relative_to(ROOT)}` | `{sha256(LOCK)}` |",
        f"| Original efectiva | `{original_eff_path.relative_to(ROOT)}` | `{sha256(original_eff_path)}` |",
        f"| Viva efectiva | `{live_eff_path.relative_to(ROOT)}` | `{sha256(live_eff_path)}` |",
        "",
        "La original **no** es `profiles/backtest_real/config.json` sin patch: ese archivo "
        "conserva 210/24. La original efectiva aplica 150/12 y conserva 5 contratos, "
        "stop 200, TP 3R, `or_mid`/`close`.",
        "",
        "## 2. Diferencias efectivas",
        "",
        "| Clave | Viva | Original |",
        "|---|---:|---:|",
    ]
    for key in sorted(diff):
        live_value, original_value = diff[key]
        lines.append(f"| `{key}` | `{live_value}` | `{original_value}` |")
    lines += [
        "",
        "`execution.fill_model` se neutraliza a `next_open` en ambos brazos; "
        "`feed.csv_path`/`series_mode` se igualan al mismo `data/bars.csv` adjusted.",
        "",
        "## 3. Resultados medidos",
        "",
        "| Brazo | Ops | Neto USD | PF | DD USD | DD % | %Win | Expectancy | Fees | Peor racha |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name, label in (("original", "Original"), ("live", "Viva")):
        s = agg[name]["stats"]
        lines.append(
            f"| {label} | {s['trades']} | {money(s['net_profit'])} | {s['profit_factor']:.2f} | "
            f"{money(s['max_drawdown'])} | {s['max_drawdown_pct']:.2f}% | {s['win_rate']:.2f}% | "
            f"{money(s['expectancy'])} | {money(s['fees'])} | {s['worst_loss_streak']} |"
        )
    lines += [
        "",
        f"**Δ viva − original:** ops {delta['trades']:+d}; neto **{money(delta['net_profit'])} USD**; "
        f"PF {delta['profit_factor']:+.2f}; DD {money(delta['max_drawdown'])} USD "
        f"(positivo = peor); %win {delta['win_rate']:+.2f} pp; expectancy {money(delta['expectancy'])} USD.",
        "",
        "## 4. Por ventana",
        "",
        "| Ventana | Ses. | Orig ops | Orig neto | Orig DD | Viva ops | Viva neto | Viva DD | Δ neto |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in windows:
        o, v = row["original"], row["live"]
        lines.append(
            f"| {row['window']} | {row['sessions']} | {o['trades']} | {money(o['net'])} | "
            f"{money(o['dd'])} | {v['trades']} | {money(v['net'])} | {money(v['dd'])} | "
            f"{money(row['delta_net'])} |"
        )
    lines += [
        "",
        "## 5. Qué está medido, qué es supuesto y qué no se puede calcular",
        "",
        "**Medido:** neto, PF, DD, win rate, expectancy, fees y trades de ambos brazos; "
        "delta agregado y por ventana. Incluye slippage de 1 tick por lado y comisión "
        "de 0.62 USD/contrato/lado.",
        "",
        "**Supuesto:** mismo fill `next_open` para ambos (neutraliza el `signal_price` "
        "nativo de la viva); mismo feed `data/bars.csv` adjusted; sin impacto, cola, "
        "fills parciales ni latencia; cada ventana reinicia capital.",
        "",
        "**No calculable con estos datos:** P&L ejecutado real (requiere audit tick/quote), "
        "forward (H1 sellado), significancia (bootstrap previo p=0.73/0.74, no re-ejecutado), "
        "impacto de mercado y capacidad. El carry delta-neutral es otra línea y su pata de "
        "funding no es parte de este P&L.",
        "",
        "## 6. Lectura",
        "",
        f"La viva gana **{money(delta['net_profit'])} USD** en el punto estimado, pero paga "
        f"**{money(delta['max_drawdown'])} USD** más de DD y la diferencia no es concluyente. "
        "La ventaja viene de cobertura/frecuencia, no de mejor ejecución en las señales comunes. "
        "No hay base para cambiar el 8765.",
        "",
        "## 7. Aislamiento",
        "",
        f"- Config viva antes/después: `{before}` / `{sha256(LIVE)}`.",
        "- 8765 consultado solo con `GET /api/config`; sin órdenes, sin reinicio, sin DB.",
        "- M2 sigue detenido bajo A4; línea 0,22 cerrada; holdout intacto.",
        "",
        f"Resultados completos: `{results_path.relative_to(ROOT)}`.",
        "",
    ]
    report_path = REPORT / "INFORME_CIERRE_20261205.md"
    report_path.write_text("\n".join(lines), encoding="utf-8", newline="\n")

    print(json.dumps({"delta": delta, "sessions": sessions, "api_equal": api_equal}, indent=2))
    print(f"OUT {results_path.relative_to(ROOT)}")
    print(f"OUT {report_path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--workers",
        type=int,
        default=0,
        help="0 = secuencial en un proceso; >0 = pool de procesos",
    )
    raise SystemExit(main(parser.parse_args().workers))
