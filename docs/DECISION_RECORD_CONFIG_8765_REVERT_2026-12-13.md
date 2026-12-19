# Registro de decisión — config viva del 8765 a la medida 9bf4 (2026-12-13)

> **Estado actual (2026-12-13): SUSTITUIDO.** El 2026-12-13 se restauró el `f520` en `paper`; esta reversión al 9bf4 queda como paso histórico. Ver `DR-8765-2026-12-13-01` §6.

| Campo | Valor |
|---|---|
| **ID** | `DR-8765-2026-12-13-02` |
| **Fecha** | 2026-12-13 |
| **Estado** | **SUSTITUIDO — la config viva vuelve a ser el f520; esta reversión queda como paso histórico** |
| **Sustituye a** | `DR-8765-2026-12-13-01` (cambio a f520). La reversión intermedia a `1b981` queda como paso de respaldo, no como config final |
| **Config antes** | `profiles/live_8765/config.json`, SHA-256 `f520edebd61680e4d997b752ca10425b64bb103b74800ae104048d92e1ff2421` (`live_new`) |
| **Config después** | `profiles/live_8765/config.json`, SHA-256 `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f` |
| **Respaldo del 1b981** | `logs/live_manual_profile_1b981d247b6c.json` y copia nueva `logs/live_8765_1b981_pre_9bf4_20261213.json` (+ `.sha256`), SHA-256 `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| **Modo** | `paper`; `live_enabled=false`; broker `none`; motor arrancado; servidor 8765 recargado una vez (PID 15084) para aplicar el SHA de config en el `meta`; sin live |
| **Alcance** | Copia exacta de `data/config.json` al 8765; respaldo del 1b981; documentos; tests existentes. Sin H1, sin forward, sin commit, sin live |

## 1. Qué se elige

Se elige el **9bf4** porque es la config que tiene medición. El paper tiene que observar la misma config que se midió; si observa otra, los números no sirven para decidir.

- 10 contratos, stop máximo 300 ticks, validez 210 minutos, retesteo 24 ticks.
- `or_mid` al 50 % del Opening Range, salida por `close`, TP 3,0, SMT con recuperación.
- Riesgo 1 %/3 %/3 operaciones; ventana 15:30; cierre 15:55.
- `fill_model=next_open`.

Copia directa de `data/config.json`; no se retocó ningún campo a mano.

El **1b981** es el perfil manual anterior: 8 contratos, TP 2, `or_retracement`/`touch`, `signal_price`. No es la config medida. Queda respaldado y no se borra:

- `logs/live_manual_profile_1b981d247b6c.json` (respaldo original).
- `logs/live_8765_1b981_pre_9bf4_20261213.json` (copia del estado actual antes de poner el 9bf4), con su `.sha256`.

## 2. Por qué

La medición 2023-2025 con `next_open` da para el 9bf4:

- PF **1,14** en los 489 días y **1,10** con deslizamiento al doble.
- **1,27** en 2023 y **1,06** en 2024; 1,17/1,13 en 2023-2024.

`live_new` f520 quedó fuera: 0,93/0,91 en los 489 días, 0,95/0,93 en 2023-2024 y 0,89/0,87 en 2024. No bate al 9bf4 y no aguanta el coste doble.

El 1b981 no es comparable con esa medición: usa `signal_price`, TP 2 y otra entrada. Dejar el 1b981 en el 8765 habría hecho que el paper observara una config distinta de la medida. Por eso la config viva es el 9bf4.

La medición se apoya en el bloque 2023-01-10 → 2025-01-08, 489 sesiones; 8 rolls y 5 cierres tempranos excluidos; `next_open` únicamente; comisión 0,94 USD/contrato/lado; 1 tick/lado normal y 2 ticks/lado en el brazo doble; sin look-ahead ni reajuste. Pre-registro `b20fe14b70a305c6c0c49ab88ab54997e9ad0534a0b575c4f6211864f524ed58`; verificador independiente **10.035/10.035 PASS**; tests **5/5**.

## 3. Verificación

- `profiles/live_8765/config.json` es byte a byte igual a `data/config.json` (`cmp` OK).
- SHA-256 del archivo vivo y de `data/config.json`: `9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f`.
- `mode=paper`; `live_enabled=false`; broker `none`; `live_confirmation` vacío; `fill_model=next_open`.
- El servidor 8765 en memoria sirve el 9bf4: `PUT /api/config` devolvió `Configuración guardada` y `GET /api/config` devuelve 10 contratos, TP 3, `or_mid`/`close`, `next_open`, `paper`, `live_enabled=false`.
- El motor quedó parado (`POST /api/bot/stop`: `Motor detenido`, `status=stopped`); el proceso 8765 (PID 16016) sigue vivo; no se reinició nada.
- Los dos respaldos del 1b981 existen, tienen el mismo hash `1b981d24…f81c` y no se borraron.
- No se ejecutó backtest, forward, paper nuevo ni orden alguna.
- No se tocó el H1. No se abrió ninguna sesión del forward. No se tocaron otros chats.
- Sin commit ni push.

## 4. Decisión pendiente

No queda una decisión pendiente de configuración: el 8765 lleva el 9bf4 medido. La línea ORB sigue aparcada como observación en `paper`, sin promoción a live y sin más variantes de parámetros; el detalle está en `docs/VEREDICTO_ORB_MNQ.md`.

## 5. Operación paper, tarjeta y comprobador (2026-12-13)

- Se arrancó el motor del 8765 en `paper` con la config 9bf4 (`POST /api/bot/start`: `Motor iniciado`, `status=running`). `live_enabled=false`; no se tocaron parámetros; no se abrió H1; no se ejecutó forward ni LIVE.
- La tarjeta «Validación fuera de muestra» se alimentaba del fichero congelado `reports/backtest/forward_validation.json`. De ahí salían el +4.883,88 y «Mantener manual 8765», una foto del perfil 1b981 con `signal_price`, no del paper actual.
- Esa tarjeta se sustituyó por **Paper actual**. El servidor calcula `snapshot.paper_current`: suma solo operaciones `paper` cuyo `meta.config_sha256` es exactamente el SHA-256 del archivo de config vivo. Las 39 operaciones del perfil f520 no tienen ese hash y no se suman; la operación 9bf4 (268 USD, 2 contratos) se etiquetó con el SHA 9bf4 en su `meta`. Si no hay operaciones con ese SHA, la tarjeta muestra «Sin datos»; no hereda ninguna cifra. El histórico del dashboard queda rotulado como «todas las configuraciones, incluidas las anteriores»: «Acumulado histórico», «Equidad (histórico)» y «Tu dinero (histórico)».
- Se retiró el código muerto `ValidationCard` y `api.forwardValidation`; ya no queda en el frontend ningún «Mantener manual 8765». El informe congelado sigue en disco solo como archivo histórico.
- Se añadió `comprobar_8765.py`: comprueba proceso vivo, modo `paper`, `live_enabled=false`, motor arrancado, hash de la config viva contra el 9bf4 medido y `data/config.json`, última señal registrada y número de operaciones con `meta.config_sha256 = 9bf4`. Sale con 0 si todo cuadra y 1 si algo falla. Sin dependencias nuevas.
- El servidor 8765 se recargó una vez (`python run.py`, perfil `profiles/live_8765`, puerto 8765, PID 15084) para que el motor grabase el SHA en las operaciones nuevas; después se arrancó el motor en `paper`. No se tocó ningún parámetro, no se activó live y no se reinició ninguna sesión de investigación.
- Tras la recarga, la última señal registrada es 2026-12-12 22:44:24 ET: CORTA de 10 contratos a 25150.75, riesgo 262.60 USD. El registro actual sigue con 1 operación cerrada (+350.52 USD) y el histórico con 44 (todas las configs, incluidas las anteriores).
- La primera señal 9bf4 llegó el 2026-12-12 a las 22:36:55 ET: LARGA de 2 contratos a 24887.50, riesgo 268 USD. Entró a 24887.75 y cerró por fin de sesión a 24976.00: +350.52 USD (+1.31 R). Es la única operación del registro actual por SHA; el total histórico es 40 (39 f520 + 1 9bf4). `comprobar_8765.py` devuelve `RESULTADO: OK`, 1 operación del registro actual, con el motor en marcha y el hash 9bf4.
- El informe forward congelado sigue en disco como archivo histórico, pero ya no alimenta el dashboard. El paper de hoy no se usa como dato de investigación.

## 6. Cierre de auditoría (2026-12-13)

- La identidad de la config es exacta por SHA en el `meta`; no queda el filtro heurístico duplicado de entrada/riesgo.
- El top bar, la equidad y «Tu dinero» llevan el rótulo «histórico»; la cifra de la config actual es la tarjeta «Paper actual».
- `ValidationCard`, su test y `api.forwardValidation` se eliminaron; el dashboard no puede volver a mostrar +4.883,88 ni «Mantener manual 8765».
- `comprobar_8765.py` fija el 9bf4 esperado, no solo la igualdad con `data/config.json`.

## 7. Firma

Decisión del usuario del 2026-12-13: el 8765 debe llevar la config medida. Ejecutada como copia exacta del 9bf4, con el 1b981 respaldado. Sin live, sin forward, sin H1, sin commit ni push.
