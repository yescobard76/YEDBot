# Pre-registro — contabilidad forward del filtro 13:00–15:59 ET

**Fecha de sellado:** 2026-12-13, antes de que exista cualquier operación posterior al corte.  
**Versión:** 3, sellada antes del corte. La v1 (`var/forward_hora_filtro/PREREG_V1_20261213.md`, SHA `53a3f5f1bbf9968dff31dcbecc37347495fa1d4a292a5f42523dff5e7c4976b9`) evaluaba al llegar a 40; la v2 (`var/forward_hora_filtro/PREREG_V2_20261213.md`, SHA `68a082182e5277663bc4e8fc0e520f3b8216c83e9e76ffdeb8f37b0baef81f48`) ponía el deadline en 2028-12-14; la v3 mantiene **una sola mirada**, mueve el deadline a **2029-06-30** para no predeterminar falta de muestra y añade el estado duro de fuente no forward. No se miró ningún dato forward entre versiones.  
**Estado:** congelado. No se cambia la ventana, el umbral, el mínimo, la fecha de puntuación, la fuente ni la regla de cierre después de ver datos forward.  
**Fuente:** `profiles/live_8765/yedbot.db`, perfil `profiles/live_8765/config.json`, SHA-256 `7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514`.  
**Corte:** `2026-12-14 00:00:00 America/New_York` (EST, UTC−05:00). Solo cuenta una operación con `entry_ts >= 2026-12-14T05:00:00Z`.  
**Deadline:** `2029-06-30 00:00:00 America/New_York` (2,54 años desde el corte; da margen sobre la estimación de 40).  
**Instrumento:** MNQ, modo `paper`, sin LIVE.  
**Alcance:** solo lectura. No se toca el motor, la config, la DB, el 8765, la base ni el OOS. Sin commits.

## 0. Hecho de fuente que queda escrito antes de medir

El registro del 8765 **sí tiene la hora de entrada** en un campo claro: `trades.entry_ts`, epoch Unix en segundos. También tiene `exit_ts`, `qty`, `gross_pnl`, `fees`, `pnl`, `risk_amount` y `meta.config_sha256`. No tiene `created_ts` ni un campo de “primera vez visto”.

En el momento de sellar, el 8765 corre un **replay de datos históricos**: `feed.provider=csv`, `feed.start_date=2023-01-10`, `feed.forward_window=false`, y el CSV termina el 2026-06-30. Las 195 operaciones actuales tienen entradas entre 2023-01-10 y 2024-10-10; **ninguna** tiene `entry_ts` posterior al corte. El replay puede seguir produciendo operaciones, pero con fechas históricas anteriores al corte. Por tanto, **la fuente actual no puede generar por sí sola una sola operación elegible**.

Esto no se corrige con el tracker. Se deja escrito para no confundir “operación nueva en la DB” con “evidencia futura”. Si el 8765 se reinicia con datos nuevos posteriores al corte, el tracker las contará por `entry_ts`; si sigue con el CSV 2023–2026, contará cero para siempre.

**Camino operativo:** la config debe quedar intacta en SHA `7061d5fd…`. Eso obliga a **extender el mismo `feed.csv_path`** con barras reales posteriores al corte y dejar que el replay llegue a ellas; no se puede cambiar `feed.csv_path`, `feed.start_date` ni `feed.forward_window` sin romper la identidad y convertir esto en otro test. Si se cambia la config, este pre-registro no aplica y hay que abrir uno nuevo. El tracker debe marcar `source_forward=false` mientras la config siga en replay y no existan entradas posteriores al corte.

## 1. Pregunta y regla congelada

**Pregunta:** ¿la ventana de entrada 13:00–15:59 ET del test de papel supera, con evidencia posterior al corte, un PF neto de 1,335 y al grupo de horas descartadas?

