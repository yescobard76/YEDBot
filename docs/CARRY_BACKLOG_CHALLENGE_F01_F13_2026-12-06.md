# Carry delta-neutral — crítica del backlog, F01 y F13

| Campo | Valor |
|---|---|
| **ID** | `CR-CARRY-DN-2026-12-06-01` |
| **Fecha** | 2026-12-06 |
| **Estado** | **MEDICIÓN COMPLETADA — RECOMENDACIÓN: ARCHIVAR** el carry 1× isolated a escala 50k |
| **Decisión que sirve** | `DR-CARRY-DN-2026-12-05-01` (NO-GO) y `FU-CARRY-DN-2026-12-05-01` (backlog) |
| **Sustituye** | El ranking de `FU-CARRY-DN-2026-12-05-01` como lectura vigente; el documento original no se modifica |
| **Naturaleza** | Medición derivada sobre cifras selladas + datos de opciones. **No** ejecuta OOS del carry, **no** toca el 8765, su config, DB, holdout, freezes ni el pre-registro firmado |
| **Pre-registros** | `CARRY-F01-HURDLE-20261206-01` y `CARRY-F13-CALLSPREAD-20261206-01`, ambos fijados y hasheados **antes** de calcular |
| **Evidencia nueva** | `RESULTS_F01_20261206.json`, `RESULTS_ALT_DELEVER_20261206.json`, `RESULTS_F13_CALL_SPREAD_20261206.json` |
| **Regla de lectura** | Un rediseño medido sobre la misma ventana solo puede **falsar**. Nada de aquí confirma fuera de muestra |

---

## 0. Resumen

1. **El backlog no ataca el fallo que dice atacar.** Solo **F02 y F03** tocan el mecanismo real. F13, rankeada segunda, no lo toca: compra dirección cuando el problema es dónde está el colateral.
2. **Falta la vía más simple y barata, y está medida aquí:** de-lever simétrico cuando la distancia a liquidación cae por debajo del 10 %. **Un evento, 88,68 USD de fees, cero liquidaciones, 92,3 % del neto económico conservado.** No estaba en la lista.
3. **F01 cierra la rama por aritmética.** Hurdle del 8 % fijado antes de mirar nada; techo del carry-only **4,17 %/año**; gap **3,83 pp**. Ningún escenario de coste lo salva: incluso con spread 0 pp el retorno es 4,17 %.
4. **F13 falla dos de sus cuatro gates.** Prima **8.750,00 USD = 142,3 % del funding neto** (límite 50 %) y distancia mínima **4,84 %** (límite 5 %). Delta **0,140**; el strike está **10,1×** más lejos que el umbral de liquidación y la protección máxima cubre el **12,1 %** de la pérdida. Su neto del 10,58 %/año solo existe porque BTC subió un 126 %: sin el payoff direccional, el carry con cobertura pierde **−1,77 %/año**.
5. **Sobra mucho:** 11 de 15 ítems no tocan el mecanismo (F10 ataca solo el denominador); **F06 ya está falsado por el sello** (drift máximo de delta 115,60 USD); F08/F09 son micro sobre un techo de 8,3 %; F11/F12 son deuda de un motor que se archiva.
6. **Veredicto:** archivar el 1× isolated a 50k. Conservar tres cosas: F03 como memo de capacidad de venue, la regla de de-lever como precondición operativa, y el carry como **factor** a escala institucional (≥ 10M, portfolio margin verificado).

---

## 1. La mecánica del fallo, en una línea

La posición es **larga 0,5409 BTC de spot y corta 0,5410 BTC de perp**. Al subir BTC, el corto crece en USD: la pérdida del perp llega a **31.513,32 USD** mientras la ganancia del spot es **31.507,43 USD**. Las dos patas se compensan, pero **no en la misma cuenta**: el wallet del perp tenía 24.962,50 y se agotó; la plusvalía del spot estaba en otra cuenta.

| Partida | USD |
|---|---:|
| Pérdida del perp al liquidar | −31.513,32 |
| Ganancia del spot en la misma fecha | +31.507,43 |
| Funding acumulado dentro del wallet | +6.224,83 |
| Wallet inicial del perp | 24.962,50 |
| **Wallet en la liquidación de marca** | **−325,99** |
| Equity total en ese momento (convención del sello: wallet a cero) | 56.469,93 |
| Equity económica con el déficit cargado | 56.143,94 |

**El portafolio estaba +13 % cuando el perp liquidó.** El DD de equity fue 55,4 USD (0,11 %). Eso no es un fallo de dirección, de señal ni de volatilidad: es un fallo de **ubicación de colateral**. La plusvalía que cubría la pérdida existía y no era admisible como margen.

De ahí salen las tres únicas familias de arreglo:

1. **Mover el colateral** (portfolio margin, F03) — cambia el denominador.
2. **Reducir la exposición cuando el margen aprieta** (de-lever) — no requiere capital ni prima.
3. **Comprar protección direccional** (call spread, F13) — paga por un riesgo que la pata spot ya cubre económicamente.

El backlog tiene la 1 y la 3. **No tiene la 2.**

---

## 2. Crítica del backlog como conjunto

### 2.1 Cobertura: ¿qué ítem toca el mecanismo?

