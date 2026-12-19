# Módulo de aprendizaje ORB — informe

**Fecha:** 2026-12-14.
**Estado:** **ARCHIVADO**. El modelo no bate al tonto. No se monta modo sombra.
**Regla de base:** el módulo es solo observación. No toca el motor, ni la config
sellada `bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c`, ni
`profiles/live_8765`, ni la base de datos. La mirada forward del `2027-06-14`
sigue intacta.

## 1. Inventario

Tabla `trades` de `profiles/live_8765/yedbot.db` (abierta en modo solo lectura):

| Dato | Valor |
|---|---|
| Operaciones totales | **298** |
| Config antigua `7061d5fd…` | 276, del 2023-01-11 al 2025-12-24 |
| Config sellada `bb8d…` | **22**, del 2025-12-26 al 2026-06-17 |
| Con features utilizables | **298 / 298** |
| Tipo de señal | 298 × `ORB+SMT+Retest`, todas `paper` en MNQ |
| Salidas | 158 stop, 84 objetivo, 56 cierre de sesión |
| Etiqueta `R neto > 0` | 128 sí / 170 no (**tasa base 42,95 %**) |
| R medio / mediano | +0,12 / −1,00 |
| Duración | mediana 57,5 min, máximo 4.162 min |

Campos por operación (columna o dentro de `meta`):

- **Hora de entrada**: `entry_ts`; hora y minuto ET derivables.
- **Día de la semana**: derivable de `entry_ts`.
- **Ancho del OR**: `meta.orb_high`, `orb_low`, `orb_mid` (ancho y ancho %).
- **Distancia del retesteo**: `meta.retest_distance_ticks`, más `breakout_ts`,
  `retest_ts`, `trigger_ts`.
- **Stop y objetivo**: `stop`, `target`, `meta.stop_ticks`, `meta.rr`,
  `meta.direct_stop_ticks`, `meta.sl_mode`, `meta.sl_buffer_ticks`.
- **Retardo de entrada**: `meta.entry_delay_min`.
- **Resultado**: `pnl`, `gross_pnl`, `fees`, `r_multiple`, `exit_reason`,
  `mfe_r`, `mae_r`, `mfe_usd`, `mae_usd`, `open_drawdown`.
- **Duración**: `duration_sec`.
- **Otros**: `qty`, `risk_amount`, `meta.planned_qty`, `planned_risk_amount`,
  `signal_entry`, `contract`, `expiry`, `meta.gap_stop`/`gap_target` (solo en
  algunas filas), `meta.config_sha256`.

Lo que **no** existe por operación:

- **ATR**: no se guarda. Se recalcula desde el CSV con el mismo código de
  indicadores del repo (`ATR14` Wilder sobre velas de 15m completas desde las
  09:00 ET hasta el `trigger_ts`). Los anchos del OR recalculados desde el CSV
  coinciden con los de la base en las 298 fechas, así que la serie es fiable.
- **Volatilidad del día**: no se guarda como campo. Se usa el ATR en la entrada
  y el ancho del OR. El rango total del día no se usa: incluye el futuro.

## 2. Congelado antes de entrenar

Pre-registro `reports/ml/preregistro_orb_20261214.json`, sellado con
`sha256 70164623e8541aabbec6f7c6469af0803f89b1a0609dab93dbb49079a2023f86`
(en `preregistro_orb_20261214.sha256`). Se escribió **antes** de entrenar.
También fija los hashes del extractor (`f834d6e0…`), del CSV de features
(`4ee45b0e…`), de la base (`768f6b70…`) y del CSV de barras (`871ca198…`).

Etiqueta: `label_r_positive` = 1 si `r_multiple > 0` (R neto, con costes).

Features congeladas (9, elegidas por mecanismo, no por resultado):

1. `direction_long`
2. `entry_minute_et`
3. `weekday_mon`
4. `weekday_fri`
5. `log_or_width_ticks`
6. `log_retest_distance_ticks`
7. `log_stop_ticks`
8. `log_entry_delay_min`
9. `log_atr_over_or` (ATR14 al entrar / ancho del OR)

Ninguna feature usa datos posteriores al cierre de la vela de trigger.
Resultado, duración, MFE/MAE y rango del día quedan fuera a propósito.

## 3. Validación

Walk-forward por semestres, ventana expansiva. Se entrena solo con operaciones
anteriores al primer trade del bloque y se predice el bloque. Nada de validación
cruzada aleatoria.

