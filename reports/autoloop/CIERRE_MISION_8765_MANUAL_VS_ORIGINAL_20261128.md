# Cierre de misión — 8765 manual vs original

**Fecha:** 2026-11-28  
**Objeto:** bot MNQ ORB+SMT en `127.0.0.1:8765`, configuración manual servida frente a la configuración original establecida.  
**Naturaleza:** solo lectura. Se consultaron `GET /api/health`, `/api/config`, `/api/status` y `/api/stats`; no se reinició el proceso, no se escribió configuración, DB ni H1, y no se lanzó forward/paper/LIVE nuevo.  
**Benchmark de la comparación limpia:** `live_next_open` (manual con el mismo fill que la original). **Calendario:** W1–W6, 362 sesiones, 2025-01-10 → 2026-06-30, sin H1.

## 0. Veredicto

**La configuración manual no demuestra ser más rentable que la original; con la muestra disponible es indistinguible del ruido.**

- Con el mismo fill, la manual gana **+820,18 USD** (+124,00 % sobre el neto original), pero **empeora el drawdown en 86,64 USD**, el PF sube sólo **+0,04** y el contraste tiene **p=0,7288**, IC95 % **[-3.695,94; +5.247,44]**.
- El N80 es **27.071,7 sesiones** (≈**5.384 operaciones** al ritmo actual), frente a 362 sesiones y 72 operaciones. **No hay potencia para declarar ganadora.**
- El número servido **+4.550,66** no es una mejora de estrategia: **3.069,04 USD (78,91 %)** del delta aparente contra la original es el cambio de fill `signal_price`; con `next_open` el neto cae a **+1.481,62**.
- El dashboard **+4.883,88** es una cuenta paper válida, pero **no comparable** con el backtest original: distinto motor, distinto camino de sizing/ejecución y +333,22 USD frente al backtest manual `signal_price`.
- No se declara que la manual sea peor: el resultado es **no concluyente**, no una prueba de inferioridad. La original tampoco pasa el gate de DD 2×: **2.064,14 > 2.000**.

## 1. Estado real del 8765

| Elemento | Valor observado | Fuente |
|---|---|---|
| Listener | `127.0.0.1:8765` LISTENING, PID **16016** | `netstat` / snapshot |
| Health | `ok` | `/api/health` |
| Motor | **`stopped`** | `/api/status` |
| Modo | **`paper`** | `/api/status` |
| Sesión | `2026-06-30` | `/api/status` |
| Posición / órdenes | `null` / `[]` | `/api/status` |
| Cuenta paper | **72 ops, +4.883,88 USD, PF 1,55, DD 1.330,82** | `/api/stats` |

El **servicio** está vivo, pero el **bot no está ejecutando el motor**: está `stopped` en `paper` al final del replay. Los 72 trades son historial paper completado, no una operación en curso. La lectura actual no cambió el proceso.

## 2. Configuración efectiva y original

### 2.1 Manual que sirve el 8765

`GET /api/config` devuelve:

- `risk.max_contracts=8`, `risk.max_sl_ticks=300`
- `strategy.setup_validity_minutes=210`, `retest_tolerance_ticks=24`
- `strategy.tp_rr=2.0`
- `strategy.entry_reference=or_retracement`, `entry_trigger=touch`
- `execution.fill_model=signal_price`
- `mode=paper`; sin broker/live

La respuesta actual del endpoint tiene SHA-256 **`ca7629296abf3ee42a18af64d36103d21e8be2178d3c1a1808ce0199df68c6a3`** y coincide con el perfil `profiles/live_8765/config.json` (**`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`**): `api_matches_file=true`. No son el mismo hash porque uno es el wrapper JSON del endpoint y el otro el archivo del perfil; los valores efectivos coinciden.  
`data/config.json` (**`9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f`**) **no es la configuración servida**; es un snapshot histórico distinto.

### 2.2 Original establecida

La original es **5/200/150/12, TP 3, `or_mid`/`close`, `next_open`**. El perfil base `profiles/backtest_real/config.json` conserva 210/24 en el archivo, pero el runner original aplica el parche canónico **150/12** en memoria; por eso la original efectiva es 5/200/150/12. El parche y el diff exacto están persistidos en `reports/autoloop/live_vs_original_final_20261126.json` (`config.original.canonical_frequency_patch` y `config.diff_live_vs_original`), no en una inferencia de este informe.

### 2.3 Diferencias exactas

