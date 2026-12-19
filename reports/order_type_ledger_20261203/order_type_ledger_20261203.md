# Ledger de tipo de orden: mercado, híbrido y límite real

**Fecha:** 2026-12-03  
**Alcance:** 0,33, 0,34 y `retr30`; W1–W6 (362 sesiones); mismas barras MNQ ajustadas; 1×/2×.  
**Restricciones:** no se abrió la DB, no se consultó el 8765, no se enviaron órdenes, no se escribió la config y no se accedió al holdout.

## 1. Definiciones

- **Mercado:** todas las señales llenan en `next_open`. No hay haircut de fill; es el contrafactual de ejecución garantizada.
- **Híbrido actual:** el ledger ejecutable ya publicado: exige toque del nivel desde `entry_ts` hasta `exit_ts+60`, pero valora el P&L a `next_open`.
- **Límite real:** orden en `signal_entry`, armada en `retest+60`, válida hasta `breakout+210` (capada a 15:55 ET). Llena si el precio toca/atraviesa el nivel; el P&L se recalcula desde el fill y las salidas usan `ExecutionEngine._manage_position`.
- **Puente — híbrido mismo fill:** usa exactamente los fills del límite real, pero valora a `next_open`. No es un cuarto tipo de orden: separa selección de fills de mejora de precio.
- **1×:** 0,62 USD/contrato/lado + 1 tick. **2×:** 1,24 USD/lado + 2 ticks. En mercado/híbrido el 2× es un delta determinista de 2,24 USD/contrato sobre el P&L 1×; en límite real se re-simula con el engine, sin slippage de entrada porque el precio límite es fijo.

## 2. Resultado principal

| Variante | Modelo | Fills / señales | Neto 1× | OOS 1× | PF 1× | DD 1× | Neto 2× | OOS 2× | PF 2× | DD 2× |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0,33 | Mercado | 72 / 72 | 6.429,92 | 509,28 | 1.9585 | 1.438,12 | 5.999,84 | 446,56 | 1.8669 | 1.523,24 |
| 0,33 | Híbrido actual | 65 / 72 | 4.406,18 | 509,28 | 1.6575 | 1.724,38 | 4.029,86 | 446,56 | 1.5836 | 1.807,26 |
| 0,33 | Límite real | 70 / 72 | 7.219,34 | 97,28 | 2.1038 | 999,42 | 6.908,68 | 49,06 | 2.0319 | 1.055,84 |
| 0,34 | Mercado | 73 / 73 | 6.268,62 | 543,30 | 1.9766 | 1.516,40 | 5.849,74 | 476,10 | 1.8836 | 1.594,80 |
| 0,34 | Híbrido actual | 65 / 73 | 3.748,36 | 543,30 | 1.584 | 1.809,62 | 3.387,72 | 476,10 | 1.5117 | 1.894,74 |
| 0,34 | Límite real | 70 / 73 | 6.172,02 | -145,70 | 1.9337 | 1.515,20 | 5.874,04 | -197,90 | 1.8683 | 1.566,40 |
| retr30 | Mercado | 68 / 68 | 4.291,10 | 610,04 | 1.6668 | 1.683,42 | 3.932,70 | 545,08 | 1.594 | 1.757,34 |
| retr30 | Híbrido actual | 64 / 68 | 3.200,96 | 610,04 | 1.4978 | 1.913,68 | 2.873,92 | 545,08 | 1.4349 | 1.985,36 |
| retr30 | Límite real | 68 / 68 | 5.190,10 | 215,04 | 1.8049 | 1.331,42 | 4.926,20 | 166,08 | 1.7475 | 1.385,34 |

## 3. Decomposición: selección de fills vs precio

| Variante | Mercado | Puente mismo fill | Límite real | Selección (puente−mercado) | Precio (límite−puente) | Límite−mercado |
|---|---:|---:|---:|---:|---:|---:|
| 0,33 | 6.429,92 | 6.729,34 | 7.219,34 | 299,42 | 490,00 | 789,42 |
| 0,34 | 6.268,62 | 6.171,52 | 6.172,02 | -97,10 | 0,50 | -96,60 |
| retr30 | 4.291,10 | 4.291,10 | 5.190,10 | 0,00 | 899,00 | 899,00 |

