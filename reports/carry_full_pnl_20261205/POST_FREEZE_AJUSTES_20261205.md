# Ajustes post-freeze — 2026-12-05

**Estado:** equivalencia verificada. No cambia reglas, costes, ventana, gates ni resultados.
**Veredicto:** bot `NO_CHANGE`; carry OOS `NO-GO` (fallan E3/E4/E5).

## 1. Copias ejecutadas (fuente de auditoría)

`ejecutado_20261205/` conserva los scripts que produjeron los artefactos sellados.
Sus SHA-256 coinciden con el freeze `c0b29ddf…`:

| Script | SHA-256 | Coincide con |
|---|---|---|
| `build_carry_full_pnl_20261205.py` | `bf929d0072d7d53f5e900639c13b9bc9887d02c26f3618b84a34dd6cfefe08af` | `build.builder` del freeze |
| `btc_full_pnl_quality_gate.py` | `59dd11dacb79657fda3b8d5eb6cce9c8e43dc63d8e9737cf6227797ffd0d5f4b` | `gates.v2.tool` del freeze |
| `run_carry_full_pnl_20261205.py` | `2d26e7cf1746801698f88f3d19506d65903a132bdbda22ae0e244da61345fa83` | ejecutado (el freeze registra el path) |
| `freeze_carry_full_pnl_20261205.py` | `3e9e678d2a301d2cf0ebb8ee6302b0df1a31aaf27adb80b4d8d9f91cebe52f1c` | ejecutado |

Estas copias son las que valida la auditoría; las versiones vivas no sustituyen al
freeze.

## 2. Versiones vivas y clasificación de diferencias

| Archivo | Diferencia | Clasificación | Hash vivo |
|---|---|---|---|
| `scripts/build_carry_full_pnl_20261205.py` | fuera `import re`, el `status` de `fetch` y los imports locales (`csv`, `time` al top); `fetch` devuelve `bytes \| None`; `entry["market"]` **se conserva** (revertido) | inerte, salvo `entry["market"]`, que se revirtió porque la procedencia sellada lo contiene | `6368c0bfaeca945bccff3c078a266285efc6214db06b853820e68c00aff79534` |
| `tools/btc_full_pnl_quality_gate.py` | `self.files` inicializado en `__init__`; D7 usa `SOURCE_RE` + longitud del tag | inerte / equivalente (probado abajo) | `ab389d4466af97a6bf33f330c8d697bc513452d6596bc25a56f9810f1f26dcf8` |
| `scripts/run_carry_full_pnl_20261205.py` | fuera `IM_RATE`, la asignación `freeze =` sin uso y el acumulador muerto `costs_by_year[...] += 0.0` | inerte (0 lecturas, función idéntica, suma de 0.0) | `143d2f2087d0b8913a96f4bdcd15c4f3f59903e1a3f941ec02ac5c009feb0d1f` |

## 3. Evidencia de equivalencia

### 3.1 Gate v2 sobre el manifiesto sellado

El gate es de solo lectura. La copia sellada calcula `ROOT` desde su ubicación, así que
se copió a `tools/_exec_gate_equiv_20261205.py` (misma profundidad, mismo hash
`59dd11da…`) para que resolviera las rutas del proyecto; se ejecutó y se eliminó.

```bash
# copia sellada, mismo hash; se elimina al terminar
cp reports/carry_full_pnl_20261205/ejecutado_20261205/btc_full_pnl_quality_gate.py \
   tools/_exec_gate_equiv_20261205.py
PYTHONIOENCODING=utf-8 python tools/_exec_gate_equiv_20261205.py \
  --manifest reports/carry_full_pnl_20261205/MANIFEST_CARRY_FULL_PNL_20261205.json --json \
  > /tmp/gate_exec.json 2> /tmp/gate_exec.err
PYTHONIOENCODING=utf-8 python tools/btc_full_pnl_quality_gate.py \
  --manifest reports/carry_full_pnl_20261205/MANIFEST_CARRY_FULL_PNL_20261205.json --json \
  > /tmp/gate_live.json 2> /tmp/gate_live.err
cmp /tmp/gate_exec.json /tmp/gate_live.json
cmp /tmp/gate_exec.err /tmp/gate_live.err
```

Resultado:

