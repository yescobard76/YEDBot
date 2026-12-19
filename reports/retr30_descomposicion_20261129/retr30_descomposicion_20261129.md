# Descomposición de `retr30`: comunes, extra, precio, selección, LOWO, drop-best-3 y no-fills

**Run:** `RETR30-DESCOMPOSICION-20261129` · **Schema:** `retr30-descomposicion-20261129-v1`  
**Fecha:** 2026-11-29 · **Muestra:** 90 sesiones con señal (2025-01-14 → 2026-06-17); universo de fase 0: 368 sesiones; sin H1.  
**Naturaleza:** solo lectura sobre el ledger y la auditoría de fase 0. No se consultó el 8765 ni su DB, no se leyó `data/bars.csv` ni H1, no se escribió config ni artefactos de fase 0. Sin commit.

## 0. Veredicto

**No como validación de una mejora de precio; sí como confirmación de una hipótesis de selección/fill, y en ese caso 2.629 es un presupuesto conservador, no una garantía.**

- **Delta ejecutable 1×:** 10,286 R y 1.604,26 USD 1c. **Delta publicado:** 6,198 R y 1.090,96 USD 1c. El caso más conservador de no-fills es 2,606 R y 746,42 USD 1c; sigue positivo.
- **No es precio:** en las 47 señales comunes R pierde **-1,982 R** y **-38,50 USD 1c** frente a L. La entrada es 25,43 ticks peor y la salida 23,79 ticks mejor, pero el neto de precio es negativo. El mecanismo de 'mejor entrada' no se sostiene bajo `next_open`.
- **Es selección/fill:** el edge se compone de **5,444 R** por 7 no-fills de L que R rescata y **6,824 R** por 10 señales R-only menos 16 L-only. Las 3 mejores R-only explican 5,183 R (65,8 % de las R-only) y W4 concentra 3,582 R (45,5 % de las R-only).
- **Robustez de signo:** LOWO positivo en las 6 ventanas (delta 5,288 a 13,472 R); drop-best-3 positivo en las dos definiciones (todas: +4,040 asimétrico / +10,222 simétrico; R-only: +5,103 R); los cuatro escenarios de no-fills son positivos. La magnitud, no el signo, es lo frágil.
- **2.629 sesiones:** el N80 previo se reproduce exacto (**2.628,44 → 2.629**) con Δ 2.809,48, SE 1.890,51 y 362 sesiones. En fase 0 el N80 corregido es **1743 sesiones** (1 contrato) y **1164** (dinámico), sobre 368 sesiones. 2.629 es suficiente para el efecto observado, pero no valida el mecanismo: solo dice que el tamaño muestral alcanza para detectar el agregado.
- **No deployment-ready.** El forward solo se justifica como confirmación de selección/fill y con las condiciones de la sección 8; no como una mejora de precio ni como promoción a real.

## 1. Método y normalización

- **Base L:** manual viva 8/300/210/24, TP2, `or_retracement`/`touch`, `next_open`. **R:** el mismo bot con `or_retracement_pct` 0,382 → 0,30; sin otros cambios.
- **R neto** = `(net_pnl / qty) / (|fill − stop| × 2,00)`; incluye fees. **DD-R** = máximo drawdown de la curva de R neto por `exit_ts`. **USD 1c** = `net_pnl / qty`; no usa la qty histórica.
- **Primario:** set ejecutable `next_open` (sin los IDs no-fill auditados), 1 contrato, 1×. **Sensibilidad:** publicado, 2× y USD dinámico. El sizing no entra en esta descomposición.
- **Precio:** en las señales comunes, `net1_R − net1_L = entrada + salida + fees`, con `entrada = −2·dir·(fill_R − fill_L)`, `salida = 2·dir·(exit_R − exit_L)`, `fees = −(fees1_R − fees1_L)`. **Selección:** rescate de no-fills L + (R-only − L-only).
- **No-fill:** el ledger `next_open` conserva una fila contrafactual para los IDs no-fill; el set ejecutable los elimina. El P&L no-fill es contrafactual, no realizado.

