# Estrés 2× y bloques/concentración de R34 y R30 — 2026-12-05

**Alcance:** solo lectura. 362 sesiones W1–W6, trades ya producidos, `next_open`. No se ejecutó backtest, replay ni forward; no se consultó ni tocó el 8765; H1 sellado.  
**Salida:** `estres_2x_bloques_r34_r30.json` (script `estres_2x_bloques.py`).

## 1. Método y calibración

El 2× real del proyecto es una **re-simulación del motor** (comisión 1,24/lado y 2 ticks). Para R34/R30 no se re-simula —sería un backtest—, así que se aplica una **cota de coste** trade a trade: `qty × (1,24 + 1,00) = qty × 2,24 USD` (0,62 extra por lado × 2 lados + 1 tick extra por lado × 0,50 × 2).

La cota se calibra contra la corrida real 2× de R33:

| R33 | Neto | Δ vs 1× |
|---|---:|---:|
| 1× | 6.429,92 | — |
| 2× real (motor) | 6.146,82 | **−283,10** |
| 2× cota (coste completo) | 5.999,84 | **−430,08** |

El motor real queda **146,98 por encima** de la cota (34 % menos coste), porque re-simula precios y ajusta qty (191 vs 192 contratos). La cota es conservadora: el 2× verdadero de R34/R30 estaría entre la cota y el 1×.

## 2. Resultados

| Brazo | Neto 1× | Neto 2× cota | Δ 2× | W4 % 1× | W4 % 2× | Ex-W4 1× | Ex-W4 2× | Bloques + 1×/2× | OOS 1×/2× |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **R33** | 6.429,92 | 5.999,84 | −430,08 | 64,35 % | 67,70 % | 2.292,08 | 1.938,16 | 5/6 · 4/6 | 509,28 / 446,56 |
| **R34** | 6.268,62 | 5.849,74 | −418,88 | 55,28 % | 58,17 % | 2.803,34 | 2.447,18 | **4/6 · 4/6** | 543,30 / 476,10 |
| **R30** | 4.291,10 | 3.932,70 | −358,40 | **83,56 %** | **89,58 %** | 705,32 | **409,64** | 5/6 · 5/6 | 610,04 / 545,08 |

Referencia R33 2× real: 6.146,82; W4 66,15 %; ex-W4 2.080,64; **4/6** (W6 −37,14); OOS 447,06. La cota reproduce el fallo de G9 y el signo de W6 (−37,64), así que es consistente en lo que importa.

## 3. Bloques W1–W6

| Brazo | Coste | W1 | W2 | W3 | W4 | W5 | W6 |
|---|---|---:|---:|---:|---:|---:|---:|
| R33 | 1× | 2.284,08 | 303,20 | −804,48 | 4.137,84 | 506,60 | 2,68 |
| R33 | 2× cota | 2.154,16 | 258,40 | −920,96 | 4.061,68 | 484,20 | −37,64 |
| R34 | 1× | 2.439,32 | 625,72 | −805,00 | 3.465,28 | −61,66 | 604,96 |
| R34 | 2× cota | 2.311,64 | 576,44 | −917,00 | 3.402,56 | −81,82 | 557,92 |
| R30 | 1× | 1.362,98 | 86,90 | −1.354,60 | 3.585,78 | 387,12 | 222,92 |
| R30 | 2× cota | 1.255,46 | 53,30 | −1.444,20 | 3.523,06 | 360,24 | 184,84 |

## 4. Gates de concentración

| Gate | R33 1×/2× | R34 1×/2× | R30 1×/2× |
|---|---|---|---|
| G6 B4 ≤ 70 % | PASS / PASS (67,70 %) | PASS / PASS | **FAIL / FAIL** (83,56 / 89,58) |
| G7 bloque máx ≤ 70 % | PASS / PASS | PASS / PASS | **FAIL / FAIL** |
| G8 ex-B4 > 0 | PASS / PASS | PASS / PASS | PASS / PASS (409,64) |
| G9 ≥ 5/6 bloques | PASS / **FAIL** | **FAIL / FAIL** | PASS / PASS |

R33 está a **2,3 pp** del límite de G6 en la cota 2× (67,70 %); el margen es estrecho. R34 no falla concentración, falla bloques. R30 falla concentración en ambos regímenes.

## 5. ¿Deben seguir en la familia?

**Sí, pero no con el papel de la v1.0.**

- **R34 → sensibilidad.** Su mejor lectura es la concentración: W4 55–58 %, ex-W4 2.447–2.803, el más equilibrado de los tres. Pero falla G9 4/6 a 1× y 2× y su ventaja sobre R30 se queda en +153,40 en all-in. No puede ser gate ni co-primaria; sirve para mostrar que la vecindad no es un pico aislado de 0,33. **No se promociona.**
- **R30 → control.** Falla G6/G7 en ambos costes y su ex-W4 cae a 409,64 a 2×. No es red de seguridad ni fallback. Se queda porque el contraste primario R33−R30 lo necesita como control; si su ledger no concilia, el forward es `INCONCLUSO`.
- **R33 → primaria, con cautela.** A 1× pasa G6/G9; a 2× real falla G9 por W6 (−37,14) y la cota deja G6 en 67,70 %. El forward debe medir G9 y G6 con datos nuevos; el margen histórico no es holgado.

## 6. Límites

- La cota 2× **no es** una corrida de motor: no re-simula precios ni qty; el 2× de R34/R30 sigue **no medido**.
- La cota es conservadora en −146,98 para R33; el valor real de R34/R30 sería algo mejor, pero no se puede afirmar cuánto.
- Sigue siendo in-sample, con W4 concentrando el resultado y sin forward.
- No se tocó el 8765, su config, su DB ni H1; no se enviaron órdenes.