| Ítem | ¿Toca el fallo de margen? | ¿Cambia la decisión? | Lectura |
|---|---|---|---|
| **F01** | No | **Sí** (cierra la rama) | Correcto y primero: fija el listón |
| **F02** | **Sí** | **Sí** | El único que ataca el fallo en su forma actual |
| **F03** | **Sí, estructural** | **Sí** | La única vía que cambia el multiplicador de capital |
| **F04** | Parcial | No | La distancia la fija el colateral, no el sizing |
| **F05** | No | No | Valida externamente un diseño topado |
| **F06** | No | No | **Falsado por el sello**: drift máximo 115,60 USD |
| **F07** | No | No | Multiplica el problema antes de resolverlo |
| **F08** | No | No | Micro de funding sobre un techo de 8,3 % |
| **F09** | No | No | Contabilidad, no decisión |
| **F10** | No (denominador) | Condicional | La única palanca del denominador; mal rankeada |
| **F11** | No | No | Credibilidad, no decisión |
| **F12** | No | No | Deuda de un motor que se archiva |
| **F13** | **No, y parece que sí** | No | Sobreposición larga en BTC, no cobertura |
| **F14** | Parcial | No | Quita el funding, no el margen |
| **F15** | No | No | Precondición de despliegue, no follow-up |

**Resultado: 2 ítems directos (F02, F03), 2 parciales (F04, F14), 1 de denominador (F10) y 10 que no tocan ni el mecanismo ni el denominador (F01, F05–F09, F11–F13, F15).** El ranking, en cambio, coloca F13 segunda y F11/F12 dentro de la misma lista que decisiones de capital.

### 2.2 Lo que sobra

- **F06 (rebalanceo de delta).** El sello ya mide el drift: `delta_drift_max_usd = 115,60`. Es el máximo de `|N·((S_t/S0) − (P_t/P0))|` en 3.241 marcas: **0,23 % del capital**. Rebalancear para capturar eso cuesta más en turnover de lo que vale. Se cierra con un número del propio sello, no con un experimento.
- **F08 y F09 (régimen y timing de funding).** 444 de 3.241 slots pagaron funding negativo. Evitar **todos** ellos ex-post habría añadido **520,19 USD** (nocional fijo) = **0,35 pp/año**: un filtro perfecto e imposible, y ni así toca los 3,83 pp. F08 es además la puerta clásica al overfit: 5.385 puntos y una regla con parámetros.
- **F05 y F07 (otra venue, multi-activo).** No pueden cambiar la aritmética del techo: el funding por nocional tendría que duplicarse. Compran información sobre un diseño que F01 ya cerró.
- **F11 y F12 (replicación y modularización).** Son deuda de infraestructura. Tenerlas en el mismo ranking que F02/F03 confunde "qué hago con el capital" con "qué hago con el código".
- **F13 como cobertura.** Medida aquí: prima 142,3 % del funding, delta 0,140, strike 10,1× más allá de la liquidación. Es una sobreposición larga, no una cobertura (sección 5).

### 2.3 Lo que falta

1. **De-lever simétrico por distancia de margen.** La única regla que salva la posición sin capital nuevo, sin prima y sin tocar la neutralidad. Medida en la sección 4: **sobrevive con 88,68 USD de fees**. No está en la lista.
2. **Un gate de dominancia contra el T-bill.** K1–K6 cierran ramas por margen o por funding, pero **ninguno dice "si el neto no supera el 4 % libre de riesgo, se archiva"**. Un programa puede pasar todos los gates y destruir valor. F01 lo cubre de facto; el backlog no lo tiene como criterio.
3. **La identidad del techo como primera línea de cada ficha.** `techo = funding/nocional × nocional/capital`. Sin esa línea, F04–F09 parecen mejoras cuando son decimales sobre una fracción.
4. **Escala.** 8,32 % sobre nocional no paga 50k. Falta la pregunta "¿a qué AUM funciona esto?" con fee tier, prime broker y mínimos. Es un caso de negocio, no un backtest.
5. **Carry simétrico.** 821 de 5.385 slots (15,2 %) tuvieron funding negativo; en la ventana ejecutada, 444 (13,7 %). Nadie mide **largo de perp / corto de spot** cuando el funding paga al revés. Es gratis sobre los datos sellados.
6. **Dispersión de basis entre venues.** La misma pata puede ejecutarse donde el funding es más alto y el spot más barato. Ningún ítem lo cubre; F05 solo replica en otra venue.
7. **Coste de la liquidación forzada.** El modelo escribe el wallet a cero y deja un spot desnudo. Nadie precio el unwind de ese spot ni el slippage del cierre forzado.
8. **Monitor de margen con umbrales.** La versión operativa del punto 1: distancia, aviso, acción, registro. Sin esto, cualquier carry vuelve a morir igual.
9. **Term structure del basis en futuros datados.** F14 lo insinúa, pero no mide la curva ni el roll-down; sin eso no se puede comparar con el perp.

### 2.4 Inconsistencias del ranking