| Parámetro | Original | Manual viva | ¿Económica? |
|---|---:|---:|---|
| `risk.max_contracts` | 5 | **8** | Sí |
| `risk.max_sl_ticks` | 200 | **300** | Sí |
| `strategy.setup_validity_minutes` | 150 | **210** | Sí |
| `strategy.retest_tolerance_ticks` | 12 | **24** | Sí |
| `strategy.tp_rr` | 3,0 | **2,0** | Sí |
| `strategy.entry_reference` | `or_mid` | **`or_retracement`** | Sí |
| `strategy.entry_trigger` | `close` | **`touch`** | Sí |
| `execution.fill_model` | `next_open` | **`signal_price`** | Sí |
| `feed.replay_speed` | 4,5 | **8,0** | No económica |

Son **9 diferencias; 8 económicas**. `replay_speed` no cambia la secuencia económica y no se usa como causa de rentabilidad.

## 3. Comparación lado a lado

Mismo dataset, mismas 362 sesiones, mismo capital inicial de 25.000 USD y mismos costes 1×. Las tres filas de backtest usan el mismo calendario; la fila manual `signal_price` se muestra sólo para explicar el número servido. **El benchmark de la comparación limpia es la manual `next_open`.**

| Configuración | Fill | Ops | Neto USD | PF | DD USD | DD % | Win rate | Expectancy | Sharpe | Sortino | R medio | Fees | Duración | Fuente |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Original 5/200/150/12 | `next_open` | 38 | 661,44 | 1,13 | 1.967,82 | 7,141 % | 31,58 % | 17,41 | 0,82 | 1,58 | 0,13 | 178,56 | 4.215 s | R1 |
| Manual viva 8/300/210/24 | `next_open` | 72 | 1.481,62 | 1,17 | 2.054,46 | 7,784 % | 47,22 % | 20,58 | 1,14 | 1,83 | 0,15 | 262,88 | 5.036 s | R2 |
| Manual viva tal como se sirve | `signal_price` | 72 | 4.550,66 | 1,58 | 1.330,82 | 4,799 % | 47,22 % | 63,20 | 3,33 | 6,46 | 0,31 | 267,84 | 5.036 s | R1b |
| **Dashboard live paper (no comparable)** | engine paper | 72 | 4.883,88 | 1,55 | 1.330,82 | 4,77 % | 47,22 % | 67,83 | 3,21 | 6,16 | 0,31 | 295,12 | 5.036 s | `/api/stats` snapshot |

**Fuentes de la tabla:** `R1` = `logs/current_vs_original_20261126.json`; `R2` = `logs/current_next_open_20261126.json`; `R1b` = misma fuente R1 para la manual `signal_price`; `Dashboard` = snapshot `/api/stats` del 2026-11-28.  
**Notas:** `DD %` es `max_drawdown_pct` del artefacto (contra el pico de equity vigente, no contra 25.000 inicial). `Sharpe` y `Sortino` son los del artefacto de cada fila. La fila **Dashboard** no es comparable con el backtest original: usa el motor paper y otra ruta de ejecución/sizing; se incluye sólo para reconciliar la cuenta viva.

### 3.1 Delta limpio y 2×

| Comparación | Δ neto | Δ PF | Δ DD | Sharpe | p / IC95 % | N80 |
|---|---:|---:|---:|---:|---|---:|
| Manual `next_open` vs original | **+820,18** | +0,04 | **+86,64** | 1,14 vs 0,82 | p=0,7288; [-3.695,94; +5.247,44] | 27.071,7 sesiones |

El N80 de esta fila procede de `power_forward_3brazos_20261126.json` y usa **alpha=0,025 (Holm para L−C)**; el p y el IC son descriptivos y no se usan para recalcular ese N80.  

| Configuración | Neto 2× | PF 2× | DD 2× | ¿DD < 2.000? |
|---|---:|---:|---:|---|
| Original | +347,38 | 1,07 | **2.064,14** | **No** |
| Manual `next_open` | +1.014,74 | 1,11 | **2.284,92** | **No** |
| Manual `signal_price` | +3.954,80 | 1,49 | 1.371,14 | Sí, pero fill no ejecutable |

A 2× la manual `next_open` mejora el neto en +667,36 pero **empeora el DD en +220,78**; ninguna de las dos configuraciones pasa el gate de riesgo.

## 4. Aislamiento de efectos

### 4.1 Fill: efecto exacto y dominante