## 2. Base ejecutable y publicado

| Coste | Brazo | Ops | R | R/op | PF | DD-R | RDD_R | USD 1c | DD USD 1c |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1x | L ejecutable | 63 | 2,211 | 0,0351 | 1,058 | 9,462 | 0,234 | 130,88 | 851,68 |
| 1x | R ejecutable | 64 | 12,497 | 0,1953 | 1,411 | 9,274 | 1,348 | 1.735,14 | 827,10 |
| 1x | L publicado | 72 | 9,891 | 0,1374 | 1,262 | 8,294 | 1,193 | 988,72 | 694,12 |
| 1x | R publicado | 68 | 16,089 | 0,2366 | 1,529 | 8,268 | 1,946 | 2.079,68 | 745,58 |
| 2x | L ejecutable | 63 | 0,469 | 0,0074 | 1,012 | 10,117 | 0,046 | -5,24 | 921,36 |
| 2x | R ejecutable | 64 | 11,025 | 0,1723 | 1,355 | 9,559 | 1,153 | 1.599,78 | 858,70 |
| 2x | L publicado | 72 | 7,893 | 0,1096 | 1,204 | 8,627 | 0,915 | 832,44 | 722,74 |
| 2x | R publicado | 68 | 14,501 | 0,2132 | 1,467 | 8,547 | 1,697 | 1.935,86 | 781,16 |

**Lectura:** L ejecutable 2,211 R y 130,88 USD 1c; R 12,497 R y 1.735,14 USD 1c (1×). El delta ejecutable es 10,286 R / 1.604,26 USD 1c; el publicado 6,198 R / 1.090,96 USD 1c. La diferencia entre ambos es la dependencia de no-fills: L pierde 7,680 R (77,65 % de su R publicado) y R 3,592 R (22,33 %).

**Cuidado con el 'común publicado':** son 56 señales, no las 47 comunes ejecutables. Incluye 7 rescates de no-fill L y 2 no-fills de ambos; su delta es -2,065 R y 186,50 USD 1c, contrafactual. El precio puro se mide solo en las 47 comunes ejecutables y es negativo.

## 3. Comunes y extra: quién aporta el edge

| Bucket | Ops | R | USD 1c | PF | Win rate |
|---|---:|---:|---:|---:|---:|
| Comunes ejecutables (precio) | 47 | -1,982 | -38,50 | — | — |
| Rescate no-fill L (R llena) | 7 | 5,444 | 819,82 | — | — |
| R-only (L ausente) | 10 | 7,877 | 825,60 | 6,456 | 70,00 % |
| L-only (R ausente) | 16 | 1,052 | 2,66 | 1,120 | 43,75 % |

**Identidad de la descomposición (1×):**

`-1,982` (precio) + `5,444` (rescate) + `6,824` (R-only − L-only) = `10,286` R. En USD 1c: `-38,50` + `819,82` + `822,94` = `1.604,26`.

### 3.1 Precio en las 47 comunes

| Componente | USD 1c | Lectura |
|---|---:|---|
| Entrada | -597,50 | R entra 25,43 ticks peor de media (mediana 7,00) |
| Salida | 559,00 | R sale 23,79 ticks mejor de media |
| Fees | 0,00 | sin diferencia material a 1 contrato |
| **Total precio** | **-38,50** | **negativo; el precio no explica el edge** |

- R mejora en 8 comunes, empeora en 22 y queda plano en 17 (de 47). El riesgo medio por contrato es 86,69 en L y 99,95 en R; por eso el gap en R (−1,982) es mayor que el gap en USD (−38,50).
- La señal de 30 % no mejora la entrada ejecutable: el `next_open` de R queda peor que el de L. La mejora de salida casi compensa, pero no alcanza. **El edge no es de precio.**

### 3.2 Señales extra: 10 R-only y 16 L-only

| Señal R-only | Ventana | Qty | Net1 | R |
|---|---|---:|---:|---:|
| `2025-10-07-short-1759846500` | W4 | 2 | 229,26 | 2,316 |
| `2026-03-20-short-1774015200` | W5 | 2 | 217,76 | 1,647 |
| `2025-10-09-short-1760020200` | W4 | 2 | 167,26 | 1,221 |

