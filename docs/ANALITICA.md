# Analítica de honestidad

Qué mide, de dónde salen los números y qué no promete. Todo se calcula con las
operaciones cerradas guardadas en la base local. No lee velas futuras, no inventa datos
y no cambia la configuración ni envía órdenes.

## Dónde se ve

- **Inicio (Básico):** tarjeta **Prueba en papel**.
- **Estadísticas (Avanzado):** tarjeta **Prueba en papel** y las tarjetas **Costos y
  comparación con el mercado**, **Calidad de las salidas** y **Riesgo de ruina y Kelly**.
- **API:** `GET /api/paper-goal` y `GET /api/stats/analytics`. Las dos aceptan `?period=`
  igual que el resto de Estadísticas (`all`, `30d`, `month`, `week`).

## Prueba en papel

Meta: **40 operaciones cerradas** en modo paper y **profit factor mayor que 1.335**.

- Estados: **Pasado**, **En camino**, **Por debajo** y **Recién empieza**.
- Muestra: operaciones, aciertos, media R, neto, profit factor, ganancia media, pérdida
  media, payoff, win rate de equilibrio, expectativa por operación, t estadístico de la
  media R, operaciones que faltan para llegar a t = 2.0, profit factor sin la mejor
  operación y sin las 3 mejores, rachas, caída máxima, días de espera, factor de
  recuperación y duración media.
- Botón **Copiar resumen** para pegar el resultado en un mensaje.
- **Pasado no prueba que la estrategia gane.** Mira el t estadístico y las operaciones
  que faltan: con 72 operaciones y t = 0.98, faltan unas 303 operaciones para t = 2.0.

## Costos y comparación con el mercado

- **Neto antes de comisiones**, **Comisiones** y su parte de lo bruto, y **Comisión de
  equilibrio** (cuántas veces la comisión actual aguanta el resultado).
- **Si las comisiones suben:** escenarios de 1×, 1.5×, 2× y 3× la comisión guardada.
- **Si el deslizamiento sube:** 1, 5 y 10 bps extra por lado sobre la entrada y la salida.
- **Bot contra comprar y esperar MNQ:** retorno del bot y de comprar y esperar, caída
  máxima de cada uno, ventana de fechas y número de velas. El mercado no paga comisiones
  ni deslizamiento.
- Necesita al menos 10 operaciones cerradas para que los números estén listos.

## Calidad de las salidas

- **MFE medio** (a favor), **MAE medio** (en contra), **R realizado medio** y **quedó en
  la mesa** (en las ganadoras).
- **Captura de las ganadoras** (R realizado dividido por MFE), **devolución media** (MFE
  menos R realizado), **ganadoras que estuvieron en rojo** y **stops con +0.5R antes**.
- Necesita al menos 10 operaciones con MFE y MAE guardados.

## Riesgo de ruina y Kelly

- **Kelly completo**, **medio Kelly**, **cuarto de Kelly** y **riesgo actual** por
  operación.
- Tabla de riesgo para 0.25%, 0.5%, 1%, 2% y 5%: probabilidad de ruina (la cuenta cae 20%
  o más en 100 operaciones), probabilidad de perder, final mediano, P05, caída mediana y
  caída P95.
- 500 simulaciones con las operaciones cerradas y la misma semilla (mismo resultado).
- Es un **mapa de estrés**, no una promesa. Necesita al menos 10 operaciones con R.

## Límites

- Todo es in-sample: usa las operaciones ya cerradas como si fueran el futuro.
- No prueba que la estrategia sea rentable y no predice el mercado.
- La investigación que motiva los cambios está en
  [INVESTIGACION_RENTABILIDAD_2026-12-24.md](INVESTIGACION_RENTABILIDAD_2026-12-24.md).
- El candidato `or_retracement_pct = 0,33` y su pre-registro están en
  [PRE_REGISTRO_H_RETR33_2026-12-24.md](PRE_REGISTRO_H_RETR33_2026-12-24.md) y su lock
  en [pre_registro_h_retr33_20261224.lock.json](pre_registro_h_retr33_20261224.lock.json).
