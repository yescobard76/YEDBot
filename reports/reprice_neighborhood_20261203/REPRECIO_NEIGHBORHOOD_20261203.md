# Reprecio ejecutable de la vecindad 0,28–0,34 — 2026-12-03

**Pregunta:** ¿0,33 es un pico aislado o una meseta?  
**Respuesta corta:** **no es un pico aislado.** Es el **máximo local de una
meseta 0,31–0,33**: 0,31 y 0,32 quedan a −6,3 % y −6,6 % de 0,33, y 0,34 cae
−14,9 %. La diferencia 0,33−0,31/0,32 (275,64 / 288,82 USD) no es
estadísticamente distinguible con esta muestra. 0,33 conserva la mejor
calidad de fills —**4.287,92 at-fill-only** y solo **118,26** de fills
posteriores—, lo que sí lo separa de 0,31/0,32/0,34. 0,34 ya no es la
alternativa robusta que sugería el all-record: su ventaja ex-W4 es +14,74 y su
OOS +34,02, pero cuesta 657,82 de neto y 0,0735 de PF.

**Alcance:** 362 sesiones W1–W6, `next_open`, coste 1×, capital 25.000 USD por
ventana, ledger ejecutable `next_open − never_fillable_before_exit`, H1 no
usado. **No se tocó la config, la DB ni el 8765.**

---

## 1. Método y calibración

Se reutiliza exactamente el haircut de
`reprice_retr33_34_20261202.py`, importado como módulo para no reimplementar
el clasificador:

- nivel de fill: `meta.signal_entry`;
- largo llena si `low <= level`; corto si `high >= level`;
- se comprueba `entry_ts` y, si no, `entry_ts+60 .. exit_ts+60`;
- `never_fillable_before_exit` se elimina; el resto conserva el P&L
  `next_open` del motor, sin re-simular el fill.

Calibración contra los artefactos congelados:

| Brazo | `next_open` | No-fill | Ejecutable |
|---|---:|---:|---:|
| manual (`lock`) | 1.481,62 | 9 / +2.287,86 | **−806,24** |
| `retr30` | 4.291,10 | 4 / +1.090,14 | **3.200,96** |

Coincide al céntimo con las anclas publicadas. Los siete `next_open` también
coinciden con la vecindad congelada: 3.521,18 / 4.185,24 / 4.291,10 / 5.910,48
/ 6.168,82 / 6.429,92 / 6.268,62.

---

## 2. Tabla principal

Todos los valores son **ejecutables 1×** salvo la columna `next_open`. `W4` y
`Ex-W4` son netos ejecutables. `At-fill / later` muestra el neto y las ops de
cada grupo. `Δ 0,30` y `p` son el bootstrap pareado por sesiones (bloques de
20, 10.000 remuestreos, semilla 20250102); el p es bilateral y **nominal, sin
corregir por los siete umbrales**.

| Umbral | `next_open` | No-fill (n / P&L) | **Ejecutable** | Ops | PF | DD | OOS | W4 | Ex-W4 | W4 % | At-fill / later | All-in | Δ 0,30 | p |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0,28 | 3.521,18 | 5 / 991,60 | 2.529,58 | 63 | 1,4321 | 1.979,36 | −120,32 | 3.609,52 | −1.079,94 | 142,69 % | 1.239,32 (39) / 1.290,26 (24) | 2.273,08 | −671,38 | 0,4228 |
| 0,29 | 4.185,24 | 4 / 876,12 | 3.309,12 | 63 | 1,5609 | 2.060,18 | 779,72 | 3.652,02 | −342,90 | 110,36 % | 1.243,34 (39) / 2.065,78 (24) | 3.051,62 | +108,16 | 0,8198 |
| 0,30 | 4.291,10 | 4 / 1.090,14 | 3.200,96 | 64 | 1,4978 | 1.913,68 | 610,04 | 3.585,78 | −384,82 | 112,02 % | 776,44 (41) / 2.424,52 (23) | 3.047,96 | 0,00 | 1,0000 |
| **0,31** | 5.910,48 | 6 / 1.779,94 | **4.130,54** | 65 | 1,6228 | **1.661,20** | 484,30 | 3.685,28 | 445,26 | 89,22 % | 2.081,36 (47) / 2.049,18 (18) | 3.829,54 | +929,58 | 0,1536 |
| **0,32** | 6.168,82 | 7 / 2.051,46 | **4.117,36** | 67 | 1,6011 | 1.721,44 | 77,80 | 3.745,28 | 372,08 | 90,96 % | 3.041,38 (49) / 1.075,98 (18) | 3.749,36 | +916,40 | 0,3500 |
| **0,33** | 6.429,92 | 7 / 2.023,74 | **4.406,18** | 65 | **1,6575** | 1.724,38 | 509,28 | **3.783,32** | 622,86 | 85,86 % | **4.287,92 (54) / 118,26 (11)** | **3.908,68** | **+1.205,22** | 0,2754 |
| 0,34 | 6.268,62 | 8 / 2.520,26 | 3.748,36 | 65 | 1,5840 | 1.809,62 | 543,30 | 3.110,76 | **637,60** | **82,99 %** | 1.857,50 (49) / 1.890,86 (16) | 3.201,36 | +547,40 | 0,7086 |

