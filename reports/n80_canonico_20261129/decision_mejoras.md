# Memo de decisión — Mejoras de estrategia 8765

**Fecha:** 2026-11-29 · **Estado:** cierre de misión · **Fuente de verdad:** `reports/n80_canonico_20261129/n80_canonico_20261129.json` (`00277bbf57bbf30e…`).

**Alcance:** 1x. No se consultó el 8765, no se abrió su SQLite, no se leyó `data/bars.csv` ni H1, no se tocó `profiles/live_8765/config.json` y no se hizo commit.

## 0. Resumen ejecutivo

- **Manual L−C:** publicado **+820,18 USD** (p 0,7262); N80 nominal **23.311,263512** (23.312) y corregido **47.625,719207** (47.626). Pero el ejecutable es **-1.476,38 USD** (p 0,4974) y el N80 fill-adjusted **no aplica**. El manual no se rescata con más muestra.
- **Retr30 R−L:** publicado **+2.809,48 USD** (p 0,1396), ejecutable **+1.604,26 USD**; N80 corregido publicado **2.628,439873** (2.629) y fill-adjusted 1c **1.742,066382** (1.743). Es la mejor mejora y la de menor N80 fill-adjusted de los tres brazos.
- **Tp30 T−L:** publicado **+2.036,54 USD** (p 0,0998), ejecutable **+1.451,86 USD**; N80 fill-adjusted **2.477,570047** (2.478). Segunda opción, no primera.
- **Excl 11:30–12:30:** publicado **+1.381,12 USD** (p 0,4268); N80 corregido **9.397,306413** (9.398) **provisional**, sin auditoría de fills. No gastar todavía.
- **742 sesiones no bastan en ningún brazo:** cubren **42,6 %** del fill de retr30, **28,2 %** del publicado, **29,9 %** de tp30 y **7,9 %** de excl.

## 1. Veredicto de rentabilidad del manual

| Métrica | Valor canónico |
|---|---|
| Δ publicado | +820,18 USD |
| SE publicado | 2.330,05 USD |
| p publicado | 0,7262 |
| N80 nominal | 23.311,263512 (23.312) |
| N80 corregido | 47.625,719207 (47.626) |
| Δ ejecutable | -1.476,38 USD |
| SE ejecutable | 2.165,27 USD |
| p ejecutable | 0,4974 |
| N80 fill-adjusted | **no aplica** |
| Sesiones | 368 |

El brazo manual del registro es **L (8/300/210/24) − C original (5/200/150/12)**, comparado con `next_open`; la config viva registrada usa `signal_price`. El set ejecutable excluye los no-fills auditados de L y C. El resultado es el mismo que ya fijó el registro: **el +820,18 publicado se convierte en −1.476,38 ejecutable**.

Este memo no reejecuta el `signal_price` del 8765: usa el brazo canónico `next_open` y su auditoría ejecutable, que es la evidencia disponible sin tocar el puerto. Si el `signal_price` difiere, el set ejecutable auditado sigue siendo la lectura conservadora.

**Por qué no se rescata con más muestra:** el N80 fill-adjusted no existe porque el delta ejecutable es negativo. Sumar sesiones estrecharía un intervalo alrededor de un efecto negativo, no lo convertiría en positivo. El **47.626** corregido es una potencia del efecto publicado, no un presupuesto válido para el manual ejecutable. Antes de gastar muestra hay que corregir fills/ejecución.

## 2. Prerrequisito: fills ejecutables (no rankeado)

**Qué cambia:** alinear backtest y ejecución con un fill ejecutable (`next_open`/`marketable`) y auditar los no-fills; no tratar `signal_price` como si fuera ejecutable. **No es una mejora de edge rankeable:** es una condición para que el manual tenga un delta positivo que valga la pena medir.

**Evidencia:** `arms.manual.published.delta_usd` = +820,18 y `arms.manual.fill_adjusted.delta_usd` = -1.476,38; `arms.manual.fill_adjusted.status` = `no_aplica`. El registro no demuestra que corregir fills recupere el publicado; solo demuestra que el publicado no es ejecutable. Etiqueta: **hipótesis de ejecución**, no edge probado.

**Coste:** medio (modelo de ejecución/auditoría). **Validación:** fill rate y delta ejecutable > 0 antes de calcular N80; si sigue ≤0, no hay mejora que validar con muestra.

## 3. Mejoras ordenadas por rentabilidad esperada

| # | Mejora | Δ publicado | Δ ejecutable | N80 fill corregido | Sesiones | p |
|---|---|---|---|---|---|---|
| 1 | **Retr30** | +2.809,48 | +1.604,26 | 1.742,066382 (1.743) | 1.743 / 2.629 | 0,1396 |
| 2 | **Tp30** | +2.036,54 | +1.451,86 | 2.477,570047 (2.478) | 2.478 | 0,0998 |
| 3 | **Excl** | +1.381,12 | +1.381,12* | 9.397,306413 (9.398)* | 9.398* | 0,4268 |

`*` excl es provisional y sin auditoría de fills; su fill-adjusted no está fijado.

