# Pre-registro — ORB actual en MNQ, NQ y ES con el filtro de hora (b)

**Fecha:** 2026-12-13  
**Estado:** sellado antes de medir.  
**Estudio previo:** `var/filtro_hora/PREREGISTRO_FILTRO_HORA_20261213.md`, sha256 `6e34ae9523bfe6b84578e9674538463eccfce4c7bda871f3af4407f76ace0dd4`.

## 0. Regla de pre-registro

Este documento fija la pregunta, los datos, la configuración, los costes, las métricas y la puerta antes de ejecutar el motor. Cualquier cambio sustantivo exige un pre-registro nuevo y un resultado nuevo. No se re-elege la horquilla ni se ajusta ningún parámetro por instrumento.

La regla de hora queda **congelada** tal como salió del ajuste anterior:

- **(b) 13:00–15:00 ET**, aplicada a la hora de la vela de señal.
- La hora de entrada es la hora ET de `entry_ts - 60`, la vela de 1 minuto que genera la señal; la entrada se ejecuta al open de la vela siguiente. Es la misma definición del estudio previo.
- No se prueba (a), no se prueba otra horquilla y no se cambia la regla si el resultado no gusta.

## 1. Pregunta

¿La misma estrategia ORB del perfil actual, aplicada a MNQ, NQ y ES, produce suficiente muestra y mantiene el filtro (b) por encima del baseline sin filtro?

La pregunta tiene dos partes y las dos deben cumplirse:

1. **Muestra:** el conjunto filtrado alcanza **40 operaciones por año**.
2. **Edge:** el PF neto del conjunto filtrado supera el PF neto del baseline del mismo conjunto.

Si falla la muestra, el veredicto es **falta de muestra; no aprobado**, aunque el PF sea mayor. Si falla el PF, el veredicto es **filtro no confirmado; ruido**.

## 2. Datos

- Archivo: `data/real/bars_mnq_nq_es_1m_2023_2026.csv`.
- sha256 esperado: `871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87`.
- Ventana: **2023-01-10 → 2026-06-30**, ambos inclusive.
- Series: `adjusted`, `exclude_roll_sessions=true`, como el perfil actual.
- Sesiones evaluadas esperadas: **856** (870 sesiones del CSV menos 14 de roll).
- No se lee ni se usa ninguna barra desde **2026-07-01**. El holdout H1 queda intacto.
- Cada sesión debe tener las tres series alineadas y el Opening Range 09:00–10:00 completo. Si falta una sesión o una barra, el estudio se detiene; no se rellena ni se recorta.

## 3. Instrumentos y mapeo de la misma regla

La regla es la misma clase `ORBStrategy`, con los mismos parámetros del perfil actual. Solo cambia el contrato ejecutado y el mapeo primario/comparación que exige el SMT:

| Ejecución | Primario (ORB y niveles) | Comparación (SMT) | Por qué |
|---|---|---|---|
| **MNQ** | NQ | ES | Perfil actual: niveles en NQ, ejecución en MNQ. |
| **NQ** | NQ | ES | Mismo primario; solo cambia el contrato ejecutado. |
| **ES** | ES | NQ | El ORB y los niveles se construyen en el instrumento ejecutado; el SMT compara ES con NQ. |

No se cambia ningún parámetro de estrategia, riesgo, ORB o SMT entre instrumentos. El mapeo ES↔NQ es la única adaptación y es de contrato, no de ajuste. No hay búsqueda de parámetros, ni por instrumento ni conjunta.

## 4. Configuración congelada

Base: `profiles/live_8765/config.json`, sha256 `7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514`.

Se conservan, entre otros:

