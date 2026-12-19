# Módulo de aprendizaje ORB V2 — informe

**Fecha:** 2026-12-14.
**Estado:** **ARCHIVADO otra vez**. Con 651 operaciones y 7 años, el modelo **no
bate al tonto**. No se monta modo sombra.
**Coste del dato:** **26,58 USD**. Por debajo del tope de 60 USD.

No se tocó el motor, ni la config sellada
`bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c`, ni la base de
datos, ni el 8765. La mirada forward del `2027-06-14` sigue intacta. No hubo
commits ni push. La clave de API no se imprimió ni se escribió en ningún sitio.

## 1. Credenciales

Sí había clave, en la variable de entorno `DATABENTO_API_KEY` (32 caracteres).
No hay directorio de cliente `~/.databento/`. Se usó en el proceso, sin
mostrarla.

## 2. Coste exacto (`get_cost`, no cobra)

`ohlcv-1m`, dataset `GLBX.MDP3`, continuo `v.0`, de 2019-01-01 a 2026-01-01
(fin exclusivo: última vela 2025-12-31; no entra ninguna vela de 2026):

| Símbolo | Coste | Registros |
|---|---|---|
| MNQ.v.0 | 8,564689 USD | 2.345.986 |
| NQ.v.0 | 9,009567 USD | 2.467.844 |
| ES.v.0 | 9,009618 USD | 2.467.858 |
| **Total** | **26,583874 USD** | 0,41 GB facturables |

**Saldo:** la API pública no lo expone. `metadata.get_balance` y variantes
devuelven 404. El crédito solo se ve en el portal de Databento.

## 3. Descarga

`var/databento_historico/` con `manifest.json` (dataset, esquema, símbolo,
rango, hora de descarga, bytes, sha256, coste por fichero):

- `MNQ_v_0_ohlcv-1m.dbn.zst` — 44,9 MB — sha256 `0a474cc6…`
- `NQ_v_0_ohlcv-1m.dbn.zst` — 46,4 MB — sha256 `fd7015e5…`
- `ES_v_0_ohlcv-1m.dbn.zst` — 37,1 MB — sha256 `45057ef9…`

Formato DBN comprimido (el nativo del proveedor). Nada de 2026.

## 4. Calidad (sin rellenar ni interpolar)

`quality_report.json` y `roll_jumps.json`.

| | MNQ | NQ | ES |
|---|---|---|---|
| Sesiones | 1.722 (desde 2019-05-06) | 1.809 | 1.809 |
| Sesiones con 420 min completos | 1.653 | 1.740 | 1.739 |
| OR completo (60 min) | 1.711 | 1.800 | 1.800 |
| Duplicados | 0 | 0 | 0 |
| Sesiones con algún hueco | 69 | 69 | 70 |
| Minutos ausentes por sesión (mediana / máx) | 0 / 405 | 0 / 405 | 0 / 405 |

- 12.114 minutos ausentes en 7 años de NQ. La mediana es **0** por sesión: la
  serie está prácticamente completa. Los 405 minutos de un día son sesiones
  cortas (cierre anticipado o día degradado del proveedor). No se rellenó nada.
- Cobertura por año (NQ): 2019 258 sesiones, 2020 259, 2021 259, 2022 258,
  2023 258, 2024 259, 2025 258. Estable.
- **Saltos de roll del continuo `v.0`:** sí salta. Salto absoluto en la fecha de
  roll (tercer viernes de mar/jun/sep/dic menos 8 días): NQ mediana **9,75 pts**
  y máximo **133,75 pts**; MNQ 6,75 / 115,5; ES 2,25 / 38,0. El movimiento normal
  de 1 minuto es 0,25 pts de mediana, así que el roll es una discontinuidad real
  y no se corrige. En el módulo no importa: las features usan rangos (ancho del
  OR, ATR, distancia del retesteo), que son invariantes a un desplazamiento.

## 5. Replica del ORB para generar la muestra

El motor no acepta barras con huecos y no se rellenan. La muestra se generó con
`var/databento_historico/replica_orb.py`, que **importa sin modificar**
`ORBStrategy`, `ExecutionEngine` y `RiskManager` del repo y reproduce el bucle de
`server/backtest.py` con la config sellada.

