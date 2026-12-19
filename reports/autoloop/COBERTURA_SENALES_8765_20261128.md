# Cobertura de señales de la viva 8765 frente a la original

**Fecha de corte:** 2026-11-28. **Fuente:** trades ya persistidos del contraste `current_vs_original`; no se reejecutó ningún backtest.

**Veredicto corto:** las **40 señales solo-viva no son un edge homogéneo**. De ellas, **13 son retests tardíos (>150 min)** que la original no puede generar con validez 150; bajo `next_open` aportan **+2.479,06 USD** y sostienen todo el resultado extra. Las otras **27** no tienen edge (`next_open` **−335,88**, OOS **−816,14**). Dentro de las 13, la firma más limpia es **9 señales con stop estructural ≤25 % del OR**: **+2.319,70**, R medio **+0,937**, 8/9 ganadoras y las seis ventanas positivas. Pero son **9 operaciones descubiertas después de mirar el ledger**: es una hipótesis, no una validación ni una mejora adoptable.

No se tocó el 8765, ni `profiles/live_8765/config.json`, ni la DB, ni `data/bars.csv`, ni `data/config.json`; no se rehizo el family test de 32 ni se abrió un forward nuevo. W1-W6 solo se usan como etiquetas de estabilidad sobre datos ya persistidos.

## 1. Perímetro y método

- **Brazos:** viva `8/300/210/24`, TP2, `or_retracement` 0,382, `touch`; original `5/200/150/12`, TP3, `or_mid`, `close`. El detalle está en `reports/autoloop/CIERRE_MISION_8765_MANUAL_VS_ORIGINAL_20261128.md`.
- **Ledgers:** `phase_1x.variants.live_next_open` (72), `phase_1x.variants.live_signal_price` (72) y `phase_1x.variants.original_next_open` (38), dentro de `reports/autoloop/improvement_proposals_20261126.json`.
- **Emparejamiento:** por `meta.signal_id`; los dos ledgers de la viva (`signal_price` y `next_open`) comparten exactamente las mismas 72 señales; el original comparte 32.
- **Comparación primaria:** `next_open` en ambos brazos. Es la comparación justa; `signal_price` es el fill que corre en la viva y se reporta aparte.
- **Sin re-simulación:** no se ejecutó el motor, no se reejecutaron W1-W6, no se consultó la DB y no se parseó H1. Las features salen de `meta` y del trade; no usan precio futuro.
- **Holdout:** `holdout_used=false`. W5-W6 es estabilidad temporal, no un holdout virgen: la muestra W1-W6 ya se usó en las selecciones previas.

## 2. Puente de cobertura exacto

La contabilidad es exacta: **Δ total = Δ comunes + solo-viva − solo-original**. La columna `signal_price` reproduce el bridge persistido de `logs/current_vs_original_20261126.json`; la columna `next_open` es la comparación justa.

| Componente | `signal_price` (viva) | `next_open` (justa) |
|---|---|---|
| 32 comunes, viva | +253,22 | -661,56 |
| 32 comunes, original | +2.019,18 | +2.019,18 |
| Δ comunes | -1.765,96 | -2.680,74 |
| 40 solo-viva | +4.297,44 | +2.143,18 |
| 6 solo-original | -1.357,74 | -1.357,74 |
| **Δ total** | **+3.889,22** | **+820,18** |
| Total viva (72) | +4.550,66 | +1.481,62 |
| Total original (38) | +661,44 | +661,44 |

- **Bridge persistido:** 32 comunes, 40 solo-viva y 6 solo-original; Δ total +3.889,22 con `signal_price`. Coincide al centavo con `logs/current_vs_original_20261126.json`.
- **Comparación justa:** Δ total +820,18 (`next_open`). El `signal_price` infla el delta en **+3.069,04**; por eso el análisis de repetibilidad usa `next_open`.
- **El +820,18 no es un edge por señal:** en las 32 comunes la viva pierde **-661,56** frente a **+2.019,18** de la original (Δ -2.680,74). Lo compensa con **+2.143,18** de cobertura y con **+1.357,74** de pérdidas que la original carga en sus 6 exclusivas.
- **Fragilidad:** la viva completa queda en **+1.481,62**; sin las 13 tardías sería **-997,44**, y sin las 9 tardías-tight sería **-838,08**. Frente al núcleo común de la original (**+2.019,18**), la viva completa ya pierde **-537,56**. Es aritmética del ledger, no un contrafactual re-simulado.

