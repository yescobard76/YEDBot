# Forward decision — 2026-12-06

**Veredicto:** como cartera, los forwards actuales no valen la pena. Hay **22 pre-registros**, **0 ejecutables** y **3 superseded**. El único diseño con potencia y base viva es el **3-brazos C/L/R33 de 742 sesiones** (2,94 años, N80≈270), pero tampoco es ejecutable y su efecto histórico está concentrado en W4 (85,9 %). Recomendación: **cancelar/archivar los 22 como planes de ejecución**, conservar el 8765 y v3 (v3 no es un forward), y guardar el 3-brazos R33 como el único candidato reabrible: **el lock se archiva inactivo, el protocolo se conserva**. El 5.002 se archiva como evidencia histórica, no como plan ejecutable. **No se ha ejecutado ninguna acción operativa.**

## Documentos

- Decisión completa: [`docs/DECISION_FORWARDS_2026-12-06.md`](../../docs/DECISION_FORWARDS_2026-12-06.md)
- Inventario machine-readable: [`INVENTORY.json`](INVENTORY.json)
- Generador read-only: [`scripts/audit_forwards_20261206.py`](../../scripts/audit_forwards_20261206.py)
- Hashes: [`SHA256SUMS`](SHA256SUMS) (incluye todos los locks del proyecto, 29; no solo los 22 forward)

## Snapshot verificado

| Hecho | Dato |
|---|---|
| Pre-registros forward | **22** (11 `docs/` + 11 `reports/`); **0/22** con `can_execute=true`; 3 superseded; 12 live-relevant; **1** candidato serio |
| Candidato | 3-brazos **C/L/R33 742**; 77,9/147,6/147,6 ops; N80≈270; `can_execute=false`; W4 85,86 %; gate W4≤70 % |
| Ventana activa | `2026-12-01_p1_filter025`: 378 objetivo, **0 señales**, **0 sesiones**, CSV 60 bytes, 152 MiB, ledger 31.423/31.404 |
| Fallo | **10.458** `PROCESS_EXIT` con `returncode=4`; esperado `6e23d4c6…`/78, último intento `4f21d028…`/95 → `FORWARD_INTEGRITY_FAIL` |
| Autorun | PID 19000 **muerto**; `autorun_state` obsoleto en `running`; sin listeners 8775/8776 |
| Tarea | `YEDBot-Forward-Autorun` **Ready**; último resultado `3221225786` (`0xC000013A`); próxima **2026-12-07 08:00** |
| Validación | `insufficient_data`, `keep_current`; evalúa `data/config.json` **10/300 TP3** (`9bf4f9c7…`), **no** la viva 8/300 TP2 |
| 8765 | PID **16016**, `127.0.0.1:8765`, `paper`, `stopped`; config `1b981d24…` (8/300/210/24 TP2) |
| v3 | 162 sesiones (7,7 meses), **sello 30/30**, `PREFLIGHT_FINAL=NOT_READY` por `INPUT_SEAL_V3.json`; **no es un forward** |

## Por qué

- **0/22 ejecutables:** falta captura prospective, runner one-shot, clave de Databento y/o el universo Z26–Z29; varios comparten la misma ventana y solo uno podría ejecutarse.
- **13 de 22 son de 742 sesiones** (2,94 años); 10 son de `docs/` (9 con baseline no viva y la exclusión 11:30, p=0,6248); el 3-brazos P1 está superseded; el shadow no es confirmatorio; solo el 3-brazos R33 es serio.
- **Los demás son más largos:** cinco de 1.287 (5,11 años), uno de 2.629 (10,43), uno de 2.710 (10,75) y uno de 6.158 (24,44). El R33 de 5.002 son 19,85 años y el memo ya lo rechazó.
- **La ventana activa es un zombie:** prueba el filtro 0,25 que `FORWARD_ORIGINAL_VS_P1.md` ya había descartado; 0 señales, 10.458 exits con `returncode=4`, código no congelado, tarea `Ready`.
- **La validación no es de la viva:** `forward_validation.json` evalúa 10/300 TP3 (`data/config.json`), no la viva 8/300 TP2.
- **El estudio 8765 vs original** da +822,18 netos, pero el IC95 % del delta de esperanza (−109,41 a +115,17) cruza 0; un forward de 3–24 años no arregla esa incertidumbre.

## Reproducir

Desde la raíz del repo:

```bash
python scripts/audit_forwards_20261206.py
sha256sum -c reports/forward_decision_20261206/SHA256SUMS
```

El generador descubre los 22 locks en `docs/` y `reports/`, no una lista cerrada; no escribe fuera de `reports/forward_decision_20261206/INVENTORY.json` y no toca locks, ventanas, configs, procesos ni tareas.

## Plan de archivo

Ver la sección 6 del memo. En resumen: crear `archive/forwards_20261206/` primero; exportar y desregistrar solo `YEDBot-Forward-Autorun`; copiar (no mover) los 9 directorios de `data/forward`, los **22 locks** y sus protocolos; generar `SHA256SUMS`; dejar los originales y no tocar 8765/v3. El primer paso debe ocurrir antes de las 08:00 del 2026-12-07 si se acepta la recomendación, porque la tarea volverá a intentar arrancar la ventana rota.
