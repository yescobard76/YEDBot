# Pre-registro prospectivo — CARRY-E4-EXIT-20261205-01

**ID:** `CARRY-E4-EXIT-20261205-01`
**Revisión:** 1
**Fecha:** 2026-12-05
**Estado:** `DRAFT_PROSPECTIVE` — **no firmado**, `execution_authorized: false`
**Relación con el estudio previo:** continuación de `CARRY-DN-FULL-PNL-20261205-01`
(rev. 4 + AMEND-01), cuyo OOS válido fue **NO-GO**. Este documento **no re-ejecuta**
aquel estudio ni cambia su veredicto; pre-registra una variante nueva para una ventana
futura.

> **Bloqueo de datos.** La ventana 2026-12-01..2028-11-30 no existe todavía. La fase
> de datos queda **BLOQUEADA** hasta que cierre la ventana y Binance Vision publique
> la cobertura completa. No se usan proxies, datos sintéticos ni la ventana 2022-2026
> como sustituto. Este pre-registro no se ejecuta en este turno.

---

## 0. Resumen

| Elemento | Valor |
|---|---|
| Ventana | 2026-12-01T00:00Z → 2028-11-30T16:00Z |
| Marcas 8 h | **2.193** |
| Entrada | primera marca, open |
| Salida arm A | primera marca con `x_t ≤ 5 %` (misma marca) |
| Salida arms B/B2 | última marca |
| Costes | 75 USD round-trip a N=25.000 (30 bps); estrés 150 USD |
| Arm A (primaria) | 1× wallet (25.000), N=25.000, capital 50.000 |
| Arm B (sizing) | wallet 40.000, N=25.000, `W0/N=1,6`, capital 65.000 |
| Arm B2 (sizing) | N=15.625, wallet 25.000, `W0/N=1,6`, capital 50.000 |
| Decisión | `GO_A` / `GO_B` / `NO-GO`; **sin live** |
| Firma | pendiente |

---

## 1. Motivación

El OOS previo (ventana 2022-01..2026-11, 5.385 marcas) liquidó el **2024-12-16** con
`r_T = 2,260533`, por encima del límite E4 (`r ≤ 2,129820`) y cerca del de liquidación
(`2,236312`). Fallaron E3, E4 y E5; el funding (6.224,83) y el basis (−5,89) no eran el
problema. El neto de +6.469,93 fue un residuo de la pata spot, no carry.

De ahí salen dos correcciones candidatas, que este pre-registro congela **antes** de ver
la ventana nueva:

1. **Arm A — salir al romper E4.** En la calibración, la primera marca con E4=0 fue el
   **2024-11-22** (24 días antes de la liquidación); salir allí bloqueaba **+5.487,53**
   (10,98 % sobre 50.000) y evitaba el blow-up.
2. **Arm B/B2 — dimensionar para sobrevivir.** Con el mismo notional, un wallet de
   40.000 (`W0/N=1,6`) sobrevive el máximo de la calibración (`r=2,703845`,
   `f=0,352492`), que exige `W0/N ≥ 1,502240` para E4 y `≥ 1,366372` para no liquidar.
   La variante B2 recorta N a 15.625 con wallet 25.000 para lograr el mismo `W0/N=1,6`
   sin aportar capital extra de margen.

La calibración es **retrospectiva y no-OOS**; sirve para elegir parámetros y comprobar
viabilidad, no como evidencia del resultado prospectivo. El sesgo de haber elegido el
1,6 después de ver el máximo `r` es exactamente lo que la ventana nueva debe corregir.

---

## 2. Ventana y datos

| Elemento | Valor |
|---|---|
| Inicio | `2026-12-01T00:00:00Z` (primera marca) |
| Fin | `2028-11-30T16:00:00Z` (última marca) |
| Días | 731 (2028 es bisiesto) |
| Marcas 8 h | **2.193** = 731 × 3 |
| Fuente | Binance Vision spot y USDT-M perp, velas 8 h |
| Archivos | ZIP mensuales; si un mes es 404, **todos** sus diarios (un solo modo por mes) |
| Cobertura exigida | 100 % de las 2.193 marcas en spot y perp |
| Fallo de cobertura | **ABORT**: no se imputa, no se usa proxy ni sintético |

Los precios son el **open** de cada vela 8 h, usado como precio de ejecución y como
proxy del mark. La ventana se cierra cuando Binance Vision publica el mes 2028-11
(mensual o sus diarios). Hasta entonces, `data_phase = BLOCKED`.

---

## 3. Reglas comunes

### 3.1 Entrada