> Lectura: la viva gana el agregado porque cubre señales que la original no toma y porque la original pierde en sus 6 exclusivas. No porque sea mejor en las 32 señales que ambas comparten.

## 3. Features ex ante y cortes

Todas las variables son conocidas en el momento de la señal; no hay look-ahead. La tabla fija qué se usó y qué no.

| Feature | Definición | Uso |
|---|---|---|
| `entry_delay_min` | minutos desde la confirmación de la ruptura hasta la señal | corte **>150** (frontera de config: validez original 150) |
| `entry_pos` | ubicación del `signal_entry` dentro del OR: 0 = borde de ruptura, 1 = borde opuesto | descriptor; no separa por sí solo |
| `orb_width_ticks` | ancho del Opening Range en ticks | descriptor; no separa por sí solo |
| `stop_ratio` | `stop_ticks / orb_width_ticks` | corte **≤0,25** (post hoc, ver §4.3) |
| `retest_distance_ticks` | distancia del cierre de ruptura a la referencia | **no** es la tolerancia 12/24; no se usa como corte |
| `direction`, `window` | dirección y ventana W1-W6 | estratos descriptivos |

- `retest_distance_ticks` es grande por construcción: mediana 231 ticks en la viva y 365 en la original. No es la tolerancia de 12/24 ticks; usar `>12` como proxy de “fuera de cobertura” sería incorrecto.
- La original tiene `entry_delay_min` máximo **149**; la viva llega a **205**. Por eso **todo delay >150 es, por definición, solo-viva**. Es el único corte con frontera de configuración.
- El ledger no aísla el efecto de `retest_tolerance_ticks` 24 vs 12, `entry_trigger` touch vs close ni el timing de SMT. Esas son explicaciones residuales de las 27 tempranas y de las 6 solo-original; no se atribuyen.

## 4. Las 40 señales solo-viva

### 4.1 No son homogéneas: 13 tardías y 27 tempranas

Bajo `next_open`, todo el neto extra está en las **13 tardías**; las **27 tempranas** son ligeramente negativas. Bajo `signal_price` las 27 parecen positivas, pero la diferencia es fill, no selección.

| Grupo | n | Neto next | R medio next | Ganadoras | PF next | Neto SP | R medio SP |
|---|---|---|---|---|---|---|---|
| 40 solo-viva | 40 | +2.143,18 | +0,224 | 22/40 (55,0 %) | 1,53 | +4.297,44 | +0,509 |
| 13 tardías >150 | 13 | +2.479,06 | +0,715 | 10/13 (76,9 %) | 3,93 | +3.482,06 | +1,241 |
| 27 tempranas ≤150 | 27 | -335,88 | -0,013 | 12/27 (44,4 %) | 0,90 | +815,38 | +0,157 |

- **13 tardías:** 10 largos / 3 cortos; delay 151-205; IS W1-W4 **+1.146,92** (R +0,512), OOS W5-W6 **+1.332,14** (4/4, R +1,170). Positivas en 5 de 6 ventanas; W3 es la única negativa.
- **27 tempranas:** 15 largos / 12 cortos; delay 8-134; IS **+480,26** (R +0,160), OOS **-816,14** (0/4, R -1,005). No hay edge fuera de muestra.
- **Peso:** las 13 tardías son el 32,5 % de las 40, pero aportan **+2.479,06** frente a **+2.143,18** del total: las 27 restan. El resultado extra no es “una mejora de las 40”; es una mejora de 13.

#### Estabilidad por ventana (`next_open`)