### 3.1 Retr30 — la mejor mejora

**Qué cambia:** `strategy.or_retracement_pct: 0,382 → 0,30`. **Mecanismo (hipótesis):** entrada más cerca del OR y antes; el registro mide el agregado, no separa precio de selección/fill, así que no se presenta como mecanismo probado.

**Magnitud:** Δ publicado **+2.809,48 USD**; Δ ejecutable **+1.604,26 USD**; N80 nominal **1.286,537097** (1.287), corregido publicado **2.628,439873** (2.629) y fill-adjusted 1c **1.742,066382** (1.743); ops 242 / 494 / 303. p publicado **0,1396**.

**Evidencia:** `arms.retr30` del registro: el delta ejecutable sigue positivo y el N80 fill-adjusted 1c es menor que el corregido publicado. El 667 del cierre es una sensibilidad nominal dinámica: su nominal exacto es 666,831978 (667) y su corregido 1.362,360839 (1.363); no sustituye al 1.742,066382 fill 1c.

**Coste:** bajo en código (una clave); alto en evidencia (1.743–2.629 sesiones). **Validación:** forward R vs L, `next_open`, 1x; 1.743 mínimo y 2.629 conservador; p<0,05 corregido, delta ejecutable>0, OOS positivo. **Mata:** delta≤0 o p≥0,05 corregido.

### 3.2 Tp30 — segunda opción

**Qué cambia:** `strategy.tp_rr: 2,0 → 3,0`. **Mecanismo (hipótesis):** objetivo más largo para capturar colas ganadoras; menor win rate y mayor avg win. El fill-adjusted sube el N80, así que es menos atractiva que retr30.

**Magnitud:** Δ publicado **+2.036,54 USD**; Δ ejecutable **+1.451,86 USD**; N80 nominal **1.101,790453** (1.102), corregido **2.250,996077** (2.251) y fill-adjusted **2.477,570047** (2.478); ops 219 / 448 / 485; p **0,0998**.

**Evidencia:** `arms.tp30`; el fill-adjusted 2.478 es mayor que el corregido publicado 2.251, así que no se puede presentar como más barato que retr30. **Coste:** bajo en código; 2.478 sesiones. **Validación:** forward T vs L, 1x dinámico, p<0,05 corregido, delta ejecutable>0; 2x no medido, fuera de alcance. **Mata:** delta≤0 o p≥0,05.

### 3.3 Excl 11:30–12:30 — no gastar todavía

**Qué cambia:** `risk.entry_exclusion_start=11:30` y `entry_exclusion_end=12:30`. **Mecanismo (hipótesis):** evitar la franja de mediodía reduce stops y DD. La variante es sobre manual 10/300, no sobre la manual viva 8/300.

**Magnitud:** Δ publicado **+1.381,12 USD** (p **0,4268**); N80 nominal **4.599,680377** (4.600) y corregido **9.397,306413** (9.398) **provisional**; ops 559 / 1.142; fill status `provisional_sin_auditoria`.

**Evidencia:** `arms.excl`; no hay auditoría de fills y el N80 es ~9.398. **Coste:** bajo en código (dos claves), muy alto en evidencia. **Validación:** primero auditar las operaciones de excl y reproducirlas en 8/300; después forward 1x dinámico de 9.398 provisionales. **Mata:** p≥0,05, delta≤0 o auditoría que cambie el signo.

## 4. Asignación de forward

| Prioridad | Brazo | Mínimo | Conservador | Ops | Decisión |
|---|---|---|---|---|---|
| 1 | **Retr30** | 1.743 | 2.629 | 303–494 | **Único forward recomendado** |
| 2 | **Tp30** | 2.478 | 2.478 | 485 | Solo si retr30 falla o hay presupuesto |
| 3 | **Excl** | 9.398* | 9.398* | 1.142 | No gastar hasta auditar fills |
| — | **Manual** | 0 / N/A | 0 | — | Cero: corregir fills/ejecución |

**742 no basta en ningún brazo.** Cubre **42,6 %** del N80 fill de retr30, **28,2 %** del corregido publicado, **29,9 %** de tp30 y **7,9 %** de excl. No es un N80: es un presupuesto que queda corto.

**Qué se gana por sesión frente al manual.** La tabla usa Δ/N80 corregido: no es P&L por sesión, es una medida de eficiencia de muestra. El manual no tiene un USD/sesión positivo: su delta ejecutable es negativo, así que asignarle muestra no compra retorno.

| Brazo | Δ publicado/N80 corregido | Δ fill/N80 fill corregido | Lectura |
|---|---|---|---|
| Manual | 0,0172 | — | Publicado no ejecutable; fill negativo. |
| Retr30 | 1,0689 | 0,9209 | Mejor eficiencia. |
| Tp30 | 0,9047 | 0,5860 | Segundo. |
| Excl | 0,1470 | — | Provisional; mucho N80. |

Si se gasta un solo forward, **retr30** con **1.743** mínimo y **2.629** conservador. Tp30 exigiría **2.478**; excl **9.398** provisionales y antes una auditoría de fills. El manual no recibe muestra.

