"""Verifica el informe de reproducibilidad de `validate_delta.py`.

Uso:
    python research/verify_delta_report.py
    python research/verify_delta_report.py --report <copia> \
        --verification <copia> --published <copia> --script <copia>

El verificador es de solo lectura. Deriva el SHA-256 real del script, valida
los hashes publicados, re-ejecuta `analyze` y compara la salida completa con
el artefacto publicado. No repara ni actualiza el informe: un hash o una cifra
alterada debe hacerlo fallar de forma explícita.

Los argumentos opcionales existen para ejecutar controles negativos sobre
copias temporales, nunca sobre los artefactos publicados.

No modifica dumps, bootstrap, config, DB, el proceso 8765 ni ninguna cifra.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REPORT = ROOT / "reports" / "autoloop" / "INFORME_8765_LIVE_VS_ORIGINAL_20261126.md"
DEFAULT_VERIFICATION = ROOT / "reports" / "autoloop" / "verificacion_informe_20261126.json"
DEFAULT_SCRIPT = ROOT / "research" / "validate_delta.py"
DEFAULT_PUBLISHED = ROOT / "reports" / "autoloop" / "bootstrap_delta_candidates_20261126.json"
CALENDAR = ROOT / "reports" / "autoloop" / "_delta_calendar.json"
CODE_PATH = "research/validate_delta.py"

DUMPS = [
    "reports/autoloop/_delta_dump_manual_base.json",
    "reports/autoloop/_delta_x2_manual_base.json",
    "reports/autoloop/_delta_dump_excl_1130_1230.json",
    "reports/autoloop/_delta_x2_excl_1130_1230.json",
    "reports/autoloop/_delta_dump_excl_1200_1400.json",
    "reports/autoloop/_delta_x2_excl_1200_1400.json",
    "reports/autoloop/_delta_dump_stop_or_025.json",
    "reports/autoloop/_delta_x2_stop_or_025.json",
    "reports/autoloop/_delta_dump_contracts_5.json",
    "reports/autoloop/_delta_x2_contracts_5.json",
    "reports/autoloop/_delta_dump_p1_5_200.json",
    "reports/autoloop/_delta_x2_p1_5_200.json",
]

EXPECTED_SESSIONS = 362
EXPECTED_BASE = {"x1": 2022.94, "x2": 1436.88}
EXPECTED_BASE_TEXT = {"x1": "2.022,94", "x2": "1.436,88"}
EXPECTED_X2_DELTAS = {
    "excl_1130_1230": 1554.90,
    "excl_1200_1400": 1749.50,
    "stop_or_025": 2193.32,
    "contracts_5": -305.56,
    "p1_5_200": 170.14,
}

ERRORS: list[str] = []


def check(condition: bool, message: str, detail: str = "") -> bool:
    if not condition:
        suffix = f" ({detail})" if detail else ""
        ERRORS.append(message + suffix)
        print(f"[FAIL] {message}{suffix}")
        return False
    print(f"[OK]   {message}")
    return True


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def norm_path(value: str) -> str:
    return value.replace("\\", "/").strip()


def fmt_es(value: float) -> str:
    return f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def code_row_pattern() -> re.Pattern[str]:
    return re.compile(
        r"(\| `research/validate_delta\.py` \| [^|\n]* \| `)([0-9a-fA-F]{64})(` \|)"
    )


def resolve(value: Path) -> Path:
    return value if value.is_absolute() else ROOT / value


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--verification", type=Path, default=DEFAULT_VERIFICATION)
    parser.add_argument("--published", type=Path, default=DEFAULT_PUBLISHED)
    parser.add_argument("--script", type=Path, default=DEFAULT_SCRIPT)
    return parser.parse_args()


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    args = parse_args()
    report_path = resolve(args.report)
    verification_path = resolve(args.verification)
    published_path = resolve(args.published)
    script_path = resolve(args.script)

    report_bytes = report_path.read_bytes()
    report_text = report_bytes.decode("utf-8")
    verification = json.loads(verification_path.read_text(encoding="utf-8"))
    code_sha = sha256_file(script_path)

    # El hash se deriva del fichero real en cada ejecución. No hay un SHA
    # esperado incrustado en este script; el valor publicado debe coincidir.
    code_match = code_row_pattern().search(report_text)
    check(
        code_match is not None,
        "fila de hash del script presente en el informe",
    )
    if code_match is not None:
        check(
            code_match.group(2).lower() == code_sha,
            "hash incrustado en el informe coincide con el SHA real del script",
            f"informe={code_match.group(2)} real={code_sha}",
        )

    check(
        sha256_file(report_path) == verification["report"]["sha256"],
        "SHA del informe coincide con el verificador",
        f"real={sha256_file(report_path)} publicado={verification['report']['sha256']}",
    )

    rows = verification["checks"]["report_hash_table"]["rows"]
    check(len(rows) == 19, "19 filas en la tabla de hashes", str(len(rows)))
    check(
        verification["checks"]["report_hash_table"]["entries"] == len(rows),
        "entries coincide con las filas de la tabla",
    )
    for row in rows:
        rel = norm_path(row["path"])
        actual = sha256_file(ROOT / rel)
        recorded = str(row["sha256"]).lower()
        if rel == CODE_PATH:
            check(
                actual == code_sha,
                "hash real del script coincide con el derivado",
                f"real={actual} derivado={code_sha}",
            )
            check(
                recorded == code_sha,
                "hash publicado del script coincide con el derivado",
                f"publicado={recorded} derivado={code_sha}",
            )
            check(
                row.get("actual_sha256") == code_sha and row.get("match") is True,
                "fila del script marcada como coincidente",
            )
        else:
            check(
                actual == recorded,
                f"hash sin cambios: {rel}",
                f"real={actual} publicado={recorded}",
            )
            check(
                row.get("actual_sha256") == actual and row.get("match") is True,
                f"fila de hash coherente: {rel}",
            )

    check(
        verification["checks"]["report_hash_table"]["all_match"] is True,
        "la tabla publicada se declara completa y coincidente",
    )

    for rel_raw, recorded in verification["checks"]["source_artifacts"].items():
        rel = norm_path(rel_raw)
        actual = sha256_file(ROOT / rel)
        if rel == CODE_PATH:
            check(
                actual == code_sha and str(recorded).lower() == code_sha,
                "source_artifacts usa el hash derivado del script",
            )
        else:
            check(
                actual == str(recorded).lower(),
                f"source_artifact sin cambios: {rel}",
                f"real={actual} publicado={recorded}",
            )

    # Configuración viva: solo lectura del fichero; el proceso no se toca.
    observed = verification["checks"]["observed_process_8765"]
    config_sha = sha256_file(ROOT / "profiles" / "live_8765" / "config.json")
    check(
        config_sha == observed["config_sha256"],
        "config del 8765 sin cambios",
        config_sha,
    )
    check(
        report_text.count("1b981d") >= 1,
        "el informe conserva el hash de config 1b981d",
    )

    # Estas cadenas son cifras publicadas, no marcadores triviales. La base 1x
    # no está transcrita en el Markdown; se ancla abajo contra el artefacto y
    # contra la salida fresca, que es la fuente real del dato.
    required_markers = [
        "## 9. Artefactos y hashes",
        "## 10. Veredicto final",
        "### 10.5 Recomendación operativa única",
        "1.436,88",
        "+1.554,90",
        "+1.749,50",
        "+2.193,32",
        "−305,56",
        "+170,14",
        "Los resultados numéricos no cambiaron",
    ]
    for marker in required_markers:
        check(marker in report_text, f"informe conserva: {marker}")

    # El artefacto publicado es la referencia completa de las 362 sesiones.
    published = json.loads(published_path.read_text(encoding="utf-8"))
    check(
        published.get("sessions_evaluated") == EXPECTED_SESSIONS,
        "artefacto publicado: 362 sesiones",
        str(published.get("sessions_evaluated")),
    )

    # La base se valida con el valor real formateado, no con una cadena suelta.
    for regime, expected_text in EXPECTED_BASE_TEXT.items():
        published_net = float(published["regimes"][regime]["base"]["net"])
        check(
            fmt_es(published_net) == expected_text
            and published_net == EXPECTED_BASE[regime],
            f"base publicada {regime} = {expected_text}",
            fmt_es(published_net),
        )

    published_by_id = {row["id"]: row for row in published["comparison"]}
    for variant, expected_delta in EXPECTED_X2_DELTAS.items():
        actual_delta = float(published_by_id[variant]["x2"]["delta_net"])
        check(
            actual_delta == expected_delta,
            f"delta 2x publicado {variant} = {expected_delta:.2f}",
            str(actual_delta),
        )

    # Compilación del script y re-ejecución completa en un temporal.
    compile_result = subprocess.run(
        [sys.executable, "-m", "py_compile", str(script_path)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    check(
        compile_result.returncode == 0,
        "py_compile del script",
        compile_result.stderr.strip(),
    )
    check(
        verification["checks"]["compile"].get(CODE_PATH) is True,
        "compile publicado marcado como correcto",
    )

    with tempfile.TemporaryDirectory(prefix="verify_delta_") as tmp:
        out_path = Path(tmp) / "analysis.json"
        command = [
            sys.executable,
            str(script_path),
            "analyze",
            "--out",
            str(out_path),
            "--calendar",
            str(CALENDAR),
            "--dumps",
            *[str(ROOT / path) for path in DUMPS],
        ]
        run = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
        check(
            run.returncode == 0,
            "analyze completo con los 12 dumps",
            (run.stderr or run.stdout).strip()[-500:],
        )
        if run.returncode == 0:
            actual = json.loads(out_path.read_text(encoding="utf-8"))
            check(
                actual.get("sessions_evaluated") == EXPECTED_SESSIONS,
                "salida nueva: 362 sesiones",
                str(actual.get("sessions_evaluated")),
            )
            for regime, expected_text in EXPECTED_BASE_TEXT.items():
                actual_net = float(actual["regimes"][regime]["base"]["net"])
                check(
                    fmt_es(actual_net) == expected_text
                    and actual_net == EXPECTED_BASE[regime],
                    f"salida nueva base {regime} = {expected_text}",
                    fmt_es(actual_net),
                )
            actual_by_id = {row["id"]: row for row in actual["comparison"]}
            for variant, expected_delta in EXPECTED_X2_DELTAS.items():
                actual_delta = float(actual_by_id[variant]["x2"]["delta_net"])
                check(
                    actual_delta == expected_delta,
                    f"salida nueva delta 2x {variant} = {expected_delta:.2f}",
                    str(actual_delta),
                )

            # Comparación completa, no solo los anclajes: cualquier deriva falla.
            check(
                actual.get("regimes") == published.get("regimes"),
                "regímenes 1x/2x idénticos al artefacto publicado",
            )
            check(
                actual.get("comparison") == published.get("comparison"),
                "comparison de las cinco variantes idéntica al artefacto publicado",
            )
            check(
                actual.get("windows") == published.get("windows")
                and actual.get("cost_model") == published.get("cost_model")
                and actual.get("method") == published.get("method"),
                "ventanas, coste y método idénticos",
            )
            check(
                actual.get("config_sha256") == published.get("config_sha256"),
                "config usada por el análisis idéntica",
            )

    # HEAD y estado de no intervención declarados en el verificador.
    head = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    check(head.returncode == 0, "git HEAD accesible")
    if head.returncode == 0:
        check(
            head.stdout.strip() == verification["checks"]["head"],
            "HEAD sin cambios",
            head.stdout.strip(),
        )
    check(
        verification["checks"]["commit_made"] is False,
        "el verificador declara que no se hizo commit",
    )
    check(
        verification["checks"]["process_8765_touched"] is False,
        "el verificador declara que no se tocó el 8765",
    )

    if ERRORS:
        print(f"\nFALLÓ: {len(ERRORS)} comprobaciones.")
        for error in ERRORS:
            print(f" - {error}")
        return 1

    print("\nOK: verificador reproducible completo, sin escrituras.")
    print(f"  script: {code_sha}")
    print(f"  informe: {verification['report']['sha256']}")
    print(f"  hashes: {len(rows)}/{len(rows)}")
    print(
        "  base: "
        f"1x {EXPECTED_BASE_TEXT['x1']} / 2x {EXPECTED_BASE_TEXT['x2']}; "
        "deltas 2x: "
        + ", ".join(f"{k} {v:+.2f}" for k, v in EXPECTED_X2_DELTAS.items())
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