- `S_0`, `P_0`: open de la primera marca (2026-12-01T00:00Z).
- Notional `N = 25.000` (A y B) o `N = 15.625` (B2).
- Spot long: `q_s = N / S_0`.
- Perp short: `q_p = N / P_0`.
- Delta neutral en la entrada: `q_s·S_0 = q_p·P_0 = N`.
- Una sola entrada, una sola salida; sin rebalanceo, sin pirámide, sin reentrada.

### 3.2 Costes

- **30 bps round-trip sobre N**: 75 USD a N=25.000; 46,875 USD a N=15.625.
- Reparto: 37,50 USD a spot y 37,50 USD a perp a N=25.000 (15 bps round-trip por
  pata); escala lineal con N.
- Provisión íntegra en `t0`: el wallet arranca en `W_0 − 0,0015·N`; el coste de salida
  spot se descuenta en la equity final (`−0,0015·N`).
- Estrés E2: 150 USD a N=25.000 (60 bps round-trip), 93,75 USD a N=15.625.
- Sin impuestos, retiradas, borrow de spot ni impacto de mercado.

### 3.3 Funding

- `F_t = q_p · Σ_{i≤t} rate_i · P_i` (notional perp variable, no notional fijo).
- El funding de la primera marca se incluye (convención del estudio previo).
- `f_t = F_t / N`.

### 3.4 Wallet, margen y distancia

- `W_t = W_0 − 0,0015·N + N·(1 − r_t) + F_t`, con `r_t = P_t/P_0`.
- `MM_t = 0,005 · N · r_t` (mantenimiento 0,5 % del notional perp).
- `x_t = (W_t/(N·r_t) − 0,005) / 1,005`.
- `E_total,t = q_s·S_t − 0,0015·N + W_t`.
- `Neto = E_total,t − W_0 − N = F_t + basis_t − 0,003·N`, con
  `basis_t = q_s·(S_t − S_0) + q_p·(P_0 − P_t)`.
- El neto **no depende del tamaño del wallet**; el wallet solo decide la supervivencia.

### 3.5 Liquidación y shock

- Liquidación si `W_t ≤ MM_t`, es decir `x_t ≤ 0`.
- Shock desfavorable: `P` sube +5 % en la marca; el mantenimiento pasa a
  `0,00525·N·r_t` y el wallet resta `0,05·N·r_t`. La condición de supervivencia es
  `x_t > 0,05`; es el mismo test que E4.
- Si la marca ya es liquidable (`x_t ≤ 0`), la liquidación prevalece sobre cualquier
  salida.

### 3.6 Cierre

- Arm A: al trigger E4, en el open de esa misma marca.
- Arm B/B2: en el open de la última marca.
- `E_total` final descuenta el coste spot de salida ya provisionado; no se computa P&L
  después del cierre.

---

## 4. Arm A — salir al romper E4 (primaria)

### 4.1 Regla

En cada marca, tras actualizar wallet y funding:

1. Si `W_t ≤ MM_t` → **liquidación**; terminal; el arm falla E3/E4/E5.
2. `x_t = (W_t/(N·r_t) − 0,005)/1,005`.
3. Si `x_t ≤ 0,05` → **cerrar ambas patas en el open de esta marca**; terminal; no hay
   marcas posteriores.
4. Si no, continuar.

En `T`, si nunca se disparó, cerrar en el open de `T`.

### 4.2 Convención same-mark

La señal (`x_t`) y la ejecución (open de la misma marca) son simultáneas. Es una
convención de backtest, no una garantía de fill: el hueco entre la marca anterior
(`x > 5 %`) y la del trigger se realiza en la salida. El gate exige **ejecutar la
regla**, no un fill exacto en 5 %. Si el trigger llega con `x_t ≤ 0`, la liquidación
ocurre primero y el arm falla.

### 4.3 Gates A

| Gate | PASS si |
|---|---|
| E1_A | `Neto > 0` |
| E2_A | `Neto` con coste 150 > 0 |
| E3_A | sin liquidación y `DD ≤ 10 %` del capital (50.000) |
| E4_A | se ejecutó la regla: o (a) la primera marca con `x ≤ 5 %` cerró allí, todas las anteriores `x > 5 %`, sin marcas posteriores; o (b) ninguna marca con `x ≤ 5 %` y se mantuvo hasta `T` |
| E5_A | ninguna liquidación por shock +5 % antes del trigger; en el trigger la posición ya está cerrada y el shock no se aplica; si `x ≤ 0` en el trigger, falla |
| E6_A | ≥ 3 de los años 2026, 2027, 2028 con P&L positivo; los años posteriores al cierre cuentan 0 |
| E7_A | `F − 0,003·N > 0` |
| E8_A | `Neto` con `F_GO = N·Σ rate_i` (hasta el cierre) > 0 |