- **F13 segunda por D1 = 5.** Ese 5 se asignó suponiendo que la cobertura atacaba el mecanismo. Medido, no lo ataca: el delta es 0,140 y el strike está a +22,2 % cuando la liquidación ocurre a +2,2 %. El diagnóstico estaba mal y el score heredó el error.
- **F03 cuarta y F10 decimotercera.** Si el techo es 4,17 % y el hurdle 8 %, **el denominador es la restricción vinculante**. F03 y F10 son las dos únicas palancas del denominador; rankearlas 4ª y 13ª es ordenar por Elegancia, no por Decisividad.
- **F11/F12 dentro del ranking de capital.** Compiten por atención con F02/F03 sin poder cambiar la decisión de inversión.
- **Ningún ítem tiene coste de oportunidad.** No hay una fila que diga "no hacer nada rinde 4 %". Sin eso, el ranking no distingue una mejora de una pérdida menor.

### 2.5 ¿Seguir o archivar?

**Archivar el carry delta-neutral BTC 1× isolated a escala 50k.** No por el margen —eso se arregla con la sección 4— sino porque, arreglado el margen, el techo sigue en 4,17 %/año contra un hurdle del 8 %.

| Qué | Decisión | Por qué |
|---|---|---|
| 1× isolated a 50k | **Archivar** | K1 (4,17 % < 8 %) + F13 (prima 142,3 % del funding) + de-lever (3,83 % < 8 %) |
| F03 como memo de capacidad | **Conservar** | Es la única vía que cambia el multiplicador de capital; 1 semana, sin datos nuevos |
| De-lever como regla | **Conservar** | Precondición de cualquier carry futuro; medida y barata |
| F05/F07/F10/F14 | **Aparcar** hasta ≥ 10M | A 50k no hay escala para que el carry pague la infraestructura |
| F06/F08/F09/F11/F12/F13 | **Cerrar** | Falsados, micro, deuda o medidos y descartados |

**Reapertura:** funding sostenido ≥ 12 %/año sobre nocional **y** coste de capital ≤ 4 %, o capital ≥ 10M con portfolio margin verificado y fee tier institucional. Cualquier otra cosa es re-tuning sobre la misma ventana.

---

## 3. F01 — hurdle fijado y carry-only recalculado

### 3.1 Pre-registro

`CARRY-F01-HURDLE-20261206-01`, SHA-256 `0c408cb1…`. Hurdle **8,0 %/año** sobre 49.925 USD de capital comprometido (T-bill 4,0 % + 300 pb operativos), fijado antes de calcular y ya escrito en el backlog del 2026-12-05. Piso 6 %, stretch 10 %. Regla: si el techo < 8 %, K1 cierra la rama 1× isolated por aritmética.

### 3.2 Reproducción del sello

**14/14 checks.** Funding bruto 6.224,826889; funding neto 6.149,826889; spot 31.507,425958; perp −31.513,315027; basis −5,889069; costes 75,00; neto reportado 6.469,925958; déficit 325,988138; neto económico 6.143,937820; 2,95688 años; break-even 8,32 pp.

| Partida | USD |
|---|---:|
| Funding bruto | +6.224,83 |
| Costes | −75,00 |
| **Carry-only (funding neto de costes)** | **6.149,83** |
| Basis residual | −5,89 |
| **Neto económico** | **6.143,94** |
| Déficit no cargado (convención del sello) | +325,99 |
| **Neto reportado** | **6.469,93** |

El neto reportado (4,38 %/año) **no es un techo**: incluye 325,99 de déficit que la convención escribe a cero. El económico es 4,16 %. La diferencia (0,22 pp) es exactamente el tamaño de la corrección.

Y el neto base con coste de capital (3,88 %/año, 1.938 USD/año) queda **59 USD/año por debajo de una T-bill plana al 4 %** (1.997 USD/año). No hace falta invocar el hurdle del 8 % para que el trade pierda contra el activo libre de riesgo.

### 3.3 El techo

```
techo = carry-only / años / capital
      = 6.149,83 / 2,95688 / 49.925
      = 4,1659 %/año
```

Y en forma de identidad, que es la que importa:

```
techo = (funding / nocional) × (nocional / capital)
      = 8,3193 %/año × (25.000 / 49.925)
      = 8,3193 % × 0,50075
      = 4,1659 %/año
```

**Ningún arreglo de margen toca esos dos factores.** Añadir wallet baja el segundo; comprar primas baja el primero. Solo F03 (portfolio margin) o F10 (financiar el spot) cambian el segundo.

### 3.4 Tabla hurdle × spread

| Hurdle | Spread 0 pp | Spread 1 pp | Spread 3 pp | Spread 5 pp | ¿Alguna celda pasa? |
|---:|---:|---:|---:|---:|---|
| 6 % | 4,17 % | 3,67 % | 2,66 % | 1,66 % | **No** |
| **8 %** | **4,17 %** | 3,67 % | 2,66 % | 1,66 % | **No** |
| 10 % | 4,17 % | 3,67 % | 2,66 % | 1,66 % | **No** |

**Ninguna celda de la tabla pasa el hurdle, ni siquiera con coste de capital cero.** Los break-even por hurdle son negativos: 6 % → −3,66 pp; 8 % → −7,66 pp; 10 % → −11,65 pp. Un spread negativo significa que **habría que cobrar por el capital** para llegar al listón.

### 3.5 Qué tendría que cambiar

