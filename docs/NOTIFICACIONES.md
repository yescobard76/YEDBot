# Notificaciones

El bot puede avisarte por **Telegram** o **ntfy** cuando abre o cierra una operación,
cuando se detiene o cuando hay un error. Puedes elegir cuáles de los 6 tipos de aviso
quieres recibir.

## Desde el dashboard

1. Abre **Configuración → Avanzado**.
2. Busca la tarjeta **Notificaciones**.
3. Elige **Telegram** o **ntfy** y completa los datos.
4. Marca en **Avisos que quieres recibir** los eventos que te interesan.
5. Pulsa **Guardar notificaciones**.
6. Pulsa **Probar** para enviar un mensaje de prueba.

La configuración se guarda en `data/notify.json` (o en la carpeta del perfil si usas
`YED_PROFILE_DIR`). Ese archivo no se sube a git y los tokens quedan solo en tu equipo.
El dashboard nunca muestra el token completo: solo los últimos 4 caracteres.

## Elegir qué avisos recibir

En la tarjeta **Notificaciones** puedes marcar o desmarcar cada tipo de aviso:

- **Entrada ejecutada:** el bot abrió una operación.
- **Operación cerrada:** cerró por stop, objetivo o cierre manual.
- **Motor detenido:** el motor se detuvo o se acabaron los datos.
- **Parada de emergencia:** se activó la parada de emergencia.
- **Límite de pérdida diaria:** se alcanzó el límite del día (una sola vez al día).
- **Errores del motor:** error del motor, datos, sistema o configuración.

Por defecto vienen todos marcados. Si desmarcas uno, ese aviso no se envía.
La tarjeta muestra cuántos llevas marcados (por ejemplo, `6 de 6`).
El botón **Probar** está disponible cuando eliges Telegram o ntfy y envía el mensaje de
prueba aunque desmarques todos los avisos.
La selección se guarda en `data/notify.json` dentro de `events`.

## Telegram

- **Token del bot:** te lo da [@BotFather](https://t.me/BotFather) al crear el bot.
- **ID del chat:** tu id de chat o grupo. Puedes verlo con `@userinfobot` o al escribirle
  al bot.

## ntfy

- **URL del tema:** por ejemplo `https://ntfy.sh/mi-tema`.
- **Token (opcional):** solo si tu tema es privado.

## Variables de entorno (opcional)

Si no guardas nada en el dashboard, siguen funcionando las variables de entorno:

```text
TELEGRAM_BOT_TOKEN=123456:ABC...
TELEGRAM_CHAT_ID=123456789
```

o

```text
NTFY_URL=https://ntfy.sh/mi-tema
NTFY_TOKEN=tk_...   # opcional
```

Si eliges **Apagado** en el dashboard, no se envían avisos aunque las variables de
entorno estén definidas. Si eliges Telegram o ntfy y dejas un campo vacío, se usa el
valor de las variables de entorno como respaldo. Sin archivo guardado, todos los avisos
quedan activos.

## API

- `GET /api/notify/status`: estado (`enabled`, `provider`, `configured`, `events`) con los
  tokens enmascarados.
- `PUT /api/notify/config`: guarda el proveedor, sus campos y `events` (lista de avisos
  activos; si no se envía, se conserva la selección actual). Un tipo desconocido devuelve
  400.
- `POST /api/notify/test`: envía un mensaje de prueba y devuelve `ok` y `error`.

## Probar desde la terminal

```bash
python -m server.notify "mensaje de prueba"
```
