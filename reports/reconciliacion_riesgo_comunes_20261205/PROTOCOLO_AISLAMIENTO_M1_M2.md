# Protocolo de aislamiento de M1 y M2 — diseño, no ejecución

**Fecha:** 2026-12-05  
**Estado:** **diseño**. No implementa M1 ni M2, no ejecuta sus pruebas, no toca el 8765 y no usa el holdout.  
**Base:** `MEJORAS_PRIORIZADAS.md`, `CANDIDATO_PROXIMO.md` y `RUN_CANDIDATO_3CLAVES_20261205.md`.  
**Regla:** una palanca por corrida; ningún umbral se elige con los datos que lo evalúan.

---

## 1. Por qué la aritmética no basta

La corrida real del candidato config-only dio **1.853,58 / DD 1.698,28**, frente a **1.739,34 / DD 1.812,52** del contrafactual de M3. La diferencia (+114,24 / −114,24) está **toda en W3**: al rechazar una señal por `min_stop_or_ratio`, el motor libera el slot y puede tomar otra señal del mismo día. El contrafactual fijaba los 72 trades y no podía ver esa sustitución.

Eso invalida la aritmética para M1 y M2 por cuatro razones:

1. **Slots:** M1 descarta 41/72 señales; cada descarte libera un slot (máx. 3/día) y puede habilitar otra entrada. El efecto puede sumar o restar, y no está en el contrafactual.
2. **Camino:** stops, targets, gaps y cierres de sesión dependen de la barra; cambiar qty o selección cambia el camino y la equity.
3. **Compounding:** el sizing usa la equity corriente; M2 reduce qty tras fills peores y eso altera el presupuesto de las entradas siguientes.
4. **Umbral:** el barrido 4–48 de M1 no es monótono (8 = 2.518,52; 12 = 2.142,98; 32 = 2.500,64; 48 = 1.519,54). Un pico aislado no es una regla.

---

## 2. Hipótesis y falsabilidad

| Palanca | Hipótesis | Se falsa si |
|---|---|---|
| **M1** | Un límite de entrada a 8 ticks mejora neto y DD con slots reales y coste 2×, sin concentrar el resultado en W4 | El edge desaparece con slots reales, con 2×, o 8 es un pico aislado del barrido |
| **M2** | Dimensionar al fill mantiene el riesgo realizado ≤1,00 % y no degrada el OOS más allá del ruido pre-registrado | Solo reduce qty sin mejorar riesgo/DD, o el OOS cae más de 1 SE pre-registrada |

M1 es una hipótesis de **rentabilidad**; M2, de **riesgo**. No se promocionan juntas: primero cada una sola contra el control, después la combinación.

---

## 3. Implementación de motor requerida (antes de cualquier prueba)

### 3.1 M1 — límite de entrada

- Nueva clave `execution.max_entry_slippage_ticks: int = 0` (`0` = desactivado; default conserva el comportamiento actual).
- Solo aplica con `fill_model=next_open`; con `signal_price` es un no-op y la corrida se rechaza.
- Long: `limit = signal.entry_price + N × tick`. En la apertura siguiente, `fill = open + slippage_ticks × tick` (adverso). Si `fill > limit`, **no hay fill**; se cancela la orden, no se persigue el precio y la señal no se re-arma.
- Short: `limit = signal.entry_price − N × tick`; `fill = open − slippage_ticks × tick`; si `fill < limit`, no hay fill.
- El límite se evalúa sobre el **precio ejecutado con slippage**, no sobre el open crudo; así el modelo no se autoengaña.
- No hay fills parciales por límite. Stop y target no se mueven: siguen anclados a la geometría de la señal.
- El slot queda libre para una señal posterior del mismo día; eso es parte del efecto a medir, no un artefacto.
- Trazas obligatorias: `entry_limit`, `fill_status ∈ {filled, no_fill_limit}`, `signal_entry`, `open`, `slip`, `signal_id`, `day_slot_index`.

### 3.2 M2 — sizing al fill

