# Bot de Discord Multifuncional

Bot de Discord con múltiples funcionalidades incluyendo reproducción de música y estadísticas de League of Legends.

## 📋 Requisitos

- Python 3.8 o superior
- FFmpeg (para reproducción de audio)
- Una cuenta de Discord
- Acceso al Portal de Desarrolladores de Discord

## 🎵 Características

### 🎶 Música
- Reproducir música desde YouTube
- Cola de reproducción
- Controles: pausar, reanudar, saltar, detener
- Comandos slash: `/play`, `/skip`, `/stop`, `/queue`, `/pause`, `/resume`

### 🎮 League of Legends
- Vincular cuentas de League of Legends
- Ver estadísticas y maestría de campeones
- Ranking de jugadores en el servidor
- Comandos: `/lol_vincular`, `/lol_perfil`, `/lol_ranking`, `/lol_desvincular`

### 🛠️ Utilidades
- Sistema de comandos slash (/)
- Soporte para múltiples servidores
- Generación de imágenes para rankings

## 🚀 Configuración

### 1. Instalar FFmpeg

**Windows:**
1. Descarga FFmpeg desde: https://ffmpeg.org/download.html
2. Extrae el archivo ZIP
3. Agrega la carpeta `bin` de FFmpeg a las variables de entorno PATH
4. Verifica la instalación abriendo PowerShell y ejecutando: `ffmpeg -version`

**Alternativa rápida (con Chocolatey):**
```powershell
choco install ffmpeg
```

### 2. Crear el Bot en Discord

1. Ve al [Portal de Desarrolladores de Discord](https://discord.com/developers/applications)
2. Haz clic en "New Application" y dale un nombre
3. Ve a la sección "Bot" en el menú lateral
4. Haz clic en "Add Bot"
5. En "Privileged Gateway Intents", activa:
   - Presence Intent
   - Server Members Intent
   - Message Content Intent
6. Copia el token del bot (haz clic en "Reset Token" si es necesario)

### 3. Invitar el Bot a tu Servidor

1. En el Portal de Desarrolladores, ve a "OAuth2" > "URL Generator"
2. En "Scopes", selecciona:
   - `bot`
   - `applications.commands`
3. En "Bot Permissions", selecciona:
   - Send Messages
   - Read Message History
   - Manage Messages
   - Embed Links
   - Add Reactions
   - Connect (para voz)
   - Speak (para voz)
4. Copia la URL generada y ábrela en tu navegador
5. Selecciona el servidor donde quieres agregar el bot

### 4. Instalar Dependencias de Python

```bash
pip install -r requirements.txt
```

### 5. Configurar el Token

1. Abre el archivo `.env`
2. Reemplaza `YOUR_BOT_TOKEN_HERE` con el token que copiaste
3. Guarda el archivo

## ▶️ Ejecutar el Bot

```bash
python bot.py
```

Si todo está configurado correctamente, verás un mensaje indicando que el bot se ha conectado.

## 🎮 Comandos Disponibles

### Comandos de Música

- `!unir` - El bot se une a tu canal de voz
- `!salir` - El bot sale del canal de voz
- `!reproducir [archivo]` - Reproduce un archivo (si no especificas, muestra los disponibles)
- `!pausar` - Pausa la reproducción actual
- `!reanudar` - Reanuda la reproducción pausada
- `!detener` - Detiene la reproducción y limpia la cola
- `!siguiente` - Salta a la siguiente canción
- `!cola` - Muestra la cola de reproducción
- `!archivos` - Lista todos los archivos guardados
- `!borrar [archivo]` - Elimina un archivo de música

### Comandos Generales

- `!ping` - Muestra la latencia del bot
- `!hola` - El bot te saluda
- `!servidor` - Muestra información del servidor
- `!comandos` - Lista todos los comandos disponibles
- `!limpiar <cantidad>` - Elimina mensajes (solo administradores)

## 🎵 Cómo Usar el Reproductor de Música

1. **Envía un archivo de audio** al canal de Discord
   - El bot guardará automáticamente archivos con extensiones: .mp3, .wav, .ogg, .m4a, .flac, .opus
   - Verás una reacción ✅ y un mensaje confirmando que se guardó

2. **Únete a un canal de voz** y usa `!unir` para que el bot se conecte

3. **Reproduce música** con `!reproducir nombre_del_archivo.mp3`
   - Si no especificas un archivo, el bot te mostrará la lista de archivos disponibles

4. **Controla la reproducción** con:
   - `!pausar` / `!reanudar`
   - `!siguiente` para saltar canciones
   - `!detener` para parar todo

5. **Gestiona tus archivos** con:
   - `!archivos` para ver todos los archivos guardados
   - `!borrar nombre_archivo.mp3` para eliminar archivos

## 📁 Estructura del Proyecto

```
BOTKP/
├── bot.py              # Código principal del bot
├── .env                # Token del bot (NO COMPARTIR)
├── requirements.txt    # Dependencias
├── README.md          # Este archivo
├── .gitignore         # Archivos a ignorar en git
└── musica/            # Carpeta donde se guardan los archivos (se crea automáticamente)
```

## 🔒 Seguridad

- **NUNCA** compartas tu token del bot
- Mantén el archivo `.env` en privado
- Si accidentalmente expones tu token, regénéralo inmediatamente en el Portal de Desarrolladores

## 📚 Recursos

- [Documentación de discord.py](https://discordpy.readthedocs.io/)
- [Guía de Discord para Desarrolladores](https://discord.com/developers/docs)

## ⚠️ Solución de Problemas

### El bot no responde a los comandos
- Verifica que hayas activado "Message Content Intent" en el Portal de Desarrolladores
- Asegúrate de que el bot tenga permisos para leer y enviar mensajes en el canal

### Error de autenticación
- Verifica que el token en `.env` sea correcto
- Asegúrate de que no haya espacios extra en el archivo `.env`

### ModuleNotFoundError
- Ejecuta `pip install -r requirements.txt` para instalar las dependencias
