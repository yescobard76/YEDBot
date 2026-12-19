# Pre-registro de ejecucion carry delta-neutral (v1)

**ID:** `carry-execution-prereg-v1`  
**Estado:** DRAFT_UNSIGNED  
**execution_authorized:** `false`  
**AMEND-01:** capital 50.000 USD brutos / 49.925,00 tras provision de 75,00 en t0  
**Alcance:** 59 meses (2022-01..2026-11), 5.385 eventos  

## Por que no esta firmado

El Paso 2 (validez economica y red team) devuelve **NO-GO**: la posicion liquida
antes del final de la ventana y fallan E3/E4/E5. No se firma ni se ejecuta un
nuevo OOS hasta que el operador revise estos resultados y decida el tratamiento
del fallo de margen. El pre-registro firmado anterior (`CARRY-DN-FULL-PNL-20261205-01`,
rev. 4) no se modifica: sigue sellando el OOS ya ejecutado.

## Pendiente antes de firmar

- Revision del operador de `STEP2_ECONOMIC_VALIDITY_20261205.json` y `REDTEAM_CAUSAL_20261205.json`.
- Decision explicita sobre E3/E4/E5 (sin reoptimizar dentro de esta ventana).
- Fijar `r_op` y `r_y` del coste de capital.
- Auditoria externa independiente.
- Autorizacion explicita de una nueva pasada OOS.

## Aislamiento

- 8765 intacto (PID 16016, config `1b981d24...f81c`).
- DB, holdout y freezes sin tocar; sin commits.
