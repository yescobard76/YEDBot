# Fill límite real y revisión del filtro de no-llenables

**Fecha:** 2026-12-03  
**Alcance:** 0,33 y 0,34, W1–W6 (362 sesiones), `signal_entry`, retest y validez 210 min desde breakout.  
**Restricciones respetadas:** no se editó `profiles/live_8765/config.json`, no se abrió la DB, no se enviaron órdenes, no se tocó el proceso 8765 (PID 16016) ni H1, no se modificó el preregistro.

---

## 1. Respuesta corta (revisada)

**El fill límite real no evita los 15/15 no-llenables.** Llena **14/15**: 0,33 llena **7/7** y 0,34 **7/8**; sólo `2025-05-23-long` (0,34) no toca el nivel antes de expirar. La razón es que 14 de los 15 “never” **sí tocan `signal_entry` antes de `entry_ts`**, entre 1 y 104 minutos antes. El label anterior era “no toca después de la entrada del motor”, no “nunca llenable”.

**El neto total sube, pero el edge fillable y el OOS caen:**

| Variante | Neto límite | OOS límite | Δ total vs baseline | Δ OOS | Neto fillable | Δ fillable | Never fills | Never neto |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0,33 | **7.219,34** | **97,28** | **+2.813,16** | **-412,00** | 4.025,10 | **-381,08** | 7/7 | 3.194,24 |
| 0,34 | **6.172,02** | **-145,70** | **+2.423,66** | **-689,00** | 3.015,78 | **-732,58** | 7/8 | 3.156,24 |

Baseline auditado: 4.406,18 / 3.748,36; OOS 509,28 / 543,30; 65 fills ejecutables.

El total sube por los **14 fills pre-entrada** (3.194,24 / 3.156,24), todos en W1–W4, y por no tomar 2 fills fuera de validez que sumaban **-299,42**. El bloque fillable completo cae igualmente (-381,08 / -732,58) y el OOS cae en ambas variantes. Desglose exacto: +3.194,24/+3.156,24 (14 fills) + 299,42 (2 negativos no tomados) - 680,50/-1.032,00 (coste de timing en los 63 fills originales) = **+2.813,16/+2.423,66**. La conclusión anterior —“la orden límite evita 15/15 y conserva el edge”— queda **revertida**: no evita los 15 y no conserva el edge fillable/OOS. El modelo conservador (fill al nivel incluso con gap) mantiene el signo: 6.834,76 / 5.810,26 total; OOS 35,98 / -195,60.

---

## 2. Modelo de fill límite

El modelo se añadió al harness como post-proceso de los 145 trades reconstruidos, reutilizando `ExecutionEngine._manage_position` para stop/target/sesión:

- **Orden:** límite en `meta.signal_entry`; se arma en el retest.
- **Primera vela elegible:** `retest_ts + 60` (la señal se confirma al cierre del retest).
- **Validez:** `breakout_ts + 210 min`, capada al cierre de sesión 15:55 ET.
- **Fill:** largo si `low <= level`; corto si `high >= level`.
- **Gap:** si la vela abre atravesando el nivel, el modelo base llena al **open** (mejor precio); la sensibilidad conservadora llena al **nivel**. Ambos escenarios se reportan.
- **Colas/mechas:** un toque de mecha cuenta; no hay ticks ni camino intrabar. Se asume fill completo en el primer toque, sin cola ni parciales.
- **Vela de fill:** si el fill fue al open, se evalúan stop/target en esa vela; si fue mecha, las salidas empiezan en la vela siguiente (supuesto conservador).
- **Salidas:** `ExecutionEngine._manage_position` (stop/target, gap al open, slippage de salida, vela ambigua = stop primero); cierre de sesión a las 15:55; fees 0,62/contrato/lado.
- **Expiración:** si no hay toque antes de `breakout + 210`, la orden se cancela; no hay fill posterior. Los toques posteriores a la expiración no se usan.
- **Qty/stop/target:** fijos desde el trade original; no se re-dimensiona al cambiar el precio de entrada.