**Validación de la réplica:** sobre el CSV del repo (2023-2026) reproduce
**las 298 operaciones de la base** (100 %, mismo día y dirección) y añade 4. Los
importes no coinciden porque el CSV del repo está ajustado y el continuo `v.0` no.

## 6. Muestra V2

651 operaciones, 2019-2025, 0 descartadas, tasa base de R positivo **42,09 %**:

| Año | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|---|
| Ops | 78 | 122 | 98 | 60 | 119 | 106 | 68 |

## 7. Pre-registro nuevo, sellado antes de entrenar

`reports/ml/preregistro_orb_v2_20261214.json`,
sha256 `fddb6e76880d429f2a3d5af53d94734b824fc7d7b12ae171e5014f4bc2a2baca`.

- **Features:** las mismas 9 de la V1 (mantenerlas hace limpia la comparación).
- **Etiquetas:** binaria `R neto > 0` y continua `r_multiple` (R neto).
- **Validación:** walk-forward expansivo por año, 2021-2024 (entrenar solo con
  lo anterior). **2025 se abre una sola vez**, entrenando con 2019-2024.
- **Modelo:** logística L2 fija `λ=1,0`; ridge L2 fija para la etiqueta continua.
  Sin búsqueda de hiperparámetros.
- **Tonto:** probabilidad constante = tasa base del entrenamiento; media de R
  del entrenamiento para la continua.
- **Compuerta:** AUC agrupado ≥ 0,60, Brier skill ≥ 0,02, ≥ 3 de 4 bloques por
  encima de 0,5, y en 2025 AUC ≥ 0,55 con Brier skill > 0.

## 8. Resultado

| Bloque | Entrena | Test | AUC | Brier modelo | Brier tonto |
|---|---|---|---|---|---|
| 2021 | 200 | 98 | 0,476 | 0,2511 | 0,2478 |
| 2022 | 298 | 60 | 0,600 | 0,2603 | 0,2687 |
| 2023 | 358 | 119 | 0,429 | 0,2627 | 0,2479 |
| 2024 | 477 | 106 | 0,419 | 0,2501 | 0,2385 |

- **Agrupado fuera de muestra:** AUC **0,4611**, IC95 % **[0,4038; 0,5201]**.
  Brier **0,2559** frente a **0,2485** del tonto: skill **−0,0296** (peor).
- Acierto de lado 51,2 %. El 20 % con mayor probabilidad deja **−0,17 R**; el
  resto, **+0,13 R**. Ordena al revés.
- Solo **1 de 4** bloques supera AUC 0,50.
- **Prueba final 2025 (una sola mirada):** AUC **0,5702**, Brier 0,2451 frente a
  0,2496 (skill **+0,0178**); MAE de R 1,199 contra 1,194 del tonto.
- Etiqueta continua: el ridge **no** bate a la media en ningún bloque.

Ese 0,57 de 2025 parece el único dato a favor, pero va con 68 operaciones
(IC95 % de unos ±0,13) y el agrupado lo contradice. No es un hallazgo.

## 9. Conclusión

Con 651 operaciones y estas 9 features el modelo no bate al tonto de forma clara
(AUC fuera de muestra 0,461, Brier peor): se archiva y no se monta modo sombra.

## 10. Lo que sigue igual

- La puntuación en 2027 y la regla de activación quedan escritas en el
  pre-registro: el módulo **no se activa en vivo sin autorización expresa de
  Escobar y sin un pre-registro nuevo y sellado**. No sustituye la compuerta
  forward del `2027-06-14`.
- La config sellada y el 8765 no se tocan.

## 11. Ficheros

- `var/databento_historico/`: `download.py`, `manifest.json`, los tres DBN,
  `quality_report.py` + `.json`, `roll_jumps.py` + `.json`, `replica_orb.py`,
  `compare_replica.py` + `replica_vs_db.json`, `trades_databento.csv`,
  `trades_repo_replica.csv`.
- `reports/ml/`: `experiment_orb_v2.py`, `features_orb_v2.csv`,
  `features_orb_v2_manifest.json`, `preregistro_orb_v2_20261214.json` +
  `.sha256`, `walkforward_orb_v2_results.json`.