La comparación directa entre la misma manual con `signal_price` y con `next_open` aísla el fill:

- Neto: **4.550,66 − 1.481,62 = +3.069,04 USD**
- DD: **1.330,82 − 2.054,46 = −723,64 USD**
- Participación en el delta aparente contra la original: **3.069,04 / 3.889,22 = 78,91 %**

Esto **no es una mejora de estrategia**: es un supuesto de ejecución no ejecutable. Por eso el contraste limpio debe usar `next_open`.

### 4.2 Cobertura de señales

El puente persistido con `signal_price` separa las señales comunes de las extra:

| Componente | n | Neto |
|---|---:|---:|
| Señales comunes (manual − original) | 32 | **-1.765,96** |
| Sólo manual | 40 | **+4.297,44** |
| Sólo original | 6 | **-1.357,74** |
| Delta total aparente | — | **3.889,22** |

La manual **aporta -1.765,96 USD en las 32 señales que ambas toman**; la ventaja aparente viene de **40 señales extra**. Es cobertura de señales, no mejor ejecución de las mismas. El puente está calculado con `signal_price` y no sustituye la comparación limpia `next_open`; el `next_open` no tiene puente equivalente persistido.

### 4.3 Efectos one-factor disponibles

| Cambio exacto sobre la manual | Neto | Δ vs manual `next_open` | DD | p / familia | Lectura |
|---|---:|---:|---:|---|---|
| `strategy.tp_rr 2,0 → 3,0` | 3.518,16 | **+2.036,54** | 1.756,52 | p=0,0998; familia p=0,5648 | Candidata; no sobrevive |
| `strategy.or_retracement_pct 0,382 → 0,30` | 4.291,10 | **+2.809,48** | 1.683,42 | p=0,1396; familia p=0,6428 | Candidata; no sobrevive |
| `strategy.setup_validity_minutes 210 → 150` | -1.033,74 | **-2.515,36** | 2.748,02 | — | Empeora neto y DD |
| `strategy.retest_tolerance_ticks 24 → 16` | 1.768,98 | **+287,36** | 1.978,66 | — | Señal débil |
| `risk.max_contracts 8 → 7` | 1.462,34 | **-19,28** | 2.049,48 | — | El tamaño extra no crea edge |
| `risk.max_contracts 8 → 6` | 1.443,06 | **-38,56** | 2.044,50 | — | Igual, no crea edge |
| `risk.max_sl_ticks 300 → 250` | 1.533,74 | **+52,12** | 1.817,02 | — | Efecto pequeño; no es 200 |

**Límite de atribución:** no hay un artefacto one-factor que cambie a la vez sólo `entry_reference/entry_trigger`, sólo `max_contracts→5`, sólo `max_sl_ticks→200` o sólo `retest→12`. Por eso **no se presenta una suma aditiva de las 8 diferencias económicas**: sería una descomposición inventada. Lo que sí está aislado con evidencia es el fill, el delta limpio y la cobertura de señales; los one-factor anteriores son sensibilidades direccionales, no una descomposición causal completa.

## 5. Family test: contexto obligatorio

Familia de 32: White RC media p=0,111389; White RC t p=0,298770; Romano-Wolf mínimo p ajustado=0,298770 (0/32 rechazos); PBO=0,121601; DSR=0,856874. Ninguna de las 32 sobrevive al conjunto.

El family test se ejecutó antes y **no se rehace en esta pasada**. `retr30` y `tp30` son dos de las 32 preespecificadas; sus p ajustados son **0,6428** y **0,5648**. El PBO bajo (0,1216) no implica edge: mide degradación de ranking. Ninguna propuesta de este informe puede presentarse como “promover la ganadora”, porque **no hay ganadora**.

## 6. Plan de mejoras priorizado por rentabilidad

> **Regla:** son propuestas de **validación**, no una autorización para cambiar el 8765. Ninguna se adopta en producción. Las magnitudes son estimaciones puntuales in-sample, no promesas. La prioridad es por Δneto punto por unidad de esfuerzo, condicionada a que el DD y la significancia pasen.

### 6.0 Condición previa, no propuesta de neto

**Medir todo con `execution.fill_model=next_open`.** No sube el neto: reduce el resultado servido en **3.069,04 USD** y, al pasar de `signal_price` a `next_open`, aumenta el DD en **723,64 USD**; es la condición para no atribuir al edge lo que es un fill ficticio. Coste de implementación: cero en estrategia; coste de validación: ya incorporado en R1/R2. Riesgo: ninguno operativo si sólo se usa para evaluación; no se aplica al 8765 en esta misión.