### Calibración del motor de salidas

Con `entry_price`/`entry_ts` originales y la vela de entrada evaluada, el motor reproduce el P&L `next_open`:

- **143/145 exactos**.
- **2/145 tolerados** con diferencia de **1,00 USD**: el mismo trade en 0,33 y 0,34 (`2025-11-28-long`), cierre de sesión; el harness cierra con close de NQ y la serie de ejecución es MNQ, un tick de 0,25 pts × 2 contratos × 2 USD.
- **0 mismatches** fuera de esa tolerancia.

Sin esta calibración no se publica el resultado límite. El modelo límite cambia sólo la entrada; las salidas son las mismas que el baseline.

---

## 3. Resultado medido

| Variante | Fills | No-fill | Neto | OOS | PF | DD | Δ total | Δ OOS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0,33 | 70 | 2 | **7.219,34** | **97,28** | 2,1038 | 999,42 | +2.813,16 | -412,00 |
| 0,34 | 70 | 3 | **6.172,02** | **-145,70** | 1,9337 | 1.515,20 | +2.423,66 | -689,00 |
| Baseline 0,33 | 65 | 7 | 4.406,18 | 509,28 | 1,6575 | 1.724,38 | — | — |
| Baseline 0,34 | 65 | 8 | 3.748,36 | 543,30 | 1,5840 | 1.809,62 | — | — |

`Neto fillable` = 63/65 fills; los 2 cancelados por validez suman -299,42 y no entran en ese neto.

Descomposición exacta:

- **0,33:** fillable llenado 4.025,10 + never 3.194,24 = 7.219,34. Los 2 fillable no llenados suman -299,42. Frente a los mismos 63 fills del baseline (4.705,60), el timing límite les quita **680,50**; no tomar los 2 negativos recupera 299,42, y el bloque fillable completo cae 381,08.
- **0,34:** fillable llenado 3.015,78 + never 3.156,24 = 6.172,02. Los 2 no llenados suman -299,42. Frente a los mismos 63 fills del baseline (4.047,78), el timing límite les quita **1.032,00**; no tomar los 2 negativos recupera 299,42, y el bloque completo cae 732,58.
- **OOS:** 97,28 / -145,70. No hay ningún never en W5–W6; todo el OOS es fillable y cae 412,00 / 689,00 frente al baseline.
- **Concentración:** W4 aporta 4.207,84 / 7.219,34 = **58,3%** en 0,33 y 3.507,78 / 6.172,02 = **56,8%** en 0,34. W5+W6: 97,28 / -145,70.
- **Sensibilidad conservadora:** 6.834,76 / 5.810,26 total (+2.428,58 / +2.061,90); OOS 35,98 / -195,60 (-473,30 / -738,90); never 7/7 y 7/8. El signo no depende de llenar los gaps al open.

---

## 4. Los 14 fills que el modelo anterior llamaba “never”

La etiqueta `never_fillable_before_exit` sólo miraba desde `entry_ts` hasta `exit_ts`. Al colocar la orden en el retest, 14 de los 15 tocaron el nivel **antes** de la entrada del motor:

| id | Variante | Dirección | W | Fill límite | Min antes de entry | P&L old | P&L límite |
|---|---|---|---:|---:|---:|---:|---:|
| 2025-01-24-short | 0,33 / 0,34 | short | W1 | sí | -21 | +326,52 | +465,52 |
| 2025-02-13-long | 0,33 / 0,34 | long | W1 | sí | -1 | +349,56 / +307,56 | +562,56 / +520,56 |
| 2025-02-18-short | 0,33 / 0,34 | short | W1 | sí | -11 | +248,28 | +395,28 |
| 2025-03-17-short | 0,34 | short | W1 | sí | -7 | +135,04 | +489,04 |
| 2025-05-23-long | 0,34 | long | W2 | **no** | — | +396,52 | 0,00 |
| 2025-06-24-long | 0,33 / 0,34 | long | W2 | sí | -6 | +335,52 | +442,52 |
| 2025-08-08-long | 0,33 | long | W3 | sí | -104 | -6,96 | +485,04 |
| 2025-09-23-short | 0,33 / 0,34 | short | W3 | sí | -1 | +416,30 | +468,80 |
| 2025-11-11-short | 0,33 / 0,34 | short | W4 | sí | -1 | +354,52 | +374,52 |