| Ventana | n tardías | Neto tardías | R tardías | n tempranas | Neto tempranas | R tempranas | n total | Neto total | R total |
|---|---|---|---|---|---|---|---|---|---|
| W1 | 3 | +252,12 | +0,167 | 9 | +287,74 | +0,227 | 12 | +539,86 | +0,212 |
| W2 | 2 | +124,36 | +0,370 | 3 | -81,70 | -0,327 | 5 | +42,66 | -0,048 |
| W3 | 2 | -121,12 | -0,110 | 7 | -100,36 | +0,034 | 9 | -221,48 | +0,002 |
| W4 | 2 | +891,56 | +1,795 | 4 | +374,58 | +0,595 | 6 | +1.266,14 | +0,995 |
| W5 | 1 | +278,80 | +0,740 | 1 | -244,44 | -1,010 | 2 | +34,36 | -0,135 |
| W6 | 3 | +1.053,34 | +1,313 | 3 | -571,70 | -1,003 | 6 | +481,64 | +0,155 |

- Las 13 tardías son positivas en W1, W2, W4, W5 y W6; W3 es **−121,12**. No es un artefacto de una sola ventana, pero W3 muestra que no es monótono.
- Las 27 tempranas ganan en W1-W4 y pierden **−816,14** en W5-W6 (0/4). Su aparente positivo agregado es IS y no sobrevive al tramo temporal.

### 4.2 El patrón que queda: tardío × stop ajustado

La mediana de `stop_ratio` de las 13 tardías es **0,19**, frente a **0,63** de las 27 tempranas. Al cruzar retraso y stop/OR aparece una celda mucho más limpia: **tardío con `stop_ratio ≤ 0,25`**.

| Celda | n | Neto next | R medio next | Ganadoras | Ventanas |
|---|---|---|---|---|---|
| **Tardía + stop/OR ≤0,25** | 9 | **+2.319,70** | **+0,937** | **8/9** | **6/6 positivas** |
| Tardía + stop/OR >0,25 | 4 | +159,36 | +0,215 | 2/4 | W3 −371,20; W4 +472,52 |
| Temprana + stop/OR ≤0,25 | 8 | -356,44 | -0,018 | 3/8 | sin patrón |
| Temprana + stop/OR >0,25 | 19 | +20,56 | -0,011 | 9/19 | sin patrón |

- **No es “stop ajustado” a secas:** en las 72, el grupo `≤0,25` suma **-257,72** y el `>0,25` suma **+1.739,34**. El edge aparece solo al cruzar con retraso >150: es una interacción, no una regla universal.
- **9 tardías-tight:** 7 largos / 2 cortos; delay 157-205; stop 49-198 ticks; `stop_ratio` 0,13-0,21; OR 292-753 ticks; 8/9 ganadoras; **+2.319,70**; R medio **+0,937**; PF 9,45.
- **Todas las ventanas positivas:** W1 +194,08; W2 +124,36; W3 +250,08; W4 +419,04; W5 +278,80; W6 +1.053,34. IS W1-W4 **+987,56** (4/5); OOS W5-W6 **+1.332,14** (4/4).
- **Los 9 stops son ≤198 ticks**, por debajo del tope original de 200. En elegibilidad de señal, el habilitador de esta celda es la **validez 150→210**, no el tope 300 de la viva; el sizing 8 vs 5 no se neutraliza y el neto no es directamente comparable con la original. Es una observación aritmética, no un contrafactual corrido.
- **Bajo `signal_price`:** los 9 suman **+3.135,70** (R +1,628); el fill aporta **+816,00**, el 26,0 % de ese neto. La comparación justa sigue siendo `next_open`.
- **Bootstrap 95 % (por trade/sesión):** R medio [0,342; 1,417], neto [997,24; 3.242,12]. Permutación vs las otras 31: p=0,0415 (sin corregir).
- **Sensibilidad de umbral:** con `≤0,35` la celda tardía sigue positiva (10 ops, **+1.948,50**, R +0,742); la temprana tight queda **-923,38**. No es un artefacto de un único umbral, pero ambos cortes son post hoc.

> **Cautela central:** los 9 no son una muestra pre-registrada. Se descubren al partir las 40 después de ver el resultado; el corte 0,25 se sugiere por los datos. Un p=0,0415 en una celda de 9, elegida entre varios cortes, no es evidencia confirmatoria. Es una hipótesis para un forward pre-registrado, no una mejora para aplicar al 8765.

**Concentración:** en las 9, el top-3 aporta 52,46 % del neto y el top-5 80,66 %. No es una sola operación, pero sí está concentrado; el bootstrap del neto es ancho.

## 5. Las 6 señales solo-original