### 6.1 Prioridad 1 — `retr30`

| Campo | Contenido |
|---|---|
| Hipótesis | Un retracement de 0,30 captura entradas con mejor relación entrada/stop que 0,382 y reduce el ruido de señales perseguidas; no se asume que 0,30 sea el óptimo. |
| Cambio exacto | `strategy.or_retracement_pct: 0,382 → 0,30`; ningún otro parámetro. |
| Métrica objetivo | Δneto vs manual `next_open` > 0; DD 2× < 2.000; p familiar < 0,05; OOS > 0; N80 declarado. |
| Magnitud esperada | **+2.809,48 USD 1×**; **+2.936,96 USD 2×**; DD **1.683,42 / 1.750,84**; OOS **+610,04 / +546,58**. |
| Evidencia y potencia | p=0,1396; IC95 % [-962,15; +6.526,19]; N80 **1.286,5 sesiones / 242 ops**; familia p=0,6428. |
| Coste | Cambio de un parámetro; validación larga (≈1.286 sesiones para 80 % de potencia). |
| Riesgo | DD cerca del gate a 2×; OOS corto reutilizado; no hay forward independiente. **No adoptar.** |
| Multiple testing | Es 1 de las 32 preespecificadas; cualquier forward confirmatorio se pre-registra y se corrige con Romano-Wolf/Holm sobre los endpoints declarados; no se abren ventanas nuevas. |
| Evidencia faltante | Forward independiente; bootstrap 2× completo; confirmación familiar; medición de fills reales. |

### 6.2 Prioridad 2 — `tp30`

| Campo | Contenido |
|---|---|
| Hipótesis | Un objetivo de 3R captura las colas ganadoras que el TP2 corta; el coste es menor win rate y más tiempo en mercado. |
| Cambio exacto | `strategy.tp_rr: 2,0 → 3,0`; ningún otro parámetro. |
| Métrica objetivo | Δneto > 0; DD 2× < 2.000; p familiar < 0,05; OOS > 0; N80 declarado. |
| Magnitud esperada | **+2.036,54 USD 1×**; 2× **no medido**; DD **1.756,52**; OOS **+1,00** (esencialmente plano). |
| Evidencia y potencia | p=0,0998; IC95 % [-408,48; +4.568,04]; N80 **1.101,7 sesiones / 219 ops**; familia p=0,5648. |
| Coste | Cambio de un parámetro; validación de 2× y forward. |
| Riesgo | OOS +1,00; 2× ausente; win rate baja a 44,44 %; no hay evidencia de cola. **No adoptar.** |
| Multiple testing | 1 de las 32 preespecificadas; si se prueba junto a `retr30`, pre-registrar ambos endpoints y corregir familia; no reutilizar W1–W6 como confirmación. |
| Evidencia faltante | 2× completo; forward independiente; DSR/familia favorable. |

### 6.3 Prioridad 3 — exclusión 11:30–12:30

| Campo | Contenido |
|---|---|
| Hipótesis | Evitar la franja de mediodía reduce stops y DD sin destruir el edge; es una hipótesis de riesgo, no de más cobertura. |
| Cambio exacto | `risk.entry_exclusion_start="11:30"`; `risk.entry_exclusion_end="12:30"`. |
| Métrica objetivo | Δneto > 0; DD 2× < 2.000; p familiar < 0,05; N80; OOS positivo. |
| Magnitud esperada | **+1.381,12 / +1.577,24 USD (1× / 2×)**; DD **811,48 / 870,46**; p=0,4268 / 0,3718; N80 **4.599,68 → 4.600 provisional / 559,08 → 560 T2**; 44 ops. |
| Coste | Dos parámetros; validación muy larga y ledgers 2× incompletos. |
| Riesgo | N80 enorme; 4/6 ventanas positivas; W1/W4 negativas; no pertenece a las 32 preespecificadas. **No adoptar.** |
| Multiple testing | No estaba en la familia de 32; si se quiere rescatar, pre-registrar una familia nueva y corregir por todas las pruebas que incluya. No mezclarla con `retr30/tp30` como si tuviera el mismo soporte. |
| Evidencia faltante | 44 trades T2, ledgers 2×, N80 definitivo, forward independiente. |

