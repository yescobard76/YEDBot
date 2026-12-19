#!/usr/bin/env python3
"""Genera el informe del estudio 8765 vs original a partir del run sellado.

No ejecuta la estrategia: lee RESULTS.json, TRADES_*.csv y los artefactos de
evidencia, recalcula la esperanza con bootstrap por bloques y escribe el
informe y EVIDENCIA.json.
"""

from __future__ import annotations

import hashlib
import json
import random
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "research-kit/estudios/8765_vs_original_20261206"
REPORT_DIR = ROOT / "reports/8765_vs_original_kit_20261206"
EVIDENCE = ROOT / "logs/8765_20261206"
V3 = ROOT / "var/bot8765_dd_study/v3_20261206"
CAPITAL = 25_000.0
BLOCK = 20
RESAMPLES = 10_000

sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "reports" / "backtest"))
from server.config import Settings  # noqa: E402


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def flatten(value, prefix: str = "") -> dict:
    out: dict = {}
    if isinstance(value, dict):
        for key, item in value.items():
            out.update(flatten(item, f"{prefix}.{key}" if prefix else key))
    else:
        out[prefix] = value
    return out


def latest_run() -> Path:
    runs = sorted((STUDY / "runs").glob("*/RESULTS.json"))
    if len(runs) != 1:
        raise SystemExit(f"se esperaba un unico RESULTS.json, hay {len(runs)}")
    return runs[0]


