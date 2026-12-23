# Arreglo de fill y guard de sesión

**Estado: APLICADO el 2026-12-14 a las 03:50:45Z.** El 8765 se reinició con
`fill_model=next_open` y el guard activo; el motor se arrancó a las 03:51:05Z en
`paper`, sin filtros. Config resultante `bb8d0096…`. El corte efectivo pasó de
`02:10:00Z` a `03:50:00Z` y está registrado en
`var/forward_vivo/activacion.json`. El rollback sigue disponible más abajo.

## Parches y SHA

| Parche | Archivo | SHA-256 |
|---|---|---|
| Fill | `var/arreglo_fill/next_open.patch` | `6b27c45781ed4a24363bcad04d0ec2c871e9cf68a761b334c83eb35deffd4ee6` |
| Guard | `var/arreglo_fill/pending_guard.patch` | `f22a30c2dd1cbb3482c6f8569aa7ac7c594d2bbbbb4a3f57275d3a00f078f573` |
| **Conjunto** | `next_open.patch` + `pending_guard.patch`, en ese orden | `00f8e87d9fc80883c5796afb7827a778ef66f9075c6a3be98ba602cc1a29bca3` |

El SHA del conjunto es `sha256(next_open.patch || pending_guard.patch)`.
`next_open.patch` cambia solo `profiles/live_8765/config.json:70`
(`signal_price` → `next_open`). `pending_guard.patch` añade el guard en
`server/engine.py`: cancela `pending_entry` antes de la primera barra posterior
al cierre y al inicio de una sesión nueva. No toca la config.

## Comprobar y aplicar

Los dos aplican juntos, en ese orden, sobre el estado actual:

```bash
git apply --check var/arreglo_fill/next_open.patch var/arreglo_fill/pending_guard.patch
```

Aplicar, con el 8765 detenido y sin posición abierta (ya hecho el 2026-12-14):

```bash
git apply var/arreglo_fill/next_open.patch
git apply var/arreglo_fill/pending_guard.patch
```

Resultado comprobado: `git apply --numstat` = config **1/1** y motor **9/0**;
config nueva `bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c`.

Antes de reiniciar, lee `var/arreglo_fill/PROTOCOLO_REINICIO_FORWARD.md` y
registra el corte. El informe es
`reports/auditoria/GUARD_PENDING_ENTRY_20261213.md`.

## Prueba del guard

```bash
python var/arreglo_fill/guard_probe.py --before   # verde, sale 0
python var/arreglo_fill/guard_probe.py --after    # ya aplicado: SKIP, sale 0
```

`--before` comprueba el motor vivo: con el guard aplicado, la orden pendiente se
cancela al cambiar de día y al cierre, y no se abre nada. `--after` solo tiene
sentido antes de aplicar el parche; ahora detecta que ya está aplicado y sale 0.
No escribe el motor.

## Reiniciar el 8765

El servidor no recarga `fill_model` en caliente. Con el proceso detenido:

```bash
YED_PORT=8765 YED_PROFILE_DIR="$PWD/profiles/live_8765" YED_OPEN=0 python -u run.py
```

Si corre bajo la tarea programada `YEDBot-8765`:

```powershell
Stop-ScheduledTask -TaskName "YEDBot-8765"
Start-ScheduledTask -TaskName "YEDBot-8765"
```

Después comprueba `GET /api/config`: `settings.execution.fill_model` debe ser
`next_open`. El motor arranca **detenido**; pulsa **Iniciar** cuando el feed esté
listo. No arranques LIVE.

## Qué se pierde al reiniciar

- Se pierde el **replay en memoria**: vuelve a `start_date` (`2023-01-10`) y
  tarda en alcanzar la sesión actual.
- Se pierde la **orden pendiente** (`pending_entry`): no se persiste. Con el
  guard, esa orden se cancela de forma deliberada; no se convierte en una
  operación inventada al día siguiente.
- La **posición abierta** se restaura desde `engine_state`; el motor la sigue
  gestionando. No se borran las operaciones cerradas.
- Cambia el **SHA de la config** a
  `bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c`.
  Las operaciones viejas siguen en la DB, pero no cuentan como edge.
- Las conexiones SSE/UI se cortan y se reconstruyen.

## Borde conocido: gap

`next_open` usa el open real y no rechaza un gap. `max_slippage_ticks` limita
el slippage añadido, no el salto del open. Un gap grande puede empeorar el fill;
el sizing puede reducir la cantidad o cancelar por qty 0. El guard de sesión no
cambia esto.

## Volver atrás

Con el 8765 detenido, en orden inverso:

```bash
git apply -R var/arreglo_fill/pending_guard.patch
git apply -R var/arreglo_fill/next_open.patch
```

El rollback deja el código y la config como ahora. No recupera una orden
pendiente perdida en el reinicio.