**Derivación del N80:** `N = ((z0,975 + z0,80) × SD_sesión / |Δ_sesión|)^2 = ((1,9599639845 + 0,8416212336) × 92,3598/3,81525)^2 = 4.599,68 → 4.600` sesiones. `SD_sesión = SE/√362 = 92,3598` y `Δ_sesión = 1.381,12/362 = 3,81525`; `SE = max(SE del IC95 %, SE del p bilateral) = 1.757,264` del bootstrap de `live_base_bootstrap_20261126.json` (`excl_1130_1230`: 10.000 réplicas, bloque 20, semilla 20250102); `559,08 → 560` operaciones T2 = `ceil(4.599,68 × 44/362)`. El N80 es **provisional como objetivo operativo** porque el SE se infiere del bootstrap, no de un ledger exacto de las 44 operaciones; la fórmula y el redondeo sí son exactos.

### 6.4 Lo que no se propone

- **`retr35`:** tiene p bruto bajo pero OOS negativo y es post-hoc; no se promueve.
- **`min_stop_or_ratio=0,25`:** no pertenece a la familia de 32 y no tiene 2×/forward independiente en esta pasada; no se prioriza.
- **`max_contracts` / `max_sl_ticks` aislados:** son apalancamiento/riesgo, no edge; el DD 2× ya falla.
- **Entrada `or_mid/close`:** hay evidencia descriptiva de drag, pero no un one-factor completo con p familiar; requeriría otra pre-registración.
- **Promover la “ganadora” del family test:** no existe.

**Decisión de cierre:** no cambiar la configuración del 8765, no promover ninguna candidata, no abrir H1 y no pasar a LIVE. La manual sigue en `paper`; la original sigue siendo la referencia de rollback; `retr30` es la primera validación, no una adopción.

## 7. Reproducibilidad y evidencia

El informe se regenera sólo con artefactos persistidos y los snapshots read-only del 8765:

```bash
python reports/autoloop/build_cierre_mision_8765_20261128.py
sha256sum -c reports/autoloop/CIERRE_MISION_8765_MANUAL_VS_ORIGINAL_20261128.md.sha256
```

Fuentes principales:

| Fuente | SHA-256 | Uso |
|---|---|---|
| `reports/autoloop/audit_8765_20261128/current_api_config_20261128.json` | `ca7629296abf3ee42a18af64d36103d21e8be2178d3c1a1808ce0199df68c6a3` | Config efectiva leída del 8765 |
| `reports/autoloop/audit_8765_20261128/current_api_status_20261128.json` | `d131c5a14c05f505044b2830f73e8ab3979f06006787251fd87f4d5f2165f604` | `stopped` / `paper` / sesión |
| `reports/autoloop/audit_8765_20261128/current_api_stats_20261128.json` | `4d5c14bf514ae2245ea81545fa87f91bd9d14e258d074f1f652c57606cb92798` | Cuenta paper |
| `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` | Perfil servido |
| `profiles/live_8765/yedbot.db` | `4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a` | DB, sólo hash |
| `data/config.json` | `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` | Snapshot histórico, no servido |
| `data/bars.csv` | `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` | Dataset, sólo hash |
| `reports/autoloop/8765_live_config_20261126.json` | `c08a100f1f9e2f7bd53b117cf2756897b82ad2974e6db7fa58005aaf935546c3` | Configuración y diff al capturar el 8765 |
| `logs/current_vs_original_20261126.json` | `0b5c96beef78ac09b894adba0dea4cc12ed1d118dc6cd18b02ad4543c5c4b852` | Original vs manual `signal_price`, bridge |
| `logs/current_next_open_20261126.json` | `279187ebc6c2774f7d120c32dc2be3f6825ee3214e67457cd78e7a80ee82cba6` | Manual `next_open` |
| `reports/autoloop/live_vs_original_final_20261126.json` | `2823cda4c4adbb002570ab8a2187a15726257077a2e1ba9c11bd3a3310f83e88` | 1×/2× |
| `reports/autoloop/power_forward_3brazos_20261126.json` | `bd68a75d1418d7ab1e37f6253af2ac52652132f0f39f18b39984155e73be8f08` | p, IC, N80 |
| `reports/autoloop/propuestas_rentabilidad_20261126.json` | `6d8456623cd6f118e0e06704e34cd9cdff7724496267ee419bafa310e6074bf7` | `retr30`, `tp30` |
| `reports/autoloop/live_base_bootstrap_20261126.json` | `f509de013900b4766cedab8a48665ab7d4ec8fc3e29f40050be40bfa15caa792` | `excl_1130` |
| `reports/autoloop/family_test_32_20261128.json` | `bf3a3b34a098ff8c6897094dac3484c7dfa9848b88e7cae9a4fcaf8f134f70c3` | Family test 32 |
| `reports/autoloop/audit_8765_20261128/retr30_forward_evidence_20261128.json` | `5bc76f316261293dcfd2471e5594a18d63d3a178e414d37485f78127ab84d22a` | Potencia de `retr30` |
| `reports/autoloop/pre_registro_shadow_retr30_tp30_20261128.lock.json` | `7ecb0f097dca115fc621e4c44ae9987827f91a8aac7d2aec073a460d2b84c4b1` | N80 pre-registrado de `retr30`/`tp30` |
| `reports/autoloop/forward_power_exclusions_live_20261127.json` | `8f9e507269c3691316e7da7ebc647a71c1d061c4f81dce4f2305363b707a27eb` | N80 de `excl_1130` |
| `reports/autoloop/improvement_proposals_20261126.json` | `f69c60ec39a9e93a4b1c04784f6ae255949cf833387a780460b538a2f8322765` | One-factor |