El puente no es una recomendación: es la identidad que permite leer si el límite gana por llenar señales que el híbrido descarta o por obtener mejor precio en los mismos fills.

## 4. Calibración

| Variante | Mercado 1× | Híbrido 1× | Límite 1× | OOS híbrido | OOS límite | No-fill híbrido | No-fill límite |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0,33 | 6.429,92 | 4.406,18 | 7.219,34 | 509,28 | 97,28 | 7 | 2 |
| 0,34 | 6.268,62 | 3.748,36 | 6.172,02 | 543,30 | -145,70 | 8 | 3 |
| retr30 | 4.291,10 | 3.200,96 | 5.190,10 | 610,04 | 215,04 | 4 | 0 |

Anclas: 0,33 mercado 6.429,92 / 72; híbrido 4.406,18 / 65; límite 7.219,34 / 70. 0,34: 6.268,62 / 73; 3.748,36 / 65; 6.172,02 / 70. `retr30`: 4.291,10 / 68; 3.200,96 / 64. El modelo límite de 0,33/0,34 se calibró previamente contra los 145 trades `next_open`: 143/145 exactos y 2/145 tolerados a 1,00 USD. `retr30` no tenía ancla límite previa: se midió con el mismo motor.

## 5. Lectura

- **0,33:** límite real 7.219,34 vs mercado 6.429,92. El puente mismo fill vale 6.729,34: la selección aporta 299,42 y el precio aporta 490,00.
- **0,34:** límite real 6.172,02 vs mercado 6.268,62. El puente mismo fill vale 6.171,52: la selección aporta -97,10 y el precio aporta 0,50.
- **retr30:** límite real 5.190,10 vs mercado 4.291,10. El puente mismo fill vale 4.291,10: la selección aporta 0,00 y el precio aporta 899,00.

- **Mercado vs híbrido:** el OOS coincide en las tres variantes porque los no-fills del haircut actual están todos en W1–W4. La diferencia de total es P&L in-sample recuperado por asumir fill de mercado; no es una mejora de OOS.
- **Límite real:** gana total en 0,33 (+789,42 vs mercado) y `retr30` (+899,00), pero pierde OOS (−412,00 y −395,00); en 0,34 pierde total (−96,60) y OOS (−689,00). El puente muestra que 0,33 mezcla +299,42 de selección y +490,00 de precio; `retr30` es +899,00 de precio; 0,34 es −97,10 de selección y +0,50 de precio.
- **2×:** 0,33 límite OOS 49,06; 0,34 −197,90; `retr30` 166,08. El límite no es robusto en OOS a 2×.
- **Veredicto:** ningún tipo de orden domina. Mercado/híbrido conservan el OOS; el límite maximiza total in-sample en 0,33 y `retr30` pero no mejora OOS. No promover el límite por su total; 0,34 no es defendible.

## 6. Limitaciones

- OHLC 1m, no ticks: el toque de mecha cuenta; no se modelan cola, prioridad ni parciales.
- Es un reprecio trade a trade de las señales existentes; no re-ejecuta la estrategia completa ni aplica `max_trades_per_day`, cooldown, solapamiento o límites diarios.
- Qty/stop/target fijos desde el trade original; no se re-dimensiona al cambiar el precio de entrada.
- W5/W6 no es un holdout limpio: se usó en la selección de la vecindad. Los OOS son descriptivos.
- El 2× es un overlay determinista de coste, no una muestra independiente.
- No se ejecutó forward/LIVE; H1 sellado; no se tocó config, DB, órdenes ni el proceso 8765.

## 7. Reproducción

```bash
python reports/order_type_ledger_20261203/order_type_ledger_20261203.py
```

Evidencia: `order_type_ledger_20261203.json` y `order_type_ledger_20261203.log`.