- Nueva clave `risk.size_at_fill: bool = False`.
- La decisión de riesgo calcula el presupuesto `risk_budget = equity × risk_per_trade_pct / 100` y lo adjunta a la señal (`meta.risk_budget`), usando la equity **anterior** a la entrada (sin look-ahead).
- Tras conocer `fill`, `stop_ticks_fill = |fill − stop| / tick`; `qty = min(max_contracts, floor(risk_budget / (stop_ticks_fill × tick_value)))`.
- Si `qty < 1`, se cancela la entrada (`size_at_fill_zero`), no se abre con 1 contrato.
- `risk_amount = qty × stop_ticks_fill × tick_value`; se conservan `planned_qty` y `planned_risk_amount` en `meta`.
- Stop, target y fees por contrato no cambian; solo cambia el tamaño.
- Trazas: `planned_qty`, `qty`, `planned_risk_amount`, `risk_amount`, `realized_vs_planned`, `fill_status`.

### 3.3 Pruebas de no-regresión

1. Con `max_entry_slippage_ticks=0` y `size_at_fill=false`, el motor debe reproducir el control: **72 trades / 1.481,62 / DD 2.054,46 / OOS −668,00**.
2. Unitarias de M1: fill en el límite exacto, fill peor que el límite, gap que atraviesa el límite, lado corto, y reutilización del slot por una señal posterior.
3. Unitarias de M2: qty recalculada, qty cero, `planned` vs `realized`, y fees por contrato.
4. Test de equivalencia: M1=0 y M2=off deben dar el mismo resultado que el motor actual, trade a trade.

---

## 4. Matriz de pruebas de motor (desarrollo)

**Datos de decisión:** W1–W4. **W5–W6 quedan vistos y en cuarentena** (se reportan como diagnóstico, nunca para elegir umbral). **Coste:** 1× y 2× en cada brazo.

| Brazo | Config | Uso |
|---|---|---|
| `C0` | viva + `next_open` | Control |
| `M1-8` | C0 + límite 8 ticks | Primario de M1 |
| `M1-sweep` | C0 + límite 2,4,6,8,10,12,16,24,32,48 | Sensibilidad descriptiva |
| `M2` | C0 + `size_at_fill` | Primario de M2 |
| `M1+M2` | C0 + ambas | Interacción, solo si cada una pasa sola |
| `C3` | candidato config-only (M5+M3+M4) | Base secundaria; no mezclar con M1/M2 en la prueba primaria |

**M2 factorial (2×2):** `{next_open, signal_price} × {size at signal, size at fill}`. El contraste primario es `next_open + size at fill` − `next_open + size at signal`; el resto separa medición (M5) de sizing.

**Métricas por brazo y ventana:** neto, DD, DD %, PF, expectancy, peor pérdida, máx. riesgo/trade, ops >1 % y >2 %, fees, trades, qty máxima, `no_fill_limit`, `size_at_fill_zero`, P&L perdido por no-fill, **sustituciones de slot** (señal rechazada → trade posterior el mismo día), W4 share, max-window share y OOS visto.

---

## 5. Gates de desarrollo (para pasar a forward, no para promover)

Se fijan **antes** de mirar el resultado de la matriz.

| Gate | Criterio |
|---|---|
| **E0** | El control reproduce 72 / 1.481,62 / 2.054,46 / −668,00 y 362 sesiones |
| **E1** | M1-8: `net_1× > C0`, `DD_1× ≤ C0`, `net_2× > C0_2×` |
| **E2** | W4 share ≤70 %, max-window share ≤70 %, ex-W4 >0 |
| **E3** | Meseta: el delta a 6 y 10 ticks queda dentro de ±20 % del delta a 8; si 8 es un pico aislado, **no pasa** |
| **E4** | M2: riesgo máximo ≤1,00 %, 0 ops >1 %, peor pérdida mejor que C0, DD ≤ C0; neto no peor que C0 en más de 1 SE pre-registrada |
| **E5** | Con 2×: M1 y M2 mantienen neto >0 y no pierden más de 1 SE frente al control 2× |
| **E6** | M2 conserva la selección (mismas señales), salvo cancelaciones `size_at_fill_zero`, que se reportan |

**Multiplicidad:** el barrido M1 es descriptivo. Si se eligiera un umbral distinto de 8, se hace con bootstrap de máximo estadístico y se pre-registra en un documento nuevo; el 8 no se cambia por el resultado del barrido.

---

## 6. Exploratorio vs visto vs holdout limpio