Las 6 son **todas stop-loss**, neto **-1.357,74**, R medio **-1,013**, 0/6 ganadoras. La viva no tiene ninguna operación en esas seis sesiones: no las “filtró”, simplemente no generó señal. No hay contrafactual manual.

| Sesión | Dir. | Delay min | OR ticks | Stop ticks | Pos. OR | Neto original | Salida |
|---|---|---|---|---|---|---|---|
| 2025-01-27 | long | 68 | 952 | 155,0 | 0,459 | -450,72 | stop_loss |
| 2025-05-12 | short | 129 | 773 | 61,1 | 0,446 | -161,20 | stop_loss |
| 2026-02-19 | long | 46 | 628 | 85,5 | 0,440 | -231,20 | stop_loss |
| 2026-03-23 | long | 27 | 862 | 78,1 | 0,481 | -203,70 | stop_loss |
| 2026-04-06 | short | 21 | 684 | 146,0 | 0,383 | -62,22 | stop_loss |
| 2026-05-04 | long | 31 | 445 | 94,0 | 0,346 | -248,70 | stop_loss |

- **Perfil descriptivo:** OR mediano 728,5 ticks; stop 89,75; `stop_ratio` 0,149; `entry_pos` 0,443; delay 38,5. Frente a las 40 solo-viva: OR 430; stop 185,5; `stop_ratio` 0,349; `entry_pos` 0,326.
- **Qué se puede afirmar:** son retests más profundos, en rangos más anchos y con stop ajustado; todas fallan. **Qué no se puede afirmar:** que la viva las evitó por una regla. La causa probable es la interacción referencia más profunda / trigger / timing SMT, pero el ledger no trae el tiempo de confirmación SMT. Probar eso exigiría el embudo de eventos, no H1.
- **n=6:** es una anécdota, no un patrón. No se usa para construir ninguna regla ni para recomendar un filtro.

## 6. ¿Hay un patrón ex ante repetible?

**Como grupo, no.** Las 40 no tienen un edge distinguible de cero: su R medio bajo `next_open` es **+0,224** con IC95 % [-0,134; 0,593], que cruza cero. Las 27 tempranas son negativas fuera de muestra. **Como subgrupo mecánico, sí aparece una firma:** retest >150 min, y sobre todo >150 min con stop/OR ≤0,25.

| Grupo | n | Neto next | R next | IC95 % R | OOS next | Lectura |
|---|---|---|---|---|---|---|
| 40 extras | 40 | +2.143,18 | +0,224 | [-0,134; 0,593] | +516,00 (8) | no distinguible de 0 |
| 13 tardías | 13 | +2.479,06 | +0,715 | [0,129; 1,238] | +1.332,14 (4) | firma positiva, frágil |
| 27 tempranas | 27 | -335,88 | -0,013 | [-0,437; 0,449] | -816,14 (4) | sin edge |
| 9 tardías-tight | 9 | +2.319,70 | +0,937 | [0,342; 1,417] | +1.332,14 (4) | hipótesis post hoc |
| 6 solo-original | 6 | -1.357,74 | -1,013 | — | — | anécdota: 0/6 |

- **13 vs 27:** diferencia de R medio **+0,727**, permutación p=0,0729 (sin corregir). El test de ganadoras 10/13 vs 12/27 da Fisher p=0,0896; no es concluyente.
- **Multiplicidad:** se miraron delay, `stop_ratio`, dirección, ancho de OR, profundidad de entrada y ventanas. La celda de 9 es la más favorable de varios cortes; no sobrevive a una corrección familiar. El único corte pre-definido por configuración es delay >150; el 0,25 es sugerido por los datos.
- **OOS corto:** W5-W6 aporta 4 operaciones tardías y 4 tempranas. Que las 4 tardías ganen no equivale a una validación; es el mismo W1-W6 usado antes, no un holdout nuevo.
- **Sin 2x:** este análisis es 1×. No se reejecutó la sensibilidad de costes 2× ni el family test de 32; se citan solo como contexto previo, no como resultado nuevo.

## 7. Implicación y siguiente validación

