**La compuerta forward está APLICADA: fill `next_open`, guard de sesión y 8765 reiniciado. Monitor en 0/40, config nueva `bb8d…`, sin operaciones nuevas todavía.**

# Compuerta forward del test vivo — ORB MNQ

**Fecha:** 2026-12-14. **Estado:** parches aplicados y test reiniciado.  
**Corte efectivo:** `2026-12-14T03:50:00Z` (el sello decía `02:10:00Z`; el
reinicio real fue a las `03:50:45Z`, así que el corte se movió al minuto del
reinicio).  
**Preregistro:** `var/forward_vivo/preregistro.json` · SHA-256
`ea0169974578b91c53f137eab0d0f1a4c9709c25d915a6168a998336dcbd7a3c`, sin
cambios.  
**Activación:** `var/forward_vivo/activacion.json`.

## 1. Qué se aplicó

| Paso | Resultado |
|---|---|
| `git apply --check` de los dos parches | OK, los dos, en orden |
| `next_open.patch` (SHA `6b27c457…`) | Aplicado: `fill_model` `signal_price` → `next_open` |
| `pending_guard.patch` (SHA `f22a30c2…`) | Aplicado: guard de cierre y de cambio de día |
| Conjunto (`00f8e87d…`) | Aplicado |
| SHA de config antes | `7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514` |
| SHA de config después | `bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c` |
| `git apply --numstat` | config **1/1**, motor **9/0**: solo lo previsto |
| 8765 | Reiniciado por la tarea `YEDBot-8765`; `/api/config` devuelve `next_open` |
| Motor | `POST /api/bot/start` → `running`, `paper`, sin filtros |
| Reinicio del proceso | `03:50:45Z`; motor arrancado `03:51:05Z` |

El proceso viejo se paró con `POST /api/bot/stop` y después se terminó. No había
posición abierta (`open = 0`). La orden pendiente no se persiste: el guard la
cancela, no se convierte en una operación inventada.

## 2. Selección: lo nuevo no se mezcla con lo viejo

Una operación es nueva solo si cumple las dos condiciones:

1. `rowid > 254`.
2. `meta.config_sha256 == bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c`.

No se filtra por `entry_ts`: el replay reutiliza fechas históricas. El corte es
por inserción y config.

Al activar, la DB tenía `rowid` máximo **276**: 254 filas con `rowid <= 254` y
22 posteriores al corte sellado que siguen con la config vieja. Todas quedan
fuera. El monitor las cuenta como **antiguas post-corte** (hecho de activación,
no alerta) y solo avisa en rojo si aparece una config desconocida. No se borra
ni se edita nada.

**Cómo se forma la muestra nueva.** El replay vuelve a emitir las mismas señales
de 2023-2025, pero el motor las **descarta por id determinista** contra la DB
(`_traded_signals`): no se vuelven a operar ni se cuentan. La última señal vieja
es del `2025-12-24`. Por eso las operaciones nuevas solo pueden salir del tramo
del CSV que nunca se operó: del `2025-12-25` al `2026-06-30`, unos 6,2 meses.
Con 8,3 operaciones/mes eso da ~50, que coincide con las **49,8 esperadas**. Es
dato histórico no usado antes en la línea, no mercado en vivo.

**Aviso de honestidad.** A 8x, el replay tarda unas 10-12 horas de reloj en
llegar al tramo nuevo; hasta entonces el monitor marca 0/40 y ROJO por "sin
operaciones nuevas". Eso no es un fallo. Y aunque el tramo es dato no visto, es
histórico: un PASS aquí no es un forward de mercado real, es una validación
sobre un tramo histórico que no se usó para elegir nada. No sustituye a datos
nuevos de mercado.

## 3. Umbrales sellados

| Regla | Valor |
|---|---|
| Puntuación | Sin filtros: ni hora, ni volatilidad, ni bloqueos |
| Mínimo de operaciones nuevas | **40** |
| PASS | PF neto USD **≥1,335** y PF con costes dobles **≥1,10** |
| CLOSE | PF neto USD **≤1,00** con **≥40** operaciones |
| WATCH | Entre 1,00 y 1,335, o PASS de PF pero fallo de costes dobles |
| Muestra insuficiente | **NO CONCLUYENTE**; no se prorroga con la misma muestra |
| Miradas | **Una sola** el `2027-06-14T23:59:59Z` |
| Esperadas a la mirada | **49,8** (8,3/mes histórico; con replay a 8x no es tiempo real) |

**Costes dobles:** `pnl_double = pnl - fees`; se restan otra vez todas las
comisiones. Si no hay pérdidas y el neto es positivo, PF = infinito.

