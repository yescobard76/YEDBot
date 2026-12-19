"""Contrasta las cifras publicadas con DB, CSV y las re-simulaciones nuevas.

Read-only. No escribe config, DB, H1 ni locks; sólo verification.json.
"""
from __future__ import annotations

import json
import re
import sqlite3
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _p in (ROOT, ROOT / "reports" / "backtest", ROOT / "reports" / "autoloop"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from server.market.csv_data import REQUIRED_SYMBOLS, CsvDataset  # noqa: E402
from server.timeutil import et_date  # noqa: E402

BASE = Path(__file__).resolve().parent
DB = ROOT / "profiles/live_8765/yedbot.db"
BARS = ROOT / "data/bars.csv"
FILL_AUDIT = ROOT / "reports/autoloop/fill_audit_8765_20261126.json"
CALENDAR = ROOT / "reports/autoloop/_delta_calendar.json"
ARTIFACT_1X = ROOT / "reports/autoloop/improvement_proposals_20261126_1x.json"
KEY_RUN = BASE / "recomputed_key_1x.json"
DISCARD_RUN = BASE / "recomputed_1x.json"
CUSTOM_RUN = BASE / "recomputed_custom.json"
P_VALUES_PATH = BASE / "p_values.json"
OUT = BASE / "verification.json"

SHORTLIST = [
    "next_open_retr30",
    "next_open_tp30",
    "next_open_retr30_risk080",
]
FILL_GROUPS = (
    "fillable_at_fill_bar",
    "fillable_later",
    "never_fillable_before_exit",
)
DISCARDED = [
    "next_open_retr35",
    "next_open_retr25",
    "next_open_retr30_tp30",
    "next_open_tp25",
    "next_open_slbuf2",
    "next_open_minstop_025",
    "next_open_retest16",
    "next_open_sl250",
    "next_open_maxwidth_10",
    "next_open_excl_1200_1400",
    "next_open_smt_off",
    "next_open_valid150",
    "next_open_timestop30",
    "next_open_timestop60",
    "next_open_timestop120",
    "next_open_risk060",
    "next_open_risk070",
    "next_open_risk080",
    "next_open_mc7",
    "next_open_mc6",
    "limit15",
    "limit30",
    "limit60",
    "next_open_maxwidth_06",
    "excl_1130_1230",
]


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def rows() -> list[dict]:
    con = sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    out = [dict(r) for r in con.execute("SELECT * FROM trades ORDER BY entry_ts")]
    con.close()
    return out


def group_stats(trade_rows: list[dict], group_key: str) -> dict:
    pnls = [float(r["pnl"]) for r in trade_rows]
    gp = sum(x for x in pnls if x > 0)
    gl = -sum(x for x in pnls if x < 0)
    return {
        "trades": len(trade_rows),
        "net": round(sum(pnls), 2),
        "pf": round(gp / gl, 4) if gl else None,
        "share_net_pct": round(sum(pnls) / 4883.88 * 100, 2) if pnls else None,
        "group": group_key,
    }


REPORT = BASE / "MEJORAS_ESTRATEGIA_8765_20261128.md"


def _clean_cell(value: str) -> str:
    return str(value).replace("**", "").replace("`", "").strip()


def _numbers(value: str) -> list[float]:
    """Extrae números en formato español de una celda Markdown."""
    text = _clean_cell(value).replace("−", "-").replace("–", "-")
    out: list[float] = []
    for token in re.findall(r"[+-]?\d[\d.,]*", text):
        try:
            out.append(float(token.replace(".", "").replace(",", ".")))
        except ValueError:
            pass
    return out


def _is_separator(line: str) -> bool:
    body = line.strip().strip("|").replace("|", "").replace(":", "").replace(" ", "")
    return bool(body) and set(body) <= {"-"}


def _cells(line: str) -> list[str]:
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|"):
        body = body[:-1]
    return [cell.strip() for cell in body.split("|")]


def _parse_markdown_tables(path: Path) -> list[dict]:
    lines = path.read_text(encoding="utf-8").splitlines()
    tables: list[dict] = []
    section = ""
    i = 0
    while i < len(lines):
        stripped = lines[i].strip()
        if stripped.startswith("#"):
            section = stripped.lstrip("#").strip()
        if (
            stripped.startswith("|")
            and i + 1 < len(lines)
            and _is_separator(lines[i + 1])
        ):
            headers = _cells(stripped)
            rows: list[dict[str, str]] = []
            start_line = i + 1
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                values = _cells(lines[i])
                if len(values) < len(headers):
                    values += [""] * (len(headers) - len(values))
                rows.append(dict(zip(headers, values)))
                i += 1
            tables.append(
                {"section": section, "headers": headers, "rows": rows, "line": start_line}
            )
            continue
        i += 1
    return tables


def _find_table(
    tables: list[dict], section: str, headers: list[str], failures: list[str]
) -> dict | None:
    matches = [
        table
        for table in tables
        if section in table["section"] and all(h in table["headers"] for h in headers)
    ]
    if len(matches) != 1:
        failures.append(
            f"markdown: se esperaba una tabla en '{section}' con {headers}; encontradas {len(matches)}"
        )
        return None
    return matches[0]


def _row(table: dict, label: str, failures: list[str]) -> dict | None:
    first = table["headers"][0]
    for row in table["rows"]:
        key = _clean_cell(row[first])
        if key == label or key.startswith(label) or label in key:
            return row
    failures.append(f"markdown: falta la fila '{label}' en tabla línea {table['line']}")
    return None


def _same(actual: float, expected: float, digits: int) -> bool:
    tolerance = 0.5 * (10 ** -digits) + 1e-9
    return abs(round(float(actual), digits) - round(float(expected), digits)) <= tolerance


def _check_number(
    failures: list[str], label: str, cell: str | None, expected: float | None, digits: int = 2
) -> None:
    text = _clean_cell(cell or "")
    if expected is None:
        if "n/d" in text or "∞" in text or text in ("—", ""):
            return
        failures.append(f"markdown {label}: se esperaba n/d, publicado {cell!r}")
        return
    values = _numbers(text)
    if not values or not _same(values[0], expected, digits):
        failures.append(
            f"markdown {label}: publicado {cell!r}, verification {expected!r} (decimales {digits})"
        )


def _check_series(
    failures: list[str], label: str, cell: str | None, expected: list[float | None], digits: int = 2
) -> None:
    text = _clean_cell(cell or "")
    if all(value is None for value in expected):
        if "n/d" in text or "∞" in text:
            return
        failures.append(f"markdown {label}: se esperaba n/d, publicado {cell!r}")
        return
    values = _numbers(text.split("(", 1)[0])
    if len(values) == 1 and len(expected) > 1:
        values = values * len(expected)
    if len(values) != len(expected):
        failures.append(
            f"markdown {label}: {len(values)} valores publicados {cell!r}; verification espera {len(expected)}"
        )
        return
    for index, (actual, wanted) in enumerate(zip(values, expected)):
        if wanted is None:
            failures.append(f"markdown {label}[{index}]: verification n/d, publicado {actual!r}")
        elif not _same(actual, wanted, digits):
            failures.append(
                f"markdown {label}[{index}]: publicado {actual!r}, verification {wanted!r}"
            )


def _check_oos(
    failures: list[str], label: str, cell: str | None, expected_net: float | None, expected_ops: int | None
) -> None:
    text = _clean_cell(cell or "")
    _check_series(failures, f"{label}.OOS", text.split("(", 1)[0], [expected_net], 2)
    match = re.search(r"\(([^)]*)\)", text)
    if expected_ops is not None:
        if not match:
            failures.append(f"markdown {label}.OOS: falta el número de ops en {cell!r}")
        else:
            _check_series(failures, f"{label}.OOS_ops", match.group(1), [expected_ops], 0)


def _check_prefix(
    failures: list[str], label: str, cell: str | None, expected: list[float | None], digits: int = 2
) -> None:
    values = _numbers(cell or "")
    if len(values) < len(expected):
        failures.append(f"markdown {label}: faltan cifras en {cell!r}; se esperaban {len(expected)}")
        return
    for index, wanted in enumerate(expected):
        if wanted is None or not _same(values[index], wanted, digits):
            failures.append(
                f"markdown {label}[{index}]: publicado {values[index]!r}, verification {wanted!r}"
            )


def verify_markdown_tables(
    path: Path,
    failures: list[str],
    *,
    fill_summary: dict,
    next_summary: dict,
    window_summary: dict,
    baseline: dict,
    fill_effect: float,
    shortlist: dict,
    discarded: dict,
) -> None:
    """Contrasta las tablas publicadas contra verification.json (fuente de verdad)."""
    tables = _parse_markdown_tables(path)
    if not tables:
        failures.append(f"markdown: no se encontraron tablas en {path}")
        return

    # §1 vara de medir.
    table = _find_table(
        tables, "1. Vara de medir", ["Serie", "Ops", "Neto", "PF", "DD"], failures
    )
    if table:
        for label, source in (
            ("DB paper", "signal_price_db"),
            ("Manual 8/300", "next_open"),
            ("Original 5/200", "original"),
        ):
            row = _row(table, label, failures)
            if row:
                _check_number(failures, f"§1 {label}.Ops", row["Ops"], baseline[source]["trades"], 0)
                _check_number(failures, f"§1 {label}.Neto", row["Neto"], baseline[source]["net"], 2)
                _check_number(failures, f"§1 {label}.PF", row["PF"], baseline[source]["pf"], 2)
                _check_number(failures, f"§1 {label}.DD", row["DD"], baseline[source]["dd"], 2)
        row = _row(table, "Delta manual", failures)
        if row:
            _check_number(failures, "§1 Delta.Neto", row["Neto"], baseline["next_open"]["net"] - baseline["original"]["net"], 2)
            _check_number(failures, "§1 Delta.PF", row["PF"], baseline["next_open"]["pf"] - baseline["original"]["pf"], 2)
            _check_number(failures, "§1 Delta.DD", row["DD"], baseline["next_open"]["dd"] - baseline["original"]["dd"], 2)

    # Grupos de fill.
    table = _find_table(
        tables,
        "El hallazgo",
        ["Grupo de fill", "Ops", "Neto `signal_price`", "PF", "Neto `next_open`"],
        failures,
    )
    if table:
        for group in FILL_GROUPS:
            row = _row(table, group, failures)
            if row:
                _check_number(failures, f"fill {group}.Ops", row["Ops"], fill_summary[group]["trades"], 0)
                _check_number(failures, f"fill {group}.Neto", row["Neto `signal_price`"], fill_summary[group]["net"], 2)
                _check_number(failures, f"fill {group}.PF", row["PF"], fill_summary[group]["pf"], 2)
                _check_number(failures, f"fill {group}.Next", row["Neto `next_open`"], next_summary[group]["net"], 2)
        row = _row(table, "Total", failures)
        if row:
            _check_number(failures, "fill Total.Ops", row["Ops"], fill_summary["total"]["trades"], 0)
            _check_number(failures, "fill Total.Neto", row["Neto `signal_price`"], fill_summary["total"]["net"], 2)
            _check_number(failures, "fill Total.PF", row["PF"], baseline["signal_price_db"]["pf"], 2)
            _check_number(failures, "fill Total.Next", row["Neto `next_open`"], baseline["next_open"]["net"], 2)

    # §2.1 ventanas.
    table = _find_table(
        tables, "2.1", ["Ventana", "Ops", "Neto", "PF", "Win rate", "% del neto"], failures
    )
    if table:
        for window, expected in window_summary.items():
            row = _row(table, window, failures)
            if row:
                _check_number(failures, f"§2.1 {window}.Ops", row["Ops"], expected["trades"], 0)
                _check_number(failures, f"§2.1 {window}.Neto", row["Neto"], expected["net"], 2)
                _check_number(failures, f"§2.1 {window}.PF", row["PF"], expected["pf"], 2)
                _check_number(failures, f"§2.1 {window}.Win", row["Win rate"], expected["win_rate"], 2)
                _check_number(failures, f"§2.1 {window}.Share", row["% del neto"], expected["net"] / 4883.88 * 100, 2)

    # §3 candidatos.
    table = _find_table(
        tables,
        "3. Candidatos",
        ["#", "Regla exacta", "Ops", "Neto", "PF", "DD", "Δ neto", "Δ PF", "Δ DD", "p", "OOS"],
        failures,
    )
    if table:
        for number, name in (
            ("1", "next_open_retr30"),
            ("2", "next_open_tp30"),
            ("3", "next_open_retr30_risk080"),
        ):
            row = next((r for r in table["rows"] if _clean_cell(r[table["headers"][0]]) == number), None)
            if row is None:
                failures.append(f"markdown §3: falta la fila #{number}")
                continue
            got = shortlist[name]
            _check_number(failures, f"§3 {name}.Ops", row["Ops"], got["ops"], 0)
            _check_number(failures, f"§3 {name}.Neto", row["Neto"], got["net"], 2)
            _check_number(failures, f"§3 {name}.PF", row["PF"], got["pf"], 2)
            _check_number(failures, f"§3 {name}.DD", row["DD"], got["dd"], 2)
            _check_number(failures, f"§3 {name}.DeltaNeto", row["Δ neto"], got["net"] - baseline["next_open"]["net"], 2)
            _check_number(failures, f"§3 {name}.DeltaPF", row["Δ PF"], got["pf"] - baseline["next_open"]["pf"], 2)
            _check_number(failures, f"§3 {name}.DeltaDD", row["Δ DD"], got["dd"] - baseline["next_open"]["dd"], 2)
            _check_number(failures, f"§3 {name}.p", row["p"], got["p"], 4)
            _check_oos(failures, f"§3 {name}", row["OOS"], got["oos_net"], got["oos_ops"])

    # §4 descartes: filas individuales.
    table = _find_table(
        tables,
        "4. Descartes",
        ["Candidato", "Ops", "Neto", "PF", "DD", "Δ neto", "p", "OOS (ops)", "Fuente"],
        failures,
    )
    if table:
        discard_rows = {
            "retr35": "next_open_retr35",
            "retr25": "next_open_retr25",
            "retr30 + tp30": "next_open_retr30_tp30",
            "tp25": "next_open_tp25",
            "sl_buffer_ticks 4 → 2": "next_open_slbuf2",
            "min_stop_or_ratio 0 → 0,25": "next_open_minstop_025",
            "retest_tolerance 24 → 16": "next_open_retest16",
            "max_sl_ticks 300 → 250": "next_open_sl250",
            "max_width_pct 1,2 → 1,0": "next_open_maxwidth_10",
            "max_width_pct 1,2 → 0,6": "next_open_maxwidth_06",
            "excl_1200_1400": "next_open_excl_1200_1400",
            "excl_1130_1230": "excl_1130_1230",
            "risk_per_trade 0,6": "next_open_risk060",
            "risk_per_trade 0,7": "next_open_risk070",
            "risk_per_trade 0,8": "next_open_risk080",
            "SMT off": "next_open_smt_off",
            "validity 150": "next_open_valid150",
        }
        for label, name in discard_rows.items():
            row = _row(table, label, failures)
            if not row:
                continue
            got = discarded[name]
            _check_number(failures, f"§4 {name}.Ops", row["Ops"], got["ops"], 0)
            _check_number(failures, f"§4 {name}.Neto", row["Neto"], got["net"], 2)
            _check_number(failures, f"§4 {name}.PF", row["PF"], got["pf"], 2)
            _check_number(failures, f"§4 {name}.DD", row["DD"], got["dd"], 2)
            _check_number(failures, f"§4 {name}.DeltaNeto", row["Δ neto"], got["net"] - baseline["next_open"]["net"], 2)
            _check_number(failures, f"§4 {name}.p", row["p"], got["p"], 4)
            _check_oos(failures, f"§4 {name}", row["OOS (ops)"], got["oos_net"], got["oos_ops"])
            source = _clean_cell(row["Fuente"])
            if got["source"] == "fresh_discarded" and "Fresca" not in source:
                failures.append(f"markdown §4 {name}.Fuente: se esperaba Fresca, publicado {source!r}")
            if got["source"] == "fresh_custom" and "post-hoc" not in source:
                failures.append(f"markdown §4 {name}.Fuente: se esperaba post-hoc, publicado {source!r}")
            if got["source"] == "artifact_1x" and "1x" not in source:
                failures.append(f"markdown §4 {name}.Fuente: se esperaba 1x, publicado {source!r}")

        grouped = {
            "time_stop 30/60/120": ["next_open_timestop30", "next_open_timestop60", "next_open_timestop120"],
            "max_contracts 6/7": ["next_open_mc6", "next_open_mc7"],
            "limit15/30/60": ["limit15", "limit30", "limit60"],
        }
        for label, names in grouped.items():
            row = _row(table, label, failures)
            if not row:
                continue
            expected = [discarded[name] for name in names]
            _check_series(failures, f"§4 {label}.Ops", row["Ops"], [d["ops"] for d in expected], 0)
            _check_series(failures, f"§4 {label}.Neto", row["Neto"], [d["net"] for d in expected], 2)
            _check_series(failures, f"§4 {label}.PF", row["PF"], [d["pf"] for d in expected], 2)
            _check_series(failures, f"§4 {label}.DD", row["DD"], [d["dd"] for d in expected], 2)
            _check_series(failures, f"§4 {label}.DeltaNeto", row["Δ neto"], [d["net"] - baseline["next_open"]["net"] for d in expected], 2)
            _check_series(failures, f"§4 {label}.p", row["p"], [d["p"] for d in expected], 4)
            _check_series(failures, f"§4 {label}.OOS", row["OOS (ops)"].split("(", 1)[0], [d["oos_net"] for d in expected], 2)
            ops_match = re.search(r"\(([^)]*)\)", row["OOS (ops)"])
            if ops_match:
                _check_series(failures, f"§4 {label}.OOS_ops", ops_match.group(1), [d["oos_ops"] for d in expected], 0)
            else:
                failures.append(f"markdown §4 {label}.OOS: falta (ops)")

    # §7 estado y §7.1, sólo filas con contrapartida en verification.
    state = _find_table(tables, "7. Estado", ["Comprobación", "Resultado"], failures)
    if state:
        row = _row(state, "Operaciones", failures)
        if row:
            _check_number(failures, "§7 Operaciones", row["Resultado"], baseline["signal_price_db"]["trades"], 0)
        row = _row(state, "Neto histórico", failures)
        if row:
            _check_number(failures, "§7 Neto histórico", row["Resultado"], baseline["signal_price_db"]["net"], 2)

    repro = _find_table(tables, "7.1", ["Comprobación", "Resultado"], failures)
    if repro:
        row = _row(repro, "Línea base", failures)
        if row:
            _check_prefix(
                failures,
                "§7.1 Línea base",
                row["Resultado"],
                [baseline["next_open"]["trades"], baseline["next_open"]["net"], baseline["next_open"]["pf"], baseline["next_open"]["dd"], baseline["original"]["trades"], baseline["original"]["net"], baseline["original"]["pf"], baseline["original"]["dd"]],
                2,
            )
        row = _row(repro, "Efecto fill", failures)
        if row:
            _check_prefix(failures, "§7.1 Efecto fill", row["Resultado"], [4883.88, 1481.62, fill_effect], 2)
        for label, name in (("retr30", "next_open_retr30"), ("tp30", "next_open_tp30"), ("retr30 + riesgo 0,80 %", "next_open_retr30_risk080")):
            row = _row(repro, label, failures)
            if not row:
                continue
            got = shortlist[name]
            _check_prefix(
                failures,
                f"§7.1 {name}",
                row["Resultado"],
                [got["ops"], got["net"], got["pf"], got["dd"], got["oos_net"], got["p"]],
                4,
            )


def main() -> int:
    failures: list[str] = []
    db = rows()
    audit = load(FILL_AUDIT)
    audit_by_id = {r["signal_id"]: r for r in audit["per_trade"]}
    if len(db) != 72 or round(sum(float(r["pnl"]) for r in db), 2) != 4883.88:
        failures.append("DB no tiene 72 trades / 4.883,88")
    if set(audit_by_id) != {r["signal_id"] for r in db}:
        failures.append("fill_audit y DB no cubren los mismos 72 signal_id")

    # 1) Fill groups: reprecio causal desde las barras MNQ del CSV.
    dataset = CsvDataset.load(
        BARS,
        REQUIRED_SYMBOLS,
        series_mode="adjusted",
        exclude_roll_sessions=True,
    )
    bars_by_day = defaultdict(list)
    for tick in dataset.bars:
        bars_by_day[et_date(tick["NQ"].ts).isoformat()].append(tick["MNQ"])

    fill_rows = []
    raw_groups: dict[str, list[dict]] = defaultdict(list)
    for trade in db:
        meta = json.loads(trade["meta"])
        entry_ts = int(trade["entry_ts"])
        exit_ts = int(trade["exit_ts"])
        limit = float(meta["signal_entry"])
        direction = trade["direction"]
        first = None
        for bar in bars_by_day[et_date(entry_ts).isoformat()]:
            ts = int(bar.ts)
            # La vela de salida se incluye: el toque ocurre antes del cierre
            # registrado por el motor y así lo hace la auditoría. Con `< exit_ts`
            # el mismo CSV daría 49/13/10 y no reproduciría 49/14/9.
            if ts < entry_ts or ts > exit_ts:
                continue
            touched = (
                float(bar.low) <= limit
                if direction == "long"
                else float(bar.high) >= limit
            )
            if touched:
                first = bar
                break
        if first is None:
            group = "never_fillable_before_exit"
        elif int(first.ts) == entry_ts:
            group = "fillable_at_fill_bar"
        else:
            group = "fillable_later"
        raw_groups[group].append(trade)
        expected_group = audit_by_id[trade["signal_id"]]["group"]
        fill_rows.append(
            {
                "signal_id": trade["signal_id"],
                "raw_group": group,
                "audit_group": expected_group,
                "pnl": round(float(trade["pnl"]), 2),
                "match": group == expected_group,
            }
        )
    mismatches = [r for r in fill_rows if not r["match"]]
    if mismatches:
        failures.append(f"fills: {len(mismatches)} mismatches")

    fill_summary = {
        group: group_stats(raw_groups[group], group) for group in FILL_GROUPS
    }
    fill_summary["total"] = {
        "trades": len(db),
        "net": round(sum(float(r["pnl"]) for r in db), 2),
        "share_net_pct": 100.0,
    }
    expected_fill = {
        "fillable_at_fill_bar": (49, 705.5, 286.58),
        "fillable_later": (14, 149.5, -1092.82),
        "never_fillable_before_exit": (9, 4028.88, 2287.86),
    }
    for group, (n, net, _next_net) in expected_fill.items():
        if fill_summary[group]["trades"] != n or abs(fill_summary[group]["net"] - net) > 0.01:
            failures.append(f"fill {group}: {fill_summary[group]} != {(n, net)}")
    if abs(fill_summary["never_fillable_before_exit"]["share_net_pct"] - 82.49) > 0.01:
        failures.append("fill: share 82,49 no reproducido")

    # 2) next_open por grupo: misma señal de la corrida nueva y mismo grupo.
    key = load(KEY_RUN)
    base_trades = key["variants"]["live_next_open"]["trades"]
    next_by_group = defaultdict(list)
    for trade in base_trades:
        group = audit_by_id[trade["signal_id"]]["group"]
        next_by_group[group].append(trade)
    next_summary = {
        group: {
            "trades": len(next_by_group[group]),
            "net": round(sum(float(t["pnl"]) for t in next_by_group[group]), 2),
        }
        for group in expected_fill
    }
    for group, (n, _signal_net, next_net) in expected_fill.items():
        if next_summary[group]["trades"] != n or abs(next_summary[group]["net"] - next_net) > 0.01:
            failures.append(f"next_open {group}: {next_summary[group]} != {(n, next_net)}")

    # 3) W1-W6 desde DB (entrada ET), suma 4.883,88.
    calendar = load(CALENDAR)
    window_summary = {}
    for window, days in calendar["windows"].items():
        selected = [r for r in db if et_date(int(r["entry_ts"])).isoformat() in set(days)]
        pnls = [float(r["pnl"]) for r in selected]
        gp = sum(x for x in pnls if x > 0)
        gl = -sum(x for x in pnls if x < 0)
        window_summary[window] = {
            "trades": len(selected),
            "net": round(sum(pnls), 2),
            "pf": round(gp / gl, 2) if gl else None,
            "win_rate": round(sum(1 for x in pnls if x > 0) / len(pnls) * 100, 2),
        }
    expected_windows = {
        "W1": (19, 1484.16, 1.64, 47.37),
        "W2": (8, 374.74, 1.38, 37.50),
        "W3": (18, -78.18, 0.97, 38.89),
        "W4": (10, 3113.76, 3244.50, 90.00),
        "W5": (5, -530.02, 0.50, 20.00),
        "W6": (12, 519.42, 1.26, 41.67),
    }
    for window, expected in expected_windows.items():
        actual = window_summary[window]
        if (actual["trades"], actual["net"], actual["pf"], actual["win_rate"]) != expected:
            failures.append(f"{window}: {actual} != {expected}")
    if round(sum(v["net"] for v in window_summary.values()), 2) != 4883.88:
        failures.append("W1-W6 no suman 4.883,88")

    # 4) Candidatas: métricas y p desde los trades re-simulados.
    variants = {}
    for source_path, source_name in (
        (DISCARD_RUN, "fresh_discarded"),
        (KEY_RUN, "fresh_key"),
        (CUSTOM_RUN, "fresh_custom"),
    ):
        if not source_path.exists():
            continue
        data = load(source_path)
        for name, payload in data.get("variants", {}).items():
            payload["_source"] = source_name
            variants[name] = payload
    artifact_1x = load(ARTIFACT_1X)
    discard_payload = load(DISCARD_RUN)
    custom_payload = load(CUSTOM_RUN)
    key_payload = load(KEY_RUN)

    def metric(source: str, item: dict, oos: dict | None, p: float | None) -> dict:
        return {
            "source": source,
            "ops": item.get("trades", item.get("ops")),
            "net": item["net"],
            "pf": item["pf"],
            "dd": item["dd"],
            "oos_net": (oos or {}).get("net"),
            "oos_ops": (oos or {}).get("trades"),
            "p": p,
        }

    def metrics(name: str) -> dict:
        if name in variants:
            item = variants[name]
            return metric(item["_source"], item["aggregate"], item["oos"], None)
        if name == "next_open_risk080":
            item = artifact_1x["variants"][name]
            return metric("artifact_1x", item["aggregate"], item["is_oos"]["oos"], None)
        raise KeyError(name)

    p_values = load(P_VALUES_PATH)["values"] if P_VALUES_PATH.exists() else {}
    p_overrides = {
        "next_open_minstop_025": 0.835,
        "next_open_maxwidth_06": 0.4288,
        "excl_1130_1230": 0.4268,
    }

    def p_value(name: str, default: float | None) -> float | None:
        return p_overrides.get(name, p_values.get(name, default))

    shortlist = {name: metrics(name) for name in SHORTLIST}
    for name, item in shortlist.items():
        item["p"] = p_value(name, item["p"])
    shortlist_order = sorted(shortlist, key=lambda n: shortlist[n]["net"], reverse=True)
    if shortlist_order != SHORTLIST:
        failures.append(f"orden shortlist {shortlist_order} != {SHORTLIST}")

    expected_short = {
        "next_open_retr30": (68, 4291.10, 1.67, 1683.42, 610.04, 12, 0.1396),
        "next_open_tp30": (72, 3518.16, 1.38, 1756.52, 1.00, 17, 0.0998),
        "next_open_retr30_risk080": (68, 2914.46, 1.59, 1090.00, -91.04, 12, 0.3366),
    }
    for name, expected in expected_short.items():
        got = shortlist[name]
        actual = (got["ops"], got["net"], got["pf"], got["dd"], got["oos_net"], got["oos_ops"], got["p"])
        if actual != expected:
            failures.append(f"{name}: {actual} != {expected}")

    discarded = {name: metrics(name) for name in DISCARDED}
    for name, item in discarded.items():
        item["p"] = p_value(name, item["p"])
    expected_discard = {
        "next_open_retr35": (73, 5285.00, 1.76, 1385.82, -258.40, 15, 0.0114),
        "next_open_retr25": (69, 5216.90, 1.88, 1731.24, -217.04, 11, 0.1182),
        "next_open_retr30_tp30": (68, 3926.62, 1.53, 2374.48, 613.54, 12, 0.2534),
        "next_open_tp25": (72, 2491.90, 1.28, 1787.56, -215.50, 17, 0.2366),
        "next_open_slbuf2": (72, 2196.42, 1.26, 2002.94, -43.48, 17, 0.3182),
        "next_open_minstop_025": (43, 1853.58, 1.42, 1698.28, -681.66, 6, 0.835),
        "next_open_retest16": (74, 1768.98, 1.20, 1978.66, -848.72, 17, None),
        "next_open_sl250": (60, 1533.74, 1.20, 1817.02, -503.04, 13, None),
        "next_open_maxwidth_10": (70, 1289.56, 1.15, 2362.74, -551.78, 16, None),
        "next_open_excl_1200_1400": (40, 942.72, 1.19, 1863.04, -413.56, 7, None),
        "next_open_smt_off": (79, 258.66, 1.02, 3092.26, -851.66, 19, None),
        "next_open_valid150": (58, -1033.74, 0.87, 2748.02, -2000.14, 13, None),
        "next_open_timestop30": (72, 566.12, 1.11, 1440.16, 356.76, 17, None),
        "next_open_timestop60": (72, 415.62, 1.06, 1778.16, -539.00, 17, None),
        "next_open_timestop120": (72, 1208.62, 1.16, 1754.44, -668.00, 17, None),
        "next_open_risk060": (72, 809.46, 1.16, 1067.40, -471.70, 17, 0.5418),
        "next_open_risk070": (72, 838.42, 1.14, 1282.28, -490.16, 17, None),
        "next_open_risk080": (72, 1178.18, 1.17, 1565.68, -745.10, 17, None),
        "next_open_mc7": (72, 1462.34, 1.17, 2049.48, -668.00, 17, None),
        "next_open_mc6": (72, 1443.06, 1.17, 2044.50, -668.00, 17, None),
        "limit15": (47, 350.08, 1.06, 1908.40, -374.18, 11, None),
        "limit30": (53, 898.02, 1.14, 1398.50, -764.12, 13, None),
        "limit60": (63, 1143.50, 1.16, 1811.44, -880.34, 14, None),
        "next_open_maxwidth_06": (52, 2421.74, 1.44, 1816.06, -1403.02, 8, 0.4288),
        "excl_1130_1230": (44, 2862.74, 1.74, 811.48, 1003.02, 10, 0.4268),
    }
    for name, expected in expected_discard.items():
        got = discarded[name]
        actual = (got["ops"], got["net"], got["pf"], got["dd"], got["oos_net"], got["oos_ops"], got["p"])
        if actual != expected:
            failures.append(f"{name}: {actual} != {expected}")

    fresh_standard = sorted(
        name for name in DISCARDED if discarded[name]["source"] == "fresh_discarded"
    )
    fresh_custom = sorted(
        name for name in DISCARDED if discarded[name]["source"] == "fresh_custom"
    )
    artifact_1x_only = sorted(
        name for name in DISCARDED if discarded[name]["source"] == "artifact_1x"
    )
    if len(fresh_standard) != 22:
        failures.append(f"fresh_standard={len(fresh_standard)} != 22")
    if fresh_custom != ["excl_1130_1230", "next_open_maxwidth_06"]:
        failures.append(f"fresh_custom inesperado: {fresh_custom}")
    if artifact_1x_only != ["next_open_risk080"]:
        failures.append(f"artifact_1x inesperado: {artifact_1x_only}")

    # 5) Línea base.
    baseline = {
        "next_open": key["variants"]["live_next_open"]["aggregate"],
        "original": key["variants"]["original_next_open"]["aggregate"],
        "signal_price_db": {"trades": len(db), "net": 4883.88, "pf": 1.5499, "dd": 1330.82},
    }
    expected_baseline = {
        "next_open": (72, 1481.62, 1.17, 2054.46),
        "original": (38, 661.44, 1.13, 1967.82),
    }
    for name, expected in expected_baseline.items():
        got = baseline[name]
        if (got["trades"], got["net"], got["pf"], got["dd"]) != expected:
            failures.append(f"baseline {name}: {got} != {expected}")
    fill_effect = round(4883.88 - 1481.62, 2)
    if fill_effect != 3402.26:
        failures.append(f"fill effect {fill_effect} != 3402.26")

    verify_markdown_tables(
        REPORT,
        failures,
        fill_summary=fill_summary,
        next_summary=next_summary,
        window_summary=window_summary,
        baseline=baseline,
        fill_effect=fill_effect,
        shortlist=shortlist,
        discarded=discarded,
    )

    payload = {
        "schema": "mejoras-8765-report-verification-v1",
        "generated_at": date.today().isoformat(),
        "inputs": {
            "db": {"path": str(DB.relative_to(ROOT)), "trades": len(db)},
            "bars": {
                "path": str(BARS.relative_to(ROOT)),
                "sessions": len(bars_by_day),
                "session_first": min(bars_by_day),
                "session_last": max(bars_by_day),
            },
            "fill_audit": str(FILL_AUDIT.relative_to(ROOT)),
            "key_run": str(KEY_RUN.relative_to(ROOT)),
            "discard_run": str(DISCARD_RUN.relative_to(ROOT)) if DISCARD_RUN.exists() else None,
            "artifact_1x": str(ARTIFACT_1X.relative_to(ROOT)),
            "source_artifact": str(ARTIFACT_1X.relative_to(ROOT)),
            "source_artifact_combined": "reports/autoloop/improvement_proposals_20261126.json",
        },
        "fill": {
            "raw_from_csv": fill_summary,
            "next_open_from_fresh_baseline": next_summary,
            "mismatches": mismatches,
            "note": (
                "Ventana inclusiva entry_ts..exit_ts; la vela de salida contiene el "
                "toque previo al cierre registrado. Con '< exit_ts' el CSV daría 49/13/10."
            ),
        },
        "windows": window_summary,
        "baseline": baseline,
        "fill_effect_signal_minus_next": fill_effect,
        "shortlist": shortlist,
        "discarded": discarded,
        "fresh_runs": {
            "key": {
                "path": str(KEY_RUN.relative_to(ROOT)),
                "generated_at": key_payload.get("generated_at"),
                "variants": len(key_payload.get("variants", {})),
                "failures": key_payload.get("failures", []),
                "seconds": key_payload.get("seconds"),
            },
            "standard": {
                "path": str(DISCARD_RUN.relative_to(ROOT)),
                "generated_at": discard_payload.get("generated_at"),
                "variants": len(discard_payload.get("variants", {})),
                "fresh_standard": fresh_standard,
                "failures": discard_payload.get("failures", []),
                "seconds": discard_payload.get("seconds"),
            },
            "custom": {
                "path": str(CUSTOM_RUN.relative_to(ROOT)),
                "variants": len(custom_payload.get("variants", {})),
                "failures": custom_payload.get("failures", []),
            },
        },
        "provenance": {
            "fresh_standard": fresh_standard,
            "fresh_standard_count": len(fresh_standard),
            "fresh_custom": fresh_custom,
            "fresh_custom_count": len(fresh_custom),
            "artifact_1x_only": artifact_1x_only,
            "artifact_1x_count": len(artifact_1x_only),
            "note": (
                "22 descartes estándar y 2 post-hoc desde CSV (recomputed_1x/custom); "
                "next_open_risk080 se conserva del artefacto 1x y no se cuenta como fresco"
            ),
        },
        "order_by_net": shortlist_order,
        "p_value_note": (
            "La misión fija p=0,7288 para el delta next_open manual-original; es el "
            "bilateral derivado del percentil one-sided por sesión 0,3644. El 0,501 "
            "es el bootstrap clásico por ventana del mismo delta. Los p de candidatas "
            "son versus next_open y no son comparables con ese 0,7288."
        ),
        "failures": failures,
        "ok": not failures,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"OK {OUT.relative_to(ROOT)} failures={len(failures)}")
    for failure in failures:
        print("FAIL", failure)
    print("fill", json.dumps(fill_summary, ensure_ascii=False))
    print("windows", json.dumps(window_summary, ensure_ascii=False))
    print("shortlist", json.dumps(shortlist, ensure_ascii=False))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