| Palanca | Valor actual | Necesario para 8 % | Múltiplo |
|---|---:|---:|---:|
| Funding sobre nocional | 8,32 %/año | **15,98 %/año** | **1,92×** |
| Capital comprometido | 49.925 | **25.997,97** | 0,52× |
| Wallet del perp | 24.962,50 | **997,97** | 0,04× |
| Costes | 75,00 | 0 (imposible) | — |

El wallet de 997,97 es **7,98× el mantenimiento** (125 USD) y liquida con un movimiento adverso del **3,47 %**, por debajo del gate E4 del 5 %. Es decir: **el capital que alcanza el 8 % no sobrevive ni su propio gate.** No es una frontera, es una contradicción.

Los costes pesan **1,22 % del carry**. No hay recorte de costes que cierre 3,83 pp.

### 3.6 Ventana completa

| Base | Carry | Techo |
|---|---:|---:|
| Nocional fijo, 5.385 marcas | 7.978,08 | **3,25 %/año** |
| Break-even sellado 8,57 pp | 10.527,24 | **4,26 %/año** |

Las dos por debajo del 8 %. El techo es estable en ~4,2 % con cualquier ventana: es una propiedad de la estructura, no del periodo.

### 3.7 Veredicto F01

**K1 activado.** Gap 3,83 pp. La rama 1× isolated se cierra **por aritmética**, no por margen. El carry-only no paga el capital que consume. Cualquier discusión posterior sobre sizing, filtros o timing es una discusión sobre decimales de un numerador topado.

---

## 4. La vía simple que no está en la lista: de-lever

### 4.1 Por qué no vale un "sweep" de caja

El capital está íntegramente desplegado: 25.000 en spot y 24.962,50 en el wallet del perp. **No hay caja libre.** Para aportar colateral al perp hay que vender spot. Y vender spot es, exactamente, de-lever: se reduce la pata larga y se recompra la corta en la misma cantidad de BTC.

Eso no es un defecto: es la ventaja. La venta del spot **monetiza la plusvalía que el margen no veía**, sin capital nuevo, sin prima y manteniendo delta neutro.

### 4.2 La regla

> Si la distancia a liquidación `x < 10 %`, cerrar la misma fracción de BTC en spot y en perp hasta restaurar `x = 25 %`.

- Sin capital nuevo. Sin opciones. Sin parámetros de mercado.
- Fees al 0,15 % por pata y lado, el mismo coste del sello.
- Umbrales derivados del gate E4 (5 % × 2 de buffer) y del objetivo (5 % × 5), no elegidos mirando el resultado.

### 4.3 Resultado (ventana sellada, 3.241 marcas)

| Métrica | Baseline | De-lever 10/25 |
|---|---:|---:|
| Liquidaciones | 1 (2024-12-16) | **0** |
| Distancia mínima | 0,5988 % | **9,9956 %** |
| Eventos | — | **1** (2024-11-20T08:00Z) |
| Fracción cerrada | — | 58,85 % |
| Spot vendido / perp recomprado | — | 29.555,89 / 29.561,94 |
| Fees | 75,00 | **88,68** |
| Funding capturado | 6.224,83 | 5.839,90 (−6,18 %) |
| **Neto económico** | **6.143,94** | **5.667,75** |
| Retorno sobre capital | 4,16 %/año | **3,83 %/año** |

**Sobrevivir cuesta 476,19 USD y 0,33 pp/año.** Conserva el **92,3 %** del neto económico y elimina la liquidación. El evento ocurre en `2024-11-20T08:00Z`, con `x = 9,9956 %`, y deja 0,2226 BTC por pata.

### 4.4 Robustez

Grid completo 4 × 4 (trigger 8/10/12/15 %, target 20/25/30/40 %): **16 de 16 celdas sobreviven**, con retornos de 10,83 % a 11,34 % acumulados (3,66–3,83 %/año). No hay celda que dependa de un parámetro afortunado. El coste en funding oscila entre 5.635 y 5.843 USD.

### 4.5 Por qué esto no salva el programa

3,83 %/año sigue **4,17 pp por debajo del hurdle**. El de-lever es una regla de **supervivencia**, no de retorno: arregla el modo de fallo y deja intacto el problema económico. Pero es la prueba de que el fallo de margen tenía una solución de 89 USD que el backlog no había considerado, y de que F13 (8.750,00 USD de prima) es 98,7 veces más cara para un resultado peor en el escenario central.

---

## 5. F13 — call spread 20/40 con datos Deribit

### 5.1 Pre-registro y enmienda

`CARRY-F13-CALLSPREAD-20261206-01`, SHA-256 `d0dca5bf…`. Long call 1,20×S, short call 1,40×S, expiración mensual más cercana a 90 días en [60,130], roll a vencimiento, tamaño 25.000/S BTC (1:1 con el nocional). Gates: 0 liquidaciones, distancia ≥ 5 %, **prima ≤ 50 % del funding (3.074,91 USD)**, neto ≥ 8 %/año con costes 2×.

