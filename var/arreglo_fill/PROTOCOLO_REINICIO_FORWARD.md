# Protocolo de reinicio forward — 2026-12-14

**Estado: EJECUTADO el 2026-12-14.** El 8765 se reinició a las `03:50:45Z` con
`fill_model=next_open` y el guard; el motor arrancó a las `03:51:05Z`. Este
archivo fijó el corte para que el libro viejo no se mezcle con el libro nuevo.
El corte efectivo es `2026-12-14T03:50:00Z` y está en
`var/forward_vivo/activacion.json`; el `02:10:00Z` de abajo es el corte sellado
inicial, antes del reinicio.

## 1. Corte

- **Fecha y hora de corte (UTC):** `2026-12-14T02:10:00Z`.
- **Corte operativo:** el instante en que se aplican los dos parches y se
  reinicia el proceso. Si el reinicio real ocurre después, se registra la hora
  real en `var/arreglo_fill/forward_cutoff.json`; no se cambia el corte hacia
  atrás.
- **Config vieja:** SHA-256 `7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514`.
- **Config nueva después de `next_open.patch`:** SHA-256
  `bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c`.
- **Código nuevo:** `pending_guard.patch` aplicado al motor; cancela la orden
  pendiente al cierre y al cambiar de día. Sin ese parche no se abre la ventana
  nueva.

## 2. Libro anterior: pre-arreglo, no evidencia de edge

- Las **244 operaciones** del snapshot `var/repuntuar_papel/trades_papel_20261213.csv`
  quedan marcadas **pre-arreglo**. Su SHA de IDs es
  `e20394d76c442c7dbffae1cbd5e760e96825fb4d39aa2b337be2ee2ff50d6b5f`.
- En la DB había **254 operaciones paper** con la config vieja a las 02:07 UTC:
  las 244 del estudio y 10 posteriores. **Las 254 son pre-arreglo.** No se
  borran; se excluyen del edge.
- Las operaciones viejas **no cuentan** para el PF, el neto, el DD ni ninguna
  afirmación de ventaja. Solo sirven para estudiar salidas, tiempos y mecánica.
- No se debe calcular un PF “combinado” con las 244 y las nuevas. Sería mezclar
  dos precios de entrada distintos.

## 3. Libro nuevo: qué se mide

Una operación es **forward nueva** solo si cumple las dos condiciones:

1. `rowid > legacy_rowid_max` (máximo de `trades` al aplicar el reinicio;
   referencia actual: `254`).
2. `json_extract(meta, '$.config_sha256') = bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c`.

No se filtra por `entry_ts`. El motor hace replay y reutiliza fechas
históricas; una operación nueva puede tener un `entry_ts` de 2023. El corte es
de **inserción y config**, no de la fecha de la barra.

Desde el corte se mide, sobre el libro nuevo y sin mezclar:

- número de operaciones y sesiones;
- neto USD, PF USD y win rate;
- neto R, PF R, DD R y R medio (con el `risk_amount` de cada operación);
- fills: retraso señal→entrada, fills >5 min, entradas fuera de ventana y
  cruces de día;
- violaciones del guard: entradas con `entry_ts` en otro día que el `trigger_ts`.

La ventana se cierra cuando haya **100 operaciones nuevas** o el
**2027-01-31T23:59:59Z**, lo primero que ocurra. No se para antes por un PF
favorable. Un cambio de config, motor o datos abre un corte nuevo.

## 4. Órdenes y reinicio

1. Detener el 8765. Comprobar que no hay posición abierta.
2. Aplicar en orden:
   `git apply var/arreglo_fill/next_open.patch`
   y `git apply var/arreglo_fill/pending_guard.patch`.
3. Reiniciar con el comando del README.
4. Verificar `GET /api/config`: `fill_model=next_open`.
5. Registrar la hora real y el `legacy_rowid_max` en
   `var/arreglo_fill/forward_cutoff.json`.
6. No borrar ni editar las 254 operaciones viejas. No activar LIVE.

## 5. Rollback

Con el 8765 detenido, en orden inverso:

```bash
git apply -R var/arreglo_fill/pending_guard.patch
git apply -R var/arreglo_fill/next_open.patch
```

El rollback devuelve el código y la config al estado de este corte. No
devuelve la orden pendiente que se haya perdido en el reinicio.
