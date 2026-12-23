# Pre-registro — bloqueo de entradas 10:30–11:00 y 12:30–13:00 ET

**Fecha:** 2026-12-13.  
**Estado:** sellado antes de medir. El sha256 se calcula antes de la primera corrida; el medidor se detiene si este archivo cambia.  
**Alcance:** solo backtest retrospectivo en MNQ, NQ y MES. No es forward, no es holdout nuevo, no es LIVE.

## 0. Advertencia que va dentro del pre-registro, no en letra pequeña

Las dos ventanas las elige el dueño mirando **esta misma muestra** (las operaciones del baseline 297 en 2023-01-10..2026-06-30). Por eso el resultado es **in-sample** y **no puede aprobar nada por sí solo**. Se mide para saber cuánto vale y cuánto cuesta la regla, no para declarar victoria. Ningún PF alto de este informe autoriza a tocar la config viva, el motor ni el forward.

## 1. Regla congelada

No se permite **ABRIR** una operación nueva si la hora real de entrada (timestamp del fill, en America/New_York) cae en:

- 10:30:00 ≤ entrada < 11:00:00 ET
- 12:30:00 ≤ entrada < 13:00:00 ET

Intervalo semiabierto: 10:30:00 cae dentro; 11:00:00 ya no. 12:30:00 cae dentro; 13:00:00 ya no.

**Una operación abierta ANTES del bloqueo no se toca.** Sigue con su stop, sus TPs, su cierre de sesión y su horario normal. El bloqueo solo impide entradas nuevas; no cierra nada al empezar la ventana.

Todo lo demás queda igual que la estrategia actual: config `7061d5fd` (TP 2,0R, stop estructural, ORB 09:00–10:00, SMT activo, entrada `or_retracement` 38,2 % con `touch`), ventana de entradas 10:00–15:45 ET, 1 posición a la vez, máximo 5 operaciones al día, cierre de sesión 15:55, 1R nominal 400 USD con qty entera, comisión 0,94 USD por contrato y lado, tick 0,25 = 0,50 USD, 1 tick de deslizamiento por lado, entrada al open siguiente.

## 2. Datos, motor y baseline

- Datos: `data/real/bars_mnq_nq_es_1m_2023_2026.csv`, sha256 `871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87`, serie `adjusted`, rolls excluidos, 856 sesiones, 2023-01-10 → 2026-06-30. No se abre 2026-07.
- Config: `profiles/live_8765/config.json`, sha256 `7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514`. Se lee; no se escribe.
- Motor: `server/engine.py`, `server/execution.py`, `server/risk.py`, `server/strategy/strategy.py`, sin cambios.
- Baseline de reconciliación: 297 operaciones netas en MNQ, el mismo libro ya auditado en `var/mes_micro/trades_MNQ.csv` (sha256 `996920258fc40493ebd368cd44c5dfd00535b2f3e983234d3ff44405e94ec440`). El medidor debe reproducir sus 297 operaciones, su neto y su PF; si no coincide, se detiene.
- Cripto no entra en este estudio.

## 3. Mediciones exigidas, contra el baseline de 297

1. Operaciones que caen en los bloques: total, cada ventana por separado y porcentaje de la muestra que se pierde.
2. PF neto en R y en USD, neto, DD en R y R medio del grupo **permitido** y del grupo **bloqueado**. Lectura sin adornos: si el bloqueado tiene PF < 1, el bloqueo quita dinero malo; si tiene PF > 1, quita dinero bueno. Se dice cuál de las dos cosas pasa, aunque duela.
3. Desglose por año 2023, 2024, 2025 y 2026 hasta junio, con las operaciones de cada año a la vista (baseline, bloqueadas, permitidas, PF de cada grupo).

## 4. Control que decide: bloqueo aleatorio

Se repite el ejercicio **2.000 veces** eligiendo **al azar dos ventanas de 30 minutos** dentro del mismo horario de sesión con entradas permitidas, es decir, ventanas completas dentro de 10:00–15:45 ET (inicio entre 10:00 y 15:15).

- Criterio de emparejamiento: el par de ventanas aleatorio debe bloquear **exactamente** el mismo número de operaciones que las dos ventanas reales. Si no hubiera 2.000 pares exactos, se relaja a ±1 y luego a ±2, y se documenta el margen usado; no se cambia el número de sorteos.
- Semilla fija `20261213`, documentada, para que los 2.000 sorteos sean reproducibles.
- Se registra la distribución del **PF neto en R del grupo que sobrevive** (y del PF neto USD) y también la del **PF del grupo bloqueado**.
- Pregunta concreta: ¿el PF de las dos ventanas reales (10:30 y 12:30) cae en el **5 % mejor** de esa distribución, o está en el montón? Se responde con el percentil observado. Sin este control, el resultado no vale nada y así se dirá.
- Cada ventana aleatoria se evalúa por hora de entrada real de la operación, igual que la regla. No se re-ejecuta el motor en el control: es un remuestreo de ventanas sobre el mismo libro de 297 operaciones, como en la medición 2.

## 5. Validación cruzada

Se aplican **exactamente las mismas dos ventanas**, sin ajustar nada, a NQ y a MES con los datos existentes:

- NQ: mismo CSV, primario NQ, comparación ES, tick 5,00 USD, comisión 2,57 USD/lado.
- MES: mismo CSV sobre precios ES, primario ES, comparación NQ, tick 1,25 USD, comisión 0,37 USD/lado.

Se compara el PF neto del grupo bloqueado contra el permitido en cada instrumento y se responde si el bloqueado va peor en los **tres** o solo en MNQ. MNQ y NQ comparten señal y MES está correlacionado con MNQ; no son tres muestras independientes y se dirá.

## 6. Reglas que no se negocian

- Cero look-ahead: la decisión de bloquear usa solo el minuto de entrada, conocido en el momento de armar. Se comprueba que el minuto de armado coincide con el minuto del fill registrado en las 297.
- Cero rejilla de ventanas: solo 10:30–11:00 y 12:30–13:00.
- Cero ajuste de los límites 10:30, 11:00, 12:30 y 13:00.
- Cero reelección de otros filtros.
- Verificador independiente que reconstruya la clasificación, el PF, el neto, la DD, el desglose por año y el control.
- Tests en verde, con el comando y su resultado escritos en el informe.
- SHA de integridad de los archivos del estudio.
- Sin commits, sin push, sin LIVE, sin tocar el motor, la config viva, la base de datos, el puerto 8765 ni el OOS.

## 7. Criterio de lectura

Este estudio **no aprueba** la regla. Solo responde tres cosas:

1. ¿Cuánto cuesta en operaciones y en dinero el bloqueo?
2. ¿El grupo bloqueado gana o pierde dinero (PF < 1 o > 1), y por año?
3. ¿El PF resultante supera el 5 % mejor de un bloqueo aleatorio equivalente, o es ruido?

Si el PF del grupo bloqueado es < 1 y el resultado queda en el montón del control, la lectura es: la regla quita pérdidas en esta muestra, pero no demuestra ventaja sobre bloquear al azar. No se convierte en una aprobación.

## 8. Límites

- El bloqueo se mide sobre el libro de entradas del baseline: quitar una entrada puede liberar el hueco de posición y permitir otra señal el mismo día. Esa diferencia se comprueba con una re-ejecución del motor en MNQ y se reporta aparte, pero no es el número principal.
- OHLC de 1 minuto: no modela cola, latencia ni el camino intrabar.
- Muestra in-sample elegida por el dueño; no hay prueba ciega nueva.
- Auditoría retrospectiva; no es forward ni LIVE.
