# Veredicto de rentabilidad — config viva 8765 vs original

**Fecha:** 2026-12-04  
**Estado:** corregido. Reemplaza la versión anterior, que usaba un clasificador de fills armado en `entry_ts`.  
**Alcance:** solo lectura. No se modificó `profiles/live_8765/config.json`, no se reinició el proceso 8765 (PID 16016), no se abrió su DB, no se llamó a su API, no se enviaron órdenes, no se tocó el forward y no se accedió al holdout H1.

**Fuentes:** `reports/comparacion_viva_vs_original_raw_20261204/INFORME_COMPARACION.md` (informe completo), `TABLAS.md` (tablas), `resultados_comparacion.json` (métricas), `raw_resultados_comparacion.json` (trades crudos) y `data/real/bars_mnq_nq_es_1m.csv` (velas raw, SHA-256 `1cc455e9…0af8a`).

---

## 1. Veredicto

**No se puede afirmar que la config viva sea más rentable que la original; tampoco que sea menos rentable.** El punto estimado favorece a la viva en el ledger común `next_open`, pero la diferencia no es significativa.

| `next_open`, 362 sesiones | Viva 8765 | Original | Δ |
|---|---:|---:|---:|
| Trades | 72 | 38 | +34 |
| Neto | **+1.481,62** | **+661,44** | **+820,18** |
| PF | 1,17 | 1,13 | +0,04 |
| DD | 2.054,46 | **1.967,82** | +86,64 |
| Win rate | **47,22 %** | 31,58 % | +15,64 pp |
| OOS W5+W6 | **−668,00** | −1.895,44 | +1.227,44 |
| Fuera de W4 | **−1.120,36** | −1.372,68 | +252,32 |
| Bootstrap viva−original | — | — | **+820,18; IC95 [−3.646,70; +5.451,06]; p = 0,7266** |

La config nativa de la viva, con fill `signal_price`, marca **+4.550,66**; no es comparable con el `next_open` de la original. El paso de `signal_price` a `next_open` vale **+3.069,04**; mide el supuesto de fill, no alpha.

**Lectura:** la viva tiene mejor PF, win rate, expectancy, OOS y resultado fuera de W4; la original tiene mejor drawdown (1.967,82 vs 2.054,46). Ninguna es una ganadora validada. El IC cruza cero y la muestra es pequeña.

---

## 2. Corrección que invalida el veredicto anterior

El clasificador anterior empezaba en `entry_ts`, la vela del fill del modelo `next_open`. Eso convertía en “no-fill” a trades cuyo nivel **ya se había tocado entre `trigger_ts` y `entry_ts`**. Con las velas raw, los 9 trades de la viva y el único de la original tocaron su nivel antes del entry.

| Variante | No-fills desde `entry_ts` | P&L | No-fills desde `trigger_ts` | P&L |
|---|---:|---:|---:|---:|
| Viva 8c | 9 | +2.287,86 | **0** | **0,00** |
| Original | 1 | −8,70 | **0** | **0,00** |

La identidad `1.481,62 − 2.287,86 = −806,24` es aritméticamente exacta, pero **no es un ledger ejecutable**: es un haircut post-entry. Lo mismo ocurre con `661,44 − (−8,70) = 670,14`. El primario corregido arma el toque en `trigger_ts` y deja **0 no-fills en las 15 variantes**; `exec` coincide con `next_open`.

Por eso quedan retiradas como conclusión principal:

- “La viva es peor porque tiene 9 no-fills”.
- “La viva pierde −806,24 frente a la original”.
- “El p y el IC del ledger ejecutable antiguo”.
- “La original gana +670,14 en el ledger ejecutable”.

El haircut antiguo se conserva solo como auditoría en `TABLAS.md`; no se usa para decidir.

---

## 3. Comparación por ventana y concentración

| Ventana | Original neto | Viva neto | Retr33 neto |
|---|---:|---:|---:|
| W1 | +364,82 | +359,88 | +2.284,08 |
| W2 | +268,40 | +71,48 | +303,20 |
| W3 | −110,46 | −883,72 | −804,48 |
| W4 | +2.034,12 | +2.601,98 | +4.137,84 |
| W5 | −1.036,52 | −376,06 | +506,60 |
| W6 | −858,92 | −291,94 | +2,68 |
| **Total** | **+661,44** | **+1.481,62** | **+6.429,92** |

- **OOS W5+W6:** original **−1.895,44**; viva **−668,00**; retr33 **+509,28**.
- **Ex-W4:** original **−1.372,68**; viva **−1.120,36**; retr33 **+2.292,08**.
- **W4 / neto:** original 307,53 %; viva 175,62 %; retr33 **64,35 %**; retr34 55,28 %; retr30 83,56 %; P1 98,41 %; TP3 73,66 %.