## 5. Riesgos y qué invalidaría cada recomendación

| Riesgo | Afecta | Qué invalidaría |
|---|---|---|
| p 0,1396, selección 32, sizing 2.629 dinámico vs 1.743 1c | Retr30 | Forward con delta≤0, p≥0,05 corregido u OOS no positivo. |
| p 0,0998; fill N80 2.478 > publicado 2.251; 2x no medido | Tp30 | Delta≤0, p≥0,05 corregido o exigencia de 2x para promocionar. |
| p 0,4268; 4.600/9.398 provisionales; sin auditoría de fills; manual 10/300 | Excl | Auditoría de fills que cambie el signo o p≥0,05. |
| El +820,18 publicado es −1.476,38 ejecutable | Manual | Validar con más muestra sin corregir fills. |
| Bases 368/362, tp30 fill normal, 2x fuera, N80 agregado | Todos | Comparar filas como si fueran el mismo estimando. |

Limitaciones del registro que este memo hereda: bases mezcladas 368/362; fill-adjusted de tp30 por aproximación normal, no bootstrap circular; excl sin auditoría de fills; retr30 2.629 dinámico vs 1.743 1c; 2x fuera de alcance; N80 no corrige selección de 32 ni valida el mecanismo.

## 6. Auditoría pendiente para subir la confianza

1. **Retr30 (principal):** forward independiente de **1.743** mínimo / **2.629** conservador, R vs L, `next_open`, 1x; deltas por sesión 1c y dinámico; bootstrap por bloques; auditoría de fills R/L. **Sin 8765:** perfil shadow/forward separado o ledger de fase 0; no consultar el endpoint.
2. **Tp30:** **2.478** sesiones, bootstrap circular y resolución del 2x; el 2x no está medido de forma consistente.
3. **Excl:** auditar las operaciones de excl, obtener IDs `never_fillable_before_exit` y reproducir en manual 8/300; solo después considerar **9.398** provisionales.
4. **Manual:** auditoría de ejecución (fill rate y delta ejecutable). Si el delta sigue ≤0, no hay N80 que calcular; el problema es fills/señal, no potencia.

**Qué dato falta:** un forward independiente no reutilizado de W1–W6 y una auditoría de fills por trade. **Cómo obtenerlo sin tocar 8765:** pre-registrar y correr en un perfil shadow/forward separado, o reanalizar el ledger de fase 0; nunca consultar el 8765 ni modificar `profiles/live_8765/config.json`.

## 7. Verificación de cifras contra el registro

El generador copió **80** figuras de rutas canónicas y, tras escribir el memo, releyó el JSON y comparó cada una contra la misma ruta. Resultado: **80/80 OK**.

El Markdown muestra 6 decimales para N80 y 2/4 para dinero/p; el JSON `figures` conserva el float completo y la comparación se hizo sobre esos floats, no sobre el texto redondeado. Las sesiones y ops son enteros exactos.

| Cifra | Memo | Ruta canónica |
|---|---|---|
| Manual N80 nominal | 23.311,263512 | `arms.manual.nominal.n80_exact` |
| Manual N80 corregido | 47.625,719207 | `arms.manual.corrected.n80_exact` |
| Manual Δ ejecutable | -1.476,38 | `arms.manual.fill_adjusted.delta_usd` |
| Retr30 N80 nominal | 1.286,537097 | `arms.retr30.nominal.n80_exact` |
| Retr30 N80 corregido | 2.628,439873 | `arms.retr30.corrected.n80_exact` |
| Retr30 N80 fill | 1.742,066382 | `arms.retr30.fill_adjusted.corrected.n80_exact` |
| Retr30 667/1.363 | 666,831978/1.362,360839 | `sensitivity.retr30_bootstrap_dynamic_368` |
| Tp30 N80 nominal | 1.101,790453 | `arms.tp30.nominal.n80_exact` |
| Tp30 N80 corregido | 2.250,996077 | `arms.tp30.corrected.n80_exact` |
| Tp30 N80 fill | 2.477,570047 | `arms.tp30.fill_adjusted.corrected.n80_exact` |
| Excl N80 nominal | 4.599,680377 | `arms.excl.nominal.n80_exact` |
| Excl N80 corregido | 9.397,306413 | `arms.excl.corrected.n80_exact` |
| Retr30 mínimo/conservador | 1.743/2.629 | `conclusion.by_arm.retr30` |
| Tp30 / excl | 2.478/9.398 | `conclusion.by_arm` |
| 742: R fill/publicado | 42,6 %/28,2 % | `conclusion.vs_742` |

**Fuente:** `reports/n80_canonico_20261129/n80_canonico_20261129.json` — `00277bbf57bbf30e37137cb8428272be0633c5f2152e7e68c3404e0eb1fead05`. **HEAD:** `58beff9`. **Cambios nuevos fuera del directorio:** `[]`.

**Nota de árbol:** el repositorio ya tenía cambios preexistentes fuera de `reports/n80_canonico_20261129/` (incluido `profiles/live_8765/config.json`); no se revirtió nada. Esta misión solo añade archivos dentro del directorio del registro.

