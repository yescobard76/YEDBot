# Decision record — no cambio de la config viva del 8765

| Campo | Valor |
|---|---|
| **ID** | `DR-8765-2026-12-05-01` |
| **Fecha** | 2026-12-05 |
| **Estado** | **ACEPTADO — VIGENTE** |
| **Decisión** | Mantener sin cambios la config viva del 8765 y no promover ninguna variante |
| **Sustituye a** | Ninguno |
| **Sustituido por** | Ninguno |
| **Autoriza** | El usuario, para este acto de documentación; no autoriza runs, cambios ni reinicios |
| **Alcance** | Solo escritura de este documento. Sin backtest, replay, forward, paper ni órdenes; sin POST, reinicio ni escritura en el 8765, su DB o su config |
| **Evidencia madre** | `reports/auditoria_8765_manual_vs_original_20261205/AUDITORIA_8765_MANUAL_VS_ORIGINAL.md` (`2b6c932b…`) y su JSON (`67113934…`) |

---

## 1. Decisión

**Se mantiene la configuración viva del 8765 tal como está, congelada en `1b981d24…`, y no se promueve ninguna variante.** No se cambia el fichero de config, no se reinicia el proceso, no se activa `live_enabled` y no se adopta 0,33, 0,34, 0,30, TP 3,0, SL 200, validez 150, retest 12, `or_mid`/`close` ni 5 contratos.

La razón no es que la config viva sea superior: es que **no está demostrado que ninguna alternativa lo sea**, y la viva tampoco pierde de forma significativa frente a la original. En esa zona de incertidumbre, el valor está en no introducir deriva mientras se compra la evidencia que falta (forward pre-registrado y ejecución realista), no en optimizar sobre la misma muestra que ya se usó para elegir.

La decisión tiene tres partes inseparables:

1. **Producción congelada:** el 8765 sigue en `paper`, `stopped`, `live_enabled=false`, con la config `1b981d24…`.
2. **Nada se promociona:** R33/R34/R30, TP3, `min_stop` y 5 contratos quedan como candidatas, sensibilidad, control o hipótesis, nunca como producción.
3. **La carga de la prueba queda definida de antemano:** solo los criterios de §5 reabren el caso, y cada uno exige evidencia nueva, no una relectura de la misma.

---

## 2. Línea base congelada

### 2.1 Hashes de referencia

| Objeto | Ruta | SHA-256 | Qué acredita |
|---|---|---|---|
| **Config viva (archivo)** | `profiles/live_8765/config.json` | **`1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`** | Bytes exactos de la config efectiva del proceso |
| **Config viva (canónico)** | Objeto `Settings` sin `feed`/`live`/`mode`, JSON ordenado | **`479d9e3542c10ffda9ade099cc7a122811d7dd625c991fc5528023de6fa527c8`** | Parámetros de trading/riesgo que registró el runtime (`kv['experiment.paper'].config_sha256`) |
| **Original establecida (lock)** | `docs/protocolo_backtest.lock.json` | **`55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c`** | Referencia versionada de la original 5/200/150/12, TP3, `next_open` |
| **Original materializada** | `reports/comparacion_viva_vs_original_raw_20261204/original_canonica_raw.json` | **`fc64538d8b59e29299379168ce45fff723d5f9eb3d1c68213c97a4eb36bf4b49`** | Brazo de comparación read-only del diff y del ledger |
| **Feed** | `data/bars.csv` | **`1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a`** | Serie 1m usada por el ledger común (151.530 velas) |
| **DB paper** | `profiles/live_8765/yedbot.db` | **`4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a`** | Histórico nativo leído en `mode=ro` (no es prueba de fills) |
| **DB WAL** | `profiles/live_8765/yedbot.db-wal` | **`310d859f40aee716fe224ad881efa4c1771de21f0bf55d9d8527d97504735626`** | Estado del WAL en la auditoría |
| **Pre-registro v1.1** | `docs/PRE_REGISTRO_FORWARD_FAMILIA_033_034_V1_1_2026-12-05.md` | **`c5d79f9cee32b6d50f699fb2857b593807a8c5c698640cc9e9f979c2a31c2df5`** | Spec del forward familiar; no reescrita |
| **Fase 0 (sello)** | `reports/fase0_fam033_034_20261205/SHA256SUMS` | **`33f05160d415c87de7b836f573a3f765eca50d7f20885b998e0c8594d7ba6080`** | Artefactos de fase 0 protegidos |
| **Auditoría (MD)** | `reports/auditoria_8765_manual_vs_original_20261205/AUDITORIA_8765_MANUAL_VS_ORIGINAL.md` | **`2b6c932b53ff51ece550f779fc214d4ab3a5ef10b1642ef10c1579b495497527`** | Informe que sostiene este registro |
| **Auditoría (JSON)** | `reports/auditoria_8765_manual_vs_original_20261205/AUDITORIA_8765_MANUAL_VS_ORIGINAL.json` | **`671139346ca2f4b189ff85ee983d749ee2c23885be2a3fccfdb42d1e9b428eb5`** | Datos machine-readable |
| **Generador** | `scripts/audit_8765_manual_vs_original.py` | **`785ea65dcc900bf0314a9fb0d57fdb4d11728932ac9495072c58f3233bc1819f`** | Reproducibilidad de la auditoría |

