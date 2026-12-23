# Preregistro v3 — estudio de ejecución con qty sellado

**Fecha:** 2026-12-13, antes de la corrida válida.
**Motivo de la v3:** la v2 usó el qty planificado y el tope de riesgo; eso mezcla la forma de entrar con el sizing. La pregunta es si el hueco se recupera **solo** con la forma de entrar. La v3 mantiene el `qty` sellado, idéntico en los tres brazos. La v1 usó `entry_ts − 60` como señal y se descarta. La v3 usa el `trigger_ts` real.

## 1. Entradas

| Entrada | Ruta | SHA-256 |
|---|---|---|
| CSV 2025 | `data/bars.csv` | `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` |
| CSV 2023-2024 | `data/real/bars_mnq_nq_es_1m_2023_2024.csv` | `8a3c1395d7fc04541ed788b94e595c50aa78d6bdaa0c10fba34894ab46452aa0` |
| Señales 2025 | `var/extension_2025/trades_2025_f520.csv` | `150586a65b67360e55c9990b91ad6e0854b4fe14652a3d69260f778873761493` |
| Medición 2025 | `var/extension_2025/medicion_2025_f520.json` | `acb4e4d275240b8619568e9d46bca962ed5c9e1ac18fde6b92addf193efc756e` |
| Señales 2023-2024 | `var/extension_2023_2024/trades_2023_2024_repo.csv` | `c68a3ac54b88b25bc212fae2b66021309e1b0e90ba77e5ef6b8e19199e61ba2b` |
| Medición 2023-2024 | `var/extension_2023_2024/medicion_2023_2024_repo.json` | `2d322ad65ece634c2c3d275c6f344ea3d0bdacf99df44995706600b884464b66` |
| Config viva | `profiles/live_8765/config.json` | `f520edebd61680e4d997b752ca10425b64bb103b74800ae104048d92e1ff2421` |
| Tiempos de señal 2025 | `signal_times_2025.csv` | se sella al generarse |
| Tiempos de señal 2023-2024 | `signal_times_2023_2024.csv` | se sella al generarse |

Los tiempos de señal se recuperan reejecutando las mismas configuraciones y los mismos datos sellados. No se cambia ningún parámetro ni se redefine ninguna señal. El `signal_id`, `entry_ts`, `signal_entry`, `qty`, `stop`, `target`, `exit_ts` y `raw_exit` deben coincidir con el CSV sellado. Para 2023-2024 se usa el `trigger_ts` ya extraído; si el archivo no trae qty planificado, no importa: el qty sellado es el que se usa.

## 2. Tiempo de señal

- `signal_ts = meta.trigger_ts` de la señal. Si falta, `meta.retest_ts`; si faltan los dos, la señal se excluye y se reporta.
- Para las 39 del panel, `signal_ts` debe coincidir con el `trigger_ts` del archivo del panel (`backups/reset_20261212_215642/yedbot.db`). Si no coincide, se aborta.
- La primera barra elegible para el límite es `signal_ts + 60`. La ventana son **5 barras**: `signal_ts+60`, `+120`, `+180`, `+240`, `+300`.
- No se usa ninguna barra anterior a `signal_ts+60`. No se usa `entry_ts` como sustituto de la señal.
- Si el llenado ocurre en `fill_ts >= exit_ts`, no ejecuta: la operación sellada ya había terminado.

## 3. Cohortes

- **2025 panel:** las 39 señales del panel (`panel_comparison.matches`). Es la cohorte del hueco 9.523,84 − 5.591,52 = 3.932,32 USD.
- **2025 completo:** las 52 operaciones auditadas de 2025.
- **2023-2024:** las 176 operaciones auditadas (`live_new`, `fillable`, 2023-2024).

## 4. Brazos

Mismo `qty`, `stop`, `target`, `exit_ts` y `raw_exit` sellados. No se reajusta el sizing: así se aísla la forma de entrar. El qty es el del CSV sellado en los tres brazos. No se re-simulan salidas. El brazo A debe reproducir el P&L sellado; si no, se aborta.

- **A. `next_open`:** el fill sellado de `entry_ts`; entrada efectiva = `raw_entry + signo × 0,50` (1 tick por lado). Debe reproducir exactamente el `pnl_1x` sellado.
- **B. límite al precio de señal:** límite en `signal_entry`, ventana de 5 barras desde `signal_ts+60`.
- **C. límite a señal + 1 tick adverso:** límite en `signal_entry + signo × 0,25`, misma ventana.

Llenado:
- Largo: si `open <= límite`, llena al `open`; si no, si `low <= límite`, llena al límite.
- Corto: si `open >= límite`, llena al `open`; si no, si `high >= límite`, llena al límite.
- Sin toque en las 5 barras: no ejecuta; P&L 0; no cuenta como ganadora ni perdedora.
- `entry_efectiva = fill_base + signo × 0,50` (0,25 de entrada y 0,25 de salida).
- Comisión 0,94 USD por contrato y lado. No se resta otro deslizamiento.

## 5. Contabilidad y lectura

- `qty` = qty sellado, idéntico en A, B y C.
- `pnl = (raw_exit − entry_efectiva) × 2,00 × qty × signo − 0,94 × 2 × qty`.
- **Llenado:** ejecutadas / señales de la cohorte.
- **Neto:** suma de P&L de ejecutadas.
- **PF:** positivos / |negativos| entre ejecutadas.
- **Recuperación 2025 panel:** `neto_brazo − 5.591,52`; % sobre 3.932,32.
- **2023-2024:** `neto_brazo − (−2.169,18)`, informativo.
- **Regla:** el hueco se considera recuperable solo si un límite (B o C) recupera ≥ 50 % de 3.932,32 (≥ 1.966,16 USD) **y** llena ≥ 50 % de las 39 (≥ 20). Si no, no disponible. No se prueban más variantes.

## 6. Verificación independiente

`verify_ejecucion.py` no importará el medidor ni el motor. Leerá el CSV crudo, reconstruirá 2025 ajustado y 2023-2024 raw, leerá `signal_times_*.csv`, y comprobará para cada señal: `signal_ts`, primera barra, ventana de 5 barras, primer toque, precio, slip, comisión, P&L, llenados, neto, PF y recuperación. También comprobará que el brazo A reproduce 5.591,52 y −2.169,18. Debe dar PASS con 0 discrepancias.

## 7. Salidas

`medicion_ejecucion.json`, `trades_ejecucion.csv`, `REPORTE_EJECUCION.md`, `VERIFICACION_EJECUCION.txt`, `SHA256SUMS_EJECUCION.txt` y tests. El apartado 8 de `var/extension_2025/REPORTE_MEDICION_2025_F520.md` se reescribe con la v3; no se proponen parámetros nuevos. La sensibilidad con qty planificado de la v2 se cita aparte y no cambia el veredicto.

## 8. Registro de la v1 descartada

La v1 (`PREREGISTRO_EJECUCION_2025_2023_2024.md`, SHA `359707cf…`) usó `entry_ts` y dio 23/39, 4.532,36. Es inválida por anclar la ventana en el fill, no en la señal. Se conserva solo como registro; no se usa en el veredicto.

## 9. Registro de la v2 (qty planificado)

La v2 (`PREREGISTRO_EJECUCION_V2_SENAL_REAL.md`, SHA `a05b0d05…`) usó qty planificado con tope de riesgo y dio 8.868,28 en las 39 (83,33 % del hueco). Ese resultado mezcla entrada y sizing. Se cita como sensibilidad; el veredicto de entrada es el de la v3, con qty sellado. En el 2025 completo la v2 dio −1.493,22.