Lectura rápida:

- **0,33 es el máximo puntual** en neto ejecutable (4.406,18), PF (1,6575),
  W4 (3.783,32) y all-in (3.908,68).
- **0,31 es el mejor en DD** (1.661,20), con un neto solo 275,64 por debajo y
  un PF 1,6228.
- **0,32 está prácticamente empatado con 0,31** en neto (4.117,36), pero su
  OOS es 77,80 y su at-fill-only es 3.041,38: mucho más dependiente de fills
  posteriores.
- **0,34 cede 657,82** frente a 0,33, pero tiene el mejor ex-W4 (637,60) y el
  mejor W4 % (82,99 %). Su ventaja ex-W4 sobre 0,33 es solo +14,74; su OOS
  +34,02; el coste en neto es 657,82.
- **0,28–0,30 tienen ex-W4 negativo**; la meseta con ex-W4 positivo empieza en
  0,31 y llega hasta 0,34.

---

## 3. ¿Pico aislado o meseta?

La curva ejecutable es:

```text
0,28   2.529,58
0,29   3.309,12   +779,54
0,30   3.200,96   −108,16
0,31   4.130,54   +929,58   ← escalón
0,32   4.117,36   −13,18    ← meseta
0,33   4.406,18   +288,82   ← máximo local
0,34   3.748,36   −657,82   ← caída
```

**No es un pico aislado.** La forma es:

1. **Escalón 0,30 → 0,31:** +929,58, el mayor de la vecindad. 0,31 es el
   primer umbral con ex-W4 positivo.
2. **Meseta 0,31–0,32:** 4.130,54 y 4.117,36, separados por solo 13,18
   (−0,3 %). Ambos superan a 0,30 por más de 900.
3. **Máximo local 0,33:** +288,82 sobre 0,32 y +275,64 sobre 0,31. Es un
   premium real, pero modesto: 0,33 está +6,8 % sobre la media de 0,31/0,32
   (+282,23) y +4,5 % sobre la media de 0,31–0,33 (+188,15).
4. **Caída 0,34:** −657,82 (−14,9 %) frente a 0,33; 0,34 es un escalón
   inferior, no una continuación de la meseta.

En otras palabras: **0,33 es el máximo de una meseta ancha 0,31–0,33, con
0,34 como hombro inferior.** La diferencia 0,33−0,31/0,32 es de 275–289 USD,
muy pequeña frente al ancho de los IC95 % frente a 0,30:

| Comparación | Δ neto | IC95 % | p bilateral |
|---|---:|---|---:|
| 0,31 − 0,30 | +929,58 | [−260,95; +2.463,49] | 0,1536 |
| 0,32 − 0,30 | +916,40 | [−877,68; +2.875,75] | 0,3500 |
| 0,33 − 0,30 | +1.205,22 | [−747,03; +3.619,55] | 0,2754 |
| 0,34 − 0,30 | +547,40 | [−1.896,06; +3.269,52] | 0,7086 |

Ninguno es significativo; 0,31 tiene el p nominal más bajo (0,1536), no 0,33.
Los IC se solapan casi por completo. **No se puede afirmar que 0,33 sea el
óptimo exacto ni que 0,31/0,32 sean distintos de 0,33.** Lo que sí se puede
afirmar es que 0,31–0,33 forman una zona alta y que 0,34 está por debajo.

### Descomposición W4 / ex-W4