Lectura:

- **0,33:** 7/7 fills; 0 evitados. Neto de esos fills: **3.194,24** (vs 2.023,74 del ledger old).
- **0,34:** 7/8 fills; **1 evitado** (`2025-05-23-long`). Neto: **3.156,24** (vs 2.520,26 old, que incluía el +396,52 no llenado).
- El fill al nivel es **mejor** que el `next_open` tardío; por eso el P&L de estos 14 es mayor que el old. No son beneficios ficticios: el nivel fue negociado antes de la entrada del motor. El problema anterior era de **timing de entrada**, no de falta de toque.
- Sólo `2025-05-23-long` (0,34) es realmente no-llenable en la ventana: no toca antes de `breakout+210`.

### Los 2 fillables que el límite cancela

`2025-09-16-short` (at-fill) y `2025-09-25-long` (later) tienen el **retest y la entrada después de `breakout+210`**; la orden ni se arma y su toque posterior tampoco se usa. Su P&L old suma **-299,42**, así que no tomarlos **mejora** el neto; no son edge positivo. Son los dos no-fill de 0,33 y dos de los tres de 0,34 (el tercero es el never `2025-05-23-long`).

De los 5 toques fuera de los 210 min del análisis anterior, sólo estos 2 quedan sin fill; los otros 3 tuvieron un toque anterior dentro de la validez y sí llenan.

---

## 5. Por qué el total sube y el edge cae

El total no es comparable con el baseline si se ignora la composición:

- Los **63 fills originales que el límite sí llena** rinden **4.025,10 / 3.015,78**. Frente a los mismos 63 del baseline (**4.705,60 / 4.047,78**), el timing límite les quita **680,50 / 1.032,00**. Los 2 cancelados suman -299,42 y no entran; no tomarlos recupera 299,42, pero el bloque fillable completo (65) aún cae 381,08 / 732,58.
- Los **14 fills pre-entrada** añaden **3.194,24 / 3.156,24**, todos W1–W4. Son las **mismas señales** del ledger, no señales nuevas: el motor ya las había tomado en `next_open` y el baseline ejecutable las excluía; el límite las llena antes. Sin ellos, el límite sería peor que el baseline.
- El **OOS** no recibe ningún fill nuevo: los 15 never son W1–W4. El OOS cae -412,00 / -689,00 porque los fills originales de W5–W6 rinden menos con entrada límite.
- Por tanto: **el total sube por selección in-sample; el edge fillable y el OOS se recortan**. La sensibilidad conservadora confirma el patrón (total +2.428,58 / +2.061,90; OOS -473,30 / -738,90).

---

## 6. Filtros previos: qué queda

- **Gap 60 ticks:** 0,33 4.627,10 (+220,92 total, -254,52 OOS); 0,34 3.190,04 (-558,32 total, -577,04 OOS). Deja 3/7 y 4/8 “never” y no captura los toques pre-entrada. **Descartado.**
- **TTL 180 post-hoc sobre entradas existentes:** conservaba 65/65 y el baseline, pero no es una orden real; no puede capturar los 14 toques pre-entrada. El “15/15 evitados” del informe anterior era un artefacto de mirar sólo desde `entry_ts`. **Superado por el fill límite real.**
- **At-fill only:** 4.287,92 / 1.857,50; pierde 1.890,86 de 0,34. **Descartado.**
- **Orden límite real:** no evita los 15 (llena 14), sube total, baja fillable y OOS. **No es un filtro de no-llenables; es un cambio de timing con coste OOS.**

