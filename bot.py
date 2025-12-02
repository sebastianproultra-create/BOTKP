import discord
from discord.ext import commands
from discord import app_commands
import os
from dotenv import load_dotenv
import sys
import asyncio
from pathlib import Path
import json
import time
from lol_api import RiotAPI
from image_generator import RankingImageGenerator

# Cargar variables de entorno
load_dotenv()

# Configuración del bot
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.voice_states = True

# Cambiar el prefijo a algo que nadie usará para desactivar comandos !
bot = commands.Bot(command_prefix='$$$DISABLED$$$', intents=intents)

# Directorio para guardar archivos de música
MUSIC_DIR = Path("musica")
MUSIC_DIR.mkdir(exist_ok=True)

# Archivo para guardar cuentas vinculadas
ACCOUNTS_FILE = Path("lol_accounts.json")

# Ruta de FFmpeg
FFMPEG_PATH = r"C:\ffmpeg\bin\ffmpeg.exe"

# Cola de reproducción por servidor
music_queues = {}
voice_clients = {}
guild_locks = {}

# Inicializar API de Riot
RIOT_API_KEY = os.getenv('RIOT_API_KEY')
LOL_REGION = os.getenv('LOL_REGION', 'LAN')
riot_api = RiotAPI(RIOT_API_KEY, LOL_REGION) if RIOT_API_KEY else None

# Debug simple controlado por env var (BOT_DEBUG=1 para activar)
DEBUG_LOGS = os.getenv('BOT_DEBUG', '1') == '1'

def dbg(msg: str):
    if DEBUG_LOGS:
        print(f"[DBG] {msg}")

# ============ BLOQUEO DE INSTANCIA ÚNICA ============
SINGLE_INSTANCE_FH = None

def acquire_single_instance_lock() -> bool:
    """Evita que corran múltiples instancias del bot (Windows).
    Mantiene un lock sobre ".bot_instance.lock" durante la vida del proceso.
    """
    global SINGLE_INSTANCE_FH
    try:
        lock_path = Path(".bot_instance.lock")
        SINGLE_INSTANCE_FH = open(lock_path, "w")
        try:
            import msvcrt  # Solo Windows
            msvcrt.locking(SINGLE_INSTANCE_FH.fileno(), msvcrt.LK_NBLCK, 1)
        except Exception:
            print("Otra instancia del bot ya está corriendo (lock activo).")
            try:
                SINGLE_INSTANCE_FH.close()
            except Exception:
                pass
            return False
        SINGLE_INSTANCE_FH.write(str(os.getpid()))
        SINGLE_INSTANCE_FH.flush()
        dbg("single-instance lock adquirido")
        return True
    except Exception as e:
        
        print(f"Advertencia: no se pudo adquirir lock de instancia única: {e}")
        return True