### 7.1 Trazabilidad de cifras decisivas

Cada cifra usada en el veredicto o en el plan se relaciona aquí con un artefacto persistido y con la clave que lee el generador. Las cifras marcadas como **derivadas** son aritmética explícita sobre esas claves, no valores introducidos a mano.

| Cifra decisiva | Artefacto persistido | Clave / derivación |
|---|---|---|
| Δ neto `+820,18` | `logs/current_next_open_20261126.json`; `logs/current_vs_original_20261126.json` | `aggregate.stats.net_profit` = 1.481,62; `aggregate.original.stats.net_profit` = 661,44; resta |
| Δ % `+124,00` | `logs/current_next_open_20261126.json`; `logs/current_vs_original_20261126.json` | **derivada**: Δ neto / neto original × 100 |
| Fill `+3.069,04` | `logs/current_vs_original_20261126.json`; `logs/current_next_open_20261126.json` | **derivada**: `aggregate.current.stats.net_profit` = 4.550,66 − `aggregate.stats.net_profit` = 1.481,62 |
| Fill `78,91 %` | `logs/current_vs_original_20261126.json` | **derivada**: fill / `bridge.check_total_delta` = 3.889,22 |
| DD fill magnitud `723,64` (signo −) | `logs/current_vs_original_20261126.json`; `logs/current_next_open_20261126.json` | **derivada**: DD `signal_price` 1.330,82 − DD `next_open` 2.054,46 = −723,64; el plan usa la magnitud |
| `p=0,7288`; IC95 %; N80 `27.071,7` | `reports/autoloop/power_forward_3brazos_20261126.json` | `contrasts.L_minus_C.p_one_sided_le0` × 2; `ci95_total_usd`; `n80_sessions` |
| N80 manual ≈ `5.384` ops | `reports/autoloop/power_forward_3brazos_20261126.json`; `logs/current_next_open_20261126.json` | **derivada**: `n80_sessions` × 72 / 362 |
| Dashboard `+4.883,88`; gap `+333,22` | `reports/autoloop/audit_8765_20261128/current_api_stats_20261128.json`; `logs/current_vs_original_20261126.json` | `/api/stats.net_profit`; **derivada** frente a `aggregate.current.stats.net_profit` 4.550,66 |
| Bridge `32 / 40 / 6` | `logs/current_vs_original_20261126.json` | `bridge.common_signals`; `bridge.current_only_net`; `bridge.original_only_net` |
| Familia `0,29877`; DSR `0,856874`; PBO `0,121601`; White RC `0,111389 / 0,298770`; 0/32 | `reports/autoloop/family_test_32_20261128.json` | `family.romano_wolf_min_adjusted_p`; `deflated_sharpe.dsr`; `pbo.primary.pbo`; `family.white_rc_raw_p / white_rc_t_p`; `survivors` / `romano_wolf_rejections` |
| `retr30` p `0,1396`; `tp30` p `0,0998`; `retr30/tp30` familia `0,6428 / 0,5648` | `reports/autoloop/propuestas_rentabilidad_20261126.json`; `reports/autoloop/family_test_32_20261128.json` | `ranking[name].bootstrap.vs_live_next_open.p_two_sided`; `candidates[id].rw_adjusted_p_one_sided` |
| `retr30` +2.809,48 / +2.936,96; DD 1.683,42 / 1.750,84; OOS +610,04 / +546,58 | `reports/autoloop/propuestas_rentabilidad_20261126.json` | `ranking[name].delta_live_net`; `bootstrap.vs_live_next_open_2x.point`; `dd`; `dd_2x`; `oos_net`; `oos_net_2x` |
| One-factor: `1.033,74 / 1.768,98 / 1.462,34 / 1.443,06 / 1.533,74`; DD asociados | `reports/autoloop/improvement_proposals_20261126.json` | `phase_1x.variants[name].aggregate.net` y `.dd` |
| `retr30` N80 `1.286,5` / 242 ops | `reports/autoloop/pre_registro_shadow_retr30_tp30_20261128.lock.json`; `reports/autoloop/audit_8765_20261128/retr30_forward_evidence_20261128.json` | `sample_size.n80_sessions.R_minus_L`; `power.n80_sessions`; ops **derivadas** 68/362 |
| `tp30` +2.036,54; DD 1.756,52; OOS +1,00; win 44,44 % | `reports/autoloop/propuestas_rentabilidad_20261126.json` | `ranking[name].delta_live_net`; `dd`; `oos_net`; `win_rate` |
| `tp30` N80 `1.101,7` / 219 ops | `reports/autoloop/pre_registro_shadow_retr30_tp30_20261128.lock.json` | `sample_size.n80_sessions.T_minus_L`; ops **derivadas** 72/362 |
| `excl` +1.381,12 / +1.577,24; DD 811,48 / 870,46; p 0,4268 / 0,3718; 44 ops | `reports/autoloop/live_base_bootstrap_20261126.json` | `regimes.x1/x2.candidates[id].delta_net`; `stats.dd`; `bootstrap.p_two_sided`; `stats.trades` |
| `excl` N80 `4.599,68 → 4.600 / 559,08 → 560 T2`; 4/6 ventanas | `reports/autoloop/forward_power_exclusions_live_20261127.json`; `reports/autoloop/live_base_bootstrap_20261126.json` | `arms.T2.power.n80_sessions_exact`; `n80_sessions_ceil`; `operations.80.variant.at_n/ceil`; `method.n_formula`; `n_positive_windows` |
| 2× original `+347,38` / DD `2.064,14`; manual `+1.014,74` / DD `2.284,92`; signal `+3.954,80` / DD `1.371,14` | `reports/autoloop/live_vs_original_final_20261126.json` | `aggregate_2x.original`; `aggregate_2x.live_next_open`; `aggregate_2x.live_signal_price` |
| Original `5/200/150/12` y diff de 9 parámetros | `reports/autoloop/live_vs_original_final_20261126.json`; `reports/autoloop/8765_live_config_20261126.json` | `config.original.canonical_frequency_patch`; `diff_live_vs_original` (9 claves; 8 económicas) |