**No confundir:** `1b981d…` es el SHA-256 del **fichero**; `479d9e…` es el hash **canónico** del objeto de trading (excluye `feed`, `live` y `mode`). Acreditan cosas distintas y no se intercambian. `c5f71647…`, que aparece en documentos antiguos, no es la config: es el identificador de la spec v2.

### 2.2 Proceso y estado en la congelación

| Campo | Valor congelado |
|---|---|
| PID | **16016** (padre 8524) |
| Listener | `127.0.0.1:8765` (LISTENING, PID 16016) |
| Arranque | 2026-11-25 17:16:56 |
| Comando | `python -m uvicorn server.main:app --host 127.0.0.1 --port 8765 --log-level info` |
| Modo / broker | `paper` / `none`, entorno `demo` |
| Motor | `stopped`; sin posición ni órdenes |
| `live_enabled` | `false` |
| Equity / cum P&L | 29.883,88 / 4.883,88 |
| DD de la sesión viva | 4,77 % (1.020,00 abierto) |
| DD de la curva histórica de la DB | 1.330,82 (paper, `signal_price`) |

Una congelación no es una foto permanente del proceso: si el PID, el listener o el estado cambian, se aplica R2 y hay que re-auditar antes de sacar cualquier conclusión nueva.

### 2.3 Parámetros efectivos congelados

| Bloque | Valores |
|---|---|
| Símbolos | MNQ; referencia NQ; comparación ES |
| ORB / sesión | OR 09:00–10:00 ET; ancho máximo 1,2 %; ventana 09:00–15:30; cierre 15:55 |
| SMT | enabled; pivote 5; ventana 60 m; tolerancia 8 t; ruptura mínima 2 t; validez 120 m; 1 m; recovery |
| Estrategia | `YED ORB+SMT`; confirmación 15 m; `close_breakout`; buffer 2; rango mínimo 10 t; profundidad estructural 3 |
| Filtros | `use_smt=true`; `require_close_breakout=true`; `require_recovery_close=true`; `allow_reentry=false` |
| Entrada | `entry_reference=or_retracement`; `or_retracement_pct=0,382`; `entry_trigger=touch`; retest depth 1,0; tolerancia 24 t |
| Frecuencia | validez 210 m; reentry false |
| Stop / TP | `sl_mode=structural`; buffer 4 t; ATR 14 × 1,2; `tp_rr=2,0` |
| Riesgo | 1,0 %/trade; pérdida diaria 3,0 %; profit diario 0,0 %; máx. 3 trades; concurrente 1; **8 contratos**; **SL máx. 300 t**; `min_stop_or_ratio=0,0`; no-trade-after-losses 0; cooldown 5 m; sin exclusiones |
| Ejecución | tick 0,25 / 0,50 / punto 2,00; comisión 0,62/lado; slippage 1 t; **`fill_model=signal_price`**; parciales off (ratio 0,6); slippage máx. 4 t |
| Feed | `csv`; `data/bars.csv`; **`adjusted`**; exclude roll true; **replay 8,0×**; loop true; latencia 0 ms; `forward_window` ausente ⇒ false |

### 2.4 Overrides frente a la original establecida

Doce diferencias: **siete de estrategia/riesgo** y **cinco de ejecución, entorno, operativa o esquema**.

