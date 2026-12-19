# Criterio de promoción y archivo — D2 enmendado

**Cerrado antes de operar. No se cambia después de ver resultados.** La compuerta actual es `NO_VIABLE`, así que este criterio queda como referencia para un diseño futuro; no hay paper activo.

## Evaluación y promoción a capital real

**20 operaciones son solo el mínimo de evaluación, no de promoción.** El análisis de potencia muestra que a n=20 el mínimo detectable es 1,25 R, mientras el edge observado es 0,48 R. Por eso la promoción exige **≥124 operaciones cerradas** (≈18,3 años a 0,566 ops/mes) y **todas** estas condiciones:

1. Neto **> 0** después de fees, slippage y funding.
2. **PF ≥ 1,10**.
3. **Max DD ≤ 15 %** del equity de paper.
4. **Media neta ≥ 0,50 R** por operación.
5. **IC bootstrap 95 % de la media neta R > 0**.
6. Al menos **5 largos y 5 cortos** cerrados.
7. Sin cambios de reglas, parámetros, tamaño ni ventana.
8. Reconciliación independiente de todos los trades.

Si se cumple, solo se autoriza un **piloto pequeño** con el mismo código y límites, no un live completo. **No se promociona con 20 operaciones.**

## Archivo definitivo

La familia queda archivada de forma definitiva si ocurre cualquiera:

- La compuerta previa es `NO_VIABLE` (caso actual).
- **<20 operaciones a los 36 meses** de paper (ni siquiera se evalúa).
- **<124 operaciones a los 36 meses** (no alcanza la potencia de promoción).
- **DD > 15 %**.
- **5 pérdidas consecutivas**.
- **Neto ≤ 0** después de costes.
- **PF < 1,10**.
- **Media neta < 0,50 R**.
- **IC95 % ≤ 0**.
- **<5 largos o <5 cortos**.
- Cualquier cambio de regla durante el paper.

Archivar significa no re-optimizar sobre esos datos, no “rescatar” cambiando el filtro y no reutilizar la ventana. Una hipótesis nueva exige datos nuevos y un preregistro nuevo.

## Estado actual

**Archivada por compuerta `NO_VIABLE`.** No se escribió preregistro y no se lanzó paper.