Las 10 R-only suman 7,877 R / 825,60 USD 1c, PF 6,46 y 70,0 % de acierto; las 16 L-only suman 1,052 R / 2,66 USD 1c, PF 1,12 y 43,8 %. La diferencia neta es +6,825 R / +822,94 USD 1c. Pero 3 R-only explican 5,183 R (65,8 %) y las 4 de W4 explican 3,582 R (45,5 %); W2 y W6 no tienen R-only. La selección es real in-sample, pero pequeña y concentrada.

## 4. Por ventana

| Ventana | Comunes | Rescate | R-only | L-only | Precio R | Rescate R | Extra R | Delta R | Delta USD 1c |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| W1 | 15 | 0 | 3 | 2 | -0,509 | 0,000 | 0,872 | 0,363 | 355,26 |
| W2 | 5 | 1 | 0 | 2 | -1,664 | 0,862 | 1,638 | 0,835 | 258,24 |
| W3 | 12 | 2 | 2 | 4 | -0,217 | 0,936 | -3,905 | -3,186 | -399,50 |
| W4 | 7 | 1 | 4 | 2 | -0,381 | 1,797 | 3,582 | 4,998 | 568,78 |
| W5 | 4 | 0 | 1 | 1 | 0,883 | 0,000 | 2,689 | 3,572 | 305,50 |
| W6 | 4 | 3 | 0 | 5 | -0,093 | 1,849 | 1,948 | 3,705 | 515,98 |

**Lectura:** W3 es la única ventana negativa (−3,186 R): el rescate (+0,936) y el precio (−0,217) no compensan las dos R-only perdedoras (−3,905 R neto de las L-only). W4 (+4,998 R) y W6 (+3,705 R) concentran el positivo. El signo agregado no es uniforme por ventana, pero LOWO no lo revierte.

## 5. Leave-one-window-out

| Excluida | Ops L/R | Delta R | Delta USD 1c | Precio R | Rescate R | Extra R | RDD_R R |
|---|---:|---:|---:|---:|---:|---:|---:|
| W1 | 46/46 | 9,923 | 1.249,00 | -1,473 | 5,444 | 5,952 | 0,925 |
| W2 | 56/58 | 9,451 | 1.346,02 | -0,318 | 4,582 | 5,187 | 1,373 |
| W3 | 47/48 | 13,472 | 2.003,76 | -1,765 | 4,508 | 10,729 | 4,132 |
| W4 | 54/52 | 5,288 | 1.035,48 | -1,601 | 3,647 | 3,242 | -0,359 |
| W5 | 58/59 | 6,714 | 1.298,76 | -2,865 | 5,444 | 4,135 | 1,332 |
| W6 | 54/57 | 6,581 | 1.088,28 | -1,889 | 3,595 | 4,876 | 1,370 |

El delta es positivo en las 6 exclusiones: mínimo **+5,288 R / +1.035,48 USD 1c** al quitar W4; máximo **+13,472 R / +2.003,76 USD** al quitar W3. El precio R es negativo en las 6 exclusiones (el menos negativo al quitar W2: −0,318 R; su USD es +82,00 porque el denominador de riesgo cambia); el rescate y el extra sostienen el signo. Quitar W4 no colapsa el edge, pero deja el 51,4 % del delta (5,288/10,286).

## 6. Drop-best-3

| Definición | Top-3 R | Top-3 USD 1c | % del R total | R sin top-3 | Delta asimétrico | Delta simétrico | RDD_R sin top-3 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Top-3 de R (todas) | 6,246 | 711,78 | 49,98 % | 6,251 | 4,040 | 10,222 | 0,623 |
| Top-3 R-only (extra) | 5,183 | 614,28 | 41,48 % | 7,313 | 5,103 | 5,103 | 0,789 |

