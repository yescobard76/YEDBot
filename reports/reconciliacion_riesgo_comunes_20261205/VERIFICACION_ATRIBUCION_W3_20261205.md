# Verificación de la atribución del +114,24 de W3

**Fecha:** 2026-12-05  
**Naturaleza:** solo lectura sobre artefactos ya sellados. No se ejecutó ningún motor, no se abrió la DB, no se llamó a la API y no se tocó el 8765.  
**Fuentes:** `RUN_CANDIDATO_3CLAVES_20261205.json`, `RECONCILIACION_RIESGO_COMUNES.json` y el ledger `reports/comparacion_viva_vs_original_raw_20261204/raw_resultados_comparacion.json` (`2514106259affc1d…`, verificado).  
**Script:** `scripts/verify_atribucion_w3_20261205.py` (exit 0 si todas las comprobaciones verificables pasan).

---

## 1. Resultado en una línea

**La atribución es correcta a nivel de ventana y de brazo M3, pero no es verificable trade a trade en el brazo real:** el JSON de la corrida no guarda la lista de trades. Las cinco ventanas distintas de W3 coinciden **al céntimo**, W3 difiere exactamente **+114,24**, y el brazo M3 se reconstruye **trade a trade** desde el ledger con coincidencia exacta en 43/29, neto, DD, riesgo y ventanas.

---

## 2. Comparación por ventana

| Ventana | M3 contrafactual | Corrida real | Δ | Trades M3/real |
|---|---:|---:|---:|---:|
| W1 | 1.050,16 | 1.050,16 | 0,00 | 8/8 |
| W2 | −52,88 | −52,88 | 0,00 | 6/6 |
| **W3** | **−880,18** | **−765,94** | **+114,24** | **15/15** |
| W4 | 2.303,90 | 2.303,90 | 0,00 | 8/8 |
| W5 | −139,24 | −139,24 | 0,00 | 1/1 |
| W6 | −542,42 | −542,42 | 0,00 | 5/5 |
| **Total** | **1.739,34** | **1.853,58** | **+114,24** | **43/43** |

Identidades comprobadas:

- `1.481,62 + 257,72 = 1.739,34` (selección M3)
- `1.739,34 + 114,24 = 1.853,58` (corrida real)
- `371,96 = 257,72 + 114,24` (Δneto del candidato)
- `2.054,46 − 241,94 = 1.812,52`; `1.812,52 − 114,24 = 1.698,28` (ΔDD espejo)
- OOS W5+W6: **−681,66** en ambos brazos, **6 trades** en ambos.
- W4 share: **132,46 %** del contrafactual → **124,29 %** de la corrida real.
- Ex-W4: **−564,56** → **−450,32** (Δ +114,24).

---

## 3. Reconstrucción trade a trade del brazo M3

Aplicando la regla real del motor —`stop_ticks / ((orb_high − orb_low) / 0,25) >= 0,25`, frontera inclusiva— a los 72 trades del ledger:

| Concepto | Reconstruido | JSON `min_stop_or.selected` |
|---|---:|---:|
| Trades aceptados | **43** | 43 |
| Trades rechazados | **29** | 29 |
| Neto (qty tope 5) | **1.739,34** | 1.739,34 |
| DD | **1.812,52** | 1.812,52 |
| W1 / W2 / W3 | 1.050,16 / −52,88 / **−880,18** | idénticos |
| W4 / W5 / W6 | 2.303,90 / −139,24 / −542,42 | idénticos |
| Riesgo máximo | **1,488 %** | 1,488 % |
| Ops > 1 % | **9** | 9 |
| Peor pérdida | **−371,20** | −371,20 |
| Qty total | **84** | 84 |

Frontera: máximo ratio rechazado `< 0,25` y mínimo aceptado `>= 0,25` (sin empates dudosos). Los 29 rechazados suman **−257,72**; en W3 solo suman **−3,54**, así que la selección M3 explica **+3,54** del W3 y **no** los +114,24.

**Conclusión parcial:** el brazo M3 está verificado trade a trade; su W3 es −880,18 y su composición es la de los 43 trades aceptados.

---

## 4. Qué es y qué no es el +114,24

- **No es sizing:** ambos brazos usan `max_contracts=5` y el qty máximo realizado es 5 en los dos. No hay trade re-dimensionado.
- **No es precio/fill:** ambos usan `next_open`, mismo feed y mismo coste.
- **No es el filtro M3:** el filtro, aplicado a los 72, deja W3 en −880,18; el residuo de selección en W3 es +3,54.
- **Sí es sustitución de slot:** W3 tiene **15 trades en ambos brazos**. Al rechazar una señal estrecha, el motor libera el slot y toma otra señal que el contrafactual no podía ver; el resultado neto de esa sustitución es **+114,24**. Es exactamente el efecto que la aritmética declara no modelar (`counterfactuals.limits[0]`).

---

## 5. Límite de trazabilidad (hallazgo)

El JSON de la corrida es **agregado por ventana**: no contiene `trades` en ningún nivel. El runner (`scripts/run_candidato_3claves_20261205.py`, función `arm`) aplana los trades para calcular métricas y después **descarta la lista** antes de escribir el payload. Por tanto:

- el +114,24 está **atribuido a W3 por diferencia**, no a un `signal_id` concreto;
- no se puede demostrar desde el artefacto sellado qué señal sustituyó a cuál, solo que hubo una sustitución 1:1 (mismo número de trades, distinto neto);
- esto **no invalida** la cifra ni la comparación, pero sí impide auditar la sustitución sin volver a correr el motor.

**Remedio obligatorio para M2:** el run de M2 debe persistir un array `trades` con `signal_id`, `entry_ts`, `day_slot_index`, `qty`, `fill_eff`, `stop`, `exit_price`, `exit_reason`, `pnl`, `risk_amount` y marca de sustitución. Sin ese volcado, E6 no se puede evaluar y el run no debe aceptarse.

---

## 6. Veredicto

| Nivel | Estado |
|---|---|
| Cinco ventanas no-W3 idénticas al céntimo | **OK** |
| W3: −880,18 → −765,94 = +114,24 | **OK** |
| Totales, OOS, ex-W4, W4 share, ΔDD | **OK** |
| Brazo M3 reconstruido trade a trade (43/29, neto, DD, riesgo) | **OK** |
| Brazo real trade a trade | **NO VERIFICABLE** (el JSON no guarda trades) |

La atribución documental es correcta; la única afirmación que no se puede sostener con el artefacto actual es *qué trade* produjo el +114,24. Queda registrado como límite, no como error de cifra.