## 4. Monitor

```bash
python var/forward_vivo/monitor_forward.py
```

Salidas:

- `var/forward_vivo/estado.csv`: todas las filas paper con entrada, salida,
  duración, precio de señal, precio de entrada, slippage en ticks y USD, bruto,
  costes, neto, R, config, `status` e `included`.
- `var/forward_vivo/resumen.txt`: una pantalla con nuevas/40, neto, PF bruto,
  PF neto, PF con costes dobles, R medio, DD R y avisos.

Abre la DB con `mode=ro`, ordena por `rowid`, escribe de forma atómica y es
idempotente. Toma el corte efectivo de `activacion.json`.

Estado de hoy:

```text
ESTADO: ROJO
CONFIG: APLICADA bb8d0096
CORTE: 2026-12-14T03:50:00Z | MIRADA ÚNICA: 2027-06-14T23:59:59Z
NUEVAS: 0 / 40 | FALTAN: 40
ANTIGUAS EXCLUIDAS: 276 (config 7061: 276; rowid<=254: 254; post-corte 7061: 22)
TRAMO NUEVO: desde 2025-12-24 (el replay descarta señales ya operadas por id)
- ROJO: sin operaciones nuevas todavía; la compuerta no ha empezado a contar
```

El ROJO no es un fallo del arreglo: la config nueva está aplicada y el motor
corre. Es que todavía no hay ninguna operación cerrada con la config nueva. Las
22 filas post-corte con config vieja ya no tiñen el semáforo; se cuentan aparte.
El estado solo puede pasar a VERDE cuando haya operaciones nuevas y no haya
avisos de fill ni de cruce de día.

## 5. Panel de solo lectura

```bash
python var/forward_vivo/panel_readonly.py
```

Ruta local: **http://127.0.0.1:8779/**. Escucha solo en `127.0.0.1`.

- Cabecera **SOLO LECTURA** y hora de última lectura de datos.
- Nuevas/40 con barra de progreso; PF bruto, PF neto, PF con costes dobles;
  neto USD, R medio, DD R.
- Tabla de operaciones nuevas: entrada (ET y UTC), salida UTC, duración,
  dirección y qty, precio de entrada, slippage en ticks y USD, bruto, costes,
  neto y R.
- Estado del preregistro: sello, config aplicada, corte, única mirada y umbrales.
- Botones **Iniciar / Pausar / Detener** visibles y `disabled`, sin handler y
  sin petición.

El panel lee la DB en `mode=ro` con el mismo código del monitor. No escribe en
la DB ni en la config, no importa el motor y no tiene ninguna ruta de acción:
todo método distinto de GET/HEAD responde **405**. Rutas: `/` y
`/api/forward`, nada más.

El panel viejo del forward (`server/forward/panel.py`, puerto 8778) ya era de
solo lectura: tampoco tenía rutas de acción ni botones activos. El panel por
defecto para esta compuerta es `var/forward_vivo/panel_readonly.py` en 8779;
el de 8778 sigue disponible para las ventanas del arnés, sin cambios.

## 6. Qué se mide en la única mirada

Operaciones nuevas, neto USD, PF USD, PF con costes dobles, neto R, PF R, DD R
y R medio. Nada más. No se elige un subconjunto, no se quita una hora, no se
cambia el sizing y no se mira antes de la fecha. Si es WATCH, no se aprueba; si
es CLOSE, la línea se cierra; si es PASS, se revisa con la misma config, sin
promesa de live.

## 7. Verificación

```bash
python var/forward_vivo/monitor_forward.py
python -m pytest tests/test_forward_vivo_20261213.py -q
python var/forward_vivo/verify_forward_vivo.py
```

- Preregistro sellado sin cambios: SHA `ea0169…`.
- Monitor: sale **0**; 276 antiguas excluidas, 0 nuevas.
- Tests de la compuerta y del guard: **8 passed** (3 del monitor, 1 del panel
  read-only, 4 del guard y la sanidad 244).
- `guard_probe.py --before` → **GREEN**, sale 0: el motor vivo cancela la orden
  pendiente al cambiar de día y al cierre.
- Verificador independiente: comprueba sello, activación, config, guard, panel,
  separación y documentos.

## 8. Revertir

Con el 8765 detenido, en orden inverso:

```bash
git apply -R var/arreglo_fill/pending_guard.patch
git apply -R var/arreglo_fill/next_open.patch
```

Después hay que reiniciar el 8765 para volver a `signal_price`. Sin commits y
sin push.