**No se cambia el 8765 ni se adopta un filtro.** La lectura correcta es: la ventaja agregada de la viva es cobertura, no una mejora general; y esa cobertura está dominada por 13 señales tardías, con una celda de 9 que parece especialmente limpia pero es post hoc. En este ledger, las 13 no existirían con validez 150 y la suma sin ellas quedaría en negativo; es aritmética del ledger, no un contrafactual re-simulado. Añadir un filtro de stop/OR ≤0,25 exigiría validación forward.

Si se quiere confirmar la hipótesis, el diseño mínimo sería:
1. Pre-registrar **`entry_delay_min > 150` y `stop_ticks / OR_width ≤ 0,25`** sobre la config manual, con el umbral fijado antes de ver el forward.
2. Correr un **forward/shadow** con el 8765 intacto; reportar neto, R, DD, PF y OOS con el mismo fill y coste.
3. No usar W1-W6 como confirmación: ya están vistos. No reabrir H1. No promover a real.
4. Si el forward no repite el signo, la conclusión es que las 13 tardías fueron una fluctuación de la muestra, no un edge.

## 8. Reproducibilidad y límites

El generador es `reports/autoloop/analyze_coverage_signals_20261128.py`; escribe `coverage_signals_8765_20261128.json` y este Markdown. Los sidecars `.sha256` se generan al final. No hay timestamps dinámicos: la fecha es fija (`2026-11-28T00:00:00+00:00`) y el JSON se ordena con `sort_keys`.

```bash
python reports/autoloop/analyze_coverage_signals_20261128.py
sha256sum -c reports/autoloop/COBERTURA_SENALES_8765_20261128.md.sha256
sha256sum -c reports/autoloop/coverage_signals_8765_20261128.json.sha256
sha256sum -c reports/autoloop/analyze_coverage_signals_20261128.py.sha256
```

**Comprobaciones que hace el script:**

- 72/38 señales, 32 comunes, 40 solo-viva, 6 solo-original; los ledgers `signal_price` y `next_open` comparten exactamente las 72 señales.
- El bridge `signal_price` coincide al centavo con `logs/current_vs_original_20261126.json`; el bridge `next_open` cierra en +820,18.
- La original no supera 150 min de delay; las 13 tardías sí; los 9 stops tardíos-tight son ≤200 ticks; las 6 solo-original no comparten sesión con ninguna operación de la viva.
- Los hashes de `profiles/live_8765/config.json`, `profiles/live_8765/yedbot.db`, `data/config.json` y `data/bars.csv` siguen siendo los protegidos. El script solo los lee para hashear; no los escribe.

**Límites:**

- No se re-simuló, no se reejecutó W1-W6, no se rehizo el family test de 32, no se abrió forward y no se tocó el 8765.
- No se aísla `retest_tolerance_ticks` 24 vs 12, `entry_trigger` touch vs close ni el timing SMT; son hipótesis residuales.
- El 9-cell es post hoc; el 13-cell tiene la frontera de config pero sigue siendo una partición de la misma muestra. No hay confirmación.
- El 6 solo-original no tiene contrafactual manual; su -1.357,74 es el coste de la original, no una pérdida que la viva haya evitado por diseño.
- El análisis es 1×; no se reejecutó 2×. La DB/panel del 8765 no se usa como fuente: la fuente es el ledger persistido.

## Anexo A. Las 13 señales tardías (`next_open`)

| Sesión | W | Dir. | Delay | OR | Stop | Stop/OR | Qty | Neto next | R next | Salida |
|---|---|---|---|---|---|---|---|---|---|---|
| 2025-01-31 | W1 | long | 186 | 489 | 190 | 0,39 | 2 | -200,48 | -1,01 | stop_loss |
| 2025-02-13 | W1 | long | 170 | 465 | 62 | 0,13 | 8 | +194,08 | +0,38 | take_profit |
| 2025-03-25 | W1 | long | 180 | 292 | 194 | 0,66 | 2 | +258,52 | +1,13 | session_close |
| 2025-05-28 | W2 | short | 157 | 464 | 85 | 0,18 | 5 | +398,80 | +1,76 | take_profit |
| 2025-06-18 | W2 | long | 189 | 399 | 76 | 0,19 | 6 | -274,44 | -1,02 | stop_loss |
| 2025-07-30 | W3 | long | 171 | 302 | 94 | 0,31 | 5 | -371,20 | -1,01 | stop_loss |
| 2025-08-26 | W3 | long | 205 | 366 | 49 | 0,13 | 8 | +250,08 | +0,79 | take_profit |
| 2025-10-29 | W4 | short | 151 | 259 | 249 | 0,96 | 2 | +472,52 | +1,75 | take_profit |
| 2025-12-31 | W4 | short | 169 | 541 | 110 | 0,20 | 4 | +419,04 | +1,84 | take_profit |
| 2026-02-27 | W5 | long | 187 | 626 | 90 | 0,14 | 5 | +278,80 | +0,74 | take_profit |
| 2026-04-16 | W6 | long | 188 | 711 | 112 | 0,16 | 4 | +399,04 | +1,50 | take_profit |
| 2026-04-17 | W6 | long | 160 | 753 | 136 | 0,18 | 3 | +318,78 | +1,11 | take_profit |
| 2026-05-14 | W6 | long | 162 | 946 | 198 | 0,21 | 2 | +335,52 | +1,33 | take_profit |