- **Ventana del filtro:** hora real de entrada en ET, `13:00 <= HH:MM < 16:00`. Es la misma ventana de tres horas (13, 14 y 15) del estudio previo, aplicada ahora a la **hora de entrada**, como pide este encargo. No es la hora de señal del backtest anterior; esa diferencia queda declarada.
- **Grupo filtrado:** operaciones elegibles cuya entrada cae en la ventana.
- **Grupo descartado:** operaciones elegibles cuya entrada cae fuera de la ventana.
- **No hay rejilla:** no se prueban otras horas, ni 13:00–15:00 exactas, ni 13:30–15:30, ni combinaciones con volatilidad.

## 2. Universo elegible

Una operación es elegible solo si cumple todo:

1. `mode = 'paper'`.
2. `meta.config_sha256 = 7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514`.
3. `entry_ts >= 2026-12-14 00:00:00 ET`.
4. Está cerrada: `exit_ts` válido y `pnl`, `gross_pnl`, `fees`, `risk_amount` finitos.
5. `risk_amount > 0` para poder calcular R neto.
6. Una fila por `id`, que es obligatorio (la tabla lo declara clave primaria). Si una fila no tiene `id`, se excluye y se reporta; no se sustituye por `signal_id`. Nunca se duplica por correr el tracker dos veces.

No se usan operaciones anteriores al corte, ni operaciones de otro perfil, ni backtests, ni filas sintéticas. No se imputan horas ni PnL.

## 3. Campos de la tabla forward

`trades_forward.csv` tendrá una fila por operación elegible, ordenada por `entry_ts, id`:

`trade_id, signal_id, fecha_entrada_et, entrada_chicago, entrada_et, pasa_filtro, pnl_bruto_usd, slippage_usd, costos_usd, neto_usd, r_neto, qty, exit_reason`.

- `entrada_chicago`: `America/Chicago`, formato `YYYY-MM-DD HH:MM:SS`.
- `entrada_et`: `America/New_York`, el mismo instante.
- `pasa_filtro`: `true` si la hora de `entrada_et` está en `[13:00, 16:00)`.
- `pnl_bruto_usd`: `gross_pnl` de la DB.
- `slippage_usd`: deslizamiento **ya embebido** en el precio de entrada, calculado como `abs(entry_price - meta.signal_entry) * point_value * qty`; si falta `signal_entry`, queda vacío. No se resta otra vez del neto.
- `costos_usd`: `fees` de la DB.
- `neto_usd`: `pnl` de la DB.
- `r_neto`: `pnl / risk_amount`.

El neto de la DB ya es `gross_pnl − fees`; el slippage está dentro de `gross_pnl`. La tabla no inventa un segundo cargo.

## 4. Puntuación: una sola mirada en el deadline

- **Mínimo:** 40 operaciones filtradas cerradas.
- **Fecha de la única mirada:** `2029-06-30 00:00:00 ET`. No hay aprobación ni cierre antes de esa fecha; el tracker solo acumula y describe.
- **Corte de la mirada:** se usan todas las operaciones elegibles con `exit_ts <= deadline`; no se usa ninguna que cierre después. `T = deadline`.
- **PF neto:** suma de `pnl` positivos / valor absoluto de la suma de `pnl` negativos. Si el grupo no tiene pérdidas, el PF es `n/d` y **no aprueba**. Si no tiene operaciones, `n/d` y **no aprueba**.
- **Aprobación:** el filtro se aprueba solo si `PF_filtrado >= 1,335` **y** `PF_filtrado > PF_descartado`, con al menos 40 operaciones filtradas. Las dos condiciones son obligatorias.
- **Cierre:** si al deadline hay 40 o más filtradas y falla cualquiera de las dos condiciones, la línea se cierra sin parches. No hay una segunda mirada con más datos.
- **Falta de muestra:** si al deadline hay menos de 40 filtradas, no se aprueba ni se cierra: se declara falta de muestra y decide Escobar si sigue esperando.
- **Sin miradas intermedias:** llegar a 40 antes del deadline no dispara un veredicto; la muestra se congela en el deadline.

## 5. Fecha esperada y coste