def load_accounts():
    if ACCOUNTS_FILE.exists():
        with open(ACCOUNTS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def save_accounts(accounts):
    with open(ACCOUNTS_FILE, 'w', encoding='utf-8') as f:
        json.dump(accounts, f, indent=2, ensure_ascii=False)

lol_accounts = load_accounts()


@bot.event
async def on_ready():
    print(f'{bot.user} se ha conectado a Discord!')
    print(f'ID del bot: {bot.user.id}')
    print(f'Carpeta de música: {MUSIC_DIR.absolute()}')
    print('------')
    
 
    try:
        synced = await bot.tree.sync()
        print(f'Sincronizados {len(synced)} comandos slash:')
        for cmd in synced:
            print(f'  - /{cmd.name}: {cmd.description}')
    except Exception as e:
        print(f'Error al sincronizar comandos: {e}')
        import traceback
        traceback.print_exc()



processed_messages = set()


from collections import deque
processed_interactions = deque(maxlen=1000) 


async def safe_defer(interaction: discord.Interaction, **kwargs):
    """Defer sin lanzar error si ya fue reconocido."""
    try:
        if not interaction.response.is_done():
            dbg(f"defer -> cmd={getattr(interaction.command, 'name', '?')} id={interaction.id}")
            await interaction.response.defer(**kwargs)
    except discord.errors.HTTPException as e:
       
        if getattr(e, "code", None) not in (40060, 10062):
            raise

async def safe_reply(interaction: discord.Interaction, content: str = None, **kwargs):
    """Envía respuesta primaria o followup según el estado actual."""
    try:
        if not interaction.response.is_done():
            dbg(f"send_message -> cmd={getattr(interaction.command, 'name', '?')} id={interaction.id}")
            await interaction.response.send_message(content, **kwargs)
        else:
            dbg(f"followup.send -> cmd={getattr(interaction.command, 'name', '?')} id={interaction.id}")
            await interaction.followup.send(content, **kwargs)
    except discord.errors.HTTPException as e:
        if getattr(e, "code", None) not in (40060, 10062):
            raise

@bot.event
async def on_message(message):
   
    if message.author == bot.user:
        return
    
   
    if message.id in processed_messages:
        return
    
   
    if message.attachments:
        for attachment in message.attachments:
            
            audio_extensions = ['.mp3', '.wav', '.ogg', '.m4a', '.flac', '.opus']
            if any(attachment.filename.lower().endswith(ext) for ext in audio_extensions):
                file_path = MUSIC_DIR / attachment.filename
                
                
                await attachment.save(file_path)
                await message.add_reaction('✅')
                await message.reply(f'🎵 Archivo guardado: `{attachment.filename}`\nUsa `/reproducir` para reproducirlo')
                
                # Marcar mensaje como procesado
                processed_messages.add(message.id)
                
                # Limpiar set si crece mucho (mantener últimos 100 mensajes)
                if len(processed_messages) > 100:
                    processed_messages.clear()
                
                # Solo procesar el primer archivo de audio
                break
    
    # Procesar comandos
    await bot.process_commands(message)

# ============ MANEJADOR GLOBAL DE ERRORES DE SLASH ============
@bot.tree.error
async def on_app_command_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    """Evita que errores de interacción ensucien el canal y registra debug.
    Maneja en silencio los códigos 40060 (ya reconocido) y 10062 (interacción desconocida).
    """
    orig = getattr(error, "original", error)
    code = getattr(orig, "code", None)
    dbg(f"appcmd error -> cmd={getattr(interaction.command, 'name', '?')} id={interaction.id} code={code} err={orig}")

    # Mensaje amable para cooldowns
    from discord.app_commands import CommandOnCooldown
    if isinstance(error, CommandOnCooldown):
        try:
            await safe_reply(interaction, f"⏳ Este comando tiene cooldown. Intenta en {error.retry_after:.1f}s.", ephemeral=True)
        except Exception:
            pass
        return

    # Silenciar errores comunes de Discord para evitar spam en el canal
    if isinstance(orig, discord.errors.HTTPException) and code in (40060, 10062):
        return

    # Para otros errores, responder de forma segura una vez
    try:
        await safe_reply(interaction, "❌ Ocurrió un error al ejecutar el comando. Inténtalo de nuevo.", ephemeral=True)
    except Exception:
        pass
    # Log detallado en consola
    import traceback
    traceback.print_exception(type(orig), orig, orig.__traceback__)

# Comando para sincronizar slash commands manualmente
@bot.command(name='sync', help='Sincroniza los comandos slash (solo administradores)')
@commands.has_permissions(administrator=True)
async def sync(ctx):
    try:
        synced = await bot.tree.sync()
        await ctx.send(f'✅ Sincronizados {len(synced)} comandos slash. Pueden tardar hasta 1 hora en aparecer en Discord.')
    except Exception as e:
        await ctx.send(f'❌ Error al sincronizar: {e}')

# Comando de ping
@bot.command(name='ping', help='Muestra la latencia del bot')
async def ping(ctx):
    latencia = round(bot.latency * 1000)
    await ctx.send(f'🏓 Pong! Latencia: {latencia}ms')

# Comando de saludo
@bot.command(name='hola', help='El bot te saluda')
async def hola(ctx):
    await ctx.send(f'¡Hola {ctx.author.mention}! 👋')

# Comando de información del servidor
@bot.command(name='servidor', help='Muestra información del servidor')
async def servidor(ctx):
    nombre = ctx.guild.name
    descripcion = ctx.guild.description
    miembros = ctx.guild.member_count
    
    embed = discord.Embed(
        title=f"📊 Información de {nombre}",
        description=descripcion if descripcion else "Sin descripción",
        color=discord.Color.blue()
    )
    embed.add_field(name="Miembros", value=miembros, inline=True)
    embed.add_field(name="ID del servidor", value=ctx.guild.id, inline=True)
    
    await ctx.send(embed=embed)

# Comando de ayuda personalizado
@bot.command(name='comandos', help='Lista todos los comandos disponibles')
async def comandos(ctx):
    embed = discord.Embed(
        title="📜 Lista de Comandos",
        description="Estos son los comandos disponibles:",
        color=discord.Color.green()
    )
    
    for command in bot.commands:
        embed.add_field(
            name=f"!{command.name}",
            value=command.help if command.help else "Sin descripción",
            inline=False
        )
    
    await ctx.send(embed=embed)

# Comando de limpieza de mensajes (solo para administradores)
@bot.command(name='limpiar', help='Elimina un número específico de mensajes (solo administradores)')
@commands.has_permissions(manage_messages=True)
async def limpiar(ctx, cantidad: int):
    if cantidad < 1 or cantidad > 100:
        await ctx.send("Por favor, especifica un número entre 1 y 100")
        return
    
    await ctx.channel.purge(limit=cantidad + 1)
    await ctx.send(f"✅ Se eliminaron {cantidad} mensajes", delete_after=3)

# Manejador de errores para el comando limpiar
@limpiar.error
async def limpiar_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        await ctx.send("❌ No tienes permisos para usar este comando")
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.send("❌ Debes especificar la cantidad de mensajes a eliminar")

# ============ COMANDOS DE MÚSICA ============

# Función auxiliar para reproducir el siguiente audio en la cola
def play_next(ctx):
    guild_id = ctx.guild.id
    
    if guild_id in music_queues and len(music_queues[guild_id]) > 0:
        next_song = music_queues[guild_id].pop(0)
        voice_client = voice_clients.get(guild_id)
        
        if voice_client and voice_client.is_connected():
            audio_source = discord.FFmpegPCMAudio(str(next_song), executable=FFMPEG_PATH)
            voice_client.play(audio_source, after=lambda e: play_next(ctx))
            
            asyncio.run_coroutine_threadsafe(
                ctx.send(f'🎵 Reproduciendo: `{next_song.name}`'),
                bot.loop
            )
    else:
        asyncio.run_coroutine_threadsafe(
            ctx.send('✅ Cola de reproducción terminada'),
            bot.loop
        )

@bot.command(name='unir', help='El bot se une a tu canal de voz')
async def unir(ctx):
    # Verificar si el usuario está en un canal de voz
    if not ctx.author.voice:
        await ctx.send("❌ Debes estar en un canal de voz para usar este comando")
        return
    
    channel = ctx.author.voice.channel
    guild_id = ctx.guild.id
    
    # Si ya está conectado, moverse al nuevo canal
    if guild_id in voice_clients and voice_clients[guild_id].is_connected():
        await voice_clients[guild_id].move_to(channel)
        await ctx.send(f"🔊 Movido a {channel.name}")
    else:
        voice_client = await channel.connect()
        voice_clients[guild_id] = voice_client
        await ctx.send(f"🔊 Conectado a {channel.name}")

@bot.command(name='salir', help='El bot sale del canal de voz')
async def salir(ctx):
    guild_id = ctx.guild.id
    
    if guild_id in voice_clients and voice_clients[guild_id].is_connected():
        await voice_clients[guild_id].disconnect()
        voice_clients.pop(guild_id, None)
        music_queues.pop(guild_id, None)
        await ctx.send("👋 Desconectado del canal de voz")
    else:
        await ctx.send("❌ No estoy en un canal de voz")

@bot.command(name='reproducir', help='Reproduce un archivo de audio. Usa /reproducir en su lugar')
async def reproducir(ctx, *, nombre_archivo: str = None):
    guild_id = ctx.guild.id
    
    # Si no se especifica archivo, listar archivos disponibles
    if not nombre_archivo:
        archivos = list(MUSIC_DIR.glob('*'))
        archivos = [f for f in archivos if f.is_file()]
        
        if not archivos:
            await ctx.send("❌ No hay archivos de música guardados. Envía un archivo de audio al chat para guardarlo.")
            return
        
        lista = "\n".join([f"• `{f.name}`" for f in archivos[:20]])
        await ctx.send(f"🎵 **Archivos disponibles:**\n{lista}\n\nUsa `/reproducir` para reproducir")
        return
    
    # Buscar el archivo
    file_path = MUSIC_DIR / nombre_archivo
    if not file_path.exists():
        await ctx.send(f"❌ No encontré el archivo `{nombre_archivo}`. Usa `/reproducir` para ver los archivos disponibles.")
        return
    
    # Verificar que el usuario esté en un canal de voz
    if not ctx.author.voice:
        await ctx.send("❌ Debes estar en un canal de voz para reproducir música")
        return
    
    # Conectar al canal si no está conectado
    if guild_id not in voice_clients or not voice_clients[guild_id].is_connected():
        try:
            channel = ctx.author.voice.channel
            voice_client = await channel.connect(timeout=15.0, reconnect=True)
            voice_clients[guild_id] = voice_client
            await ctx.send(f"🔊 Conectado a {channel.name}")
        except Exception as e:
            await ctx.send(f"❌ Error al conectar al canal de voz. Asegúrate de que el bot tenga permisos. Error: {str(e)}")
            return
    
    voice_client = voice_clients[guild_id]
    
    # Si ya está reproduciendo, agregar a la cola
    if voice_client.is_playing():
        if guild_id not in music_queues:
            music_queues[guild_id] = []
        music_queues[guild_id].append(file_path)
        await ctx.send(f"➕ Agregado a la cola: `{nombre_archivo}` (Posición {len(music_queues[guild_id])})")
    else:
        # Reproducir directamente
        try:
            audio_source = discord.FFmpegPCMAudio(str(file_path), executable=FFMPEG_PATH)
            voice_client.play(audio_source, after=lambda e: play_next(ctx))
            await ctx.send(f"🎵 Reproduciendo: `{nombre_archivo}`")
        except Exception as e:
            await ctx.send(f"❌ Error al reproducir: {str(e)}")

@bot.command(name='pausar', help='Pausa la reproducción actual')
async def pausar(ctx):
    guild_id = ctx.guild.id
    
    if guild_id in voice_clients and voice_clients[guild_id].is_playing():
        voice_clients[guild_id].pause()
        await ctx.send("⏸️ Reproducción pausada")
    else:
        await ctx.send("❌ No hay nada reproduciéndose")

@bot.command(name='reanudar', help='Reanuda la reproducción pausada')
async def reanudar(ctx):
    guild_id = ctx.guild.id
    
    if guild_id in voice_clients and voice_clients[guild_id].is_paused():
        voice_clients[guild_id].resume()
        await ctx.send("▶️ Reproducción reanudada")
    else:
        await ctx.send("❌ No hay nada pausado")

@bot.command(name='detener', help='Detiene la reproducción y limpia la cola')
async def detener(ctx):
    guild_id = ctx.guild.id
    
    if guild_id in voice_clients and voice_clients[guild_id].is_playing():
        voice_clients[guild_id].stop()
        music_queues.pop(guild_id, None)
        await ctx.send("⏹️ Reproducción detenida")
    else:
        await ctx.send("❌ No hay nada reproduciéndose")

@bot.command(name='siguiente', help='Salta a la siguiente canción en la cola')
async def siguiente(ctx):
    guild_id = ctx.guild.id
    
    if guild_id in voice_clients and voice_clients[guild_id].is_playing():
        voice_clients[guild_id].stop()
        await ctx.send("⏭️ Saltando a la siguiente canción...")
    else:
        await ctx.send("❌ No hay nada reproduciéndose")

@bot.command(name='cola', help='Muestra la cola de reproducción actual')
async def cola(ctx):
    guild_id = ctx.guild.id
    
    if guild_id not in music_queues or len(music_queues[guild_id]) == 0:
        await ctx.send("📭 La cola está vacía")
        return
    
    cola_texto = "\n".join([f"{i+1}. `{song.name}`" for i, song in enumerate(music_queues[guild_id][:10])])
    total = len(music_queues[guild_id])
    
    embed = discord.Embed(
        title="🎵 Cola de Reproducción",
        description=cola_texto,
        color=discord.Color.purple()
    )
    embed.set_footer(text=f"Total: {total} canciones")
    
    await ctx.send(embed=embed)

@bot.command(name='archivos', help='Lista todos los archivos de música guardados')
async def archivos(ctx):
    archivos = list(MUSIC_DIR.glob('*'))
    archivos = [f for f in archivos if f.is_file()]
    
    if not archivos:
        await ctx.send("❌ No hay archivos de música guardados. Envía un archivo de audio al chat para guardarlo.")
        return
    
   
    lista = "\n".join([f"• `{f.name}` ({f.stat().st_size // 1024} KB)" for f in archivos[:20]])
    
    embed = discord.Embed(
        title="🎵 Archivos de Música Guardados",
        description=lista,
        color=discord.Color.blue()
    )
    embed.set_footer(text=f"Total: {len(archivos)} archivos | Usa /reproducir para reproducir")
    
    await ctx.send(embed=embed)

@bot.command(name='borrar', help='Elimina un archivo de música. Los comandos ! están deshabilitados')
async def borrar_archivo(ctx, *, nombre_archivo: str):
    file_path = MUSIC_DIR / nombre_archivo
    
    if not file_path.exists():
        await ctx.send(f"❌ No encontré el archivo `{nombre_archivo}`")
        return
    
    try:
        file_path.unlink()
        await ctx.send(f"🗑️ Archivo eliminado: `{nombre_archivo}`")
    except Exception as e:
        await ctx.send(f"❌ Error al eliminar el archivo: {str(e)}")


@bot.command(name='vincular', help='Vincula tu cuenta de LoL. Uso: !vincular NombreInvocador #TAG')
async def vincular_lol(ctx, *, riot_id: str):
    if not riot_api:
        await ctx.send("❌ La API de Riot no está configurada")
        return
    
   
    if '#' not in riot_id:
        await ctx.send("❌ Formato incorrecto. Usa: `!vincular NombreInvocador #TAG`\nEjemplo: `!vincular Hide on bush #KR1`")
        return
    
    game_name, tag_line = riot_id.split('#', 1)
    game_name = game_name.strip()
    tag_line = tag_line.strip()
    
    await ctx.send(f"🔍 Buscando cuenta de **{game_name}#{tag_line}**...")
    
    summoner = await riot_api.get_summoner_by_riot_id(game_name, tag_line)
    
    if not summoner:
        await ctx.send(f"❌ No encontré la cuenta **{game_name}#{tag_line}** en la región **{LOL_REGION.upper()}**")
        return
    
    
    user_id = str(ctx.author.id)
    lol_accounts[user_id] = {
        'gameName': summoner['gameName'],
        'tagLine': summoner['tagLine'],
        'puuid': summoner['puuid'],
        'summonerId': summoner.get('id', summoner.get('accountId', '')),
        'summonerLevel': summoner.get('summonerLevel', 0)
    }
    save_accounts(lol_accounts)
    
    await ctx.send(f"✅ ¡Cuenta vinculada! **{summoner['gameName']}#{summoner['tagLine']}** (Nivel {summoner.get('summonerLevel', '?')})")

@bot.command(name='maestria', help='Muestra la maestría de campeones. Uso: !maestria [@usuario]')
async def maestria(ctx, member: discord.Member = None):
    if not riot_api:
        await ctx.send("❌ La API de Riot no está configurada")
        return
    

    target = member or ctx.author
    user_id = str(target.id)
    
    if user_id not in lol_accounts:
        if target == ctx.author:
            await ctx.send("❌ No has vinculado tu cuenta. Usa `!vincular NombreInvocador #TAG`")
        else:
            await ctx.send(f"❌ {target.mention} no ha vinculado su cuenta de LoL")
        return
    
    account = lol_accounts[user_id]
    await ctx.send(f"🔍 Obteniendo maestría de **{account['gameName']}#{account['tagLine']}**...")
    
    mastery_data = await riot_api.get_champion_mastery(account['puuid'], top=10)
    total_score = await riot_api.get_total_mastery_score(account['puuid'])
    
    if not mastery_data:
        await ctx.send("❌ No pude obtener la información de maestría")
        return
    
  
    embed = discord.Embed(
        title=f"🏆 Maestría de {account['gameName']}#{account['tagLine']}",
        description=f"**Puntaje Total:** {total_score:,} puntos",
        color=discord.Color.gold()
    )
    
    for i, champ in enumerate(mastery_data[:10], 1):
        champ_name = riot_api.get_champion_name(champ['championId'])
        level = champ['championLevel']
        points = champ['championPoints']
        
        level_emoji = "⭐" * min(level, 7)
        
        embed.add_field(
            name=f"{i}. {champ_name} {level_emoji}",
            value=f"Nivel {level} • {points:,} pts",
            inline=True
        )
    
    embed.set_footer(text=f"Región: {LOL_REGION.upper()} • Top 10 campeones")
    
    await ctx.send(embed=embed)

@bot.command(name='perfil', help='Muestra el perfil de LoL. Uso: !perfil [@usuario]')
async def perfil_lol(ctx, member: discord.Member = None):
    if not riot_api:
        await ctx.send("❌ La API de Riot no está configurada")
        return
    
    target = member or ctx.author
    user_id = str(target.id)
    
    if user_id not in lol_accounts:
        if target == ctx.author:
            await ctx.send("❌ No has vinculado tu cuenta. Usa `!vincular NombreInvocador #TAG`")
        else:
            await ctx.send(f"❌ {target.mention} no ha vinculado su cuenta de LoL")
        return
    
    account = lol_accounts[user_id]
    await ctx.send(f"🔍 Obteniendo perfil de **{account['gameName']}#{account['tagLine']}**...")
    
  
    ranked_data = await riot_api.get_ranked_stats(account['summonerId'])
    total_score = await riot_api.get_total_mastery_score(account['puuid'])
    
    embed = discord.Embed(
        title=f"📊 Perfil de {account['gameName']}#{account['tagLine']}",
        color=discord.Color.blue()
    )
    
    embed.add_field(name="Nivel", value=f"🔰 {account['summonerLevel']}", inline=True)
    embed.add_field(name="Maestría Total", value=f"🏆 {total_score:,} pts", inline=True)
    embed.add_field(name="Región", value=f"🌎 {LOL_REGION.upper()}", inline=True)
    
    if ranked_data:
        for queue in ranked_data:
            queue_type = "Solo/Duo" if queue['queueType'] == 'RANKED_SOLO_5x5' else "Flex"
            tier = queue['tier']
            rank = queue['rank']
            lp = queue['leaguePoints']
            wins = queue['wins']
            losses = queue['losses']
            winrate = round((wins / (wins + losses)) * 100, 1) if (wins + losses) > 0 else 0
            
            emoji = riot_api.get_rank_emoji(tier)
            
            embed.add_field(
                name=f"{emoji} {queue_type}",
                value=f"**{tier} {rank}** ({lp} LP)\n{wins}V / {losses}D ({winrate}% WR)",
                inline=False
            )
    else:
        embed.add_field(name="Ranked", value="Sin clasificar", inline=False)
    
    embed.set_footer(text=f"Usuario de Discord: {target.display_name}")
    
    await ctx.send(embed=embed)

@bot.command(name='ranking', help='Muestra el ranking del servidor. Uso: !ranking [maestria|elo]')
async def ranking_server(ctx, tipo: str = 'maestria'):
    if not riot_api:
        await ctx.send("❌ La API de Riot no está configurada")
        return
    
    tipo = tipo.lower()
    
    if tipo not in ['maestria', 'elo']:
        await ctx.send("❌ Tipo inválido. Usa: `!ranking maestria` o `!ranking elo`")
        return
    
    guild_members = [str(m.id) for m in ctx.guild.members]
    linked_users = {uid: acc for uid, acc in lol_accounts.items() if uid in guild_members}
    
    if not linked_users:
        await ctx.send("❌ Ningún miembro del servidor ha vinculado su cuenta de LoL")
        return
    
    await ctx.send(f"🔍 Generando ranking de {tipo}...")
    
    ranking_data = []
    
    for user_id, account in linked_users.items():
        member = ctx.guild.get_member(int(user_id))
        if not member:
            continue
        
        if tipo == 'maestria':
            score = await riot_api.get_total_mastery_score(account['puuid'])
            if score:
                ranking_data.append({
                    'member': member,
                    'account': account,
                    'value': score
                })
        else:  # elo
            ranked = await riot_api.get_ranked_stats(account['summonerId'])
            if ranked:
                # Buscar solo/duo
                solo_queue = next((q for q in ranked if q['queueType'] == 'RANKED_SOLO_5x5'), None)
                if solo_queue:
                    # Calcular valor numérico para ordenar
                    tier_values = {
                        'IRON': 0, 'BRONZE': 1, 'SILVER': 2, 'GOLD': 3,
                        'PLATINUM': 4, 'EMERALD': 5, 'DIAMOND': 6,
                        'MASTER': 7, 'GRANDMASTER': 8, 'CHALLENGER': 9
                    }
                    rank_values = {'IV': 0, 'III': 1, 'II': 2, 'I': 3}
                    
                    tier_val = tier_values.get(solo_queue['tier'], 0) * 400
                    rank_val = rank_values.get(solo_queue['rank'], 0) * 100
                    lp_val = solo_queue['leaguePoints']
                    
                    total_value = tier_val + rank_val + lp_val
                    
                    ranking_data.append({
                        'member': member,
                        'account': account,
                        'value': total_value,
                        'tier': solo_queue['tier'],
                        'rank': solo_queue['rank'],
                        'lp': solo_queue['leaguePoints']
                    })
    
    if not ranking_data:
        await ctx.send(f"❌ No hay datos de {tipo} para mostrar")
        return
    
    # Ordenar por valor
    ranking_data.sort(key=lambda x: x['value'], reverse=True)
    
    # Crear embed
    title = "🏆 Ranking de Maestría" if tipo == 'maestria' else "🏆 Ranking de Elo (Solo/Duo)"
    embed = discord.Embed(title=title, color=discord.Color.gold())
    
    for i, data in enumerate(ranking_data[:10], 1):
        medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f"{i}."
        
        if tipo == 'maestria':
            value_str = f"{data['value']:,} puntos"
        else:
            emoji = riot_api.get_rank_emoji(data['tier'])
            value_str = f"{emoji} {data['tier']} {data['rank']} ({data['lp']} LP)"
        
        embed.add_field(
            name=f"{medal} {data['member'].display_name}",
            value=f"`{data['account']['gameName']}#{data['account']['tagLine']}`\n{value_str}",
            inline=False
        )
    
    embed.set_footer(text=f"Región: {LOL_REGION.upper()} • Top {len(ranking_data[:10])}")
    
    await ctx.send(embed=embed)

@bot.command(name='desvincular', help='Desvincula tu cuenta de LoL')
async def desvincular_lol(ctx):
    user_id = str(ctx.author.id)
    
    if user_id not in lol_accounts:
        await ctx.send("❌ No tienes una cuenta vinculada")
        return
    
    account = lol_accounts[user_id]
    del lol_accounts[user_id]
    save_accounts(lol_accounts)
    
    await ctx.send(f"✅ Cuenta **{account['gameName']}#{account['tagLine']}** desvinculada")

@bot.command(name='campeon', help='Muestra quién tiene los campeones con más maestría del servidor')
async def ranking_top_campeon(ctx):
    if not riot_api:
        await ctx.send("❌ La API de Riot no está configurada")
        return
    
    # Obtener todos los usuarios vinculados del servidor
    guild_members = [str(m.id) for m in ctx.guild.members]
    linked_users = {uid: acc for uid, acc in lol_accounts.items() if uid in guild_members}
    
    if not linked_users:
        await ctx.send("❌ Ningún miembro del servidor ha vinculado su cuenta de LoL")
        return
    
    loading_msg = await ctx.send(f"🎨 Generando imagen del ranking de campeones...")
    print(f"[campeon] request by {ctx.author} ({ctx.author.id}) in guild {ctx.guild.id} message {ctx.message.id}")
    
    ranking_data = []
    
    for user_id, account in linked_users.items():
        member = ctx.guild.get_member(int(user_id))
        if not member:
            continue
        
        # Obtener top 1 campeón
        mastery_list = await riot_api.get_champion_mastery(account['puuid'], top=1)
        
        if mastery_list and len(mastery_list) > 0:
            top_champ = mastery_list[0]
            champion_name = riot_api.get_champion_name(top_champ['championId'])
            
            ranking_data.append({
                'member': member,
                'account': account,
                'champion_name': champion_name,
                'champion_id': top_champ['championId'],
                'points': top_champ['championPoints'],
                'level': top_champ['championLevel']
            })
    
    if not ranking_data:
        await loading_msg.edit(content="❌ No se pudo obtener información de maestría")
        return
    
    # Ordenar por puntos del campeón principal
    ranking_data.sort(key=lambda x: x['points'], reverse=True)
    
    # Generar imagen
    try:
        generator = RankingImageGenerator()
        img = generator.generate_ranking_image(
            ranking_data, 
            ctx.guild.name,
            LOL_REGION.upper()
        )
        
        # Guardar imagen temporal con nombre único
        filename = f"ranking_campeones_{int(time.time())}.png"
        generator.save_image(img, filename)
        
        # Enviar imagen
        with open(filename, 'rb') as f:
            file = discord.File(f, filename="ranking_campeones.png")
            await ctx.send(file=file)
        
        print(f"[campeon] image sent for message {ctx.message.id}")
        
        # Borrar mensaje de carga
        try:
            await loading_msg.delete()
        except:
            pass
        
        # Eliminar archivo temporal
        try:
            os.remove(filename)
        except:
            pass
        
    except Exception as e:
        await loading_msg.edit(content=f"❌ Error al generar la imagen: {e}")
        print(f"Error en generación de imagen: {e}")
        import traceback
        traceback.print_exc()

# ============ COMANDOS SLASH ============

@bot.tree.command(name="campeon", description="Muestra el ranking de maestría de campeones del servidor")
@app_commands.checks.cooldown(1, 8.0, key=lambda i: (i.guild_id,))
async def slash_campeon(interaction: discord.Interaction):
    interaction_id = str(interaction.id)
    
    # Verificar duplicados ANTES de hacer defer
    if interaction_id in processed_interactions:
        dbg(f"duplicate interaction ignored -> /campeon id={interaction_id}")
        return  # Silenciosamente ignorar duplicados
    
    # Marcar como procesada ANTES de defer
    processed_interactions.append(interaction_id)
    
    try:
        # Verificar si ya fue respondida
        if interaction.response.is_done():
            return
        
        await safe_defer(interaction)
        
        if not riot_api:
            await safe_reply(interaction, "❌ La API de Riot no está configurada")
            return
        
        # Serializar ejecuciones por guild para evitar solapes y rate limit
        gid = interaction.guild.id if interaction.guild else 0
        if gid not in guild_locks:
            guild_locks[gid] = asyncio.Lock()
        async with guild_locks[gid]:
            server_name = f"TEAM {interaction.guild.name.upper()}" if interaction.guild else "DESCONOCIDO"
            
            # Obtener todas las maestrías
            all_masteries = []
            for user_id, account in lol_accounts.items():
                try:
                    member = interaction.guild.get_member(int(user_id))
                    if not member:
                        continue
                    
                    puuid = account.get('puuid')
                    if not puuid:
                        continue
                    
                    top_masteries = await riot_api.get_champion_mastery(puuid, top=1)
                    
                    if top_masteries:
                        mastery = top_masteries[0]
                        champion_id = mastery['championId']
                        champion_name = riot_api.get_champion_name(champion_id)
                        
                        mastery_data = {
                            'member': member,
                            'account': account,
                            'champion_name': champion_name,
                            'points': mastery['championPoints'],
                            'level': mastery['championLevel']
                        }
                        all_masteries.append(mastery_data)
                        
                except Exception as e:
                    print(f"Error procesando {user_id}: {e}")
                    continue
            
            if not all_masteries:
                await safe_reply(interaction, "❌ No hay suficientes datos para generar el ranking")
                return
            
            all_masteries.sort(key=lambda x: x['points'], reverse=True)
            
            print(f"[/campeon] Generando imagen con {len(all_masteries)} maestrías...")
            generator = RankingImageGenerator()
            img = generator.generate_ranking_image(all_masteries, server_name, LOL_REGION)
            
            filename = f"ranking_campeones_{int(time.time())}.png"
            img.save(filename)
            
            print(f"[/campeon] Enviando imagen...")
            file = discord.File(filename, filename="ranking_campeones.png")
            await safe_reply(interaction, file=file)
            
            os.remove(filename)
            print(f"[/campeon] Completado exitosamente")
        
    except (discord.errors.NotFound, discord.errors.HTTPException):
        # Ignorar silenciosamente errores de Discord (duplicados/expiradas)
        pass
    except Exception as e:
        print(f"[/campeon] Error inesperado: {e}")
        import traceback
        traceback.print_exc()

@bot.tree.command(name="vincular", description="Vincula tu cuenta de League of Legends")
@app_commands.describe(
    nombre="Tu nombre de invocador (sin el #TAG)",
    tag="Tu tagline (lo que va después del #)"
)
async def slash_vincular(interaction: discord.Interaction, nombre: str, tag: str):
    print(f"[/vincular] Comando iniciado por {interaction.user} con {nombre}#{tag}")
    
    try:
        await safe_defer(interaction, thinking=True)
        
        if not riot_api:
            await safe_reply(interaction, "❌ La API de Riot no está configurada")
            return
        
        riot_id = f"{nombre}#{tag}"
        
        # Usar la función correcta (async)
        account = await riot_api.get_summoner_by_riot_id(nombre, tag)
        
        if not account:
            await safe_reply(interaction, f"❌ No encontré la cuenta `{riot_id}`. Verifica el nombre y TAG")
            return
        
        lol_accounts[str(interaction.user.id)] = account
        save_accounts(lol_accounts)
        
        await safe_reply(
            interaction,
            f"✅ Cuenta vinculada exitosamente!\n"
            f"**Riot ID:** {account['gameName']}#{account['tagLine']}\n"
            f"**Nivel:** {account.get('summonerLevel', 'N/A')}"
        )
        print(f"[/vincular] Vinculación exitosa para {interaction.user}")
        
    except Exception as e:
        print(f"[/vincular] Error: {e}")
        import traceback
        traceback.print_exc()
        try:
            await safe_reply(interaction, f"❌ Error: {e}")
        except:
            pass

@bot.tree.command(name="ping", description="Muestra la latencia del bot")
async def slash_ping(interaction: discord.Interaction):
    interaction_id = str(interaction.id)
    if interaction_id in processed_interactions:
        dbg(f"duplicate interaction ignored -> /ping id={interaction_id}")
        return
    processed_interactions.append(interaction_id)
    
    try:
        if interaction.response.is_done():
            return
        latency = round(bot.latency * 1000)
        await safe_reply(interaction, f'🏓 Pong! Latencia: {latency}ms')
    except (discord.errors.NotFound, discord.errors.HTTPException):
        pass

# Autocompletado para archivos de música
async def music_autocomplete(
    interaction: discord.Interaction,
    current: str,
) -> list[app_commands.Choice[str]]:
    """Autocompletado de archivos de música"""
    archivos = list(MUSIC_DIR.glob('*'))
    archivos = [f.name for f in archivos if f.is_file()]
    
    # Filtrar por lo que el usuario está escribiendo
    if current:
        archivos = [a for a in archivos if current.lower() in a.lower()]
    
    # Limitar a 25 resultados (límite de Discord)
    return [
        app_commands.Choice(name=archivo, value=archivo)
        for archivo in archivos[:25]
    ]

@bot.tree.command(name="reproducir", description="Reproduce un archivo de música")
@app_commands.describe(archivo="Selecciona o escribe el nombre del archivo")
@app_commands.autocomplete(archivo=music_autocomplete)
async def slash_reproducir(interaction: discord.Interaction, archivo: str = None):
    print(f"[/reproducir] Comando iniciado por {interaction.user}")
    
    try:
        # Verificar que el usuario esté en un canal de voz ANTES de defer
        if not interaction.user.voice:
            await safe_reply(interaction, "❌ Debes estar en un canal de voz para reproducir música", ephemeral=True)
            return
        
        await safe_defer(interaction)
        guild_id = interaction.guild.id
        
        # Si no se especifica archivo, listar archivos disponibles
        if not archivo:
            archivos = list(MUSIC_DIR.glob('*'))
            archivos = [f for f in archivos if f.is_file()]
            
            if not archivos:
                await safe_reply(interaction, "❌ No hay archivos de música guardados. Envía un archivo de audio al chat para guardarlo.")
                return
            
            lista = "\n".join([f"• `{f.name}`" for f in archivos[:20]])
            await safe_reply(interaction, f"🎵 **Archivos disponibles:**\n{lista}\n\nUsa `/reproducir` y selecciona un archivo")
            return
        
        # Buscar el archivo
        file_path = MUSIC_DIR / archivo
        if not file_path.exists():
            await safe_reply(interaction, f"❌ No encontré el archivo `{archivo}`. Usa `/reproducir` para ver los archivos disponibles.")
            return
        
        # Conectar al canal si no está conectado
        if guild_id not in voice_clients or not voice_clients[guild_id].is_connected():
            try:
                channel = interaction.user.voice.channel
                voice_client = await channel.connect(timeout=15.0, reconnect=True)
                voice_clients[guild_id] = voice_client
                await safe_reply(interaction, f"🔊 Conectado a {channel.name}")
            except Exception as e:
                await safe_reply(interaction, f"❌ Error al conectar al canal de voz: {str(e)}")
                return
        
        voice_client = voice_clients[guild_id]
        
        # Si ya está reproduciendo, agregar a la cola
        if voice_client.is_playing():
            if guild_id not in music_queues:
                music_queues[guild_id] = []
            music_queues[guild_id].append(file_path)
            await safe_reply(interaction, f"➕ Agregado a la cola: `{archivo}` (Posición {len(music_queues[guild_id])})")
        else:
            # Reproducir directamente
            try:
                audio_source = discord.FFmpegPCMAudio(str(file_path), executable=FFMPEG_PATH)
                
                # Crear contexto simulado para play_next
                class FakeContext:
                    def __init__(self, guild):
                        self.guild = guild
                
                fake_ctx = FakeContext(interaction.guild)
                voice_client.play(audio_source, after=lambda e: play_next(fake_ctx))
                await safe_reply(interaction, f"🎵 Reproduciendo: `{archivo}`")
            except Exception as e:
                await safe_reply(interaction, f"❌ Error al reproducir: {str(e)}")
                
    except Exception as e:
        print(f"[/reproducir] Error: {e}")
        import traceback
        traceback.print_exc()
        try:
            await safe_reply(interaction, f"❌ Error: {e}")
        except:
            pass

@bot.tree.command(name="pausar", description="Pausa la reproducción actual")
async def slash_pausar(interaction: discord.Interaction):
    interaction_id = str(interaction.id)
    if interaction_id in processed_interactions:
        dbg(f"duplicate interaction ignored -> /pausar id={interaction_id}")
        return
    processed_interactions.append(interaction_id)
    
    try:
        if interaction.response.is_done():
            return
        guild_id = interaction.guild.id
        
        if guild_id in voice_clients and voice_clients[guild_id].is_playing():
            voice_clients[guild_id].pause()
            await safe_reply(interaction, "⏸️ Reproducción pausada")
        else:
            await safe_reply(interaction, "❌ No hay nada reproduciéndose")
    except (discord.errors.NotFound, discord.errors.HTTPException):
        pass

@bot.tree.command(name="reanudar", description="Reanuda la reproducción pausada")
async def slash_reanudar(interaction: discord.Interaction):
    interaction_id = str(interaction.id)
    if interaction_id in processed_interactions:
        dbg(f"duplicate interaction ignored -> /reanudar id={interaction_id}")
        return
    processed_interactions.append(interaction_id)
    
    try:
        if interaction.response.is_done():
            return
        guild_id = interaction.guild.id
        
        if guild_id in voice_clients and voice_clients[guild_id].is_paused():
            voice_clients[guild_id].resume()
            await safe_reply(interaction, "▶️ Reproducción reanudada")
        else:
            await safe_reply(interaction, "❌ No hay nada pausado")
    except (discord.errors.NotFound, discord.errors.HTTPException):
        pass

@bot.tree.command(name="detener", description="Detiene la reproducción y limpia la cola")
async def slash_detener(interaction: discord.Interaction):
    interaction_id = str(interaction.id)
    if interaction_id in processed_interactions:
        dbg(f"duplicate interaction ignored -> /detener id={interaction_id}")
        return
    processed_interactions.append(interaction_id)
    
    try:
        if interaction.response.is_done():
            return
        guild_id = interaction.guild.id
        
        if guild_id in voice_clients and voice_clients[guild_id].is_playing():
            voice_clients[guild_id].stop()
            if guild_id in music_queues:
                music_queues[guild_id] = []
            await safe_reply(interaction, "⏹️ Reproducción detenida y cola limpiada")
        else:
            await safe_reply(interaction, "❌ No hay nada reproduciéndose")
    except (discord.errors.NotFound, discord.errors.HTTPException):
        pass

@bot.tree.command(name="salir", description="El bot sale del canal de voz")
async def slash_salir(interaction: discord.Interaction):
    interaction_id = str(interaction.id)
    if interaction_id in processed_interactions:
        dbg(f"duplicate interaction ignored -> /salir id={interaction_id}")
        return
    processed_interactions.append(interaction_id)
    
    try:
        if interaction.response.is_done():
            return
        guild_id = interaction.guild.id
        
        if guild_id in voice_clients:
            await voice_clients[guild_id].disconnect()
            del voice_clients[guild_id]
            if guild_id in music_queues:
                music_queues[guild_id] = []
            await safe_reply(interaction, "👋 Desconectado del canal de voz")
        else:
            await safe_reply(interaction, "❌ No estoy en ningún canal de voz")
    except (discord.errors.NotFound, discord.errors.HTTPException):
        pass

# Ejecutar el bot
if __name__ == '__main__':
    TOKEN = os.getenv('DISCORD_TOKEN')
    if not TOKEN:
        print("Error: No se encontró el token de Discord en el archivo .env")
    else:
        # Evitar múltiples procesos del bot
        if not acquire_single_instance_lock():
            sys.exit(0)
        bot.run(TOKEN)