- ORB 09:00–10:00 ET, `max_width_pct=1.2`.
- SMT activo, pivote 5, ventana 60 min, tolerancia 8 ticks, `min_break_ticks=2`, validez 120 min, `require_recovery=true`.
- Confirmación 15m, cierre de ruptura obligatorio, buffer 2 ticks, rango mínimo 10 ticks, validez de setup 210 min.
- Entrada `or_retracement` 38.2 %, tolerancia de retesteo 24 ticks, recuperación obligatoria, trigger `touch`.
- Stop estructural, buffer 4 ticks, ATR 14/1.2, `tp_rr=2.0`, profundidad estructural 3.
- Riesgo: capital 25.000 USD, 2 % por operación, pérdida diaria 6 %, 5 operaciones/día, una posición, máximo 15 contratos, stop máximo 350 ticks, ventana 09:00–15:45, cierre 15:55, cooldown 5 min.

Cambios permitidos y documentados, solo de ejecución:

- `instrument`, `reference_symbol` y `comparison_symbol` según la tabla anterior.
- `execution.tick_value`, `execution.point_value` y `execution.commission_per_contract_side` según el instrumento.
- `execution.fill_model="next_open"` para cero look-ahead, `slippage_ticks=1`, `max_slippage_ticks=4`, sin fills parciales.
- `feed` fijado al CSV y a la ventana.

Ningún cambio de estrategia, riesgo, ORB o SMT. El script comprueba que el resto del perfil es idéntico al vivo.

## 5. Costes

Comisión **por contrato y lado**, all-in. Slippage **1 tick por lado**. La comisión se cobra ida y vuelta en cada operación.

| Instrumento | Tick | Valor del tick | Valor del punto | Comisión/lado | Origen |
|---|---:|---:|---:|---:|---|
| MNQ | 0,25 | 0,50 USD | 2,00 USD | 0,94 USD | Estudio previo de hora y tarifa all-in de la casa para MNQ. |
| NQ | 0,25 | 5,00 USD | 20,00 USD | 2,57 USD | Tarifa all-in estándar de la casa (Tradovate, 2026-12-07); no está en el repo. |
| ES | 0,25 | 12,50 USD | 50,00 USD | 2,57 USD | Tarifa all-in estándar de la casa (Tradovate, 2026-12-07); no está en el repo. |

Fuente de las tarifas NQ/ES: `https://info.tradovate.com/pricing/commissions`, consultada el 2026-12-13; la tabla indica all-in NQ 2,57 USD y ES 2,57 USD por contrato y lado. El repo solo contiene la comisión de MNQ (0,62 en la config viva, solo comisión) y el estudio previo usó 0,94 all-in para MNQ. No se inventa una comisión inferior para NQ/ES.

Si la tarifa real del bróker del usuario difiere, el resultado en USD cambia; el PF neto y la muestra no se re-eligen por eso. La tabla deja el supuesto explícito.

## 6. Ejecución

- Entrada al **open de la vela siguiente** a la señal, con 1 tick de deslizamiento adverso por lado.
- Stop y objetivo según la estrategia; el fill de stop/objetivo incorpora 1 tick adverso. En gaps se usa el open, como el motor actual.
- Cierre de sesión a las 15:55 ET con 1 tick adverso.
- Sin fills parciales, sin latencia variable, sin libro de órdenes.
- `fees = comisión/lado × 2 × contratos`; `neto = bruto_antes_de_slippage − slippage − fees`.
- `PnL bruto` es antes de slippage y comisiones; `slippage` y `costos` se restan para obtener el neto.

## 7. Métricas

Por instrumento, por año (2023, 2024, 2025, 2026 hasta junio) y total; y para el conjunto:

- operaciones;
- ganadoras (neto > 0);
- PF bruto (bruto antes de slippage y fees);
- PF neto (neto después de slippage y fees);
- neto en USD;
- DD máxima en R sobre la curva de R neto ordenada por salida;
- R medio (neto / riesgo efectivo).

También se reportan los mismos cortes con el filtro (b) aplicado.

El conjunto se presenta de dos formas, sin confundirlas:

1. **Conjunto bruto MNQ+NQ+ES:** suma de las tres corridas. El conteo sube, pero MNQ y NQ comparten señal y no son información nueva.
2. **Conjunto efectivo:** se colapsan las señales MNQ/NQ con el mismo `signal_id` (misma familia NQ); se conservan las señales ES. Es el conteo que decide la puerta de muestra.