`2.000` es el **criterio de riesgo declarado en la misión**, no una cifra estimada; `25.000` de capital inicial y `362` sesiones están en `scope` de `logs/current_next_open_20261126.json`. Los hashes de la tabla anterior permiten comprobar que las rutas citadas existían al generar el informe.

## 8. Protección y límites

**Hashes protegidos comprobados (sólo lectura):**

| Recurso | SHA-256 |
|---|---|
| `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| `profiles/live_8765/yedbot.db` | `4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a` |
| `data/config.json` | `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` |
| `data/bars.csv` | `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` |

- **8765:** sólo `GET /api/health`, `/api/config`, `/api/status` y `/api/stats`; no se reinició el PID 16016 ni se llamó a endpoints mutadores.
- **H1:** no leído. `holdout_used=false`; la última sesión del calendario es **2026-06-30**.
- **DB:** sólo se calculó su hash; no se abrió ni se escribió.
- **No se ejecutó** forward, paper nuevo, LIVE ni backtest nuevo.
- **Límites:** el +820,18 es in-sample; no hay forward independiente; el N80 manual-original es 27.071,7 sesiones; el family test no tiene ganadora; `tp30` no tiene 2×; `excl_1130` tiene N80 provisional; la entrada y la combinación exacta de las 8 diferencias económicas no tienen descomposición one-factor completa. El dashboard +4.883,88 no es comparable con el backtest original.
