"""Valida el plan de mejoras y la config candidata sin arrancar el motor.

Comprueba cuatro cosas:
1. el JSON candidato de CANDIDATO_PROXIMO.md carga con `Settings.model_validate`;
2. sus claves son exactamente las del perfil vivo y todas existen en el esquema;
3. los unicos cambios son los tres declarados, con los valores esperados;
4. cada mejora M1..M5 de MEJORAS_PRIORIZADAS.md cita metricas que existen en
   RECONCILIACION_RIESGO_COMUNES.json.

Sale 0 si todo cuadra y 1 si algo falla. No escribe nada, no abre la DB, no
llama a la API y no arranca el servidor.

Uso:
    python scripts/validate_plan_mejoras_20261205.py
    python scripts/validate_plan_mejoras_20261205.py --self-test

`--self-test` exige que la validacion normal pase y que una metrica falsa
inyectada la haga fallar: prueba el validador, no los documentos.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from pydantic import BaseModel

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from server.config import Settings  # noqa: E402

OUT = ROOT / "reports/reconciliacion_riesgo_comunes_20261205"
DATA = OUT / "RECONCILIACION_RIESGO_COMUNES.json"
MEJORAS = OUT / "MEJORAS_PRIORIZADAS.md"
CANDIDATO = OUT / "CANDIDATO_PROXIMO.md"
LIVE = ROOT / "profiles/live_8765/config.json"

PLAN_IDS = {"M1", "M2", "M3", "M4", "M5"}
REQUIRED_DOC_STRINGS = {
    MEJORAS: (
        "Prioridad de adopción",
        "M5 → M2 → M4 → M3 → M1",
        "0,086 fills/sesión",
        "objetivo de riesgo no cumplido",
    ),
    CANDIDATO: (
        "Prueba de motor de M2",
        "size_at_fill_zero",
        "autorización explícita previa",
    ),
}
EXPECTED_CHANGES = {
    "execution.fill_model": ("signal_price", "next_open"),
    "risk.max_contracts": (8, 5),
    "risk.min_stop_or_ratio": (0.0, 0.25),
}

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def flatten(payload: Any, prefix: str = "") -> dict[str, Any]:
    out: dict[str, Any] = {}
    if isinstance(payload, dict):
        for key, value in payload.items():
            out.update(flatten(value, f"{prefix}.{key}" if prefix else key))
    else:
        out[prefix] = payload
    return out


def schema_paths(model: type[BaseModel], prefix: str = "") -> set[str]:
    paths: set[str] = set()
    for name, field in model.model_fields.items():
        path = f"{prefix}.{name}" if prefix else name
        paths.add(path)
        annotation = field.annotation
        if isinstance(annotation, type) and issubclass(annotation, BaseModel):
            paths |= schema_paths(annotation, path)
    return paths


def resolve(payload: Any, path: str) -> Any:
    current = payload
    for part in path.split("."):
        if not isinstance(current, dict) or part not in current:
            raise KeyError(path)
        current = current[part]
    return current


def exists(payload: Any, path: str) -> bool:
    try:
        resolve(payload, path)
    except KeyError:
        return False
    return True


def extract_json_block(text: str) -> str:
    matches = re.findall(r"```json\s*\n(.*?)\n```", text, flags=re.DOTALL)
    if len(matches) != 1:
        raise ValueError(f"se esperaba 1 bloque json, hay {len(matches)}")
    return matches[0]


def plan_sections(text: str) -> dict[str, str]:
    sections: dict[str, str] = {}
    for block in re.split(r"(?m)^##\s+", text)[1:]:
        match = re.match(r"(M\d+)\b", block)
        if match:
            sections[match.group(1)] = block
    return sections


def citations(section: str) -> list[str]:
    refs: list[str] = []
    for line in section.splitlines():
        if "Evidencia JSON:" in line:
            refs.extend(re.findall(r"`([^`]+)`", line))
    return refs


def validate(inject_fake: bool = False) -> tuple[bool, list[str]]:
    issues: list[str] = []

    missing_files = [
        path.relative_to(ROOT).as_posix()
        for path in (DATA, MEJORAS, CANDIDATO, LIVE)
        if not path.exists()
    ]
    if missing_files:
        return False, [f"falta {name}" for name in missing_files]

    data = json.loads(DATA.read_text(encoding="utf-8"))
    live = flatten(json.loads(LIVE.read_text(encoding="utf-8")))

    try:
        candidate = json.loads(extract_json_block(CANDIDATO.read_text(encoding="utf-8")))
    except (ValueError, json.JSONDecodeError) as exc:
        return False, [f"candidato: {exc}"]

    try:
        Settings.model_validate(candidate)
    except Exception as exc:  # noqa: BLE001 - se reporta el error del loader
        issues.append(f"candidato no valida con Settings: {type(exc).__name__}: {exc}")

    flat = flatten(candidate)
    if set(live) != set(flat):
        issues.append(f"claves distintas frente al vivo: {sorted(set(live) ^ set(flat))}")

    unknown = set(flat) - schema_paths(Settings)
    if unknown:
        issues.append(f"claves fuera del esquema: {sorted(unknown)}")

    changed = {
        key: (live[key], flat[key])
        for key in set(live) & set(flat)
        if live[key] != flat[key]
    }
    if set(changed) != set(EXPECTED_CHANGES):
        issues.append(
            f"cambios inesperados: {sorted(changed)}; "
            f"esperados {sorted(EXPECTED_CHANGES)}"
        )
    else:
        for key, expected in EXPECTED_CHANGES.items():
            if changed[key] != expected:
                issues.append(f"{key}: {changed[key]!r} != {expected!r}")

    sections = plan_sections(MEJORAS.read_text(encoding="utf-8"))
    absent = PLAN_IDS - set(sections)
    if absent:
        issues.append(f"mejoras ausentes: {sorted(absent)}")

    for path, required in REQUIRED_DOC_STRINGS.items():
        text = path.read_text(encoding="utf-8")
        absent_text = [needle for needle in required if needle not in text]
        if absent_text:
            issues.append(f"{path.name}: falta {absent_text}")

    for name in sorted(PLAN_IDS & set(sections)):
        refs = citations(sections[name])
        if inject_fake and name == "M1":
            refs.append("counterfactuals.__fake__.net")
        if not refs:
            issues.append(f"{name}: sin linea 'Evidencia JSON:'")
            continue
        bad = [ref for ref in refs if not exists(data, ref)]
        if bad:
            issues.append(f"{name}: metricas inexistentes en el JSON: {bad}")

    return not issues, issues


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="prueba negativa: una metrica falsa debe hacer fallar la validacion",
    )
    args = parser.parse_args()

    if not args.self_test:
        ok, issues = validate()
        if ok:
            print("OK: candidato valido, claves del esquema y metricas citadas existen")
            return 0
        print("FALLO DE VALIDACION")
        for issue in issues:
            print(f"  - {issue}")
        return 1

    ok, issues = validate()
    ok_fake, issues_fake = validate(inject_fake=True)
    caught = [issue for issue in issues_fake if "__fake__" in issue]
    if ok and not ok_fake and caught:
        print("SELF-TEST OK: la validacion normal pasa y la metrica falsa se detecta")
        print(f"  detectado: {caught}")
        return 0
    print("SELF-TEST FALLIDO")
    print(f"  normal ok={ok}: {issues}")
    print(f"  falso ok={ok_fake}: {issues_fake}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
