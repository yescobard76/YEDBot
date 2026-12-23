# Broker simulado

El bot trae un **broker simulado** para probar la conexión y la reconciliación desde la app.
Vive en memoria, no usa credenciales y **nunca envía órdenes reales**.

## Cómo usarlo

1. Abre **Operaciones** (modo Básico) o **Configuración → Avanzado**.
2. En la tarjeta **Broker**, pulsa **Conectar broker simulado**.
3. La tarjeta muestra el resultado de la reconciliación: posiciones, órdenes y diferencias corregidas.
4. Pulsa **Desconectar** para soltarlo.

El estado también aparece en el snapshot del motor (`broker.connected`, `broker.kind` y
`broker.last_reconcile`).

## Qué hace la reconciliación

El broker manda. Al conectar, el bot compara su estado local con el del broker y corrige:

- Si una posición local no está en el broker, se descarta la local.
- Si el broker tiene una posición que el bot no conoce, se adopta.
- Si el stop o el objetivo no coinciden, se usan los del broker.
- Si una orden local no está en el broker, se descarta la local.
- Si el broker tiene una orden que el bot no conoce, se cancela en el broker.
- Si una orden no coincide, se cancela en el broker y se descarta la local.

El resultado se guarda en `broker.last_reconcile` y se muestra en la tarjeta. Si no hay
diferencias, la tarjeta dice **Todo cuadra**.

## API

- `GET /api/broker/status` — estado del broker: `connected`, `kind` y `last_reconcile`.
- `POST /api/broker/connect` con `{"kind": "simulated"}` — conecta el broker simulado y
  devuelve el informe de reconciliación (`mismatches`, `positions`, `orders`).
- `POST /api/broker/disconnect` — desconecta el broker sin tocar la posición ni las órdenes
  locales.

Solo se puede conectar el broker simulado desde la API. Cualquier otro `kind` responde con
error. En modo LIVE la conexión también se rechaza.

## Brokers reales

Siguen **bloqueados**. `TopstepXBroker` es solo un esqueleto y el modo LIVE se rechaza al
arrancar. El repo no incluye credenciales, conexiones reales ni envío de órdenes reales.