| # | Clave | Viva | Original | Clase |
|---:|---|---|---|---|
| 1 | `risk.max_contracts` | 8 | 5 | riesgo / sizing |
| 2 | `risk.max_sl_ticks` | 300 | 200 | riesgo / stop |
| 3 | `strategy.setup_validity_minutes` | 210 | 150 | estrategia / selección |
| 4 | `strategy.retest_tolerance_ticks` | 24 | 12 | estrategia / selección |
| 5 | `strategy.entry_reference` | `or_retracement` | `or_mid` | estrategia / entrada |
| 6 | `strategy.entry_trigger` | `touch` | `close` | estrategia / entrada |
| 7 | `strategy.tp_rr` | 2,0 | 3,0 | estrategia / salida |
| 8 | `execution.fill_model` | `signal_price` | `next_open` | ejecución / fill |
| 9 | `feed.csv_path` | `data/bars.csv` | `data/real/bars_mnq_nq_es_1m.csv` | feed / entorno |
| 10 | `feed.series_mode` | `adjusted` | `raw` | feed / entorno |
| 11 | `feed.replay_speed` | 8,0 | 2,5 | operativa |
| 12 | `feed.forward_window` | ausente | `false` | esquema |

Las filas 8–12 **no forman parte del +820,18**: el ledger común usa el mismo feed y `next_open` para ambos brazos. Ese delta mide estrategia, riesgo, entrada y salida; no mide fill ni feed nativo.

---

## 3. Contexto: qué sostiene la decisión

Ledger común `next_open`, raw, W1–W6, 362 sesiones (2025-01-10 → 2026-06-30), H1 sin usar. Cifras ya calculadas en la auditoría; en este acto no se ejecutó nada.

| Métrica | Original | Viva 8765 | Δ (viva − original) |
|---|---:|---:|---:|
| Operaciones | 38 | 72 | +34 |
| Neto 1× | +661,44 | +1.481,62 | **+820,18** |
| PF | 1,13 | 1,17 | +0,04 |
| Max DD | 1.967,82 | 2.054,46 | **+86,64** |
| Win rate | 31,58 % | 47,22 % | +15,64 pp |
| Expectancy | 17,41 | 20,58 | +3,17 |
| Payoff | 2,45 | 1,31 | −1,14 |
| OOS W5+W6 | −1.895,44 | **−668,00** | +1.227,44 |
| Ex-W4 | −1.372,68 | −1.120,36 | +252,32 |
| Bloques positivos | 3/6 | 3/6 | 0 |

- **Significancia:** Δ +820,18; IC95 **[−3.646,70; +5.451,06]**; p bilateral **0,7266**. No significativo.
- **Origen de la ventaja:** 32 señales comunes con **−2.680,74** para la viva; 40 solo-viva por **+2.143,18**; 6 solo-original por **−1.357,74**. Es **cobertura**, no mejor ejecución.
- **Coste 2×:** viva +1.014,74 con DD **2.284,92**; original +347,38 con DD 2.064,14. La viva mantiene el ranking pero **incumple el umbral de DD 2.000**.
- **Nativo:** la DB suma 4.883,88 con `signal_price`; el controlado `signal_price` da 4.550,66 y `next_open` 1.481,62. La brecha de **3.069,04** es supuesto de fill, no alpha; los 333,22 entre DB y controlado son sizing/capital.

**Conclusión de contexto:** la viva no demuestra superioridad; la original tampoco. Ninguna de las dos justifica un cambio, y la viva al menos no empeora el resultado de forma significativa en el punto estimado. Se congela la que está en producción y se exige evidencia nueva para moverla.

### 3.1 Estado de las alternativas