---

## 7. Recomendación (revertida)

**Primaria:** mantener el **baseline auditado `next_open` + haircut ejecutable** como alternativa medida que conserva el OOS: **4.406,18 / 3.748,36** total y **509,28 / 543,30** OOS. No adoptar la orden límite como “filtro que evita los no-llenables”: no los evita (14/15 llenan) y recorta el edge fillable/OOS.

**Si el objetivo es maximizar el total in-sample:** la orden límite en **0,33** es la mejor lectura (7.219,34; +2.813,16), pero su OOS es **97,28** (por debajo de 509,28) y todo el gains nuevo es W1–W4. Es un candidato a **forward/walk-forward**, no una mejora validada. En **0,34** el OOS es **-145,70**: no promoverla.

**0,33 vs 0,34:** 0,33 mantiene OOS positivo (97,28) y menor DD (999,42); 0,34 tiene OOS negativo y DD 1.515,20. Si se elige el límite, 0,33 es la única defendible, y aun así no supera el OOS del baseline.

**No hacer:** aplicar la orden límite a la config viva, promover 0,34 por su total, o usar el TTL 180/gap 60 como sustituto. El preregistro sigue congelado; el holdout post-742 sigue `can_execute=false`; no se ejecutó forward ni LIVE.

---

## 8. Limitaciones

- OHLC 1m, no ticks: el toque de mecha cuenta; no se modela cola, prioridad ni parciales; el camino intrabar no se conoce.
- El modelo es un **reprecio trade a trade** sobre las 145 señales del ledger; no re-ejecuta la estrategia completa ni aplica `max_trades_per_day`, cooldown, solapamiento de posiciones, límites diarios o sizing/equity. Los 14 fills son las mismas señales, pero entrar antes puede cambiar el estado de la sesión; el neto mide el fill límite, no un backtest path-dependent completo.
- El fill base usa el open cuando la vela atraviesa el nivel; la sensibilidad conservadora usa el nivel. Ambos escenarios dan el mismo signo.
- En fills de mecha, las salidas empiezan en la vela siguiente; en fills al open, se evalúa la vela de fill. Es una convención conservadora, no una reconstrucción tick a tick.
- La calibración reproduce 143/145 exactos; 2/145 (mismo trade en dos variantes) difieren 1,00 USD por el close NQ/MNQ del cierre de sesión.
- Qty/stop/target fijos desde el trade original; no se re-dimensiona al entrar al límite.
- W5+W6 no es un holdout limpio: se usó en la selección de la vecindad. Los resultados OOS son descriptivos.
- 145 trades; umbrales y modelo vistos ex post; sin corrección por comparaciones múltiples.
- No se ejecutó forward/LIVE; H1 sellado; no se tocó config, DB, órdenes ni el proceso 8765.

---

## 9. Reproducción

```bash
python reports/no_fill_filter_20261203/build_trades_20261203.py          # ~297 s
python reports/no_fill_filter_20261203/analyze_features_20261203.py
python reports/no_fill_filter_20261203/analyze_filters_20261203.py
python reports/no_fill_filter_20261203/analyze_edge_20261203.py
python reports/no_fill_filter_20261203/analyze_timing_20261203.py
python reports/no_fill_filter_20261203/limit_fill_20261203.py            # fill límite + calibración
python reports/no_fill_filter_20261203/verify_report_20261203.py         # asserts, imprime OK
```

Evidencia:

- `limit_fill_20261203.json`: calibración, 145 registros con fill/no-fill, total/OOS, sensibilidad conservadora.
- `limit_fill_20261203.log`: salida de la corrida.
- `trades_retr33_34_20261203.json`: features y grupos originales.
- `reports/reprice_retr33_34_20261202/`: baseline auditado.
- `docs/PRE_REGISTRO_VALIDACION_RETR33_2026-12-03.md`: preregistro congelado, no tocado.