| Fase | Datos | Uso | ¿Holdout? |
|---|---|---|---|
| Descubrimiento | W1–W4 | Exploratorio; de aquí salen hipótesis y umbrales | **No** |
| Visto | W5–W6 | Diagnóstico; se reporta, **no se ajusta** | **No**; ya usado en la reconciliación y en la corrida del candidato |
| Forward piloto | 742 sesiones nuevas | Integridad y futilidad; **no** eficacia | No (piloto) |
| Confirmatorio | N sesiones desde el inicio del forward | Test único, una sola vez | **Sí, limpio** (no visto durante el desarrollo) |

**Regla de cuarentena:** desde este documento, W5–W6 no se usan para elegir configuración, umbral ni brazo. Cualquier cifra de W5–W6 es “visto”, no OOS. El único OOS válido es el forward capturado después del lock.

---

## 7. Pre-registro forward

Un lock por palanca (M1 **o** M2), con control = viva + `next_open`, primario = Δneto por sesión, y estos campos:

```json
{
  "hypothesis": "M1-8 supera a C0 en neto sin empeorar DD ni concentración",
  "arm": "M1-8",
  "control": "C0",
  "primary": "delta_net_per_session",
  "alpha": 0.05,
  "pilot_sessions": 742,
  "confirmatory_sessions": null,
  "futility_threshold": null,
  "gates": ["G0", "G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8", "G9", "G10", "G11", "G12"],
  "freeze": {
    "config_sha256": null,
    "code_sha256": null,
    "dataset_sha256": null,
    "analysis_sha256": null
  },
  "no_extension": true,
  "no_threshold_changes": true
}
```

**Gates (semántica de G0–G12, umbrales sobre el brazo, no sobre R33):** neto >0; PF ≥1,10; OOS 1× y 2× (B5+B6) >0; DD 1× y 2× ≤2.000; B4 y bloque máximo ≤70 %; ex-B4 >0; ≥5/6 bloques positivos; ≥60 fills; conciliación 100 %; IC95 % inferior de Δneto(brazo−control) >0 con el alfa pre-registrado.

**Alfa:** una palanca → 0,05 bilateral; dos palancas → 0,025 cada una (Bonferroni). El barrido de umbrales no entra en el confirmatorio.

**Potencia:** no se reutiliza el 5.002 a ciegas. El memo `MEMO_POTENCIA_FORWARD_5002_2026-12-05.md` concluye que 5.002 sesiones (19,85 años) no es ejecutable tal como está y que el contraste decision-relevant (R33−viva) exige **602 sesiones** al efecto observado y **2.405** a la mitad. Para M1/M2 se calcula el MDE con la serie de sesiones de la matriz de motor, se pre-registra N para 80 % de potencia **a la mitad del efecto observado**, y no se amplía. El piloto de 742 solo puede parar por futilidad, con el umbral calibrado para falsa parada ≤12,2 % al efecto observado (o recalculado).

---

## 8. Secuencia

1. Implementar M1 y M2 tras flags, con defaults que preservan el motor actual.
2. Pasar E0 y las unitarias; cualquier desviación del control aborta.
3. Correr la matriz W1–W4 con 1× y 2×; congelar resultados y hashes.
4. Evaluar E1–E6 **una vez**. Si falla un gate, se para: no hay forward.
5. Escribir el lock con hashes y N; capturar el forward en paper, sin tocar el 8765.
6. Piloto 742 solo para integridad/futilidad; análisis final único a N; emitir un solo estado.

---

## 9. Qué no hace este protocolo

- No implementa M1 ni M2, no ejecuta la matriz y no produce cifras nuevas.
- No cambia la config viva, no reinicia el 8765 y no envía órdenes.
- No usa el holdout ni las sesiones posteriores al 2026-06-30.
- No autoriza promocionar el candidato config-only: su OOS sigue negativo y su riesgo máximo es 1,488 %.

---

## 10. Límites y riesgos

- El motor sigue usando barras de 1 minuto y reglas intrabar (`stop_loss_first`, slippage acotado); M1 añade un supuesto de no-fill que también es un modelo.
- El umbral 8 se eligió sobre la misma muestra; la meseta y el forward son la única defensa.
- M1 descarta 41/72 señales in-sample; con 31 trades, cualquier IC es ancho y el forward necesita ≥60 fills (G10).
- W4 concentra 75,28 % del neto de M1; si eso persiste, G6/G7 lo rechazan.
- El forward de 2.405 sesiones son ~9,5 años; la estacionariedad del edge es la hipótesis más fuerte y no se testea.
- El coste 2× es un estrés, no una TCA.