Cada corrida usa su propio capital inicial de 25.000 USD y su propio sizing. El conjunto **no es un portfolio con capital compartido**, no modela límites de posición entre instrumentos y su DD en R no descuenta la correlación. Los USD se suman solo como suma de corridas independientes de capital.

## 8. Correlación — riesgo explícito

MNQ y NQ son el mismo índice y comparten la misma señal; ES es otro índice, pero muy correlacionado con NQ. Por tanto:

- El conteo bruto de tres instrumentos **no** es tres veces la información.
- NQ no aporta señales nuevas frente a MNQ; solo cambia el contrato y el valor del tick.
- ES aporta un ORB distinto, pero comparte el régimen de mercado y el shock de índices.
- La muestra efectiva es, como máximo, MNQ + ES; la información independiente es menor que esa suma.
- El DD conjunto en R es optimista si las operaciones coinciden en el tiempo.

La puerta usa el conteo efectivo precisamente para no aprobar por triplicar el mismo hecho.

## 9. Puerta de decisión

Periodo: 2023-01-10 → 2026-06-30. Años = días naturales / 365,25. El umbral es **40 operaciones/año × años**; se calcula en el script y se escribe en el informe.

Sea `N_eff` el número de operaciones del conjunto efectivo con el filtro (b), y `PF_eff` su PF neto. Sea `PF_base` el PF neto del baseline del mismo conjunto efectivo.

| Condición | Veredicto |
|---|---|
| `N_eff >= 40 × años` y `PF_eff > PF_base` | **Filtro aprobado con la muestra disponible** |
| `N_eff < 40 × años` | **Falta de muestra; no aprobado** |
| `N_eff` suficiente y `PF_eff <= PF_base` | **Filtro no confirmado; ruido** |

Si el conteo bruto supera 40/año pero el efectivo no, el veredicto es **falta de muestra**; el bruto se reporta como dato descriptivo, no como aprobación.

No se aprueba por PF alto con muestra corta. No se cambia la horquilla si falla. La regla se queda en el cajón.

## 10. Tabla final

La tabla final se hace sobre el brazo que sobreviva:

- si el filtro aprueba, conjunto efectivo filtrado;
- si no aprueba, baseline del conjunto efectivo.

Filas: ganadoras primero y perdedoras después, agrupadas por hora de entrada, con hora de salida, duración, PnL bruto, slippage, costos y neto. Se añaden totales por bloque. La tabla es del conjunto, no de una muestra independiente.

## 11. Verificación e integridad

- Verificador independiente en `var/orb_nq_es/verify_orb_nq_es.py`: reconstruye cada operación desde las barras, comprueba entrada al open siguiente, stop/objetivo/cierre, slippage, fees, neto, PF, DD en R, filtros por hora y conteo efectivo; y contrasta el informe con el JSON.
- Tests en `tests/test_orb_nq_es_20261213.py`; deben pasar con comando y resultado.
- Hashes de entrada, configuración y datos; `sha256sum -c` del bundle.
- No se toca `profiles/live_8765/config.json`, el motor, la DB, el 8765 ni la prueba limpia. No hay commits.
- El holdout 2026-07+ no se abre. El estudio es retrospectivo, no forward ni LIVE.

## 12. Límites

- El filtro se seleccionó en un cohorte TP3 anterior; aquí se aplica al perfil actual TP2.0 sin re-elegirlo. Es una prueba de la regla congelada, no una segunda selección.
- El conjunto no es un portfolio; suma corridas con capital separado. La DD conjunta no es la DD de una cuenta única.
- MNQ/NQ duplican señal; ES está correlacionado. El conteo efectivo sigue siendo una cota optimista de información independiente.
- El motor usa velas de 1 minuto; no modela cola, latencia variable ni impacto. El slippage es fijo y acotado.
- Un resultado positivo no prueba una ventaja duradera; uno negativo no descarta la regla para siempre. Solo dice si hay muestra y edge con estos datos.