def load_trades(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines()[1:]:
        if not line.strip():
            continue
        parts = line.split(",")
        rows.append(
            {
                "window": parts[0],
                "qty": int(parts[5]),
                "pnl": float(parts[8]),
                "fees": float(parts[9]),
                "r_multiple": float(parts[10]) if parts[10] else 0.0,
                "exit_ts": int(parts[3]),
            }
        )
    return rows


def bootstrap_means(pnls: list[float], seed: int) -> list[float]:
    rng = random.Random(seed)
    means = []
    for _ in range(RESAMPLES):
        sample: list[float] = []
        while len(sample) < len(pnls):
            start = rng.randrange(len(pnls))
            sample.extend(pnls[start : start + BLOCK])
        sample = sample[: len(pnls)]
        means.append(sum(sample) / len(sample))
    return means


def ci(values: list[float]) -> tuple[float, float]:
    ordered = sorted(values)
    return ordered[int(0.025 * len(ordered))], ordered[int(0.975 * len(ordered)) - 1]


def fmt(value: float | None, digits: int = 2) -> str:
    if value is None:
        return "n/a"
    return f"{value:,.{digits}f}"


def pct(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"{value:+.1f}%"


def value_label(value) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:g}"
    return str(value)


def main() -> int:
    results_path = latest_run()
    run_dir = results_path.parent
    data = json.loads(results_path.read_text(encoding="utf-8"))
    arms = data["arms"]

    manual_dump = Settings.model_validate_json((STUDY / "configs/manual.json").read_text(encoding="utf-8")).model_dump()
    executed_dump = Settings.model_validate_json((STUDY / "configs/original.json").read_text(encoding="utf-8")).model_dump()
    canon_path = ROOT / "reports/comparacion_viva_vs_original_raw_20261204/original_canonica_raw.json"
    original_dump = Settings.model_validate_json(canon_path.read_text(encoding="utf-8")).model_dump()
    trading_fields = ("strategy", "risk", "execution", "orb", "smt")
    if {key: original_dump.get(key) for key in trading_fields} != {
        key: executed_dump.get(key) for key in trading_fields
    }:
        raise SystemExit("la copia ejecutada difiere de la original canonica en estrategia/riesgo/ejecucion")
    fm, fo = flatten(manual_dump), flatten(original_dump)
    diff = [(key, fm.get(key), fo.get(key)) for key in sorted(set(fm) | set(fo)) if fm.get(key) != fo.get(key)]

    trades = {name: load_trades(run_dir / f"TRADES_{name}.csv") for name in arms}
    pnls = {name: [row["pnl"] for row in trades[name]] for name in arms}
    means = {name: bootstrap_means(pnls[name], seed=20261206 + index) for index, name in enumerate(sorted(arms))}
    ci_base = {name: ci(means[name]) for name in arms}
    delta_means = [a - b for a, b in zip(means["manual"], means["original"])]
    ci_delta = ci(delta_means)

    m, o = arms["manual"]["metrics"], arms["original"]["metrics"]
    delta_net = round(float(m["net_profit"]) - float(o["net_profit"]), 2)
    delta_pct = round(delta_net / float(o["net_profit"]) * 100, 2) if float(o["net_profit"]) else None
    delta_exp = round(float(m["expectancy"]) - float(o["expectancy"]), 2)
    delta_dd = round(float(m["max_drawdown"]) - float(o["max_drawdown"]), 2)
    delta_pf = round(float(m["profit_factor"]) - float(o["profit_factor"]), 2)
    delta_trades = int(m["trades"]) - int(o["trades"])
    significant = ci_delta[0] > 0 or ci_delta[1] < 0

    if delta_net > 0 and delta_dd <= 0:
        verdict = "MEJOR"
    elif delta_net > 0:
        verdict = "MEJOR EN NETO, PEOR EN RIESGO"
    elif delta_net < 0:
        verdict = "PEOR"
    else:
        verdict = "EQUIVALENTE"
    if not significant:
        verdict += " · NO CONCLUYENTE (IC95% de la diferencia incluye 0)"

    candidates = []
    for name, payload in arms.items():
        if name in {"manual", "original", "manual_cost2x", "original_cost2x"}:
            continue
        base = arms["manual"]
        d_net = round(float(payload["metrics"]["net_profit"]) - float(base["metrics"]["net_profit"]), 2)
        d_dd = round(float(payload["metrics"]["max_drawdown"]) - float(base["metrics"]["max_drawdown"]), 2)
        d_exp = round(float(payload["metrics"]["expectancy"]) - float(base["metrics"]["expectancy"]), 2)
        ci_low, ci_high = ci([a - b for a, b in zip(means[name], means["manual"])])
        patch_flat = flatten(payload["patch"])
        changes = ", ".join(
            f"`{key}`: {value_label(fm.get(key))} → {value_label(value)}"
            for key, value in patch_flat.items()
        )
        risk = (
            "bajo (cota de cola; no cambia la selección)"
            if name == "manual_c5"
            else "requiere validación aparte"
        )
        candidates.append(
            {
                "name": name,
                "label": payload["label"],
                "changes": changes,
                "delta_net": d_net,
                "delta_dd": d_dd,
                "delta_exp": d_exp,
                "ci": [round(ci_low, 2), round(ci_high, 2)],
                "trades": payload["trades"],
                "risk": risk,
                "positive": d_net > 0,
            }
        )
    candidates.sort(key=lambda row: row["delta_net"], reverse=True)

    manual2 = arms["manual_cost2x"]["metrics"]
    original2 = arms["original_cost2x"]["metrics"]
    delta_cost2x = round(float(manual2["net_profit"]) - float(original2["net_profit"]), 2)

    process = json.loads((EVIDENCE / "PROCESS_EVIDENCE.json").read_text(encoding="utf-8"))
    api = json.loads((EVIDENCE / "api_config.json").read_text(encoding="utf-8"))
    api_canonical = hashlib.sha256(
        json.dumps(api["settings"], sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()
    live_file = json.loads((ROOT / "profiles/live_8765/config.json").read_text(encoding="utf-8"))
    live_canonical = hashlib.sha256(
        json.dumps(live_file, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()
    copy_file = json.loads((STUDY / "configs/manual.json").read_text(encoding="utf-8"))
    copy_canonical = hashlib.sha256(
        json.dumps(copy_file, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()
    if not (api_canonical == live_canonical == copy_canonical):
        raise SystemExit("el canonico de la API, del archivo vivo y de la copia no coinciden")
    status = json.loads((EVIDENCE / "api_status.json").read_text(encoding="utf-8"))

    verification_path = EVIDENCE / "FINAL_VERIFICATION.json"
    verification = (
        json.loads(verification_path.read_text(encoding="utf-8")) if verification_path.exists() else None
    )

    def metric_row(name: str) -> str:
        arm = arms[name]
        metrics = arm["metrics"]
        costs = arm["costs"]
        return (
            f"| {arm['label']} | {metrics['trades']} | {fmt(metrics['net_profit'])} | "
            f"{fmt(float(metrics['net_profit']) / CAPITAL * 100)}% | {fmt(metrics['max_drawdown'])} | "
            f"{metrics['max_drawdown_pct']:.2f}% | {metrics['profit_factor']:.2f} | "
            f"{metrics['win_rate']:.1f}% | {fmt(metrics['expectancy'])} | "
            f"{fmt(costs['commission_usd'])} | {fmt(costs['slippage_usd'])} | {fmt(costs['total_usd'])} |"
        )

    diff_rows = "\n".join(
        f"| `{key}` | {value_label(a)} | {value_label(b)} | "
        f"{'sí (normalizado en el run)' if key.startswith(('feed.', 'execution.fill_model')) else 'no'} |"
        for key, a, b in diff
    )

    improvement_rows = "\n".join(
        f"| {row['label']} | {row['changes']} | {row['delta_net']:+,.2f} | {row['delta_dd']:+,.2f} | "
        f"{row['delta_exp']:+,.2f} | [{row['ci'][0]:+,.2f}; {row['ci'][1]:+,.2f}] | {row['risk']} |"
        for row in candidates
    )

    positives = [row for row in candidates if row["positive"]]
    if positives:
        best = positives[0]
        improvement_sentence = (
            f"La única ablación con delta neto positivo es **{best['label']}** "
            f"({best['delta_net']:+,.2f} USD, IC95% [{best['ci'][0]:+,.2f}; {best['ci'][1]:+,.2f}]), "
            f"con DD {best['delta_dd']:+,.2f}. No se aplica: requiere validación fuera de esta muestra."
            if len(positives) == 1
            else f"Hay {len(positives)} ablaciones con delta positivo; la mayor es **{best['label']}** "
            f"({best['delta_net']:+,.2f} USD). Ninguna se aplica."
        )
    else:
        improvement_sentence = (
            "Ninguna de las ablaciones mejora el neto de la configuración viva en esta serie; "
            "no hay una mejora de estrategia que proponer con evidencia medida."
        )

    lines: list[str] = []
    lines.append("# Valoración de rentabilidad — config viva del 8765 vs original establecida")
    lines.append("")
    lines.append("**Fecha:** 2026-12-06 · **Estudio:** `8765-VS-ORIGINAL-20261206-01` · **Run:** "
                 f"`{run_dir.relative_to(ROOT).as_posix()}`")
    lines.append("")
    lines.append("**Naturaleza:** simulación determinista sobre la serie histórica del kit, ejecutada una sola vez "
                 "bajo cerradura one-shot. No se tocó el proceso del 8765, ni su config, ni su DB, ni el paquete v3.")
    lines.append("")
    lines.append("## 1. Veredicto")
    lines.append("")
    lines.append(f"**{verdict.split(' · ')[0]}.** La config viva deja **{delta_net:+,.2f} USD** "
                 f"({pct(delta_pct)} sobre el neto original) frente a la original, con una esperanza "
                 f"**{delta_exp:+,.2f} USD/op** y un drawdown **{delta_dd:+,.2f} USD** "
                 f"(PF {delta_pf:+.2f}, {delta_trades:+d} operaciones).")
    lines.append("")
    lines.append(
        f"El diferencial de neto ({delta_net:+,.2f} USD, {delta_net / CAPITAL * 100:+.2f} pp sobre capital) "
        f"viene de {delta_trades:+d} operaciones más: la esperanza solo cambia {delta_exp:+,.2f} USD/op. "
        "No es una ventaja de ejecución demostrada."
    )
    lines.append("")
    if not significant:
        lines.append(f"El IC95% bootstrap por bloques de la diferencia de esperanza es "
                     f"**[{ci_delta[0]:+,.2f}; {ci_delta[1]:+,.2f}] USD/op**: incluye cero, así que la "
                     "diferencia **no es concluyente** con esta muestra.")
        lines.append("")
    lines.append(f"Regla preregistrada: {verdict.split(' · ')[0]}. No se promueve ningún cambio a la config viva.")
    lines.append("")
    lines.append("## 2. Configuración viva fijada por hash")
    lines.append("")
    lines.append("La config efectiva **no** se tomó de un archivo supuesto: se leyó de `GET /api/config` del proceso "
                 f"PID **{process['pid']}** (arranque {process['start_time_local']}), que sirve `engine.settings`.")
    lines.append("")
    lines.append("| Evidencia | Valor |")
    lines.append("|---|---|")
    lines.append(f"| `GET /api/config` → `settings` (canónico) | `{api_canonical}` |")
    lines.append(f"| Archivo vivo, SHA-256 de bytes | `{process['config_file_sha256']}` |")
    lines.append(f"| Archivo vivo, canónico (objeto) | `{live_canonical}` |")
    lines.append(f"| Copia del estudio, bytes | `{sha(STUDY / 'configs/manual.json')}` |")
    lines.append(f"| Copia del estudio, canónico | `{copy_canonical}` |")
    lines.append(f"| `settings` de la API == archivo vivo | **{api['settings'] == live_file}** |")
    lines.append(f"| Respuesta cruda `GET /api/config` | `{process['api_config_sha256']}` |")
    lines.append(f"| `GET /api/status` | modo `{status.get('mode')}`, estado `{status.get('status')}` |")
    lines.append(f"| Listener | `{process['listener']}` |")
    lines.append(f"| Evidencia de proceso | `logs/8765_20261206/PROCESS_EVIDENCE.json` (`{sha(EVIDENCE / 'PROCESS_EVIDENCE.json')}`) |")
    lines.append("")
    lines.append("La igualdad API==archivo se comprobó campo a campo; el canónico de la API, el del archivo vivo y "
                 "el de la copia coinciden. La copia usada por el run es `configs/manual.json` (bytes distintos por "
                 "indentación, mismo objeto).")
    lines.append("")
    lines.append("## 3. Configuración original de referencia")
    lines.append("")
    lines.append("| Artefacto | Ruta | SHA-256 |")
    lines.append("|---|---|---|")
    lines.append(f"| Original canónica (protocolo, feed raw) | `reports/comparacion_viva_vs_original_raw_20261204/original_canonica_raw.json` | `{sha(canon_path)}` |")
    lines.append(f"| Original efectiva ejecutada (feed adjusted) | `reports/cierre_mision_8765_vs_original_20261205/ORIGINAL_EFFECTIVE.json` | `{sha(ROOT / 'reports/cierre_mision_8765_vs_original_20261205/ORIGINAL_EFFECTIVE.json')}` |")
    lines.append(f"| Copia del estudio | `research-kit/estudios/8765_vs_original_20261206/configs/original.json` | `{sha(STUDY / 'configs/original.json')}` |")
    lines.append(f"| Lock del protocolo | `docs/protocolo_backtest.lock.json` | `{sha(ROOT / 'docs/protocolo_backtest.lock.json')}` |")
    lines.append("")
    lines.append("Parámetros canónicos: **5 contratos, SL 200 ticks, validez 150 min, retest 12 ticks, TP 3R, "
                 "`or_mid`/`close`, `next_open`**. La copia ejecutada coincide con la canónica en `strategy`, `risk`, "
                 "`execution`, `orb` y `smt`; solo difiere el `feed`, que se normaliza a la serie del kit en el run.")
    lines.append("")
    lines.append("## 4. Diff parámetro a parámetro")
    lines.append("")
    lines.append(f"Diff calculado sobre `Settings.model_dump()` (no sobre texto), {len(diff)} claves distintas:")
    lines.append("")
    lines.append("| Clave | Viva | Original | ¿Se normaliza para medir? |")
    lines.append("|---|---|---|---|")
    lines.append(diff_rows)
    lines.append("")
    lines.append("Las claves de `feed` y `execution.fill_model` se igualan en el run para que la comparación mida "
                 "la estrategia y no la diferencia de feed/fill. Las de `strategy` y `risk` se dejan como están: "
                 "son parte de lo que se compara.")
    lines.append("")
    lines.append("## 5. Método ejecutado")
    lines.append("")
    lines.append(f"- Dataset: `{data['inputs']['csv']}` (`{data['inputs']['csv_sha256']}`), 1m roll-adjusted, "
                 f"{data['inputs']['evaluated_sessions']} sesiones, 2025-01-10 → 2026-06-30.")
    lines.append("- Ventanas: W1–W6 (54/61/63/63/60/61 sesiones), las mismas para todos los brazos.")
    lines.append("- Motor: `server.backtest._simulate` + `prepare_dataset`, el mismo del paquete v3; "
                 f"identidad del código `{data['inputs']['engine_sha256']}` (`compute_code_hash` sobre `server/` y `tests/`). "
                 f"El sello del estudio fija además `server_tree_sha256` = `{json.loads((STUDY / 'SEAL.json').read_text(encoding='utf-8'))['server_tree_sha256']}`.")
    lines.append("- Normalización: `next_open` en ambos brazos; costes nativos 0,62 USD/lado y 1 tick; capital 25.000 USD.")
    lines.append(f"- Run único: claim `{sha(STUDY / 'RUN_CLAIM.json')}`, sello `{data['inputs']['seal_sha256']}`, "
                 f"resultados `{sha(results_path)}`.")
    lines.append("- Agregación: ledger de las seis ventanas concatenado y métricas recalculadas con `compute_stats`; "
                 "cada ventana se simuló con capital 25.000 USD (convención del repo).")
    lines.append("- Costes: comisión = suma de `fees` del ledger; slippage = Σ cantidad × 2 lados × ticks × 0,25 × 2,0 "
                 "(va embebido en el precio de fill, no es una medida independiente).")
    lines.append("")
    lines.append("## 6. Métricas comparables")
    lines.append("")
    lines.append("| Brazo | Ops | Neto USD | Retorno acumulado | DD máx USD | DD % | PF | Win % | Esperanza USD/op | Comisión | Slippage | Coste total |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    lines.append(metric_row("manual"))
    lines.append(metric_row("original"))
    lines.append("")
    lines.append("Ablaciones (una clave por brazo, desde la viva):")
    lines.append("")
    lines.append("| Brazo | Ops | Neto USD | DD USD | PF | Esperanza | Coste total |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|")
    for name in ("manual_tp3", "manual_sl200", "manual_freq", "manual_entry", "manual_c5", "manual_minstop"):
        arm = arms[name]
        metrics = arm["metrics"]
        lines.append(
            f"| {arm['label']} | {metrics['trades']} | {fmt(metrics['net_profit'])} | "
            f"{fmt(metrics['max_drawdown'])} | {metrics['profit_factor']:.2f} | {fmt(metrics['expectancy'])} | "
            f"{fmt(arm['costs']['total_usd'])} |"
        )
    lines.append("")
    lines.append("Esperanza con IC95% bootstrap por bloques (20 operaciones, 10.000 remuestreos):")
    lines.append("")
    lines.append("| Brazo | Esperanza | IC95% |")
    lines.append("|---|---:|---|")
    for name in ("manual", "original"):
        lines.append(
            f"| {arms[name]['label']} | {fmt(arms[name]['metrics']['expectancy'])} | "
            f"[{ci_base[name][0]:+,.2f}; {ci_base[name][1]:+,.2f}] |"
        )
    lines.append(f"| **Diferencia (viva − original)** | **{delta_exp:+,.2f}** | **[{ci_delta[0]:+,.2f}; {ci_delta[1]:+,.2f}]** |")
    lines.append("")
    lines.append("Estrés de costes 2× (comisión 1,24/lado, slippage 2 ticks):")
    lines.append("")
    lines.append("| Brazo | Neto | DD | PF | Esperanza |")
    lines.append("|---|---:|---:|---:|---:|")
    for name in ("manual_cost2x", "original_cost2x"):
        metrics = arms[name]["metrics"]
        lines.append(
            f"| {arms[name]['label']} | {fmt(metrics['net_profit'])} | {fmt(metrics['max_drawdown'])} | "
            f"{metrics['profit_factor']:.2f} | {fmt(metrics['expectancy'])} |"
        )
    lines.append("")
    sign2 = "mantiene" if (delta_cost2x > 0) == (delta_net > 0) else "cambia"
    lines.append(f"Con costes 2× la diferencia viva−original es **{delta_cost2x:+,.2f} USD**; el signo **{sign2}** "
                 "respecto al caso base.")
    lines.append("")
    lines.append("## 7. Mejoras priorizadas por impacto medido")
    lines.append("")
    lines.append(improvement_sentence)
    lines.append("")
    lines.append("| Ablación | Parámetro | Δ neto vs viva | Δ DD | Δ esperanza | IC95% Δ esperanza | Riesgo |")
    lines.append("|---|---|---:|---:|---:|---|---|")
    lines.append(improvement_rows)
    lines.append("")
    lines.append("Lectura: las cifras son **in-sample** y con la misma serie; un delta positivo no es una promoción. "
                 "`manual_c5` es la única de riesgo bajo (cota de cola que no cambia la selección); el resto exige "
                 "ventana propia antes de tocarse. No se aplicó ninguna.")
    lines.append("")
    lines.append("## 8. Límites y lo no determinable")
    lines.append("")
    lines.append("- **1 minuto, no tick.** No se puede afirmar nada sobre la cola intrabar, el fill real ni la latencia.")
    lines.append("- **Simulación, no paper.** El motor es el mismo, pero los fills son modelados (`next_open`).")
    lines.append("- **La config viva declara `signal_price`.** Se normalizó a `next_open`; el efecto de `signal_price` "
                 "no es medible sin tick y no se usa como ventaja.")
    lines.append("- **In-sample.** W1–W6 no son forward; no hay holdout en este estudio.")
    lines.append("- **Original nativa sobre serie raw.** No se ejecutó en su feed nativo para que la comparación fuera "
                 "same-series; esa diferencia queda fuera de la medición.")
    lines.append("- **Coste de slippage estimado desde la config** (2 lados), no medido contra quotes.")
    lines.append("- **No determinable con lo disponible:** fills reales, latencia, tick de las salidas TP2 y "
                 "persistencia fuera de muestra.")
    lines.append("")
    lines.append("## 9. Reproducción y hashes")
    lines.append("")
    lines.append("El run **no se puede repetir** por diseño (claim one-shot). La reproducción es verificar hashes y "
                 "recalcular métricas desde los ledgers:")
    lines.append("")
    lines.append("```bash")
    lines.append("cd research-kit/estudios/8765_vs_original_20261206")
    lines.append("sha256sum -c SHA256SUMS.txt")
    lines.append("python ../../../scripts/analyze_kit_study_20261206.py")
    lines.append("```")
    lines.append("")
    lines.append("| Artefacto | Ruta | SHA-256 |")
    lines.append("|---|---|---|")
    for label, path in (
        ("Config viva (copia)", STUDY / "configs/manual.json"),
        ("Original (copia)", STUDY / "configs/original.json"),
        ("Pre-registro", STUDY / "PREREG.md"),
        ("Sello del estudio", STUDY / "SEAL.json"),
        ("Manifiesto", STUDY / "SHA256SUMS.txt"),
        ("Sello de insumo", STUDY / "INPUT_SEAL.json"),
        ("Claim", STUDY / "RUN_CLAIM.json"),
        ("Run seal", run_dir / "RUN_SEAL.json"),
        ("Resultados", results_path),
        ("Dataset", ROOT / "research-kit/Data_Hist_MNQ/bars_mnq_nq_es_1m_roll_adjusted.csv"),
        ("API config (crudo)", EVIDENCE / "api_config.json"),
        ("Evidencia de proceso", EVIDENCE / "PROCESS_EVIDENCE.json"),
    ):
        lines.append(f"| {label} | `{path.relative_to(ROOT).as_posix()}` | `{sha(path)}` |")
    lines.append("")
    lines.append("## 10. Estado del proyecto")
    lines.append("")
    if verification:
        lines.append(f"- Manifiesto v3: **{verification['v3_ok']}/{verification['v3_total']} OK**.")
        lines.append(f"- Parche de revisión: `{verification['patch_sha256']}` (sin cambios).")
        lines.append(f"- 8765: PID **{verification['pid']}**, listener `{verification['listener']}` "
                     f"({verification['pid_alive']}).")
        lines.append(f"- Test del kit: **{verification['kit_ok']}/{verification['kit_total']} OK**.")
    else:
        lines.append("- Verificación final pendiente al generar este informe; se ejecuta al cierre.")
    lines.append("")
    lines.append("Ninguna mejora se aplicó a la config viva. No se modificó el paquete v3 ni el proceso del 8765.")
    lines.append("")

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    report_path = REPORT_DIR / "INFORME_VALORACION_8765_VS_ORIGINAL_20261206.md"
    report_path.write_text("\n".join(lines), encoding="utf-8", newline="\n")

    evidence = {
        "schema": "8765-vs-original-evidence-v1",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "report": str(report_path.relative_to(ROOT)).replace("\\", "/"),
        "report_sha256": sha(report_path),
        "run": str(run_dir.relative_to(ROOT)).replace("\\", "/"),
        "verdict": verdict,
        "manual": {"metrics": m, "costs": arms["manual"]["costs"], "ci95_expectancy": ci_base["manual"]},
        "original": {"metrics": o, "costs": arms["original"]["costs"], "ci95_expectancy": ci_base["original"]},
        "delta": {
            "net": delta_net,
            "net_pct": delta_pct,
            "expectancy": delta_exp,
            "expectancy_ci95": ci_delta,
            "dd": delta_dd,
            "pf": delta_pf,
            "trades": delta_trades,
            "cost2x_net": delta_cost2x,
        },
        "diff": [{"key": key, "manual": a, "original": b} for key, a, b in diff],
        "improvements": candidates,
        "hashes": {
            "csv": data["inputs"]["csv_sha256"],
            "seal": data["inputs"]["seal_sha256"],
            "engine": data["inputs"]["engine_sha256"],
            "results": sha(results_path),
            "config_manual": sha(STUDY / "configs/manual.json"),
            "config_original": sha(STUDY / "configs/original.json"),
            "api_config": process["api_config_sha256"],
        },
    }
    (REPORT_DIR / "EVIDENCIA.json").write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(json.dumps({"report": str(report_path), "sha256": evidence["report_sha256"], "verdict": verdict}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
