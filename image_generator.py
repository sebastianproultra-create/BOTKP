from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
import requests
from io import BytesIO
import os
import re

class RankingImageGenerator:
    def __init__(self):
        self.width = 1400
        self.height = 900
        # Colores exactos de League of Legends (de la UI oficial)
        self.bg_color = (1, 10, 19)  # Azul oscuro casi negro
        self.gold_border = (205, 160, 105)  # Dorado oficial LoL
        self.accent_color = (200, 170, 110)  # Dorado texto
        self.blue_glow = (10, 140, 220)  # Azul eléctrico LoL
        self.dark_overlay = (0, 5, 10)  # Negro azulado
        self.cache_dir = "image_cache"
        os.makedirs(self.cache_dir, exist_ok=True)
        
    def download_image(self, url, cache_name=None):
        """Descarga una imagen desde una URL con sistema de caché"""
        try:
            # Verificar si existe en caché
            if cache_name:
                cache_path = os.path.join(self.cache_dir, cache_name)
                if os.path.exists(cache_path):
                    return Image.open(cache_path)
            
            response = requests.get(url, timeout=5)
            if response.status_code == 200:
                img = Image.open(BytesIO(response.content))
                
                # Guardar en caché
                if cache_name:
                    img.save(cache_path)
                
                return img
        except:
            pass
        return None
    
    def create_gradient_background(self):
        """Crea un fondo con imagen de League of Legends"""
        # Intentar cargar imagen de fondo
        bg_path = "lol_background.jpg"
        if os.path.exists(bg_path):
            try:
                # Cargar y redimensionar imagen de fondo
                bg_img = Image.open(bg_path)
                bg_img = bg_img.resize((self.width, self.height), Image.Resampling.LANCZOS)
                
                # Oscurecer la imagen para que el texto sea legible
                enhancer = ImageEnhance.Brightness(bg_img)
                bg_img = enhancer.enhance(0.4)  # 40% de brillo
                
                # Aplicar desenfoque sutil
                bg_img = bg_img.filter(ImageFilter.GaussianBlur(3))
                
                # Agregar overlay oscuro
                overlay = Image.new('RGBA', (self.width, self.height), (0, 0, 0, 100))
                bg_img = bg_img.convert('RGBA')
                bg_img = Image.alpha_composite(bg_img, overlay)
                
                return bg_img.convert('RGB')
            except Exception as e:
                print(f"Error cargando fondo: {e}")
        
        # Fallback: crear fondo degradado si no existe la imagen
        img = Image.new('RGB', (self.width, self.height), self.bg_color)
        draw = ImageDraw.Draw(img)
        
        # Degradado azul oscuro a negro (estilo LoL)
        for i in range(self.height):
            alpha = i / self.height
            r = int(self.bg_color[0] + (5 - self.bg_color[0]) * alpha)
            g = int(self.bg_color[1] + (15 - self.bg_color[1]) * alpha)
            b = int(self.bg_color[2] + (30 - self.bg_color[2]) * alpha)
            draw.line([(0, i), (self.width, i)], fill=(r, g, b))
        
        # Efectos de brillo estilo LoL
        overlay = Image.new('RGBA', (self.width, self.height), (0, 0, 0, 0))
        overlay_draw = ImageDraw.Draw(overlay)
        
        # Brillos azules característicos de LoL
        circles = [
            (150, 100, 200, (16, 128, 200, 20)),  # Azul brillante
            (self.width - 150, 150, 250, (16, 128, 200, 15)),
            (200, self.height - 200, 180, (100, 180, 255, 18)),
            (self.width - 200, self.height - 150, 220, (50, 150, 255, 12)),
            # Toques dorados
            (self.width // 2, 100, 150, (200, 170, 110, 10))
        ]
        
        for x, y, radius, color in circles:
            overlay_draw.ellipse(
                [(x - radius, y - radius), (x + radius, y + radius)],
                fill=color
            )
        
        # Combinar con el fondo
        img = Image.alpha_composite(img.convert('RGBA'), overlay).convert('RGB')
        
        return img
    
    def get_font(self, size, bold=False):
        """Obtiene una fuente (usa Arial o fuente del sistema)"""
        fonts_to_try = []
        
        if bold:
            fonts_to_try = [
                "seguisb.ttf",      # Segoe UI Semibold
                "seguiemj.ttf",     # Segoe UI Emoji
                "C:\\Windows\\Fonts\\seguiemj.ttf",
                "arialbd.ttf",      # Arial Bold
            ]
        else:
            fonts_to_try = [
                "segoeui.ttf",      # Segoe UI
                "seguiemj.ttf",     # Segoe UI Emoji
                "C:\\Windows\\Fonts\\seguiemj.ttf",
                "arial.ttf",        # Arial
            ]
        
        for font_path in fonts_to_try:
            try:
                return ImageFont.truetype(font_path, size)
            except:
                continue
        
        # Último fallback a fuente por defecto
        return ImageFont.load_default()
    
    def clean_text_for_rendering(self, text):
        """Limpia el texto removiendo emojis y caracteres que no se pueden renderizar"""
        # Patrón para detectar emojis y símbolos especiales
        emoji_pattern = re.compile(
            "["
            u"\U0001F600-\U0001F64F"  # emoticons
            u"\U0001F300-\U0001F5FF"  # symbols & pictographs
            u"\U0001F680-\U0001F6FF"  # transport & map symbols
            u"\U0001F1E0-\U0001F1FF"  # flags (iOS)
            u"\U00002702-\U000027B0"
            u"\U000024C2-\U0001F251"
            u"\U0001F900-\U0001F9FF"  # Supplemental Symbols and Pictographs
            u"\U0001FA00-\U0001FA6F"  # Chess Symbols
            u"\U00002600-\U000026FF"  # Miscellaneous Symbols
            "]+", flags=re.UNICODE)
        
        # Remover emojis
        cleaned = emoji_pattern.sub('', text)
        # Solo remover caracteres de control (no visibles), pero mantener letras, números, espacios y puntuación normal
        cleaned = ''.join(char for char in cleaned if char.isprintable() or char.isspace())
        # Limpiar espacios múltiples y espacios al final
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()
        return cleaned
    
    def add_podium_spot(self, img, data, position, y_offset):
        """Agrega un puesto del podium a la imagen con efectos mejorados"""
        draw = ImageDraw.Draw(img, 'RGBA')
        
        # Posición base
        x_base = 120
        y_base = y_offset
        
        # Medalla más sutil (solo para mostrar posición internamente)
        medal_symbols = {1: "1", 2: "2", 3: "3", 4: "4", 5: "5", 
                        6: "6", 7: "7", 8: "8", 9: "9", 10: "10"}
        medal_text = medal_symbols.get(position, f"{position}")
        medal_colors = {1: (255, 215, 0), 2: (192, 192, 192), 3: (205, 127, 50)}
        medal_color = medal_colors.get(position, (150, 150, 150))
        
        # Colores por posición (exactos de LoL)
        colors = {
            1: (205, 160, 105),   # Dorado oficial LoL
            2: (140, 160, 180),   # Plata
            3: (165, 105, 70)     # Bronce
        }
        box_color = colors.get(position, (50, 80, 120))  # Azul para otros
        
        # Sombra del rectángulo (más pronunciada estilo LoL)
        shadow_offset = 6
        draw.rounded_rectangle(
            [(x_base - 15 + shadow_offset, y_base - 5 + shadow_offset), 
             (self.width - 120 + shadow_offset, y_base + 155 + shadow_offset)],
            radius=8,
            fill=(0, 0, 0, 180)  # Sombra muy oscura
        )
        
        # Caja principal con estilo LoL (fondo negro casi opaco)
        # Crear caja del tamaño exacto que necesitamos
        box_width = self.width - 240
        box_height = 165
        bg_box = Image.new('RGBA', (box_width, box_height), (0, 0, 0, 0))
        bg_draw = ImageDraw.Draw(bg_box)
        
        # Borde dorado GRUESO primero (estilo oficial LoL - 5px)
        bg_draw.rounded_rectangle(
            [(0, 0), (box_width - 1, box_height - 1)],
            radius=8,
            outline=box_color,
            width=5
        )
        
        # Fondo negro sólido ENCIMA (como en los patch notes de LoL)
        # Ajustado para quedar dentro del borde (5px de margen)
        bg_draw.rounded_rectangle(
            [(5, 5), (box_width - 6, box_height - 6)],
            radius=5,
            fill=(0, 8, 15, 240)  # Casi opaco, azul muy oscuro
        )
        
        # Brillo dorado interno sutil (como en el cliente)
        bg_draw.rounded_rectangle(
            [(7, 7), (box_width - 8, box_height - 8)],
            radius=4,
            outline=(255, 220, 150, 50),  # Brillo dorado suave
            width=1
        )
        
        # Pegar la caja
        img.paste(bg_box, (x_base - 15, y_base - 5), bg_box)
        
        # Descargar imagen del campeón
        champ_name = data['champion_name'].replace(' ', '').replace("'", '')
        champ_url = f"https://ddragon.leagueoflegends.com/cdn/14.23.1/img/champion/{champ_name}.png"
        champ_img = self.download_image(champ_url, f"{champ_name}.png")
        
        if champ_img:
            # Redimensionar imagen del campeón
            champ_img = champ_img.resize((140, 140), Image.Resampling.LANCZOS)
            
            # Crear máscara circular con sombra
            mask = Image.new('L', (140, 140), 0)
            mask_draw = ImageDraw.Draw(mask)
            mask_draw.ellipse((0, 0, 140, 140), fill=255)
            
            # Agregar sombra a la imagen circular
            shadow_img = Image.new('RGBA', (150, 150), (0, 0, 0, 0))
            shadow_draw = ImageDraw.Draw(shadow_img)
            shadow_draw.ellipse((5, 5, 145, 145), fill=(0, 0, 0, 100))
            shadow_img = shadow_img.filter(ImageFilter.GaussianBlur(5))
            
            # Pegar sombra
            img.paste(shadow_img, (x_base - 5, y_base - 5), shadow_img)
            
            # Pegar imagen circular
            img.paste(champ_img, (x_base, y_base), mask)
            
            # Borde dorado GRUESO estilo LoL con degradado
            # Borde exterior dorado grueso
            draw.ellipse(
                [(x_base - 6, y_base - 6), (x_base + 146, y_base + 146)],
                outline=box_color,
                width=5
            )
            
            # Indicador circular de nivel de maestría (estilo cliente LoL)
            mastery_level = data['level']
            
            if mastery_level >= 5:
                # URLs correctas de las insignias de maestría desde Community Dragon
                ddragon_mastery_urls = {
                    5: "https://raw.communitydragon.org/pbe/plugins/rcp-be-lol-game-data/global/default/content/src/leagueclient/championmastery5icon.png",
                    6: "https://raw.communitydragon.org/pbe/plugins/rcp-be-lol-game-data/global/default/content/src/leagueclient/championmastery6icon.png", 
                    7: "https://raw.communitydragon.org/pbe/plugins/rcp-be-lol-game-data/global/default/content/src/leagueclient/championmastery7icon.png",
                    8: "https://raw.communitydragon.org/pbe/plugins/rcp-be-lol-game-data/global/default/content/src/leagueclient/championmastery8icon.png",
                    9: "https://raw.communitydragon.org/pbe/plugins/rcp-be-lol-game-data/global/default/content/src/leagueclient/championmastery9icon.png",
                    10: "https://raw.communitydragon.org/pbe/plugins/rcp-be-lol-game-data/global/default/content/src/leagueclient/championmastery10icon.png",
                }
                
                # Determinar qué nivel de insignia mostrar
                if mastery_level >= 10:
                    badge_level = 10
                elif mastery_level >= 9:
                    badge_level = 9
                elif mastery_level >= 8:
                    badge_level = 8
                elif mastery_level >= 7:
                    badge_level = 7
                elif mastery_level >= 6:
                    badge_level = 6
                else:
                    badge_level = 5
                
                mastery_url = ddragon_mastery_urls.get(badge_level)
                print(f"Intentando descargar insignia nivel {badge_level} desde: {mastery_url}")
                
                mastery_badge = None
                if mastery_url:
                    mastery_badge = self.download_image(mastery_url, f"mastery_{badge_level}.png")
                
                if mastery_badge:
                    print(f"Insignia de maestría nivel {badge_level} descargada exitosamente")
                    # Redimensionar la insignia
                    badge_size = 45
                    mastery_badge = mastery_badge.resize((badge_size, badge_size), Image.Resampling.LANCZOS)
                    
                    # Convertir a RGBA si no lo es
                    if mastery_badge.mode != 'RGBA':
                        mastery_badge = mastery_badge.convert('RGBA')
                    
                    # Posición en la esquina inferior derecha del avatar
                    badge_x = x_base + 140 - badge_size
                    badge_y = y_base + 140 - badge_size
                    
                    # Pegar la insignia
                    img.paste(mastery_badge, (badge_x, badge_y), mastery_badge)
                else:
                    print(f"No se pudo descargar la insignia de maestría nivel {badge_level}, usando fallback")
                    # Fallback al círculo con número
                    badge_size = 35
                    badge_x = x_base + 140 - badge_size
                    badge_y = y_base + 140 - badge_size
                    
                    # Fondo del círculo (negro)
                    draw.ellipse(
                        [(badge_x, badge_y), (badge_x + badge_size, badge_y + badge_size)],
                        fill=(0, 0, 0, 255)
                    )
                    
                    # Borde dorado
                    draw.ellipse(
                        [(badge_x, badge_y), (badge_x + badge_size, badge_y + badge_size)],
                        outline=box_color,
                        width=3
                    )
                    
                    # Número del nivel
                    font_badge = self.get_font(16, bold=True)
                    level_text = str(mastery_level)
                    try:
                        bbox = draw.textbbox((0, 0), level_text, font=font_badge)
                        text_w = bbox[2] - bbox[0]
                        text_h = bbox[3] - bbox[1]
                    except:
                        text_w = len(level_text) * 10
                        text_h = 16
                    
                    text_x = badge_x + (badge_size - text_w) // 2
                    text_y = badge_y + (badge_size - text_h) // 2 - 2
                    
                    draw.text(
                        (text_x, text_y),
                        level_text,
                        fill=self.gold_border,
                        font=font_badge
                    )
        
        # Textos con sombras (más grandes como en el cliente)
        font_name = self.get_font(38, bold=True)
        font_champ = self.get_font(32, bold=True)
        font_points = self.get_font(24)
        font_account = self.get_font(20)
        
        text_x = x_base + 160
        
        # Función para dibujar texto estilo LoL (sin tanto brillo, más limpio)
        def draw_text_with_shadow(pos, text, font, color, glow=False):
            # Sombra oscura simple (estilo LoL limpio)
            draw.text((pos[0] + 2, pos[1] + 2), text, fill=(0, 0, 0, 255), font=font)
            # Texto principal
            draw.text(pos, text, fill=color, font=font)
        
        # Posición pequeña y nombre del jugador (posición más discreta)
        font_position = self.get_font(20, bold=True)
        # Posición pequeña arriba a la izquierda
        draw_text_with_shadow(
            (text_x - 35, y_base + 8),
            medal_text,
            font_position,
            box_color  # Color según posición
        )
        
        # Nombre del jugador (sin #1, #2 adelante)
        player_name = self.clean_text_for_rendering(data['member'].display_name)
        # Si el nombre queda vacío o solo con puntos, usar el nombre de Riot
        if not player_name or player_name.replace('.', '').replace(' ', '').strip() == '':
            player_name = data['account']['gameName']
        draw_text_with_shadow(
            (text_x, y_base + 5),
            player_name,
            font_name,
            (255, 255, 255)
        )
        
        # Nombre del campeón en dorado (sin nivel redundante)
        draw_text_with_shadow(
            (text_x, y_base + 50),
            f"{data['champion_name']}",
            font_champ,
            self.gold_border
        )
        
        # Cuenta de Riot (gris claro)
        draw_text_with_shadow(
            (text_x, y_base + 90),
            f"{data['account']['gameName']}#{data['account']['tagLine']}",
            font_account,
            (160, 170, 180)  # Gris claro
        )
        
        # Puntos de maestría (blanco)
        points_text = f"{data['points']:,} puntos de maestria"
        draw_text_with_shadow(
            (text_x, y_base + 120),
            points_text,
            font_points,
            (255, 255, 255)  # Blanco limpio
        )
        
        return img
    
    def generate_ranking_image(self, ranking_data, server_name, region):
        """Genera la imagen completa del ranking con efectos mejorados"""
        # Calcular altura dinámica según cantidad de jugadores
        num_players = len(ranking_data)
        player_height = 175  # Altura por jugador
        base_height = 250  # Espacio para título y footer
        self.height = base_height + (num_players * player_height)
        
        # Crear fondo
        img = self.create_gradient_background()
        draw = ImageDraw.Draw(img, 'RGBA')
        
        # Banner superior con degradado
        banner_height = 160
        for i in range(banner_height):
            alpha = i / banner_height
            opacity = int(80 * (1 - alpha))
            draw.line(
                [(0, i), (self.width, i)],
                fill=(0, 0, 0, opacity)
            )
        
        # Título principal estilo LoL oficial con ícono
        font_title = self.get_font(60, bold=True)
        title_text = "RANKING DE CAMPEONES"
        
        # Intentar cargar ícono de LoL
        lol_icon = None
        # Probar varias URLs del ícono de LoL
        icon_urls = [
            "https://am-a.akamaihd.net/image?resize=72:&f=http%3A%2F%2Fstatic.developer.riotgames.com%2Fimg%2Flol-icon.png",
            "https://raw.communitydragon.org/latest/plugins/rcp-fe-lol-game-data/global/default/assets/loadouts/summoner_icon_poro.png",
            "https://ddragon.leagueoflegends.com/cdn/14.23.1/img/profileicon/29.png"
        ]
        
        for icon_url in icon_urls:
            lol_icon = self.download_image(icon_url, "lol_icon.png")
            if lol_icon:
                break
        
        try:
            bbox = draw.textbbox((0, 0), title_text, font=font_title)
            title_width = bbox[2] - bbox[0]
        except:
            title_width = len(title_text) * 37
        
        # Calcular posición para centrar título con ícono
        icon_size = 70
        total_width = title_width + (icon_size + 20 if lol_icon else 0)
        start_x = (self.width - total_width) // 2
        
        # Posiciones Y - alinear verticalmente el ícono con el texto
        text_y = 30
        
        # Dibujar ícono de LoL si se cargó
        if lol_icon:
            icon_resized = lol_icon.resize((icon_size, icon_size), Image.Resampling.LANCZOS)
            # Convertir a RGBA si no lo es
            if icon_resized.mode != 'RGBA':
                icon_resized = icon_resized.convert('RGBA')
            # Calcular Y del ícono para que esté centrado con el texto
            # El texto tiene altura aproximada de 60px, centrar el ícono de 70px con eso
            icon_y = text_y + (60 - icon_size) // 2 + 5
            img.paste(icon_resized, (start_x, icon_y), icon_resized)
            title_x = start_x + icon_size + 20
        else:
            title_x = start_x
        
        # Sombra simple y oscura
        draw.text(
            (title_x + 3, text_y + 3),
            title_text,
            fill=(0, 0, 0, 255),
            font=font_title
        )
        # Texto dorado oficial LoL
        draw.text(
            (title_x, text_y),
            title_text,
            fill=self.gold_border,
            font=font_title
        )
        
        # Subtítulo estilo cliente LoL
        font_subtitle = self.get_font(24)
        subtitle = f"{server_name}"
        
        try:
            bbox = draw.textbbox((0, 0), subtitle, font=font_subtitle)
            subtitle_width = bbox[2] - bbox[0]
        except:
            subtitle_width = len(subtitle) * 15
        
        subtitle_x = (self.width - subtitle_width) // 2
        
        # Sombra
        draw.text(
            (subtitle_x + 2, 107),
            subtitle,
            fill=(0, 0, 0, 255),
            font=font_subtitle
        )
        # Texto gris claro
        draw.text(
            (subtitle_x, 105),
            subtitle,
            fill=(140, 150, 160),
            font=font_subtitle
        )
        
        # Línea decorativa simple estilo LoL oficial
        line_y = 145
        # Línea dorada principal (como en patch notes)
        draw.line(
            [(100, line_y), (self.width - 100, line_y)],
            fill=self.gold_border,
            width=2
        )
        
        # Agregar TODOS los jugadores
        start_y = 180
        spacing = 175
        for i, data in enumerate(ranking_data, 1):
            y_pos = start_y + ((i - 1) * spacing)
            img = self.add_podium_spot(img, data, i, y_pos)
        
        # Footer mejorado con fondo
        footer_y = self.height - 80
        footer_height = 80
        
        # Fondo del footer con gradiente
        for i in range(footer_height):
            alpha = i / footer_height
            opacity = int(60 * alpha)
            draw.line(
                [(0, footer_y + i), (self.width, footer_y + i)],
                fill=(0, 0, 0, opacity)
            )
        
        # Línea superior del footer
        draw.line(
            [(80, footer_y), (self.width - 80, footer_y)],
            fill=self.accent_color,
            width=2
        )
        
        # Texto del footer
        font_footer = self.get_font(22)
        footer_text = f"Total de {len(ranking_data)} mains registrados en el servidor"
        
        try:
            bbox = draw.textbbox((0, 0), footer_text, font=font_footer)
            footer_width = bbox[2] - bbox[0]
        except:
            footer_width = len(footer_text) * 13
        
        footer_x = (self.width - footer_width) // 2
        
        # Sombra del footer
        draw.text(
            (footer_x + 2, footer_y + 32),
            footer_text,
            fill=(0, 0, 0, 180),
            font=font_footer
        )
        draw.text(
            (footer_x, footer_y + 30),
            footer_text,
            fill=(150, 150, 150),
            font=font_footer
        )
        
        return img
    
    def save_image(self, img, filename="ranking.png"):
        """Guarda la imagen generada"""
        img.save(filename, 'PNG', quality=95)
        return filename
