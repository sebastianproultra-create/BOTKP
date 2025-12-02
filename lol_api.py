import aiohttp
import os
from typing import Optional, Dict, List

class RiotAPI:
    def __init__(self, api_key: str, region: str = 'LAN'):
        self.api_key = api_key
        self.region = region.lower()
        
        # Mapeo de regiones a plataformas de Riot
        self.region_to_platform = {
            'lan': 'la1',
            'las': 'la2',
            'na': 'na1',
            'br': 'br1',
            'euw': 'euw1',
            'eune': 'eun1',
            'kr': 'kr',
            'jp': 'jp1',
            'oce': 'oc1',
            'tr': 'tr1',
            'ru': 'ru'
        }
        
        # Mapeo de regiones a routing values (para Riot API v5)
        self.region_to_routing = {
            'lan': 'americas',
            'las': 'americas',
            'na': 'americas',
            'br': 'americas',
            'euw': 'europe',
            'eune': 'europe',
            'kr': 'asia',
            'jp': 'asia',
            'oce': 'sea',
            'tr': 'europe',
            'ru': 'europe'
        }
        
        self.platform = self.region_to_platform.get(self.region, 'la1')
        self.routing = self.region_to_routing.get(self.region, 'americas')
        
        self.headers = {
            'X-Riot-Token': self.api_key
        }
    
    async def get_summoner_by_riot_id(self, game_name: str, tag_line: str) -> Optional[Dict]:
        """Obtiene información del invocador por Riot ID (nombre#tag)"""
        url = f'https://{self.routing}.api.riotgames.com/riot/account/v1/accounts/by-riot-id/{game_name}/{tag_line}'
        
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, headers=self.headers) as response:
                    if response.status == 200:
                        account_data = await response.json()
                        
                        # Ahora obtener datos del invocador por PUUID
                        summoner_url = f'https://{self.platform}.api.riotgames.com/lol/summoner/v4/summoners/by-puuid/{account_data["puuid"]}'
                        async with session.get(summoner_url, headers=self.headers) as summ_response:
                            if summ_response.status == 200:
                                summoner_data = await summ_response.json()
                                # Combinar datos
                                summoner_data['gameName'] = account_data['gameName']
                                summoner_data['tagLine'] = account_data['tagLine']
                                summoner_data['puuid'] = account_data['puuid']
                                return summoner_data
                            else:
                                print(f"Error obteniendo summoner: {summ_response.status}")
                                return None
                    else:
                        print(f"Error obteniendo account: {response.status}")
                        return None
            except Exception as e:
                print(f"Error obteniendo invocador: {e}")
                return None
    
    async def get_champion_mastery(self, puuid: str, top: int = 10) -> Optional[List[Dict]]:
        """Obtiene la maestría de campeones de un invocador"""
        url = f'https://{self.platform}.api.riotgames.com/lol/champion-mastery/v4/champion-masteries/by-puuid/{puuid}/top?count={top}'
        
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, headers=self.headers) as response:
                    if response.status == 200:
                        return await response.json()
                    return None
            except Exception as e:
                print(f"Error obteniendo maestría: {e}")
                return None
    
    async def get_total_mastery_score(self, puuid: str) -> Optional[int]:
        """Obtiene el puntaje total de maestría"""
        url = f'https://{self.platform}.api.riotgames.com/lol/champion-mastery/v4/scores/by-puuid/{puuid}'
        
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, headers=self.headers) as response:
                    if response.status == 200:
                        return await response.json()
                    return None
            except Exception as e:
                print(f"Error obteniendo puntaje de maestría: {e}")
                return None
    
    async def get_ranked_stats(self, summoner_id: str) -> Optional[List[Dict]]:
        """Obtiene las estadísticas de ranked"""
        url = f'https://{self.platform}.api.riotgames.com/lol/league/v4/entries/by-summoner/{summoner_id}'
        
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, headers=self.headers) as response:
                    if response.status == 200:
                        return await response.json()
                    return None
            except Exception as e:
                print(f"Error obteniendo ranked: {e}")
                return None
    
    def get_champion_name(self, champion_id: int) -> str:
        """Mapeo básico de IDs de campeones a nombres"""
        # Diccionario con los campeones más populares
        champions = {
            1: "Annie", 2: "Olaf", 3: "Galio", 4: "Twisted Fate", 5: "Xin Zhao",
            6: "Urgot", 7: "LeBlanc", 8: "Vladimir", 9: "Fiddlesticks", 10: "Kayle",
            11: "Master Yi", 12: "Alistar", 13: "Ryze", 14: "Sion", 15: "Sivir",
            16: "Soraka", 17: "Teemo", 18: "Tristana", 19: "Warwick", 20: "Nunu",
            21: "Miss Fortune", 22: "Ashe", 23: "Tryndamere", 24: "Jax", 25: "Morgana",
            26: "Zilean", 27: "Singed", 28: "Evelynn", 29: "Twitch", 30: "Karthus",
            31: "Cho'Gath", 32: "Amumu", 33: "Rammus", 34: "Anivia", 35: "Shaco",
            36: "Dr. Mundo", 37: "Sona", 38: "Kassadin", 39: "Irelia", 40: "Janna",
            41: "Gangplank", 42: "Corki", 43: "Karma", 44: "Taric", 45: "Veigar",
            48: "Trundle", 50: "Swain", 51: "Caitlyn", 53: "Blitzcrank", 54: "Malphite",
            55: "Katarina", 56: "Nocturne", 57: "Maokai", 58: "Renekton", 59: "Jarvan IV",
            60: "Elise", 61: "Orianna", 62: "Wukong", 63: "Brand", 64: "Lee Sin",
            67: "Vayne", 68: "Rumble", 69: "Cassiopeia", 72: "Skarner", 74: "Heimerdinger",
            75: "Nasus", 76: "Nidalee", 77: "Udyr", 78: "Poppy", 79: "Gragas",
            80: "Pantheon", 81: "Ezreal", 82: "Mordekaiser", 83: "Yorick", 84: "Akali",
            85: "Kennen", 86: "Garen", 89: "Leona", 90: "Malzahar", 91: "Talon",
            92: "Riven", 96: "Kog'Maw", 98: "Shen", 99: "Lux", 101: "Xerath",
            102: "Shyvana", 103: "Ahri", 104: "Graves", 105: "Fizz", 106: "Volibear",
            107: "Rengar", 110: "Varus", 111: "Nautilus", 112: "Viktor", 113: "Sejuani",
            114: "Fiora", 115: "Ziggs", 117: "Lulu", 119: "Draven", 120: "Hecarim",
            121: "Kha'Zix", 122: "Darius", 126: "Jayce", 127: "Lissandra", 131: "Diana",
            133: "Quinn", 134: "Syndra", 136: "Aurelion Sol", 141: "Kayn", 142: "Zoe",
            143: "Zyra", 145: "Kai'Sa", 147: "Seraphine", 150: "Gnar", 154: "Zac",
            157: "Yasuo", 161: "Vel'Koz", 163: "Taliyah", 164: "Camille", 166: "Akshan",
            200: "Bel'Veth", 201: "Braum", 202: "Jhin", 203: "Kindred", 221: "Zeri",
            222: "Jinx", 223: "Tahm Kench", 234: "Viego", 235: "Senna", 236: "Lucian",
            238: "Zed", 240: "Kled", 245: "Ekko", 246: "Qiyana", 254: "Vi",
            266: "Aatrox", 267: "Nami", 268: "Azir", 350: "Yuumi", 360: "Samira",
            412: "Thresh", 420: "Illaoi", 421: "Rek'Sai", 427: "Ivern", 429: "Kalista",
            432: "Bard", 497: "Rakan", 498: "Xayah", 516: "Ornn", 517: "Sylas",
            518: "Neeko", 523: "Aphelios", 526: "Rell", 555: "Pyke", 711: "Vex",
            777: "Yone", 875: "Sett", 876: "Lillia", 887: "Gwen", 888: "Renata Glasc",
            895: "Nilah", 897: "K'Sante", 902: "Milio", 910: "Hwei", 950: "Naafiri",
            901: "Smolder", 233: "Briar", 893: "Aurora"
        }
        return champions.get(champion_id, f"Campeón {champion_id}")
    
    def get_rank_emoji(self, tier: str) -> str:
        """Retorna emoji según el tier"""
        emojis = {
            'IRON': '🔩',
            'BRONZE': '🥉',
            'SILVER': '🥈',
            'GOLD': '🥇',
            'PLATINUM': '💎',
            'EMERALD': '💚',
            'DIAMOND': '💠',
            'MASTER': '👑',
            'GRANDMASTER': '⭐',
            'CHALLENGER': '🏆'
        }
        return emojis.get(tier, '❓')