| Alternativa | Evidencia | Estado | ¿Puede promover? |
|---|---|---|---|
| R33 (0,33) | 6.429,92; PF 1,96; DD 1.438,12; OOS +509,28; 5/6 bloques; 2× 6.146,82 con G9 4/6 | Candidata in-sample | Solo tras G0–G12 en forward |
| R34 (0,34) | 6.268,62; PF 1,98; DD 1.516,40; OOS +543,30; 4/6 | Sensibilidad | No |
| R30 (0,30) | 4.291,10; W4 83,56 %; ex-W4 705,32; G6/G7 fallan | Control | No |
| TP 3,0 | Same-feed +2.036,54; ejecutable 645,62; OOS −1.130,34; DD 2.487,12 | No adoptar | No |
| SL 200 | −1.468,36 | No adoptar | No |
| Validez 150 / retest 12 | −2.515,36 / −158,88 | No adoptar | No |
| `or_mid`/`close` | −1.363,56 | No adoptar | No |
| 5 contratos | +18,62; DD −60,68 | Overlay de riesgo, ruido | No |
| `min_stop_or_ratio=0,25` | Solo P2 10/200 (17 ops; +1.730,42); no medido en la viva 8/300 | Hipótesis | No |

---

## 4. Consecuencias

**A favor**

- Producción estable y sin deriva mientras se compra evidencia; ninguna conclusión futura se apoya en una config que cambió a mitad de camino.
- La carga de la prueba queda escrita antes de ver los resultados del forward, lo que evita promocionar por sorpresa.
- El registro fija qué hashes deben coincidir, de modo que cualquier cambio accidental se detecta en la primera comprobación.

**En contra / coste asumido**

- Si R33 fuera real, el coste de oportunidad es el delta in-sample (+4.948,30), pero ese número no está validado y no es cobrable hoy.
- El riesgo de cola de `max_sl_ticks=300` sigue sin cobertura; este registro no lo mitiga, solo lo declara.
- El OOS de la viva sigue negativo (−668,00). Congelar no lo arregla; solo evita empeorarlo con un cambio no probado.

**Monitorización**

- Comprobación de hashes y de proceso en cada auditoría de solo lectura (§8). Sin monitor automático, sin reinicios y sin escrituras.
- Cualquier cambio de estado operativo activa R2; cualquier cambio de bytes activa R1.

---

## 5. Criterios que reabren el caso

Un criterio se considera cumplido solo si se verifica con el artefacto indicado, con hash, y con la config viva aún en `1b981d24…`. **Ninguno autoriza por sí mismo un cambio en el 8765**: el máximo que habilitan es un pre-registro nuevo o una re-auditoría.

### 5.1 Integridad y estado (re-auditoría inmediata, sin esperar autorización para medir)

| ID | Condición | Umbral / comprobación | Evidencia necesaria | Efecto |
|---|---|---|---|---|
| **R1** | **Deriva de config** | SHA-256 del fichero ≠ `1b981d24…` **o** canónico ≠ `479d9e35…` | `sha256sum` + hash canónico | Congela toda promoción; re-auditoría; este registro queda superado por definición |
| **R2** | **Cambio operativo** | PID ≠ 16016, listener ≠ `127.0.0.1:8765`, reinicio, modo ≠ `paper`, `live_enabled=true`, broker ≠ `none`, o motor con posición/órdenes | `netstat` + `/api/status` (GET) | Re-auditar antes de cualquier conclusión; si `live_enabled=true`, parada de seguridad |
| **R3** | **Cambio de feed** | `data/bars.csv` ≠ `1cc455e9…`, `series_mode` ≠ `adjusted` o `csv_path` ≠ `data/bars.csv` | `sha256sum` + config | Anula comparabilidad con la evidencia citada; re-medir |
| **R4** | **Contradicción aritmética** | No cuadra 72/38 ops, el puente 32/40/6, el Δ +820,18 o la identidad DB/controlado; o aparece un `signal_id` duplicado o inventado | JSON de auditoría + ledger | Veredicto → `INCONCLUSO`; reabrir medición, no promocionar |
| **R5** | **Cambio material de costes** | Comisión, slippage o tick value cambian > 20 % de la expectancy (20,58) o el 2× pasa a ser base | Lock de costes + recálculo | Rehacer sensibilidad de coste antes de decidir |

### 5.2 Evidencia nueva (requiere autorización explícita y pre-registro previo)