Modelo: regresión logística con L2 fijo (`λ = 1,0`), estandarización con la
media y desviación del tramo de entrenamiento, sin búsqueda de hiperparámetros.
Tonto: probabilidad constante igual a la tasa base del entrenamiento.

| Bloque | Entrena | Test | Tasa test | AUC | Brier modelo | Brier tonto |
|---|---|---|---|---|---|---|
| 2024-H1 | 112 | 62 | 0,371 | 0,465 | 0,307 | 0,241 |
| 2024-H2 | 174 | 39 | 0,436 | 0,436 | 0,289 | 0,246 |
| 2025-H1 | 213 | 31 | 0,419 | 0,483 | 0,252 | 0,244 |
| 2025-H2 | 244 | 34 | 0,500 | 0,689 | 0,233 | 0,255 |
| 2026-H1 | 278 | 20 | 0,350 | 0,758 | 0,211 | 0,235 |

2026 sí entra en el entrenamiento: el modelo no decide operaciones reales. Lo
que no se toca con 2026 es la config sellada ni la compuerta forward.

## 4. ¿Bate al tonto?

**No.**

- AUC fuera de muestra agrupada: **0,5179**, IC95 % **[0,4344; 0,5990]**. El
  intervalo contiene 0,50: indistinguible del azar.
- Brier modelo **0,2702** frente a Brier tonto **0,2443**. Brier skill
  **−0,106**: el modelo es **peor** que decir siempre la tasa base.
- Acierto de lado (p > 0,5): 52,2 %, con una tasa base en test de 41,4 %.
  Acierta casi todo diciendo "no" y aun así pierde en Brier.
- El 20 % con mayor probabilidad deja **−0,09 R** de media; el resto, **+0,11 R**.
  Ordena al revés.
- Solo **2 de 5** bloques superan AUC 0,50. Los dos buenos (0,689 y 0,758) son
  los más pequeños (34 y 20 operaciones): ruido, no señal.

Esto era lo esperable con 298 operaciones. Con ese tamaño, el IC95 % del AUC
tiene unos ±0,12 de ancho y una mejoría real tendría que ser grande para verse.
No aparece.

## 5. Conclusión

El módulo se archiva: con 298 operaciones y estas 9 features, el modelo no bate
al tonto (AUC 0,518, Brier peor) y no se monta modo sombra.

## 6. Puntuación en 2027 (escrita y en espera, no activa)

Queda escrito en el pre-registro. Se aplica solo si algún día se reviviera con
un pre-registro nuevo:

- **Qué se compara con qué**: para cada señal real del ORB con config `bb8d…`,
  la probabilidad que emita el módulo en sombra se guarda junto a la operación.
  En 2027 se compara el Brier y el AUC de esas probabilidades contra el tonto
  que siempre predice la tasa base de 2026.
- **Muestra**: operaciones nuevas desde el corte `2026-12-14T03:50:00Z` hasta
  `2027-06-14T23:59:59Z`, con la misma regla del pre-registro forward
  (`rowid > legacy_rowid_max` y `meta.config_sha256 == bb8d…`).
- **Mínimo**: 40 operaciones. Menos de 40, NO CONCLUYENTE.
- **PASS**: AUC ≥ 0,60 y Brier skill ≥ 0,02. **FAIL**: AUC ≤ 0,55 o skill ≤ 0.
  Otro resultado: WATCH, sin activar.
- **Activación**: el módulo **no se activa en vivo** sin autorización expresa de
  Escobar y sin un pre-registro nuevo y sellado. La predicción no participa en
  ninguna decisión de la estrategia.
- Esta puntuación **no sustituye ni modifica** la compuerta forward del
  `2027-06-14`. Son dos lecturas separadas.

## 7. Ficheros

- `reports/ml/extract_features_orb.py` — extrae features (base y CSV en solo lectura).
- `reports/ml/features_orb.csv` — 298 filas, features y etiqueta.
- `reports/ml/features_orb_manifest.json` — hashes y recuentos.
- `reports/ml/preregistro_orb_20261214.json` + `.sha256` — pre-registro sellado.
- `reports/ml/train_walkforward_orb.py` — validación walk-forward.
- `reports/ml/walkforward_orb_results.json` — resultados por bloque.
- `reports/ml/write_preregistro_orb.py` — genera el pre-registro desde el manifiesto.

## 8. Lo que faltaría

Nada que hacer sobre esta muestra. Si se quiere reabrir: más operaciones nuevas
(la compuerta forward las va a producir) o ideas distintas, con un pre-registro
nuevo. Repetir features sobre estas 298 es overfitting.
