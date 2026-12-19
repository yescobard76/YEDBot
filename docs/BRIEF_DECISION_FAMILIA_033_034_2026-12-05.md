# Brief de decisión — familia 0,33 / 0,34 / 0,30

**Fecha:** 2026-12-05  
**Alcance:** solo lectura. No se ejecutó backtest, replay ni forward; no se consultó ni tocó el 8765; H1 sellado.  
**Detalle:** `docs/PRE_REGISTRO_FORWARD_FAMILIA_033_034_V1_1_2026-12-05.md` (spec), `docs/MEMO_POTENCIA_FORWARD_5002_2026-12-05.md` (potencia), `reports/estres_2x_bloques_r34_r30_20261205/INFORME.md` (2× y bloques) y `reports/raw_vs_adjusted_20261205/INFORME.md` (feed).

## Decisión

**No cambiar el 8765 ni promover nada.** La config viva (0,382) sigue siendo la de producción. La única candidata a un pre-registro nuevo es **0,33**; **0,34** queda como sensibilidad descriptiva y **0,30** como control del contraste primario. Ninguna se promociona con la evidencia histórica.

## Ranking `next_open` (362 sesiones W1–W6, 1×, raw)

| # | Brazo | Ops | Neto | PF | DD | W4 % | Ex-W4 | OOS W5+W6 |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | **R33 (0,33)** | 72 | **6.429,92** | 1,96 | 1.438,12 | 64,35 % | 2.292,08 | 509,28 |
| 2 | **R34 (0,34)** | 73 | **6.268,62** | 1,98 | 1.516,40 | 55,28 % | 2.803,34 | 543,30 |
| 3 | **R30 (0,30)** | 68 | **4.291,10** | 1,67 | 1.683,42 | 83,56 % | 705,32 | 610,04 |
| — | Viva 0,382 | 72 | 1.481,62 | 1,17 | 2.054,46 | 175,62 % | −1.120,36 | −668,00 |
| — | Original | 38 | 661,44 | 1,13 | 1.967,82 | 307,53 % | −1.372,68 | −1.895,44 |

- **R33** es la única que pasa los gates aplicables a 1× (5/6 bloques). A 2× real falla G9 por W6 (−37,14): 4/6. El forward debe medirlo.
- **R34** gana en PF, W4 y ex-W4, pero falla G9 (4/6) a 1× y a 2× (cota): **no es co-primaria ni gate**.
- **R30** falla G6/G7 (W4 83,56 %) y su ex-W4 es 705,32; a 2× (cota) baja a 409,64. **No es fallback**.
- **TP3** queda fuera: `next_open` 3.518,16, pero ejecutable 645,62, OOS −1.130,34, DD 2.487,12.
- La ventaja R33−R30 es 2.138,82 en `next_open`; con el ledger ajustado retirado cae a 1.205,22 (p 0,2754) y en OOS es **−100,76**. No está establecida.

## Papel de cada brazo

| Brazo | Papel | Puede promover | Qué se reporta |
|---|---|---|---|
| **R33** | primaria | solo si pasa G0–G12 en el forward | neto, PF, DD 1×/2×, OOS, B4, bloques, fills |
| **R34** | **sensibilidad** | no | mismas métricas, sin gate ni estado propio |
| **R30** | **control** | no | neto y fills válidos para el contraste R33−R30 |

**Por qué 0,34 no es gate:** su ventaja sobre 0,30 es 1.977,52 en `next_open`, pero 547,40 en el ledger ajustado (27,7 % de supervivencia) y solo +153,40 en all-in; falla G9 en ambas lecturas. Sirve para mostrar que la vecindad no es un pico de 0,33, no para bloquear la decisión.

**Por qué 0,30 no es fallback:** concentra 83,56 % del neto en W4 y su ex-W4 es 705,32; a 2× cae a 409,64. Un fallback con esa concentración no es una red de seguridad. Se queda porque el contraste primario lo necesita como control.

## Qué haría cambiar la decisión

1. Forward de 5.002 sesiones con R33 pasando G0–G12; entonces se abre un pre-registro de despliegue, no un cambio inmediato.
2. Si R33 falla y R34 pasa los gates, R34 solo habilita un pre-registro nuevo (no se promociona).
3. Si R33 y R34 fallan, no se baja a R30: se declara `NO_PASA` y se mantiene el 8765.
4. Cualquier cambio de config, feed o coste después de la primera captura anula el forward.

Veredicto de la config viva del 8765: [VEREDICTO_CONFIG_8765_20261205.md](../reports/autoloop/VEREDICTO_CONFIG_8765_20261205.md).