| ID | Condición | Umbral / comprobación | Evidencia necesaria | Efecto |
|---|---|---|---|---|
| **R6** | **Forward R33 `PASA_R33`** | 5.002 sesiones; G0–G12; G12 con IC95 inferior de Δnet(R33−R30) > 0 y p < 0,0015625; G10 ≥ 60 fills; G11 100 % conciliado; mismo feed y coste congelados | Pre-registro v1.1 + captura sellada + informe único | Habilita un **nuevo pre-registro de despliegue**; no cambia el 8765 ni autoriza LIVE |
| **R7** | **Forward R33 `NO_PASA`** | Falla G0–G9 o G12; o R30 no es control válido | Mismo informe | Cierra la familia 0,33/0,34/0,30; se mantiene el 8765; no se baja a R30 ni se promociona R34 |
| **R8** | **Evidencia prospectiva de la propia viva** | ≥ 60 trades con fills reales o TCA medido; neto > 0; PF ≥ 1,10; DD ≤ 2.000; OOS (dos últimos bloques) > 0; ≥ 5/6 bloques positivos | Forward/paper prospectivo pre-registrado, con hash de config y costes | Abre un caso de promoción de la config viva; no la cambia automáticamente |
| **R9** | **Ventaja con fills realistas** | Δnet(viva − original) con IC95 inferior > 0 en ledger ejecutable, **y** DD no peor que la original | Reconciliación trade a trade + TCA + bootstrap por bloques | Reabre el veredicto de rentabilidad; exige nuevo registro |
| **R10** | **A/B nativo de feed/fill** | Aislar `csv_path`, `series_mode` o `fill_model` muestra ventaja ≥ +820,18 con IC95 inferior > 0 y DD ≤ original | Un factor por corrida, mismo resto de config, hash de feed | Reabre la atribución; no autoriza cambiar el 8765 |
| **R11** | **Brecha de riesgo** | DD realizado sobre fills > 2.000 (1×) o pérdida de un evento > presupuesto de 1 % o límite diario incumplido | Curva de equity de fills + log de riesgo | Revisión de riesgo en ≤ 1 sesión, independiente de la rentabilidad |

### 5.3 Detalle de los dos criterios que más importan

**R6 — forward R33.** Se evalúa una sola vez al cierre de la 5.002.ª sesión, sobre `next_open` 1× salvo G3/G5 (2×). Gates: G0 neto > 0; G1 PF ≥ 1,10; G2 OOS 1× > 0; G3 OOS 2× > 0; G4 DD 1× ≤ 2.000; G5 DD 2× ≤ 2.000; G6 B4 ≤ 70 %; G7 bloque máximo ≤ 70 %; G8 ex-B4 > 0; G9 ≥ 5/6 bloques; G10 ≥ 60 fills; G11 conciliación exacta; G12 primario con IC95 inferior > 0 y p < 0,0015625. El piloto de 742 sesiones es una puerta de futilidad, no una confirmación. Cualquier cambio de config, feed o coste después de la primera captura anula el forward.

**R9 — ventaja con fills realistas.** No basta con que el neto suba: la ventaja tiene que sobrevivir al ledger ejecutable y no empeorar el DD. La evidencia actual no lo cumple (Δ +820,18 con p 0,7266, DD +86,64 peor, OOS negativo y −2.680,74 en las comunes). Un nuevo cálculo sobre la misma muestra no reabre nada; hace falta fills o TCA nuevos.

---

## 6. Lo que NO reabre el caso

Estas lecturas ya están incorporadas a la decisión. Volver a citarlas no es evidencia nueva:

- **El delta in-sample de R33/R34/R30** (6.429,92 / 6.268,62 / 4.291,10). Ya está en el pre-registro; sin forward no promociona.
- **El titular de TP3** (+2.036,54 same-feed) sin su ledger ejecutable (645,62; OOS −1.130,34).
- **La DB nativa** (4.883,88) o **`signal_price` controlado** (4.550,66) como prueba de rentabilidad: la brecha de 3.069,04 es supuesto de fill.
- **El 2× como aprobación** (+667,36): el DD de la viva es 2.284,92 > 2.000.
- **Un solo bloque o W4**: la concentración ya está medida y es la razón de los gates G6/G7.
- **El overlay de 5 contratos** (+18,62): ruido, y empeora OOS y ex-W4.
- **`min_stop` en P2 10/200**: base distinta; no es la viva 8/300.
- **Una relectura de W1–W6** o cualquier reoptimización sobre la misma muestra: es in-sample por construcción.
- **El paso del tiempo, la antigüedad de la config o la preferencia estética** por otros parámetros.
- **Una variante nueva sin pre-registro**: si no está declarada antes de ver el resultado, no reabre; se trata como exploración y no promociona.

