# Pasos 1 y 2 — reprecio `next_open` y auditoría de fill con haircuts

**Run:** `REPRICE-FILL-8765-20261201`
**Fecha:** 2026-12-01
**Alcance:** solo lectura sobre el 8765. Cero llamadas a su API, cero aperturas de escritura de su DB, cero cambios de config, cero reinicios, cero órdenes y ningún commit. Se reejecutó el motor del proyecto con una copia congelada del perfil servido.

**Resultado en una frase:** las reglas manuales, repreciadas con `next_open`, rinden **1.481,62 USD** (no 4.550,66 ni 4.883,88); frente a la original son **+820,18 (+124,00%)**, pero el bootstrap pareado por sesión da **p=0,7266** e IC95% **[−3.646,70; +5.451,06]**, así que la ventaja sigue sin ser demostrable. El **efecto fill de 3.069,04 USD sí es distinguishable de cero** (p<0,0001). Los haircuts de ejecución cuestan **515,50 USD** con salidas fijas (all-in: 1.389,38), sin trasladar esa cifra al ledger.

---

## 1. Método y garantías

| Control | Valor |
|---|---|
| Config congelada | `profiles/live_8765/config.json` → `live_config_snapshot_20261201.json`, SHA256 `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` antes y después |
| Motor | `server.backtest._simulate` con el harness de `reports/backtest/_manual_common.py` |
| Ventanas | W1–W6, 362 sesiones, 2025-01-10 a 2026-06-30 |
| Dataset | `data/bars.csv`, SHA256 `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` |
| Capital | 25.000 por ventana (misma convención que el ledger original, no equity continuo de la DB) |
| Holdout | no usado (H1 sellado) |
| Brazos | `manual_signal` (config viva, `signal_price`) y `manual_next_open` (misma config, `next_open`) |
| Runtime | 314,2 s, 6 procesos |

El reprecio **no abre la DB** ni consulta el 8765: reejecuta las reglas con el dataset congelado. Los gates de paridad del diseño se cumplen al céntimo (tolerancia 0,05 USD).

---

## 2. Paso 1 — Reprecio de las reglas manuales con `next_open`

### 2.1 Paridad

| Brazo | Trades | Neto USD | Retorno s/25k | DD USD | DD % | PF | Acierto | Expectancy | Fees | Max qty |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `manual_signal` | 72 | **4.550,66** | 18,20% | 1.330,82 | 4,80% | 1,58 | 47,22% | 63,20 | 267,84 | 8 |
| `manual_next_open` | 72 | **1.481,62** | 5,93% | 2.054,46 | 7,78% | 1,17 | 47,22% | 20,58 | 262,88 | 8 |
| Original (`next_open`) | 38 | **661,44** | 2,65% | 1.967,82 | 7,14% | 1,13 | 31,58% | 17,41 | 178,56 | 5 |

Los dos brazos reproducen exactamente el harness canónico (`4.550,66` y `1.481,62`), con 72 trades y max qty 8. La diferencia con la DB viva (`4.883,88`) es sizing/equity (238 vs 216 contratos), no fill: `4.883,88 − 4.550,66 = 333,22`, ya documentado y fuera de este reprecio.

### 2.2 Por ventana (neto USD)

| Ventana | Sesiones | Trades | `signal_price` | `next_open` | Original | Open − Original |
|---|---:|---:|---:|---:|---:|---:|
| W1 | 54 | 19 | 1.486,16 | 359,88 | 364,82 | −4,94 |
| W2 | 61 | 8 | 291,98 | 71,48 | 268,40 | −196,92 |
| W3 | 63 | 18 | −166,72 | −883,72 | −110,46 | −773,26 |
| W4 | 63 | 10 | 2.687,98 | 2.601,98 | 2.034,12 | +567,86 |
| W5 | 60 | 5 | −389,56 | −376,06 | −1.036,52 | +660,46 |
| W6 | 61 | 12 | 640,82 | −291,94 | −858,92 | +566,98 |
| **Total** | **362** | **72** | **4.550,66** | **1.481,62** | **661,44** | **+820,18** |

El reprecio no mejora el resultado: **empeora 3.069,04** el neto y **723,64** el drawdown respecto a `signal_price`. Cuatro de seis ventanas quedan por debajo de la original con el mismo fill.

### 2.3 Derivados

- **Efecto fill:** `4.550,66 − 1.481,62 = 3.069,04` USD; **42,63 USD/trade**; 78,91% del delta harness signal−original y 72,68% del delta DB−original.
- **Delta repreciado vs original:** `1.481,62 − 661,44 = +820,18` USD (**+124,00%**).
- **Delta headline del harness vs original:** `4.550,66 − 661,44 = +3.889,22`.
- **DD:** `2.054,46 − 1.330,82 = +723,64` (el manual repreciado tiene peor DD que su propia contabilidad).

---

## 3. Paso 2 — Auditoría de fill factible por operación, con haircuts