**Top-3 de R (todas):** `2025-10-03-short`, `2025-07-07-short`, `2025-10-29-short`; son comunes, no R-only. Quitarlas solo de R deja delta +4,040 R; quitarlas de ambos deja +10,222 R, porque L también dependía de ellas (L sin top-3: −3,971 R). **Top-3 R-only:** `2025-10-07-short` (2,316 R), `2026-03-20-short` (1,647 R), `2025-10-09-short` (1,221 R); son el 65,8 % del R-only. Al quitarlas, el delta baja a **+5,103 R** y el componente extra queda en +1,641 R; el rescate (+5,444 R) pasa a ser la mayor parte. El signo sobrevive, pero la selección extra ya no es suficiente por sí sola.

## 7. Sensibilidad a no-fills

| Escenario | L R | R R | Delta R | Delta USD 1c |
|---|---:|---:|---:|---:|
| Ejecutable / ejecutable (primario) | 2,211 | 12,497 | 10,286 | 1.604,26 |
| Publicado / publicado | 9,891 | 16,089 | 6,198 | 1.090,96 |
| R publicado / L ejecutable | 2,211 | 16,089 | 13,878 | 1.948,80 |
| R ejecutable / L publicado (conservador) | 9,891 | 12,497 | 2,606 | 746,42 |

Rango del delta: **2,606 a 13,878 R**; **746,42 a 1.948,80 USD 1c**. El peor caso (R ejecutable vs L publicado) es 2,606 R / 746,42; sigue positivo, pero es el 25,3 % del delta ejecutable. La dependencia es asimétrica: L debe 7,680 R a 9 no-fills (77,65 % de su R publicado); R debe 3,592 R a 4 (22,33 %). El edge ejecutable se infla al excluir los no-fills de L; el publicado es la lectura conservadora.

### 7.1 Coste 2×

| Métrica | 1× | 2× |
|---|---:|---:|
| Delta ejecutable R | 10,286 | 10,556 |
| Delta ejecutable USD 1c | 1.604,26 | 1.605,02 |
| Precio común R | -1,982 | -1,716 |
| Rescate R | 5,444 | 5,315 |
| Extra R | 6,824 | 6,957 |
| Peor no-fill R | 2,606 | 3,132 |

A 2× el delta ejecutable sube levemente (10,556 R / 1.605,02 USD 1c) porque L pierde más que R; el precio común sigue negativo (−1,716 R / −36,50 USD) y el rescate/extra siguen siendo la fuente. La conclusión no cambia con costes duplicados.

## 8. N80 y las 2.629 sesiones

- **N80 previo publicado:** delta 2.809,48; SE bootstrap 1.890,51; 362 sesiones; α 0,0015625; z_α 3,1628; z_potencia 0,8416. N exacto **2.628,44 → 2.629 sesiones** (~494 ops). Es el 2.629 que se quiere validar.

| Métrica fase 0 | Sesiones | Delta total | Media/sesión | SD/sesión | N80 corregido | N80 nominal | MDE80 @2.629 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 contrato · 1x | 368 | 1.604,26 | 4,36 | 45,44 | 1.743 | 853 | 3,55 |
| dinámico · 1x | 368 | 4.007,20 | 10,89 | 92,76 | 1.164 | 570 | 7,24 |
| 1 contrato · 2x | 368 | 1.605,02 | 4,36 | 45,23 | 1.725 | 845 | 3,53 |
| dinámico · 2x | 368 | 4.083,90 | 11,10 | 92,46 | 1.114 | 545 | 7,22 |

**Lectura:** el N80 de fase 0 es **1.743 sesiones** (1 contrato) y **1.164** (dinámico), ambos por debajo de 2.629. La media observada por sesión (4,36 USD 1c; 10,89 dinámico) supera el MDE80 a 2.629 (3,55; 7,24), así que 2.629 tiene más de 80 % de potencia para el efecto observado. **2.629 no es insuficiente según la potencia in-sample; es conservador frente al N80 de fase 0, pero esa potencia no corrige la selección de 32 variantes ni valida el mecanismo.** El N80 es un cálculo sobre el agregado, no una prueba de que el mecanismo sea precio: el agregado mezcla precio negativo, rescate de no-fills y 3 R-only grandes.