| Comparación | Δ total | Δ W4 | Δ ex-W4 |
|---|---:|---:|---:|
| 0,33 − 0,30 | +1.205,22 | +197,54 | **+1.007,68** |
| 0,33 − 0,31 | +275,64 | +98,04 | **+177,60** |
| 0,33 − 0,32 | +288,82 | +38,04 | **+250,78** |
| 0,33 − 0,34 | +657,82 | **+672,56** | **−14,74** |

La ventaja de 0,33 sobre 0,30, 0,31 y 0,32 es mayoritariamente **ex-W4**. La
ventaja de 0,33 sobre 0,34 es **toda W4**: fuera de W4, 0,34 es 14,74 mejor.
Eso confirma que 0,33 no es solo un artefacto de W4 frente a la meseta, pero
sí lo es frente a 0,34.

---

## 4. Calidad de fills: dónde 0,33 sí se separa

El neto ejecutable no cuenta toda la historia. Al separar los fills:

| Umbral | At-fill-only | Fills posteriores | % del net en at-fill |
|---|---:|---:|---:|
| 0,28 | 1.239,32 (39) | 1.290,26 (24) | 49,0 % |
| 0,29 | 1.243,34 (39) | 2.065,78 (24) | 37,6 % |
| 0,30 | 776,44 (41) | 2.424,52 (23) | 24,3 % |
| **0,31** | 2.081,36 (47) | 2.049,18 (18) | 50,4 % |
| **0,32** | 3.041,38 (49) | 1.075,98 (18) | 73,9 % |
| **0,33** | **4.287,92 (54)** | **118,26 (11)** | **97,3 %** |
| 0,34 | 1.857,50 (49) | 1.890,86 (16) | 49,6 % |

**0,33 es el único que conserva casi todo su neto con fills en la vela de
entrada.** Su at-fill-only es 4.287,92, un 97,3 % del ejecutable; solo 118,26
dependen de fills posteriores. 0,31 y 0,34 dependen de ~2.000 de fills
posteriores; 0,32 de 1.075,98. Si el forward o la ejecución real son más
exigentes que el clasificador, **0,33 tiene el mayor margen**.

Esto es lo que separa a 0,33 de la meseta: no el neto total (275–289 más),
sino la **calidad** de ese neto. 0,31 tiene mejor DD y casi empata all-in, pero
su at-fill-only es 2.081,36 y necesita 2.049,18 de fills posteriores. 0,32
tiene un at-fill-only alto (3.041,38), pero su OOS es 77,80 y su PF es 1,6011.
0,34 es el más dependiente de fills posteriores (1.890,86) y el que más pierde
en el haircut (2.520,26).

---

## 5. Riesgo, coste y OOS

- **DD:** 0,31 1.661,20 < 0,32 1.721,44 < 0,33 1.724,38 < 0,34 1.809,62 <
  0,30 1.913,68 < 0,28 1.979,36 < 0,29 2.060,18. Solo 0,29 supera 2.000.
  0,33 está 63,18 por encima de 0,31, pero sigue por debajo de 2.000.
- **All-in:** 0,33 3.908,68 > 0,31 3.829,54 > 0,32 3.749,36 > 0,34 3.201,36.
  0,33 conserva 88,7 % de su ejecutable; 0,31, 92,7 %; 0,32, 91,1 %; 0,34,
  85,4 %. Bajo estrés, **0,31 casi empata con 0,33** (79,14 de diferencia):
  la meseta también aparece aquí.
- **OOS W5+W6:** 0,29 779,72 > 0,30 610,04 > 0,34 543,30 > 0,33 509,28 >
  0,31 484,30 > 0,32 77,80 > 0,28 −120,32. 0,33 no es el mejor OOS; 0,29 y
  0,34 lo superan. W5+W6 ya se usó para seleccionar, así que **no es un
  holdout limpio** y no se usa para confirmar.
- **W4:** todos los umbrales tienen W4 > 70 % del neto (el mejor es 0,34,
  82,99 %; 0,33, 85,86 %; 0,31, 89,22 %; 0,32, 90,96 %). El gate del 70 %
  falla in-sample en toda la vecindad. La meseta no elimina la dependencia de
  W4; solo 0,31–0,34 tienen ex-W4 positivo.

---

## 6. Veredicto

1. **0,33 no es un pico aislado.** Es el máximo local de una meseta 0,31–0,33;
   0,31/0,32 están a −6,3 %/−6,6 % y 0,34 a −14,9 %.