---

## 7. Procedimiento de reapertura y control de cambios

1. **Declarar el criterio** (R1–R11) y el artefacto que lo verifica antes de ejecutar nada.
2. **Pre-registrar** la corrida: hipótesis, brazos, gates, muestra, feed, costes y regla de parada. Sin pre-registro no hay reapertura, solo exploración.
3. **Congelar hashes** de config, feed y costes antes de la primera captura; reverificarlos al cierre.
4. **Un solo cambio por corrida.** Nada de bundles que mezclen sizing, stop, validez y entrada.
5. **Evaluar una sola vez** al final; nada de mirar resultados intermedios y ajustar.
6. **Emitir un registro nuevo** con ID `DR-8765-AAAA-MM-DD-NN` que **sustituya explícitamente** a este. Mientras no exista, este registro sigue vigente.
7. **Sin autorización del usuario no se ejecuta** ningún run, cambio de config, reinicio ni activación de LIVE. El agente solo puede auditar en lectura.

**Regla de deriva:** un cambio de config sin registro que lo sustituya no es una reapertura; es deriva. Invalida la evidencia y devuelve el caso a R1.

**Vigencia:** este registro no caduca por calendario. Solo lo sustituye un registro posterior o un cambio de estado que active R1/R2.

---

## 8. Verificación de vigencia (solo lectura)

Desde la raíz del proyecto:

```bash
sha256sum profiles/live_8765/config.json \
  docs/protocolo_backtest.lock.json \
  reports/comparacion_viva_vs_original_raw_20261204/original_canonica_raw.json \
  data/bars.csv
```

Salida esperada:

```
1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c  profiles/live_8765/config.json
55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c  docs/protocolo_backtest.lock.json
fc64538d8b59e29299379168ce45fff723d5f9eb3d1c68213c97a4eb36bf4b49  reports/comparacion_viva_vs_original_raw_20261204/original_canonica_raw.json
1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a  data/bars.csv
```

Hash canónico (importa código del proyecto, no toca el proceso):

```bash
python -c "
import json
from pathlib import Path
from server.config import Settings
from server.experiments import config_sha256
s = Settings.model_validate(json.loads(Path('profiles/live_8765/config.json').read_text(encoding='utf-8')))
print(config_sha256(s))
"
```

Salida esperada: `479d9e3542c10ffda9ade099cc7a122811d7dd625c991fc5528023de6fa527c8`.

Proceso (sin API, sin POST):

```bash
netstat -ano | grep ":8765"
```

Esperado: `TCP 127.0.0.1:8765 ... LISTENING 16016`.

**No usar `--check` del generador como verificación de este registro:** ese modo consulta la API por GET. Es lectura, pero este acto no requiere tocar el 8765.

---

## 9. Limitaciones

- La comparación es **in-sample** W1–W6, no forward. No hay holdout usado ni muestra prospectiva.
- La **DB nativa** es `signal_price` y no un fill independiente; no sirve como prueba de rentabilidad.
- El **2×** es una re-simulación de coste, no un forward.
- El **entorno del proceso** no fue legible (`psutil` ausente); la config efectiva se acreditó por igualdad API↔archivo en la auditoría, no por variables de entorno.
- El **motor está detenido**: no hay sesión ni órdenes actuales.
- Varias palancas **no están aisladas** (`max_contracts`, `min_stop` en la viva): sus deltas mezclan selección, precio y tamaño.
- Este registro **no mitiga** el riesgo de cola de `max_sl_ticks=300`; solo lo declara.

---

## 10. Registro de cambios del documento

| Fecha | Cambio | Estado |
|---|---|---|
| 2026-12-05 | Creación del registro `DR-8765-2026-12-05-01`; congelación de la config `1b981d24…` y criterios R1–R11 | ACEPTADO — VIGENTE |

**Referencias:** auditoría `reports/auditoria_8765_manual_vs_original_20261205/AUDITORIA_8765_MANUAL_VS_ORIGINAL.md`; pre-registro `docs/PRE_REGISTRO_FORWARD_FAMILIA_033_034_V1_1_2026-12-05.md`; veredicto `reports/autoloop/VEREDICTO_CONFIG_8765_20261205.md`; brief `docs/BRIEF_DECISION_FAMILIA_033_034_2026-12-05.md`.
