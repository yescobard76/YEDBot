"""Entrada CLI del pipeline determinista de Databento.

Uso::

    python scripts/databento_pipeline.py --help
    python scripts/databento_pipeline.py --start 2027-01-04 --evaluated-sessions 335

La lógica vive en ``server.market.databento_pipeline``; este archivo solo
asegura que el repositorio esté en ``sys.path`` cuando se ejecuta como script.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from server.market.databento_pipeline import main  # noqa: E402

if __name__ == "__main__":  # pragma: no cover - CLI
    raise SystemExit(main())
