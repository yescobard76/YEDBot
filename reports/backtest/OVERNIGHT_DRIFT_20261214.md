# Deriva overnight: cierre RTH → apertura RTH siguiente

**Fecha:** 2026-12-14. **Pre-registro:** `var/overnight_drift/PREREGISTRO_OVERNIGHT_DRIFT_20261214.md` · `48cca9ddae6ae53e6476a8910335c196d0fbe5b3ee559f40a94a50fe20386740`.  
**Datos:** `data/real/bars_mnq_nq_es_1m_2023_2026.csv` · `871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87` · 937125 filas leídas; 154980 filas de 2026 no leídas.  
**Periodo:** 2023-01-10 → 2025-12-31 · 747 sesiones · 2,9706 años · 1 contrato por operación · 1R = 500 USD. El CSV empieza el 2023-01-10: no hay sesiones anteriores a esa fecha en los datos, aunque la ventana declarada empiece el 2023-01-01.  

## Tabla por celda

Las dos primeras filas son las celdas de decisión (2 pruebas de la familia); las seis siguientes son descriptivas (no son seis veredictos).

| Celda | Ops | Ops/año | PF bruto | PF neto | PF neto 2× | Neto USD | DD R | Acierto | Mejor op. % | Veredicto |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **DECISIÓN — Larga overnight (MNQ+NQ+ES)** | 2202 | 741,3 | 1,2152 | 1,1796 | 1,1451 | 195.928,56 | 297,30 | 54,7 % | 8,0 % | **no vale** |
| **DECISIÓN — Corta overnight (MNQ+NQ+ES)** | 2202 | 741,3 | 0,8229 | 0,7989 | 0,7757 | -266.627,44 | 623,42 | 43,6 % | n/d % | **no vale** |
| Larga MNQ | 734 | 247,1 | 1,2361 | 1,2009 | 1,1667 | 13.344,08 | 17,48 | 54,9 % | 11,7 % | WATCH |
| Larga NQ | 734 | 247,1 | 1,2357 | 1,2171 | 1,1988 | 143.257,24 | 172,98 | 55,0 % | 10,9 % | no vale |
| Larga ES | 734 | 247,1 | 1,1733 | 1,1079 | 1,0459 | 39.327,24 | 108,27 | 54,2 % | 21,9 % | no vale |
| Corta MNQ | 734 | 247,1 | 0,8090 | 0,7860 | 0,7638 | -17.571,92 | 39,93 | 43,6 % | n/d % | no vale |
| Corta NQ | 734 | 247,1 | 0,8092 | 0,7971 | 0,7851 | -165.482,76 | 380,34 | 44,1 % | n/d % | no vale |
| Corta ES | 734 | 247,1 | 0,8523 | 0,8050 | 0,7605 | -83.572,76 | 205,42 | 43,0 % | n/d % | no vale |

Celda de decisión — **larga overnight**: PF neto 1,1796, DD 297,30R → **no vale** (DD 297.30R > 25R). **Corta overnight**: PF neto 0,7989, DD 623,42R → **no vale** (DD 623.42R > 25R).  

Por año, la larga agrupada da PF neto 2023: 0,9809 / 2024: 1,4162 / 2025: 1,1448; la corta da 2023: 0,9382 / 2024: 0,6626 / 2025: 0,8361. El agregado de la larga no es estable: 2024 sostiene el signo. Es diagnóstico, no una prueba adicional.  

Comisión por lado MNQ 0,94 / NQ 2,57 / ES 2,57 USD; 1 tick de deslizamiento por lado; costes dobles = comisión × 2 y 2 ticks por lado. Ambas celdas superan el suelo de 40 operaciones/año: umbral 119 operaciones, conteo real en la tabla.  

## Definiciones aplicadas

Entrada en el cierre RTH: `close` de la última vela de la ventana 09:30–16:00 ET (15:59 en sesión normal; 12:59 o 13:14 en los 8 cierres cortos de CME). Salida en la apertura RTH siguiente: `open` de la vela 09:30. Las velas 09:00–09:29 del CSV son premarket y no se usan. La entrada se conoce al cierre y la salida en la apertura: ningún cálculo usa una vela posterior.  

Roll resuelto desde la columna `contract` del propio CSV: se descartan las 36 operaciones con contrato distinto entre la sesión de entrada y la de salida (por símbolo: MNQ 12, NQ 12, ES 12). No se aplica ajuste de roll, así que no se suma ningún spread inventado. Los holds de fin de semana o feriado se conservan.  

La entrada de la sesión 2025-12-31 se descarta (6 operaciones): su salida caería en 2026, que no se abre. Última entrada: 2025-12-30.  

## Alcance y límites

- Dos direcciones y tres instrumentos: 6 celdas descriptivas. La decisión son **2 celdas** (larga y corta), cada una con los tres instrumentos a peso igual en R; MNQ y NQ son el mismo índice y ES está correlacionado, así que no son seis apuestas ni tres.
- Sin stop: el diseño no tiene precio de stop, por tanto no se aplica la regla de tamaño por pérdida media. Se declara 1R = 500 USD (2 % de 25.000 USD) y R = neto/500. DD ≤ 25R equivale a 12.500 USD.
- Con 1 contrato y 1R fijo de 500 USD, el DD en R no es comparable entre contratos: el tick de NQ vale 10 veces el de MNQ y el de ES 25 veces, así que el mismo movimiento de puntos mueve el DD en R 10 o 25 veces más. El umbral de 25R se alcanza antes en NQ y ES. No se cambia el tamaño ni el umbral; se deja escrito para leer la tabla.
- La celda MNQ larga marca WATCH por su propio PF y DD, pero la decisión se toma con la celda agrupada, que falla. Las celdas por instrumento no son pruebas independientes.
- Velas de 1 minuto, no tick: no se modela la subasta de cierre ni de apertura, ni la cola intrabar. El neto USD es por contrato y no modela financiación ni dividendos.
- Estudio retrospectivo sobre datos ya usados en el repo. No es forward ni holdout nuevo. Un fallo cierra esta línea; no se reintenta con otra hora.

## Reproducir y verificar

```bash
python var/overnight_drift/measure_overnight_drift.py
python var/overnight_drift/verify_overnight_drift.py
sha256sum -c var/overnight_drift/SHA256SUMS_OVERNIGHT_DRIFT.txt
```

Discrepancia máxima del verificador: discrepancia máxima 0.0000 USD y 0.000000 en ratios; recálculo ingenuo desde el CSV y el libro de operaciones; 4404 operaciones reconstruidas; resultado OK.

## Conclusión

No hay deriva overnight neta que pase los criterios. Larga PF neto 1,1796 (2× 1,1451), DD 297,30R, veredicto no vale; Corta PF neto 0,7989 (2× 0,7757), DD 623,42R, veredicto no vale.