**AMEND-01** (`…-AMEND-01`): la primera pasada tomó el open de una vela 1D de Deribit —alineada a las **08:00 UTC**, no a las 00:00— y aceptó el strike de 78.000 del ciclo 2024-09-27, que **no cotizó hasta el 2024-10-31**: la pata quedó precio 34 días tarde. La enmienda fija la entrada a las 08:00 del roll y exige **cotización dentro de ±1 día**; si el strike objetivo no cotiza, se avanza al más cercano con cotización. La pasada anterior se conserva como `RESULTS_F13_CALL_SPREAD_20261206.RUN0_SUPERSEDED.json`. Gates, strikes objetivo, tenor y tamaño no cambian.

La enmienda se escribió **después** de ver la prima de RUN0: es una desviación declarada, no una regla pre-registrada, y RUN0 se conserva para mostrar que el veredicto no cambia. La pata corta también se desplazó por la misma regla (92.000→90.000): el ancho del spread queda en 10.000, no en 13.000.

### 5.2 Datos

- **12/12 ciclos** con ambas patas cotizadas **en la entrada** (edad máxima 0,0 días), tenor medio 90,9 días.
- Fuente: Deribit `public/get_tradingview_chart_data`, instrumentos expirados, resolución 1D; velas de 120 min para el path del ciclo crítico.
- IV implícita (Black-76, r = 0) entre **47,96 % y 86,94 %**: la prima es fundamentalmente volatilidad.

### 5.3 Prima, payoff y neto por ciclo

| Roll → vencimiento | Días | S0 | K1/K2 | Prima USD | Payoff USD | Neto USD |
|---|---:|---:|---|---:|---:|---:|
| 2022-01-01 → 03-25 | 83 | 47.195 | 55k/65k | 1.025,00 | 0,00 | −1.025,00 |
| 2022-03-25 → 06-24 | 91 | 43.905 | 52k/60k | 837,50 | 0,00 | −837,50 |
| 2022-06-24 → 09-30 | 98 | 20.914 | 25k/28k | 812,50 | 0,00 | −812,50 |
| 2022-09-30 → 12-30 | 91 | 19.571 | 23k/27k | 937,50 | 0,00 | −937,50 |
| 2022-12-30 → 2023-03-31 | 91 | 16.475 | 20k/23k | 537,50 | 4.552,32 | +4.014,82 |
| 2023-03-31 → 06-30 | 91 | 27.738 | 33k/38k | 675,00 | 0,00 | −675,00 |
| 2023-06-30 → 09-29 | 91 | 30.765 | 37k/45k | 487,50 | 0,00 | −487,50 |
| 2023-09-29 → 12-29 | 91 | 27.180 | 33k/38k | 400,00 | 4.598,97 | +4.198,97 |
| 2023-12-29 → 2024-03-29 | 91 | 42.273 | 51k/60k | 887,50 | 5.322,50 | +4.435,00 |
| 2024-03-29 → 06-28 | 91 | 69.794 | 85k/100k | 1.050,00 | 0,00 | −1.050,00 |
| 2024-06-28 → 09-27 | 91 | 61.350 | 75k/85k | 525,00 | 0,00 | −525,00 |
| 2024-09-27 → 12-27 | 91 | 65.460 | 80k/90k | 575,00 | 3.819,13 | +3.244,13 |
| **Total** | | | | **8.750,00** | **18.292,92** | **+9.542,92** |

**Prima: 8.750,00 USD = 35,00 % del nocional = 11,84 %/año = 142,3 % del funding neto.** El gate pedía ≤ 3.074,91. Se pasa por **2,85×**. Prima anualizada sobre los 2,9569 años de la ventana del carry, no sobre los 2,98 del calendario de coberturas.

### 5.4 Geometría: el strike no está donde ocurre el fallo

| Parámetro | Valor |
|---|---:|
| Distancia de K1 al spot de entrada | **+22,2 %** |
| Umbral de liquidación intrabar | **+2,2064 %** |
| Múltiplo | **10,1×** |
| Protección máxima del spread (capped en K2) | 3.819,13 USD |
| Pérdida del perp en la liquidación | 31.513,32 USD |
| Cobertura máxima sobre la pérdida | **12,1 %** |

Un spread 20/40 empieza a pagar cuando BTC sube un 22 %. La posición muere cuando BTC sube un 2,2 %. **La cobertura está diseñada para un evento que ocurre diez veces más lejos que el evento que la mata.**

Delta medio del spread: **0,140**. Cubre el 14,0 % del delta del perp. Una cobertura delta-1 costaría **7,17× la prima: 84,8 %/año sobre nocional**, diez veces el funding.

### 5.5 El ciclo crítico

| Fecha | Wallet sin hedge | MTM del spread | Wallet con hedge | Distancia |
|---|---:|---:|---:|---:|
| 2024-11-20T08:00Z | 5.297,62 | 2.208,67 | 7.506,29 | 14,37 % |
| 2024-12-05T08:00Z | 609,72 | 2.997,64 | 3.607,36 | 5,99 % |
| 2024-12-16T00:00Z | −325,99 | 3.354,77 | **3.028,78** | **4,84 %** |

Con el MTM de la opción **contado como colateral**, la posición no liquida, pero la distancia mínima es **4,84 %**: **falla el gate del 5 % por 0,16 pp**. Si la venue **no** acepta la opción como colateral (variante cash-only), **liquida el 2024-12-05T08:00Z**, exactamente igual que el baseline. El "salvamento" depende de una regla de margen que el pre-registro no verificó, y aun contando con ella no llega al umbral.