- **Fecha de puntuación:** el **2029-06-30**, por regla. No es la fecha en que se alcanzan 40; es la única fecha de veredicto.
- **Con la fuente actual:** **no hay muestra posible**. El replay no produce entradas posteriores al corte; la cuenta elegible es cero y no puede llegar a 40. La fecha esperada es “ninguna hasta cambiar la fuente”.
- **Si se alimenta el mismo CSV con datos posteriores al corte:** al ritmo histórico del filtro, 69 operaciones en 3,47 años ≈ 19,9 filtradas/año. 40 filtradas ≈ 2,01 años, alrededor del **2028-12-21**. Llega antes del deadline de 2029-06-30, pero el coste es de dos años o más desde el corte. No se usa el ritmo del replay (8×) para prometer una fecha: el replay no es evidencia futura.

## 6. Regla de cierre escrita

1. Al deadline (2029-06-30), si hay 40 o más filtradas y el PF filtrado es `< 1,335` o no supera al descartado: **cerrar la línea**. No se ajusta la ventana, no se cambia el umbral, no se espera a tener más muestra.
2. Al deadline, si hay 40 o más y cumple las dos condiciones: **aprobar** solo para este perfil y estas fechas; no se generaliza a LIVE ni a otro instrumento.
3. Al deadline, si hay menos de 40: **falta de muestra**; no se aprueba ni se descarta; decide Escobar.
4. No hay cierre ni aprobación anticipados. La primera y única mirada es el deadline.
5. Mientras la fuente siga siendo replay sin entradas posteriores al corte, el estado es **source_not_forward**; no se puede aprobar ni cerrar por falta de muestra antes del deadline.

## 7. Archivos y verificación

- Tracker: `var/forward_hora_filtro/tracker_forward_hora.py`.
- Tabla: `var/forward_hora_filtro/trades_forward.csv`.
- Estado regenerable: `reports/backtest/FORWARD_HORA_FILTRO_STATUS.md` y `var/forward_hora_filtro/status.json`.
- Verificador independiente: `var/forward_hora_filtro/verify_forward_hora.py`.
- Tests: `tests/test_forward_hora_filtro_20261213.py`.
- SHA estático: `var/forward_hora_filtro/SHA256SUMS_FORWARD_HORA_FILTRO.txt`.
- SHA de salida (snapshot): `var/forward_hora_filtro/SHA256SUMS_FORWARD_OUTPUTS.txt`; cambia con cada regeneración y no sustituye al estático.
- El tracker abre la DB en `mode=ro` y no escribe en ella. Si el SHA de la config no coincide, se detiene sin escribir filas.
- El verificador recalcula corte, ventana, horas, PF, grupos y estado desde la DB; no importa el tracker.
- El pre-registro queda sellado por el SHA externo `var/forward_hora_filtro/PREREG_SHA256.txt`. No se reescribe este archivo.
- El informe de estado regenerable está separado (`reports/backtest/FORWARD_HORA_FILTRO_STATUS.md`) porque este pre-registro es inmutable; el usuario pidió el pre-registro en `reports/backtest/FORWARD_HORA_FILTRO_PREREG.md` y se conserva así.

## 8. Límites

- La fuente actual es replay histórico; no es forward. El estado duro `source_not_forward` lo declara.
- La ventana es 13:00–15:59 ET (horas 13, 14 y 15), no 13:00–14:59. Se conserva la ventana de tres horas del filtro original; no se re-elige.
- La hora de entrada no es la hora de señal del estudio previo; el resultado forward no replica exactamente aquel PF 1,3816.
- El slippage se deriva del fill y `signal_entry`; no hay un campo de slippage separado en la DB.
- No hay campo de primera inserción; la elegibilidad se decide por `entry_ts`. Si el bot reescribe una operación antigua con entrada futura, el tracker la contaría; el filtro de config y la revisión manual del CSV lo detectan.
- Sin commits, sin LIVE, sin tocar el 8765.