72 operaciones leídas de la DB en `mode=ro` (hash `4b56cb4e…`) y la serie MNQ ajustada por roll (`1c80da8b…`). Las salidas y la qty son las registradas: **solo cambia el precio de entrada**. Los haircuts son adversos y acumulables por escenario.

### 3.1 Factibilidad

| Control | Resultado |
|---|---:|
| Operaciones con barra de entrada | 72/72 |
| Fill dentro de la barra registrada | 40/72 |
| Nivel pasivo llenable en la barra de fill | 49/72 |
| No llenable en la barra de fill | 23/72 |
| Nunca llenable entre fill y salida | **9/72** |
| Mismatch de contrato | 0 |
| Retardo señal→fill | 120 s a 9.180 s |

Los 9 trades «nunca llenables» son la evidencia dura de que `signal_price` no es un fill ejecutable: el precio señalado no se tocó en ninguna barra antes de la salida. Aportan **4.028,88 de 4.883,88** (82,5%) del neto DB según la auditoría previa.

### 3.2 Escalera de haircuts (salidas fijas, qty registrada, 238 contratos)

| Escenario | Slip | Latencia | MOC | Neto USD | DD USD | Δ vs base | Peor/Mejor/Igual vs DB |
|---|---:|---:|---:|---:|---:|---:|---|
| `raw_next_open` | 0 | 0 | 0 | **2.023,88** | 1.783,78 | +119,00 | 51 / 19 / 2 |
| `engine_slip1` (base) | 1 | 0 | 0 | **1.904,88** | 1.807,28 | 0,00 | 53 / 19 / 0 |
| `slip2` | 2 | 0 | 0 | 1.785,88 | 1.830,78 | −119,00 | 53 / 18 / 1 |
| `slip3` | 3 | 0 | 0 | 1.666,88 | 1.854,28 | −238,00 | 54 / 18 / 0 |
| `latency1_slip1` | 1 | 1 | 0 | 1.746,38 | 1.850,28 | −158,50 | 52 / 20 / 0 |
| `latency1_slip2` | 2 | 1 | 0 | 1.627,38 | 1.873,78 | −277,50 | 52 / 19 / 1 |
| `all_in` | 2 | 1 | 2 | **1.389,38** | 1.920,78 | **−515,50** | 53 / 18 / 1 |

**Lecturas:**

- `raw_next_open` reproduce el gate G4 del diseño: **2.023,88**, impacto **2.860,00** (39,72/trade) y **51/19/2**.
- Cada tick extra de slippage cuesta **119,00 USD** (238 contratos × 0,50). Dos ticks: −238,00.
- Una barra de latencia cuesta **158,50 USD**; el MOC de 2 ticks, **238,00**.
- El corte all-in cuesta **515,50** frente a la base con slippage de motor y **634,50** frente al open puro (31,4% del neto de 2.023,88).
- En ningún escenario la entrada queda más allá del stop o del target (**0/72**): los haircuts no generan operaciones absurdas.
- **Límite:** son salidas fijas. No se puede sumar 515,50 al ledger de 1.481,62; el ledger con latencia/MOC no se midió. La escalera aísla el coste de ejecución, no re-simula salidas.

---

## 4. Bootstrap pareado por sesión

Método: bloques móviles circulares, unidad sesión, 362 sesiones, bloque 20 (`ceil(sqrt(362))`), 10.000 remuestras, semilla 20250102, IC95% percentil. Las sesiones sin operación valen 0 y el pareado es por la misma fecha.

| Contraste | Punto USD | IC95% | p bilateral | Días activos |
|---|---:|---|---:|---:|
| `manual_next_open − original` (mismo fill) | **+820,18** | [−3.646,70; +5.451,06] | **0,7266** | 77 |
| `manual_signal − manual_next_open` (efecto fill) | **+3.069,04** | [+1.363,67; +4.883,31] | **<0,0001** | 72 |
| `manual_signal − original` (headline harness) | +3.889,22 | [−687,32; +8.814,49] | 0,0996 | 78 |
| `all_in − engine_slip1` (haircut) | **−515,50** | [−1.513,51; +290,01] | 0,2520 | 71 |

### 4.1 Reconciliación del p=0,501 citado antes

El `p=0,501` con IC [−1.865,60; +3.018,68] que citaban los informes previos **no es un bootstrap por sesión: es un bootstrap de 6 ventanas** (unidad=ventana, n=6, semilla 20251126). Se reprodujo exactamente:

| Ventana | W1 | W2 | W3 | W4 | W5 | W6 |
|---|---:|---:|---:|---:|---:|---:|
| Δ `next_open − original` | −4,94 | −196,92 | −773,26 | +567,86 | +660,46 | +566,98 |

- Bootstrap de 6 ventanas (semilla 20251126): **p=0,501**, IC **[−1.865,60; +3.018,68]**.
- Bootstrap de 362 sesiones (semilla 20250102, este trabajo): **p=0,7266**, IC **[−3.646,70; +5.451,06]**.
- El lock de pre-registro documenta la misma diferencia con semilla 20261201: p unilateral 0,3644, bilateral 0,7288.