### 5.6 Gates

| Gate | Resultado | Valor | Umbral | Pasa |
|---|---|---:|---:|---|
| 0 liquidaciones (opción como colateral) | Sin liquidación | — | 0 | **Sí** |
| Distancia mínima ≥ 5 % | 4,84 % | 4,84 | 5,00 | **No (por 0,16 pp)** |
| Prima ≤ 50 % del funding | 142,3 % | 8.750,00 | 3.074,91 | **No (2,85×)** |
| Neto ≥ 8 %/año con 2× costes | 10,58 % | 10,58 | 8,00 | **Sí** |

**2/4. Fallan los dos gates que definían la cobertura: la prima y la distancia.** La distancia de 4,84 % está dentro de la resolución de las velas de 120 min usadas en el path; el veredicto no depende de ese margen de 0,16 pp porque la prima falla por 2,85×. El kill pre-registrado se activa: "si la prima supera el 50 % del funding o no evita la liquidación, no es cobertura, es un coste que empeora el carry".

### 5.7 Por qué el gate de neto pasa por la razón equivocada

El neto con cobertura es **15.686,86 USD (10,58 %/año a 2× costes)**. Pero:

| Componente | USD | Peso |
|---|---:|---:|
| Carry (funding + basis) | 6.143,94 | 39,2 % |
| **Payoff direccional del spread** | **9.542,92** | **60,8 %** |
| **Neto con cobertura** | **15.686,86** | 100 % |

El payoff de 18.292,92 solo existe porque BTC pasó de 46.217 a 104.464 (**+126 %**) en la muestra. Solo **4 de 12** ciclos pagaron; el mayor (2024-03-29) aportó el **29,1 %**. **Sin el payoff direccional, el mismo carry con la misma prima pierde 2.606,06 USD: −1,77 %/año.**

Eso no es una cobertura: es una **sobreposición larga en BTC del 14,0 % del delta**, financiada con un **11,84 %/año** de prima. En un mercado plano destruye el carry; en el rally de la muestra lo multiplica. El gate de neto no distingue una cosa de la otra, y por eso el pre-registro ponía la prima como gate principal.

### 5.8 Veredicto F13

**FAIL — 2/4.** La estructura no capa el rally a un coste que quepa en el carry: la prima es **142,3 % del funding**, el delta es **0,140**, el strike está **10,1×** más allá del umbral de liquidación, la protección máxima cubre el **12,1 %** de la pérdida y la distancia mínima **4,84 %** no alcanza el gate. Su "éxito" de retorno es el rally, no la cobertura.

---

## 6. Torbellino de ideas institucionales

Cada idea lleva: qué es, qué evidencia la sostiene, qué cuesta y qué veredicto tiene **para este programa**. Las que no aplican se quedan porque delimitan el espacio.

### A. Estructura de capital — la única palanca del techo

**A1. Portfolio margin con el spot como colateral (F03).**
Es lo que hace un desk de basis en TradFi: las dos patas comparten un pool de margen, así que la plusvalía del spot cubre la llamada del futuro. La nota de BSIC (Bocconi) lo dice explícitamente: en cripto las cuentas de spot y futuros están fragmentadas y **duplican el requisito de capital**; en TradFi el cross-margining permite financiar ambas patas con el mismo pool. El trabajo del CEPR sobre segmentación de mercado apunta en la misma dirección. *Veredicto:* la única idea que puede llevar el techo de 4,17 % hacia el 8 %. No es un backtest: es un memo de capacidades de venue (Binance PM, Bybit UTA, OKX) con ratios, admisibilidad y método de liquidación. 1 semana.

**A2. Prime brokerage con colateral en T-bills.**
El capital posted gana el risk-free mientras sirve de margen. Cambia el denominador **y** el benchmark a la vez. *Evidencia:* práctica estándar de PB; el problema es que exige ≥ 10M y un contrato de custodia. *Veredicto:* fuera de alcance a 50k; es la versión institucional de A1.

**A3. Financiar la pata spot (F10).**
Si el préstamo de stablecoin cuesta menos que el funding, el capital propio baja y el retorno sobre equity sube. *Evidencia:* tasas de lending cripto 5–12 %, históricamente por encima del funding en varias ventanas. *Veredicto:* medible, pero compite directamente con el carry; solo tiene sentido con A1.

**A4. Escala y fee tier.**
8,32 % sobre nocional a 50k es 4,17 % sobre capital. A 5M con portfolio margin y 2 pb de fees, el mismo gross se acerca al 7–8 % sobre capital. *Veredicto:* **es el caso de negocio real**. Sin escala, el carry no paga la infraestructura. No es un follow-up técnico: es una decisión de tamaño mínimo.

### B. Carry como factor

**B1. Carry cross-sectional de funding.**
Largo en los perps con funding bajo, corto en los de funding alto, neutral al mercado. *Evidencia:* Chi (2023, *Journal of Futures Markets*) encuentra que **el basis es el factor cross-sectional más fuerte** en futuros cripto, por encima de momentum y basis-momentum; Koijen, Moskowitz, Pedersen y Vrugt (2018) documentan carry como factor en todas las clases de activo. *Veredicto:* la versión institucional de esta idea. Requiere universo multi-activo, neutralización y datos nuevos. No cabe en 50k.