### 8.1 ¿Merece 2.629 sesiones?

**No como validación de una mejora de precio; sí como confirmación de una hipótesis de selección/fill, y en ese caso 2.629 es un presupuesto conservador, no una garantía.**

- **Como mejora de precio: no.** El componente de precio es negativo y el mecanismo de entrada no se sostiene. Un forward de 2.629 sesiones para demostrar precio sería un gasto mal dirigido.
- **Como confirmación de selección/fill: sí, con condiciones.** El signo sobrevive LOWO, drop-best-3 y los cuatro escenarios de no-fills; 2.629 es un presupuesto conservador. Pero el edge es 3 R-only + 7 rescates, no una regla amplia; el forward debe medir esos componentes por separado.
- **Como promoción: no.** El p familiar previo es 0,6428 (32 variantes), el OOS es ≈0 (−0,066 R) y el componente de precio es negativo. El forward puede confirmar o matar la selección, no convertirla en deployment-ready.
- **Coste temporal:** 2.629 sesiones ≈ 10,6 años a 247,3 sesiones/año; a la tasa observada generaría ≈71 señales R-only y ≈50 rescates de no-fill. Es tiempo suficiente para confirmar o matar la selección, pero no para descubrir un edge de precio que el desglose ya ve negativo.

**Condiciones pre-registradas para el forward:**

- Pre-registrar R vs L como hipótesis de selección/fill; no afirmar que retr30 mejora el precio de entrada.
- Reportar por separado común/precio, rescate de no-fills L y señales R-only; el agregado solo no identifica el mecanismo.
- Usar next_open y 1x/2x; no mezclar limit_passive con el primario.
- Exigir que el componente precio+extra (sin top-3) sea > 0 y que el delta no-fill-ajustado sea > 0.
- No tocar el 8765 ni H1; el forward es una corrida aparte.

**Kill rules:**

- Matar si el delta ejecutable R−L es <= 0 en el forward.
- Matar si el componente precio es <= 0 y el componente extra (sin top-3) es <= 0.
- Matar si el escenario conservador Rexec/Lpub es <= 0.
- No promover a real aunque el forward sea positivo: sigue siendo una hipótesis, no deployment-ready.

## 9. Límites

- El ledger de fase 0 contiene 90 sesiones con señal de las 368 del universo; el N80 usa las 80 sesiones con señal L/R, cero en las 288 restantes y una aproximación normal, no un bootstrap.
- El P&L de las filas no-fill es contrafactual next_open, no realizado; la sensibilidad publicado/ejecutable es un rango, no una distribución.
- No se re-simulan fills/exits: se reescala el next_open persistido. limit_passive no es el primario.
- Las 10 señales R-only son L ausente en el ledger; no se puede distinguir desde aquí si L las filtró o si su límite no se tocó y no quedó fila.
- El edge es in-sample W1–W6; W5–W6 se reporta como OOS pero ya se usó en la selección de variantes. El p familiar previo es 0,6428 (32 variantes).
- No hay test de significación nuevo para el contraste R−L en esta corrida; el N80 es un cálculo de potencia, no un p-valor.

## 10. Verificación y reproducibilidad

- **Filas:** ledger 3000; 90 sesiones con señal de 368 del universo. **H1 excluido:** True.
- **Config intacta:** `1b981d247b6c…` (2026-11-25T18:37:37.678701-06:00), igual antes y después: True.
- **Identidades:** escala `net1×qty` error 0.0; precio 0.0; componentes 0.0; LOWO 0.0.
- **Robustez:** LOWO positivo True; drop-best-3 positivo True; no-fills positivos True.
- **Sin escrituras:** no se consultó el 8765 ni su DB, no se leyó `data/bars.csv` ni H1, no se modificó fase 0, no se ejecutó forward y no hay commit.

```bash
python reports/retr30_descomposicion_20261129/retr30_descomposicion_20261129.py
sha256sum -c reports/retr30_descomposicion_20261129/*.sha256
```