2. **La posición exacta no está identificada.** La diferencia 0,33−0,31/0,32
   no es significativa y los IC se solapan. No hay evidencia para decir que
   0,33 sea mejor que 0,31/0,32; sí para decir que 0,31–0,33 están por encima
   de 0,30 y de 0,34 en neto ejecutable.
3. **0,33 sigue siendo la mejor candidata a rentabilidad** por neto, PF, W4 y
   all-in, y sobre todo por calidad de fills: 97,3 % de su net en at-fill-only
   y solo 118,26 de fills posteriores.
4. **0,31 es la alternativa más cercana por riesgo:** mejor DD, PF 1,6228 y
   all-in casi empatado; pero su at-fill-only es 2.081,36 y depende de 2.049,18
   de fills posteriores. Si se prioriza DD, 0,31 es defendible; si se prioriza
   rentabilidad y robustez de fills, 0,33.
5. **0,34 ya no es la alternativa robusta.** Su ex-W4 (+14,74) y OOS (+34,02)
   sobre 0,33 son marginales; su neto es 657,82 menor, su PF 0,0735 menor y su
   DD 85,24 mayor. La lectura anterior de “0,34 robusta” no sobrevive al
   haircut ejecutable.
6. **No se cambia nada:** 0,33 no se adopta, no se toca el 8765 y no se
   promociona. La meseta refuerza que el forward debe fijar el umbral antes de
   mirar datos; no autoriza a elegir 0,31/0,32/0,33 después de ver esta tabla.

---

## 7. Caveats

- **1× solamente.** Esta corrida mide el haircut de fills a coste 1×. El 2×
  ejecutable no se ha medido; el 2× all-record de la vecindad no es
  comparable. El all-in es un escenario de estrés, no una cota inferior.
- **Ledger de disponibilidad, no de cola.** Si el nivel se tocó, se asume el
  `next_open` del motor; no se modelan parciales, prioridad, cola ni impacto.
- **Fills posteriores.** El ledger principal los conserva; la sensibilidad
  at-fill-only los elimina. Los dos extremos acotan la lectura.
- **In-sample.** W1–W6 se usó para seleccionar; W5+W6 no es holdout limpio.
  Los p son nominales y no corrigen los siete umbrales; no hay test formal de
  igualdad 0,31/0,32/0,33.
- **W4.** Sigue concentrando el neto; el ex-W4 positivo de 0,31–0,34 es una
  mejora, pero no elimina el riesgo de régimen.
- **Serie ajustada.** La clasificación usa la serie continua ajustada por
  roll; un toque cerca del nivel puede depender del ajuste. Es la misma serie
  del audit de `retr30`, así que la comparación es consistente.
- **No causal.** El contraste es de una sola palanca (`or_retracement_pct`),
  pero el ledger sigue siendo un contraste de fills, no una cuenta real.

---

## 8. Reproducibilidad y controles

- Runner: `reports/reprice_neighborhood_20261203/reprice_neighborhood_20261203.py`
- Comando: `PYTHONDONTWRITEBYTECODE=1 python reports/reprice_neighborhood_20261203/reprice_neighborhood_20261203.py`
- Calibración rápida: añadir `--calibrate-only`.
- Salida: `reprice_neighborhood_20261203.json`; log: `reprice_neighborhood_20261203.log`.
- Duración: **810,9 s** (7 variantes × 6 ventanas, 6 workers).
- Calibración: `lock` −806,24; `retr30` 3.200,96; los siete `next_open` coinciden con la vecindad congelada.
- Runner SHA-256: `5b0609c88ff5363c37899ab8ccf18905d0c6626395cad89e1c87881a071a2354`
- JSON SHA-256: `04b56026774c8d6a1a3162d9d6c238b7b515df386a9ebdb34f8a32779dad10db`
- Config viva antes/después: `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` (sin cambios).
- Listener 8765: `127.0.0.1:8765`, PID 16016, sin cambios.
- `constraints` del JSON: `read_only=true`, `config_written=false`, `db_opened=false`, `process_touched=false`, `holdout_accessed=false`, `orders_sent=false`.

No se abrió la DB, no se enviaron órdenes, no se reinició el 8765 y no se usó H1.

---

**Veredicto final:** **meseta 0,31–0,33 con máximo local en 0,33**, no pico
aislado. 0,33 es la mejor candidata a rentabilidad y la más robusta a fills;
0,31 es la alternativa de menor DD; 0,34 pierde su ventaja de robustez al
pasar por el haircut. Nada de esto se adopta ni se aplica al 8765.
