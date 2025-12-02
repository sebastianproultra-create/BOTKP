import os
from dotenv import load_dotenv

load_dotenv()

# Obtener el ID del bot desde el archivo .env o del código
BOT_ID = "1438728129114800191"  # ID que aparece en los logs

# Permisos necesarios (calcula el número en https://discordapi.com/permissions.html)
# Administrator = 8
PERMISSIONS = "8"  # Permisos de administrador (incluye todo)

# Generar URL de invitación
invite_url = f"https://discord.com/api/oauth2/authorize?client_id={BOT_ID}&permissions={PERMISSIONS}&scope=bot%20applications.commands"

print("=" * 60)
print("ENLACE DE INVITACIÓN DEL BOT CON COMANDOS SLASH")
print("=" * 60)
print()
print("Copia este enlace y ábrelo en tu navegador:")
print()
print(invite_url)
print()
print("Esto reinstalará el bot con los permisos necesarios para")
print("que los comandos slash (/) funcionen correctamente.")
print("=" * 60)