**Conclusión:** la inferencia correcta para el delta es la de sesiones (p≈0,73); el 0,501 era una sensibilidad de 6 bloques. En ambos casos el IC incluye cero y la conclusión no cambia.

### 4.2 Lo que sí es significativo

El **efecto fill** (3.069,04) tiene IC que excluye cero con p<0,0001: no es ruido de muestreo, es una diferencia sistemática de medición. Es la confirmación estadística de que el headline `signal_price` no es comparable con un fill ejecutable.

El haircut all-in es negativo en punto (−515,50) pero su IC incluye cero (p=0,252): la dirección es consistente (53 de 72 operaciones empeoran), pero con 71 días activos no se distingue del ruido.

---

## 5. Qué cambia en el veredicto

1. **Confirmado:** la ventaja headline es fill. Repreciar las mismas reglas con `next_open` deja **1.481,62**, no 4.550,66/4.883,88.
2. **Confirmado:** el delta repreciado frente a la original (+820,18, +124,00%) **no es significativo** (p=0,7266 por sesión; 0,501 legacy por ventana) y **empeora el DD** en 86,64 USD.
3. **Nuevo y robusto:** el efecto fill es significativo (p<0,0001). No es una opinión: es una desviación sistemática de 3.069,04 USD.
4. **Nuevo:** la ejecución adversa (latencia 1 barra, slip 2, MOC 2) cuesta 515,50 USD sobre salidas fijas; el neto de esas 72 operaciones baja de 2.023,88 a 1.389,38. No se traslada al ledger.
5. **Decisión:** no se adopta nada en el 8765. Cualquier mejora de estrategia debe juzgarse sobre el **ledger repreciado con `next_open`** (1.481,62), no sobre la escalera de salidas fijas ni sobre el headline. La primera palanca sigue siendo P0 (medir así); la primera hipótesis de estrategia sigue siendo `retr30`, que aún no se ha probado contra este ledger.

---

## 6. Límites

- **Selección:** los 72 trades están condicionados al fill `signal_price`; el reprecio no regenera señales. No es un backtest exento de sesgo de selección.
- **Capital:** 25.000 por ventana (convención del harness original), no equity continuo de la DB. Por eso el reprecio da 216 contratos y la DB 238.
- **Salidas:** la escalera de haircuts usa las salidas registradas; no re-simula stops/targets con la nueva entrada. El ledger con latencia/MOC no se midió.
- **Latencia:** el motor no modela un fill desplazado una barra; la latencia se aproxima en la auditoría, no en el ledger.
- **2× y OOS:** no se ejecutaron. El holdout H1 sigue sellado.
- **Original:** es un backtest local, no una cuenta viva.

---

## 7. Artefactos, hashes y reproducción

| Rol | Ruta | SHA256 |
|---|---|---|
| Reprecio (ledger + series + trades) | `reports/reprice_fill_audit_20261201/reprice_20261201.json` | ver `SHA256SUMS` |
| Auditoría de haircuts | `reports/reprice_fill_audit_20261201/fill_audit_haircuts_20261201.json` | ver `SHA256SUMS` |
| Bootstrap pareado | `reports/reprice_fill_audit_20261201/paired_bootstrap_20261201.json` | ver `SHA256SUMS` |
| Snapshot de config | `reports/reprice_fill_audit_20261201/live_config_snapshot_20261201.json` | `1b981d24…d945f81c` |
| Runners | `reprice_manual_20261201.py`, `fill_audit_haircuts_20261201.py`, `paired_bootstrap_20261201.py` | ver `SHA256SUMS` |
| Verificador | `verify_reprice_fill_20261201.py` | **85/85 checks, exit 0** |

```bash
PYTHONDONTWRITEBYTECODE=1 python reports/reprice_fill_audit_20261201/reprice_manual_20261201.py
PYTHONDONTWRITEBYTECODE=1 python reports/reprice_fill_audit_20261201/fill_audit_haircuts_20261201.py
PYTHONDONTWRITEBYTECODE=1 python reports/reprice_fill_audit_20261201/paired_bootstrap_20261201.py
PYTHONDONTWRITEBYTECODE=1 python reports/reprice_fill_audit_20261201/verify_reprice_fill_20261201.py
sha256sum -c reports/reprice_fill_audit_20261201/SHA256SUMS
```

El reprecio tarda ~314 s (6 procesos). El resto, segundos.

---

## 8. No mutación

| Control | Resultado |
|---|---|
| Config viva antes/después | `1b981d24…d945f81c` sin cambio |
| DB viva | `4b56cb4e…dedab07a`, abierta solo `mode=ro` + `query_only` |
| Proceso 8765 | PID 16016, arranque 2026-11-25 17:16:56, sin reinicio |
| Peticiones al 8765 | 0 |
| Órdenes / estrategia | 0 / no ejecutada en el 8765 |
| Holdout | no usado |
| HEAD | `58beff9`, sin commit ni push |
| Artefactos fijados | `improvement_proposals`, `live_base_bootstrap`, `fill_audit_8765_20261126`, matriz de costes y ledgers originales sin cambio |
