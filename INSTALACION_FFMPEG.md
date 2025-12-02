# Guía de Instalación de FFmpeg para Windows

FFmpeg es necesario para que el bot pueda reproducir audio en Discord.

## Método 1: Instalación Manual (Recomendado)

### Paso 1: Descargar FFmpeg

1. Ve a https://www.gyan.dev/ffmpeg/builds/
2. Descarga **ffmpeg-release-essentials.zip**
3. Extrae el archivo ZIP en una ubicación permanente (ejemplo: `C:\ffmpeg`)

### Paso 2: Agregar FFmpeg al PATH

1. Busca "variables de entorno" en el menú inicio de Windows
2. Haz clic en "Editar las variables de entorno del sistema"
3. Haz clic en "Variables de entorno..."
4. En "Variables del sistema", busca y selecciona "Path"
5. Haz clic en "Editar"
6. Haz clic en "Nuevo"
7. Agrega la ruta a la carpeta `bin` de FFmpeg (ejemplo: `C:\ffmpeg\bin`)
8. Haz clic en "Aceptar" en todas las ventanas

### Paso 3: Verificar la Instalación

1. Abre una nueva ventana de PowerShell o CMD
2. Ejecuta: `ffmpeg -version`
3. Deberías ver información sobre la versión de FFmpeg

## Método 2: Instalación con Chocolatey (Más Rápido)

Si tienes Chocolatey instalado:

```powershell
choco install ffmpeg
```

Si no tienes Chocolatey, puedes instalarlo desde: https://chocolatey.org/install

## Método 3: Instalación con Scoop

Si prefieres usar Scoop:

```powershell
scoop install ffmpeg
```

## Verificación Final

Después de instalar FFmpeg por cualquier método, verifica que funcione:

```powershell
ffmpeg -version
```

Si ves la información de la versión, ¡estás listo para usar el bot de música!

## Solución de Problemas

### "ffmpeg no se reconoce como comando"

- Asegúrate de haber agregado la carpeta `bin` de FFmpeg al PATH
- Cierra y vuelve a abrir PowerShell/CMD después de modificar las variables de entorno
- Reinicia tu computadora si el problema persiste

### El bot no reproduce audio

- Verifica que FFmpeg esté instalado correctamente: `ffmpeg -version`
- Asegúrate de que los archivos de audio tengan un formato compatible (MP3, WAV, OGG, etc.)
- Verifica que el bot tenga permisos de "Connect" y "Speak" en el servidor de Discord
