#!/usr/bin/env python3
"""Descarga la extensión 2023-2024 con Databento.

Usa el pipeline existente de ``server.market.databento_fetch``, pero cambia
los contratos trimestrales a H23..H25 (27 contratos) y escribe un CSV nuevo.
No activa el CSV, no toca ``data/config.json`` ni el 8765.

Uso::

    python research/fetch_extension_2023_2024.py --help
    python research/fetch_extension_2023_2024.py

La clave se lee de ``DATABENTO_API_KEY`` o de ``.env``. La descarga es de
pago: no se ejecuta sin la clave y sin aprobación del gasto.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(ROOT / ".env")

from server.market import databento_fetch as fetch  # noqa: E402

# H23..H25: cubre 2023-01-10..2025-01-08 y el roll de diciembre de 2024.
QUARTERS = (
    (2023, 3),
    (2023, 6),
    (2023, 9),
    (2023, 12),
    (2024, 3),
    (2024, 6),
    (2024, 9),
    (2024, 12),
    (2025, 3),
)
EXPECTED_CODES = tuple(
    f"{root}{fetch.CODE_MONTHS[month]}{year % 100:02d}"
    for root in fetch.ROOTS
    for year, month in QUARTERS
)
fetch.QUARTERS = QUARTERS
fetch.EXPECTED_CODES = EXPECTED_CODES

OUT = "data/real/bars_mnq_nq_es_1m_2023_2024.csv"
FILLS = "data/real/bars_mnq_nq_es_1m_2023_2024_fills.csv"
SUMMARY = "data/real/bars_mnq_nq_es_1m_2023_2024_summary.json"

BASE_ARGS = [
    "--start",
    "2023-01-10",
    "--end",
    "2025-01-08",
    "--out",
    OUT,
    "--fills-out",
    FILLS,
    "--summary",
    SUMMARY,
]

# El pre-registro fija ventana, contratos, dataset y salida. El wrapper no
# acepta que el usuario los cambie ni que active el CSV en la config viva.
FORBIDDEN = (
    "--activate",
    "--forward",
    "--fixture",
    "--dates",
    "--out",
    "--fills-out",
    "--summary",
    "--start",
    "--end",
    "--dataset",
)


def _reject_unsafe_args(argv: list[str]) -> None:
    if "--help" in argv:
        return
    bad = [arg for arg in argv if any(arg == flag or arg.startswith(flag + "=") for flag in FORBIDDEN)]
    if bad:
        print(
            "Argumento no permitido por el pre-registro: " + ", ".join(bad),
            file=sys.stderr,
        )
        raise SystemExit(2)


if __name__ == "__main__":
    user_args = sys.argv[1:]
    _reject_unsafe_args(user_args)
    sys.argv = ["fetch_extension_2023_2024", *BASE_ARGS, *user_args]
    raise SystemExit(fetch.main())