La viva es menos mala que la original en OOS y ex-W4, pero sigue negativa. Retr33 es el único con OOS positivo; W5/W6 se usaron para elegir la vecindad, así que no es un holdout limpio.

---

## 4. Mejoras priorizadas

Ledger común `next_open`, 1×, mismo instrumento/periodo/coste. Son cifras de esta muestra, no una promesa forward.

1. **`or_retracement_pct` 0,382 → 0,33**, resto igual: **+6.429,92**, Δ **+4.948,30** vs viva; OOS **+509,28**; W4 **64,35 %**; ex-W4 **+2.292,08**; PF 1,96; DD 1.438,12. Es la mejor candidata, pero 0,34 queda a +161,30 y no tiene forward; no se midió un contraste directo corregido. **No aplicar en producción.**
2. **0,34:** +6.268,62; OOS +543,30; W4 55,28 %; ex-W4 +2.803,34. Alternativa de robustez; no primaria.
3. **0,30:** +4.291,10; OOS +610,04; W4 83,56 %; ex-W4 +705,32. W4 >70; fallback, no primaria.
4. **TP 2,0 → 3,0:** +3.518,16; OOS +1,00; W4 73,66 %; ex-W4 +926,68. No supera a 0,33/0,34.
5. **P1 (validez 150 → 210, retest 12 → 24):** +1.992,26; OOS **−1.875,44**; W4 98,41 %; ex-W4 +31,66. No recomendar.
6. **Entrada `or_retracement`/`touch` → `or_mid`/`close`:** +118,06; OOS −2.075,00; ex-W4 −1.605,42. Diagnóstico, no mejora suficiente.
7. **5 contratos:** +1.500,24; OOS −627,26; ex-W4 −1.101,74. Overlay de riesgo, no alpha.

**Bootstrap nominal:** retr33 − original **+5.768,48**, IC95 [972,55; 10.678,09], p **0,0200**; retr33 − viva **+4.948,30**, IC95 [1.946,41; 8.144,61], p **0,0002**; P1 − original **+1.330,82**, IC95 [−575,46; 3.694,42], p **0,2214**. Sin corrección de multiplicidad ni forward.

**No justificado por la evidencia:** combinar 0,33 con TP3/P1/sizing, trailing/break-even, filtrar solo W4, “quitar no-fills” (son 0), subir a 10 contratos (+62,52 en `next_open`), usar `signal_price` como prueba de rentabilidad, abrir H1 o reutilizar la Gate 2 anterior.

---

## 5. Recomendación

1. **No cambiar el 8765 ni su config.** No hay evidencia de superioridad ni de inferioridad.
2. **No usar el −806,24 ni el p del ledger antiguo como veredicto ejecutable.** Son el haircut `entry_ts`; los niveles se tocaron en el trigger.
3. **La comparación honesta es `next_open`:** viva +1.481,62 vs original +661,44; Δ +820,18; p 0,7266; IC cruza cero.
4. **Primer cambio propuesto, no aplicado:** preparar **0,33** para un **nuevo pre-registro/forward**, no para la Gate 2 anterior. La Gate 2 anterior quedó invalidada por el cambio de clasificador; 0,34 es la alternativa de robustez.
5. **No promover** P1, TP3, entrada original ni 5c como mejora de rentabilidad. No abrir H1. Ninguna variante tiene forward válido.

---

## 6. Aislamiento y límites

- **8765:** PID 16016, `127.0.0.1:8765`; `profiles/live_8765/config.json` SHA-256 `1b981d…f81c`; no se escribió, reinició ni consultó.
- **Config original:** SHA-256 `55d898…353c`; no se tocó.
- **Pre-registro:** no se modificó; la Gate 2 vigente no se ejecutó.
- **Datos:** 154.050 velas MNQ raw, 362 sesiones, `2025-01-10..2026-06-30`; H1 sellado.
- **Auditoría reproducible:** `reports/comparacion_viva_vs_original_raw_20261204/auditar_publicacion_20261204.py` relee los raw, reconstruye `TABLAS.md` y verifica las cifras del informe y de este veredicto; termina con exit 0, 0 no-fills primarios y 0 cifras huérfanas.
- **Limitaciones:** in-sample para elegir 0,28–0,34; 38 trades originales y 72 viva; W4 concentra el resultado; no hay tick/cola/parciales; no hay forward real. El 0,33 no tiene forward y la Gate 2 anterior requiere un pre-registro nuevo.

**Conclusión:** veredicto **no concluyente**. El punto estimado favorece a la viva en `next_open` (+820,18) y en OOS, pero sin significación; la original no está validada. La única mejora con evidencia suficientemente fuerte como para justificar un nuevo pre-registro es **0,33**, no un cambio inmediato de producción.
