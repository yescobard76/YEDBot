# Notificaciones

El bot puede avisarte por **Telegram** o **ntfy** cuando abre o cierra una operación,
cuando se detiene o cuando hay un error.

## Desde el dashboard

1. Abre **Configuración → Avanzado**.
2. Busca la tarjeta **Notificaciones**.
3. Elige **Telegram** o **ntfy** y completa los datos.
4. Pulsa **Guardar notificaciones**.
5. Pulsa **Probar** para enviar un mensaje de prueba.

La configuración se guarda en `data/notify.json` (o en la carpeta del perfil si usas
`YED_PROFILE_DIR`). Ese archivo no se sube a git y los tokens quedan solo en tu equipo.
El dashboard nunca muestra el token completo: solo los últimos 4 caracteres.

## Telegram

- **Token del bot:** te lo da [@BotFather](https://t.me/BotFather) al crear el bot.
- **Chat ID:** tu id de chat o grupo. Puedes verlo con `@userinfobot` o al escribirle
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
valor de las variables de entorno como respaldo.

## API

- `GET /api/notify/status`: estado (`enabled`, `provider`, `configured`) con los tokens
  enmascarados.
- `PUT /api/notify/config`: guarda el proveedor y sus campos.
- `POST /api/notify/test`: envía un mensaje de prueba y devuelve `ok` y `error`.

## Probar desde la terminal

```bash
python -m server.notify "mensaje de prueba"
```
