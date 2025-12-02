# Cómo Renovar la API Key de Riot (Cada 24h)

## Opción 1: API Key Permanente (Recomendado)

1. Ve a https://developer.riotgames.com/
2. Inicia sesión con tu cuenta de Riot
3. Haz clic en "Register Product" o "Apps"
4. Completa el formulario de solicitud
5. Espera aprobación (1-7 días)

## Opción 2: API Key de Desarrollo (Expira en 24h)

1. Ve a https://developer.riotgames.com/
2. Inicia sesión
3. En "Development API Key", copia la clave
4. Actualiza el archivo `.env` con la nueva clave

## Actualizar la clave en el bot:

Edita el archivo `.env` y actualiza:

```
RIOT_API_KEY=RGAPI-tu-nueva-clave-aqui
```

Luego reinicia el bot.

## Notas:
- Las claves de desarrollo expiran cada 24 horas
- Las claves de producción son permanentes pero requieren aprobación
- Para uso personal/bots de Discord pequeños, puedes usar claves de desarrollo
- Si usas claves de desarrollo, necesitarás renovarlas diariamente