**B2. Carry simétrico (largo de perp cuando el funding es negativo).**
15,2 % de los slots históricos pagaron al revés; el diseño actual mantiene la posición y paga. *Evidencia:* nuestros propios datos: 821 de 5.385 slots (15,2 %) negativos, 444 en la ventana ejecutada. El signo del funding persiste por régimen y el diseño actual lo paga sin filtrar. *Veredicto:* **gratis de medir sobre los datos sellados** y ausente del backlog. Es la idea nueva más barata de la lista.

**B3. Futuros datados y roll-down (F14).**
El basis queda fijado al entrar y no hay path de funding. *Evidencia:* BIS WP 1087; el basis de futuros es contractual y converge. *Veredicto:* quita el riesgo de funding, **no el de margen**; sin A1 reproduce el fallo. Su valor real es la curva de basis, no el instrumento.

**B4. Dispersión de basis entre venues.**
La misma pata en la venue con mejor funding y el spot en la más barata. *Evidencia:* Makarov y Schoar (2020, JFE) documentan spreads grandes y persistentes entre venues. *Veredicto:* es un negocio de tesorería y ejecución, no un arreglo del margen. Requiere cuentas, límites y capital en varias partes.

**B5. Timing de régimen de funding (F08).**
Entrar solo cuando el funding realizado y su media son positivos. *Evidencia:* persistencia del funding, pero 5.385 puntos y una regla con parámetros; el upside está topado por el 8,3 % bruto. *Veredicto:* bajo valor esperado de información. Descartar.

**B6. Basis momentum.**
*Evidencia:* Chi (2023) encuentra que el premio de basis-momentum **desaparece** al controlar por basis. *Veredicto:* descartar; ya está medido en la literatura.

### C. Opciones y volatilidad

**C1. Covered call / put-write sobre la pata spot.**
Vender calls OTM contra el spot convierte el carry en carry + prima, a cambio de capar el upside. *Evidencia:* los índices CBOE PUT/BXM muestran retornos tipo equity con menor volatilidad, pero **no** un Sharpe superior consistente; es el vol risk premium, no un free lunch. *Veredicto:* monetiza la volatilidad implícita, pero convierte el libro en corto de volatilidad y **no arregla el margen**. Es otra estrategia.

**C2. Call spread de cola (F13).**
Medido: 142,3 % del funding, delta 0,140, strike 10,1× más allá. *Veredicto:* rechazado por su propio gate.

**C3. Cobertura delta-1 (call ATM o futuro).**
Coste ~12 % del nocional por trimestre a 60 % de vol → ~48 %/año. *Veredicto:* rechazado por aritmética; es 5,8× el funding.

**C4. Sizing vol-targeted (F04).**
*Evidencia:* Moreira y Muir (2017) documentan alfas in-sample; Cederburg et al. (2020) no encuentran mejora de Sharpe out-of-sample en 103 estrategias, y los trabajos posteriores muestran que **después de costes ninguna versión rinde alfa**. *Veredicto:* contestado incluso en equities, y no toca la ubicación del colateral. No es la vía.

**C5. Short vol / gamma scalping.**
Requiere un libro de opciones y un motor de delta; no aplica a un carry de dos patas. *Veredicto:* fuera de alcance.

### D. Ejecución y microestructura

**D1. Maker-only y fee tiers.**
Los costes son 75 USD = **1,22 % del carry**. *Veredicto:* irrelevante a este tamaño; relevante solo a escala A4.

**D2. Ejecución del de-lever.**
Un cierre del 59 % en una marca de 8 h no es un click. *Veredicto:* TWAP/iceberg y límite de participación; detalle operativo del punto E1.

**D3. TCA de la liquidación forzada.**
El modelo cierra a la marca y deja el spot desnudo. *Veredicto:* medir el coste real del unwind; hoy es un agujero del P&L.

### E. Riesgo y gobernanza

**E1. De-lever por distancia de margen.**
Medido en la sección 4: 1 evento, 88,68 USD, 0 liquidaciones. *Veredicto:* **adoptar como precondición** de cualquier carry, con umbral escrito y monitor.

**E2. Gate de dominancia contra el T-bill.**
Si el neto no supera el risk-free, se archiva. *Veredicto:* **adoptar como K7**. Habría cerrado este programa sin necesidad de F13.

**E3. Replicación por terceros (F11).**
*Veredicto:* solo si el programa continúa; con K1 activado es sunk cost.

**E4. Custodia y stablecoin (F15).**
*Veredicto:* precondición de despliegue, no follow-up de investigación.

### Las trampas que parecen ideas