Las 13 incluyen las 9 tardías-tight y 4 tardías-wide. Las 4 wide suman **+159,36**; su mejor operación (2025-10-29, short, +472,52) es también la de stop 249, por encima del tope original de 200. La celda de 9 no depende de ese trade.

## Anexo B. Las 9 tardías-tight (`next_open`)

| Sesión | W | Dir. | Delay | Stop | Stop/OR | Qty | Neto next | R next | Salida |
|---|---|---|---|---|---|---|---|---|---|
| 2025-02-13 | W1 | long | 170 | 62 | 0,13 | 8 | +194,08 | +0,38 | take_profit |
| 2025-05-28 | W2 | short | 157 | 85 | 0,18 | 5 | +398,80 | +1,76 | take_profit |
| 2025-06-18 | W2 | long | 189 | 76 | 0,19 | 6 | -274,44 | -1,02 | stop_loss |
| 2025-08-26 | W3 | long | 205 | 49 | 0,13 | 8 | +250,08 | +0,79 | take_profit |
| 2025-12-31 | W4 | short | 169 | 110 | 0,20 | 4 | +419,04 | +1,84 | take_profit |
| 2026-02-27 | W5 | long | 187 | 90 | 0,14 | 5 | +278,80 | +0,74 | take_profit |
| 2026-04-16 | W6 | long | 188 | 112 | 0,16 | 4 | +399,04 | +1,50 | take_profit |
| 2026-04-17 | W6 | long | 160 | 136 | 0,18 | 3 | +318,78 | +1,11 | take_profit |
| 2026-05-14 | W6 | long | 162 | 198 | 0,21 | 2 | +335,52 | +1,33 | take_profit |

La única pérdida es 2025-06-18 (long, −274,44). Las 8 ganadoras son take-profit; no hay una sola operación que explique el resultado. Aun así, n=9 y selección post hoc.

## Anexo C. Fuentes y hashes

| Fuente | SHA-256 |
|---|---|
| `reports/autoloop/improvement_proposals_20261126.json` | `2e2d5424c3411067ad3db2f376fa59401944f45ac2bbc7d66e03780d62aea75f` |
| `reports/autoloop/improvement_proposals_20261126_1x.json` | `07dde1bef1975899c68c2a4bd6a975e9454e7496477d8fae357edfa71e06e247` |
| `logs/current_vs_original_20261126.json` | `0b5c96beef78ac09b894adba0dea4cc12ed1d118dc6cd18b02ad4543c5c4b852` |
| `reports/autoloop/analyze_coverage_signals_20261128.py` | `abe960d111d8fbfdd5056b67af6f12ec084efb9b015a7ebb02b414e2fe6e8e0a` |

Los hashes del informe, del JSON y del script se publican en los sidecars `.sha256`. La verificación de los cuatro archivos protegidos se hace dentro del script (solo lectura) y debe dar `true`; si alguno cambia, el script falla antes de escribir.

**Conclusión final:** la cobertura extra de la viva no es un patrón único ni una mejora general. Es un efecto de composición: 13 retests tardíos imposibles con la validez original, con una subcelda de 9 (tardío + stop ajustado) que parece la firma más repetible. Esa subcelda es una hipótesis post hoc de 9 operaciones; no se adopta, no se aplica al 8765 y no se declara ganadora.