E4_A es la regla de salida; E5_A es la de shock. Un trigger ejecutado correctamente
puede tener un hueco desfavorable: se reporta, no se corrige.

---

## 5. Arms B y B2 — dimensionar para sobrevivir

### 5.1 Requisito

Para el máximo de la calibración (`r=2,703845`, `f=0,352492`):

- E4: `W_0/N ≥ 1,05525·r − 0,9985 − f = 1,502240`.
- No liquidación: `W_0/N ≥ 1,005·r − 0,9985 − f = 1,366372`.

Se elige **`W_0/N = 1,6`**: cubre E4 con 0,09776 de holgura y la liquidación con
0,23363. No se elige el mínimo (1,502240) para no depender de que el máximo histórico
se repita exactamente.

### 5.2 Arm B

- `N = 25.000`, `W_0 = 40.000`, `W_0/N = 1,6`, capital total **65.000**.
- Sin salida por E4: se mantiene hasta `T`; el exceso de wallet (15.000) es margen
  idle, no notional, y no cambia el P&L.
- Calibración: `Neto = 10.535,50` (16,21 % sobre 65.000), sin liquidación.

### 5.3 Arm B2

- `N = 15.625`, `W_0 = 25.000`, `W_0/N = 1,6`, capital total **50.000**
  (15.625 spot + 25.000 wallet + 9.375 caja idle).
- Sin salida por E4; se mantiene hasta `T`.
- Costes 46,875; calibración `Neto = 6.584,69` (13,17 % sobre 50.000).
- Es la variante de "mismo capital que el estudio original, menos notional": sobrevive
  sin aportar 15.000 extra, a cambio de recortar el P&L un 37,5 %.

### 5.4 Gates B/B2

| Gate | PASS si |
|---|---|
| E1 | `Neto > 0` |
| E2 | `Neto` con coste 2× > 0 |
| E3 | sin liquidación y `DD ≤ 10 %` del capital (65.000 en B; 50.000 en B2) |
| E4 | `x_t > 5 %` en **todas** las marcas |
| E5 | ningún shock +5 % liquida en ninguna marca |
| E6 | 3 de 3 años (2026, 2027, 2028) positivos |
| E7 | `F − coste > 0` |
| E8 | `Neto` con `F_GO` > 0 |

---

## 6. Gates de datos y freeze

Se ejecutan los gates congelados del estudio previo:

- **v1:** `tools/btc_data_quality_gate.py` (`--manifest`), cobertura y alineación.
- **v2:** `tools/btc_full_pnl_quality_gate.py` (`--manifest`), D2–D7:
  alineación spot/perp, sin duplicados, basis, procedencia y **un modo de fuente por
  mes** (mensual o diario; nunca mezcla).
- **D1:** 2.193/2.193 marcas cubiertas.
- Cualquier FAIL o cobertura incompleta → **ABORT**; no hay OOS.

El freeze se genera **después** de v1/v2 en exit 0 y **antes** de mirar el resultado.
Registra: este MD y JSON, los dos gates, el manifiesto, las series, la ventana, los
costes y los tres arms. Sin freeze válido no se ejecuta.

---

## 7. Decisión

| Resultado | Condición |
|---|---|
| `GO_A` | D1–D7 PASS y E1–E8 de A PASS |
| `GO_B` | D1–D7 PASS y E1–E8 de B PASS (se reporta B2 aparte) |
| `NO-GO` | cualquier gate de datos FAIL, o el arm primario A falla |

- **A es la primaria.** Si A falla y B pasa, el veredicto primario sigue siendo NO-GO;
  B se reporta como alternativa de sizing con su propio `GO_B`. Ningún cambio de
  primaria post-hoc.
- `GO_A`/`GO_B` no autorizan trading real: solo habilitan un plan forward separado.
- No se usa el resultado para cambiar reglas, costes, ventana ni gates.

---

## 8. Calibración retrospectiva (no-OOS)

Ventana 2022-01..2026-11 del estudio previo; **no** es la ventana prospectiva.

| Variante | Capital | Neto calibración | Retorno | Nota |
|---|---:|---:|---:|---|
| A: salir en primer E4 | 50.000 | **5.487,53** | 10,98 % | salida 2024-11-22, `W=2.342,62` |
| B: wallet 40.000 | 65.000 | **10.535,50** | 16,21 % | N=25.000, sin liquidar |
| B2: N=15.625 | 50.000 | **6.584,69** | 13,17 % | wallet 25.000, 9.375 idle |
| Original 1× | 50.000 | 6.469,93 | 12,94 % | liquidó 2024-12-16 |