- Exit **0/0**; **6/6 PASS** (D2–D7); `RESULT: PASS`.
- **stdout idéntico byte a byte**: SHA-256 `cdc71230770e3f9f684999e444936b4b05b53e584f22cc4b36a96774349134b9` en ambos.
- **stderr vacío en ambos**: SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`.
- `GATE_V2.log` sellado está en **cp1252** (0x97 = `—`); tras `iconv -f cp1252 -t utf-8`
  su texto es idéntico a las líneas PASS/RESULT de la salida viva. La única diferencia
  es el encoding del archivo, no el contenido.

### 3.2 D7: `SOURCE_RE` frente a `re.fullmatch`

Patrón vivo: `^BTCUSDT-8h-(\d{4}-\d{2}|\d{4}-\d{2}-\d{2})\.zip$`.

Se comparó la clasificación original (`re.fullmatch(r"BTCUSDT-8h-\d{4}-\d{2}\.zip", s)`
→ mensual, resto diario) con la viva (`SOURCE_RE.match` y longitud del tag 7) sobre
**20.981 nombres**:

- 60 mensuales (2022-01..2026-12) y 1.826 diarios (2022-01-01..2026-12-31).
- Mensuales/diarios con meses o días imposibles (`2022-13`, `2022-00`, `2022-01-32`).
- Inválidos: sin prefijo, minúsculas, `.ZIP`, sufijos, espacios, saltos de línea.
- 20.000 cadenas aleatorias.

Resultado: **1 divergencia**, del tipo «nombre mensual + `\n` final» (`fullmatch` lo
clasifica diario; `SOURCE_RE` mensual). Es **inalcanzable en D7**: antes de clasificar,
D7 exige que `source_file` esté en el conjunto `known` construido con los nombres de
URL de la procedencia, que no llevan salto de línea. En el corpus, **19.095** cadenas
fuera de `known` son rechazadas por ambas versiones en esa comprobación previa;
**d7_visible_mismatches = 0**.

Filas archivadas (10.770):

| Mercado | Filas | Archivos | Espacios en `source_file` | Fuera de `known` | Clasificación distinta | Modos por mes | Un solo modo | Declarado = derivado | Meses |
|---|---:|---|---:|---:|---:|---|---|---|---:|
| spot | 5.385 | 58 mensuales + 30 diarios | 0 | 0 | 0 | iguales | sí | sí | 59 |
| perp | 5.385 | 59 mensuales | 0 | 0 | 0 | iguales | sí | sí | 59 |

Conclusión: en el dominio que D7 puede ver, mismos meses, mismos modos y mismos
rechazos.

### 3.3 Builder

- `parse_zip`, `write_series` y `build_market` tienen **fuente idéntica** en vivo y
  ejecutado; `entry["market"]` se restauró.
- `month_rows`, `main` y `fetch` difieren solo en: el `status` no usado, la ubicación
  de imports y la forma de retorno de `fetch`.
- `status` tiene **0 lecturas** en el ejecutado; `re` tiene **0 lecturas** en ambos.
- `fetch` con cache-hit devuelve los mismos bytes en ambas versiones (la ejecutada
  devuelve `(bytes, "cache")`, la viva `bytes`); el llamador solo usa los bytes.
- La procedencia sellada contiene `market` en **59/59** meses; el gate y el runner no
  leen `month["market"]`.

No hay ZIPs archivados en el proyecto, así que **no se re-ejecutó el builder completo**
(requeriría red/descargas, prohibido). La única diferencia que cambiaba un artefacto
—`entry["market"]`— quedó revertida; el resto está probado inerte por AST y por el
segmento de cache.

### 3.4 Runner

- `IM_RATE`: **0 lecturas** en el ejecutado; eliminarlo no cambia nada.
- `freeze = verify_freeze()`: el local tiene **0 lecturas** dentro de `main` (1
  asignación); `verify_freeze` es **fuente idéntica** y solo lee/aborta, sin escribir.
- El bloque eliminado `if liquidation: costs_by_year[...] += 0.0` sumaba cero; los
  costes 2024 del resultado sellado son 37,5 y `37,5 + 0,0 == 37,5`.

Recomposición con el JSON sellado (sin re-ejecutar el OOS): identidad
`Neto = F + basis − 75 − writeoff = 6.469,93`; `net_2x = net_1x − 75`;
`Σ yearly = net_1x`; `drift = F − 8.053,08`; fórmulas E4/liquidación del terminal.
**Todas PASS**.

## 4. Qué no se hizo

- **No** se re-ejecutó el builder completo (sin ZIPs archivados; sin red).
- **No** se re-ejecutó el OOS ni el forward.
- **No** se modificaron las series, el manifiesto, el freeze, los logs ni el resultado.
- **No** se tocó el 8765, la DB, el holdout, los forwards 8775/8776, M2 ni la línea 0,22.
- El gate ejecutado y el vivo son de solo lectura; la copia temporal se eliminó.

El veredicto no cambia: bot `NO_CHANGE`, carry `NO-GO`. Las copias de
`ejecutado_20261205/` siguen siendo la fuente de auditoría.