| Idea | Por qué es una trampa |
|---|---|
| "El carry es libre de riesgo porque el futuro converge" | El BIS documenta lo contrario: el carry es la compensación por riesgo de margen y por escasez de capital de arbitraje; las liquidaciones son parte del premio |
| "Más leverage para subir el retorno" | Sube el numerador y baja la distancia a liquidación; el leverage efectivo ya era 1,0 y murió |
| "Altcoins para diversificar" | Más funding y más cola; se prueba después de A1, no antes |
| "Esperar a que el funding suba" | No es una estrategia ni una decisión |
| "Filtrar los slots negativos" | Mueve décimas sobre un techo de 8,3 %; es la puerta al overfit |
| "El call spread es barato" | 11,84 %/año de prima para 14,0 % de delta y un strike 10,1× más allá |

---

## 7. Qué se archiva, qué se conserva, qué reabriría

| ID | Condición | Efecto |
|---|---|---|
| **K1** | F01: techo 4,17 % < hurdle 8 % | **Activado.** Cerrar el 1× isolated por aritmética |
| **K7 (nuevo)** | Neto < T-bill 4 % | Archivar el programa, no la rama |
| **K8 (nuevo)** | Prima de cobertura > 50 % del funding | La cobertura no es cobertura (F13) |
| **R-apertura 1** | Funding sostenido ≥ 12 %/año sobre nocional y coste de capital ≤ 4 % | Reabrir con pre-registro nuevo y muestra nueva |
| **R-apertura 2** | Capital ≥ 10M con portfolio margin verificado y fee tier institucional | Reabrir como negocio de escala (A1/A4) |

Lo que se conserva: el memo F03, la regla E1, el gate E2 y la línea B1/B2 como investigación de factor.

---

## 8. Verificación, artefactos y límites

### 8.1 Comandos

```
python scripts/f01_carry_only_20261206.py            -> checks 14/14, K1_TRIGGERED
python scripts/alt_delever_20261206.py               -> checks 7/7, 0/16 celdas liquidan
python scripts/f13_call_spread_20261206.py           -> 12/12 ciclos, gates 2/4, FAIL
python scripts/build_carry_backlog_review_20261206.py -> checks 64/64 (índice + doc)
sha256sum -c reports/carry_backlog_review_20261206/SHA256SUMS
```

### 8.2 Artefactos

| Archivo | Contenido |
|---|---|
| `PRE_REG_F01_HURDLE_20261206.{json,md}` | Hurdle y regla de decisión, fijados antes |
| `PRE_REG_F13_CALL_SPREAD_20261206.{json,md}` | Strikes, tenor, sizing y gates, fijados antes |
| `AMEND_01_F13_ENTRY_20261206.{json,md}` | Entrada a las 08:00 y strike con cotización en la entrada |
| `RESULTS_F13_CALL_SPREAD_20261206.RUN0_SUPERSEDED.json` | Primera pasada, conservada para trazabilidad |
| `RESULTS_F01_20261206.json` | 14 checks, techo, tabla hurdle × spread, ventana completa |
| `RESULTS_ALT_DELEVER_20261206.json` | Baseline, regla, grid 4×4, comparación |
| `RESULTS_F13_CALL_SPREAD_20261206.json` | 12 ciclos, primas, delta, path crítico, gates |
| `F01_HURDLE_TABLE_20261206.csv` | 12 celdas hurdle × spread |
| `DELEVER_GRID_20261206.csv` | 16 celdas trigger × target |
| `F13_CYCLES_20261206.csv` | Prima, payoff, IV y delta por ciclo |
| `F13_CRITICAL_PATH_20261206.csv` | Path 8 h del ciclo 2024-09-27..2024-12-27 |
| `INDEX_20261206.json` | Índice machine-readable y checks cruzados |

### 8.3 Límites

- **Contrafactual, no OOS.** Las tres mediciones usan la ventana ya vista. Falsan; no confirman.
- **El de-lever se mide en la malla de 8 h**, sin intrabar ni llamadas de margen intravela; el sello tiene el mismo límite.
- **El "salvamento" de F13 depende de que la opción cuente como colateral**; en cash-only liquida igual.
- **Los precios de opción son cierres/aperturas diarias de instrumentos expirados**, no fills; el settlement usa el spot Binance de las 08:00, no el índice Deribit exacto.
- **La IV y el delta son Black-76 con r = 0** invertida sobre la prima cotizada.
- **La entrada de F13 es a las 08:00 UTC** (alineación de las velas 1D de Deribit) y el strike objetivo se sustituye por el más cercano con cotización en la entrada (AMEND-01); el ciclo 2024-09-27 usa 80.000 en vez de 78.000.
- **El paquete es reproducible byte a byte**: los `generated_utc` son constantes, no `now()`.
- **No se ejecutó OOS nuevo, no se tocó el 8765, su config, DB, holdout, freezes ni el pre-registro firmado** (sigue en `DRAFT_UNSIGNED`).
- **No hay auditoría de terceros** del paquete.

---

## 9. Lo que este documento cambia

1. El backlog **no** era una lista de ataques al fallo: era una cartera de investigación con un diagnóstico equivocado en el ítem mejor rankeado.
2. La solución barata existía y no estaba: **de-lever por distancia, 89 USD**.
3. F01 cierra la rama 1× isolated **por aritmética**, antes de cualquier rediseño.
4. F13 **no es una cobertura**: es una sobreposición larga en BTC que pasa el gate de retorno solo por el rally de la muestra.
5. El programa se archiva a 50k; se reabre con escala y portfolio margin, o no se reabre.