`F_total = 10.602,79`; `basis = +7,71`; coste 75. El máximo `r` de la ventana fue
2,703845 (2025-10-06), con `f=0,352492`. Estas cifras solo justifican los parámetros
elegidos; no son un pronóstico.

---

## 9. Riesgos y límites

- **Same-mark:** señal y fill simultáneos; el hueco del trigger se realiza. En vivo el
  fill puede ser peor.
- **Mark proxy:** open 8 h, no mark price ni liquidación intra-vela; sin ADL, fondo de
  seguro ni cross-margin.
- **Funding:** las rates pueden cambiar; el funding de spot no se modela.
- **Una sola ruta:** dos años es una observación, no una distribución; no hay bootstrap
  prospectivo.
- **Sesgo de selección:** el 1,6 y el 15.625 salen del máximo observado en la
  calibración; la ventana nueva es la defensa.
- **Arm A recorta el upside:** si el perp no llega a E4, el arm A mantiene hasta `T` y
  cobra el carry completo; si llega pronto, sale y renuncia al resto.
- **Arm B/B2 inmovilizan margen:** el exceso de wallet no rinde; en un mercado tranquilo
  el retorno sobre capital baja.
- Sin impuestos, capacidad, impacto ni costes de oportunidad.

---

## 10. Secuencia de ejecución

1. **Firma** del operador: aprobar este MD y el JSON; registrar sus SHA-256 en
   `FIRMA_…json`. Sin firma, `execution_authorized` sigue en `false`.
2. **Freeze** con el script congelado; debe incluir la ventana, costes, arms, gates y
   hashes de este pre-registro.
3. **Esperar** a que cierre la ventana y exista cobertura 2028-11.
4. **Build** de las series con el builder congelado; v1 y v2; si FAIL → ABORT.
5. **Freeze del build**; una única pasada OOS.
6. **Informe** de A, B y B2 con gates, atribución anual, trigger/liquidación y veredicto.
7. **Sin live:** cualquier despliegue exige un plan forward aparte.

Si el runner aborta por un bug de implementación (como el A4 del estudio previo), se
corrige **solo el bug**, se documenta con hashes y no se cambian reglas. Si el
resultado es válido, es final: no se re-ejecuta.

---

## 11. Anti-cambio (A5)

Cualquier cambio en reglas, umbrales, costes, ventana, fuente o arms **después** de ver
datos de la ventana → **ABORT** y anulación de este pre-registro. La única excepción es
un bug de implementación que no altere la salida, documentado y con el hash nuevo. No
se re-ejecuta una pasada válida.

---

## 12. Firma

```
Estado:            DRAFT_PROSPECTIVE
signed:            false
execution_authorized: false
Firma requerida:   operador
```

Al firmar, el operador declara que las reglas, costes, ventana y gates de este
documento quedan congelados y que no se ejecutará hasta que exista la cobertura
completa. La firma debe incluir el SHA-256 de este MD y del JSON.

---

## Apéndice A — álgebra

```
r_t   = P_t / P_0
s_t   = S_t / S_0
f_t   = F_t / N
W_t   = W_0 - 0,0015·N + N·(1 - r_t) + F_t
MM_t  = 0,005·N·r_t
x_t   = (W_t/(N·r_t) - 0,005) / 1,005

E4:        r_t < (W_0/N + 0,9985 + f_t) / 1,05525
Liquidación: r_t ≥ (W_0/N + 0,9985 + f_t) / 1,005

Neto  = F_t + basis_t - 0,003·N
basis_t = q_s·(S_t - S_0) + q_p·(P_0 - P_t)
```

Con `W_0/N = 1` (A): `r_E4 = (1,9985 + f)/1,05525`, `r_liq = (1,9985 + f)/1,005`.
Con `W_0/N = 1,6` (B/B2): `r_E4 = (2,5985 + f)/1,05525`,
`r_liq = (2,5985 + f)/1,005`.

## Apéndice B — archivos

- Este pre-registro: `reports/carry_e4_exit_prereg_20261205/PRE_REGISTRO_CARRY_E4_EXIT_20261205.md`.
- Espejo estructurado: `…/PRE_REGISTRO_CARRY_E4_EXIT_20261205.json`.
- Sello: `…/SHA256SUMS`.
- Estudio previo (no modificado): `reports/carry_full_pnl_20261205/`, freeze
  `c0b29ddf…`, resultado `f5a8ba59…`, veredicto NO-GO.
