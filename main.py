import sys
import random
import json
import os
import math
import asyncio
import pygame

w = 900
h = 600
pygame.init()
screen = pygame.display.set_mode((w, h))
pygame.display.set_caption("Plants vs Zombies - Nano Evolution & Multiverse")

# ================= 🔤 多平台 CJK 實體字型搜尋器 🔤 =================
def get_cjk_font(size, bold=False):
    font_candidates = [
        'microsoftjhenghei', 'microsoft jhenghei', 'msjh', 
        'pingfangtc', 'pingfang tc', 'pingfanghk', 'heiti tc', 'stheitimedium',
        'simhei', 'microsoft yahei', 'dengxian', 'kaiu', 'mingliu',
        'noto sans cjk tc', 'notosanscjk', 'arial unicode ms'
    ]
    for name in font_candidates:
        matched_path = pygame.font.match_font(name)
        if matched_path:
            try:
                f = pygame.font.Font(matched_path, size)
                f.set_bold(bold)
                return f
            except Exception: pass
                
    all_installed = set(pygame.font.get_fonts())
    for name in font_candidates:
        clean_name = name.replace(" ", "").lower()
        if clean_name in all_installed:
            try: return pygame.font.SysFont(clean_name, size, bold=bold)
            except Exception: pass

    try:
        return pygame.font.SysFont(['microsoftjhenghei', 'pingfangtc', 'simhei', 'sans-serif'], size, bold=bold)
    except Exception:
        return pygame.font.Font(None, size)

font = get_cjk_font(19)
font_bold = get_cjk_font(21, bold=True)
font_large = get_cjk_font(36, bold=True)

SHOVEL_RECT = pygame.Rect(785, 8, 55, 79)
LOGIN_USER_RECT = pygame.Rect(w//2 - 140, 200, 280, 36)
LOGIN_PASS_RECT = pygame.Rect(w//2 - 140, 270, 280, 36)
SAVE_FILE = "saves.json"

# ================= 📐 GRID SYSTEM 📐 =================
GRID_START_X = 80
GRID_START_Y = 100
CELL_W = 80
CELL_H = 95

def get_grid_cell(x, y):
    if x < GRID_START_X or y < GRID_START_Y: return None
    col = (x - GRID_START_X) // CELL_W
    row = (y - GRID_START_Y) // CELL_H
    if 0 <= col < 9 and 0 <= row < 5:
        return int(col), int(row)
    return None

def get_cell_pos(col, row):
    return GRID_START_X + col * CELL_W, GRID_START_Y + row * CELL_H

# ================= 🎨 UI HELPERS 🎨 =================
def draw_glass_card(surface, rect, border_color, bg_color=(15, 20, 35, 220), border_radius=10, border_width=2):
    card_surf = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    pygame.draw.rect(card_surf, bg_color, (0, 0, rect.width, rect.height), border_radius=border_radius)
    pygame.draw.rect(card_surf, border_color, (0, 0, rect.width, rect.height), width=border_width, border_radius=border_radius)
    pygame.draw.line(card_surf, (255, 255, 255, 40), (border_radius, 3), (rect.width - border_radius, 3), 2)
    surface.blit(card_surf, rect.topleft)

def draw_progress_bar(surface, x, y, width, height, current, max_val, bar_color=(0, 255, 200), bg_color=(30, 40, 60)):
    pygame.draw.rect(surface, bg_color, (x, y, width, height), border_radius=height//2)
    progress_ratio = max(0.0, min(1.0, current / max_val if max_val > 0 else 0))
    fill_w = int(width * progress_ratio)
    if fill_w > 0:
        pygame.draw.rect(surface, bar_color, (x, y, fill_w, height), border_radius=height//2)
        pygame.draw.rect(surface, (255, 255, 255, 120), (x, y, fill_w, height//3), border_radius=height//2)
    pygame.draw.rect(surface, (100, 120, 150), (x, y, width, height), width=1, border_radius=height//2)
    pct_str = f"{int(current)}/{int(max_val)}"
    txt = font.render(pct_str, True, (255, 255, 255))
    surface.blit(txt, (x + width//2 - txt.get_width()//2, y + height//2 - txt.get_height()//2))

# ================= 💥 爆炸衝擊波粒子特效 💥 =================
class ExplosionEffect(pygame.sprite.Sprite):
    def __init__(self, x, y, max_radius=90, color=(255, 80, 0)):
        super().__init__()
        self.x, self.y = x, y
        self.radius = 10
        self.max_radius = max_radius
        self.color = color
        self.alpha = 255
        self.image = pygame.Surface((max_radius * 2, max_radius * 2), pygame.SRCALPHA)
        self.rect = self.image.get_rect(center=(x, y))

    def update(self):
        self.radius += 8
        self.alpha -= 18
        if self.alpha <= 0 or self.radius >= self.max_radius:
            self.kill()
        else:
            self.image.fill((0, 0, 0, 0))
            pygame.draw.circle(self.image, (*self.color, max(0, self.alpha)), (self.max_radius, self.max_radius), self.radius, width=6)
            pygame.draw.circle(self.image, (255, 255, 200, max(0, self.alpha)), (self.max_radius, self.max_radius), max(1, self.radius - 12))

# ================= 🖼️ 實體圖片載入器 🖼️ =================
def create_fallback_sunflower():
    surf = pygame.Surface((60, 65), pygame.SRCALPHA)
    pygame.draw.circle(surf, (255, 215, 0), (30, 25), 20)
    return surf

def create_fallback_zombie():
    surf = pygame.Surface((75, 85), pygame.SRCALPHA)
    pygame.draw.rect(surf, (100, 120, 90), (20, 10, 35, 70), border_radius=5)
    return surf

def load_image_safe(path, size=None, fallback_func=None):
    if os.path.exists(path):
        try:
            img = pygame.image.load(path).convert_alpha()
            if size: img = pygame.transform.scale(img, size)
            return img
        except Exception: pass
    if fallback_func: return fallback_func()
    w_img, h_img = size if size else (60, 60)
    surf = pygame.Surface((w_img, h_img), pygame.SRCALPHA)
    surf.fill((0, 200, 0))
    return surf

# ================= 💾 JSON PERSISTENCE SYSTEM 💾 =================
user_database = {}
current_user = ""
current_password_hash = ""
is_admin_mode = False

typed_user = ""
typed_pass = ""
typing_focus = "USER" 
login_error_msg = ""

season_xp = 120
season_level = 3
nano_energy = 0
tower_floor = 1

active_skins = {"CYBER_PEA", "NEON_SUN", "QUANTUM_NUT"}
is_pea_awakened = True
is_sun_awakened = True
is_nut_awakened = True
is_snow_awakened = True

equipped_title = "菜鳥園丁"
unlocked_titles = ["菜鳥園丁"]

ALL_TITLES = [
    {"id": "菜鳥園丁", "name": "【菜鳥園丁】", "desc": "完成初始登入遊戲預設獲得"},
    {"id": "奈米先鋒", "name": "【奈米先鋒】", "desc": "解鎖奈米科技核心防線"},
    {"id": "霓虹大師", "name": "【霓虹大師】", "desc": "擁有極致霓虹光芒之力量"},
    {"id": "鋼鐵防線", "name": "【鋼鐵防線】", "desc": "堅果防禦達到最高覺醒狀態"},
    {"id": "時空主宰", "name": "【時空主宰】", "desc": "征服異次元裂縫全數關卡"}
]

task_data = {
    "zombies_killed": 0,
    "plants_placed": 0,
    "levels_cleared": 0,
    "daily_claim_1": False,
    "daily_claim_2": False,
    "season_claim_1": False
}

def load_all_saves():
    global user_database
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f: user_database = json.load(f)
        except: user_database = {}
    else: user_database = {}
    
    if "admin" not in user_database:
        user_database["admin"] = {
            "password": "adminpass",
            "highest_unlocked_level": 12,
            "coin_num": 9999,
            "sun_upgrade_lvl": 3,
            "is_pea_awakened": True,
            "is_sun_awakened": True,
            "is_nut_awakened": True,
            "is_snow_awakened": True,
            "nano_energy": 2000,
            "tower_floor": 5,
            "active_skins": ["CYBER_PEA", "NEON_SUN", "QUANTUM_NUT"],
            "equipped_title": "時空主宰",
            "unlocked_titles": ["菜鳥園丁", "奈米先鋒", "霓虹大師", "鋼鐵防線", "時空主宰"],
            "is_admin": True
        }

def save_current_user_data():
    global user_database, current_user
    if not current_user or current_user == "Guest": return
    user_database[current_user] = {
        "password": current_password_hash,
        "highest_unlocked_level": highest_unlocked_level,
        "coin_num": coin_num,
        "sun_upgrade_lvl": sun_upgrade_lvl,
        "is_pea_awakened": is_pea_awakened,
        "is_sun_awakened": is_sun_awakened,
        "is_nut_awakened": is_nut_awakened,
        "is_snow_awakened": is_snow_awakened,
        "nano_energy": nano_energy,
        "tower_floor": tower_floor,
        "active_skins": list(active_skins),
        "equipped_title": equipped_title,
        "unlocked_titles": unlocked_titles,
        "is_admin": is_admin_mode
    }
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f: json.dump(user_database, f, indent=4, ensure_ascii=False)
    except Exception as e: print(f"[Database Error]: {e}")

load_all_saves()

# ================= Sound System =================
pygame.mixer.init()
shoot_sound = eat_sound = coin_sound = boom_sound = None
try:
    pygame.mixer.music.load('bgm.mp3')
    pygame.mixer.music.play(-1)
    pygame.mixer.music.set_volume(0.25)
except: pass
try: shoot_sound = pygame.mixer.Sound('shoot.wav')
except: pass
try: eat_sound = pygame.mixer.Sound('eat.wav')
except: pass
try: coin_sound = pygame.mixer.Sound('coin.wav')
except: pass
try: 
    boom_sound = pygame.mixer.Sound('boom.wav')
    boom_sound.set_volume(1.0)
except: pass

# ================= 載入全部實體 PNG 圖檔資源 =================
bg_image = load_image_safe('bgimg.png', (w, h))

sunflower_img = load_image_safe('sunflower_1.png', (60, 65), fallback_func=create_fallback_sunflower)
pea_img = load_image_safe('pea_1.png', (60, 65))
gatling_img = load_image_safe('gatling.png', (60, 65))
wallnut_img1 = load_image_safe('wallnut_1.png', (60, 70))
snowpea_img = load_image_safe('snowpea.png', (60, 65))
repeater_img = load_image_safe('repeater.png', (60, 65))
cherry_img = load_image_safe('cherry.png', (65, 65))
chomper_img = load_image_safe('chomper.png', (65, 65))
potatomine_img = load_image_safe('potatomine.png', (65, 65))

bullet_img = load_image_safe("bullet.png", (16, 16))
zombie_img = load_image_safe('zombie_1.png', (75, 85), fallback_func=create_fallback_zombie)

def create_procedural_card(name, cost, plant_img, style="CLASSIC"):
    surf = pygame.Surface((55, 79), pygame.SRCALPHA)
    if style == "NANO":
        pygame.draw.rect(surf, (15, 25, 45, 230), (0, 0, 55, 79), border_radius=8)
        pygame.draw.rect(surf, (0, 220, 255), (0, 0, 55, 79), width=2, border_radius=8)
        pygame.draw.rect(surf, (25, 40, 65), (3, 3, 49, 48), border_radius=5)
    elif style == "DIMENSION":
        pygame.draw.rect(surf, (30, 10, 45, 230), (0, 0, 55, 79), border_radius=8)
        pygame.draw.rect(surf, (180, 50, 255), (0, 0, 55, 79), width=2, border_radius=8)
        pygame.draw.rect(surf, (50, 20, 70), (3, 3, 49, 48), border_radius=5)
    else:
        pygame.draw.rect(surf, (222, 184, 135), (0, 0, 55, 79), border_radius=6)
        pygame.draw.rect(surf, (139, 69, 19), (0, 0, 55, 79), width=2, border_radius=6)
        pygame.draw.rect(surf, (40, 50, 60), (3, 3, 49, 48), border_radius=4)
    
    if plant_img:
        icon = pygame.transform.scale(plant_img, (40, 42))
        surf.blit(icon, (7, 6))

    tag_bg = (0, 40, 60) if style == "NANO" else (50, 10, 70) if style == "DIMENSION" else (255, 255, 255)
    tag_fg = (0, 255, 200) if style == "NANO" else (255, 150, 255) if style == "DIMENSION" else (0, 0, 0)
    pygame.draw.rect(surf, tag_bg, (3, 54, 49, 21), border_radius=4)
    cost_txt = font_bold.render(str(cost), True, tag_fg)
    surf.blit(cost_txt, (27 - cost_txt.get_width()//2, 56))
    return surf

def create_shovel_card():
    surf = pygame.Surface((55, 79), pygame.SRCALPHA)
    pygame.draw.rect(surf, (139, 69, 19), (0, 0, 55, 79), border_radius=6)
    pygame.draw.rect(surf, (205, 133, 63), (3, 3, 49, 73), border_radius=4)
    pygame.draw.rect(surf, (160, 160, 160), (20, 12, 15, 28), border_radius=3)
    pygame.draw.polygon(surf, (200, 200, 200), [(15, 40), (40, 40), (35, 62), (20, 62)])
    pygame.draw.rect(surf, (100, 50, 10), (25, 10, 5, 30))
    return surf

def create_hammer_icon():
    surf = pygame.Surface((45, 45), pygame.SRCALPHA)
    pygame.draw.rect(surf, (180, 180, 190), (10, 5, 25, 16), border_radius=3)
    pygame.draw.rect(surf, (220, 220, 230), (12, 7, 21, 12), border_radius=2)
    pygame.draw.rect(surf, (139, 69, 19), (20, 21, 6, 20), border_radius=2)
    return surf

def create_procedural_lawnmower():
    surf = pygame.Surface((60, 45), pygame.SRCALPHA)
    pygame.draw.circle(surf, (30, 30, 30), (12, 36), 8)
    pygame.draw.circle(surf, (30, 30, 30), (48, 36), 8)
    pygame.draw.rect(surf, (200, 30, 30), (4, 12, 52, 22), border_radius=4)
    pygame.draw.rect(surf, (120, 20, 20), (8, 6, 20, 10), border_radius=2)
    pygame.draw.line(surf, (180, 180, 180), (10, 8), (2, 2), 3)
    return surf

lawnmower_img = create_procedural_lawnmower()
shovel_card_img = create_shovel_card()
hammer_img = create_hammer_icon()

raw_plant_imgs = [sunflower_img, pea_img, gatling_img, wallnut_img1, snowpea_img, repeater_img, cherry_img, chomper_img, potatomine_img]
costs = [50, 100, 225, 50, 175, 200, 150, 150, 25]
names = ["Sun", "Pea", "Gatling", "Nut", "Snow", "Repeat", "Cherry", "Chomp", "Potato"]

classic_cards = [create_procedural_card(names[i], costs[i], raw_plant_imgs[i], "CLASSIC") for i in range(9)]
dimension_cards = [create_procedural_card(names[i], costs[i], raw_plant_imgs[i], "DIMENSION") for i in range(9)]
nano_cards = [create_procedural_card(names[i], costs[i], raw_plant_imgs[i], "NANO") for i in range(9)]

LEVEL_CONFIG = {
    1: {"start_sun": 250, "wave_time": 25000, "wave_count": 3, "is_night": False, "is_dimension": False, "is_nano": False},
    2: {"start_sun": 400, "wave_time": 32000, "wave_count": 4, "is_night": True,  "is_dimension": False, "is_nano": False},
    3: {"start_sun": 550, "wave_time": 38000, "wave_count": 4, "is_night": False, "is_dimension": False, "is_nano": False},
    4: {"start_sun": 700, "wave_time": 42000, "wave_count": 5, "is_night": True,  "is_dimension": False, "is_nano": False},
    5: {"start_sun": 900, "wave_time": 45000, "wave_count": 7, "is_night": False, "is_dimension": False, "is_nano": False},
    6: {"start_sun": 1200,"wave_time": 45000, "wave_count": 6, "is_night": False, "is_dimension": True,  "is_nano": False},
    7: {"start_sun": 1400,"wave_time": 48000, "wave_count": 8, "is_night": True,  "is_dimension": True,  "is_nano": False},
    8: {"start_sun": 1600,"wave_time": 50000, "wave_count": 9, "is_night": False, "is_dimension": True,  "is_nano": False},
    9: {"start_sun": 1800,"wave_time": 55000, "wave_count": 12,"is_night": False, "is_dimension": False, "is_nano": False},
    10:{"start_sun": 2200,"wave_time": 60000, "wave_count": 15,"is_night": True,  "is_dimension": True,  "is_nano": False},
    11:{"start_sun": 2500,"wave_time": 60000, "wave_count": 16,"is_night": False, "is_dimension": True,  "is_nano": False},
    12:{"start_sun": 3000,"wave_time": 70000, "wave_count": 22,"is_night": True,  "is_dimension": True,  "is_nano": False},
    13:{"start_sun": 500, "wave_time": 45000, "wave_count": 14, "is_night": False, "is_dimension": False, "is_nano": False},
    14:{"start_sun": 500, "wave_time": 45000, "wave_count": 14, "is_night": True,  "is_dimension": False, "is_nano": False},
    15:{"start_sun": 600, "wave_time": 50000, "wave_count": 16, "is_night": False, "is_dimension": True,  "is_nano": False},
    16:{"start_sun": 600, "wave_time": 50000, "wave_count": 16, "is_night": True,  "is_dimension": True,  "is_nano": False},
    17:{"start_sun": 9999,"wave_time": 45000, "wave_count": 16, "is_night": False, "is_dimension": False, "is_nano": False},
    18:{"start_sun": 6000,"wave_time": 65000, "wave_count": 35, "is_night": False, "is_dimension": True,  "is_nano": False},
    19:{"start_sun": 0,   "wave_time": 40000, "wave_count": 20, "is_night": True,  "is_dimension": False, "is_nano": False},
    20:{"start_sun": 1000,"wave_time": 40000, "wave_count": 12, "is_night": False, "is_dimension": False, "is_nano": True}
}

def draw_dimension_rift_bg(surface, now):
    surface.fill((20, 10, 30))
    grid_size = 40
    offset = (now // 25) % grid_size
    for x in range(0, w + grid_size, grid_size):
        pygame.draw.line(surface, (120, 40, 160), (x, 0), (x, h), 1)
    for y in range(0, h + grid_size, grid_size):
        pygame.draw.line(surface, (120, 40, 160), (0, y + offset), (w, y + offset), 1)

def draw_nano_cyber_bg(surface, now):
    surface.fill((10, 15, 30))
    grid_size = 40
    offset = (now // 20) % grid_size
    for x in range(0, w + grid_size, grid_size):
        pygame.draw.line(surface, (0, 80, 120), (x, 0), (x, h), 1)
    for y in range(0, h + grid_size, grid_size):
        pygame.draw.line(surface, (0, 80, 120), (0, y + offset), (w, y + offset), 1)

# ================= 🤖 子彈與實體角色類別 🤖 =================
class Bullet(pygame.sprite.Sprite):
    def __init__(self, x, y, is_ice=False, is_laser=False, is_golden=False):
        super().__init__()
        self.is_ice = is_ice; self.is_laser = is_laser; self.is_golden = is_golden
        self.image = pygame.Surface((22, 16), pygame.SRCALPHA)
        if self.is_golden:
            pygame.draw.ellipse(self.image, (255, 215, 0), (0, 1, 22, 14))
            pygame.draw.ellipse(self.image, (255, 255, 200), (4, 3, 14, 8))
        elif self.is_laser:
            pygame.draw.rect(self.image, (0, 255, 255), (0, 2, 20, 10), border_radius=4)
            pygame.draw.rect(self.image, (255, 255, 255), (4, 4, 12, 6), border_radius=2)
        elif self.is_ice:
            pygame.draw.circle(self.image, (0, 191, 255), (10, 8), 7)
        else:
            pygame.draw.circle(self.image, (154, 205, 50), (10, 8), 7)
        self.rect = self.image.get_rect(); self.rect.topleft = (x, y)
        
    def update(self):
        self.rect.x += 10 if (self.is_laser or self.is_golden) else 6
        if self.rect.right > w: self.kill()

class NanoGatlingPea(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.base_image = gatling_img
        self.rect = self.base_image.get_rect(topleft=(x, y))
        self.last_shoot_time = pygame.time.get_ticks()
        self.health = 10; self.recoil = 0

    def update(self):
        now = pygame.time.get_ticks()
        old_center = self.rect.center
        surf = pygame.Surface((90, 95), pygame.SRCALPHA)
        sway_y = math.sin(now / 180) * 2.5
        
        if is_pea_awakened or current_level in [13, 14, 15, 16]:
            pulse_g = int(160 + math.sin(now / 90) * 80)
            pygame.draw.circle(surf, (255, 215, 0, pulse_g), (45, 47 + sway_y), 42, width=5)
            lx1, ly1 = random.randint(15, 75), random.randint(15, 75)
            pygame.draw.line(surf, (255, 255, 180), (45, 47), (lx1, ly1), 2)

        pulse = int(120 + math.sin(now / 120) * 80)
        pygame.draw.circle(surf, (0, 220, 255, pulse), (45, 47 + sway_y), 36, width=4)
        surf.blit(self.base_image, (15 - self.recoil, 15 + sway_y))

        if self.recoil > 0: self.recoil -= 1

        self.image = surf
        self.rect = self.image.get_rect(center=old_center)
        if now - self.last_shoot_time > 1100: self.shoot(); self.last_shoot_time = now

    def shoot(self):
        if shoot_sound: shoot_sound.play()
        self.recoil = 4
        for offset_y in [-12, -4, 4, 12]:
            b = Bullet(self.rect.right - 10, self.rect.top + 25 + offset_y, is_laser=True, is_golden=(is_pea_awakened or current_level in [13, 14, 15, 16]))
            all_sprites.add(b); bullets.add(b)

class BowlingNut(pygame.sprite.Sprite):
    def __init__(self, x, y, is_red=False):
        super().__init__()
        self.is_red = is_red; self.image = wallnut_img1.copy()
        if self.is_red: self.image.fill((255, 50, 50), special_flags=pygame.BLEND_RGB_MULT)
        self.rect = self.image.get_rect(center=(x, y)); self.speed_x, self.speed_y = 7, 0

    def update(self):
        self.rect.x += self.speed_x; self.rect.y += self.speed_y
        if self.rect.top < 100 or self.rect.bottom > 590: self.speed_y = -self.speed_y
        if self.rect.left > w: self.kill()

class Sun(pygame.sprite.Sprite):
    def __init__(self, x, y, is_sky_drop=False):
        super().__init__()
        self.image = pygame.Surface((44, 44), pygame.SRCALPHA)
        for angle in range(0, 360, 45):
            rad = math.radians(angle)
            rx = 22 + math.cos(rad) * 19; ry = 22 + math.sin(rad) * 19
            pygame.draw.line(self.image, (255, 200, 0, 200), (22, 22), (rx, ry), 3)
        pygame.draw.circle(self.image, (255, 230, 0), (22, 22), 15)
        pygame.draw.circle(self.image, (255, 255, 200), (22, 22), 9)
        
        self.rect = self.image.get_rect(center=(x, y))
        self.spawn_time = pygame.time.get_ticks()
        self.target_y = random.randint(200, 500) if is_sky_drop else y + random.randint(10, 30)
        self.speed = 1.5 if is_sky_drop else 2

    def update(self):
        if self.rect.y < self.target_y: self.rect.y += self.speed
        if pygame.time.get_ticks() - self.spawn_time > 8000: self.kill()

class Sunflower(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.base_image = sunflower_img
        self.image = self.base_image.copy()
        self.rect = self.image.get_rect(topleft=(x, y))
        self.last_sun_time = pygame.time.get_ticks(); self.health = 3

    def update(self):
        now = pygame.time.get_ticks()
        old_center = self.rect.center
        sway_y = math.sin(now / 200) * 2.5
        
        surf = pygame.Surface((90, 95), pygame.SRCALPHA)
        
        if "NEON_SUN" in active_skins:
            pulse_p = int(160 + math.sin(now / 100) * 90)
            pygame.draw.circle(surf, (255, 0, 255, pulse_p), (45, 47 + sway_y), 38, width=5)
            pygame.draw.circle(surf, (0, 255, 255, pulse_p//2), (45, 47 + sway_y), 43, width=3)

        if is_sun_awakened or current_level in [13, 14, 15, 16]:
            pulse = int(170 + math.sin(now / 90) * 85)
            pygame.draw.circle(surf, (255, 215, 0, pulse), (45, 47 + sway_y), 44, width=5)
            lx, ly = random.randint(10, 80), random.randint(10, 80)
            pygame.draw.line(surf, (255, 255, 200), (45, 47), (lx, ly), 2)

        surf.blit(self.base_image, (15, 15 + sway_y))
        self.image = surf
        self.rect = self.image.get_rect(center=old_center)

        if now - self.last_sun_time > 4500:
            self.last_sun_time = now
            if is_sun_awakened or current_level in [13, 14, 15, 16] or "NEON_SUN" in active_skins:
                s1, s2 = Sun(self.rect.centerx - 18, self.rect.top - 20), Sun(self.rect.centerx + 18, self.rect.top - 20)
                all_sprites.add(s1, s2); suns.add(s1, s2)
            else:
                sun = Sun(self.rect.centerx, self.rect.top - 20); all_sprites.add(sun); suns.add(sun)

class Pea(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.base_image = pea_img
        self.image = self.base_image.copy()
        self.rect = self.image.get_rect(topleft=(x, y))
        self.last_shoot_time = pygame.time.get_ticks(); self.health = 3; self.recoil = 0
        
    def update(self):
        now = pygame.time.get_ticks()
        old_center = self.rect.center
        sway_y = math.sin(now / 150) * 2.5
        
        surf = pygame.Surface((90, 95), pygame.SRCALPHA)
        
        if "CYBER_PEA" in active_skins:
            pulse_b = int(160 + math.sin(now / 100) * 90)
            pygame.draw.circle(surf, (0, 220, 255, pulse_b), (45, 47 + sway_y), 38, width=4)

        if is_pea_awakened or current_level in [13, 14, 15, 16]:
            pulse = int(170 + math.sin(now / 80) * 80)
            pygame.draw.circle(surf, (255, 215, 0, pulse), (45, 47 + sway_y), 43, width=5)
            lx, ly = random.randint(10, 80), random.randint(10, 80)
            pygame.draw.line(surf, (255, 255, 180), (45, 47), (lx, ly), 2)

        surf.blit(self.base_image, (15 - self.recoil, 15 + sway_y))

        if "CYBER_PEA" in active_skins:
            pygame.draw.rect(surf, (0, 255, 255), (15 + 38 - self.recoil, 15 + 18 + sway_y, 22, 9), border_radius=4)
            pygame.draw.rect(surf, (255, 255, 255), (15 + 40 - self.recoil, 15 + 20 + sway_y, 18, 4), border_radius=2)

        if self.recoil > 0: self.recoil -= 1

        self.image = surf
        self.rect = self.image.get_rect(center=old_center)

        if now - self.last_shoot_time > 1800: self.shoot(); self.last_shoot_time = now
            
    def shoot(self):
        if shoot_sound: shoot_sound.play()
        self.recoil = 5
        is_awakened = is_pea_awakened or current_level in [13, 14, 15, 16]
        has_skin = "CYBER_PEA" in active_skins
        
        if is_awakened:
            b1 = Bullet(self.rect.right - 30, self.rect.top, is_golden=True)
            b2 = Bullet(self.rect.right - 10, self.rect.top, is_golden=True)
            all_sprites.add(b1, b2); bullets.add(b1, b2)
        else:
            b = Bullet(self.rect.right - 30, self.rect.top, is_laser=has_skin)
            all_sprites.add(b); bullets.add(b)

class SnowPea(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.image = snowpea_img; self.rect = self.image.get_rect(); self.rect.topleft = (x, y)
        self.last_shoot_time = pygame.time.get_ticks(); self.health = 3
        
    def update(self):
        now = pygame.time.get_ticks()
        if now - self.last_shoot_time > 1800:
            if shoot_sound: shoot_sound.play()
            b = Bullet(self.rect.right - 30, self.rect.top, is_ice=True)
            all_sprites.add(b); bullets.add(b); self.last_shoot_time = now

class WallNut(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.base_image = wallnut_img1
        self.image = self.base_image.copy()
        self.rect = self.image.get_rect(topleft=(x, y))
        self.health = 60 if (is_nut_awakened or "QUANTUM_NUT" in active_skins) else 25  

    def update(self):
        now = pygame.time.get_ticks()
        has_skin = "QUANTUM_NUT" in active_skins
        is_awakened = is_nut_awakened or current_level in [13, 14, 15, 16]
        
        old_center = self.rect.center
        surf = pygame.Surface((90, 95), pygame.SRCALPHA)
        sway_y = math.sin(now / 300) * 1.5
        
        if has_skin:
            pulse_q = int(150 + math.sin(now / 110) * 100)
            pygame.draw.ellipse(surf, (0, 240, 255, pulse_q), (4, 4, 82, 87), width=5)
            pygame.draw.ellipse(surf, (0, 180, 255, pulse_q//3), (8, 8, 74, 79))

        if is_awakened:
            pulse = int(170 + math.sin(now / 100) * 85)
            pygame.draw.ellipse(surf, (255, 215, 0, pulse), (0, 0, 90, 95), width=4)

        surf.blit(self.base_image, (15, 12 + sway_y))
        self.image = surf
        self.rect = self.image.get_rect(center=old_center)

class Repeater(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.image = repeater_img; self.rect = self.image.get_rect(); self.rect.topleft = (x, y)
        self.last_shoot_time = pygame.time.get_ticks(); self.health = 4
        
    def update(self):
        if pygame.time.get_ticks() - self.last_shoot_time > 1800:
            if shoot_sound: shoot_sound.play()
            b1, b2 = Bullet(self.rect.right - 35, self.rect.top), Bullet(self.rect.right - 10, self.rect.top)
            all_sprites.add(b1, b2); bullets.add(b1, b2); self.last_shoot_time = pygame.time.get_ticks()

class Chomper(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.image = chomper_img; self.rect = self.image.get_rect(); self.rect.topleft = (x, y); self.health = 5
        self.is_digesting = False; self.digest_timer = 0

    def update(self):
        now = pygame.time.get_ticks()
        if self.is_digesting:
            if now - self.digest_timer > 10000: self.is_digesting = False
        else:
            for z in zombies:
                if abs(z.rect.centery - (self.rect.top + 35)) < 30 and 0 <= z.rect.left - self.rect.right <= 65:
                    z.kill(); self.is_digesting = True; self.digest_timer = now
                    if boom_sound: boom_sound.play()
                    all_sprites.add(ExplosionEffect(self.rect.centerx + 30, self.rect.centery, max_radius=60, color=(200, 50, 255)))
                    all_sprites.add(FloatingText(self.rect.centerx, self.rect.top, "Gulp!", (255, 20, 147)))
                    check_kill_victory()
                    break

class PotatoMine(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.image = potatomine_img; self.rect = self.image.get_rect(); self.rect.topleft = (x, y)
        self.health = 2; self.spawn_time = pygame.time.get_ticks(); self.is_armed = False

    def update(self):
        if not self.is_armed and pygame.time.get_ticks() - self.spawn_time > 6000: self.is_armed = True
        hit_zombies = pygame.sprite.spritecollide(self, zombies, False)
        if self.is_armed and hit_zombies:
            if boom_sound: boom_sound.play()
            all_sprites.add(ExplosionEffect(self.rect.centerx, self.rect.centery, max_radius=80, color=(255, 120, 0)))
            for z in hit_zombies: z.health = 0; z.kill()
            self.kill()
            check_kill_victory()

class CherryBomb(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.image = cherry_img; self.rect = self.image.get_rect(); self.rect.topleft = (x, y)
        self.spawn_time = pygame.time.get_ticks(); self.health = 999; self.exploded = False

    def update(self):
        if pygame.time.get_ticks() - self.spawn_time > 1000 and not self.exploded:
            self.exploded = True
            if boom_sound: boom_sound.play()
            all_sprites.add(ExplosionEffect(self.rect.centerx, self.rect.centery, max_radius=130, color=(255, 40, 0)))
            exp_rect = pygame.Rect(self.rect.centerx - 130, self.rect.centery - 130, 260, 260)
            for z in list(zombies):
                if exp_rect.colliderect(z.rect): z.kill()
            self.kill()
            check_kill_victory()

# ================= 🧟 殭屍類別 🧟 =================
class Zombie(pygame.sprite.Sprite):
    def __init__(self, y):
        super().__init__()
        self.base_image = zombie_img
        self.image = self.base_image.copy()
        self.rect = self.image.get_rect()
        self.rect.midright = (w, y)
        self.last_eat_time = pygame.time.get_ticks(); self.health = 3; self.is_eating = False

    def update(self):
        now = pygame.time.get_ticks()
        eating_target = None
        for p in plants:
            if abs(p.rect.centery - self.rect.centery) < 40 and self.rect.colliderect(p.rect):
                if self.rect.right > p.rect.left + 10:
                    eating_target = p; break

        if eating_target:
            self.is_eating = True
            self.image = self.base_image
            if now - self.last_eat_time > 800:
                self.last_eat_time = now
                eating_target.health -= 1
                if eat_sound: eat_sound.play()
                if eating_target.health <= 0:
                    eating_target.kill(); self.is_eating = False
        else:
            self.is_eating = False
            self.rect.x -= 0.8
            wobble = math.sin(now / 150) * 3
            self.image = pygame.transform.rotate(self.base_image, wobble)

        global game_state
        if self.rect.left <= 0 and game_state == "PLAYING": game_state = "GAME_OVER"

class LawnMower(pygame.sprite.Sprite):
    def __init__(self, y):
        super().__init__()
        self.image = lawnmower_img; self.rect = self.image.get_rect(); self.rect.x = 20; self.rect.centery = y + 35
        self.activated = False

    def update(self):
        if self.activated:
            self.rect.x += 8
            if self.rect.left > w: self.kill()
            for z in pygame.sprite.spritecollide(self, zombies, False): z.kill(); check_kill_victory()
        elif pygame.sprite.spritecollide(self, zombies, False): self.activated = True

class FloatingText(pygame.sprite.Sprite):
    def __init__(self, x, y, text, color=(255, 0, 0)):
        super().__init__()
        self.image = font.render(text, True, color); self.rect = self.image.get_rect(center=(x, y))
        self.alpha = 255

    def update(self):
        self.rect.y -= 1; self.alpha -= 8
        if self.alpha <= 0: self.kill()

# ================= Global Variables =================
clock = pygame.time.Clock()
all_sprites, zombies, plants, bullets, suns, mowers, bowling_nuts = pygame.sprite.Group(), pygame.sprite.Group(), pygame.sprite.Group(), pygame.sprite.Group(), pygame.sprite.Group(), pygame.sprite.Group(), pygame.sprite.Group()

game_state = "START"  
current_user = ""; current_password_hash = ""; is_admin_mode = False
current_level = highest_unlocked_level = 1     
coin_num = sun_upgrade_lvl = 0
sun_num = 250
play_start_time = last_zombie_time = last_sky_sun_time = 0
zombies_spawned_count = 0
zombies_killed_in_level = 0
drag = shovel_drag = False
select_plant = None; plant_pos = (0, 0)
story_page = 0; is_sandbox_active = False

gacha_start_time = 0
gacha_prize_info = {}

pollen_particles = [{"x": random.randint(50, 850), "y": random.randint(50, 550), "speed": random.uniform(0.5, 2.0), "size": random.randint(3, 7), "phase": random.uniform(0, 5)} for _ in range(35)]

level_buttons = [(i, pygame.Rect(40 + (0 if i <= 6 else 1) * 200, 110 + ((i - 1) % 6) * 55, 180, 42)) for i in range(1, 13)]
trial_buttons = [(13, pygame.Rect(40, 475, 180, 42)), (14, pygame.Rect(240, 475, 180, 42)), (15, pygame.Rect(40, 525, 180, 42)), (16, pygame.Rect(240, 525, 180, 42))]
arcade_buttons = [(17, pygame.Rect(540, 370, 310, 42)), (18, pygame.Rect(540, 425, 310, 42)), (19, pygame.Rect(540, 480, 310, 42))]
shop_sun_rect = pygame.Rect(540, 175, 310, 50)
shop_gacha_rect = pygame.Rect(540, 235, 310, 50)

btn_tasks_rect = pygame.Rect(40, 550, 180, 40)
btn_tower_rect = pygame.Rect(240, 550, 180, 40)
btn_skins_rect = pygame.Rect(440, 550, 180, 40)

def reset_game():
    global sun_num, play_start_time, drag, shovel_drag, last_zombie_time, last_sky_sun_time, is_sandbox_active
    global zombies_spawned_count, zombies_killed_in_level
    all_sprites.empty(); zombies.empty(); plants.empty(); bullets.empty(); suns.empty(); mowers.empty(); bowling_nuts.empty()
    sun_num = LEVEL_CONFIG[current_level]["start_sun"] + (sun_upgrade_lvl * 100)
    zombies_spawned_count = 0
    zombies_killed_in_level = 0
    for row_y in [110, 210, 310, 410, 510]:
        m = LawnMower(row_y); all_sprites.add(m); mowers.add(m)
    drag = shovel_drag = False
    is_sandbox_active = False
    play_start_time = last_zombie_time = last_sky_sun_time = pygame.time.get_ticks()

def trigger_level_victory():
    global game_state, tower_floor, coin_num, nano_energy, highest_unlocked_level
    game_state = "VICTORY"
    
    # 奈米塔 (Level 20) 專屬獲勝獎勵：塔層數 +1
    if current_level == 20:
        tower_floor += 1
        coin_num += 300
        nano_energy += 200
    else:
        coin_num += 150
        if current_level == highest_unlocked_level and highest_unlocked_level < 12:
            highest_unlocked_level += 1
            
    save_current_user_data()

def check_kill_victory():
    global zombies_killed_in_level, game_state
    zombies_killed_in_level += 1
    task_data["zombies_killed"] += 1
    max_waves = LEVEL_CONFIG[current_level]["wave_count"]
    if zombies_spawned_count >= max_waves and len(zombies) == 0 and game_state == "PLAYING":
        trigger_level_victory()

def start_nano_gacha(now):
    global coin_num, game_state, gacha_start_time, gacha_prize_info
    if coin_num < 100: return False
    coin_num -= 100
    if coin_sound: coin_sound.play()
    gacha_start_time = now
    prizes = [
        {"id": "CYBER_PEA", "name": "賽博豌豆造型!", "desc": "解鎖藍色發光雷射子彈與護目鏡", "color": (0, 220, 255)},
        {"id": "NEON_SUN", "name": "霓虹太陽花造型!", "desc": "解鎖粉紅霓虹旋轉光芒護罩", "color": (255, 0, 255)},
        {"id": "QUANTUM_NUT", "name": "量子堅果造型!", "desc": "解鎖全息藍光防禦能量場", "color": (0, 255, 200)},
        {"id": "GOLD", "name": "大獎 500 金幣!", "desc": "獲得 +$500 金幣錢包增幅", "color": (255, 223, 0)}
    ]
    gacha_prize_info = random.choice(prizes)
    game_state = "GACHA"
    return True

def apply_gacha_reward():
    global is_pea_awakened, is_sun_awakened, coin_num, nano_energy, active_skins
    p_id = gacha_prize_info.get("id", "")
    if p_id in ["CYBER_PEA", "NEON_SUN", "QUANTUM_NUT"]: active_skins.add(p_id); nano_energy += 300
    elif p_id == "GOLD": coin_num += 500
    save_current_user_data()

# ================= 🌐 MAIN ASYNC LOOP 🌐 =================
async def main():
    global game_state, current_user, current_password_hash, is_admin_mode, highest_unlocked_level
    global coin_num, sun_upgrade_lvl, is_pea_awakened, is_sun_awakened, is_nut_awakened, is_snow_awakened
    global typed_user, typed_pass, typing_focus, login_error_msg, current_level, sun_num
    global play_start_time, last_zombie_time, last_sky_sun_time, zombies_spawned_count
    global drag, shovel_drag, select_plant, plant_pos, story_page, is_sandbox_active
    global nano_energy, tower_floor, active_skins, equipped_title, unlocked_titles, task_data

    while True:
        now = pygame.time.get_ticks()
        shake_x = shake_y = 0

        for event in pygame.event.get():
            if event.type == pygame.QUIT: pygame.quit(); sys.exit()
            
            if event.type == pygame.KEYDOWN:
                if game_state == "LOGIN":
                    if event.key == pygame.K_RETURN:
                        if typing_focus == "USER" and len(typed_user.strip()) > 0: typing_focus = "PASS"
                        else:
                            u, p = typed_user.strip(), typed_pass.strip()
                            if len(u) == 0: login_error_msg = "帳號不能為空！"
                            elif u in user_database:
                                if user_database[u]["password"] == p:
                                    current_user, current_password_hash = u, p
                                    highest_unlocked_level = user_database[u]["highest_unlocked_level"]
                                    coin_num = user_database[u]["coin_num"]
                                    sun_upgrade_lvl = user_database[u]["sun_upgrade_lvl"]
                                    is_pea_awakened = user_database[u].get("is_pea_awakened", True)
                                    is_sun_awakened = user_database[u].get("is_sun_awakened", True)
                                    is_nut_awakened = user_database[u].get("is_nut_awakened", True)
                                    is_snow_awakened = user_database[u].get("is_snow_awakened", True)
                                    nano_energy = user_database[u].get("nano_energy", 0)
                                    tower_floor = user_database[u].get("tower_floor", 1)
                                    active_skins = set(user_database[u].get("active_skins", ["CYBER_PEA", "NEON_SUN", "QUANTUM_NUT"]))
                                    equipped_title = user_database[u].get("equipped_title", "菜鳥園丁")
                                    unlocked_titles = user_database[u].get("unlocked_titles", ["菜鳥園丁"])
                                    is_admin_mode = user_database[u]["is_admin"]
                                    game_state = "MENU"
                                else: login_error_msg = "密碼錯誤！請重試。"
                            else:
                                current_user, current_password_hash = u, p
                                highest_unlocked_level = 1; coin_num = sun_upgrade_lvl = nano_energy = 0
                                tower_floor = 1; active_skins = {"CYBER_PEA", "NEON_SUN", "QUANTUM_NUT"}; equipped_title = "菜鳥園丁"; unlocked_titles = ["菜鳥園丁"]
                                is_pea_awakened = is_sun_awakened = is_nut_awakened = is_snow_awakened = True
                                is_admin_mode = False
                                save_current_user_data(); game_state = "MENU"
                    elif event.key == pygame.K_BACKSPACE:
                        if typing_focus == "USER": typed_user = typed_user[:-1]
                        else: typed_pass = typed_pass[:-1]
                    elif event.key == pygame.K_TAB: typing_focus = "PASS" if typing_focus == "USER" else "USER"
                    else:
                        if len(event.unicode) > 0 and (event.unicode.isalnum() or event.unicode in "._-*@"):
                            if typing_focus == "USER" and len(typed_user) < 12: typed_user += event.unicode
                            elif typing_focus == "PASS" and len(typed_pass) < 14: typed_pass += event.unicode
                    continue

                if game_state in ["TASKS", "SKINS"] and event.key in [pygame.K_RETURN, pygame.K_ESCAPE]: game_state = "MENU"

                if event.key == pygame.K_RETURN:
                    if game_state == "START": game_state = "STORY"; story_page = 0 
                    elif game_state == "STORY":
                        story_page += 1
                        if story_page > 2: game_state = "LOGIN"; typed_user = ""; typed_pass = ""; typing_focus = "USER"
                    elif game_state == "GACHA":
                        if now - gacha_start_time > 2000: apply_gacha_reward(); game_state = "MENU"
                    elif game_state in ["GAME_OVER", "VICTORY"]: game_state = "MENU"

            elif event.type == pygame.MOUSEBUTTONDOWN:
                x, y = event.pos
                if game_state in ["GAME_OVER", "VICTORY"]: game_state = "MENU"; continue
                if game_state == "TASKS": game_state = "MENU"; continue
                
                if game_state == "STORY":
                    story_page += 1
                    if story_page > 2: game_state = "LOGIN"; typed_user = ""; typed_pass = ""; typing_focus = "USER"
                    continue

                if game_state == "SKINS":
                    skins_ids = ["CYBER_PEA", "NEON_SUN", "QUANTUM_NUT"]
                    clicked_anything = False
                    
                    for idx, s_id in enumerate(skins_ids):
                        if pygame.Rect(40, 65 + idx * 70, 820, 62).collidepoint((x, y)):
                            if s_id in active_skins: active_skins.remove(s_id)
                            else: active_skins.add(s_id)
                            save_current_user_data(); clicked_anything = True; break
                            
                    awk_buttons = [
                        ("PEA", pygame.Rect(55, 310, 250, 40)),
                        ("SUN", pygame.Rect(325, 310, 250, 40)),
                        ("NUT", pygame.Rect(595, 310, 250, 40))
                    ]
                    for awk_type, a_rect in awk_buttons:
                        if a_rect.collidepoint((x, y)):
                            if awk_type == "PEA": is_pea_awakened = not is_pea_awakened
                            elif awk_type == "SUN": is_sun_awakened = not is_sun_awakened
                            elif awk_type == "NUT": is_nut_awakened = not is_nut_awakened
                            save_current_user_data(); clicked_anything = True; break

                    for idx, t_info in enumerate(ALL_TITLES):
                        t_rect = pygame.Rect(55 + (idx % 2) * 390, 425 + (idx // 2) * 45, 370, 38)
                        if t_rect.collidepoint((x, y)) and (t_info["id"] in unlocked_titles or is_admin_mode):
                            equipped_title = t_info["id"]; save_current_user_data(); clicked_anything = True; break
                    
                    if not clicked_anything: game_state = "MENU"
                    continue

                if game_state == "LOGIN":
                    if LOGIN_USER_RECT.collidepoint((x, y)): typing_focus = "USER"
                    elif LOGIN_PASS_RECT.collidepoint((x, y)): typing_focus = "PASS"
                    continue
                if game_state == "GACHA":
                    if now - gacha_start_time > 2000: apply_gacha_reward(); game_state = "MENU"
                    continue

                if game_state == "MENU":
                    if btn_tasks_rect.collidepoint((x, y)): game_state = "TASKS"; continue
                    if btn_tower_rect.collidepoint((x, y)): current_level = 20; reset_game(); game_state = "PLAYING"; continue
                    if btn_skins_rect.collidepoint((x, y)): game_state = "SKINS"; continue

                    for lvl, rect in level_buttons:
                        if rect.collidepoint((x, y)) and lvl <= highest_unlocked_level: current_level = lvl; reset_game(); game_state = "PLAYING"; break
                    for lvl, rect in trial_buttons:
                        if rect.collidepoint((x, y)): current_level = lvl; reset_game(); game_state = "PLAYING"; break
                    for lvl, rect in arcade_buttons:
                        if rect.collidepoint((x, y)): current_level = lvl; reset_game(); game_state = "PLAYING"; break
                    
                    if shop_sun_rect.collidepoint((x, y)) and coin_num >= 200 and sun_upgrade_lvl < 3:
                        coin_num -= 200; sun_upgrade_lvl += 1; save_current_user_data(); [coin_sound.play() if coin_sound else None]
                    if shop_gacha_rect.collidepoint((x, y)): start_nano_gacha(now)

                elif game_state == "PLAYING":
                    if current_level == 19:
                        for z in list(zombies):
                            if z.rect.collidepoint((x, y)):
                                z.health -= 2
                                if boom_sound: boom_sound.play()
                                all_sprites.add(ExplosionEffect(x, y, max_radius=40, color=(255, 215, 0)))
                                all_sprites.add(FloatingText(x, y, "WHACK! -2", (255, 215, 0)))
                                if z.health <= 0: z.kill(); check_kill_victory()
                        continue

                    sun_clicked = False
                    for s in suns:
                        if s.rect.collidepoint((x, y)): s.kill(); sun_num += 50; sun_clicked = True; break
                    if sun_clicked: continue

                    if SHOVEL_RECT.collidepoint((x, y)):
                        shovel_drag = not shovel_drag
                        drag = False
                        continue

                    if shovel_drag:
                        cell = get_grid_cell(x, y)
                        if cell:
                            col, row = cell
                            target_x, target_y = get_cell_pos(col, row)
                            for p in list(plants):
                                if p.rect.topleft == (target_x, target_y):
                                    p.kill()
                                    all_sprites.add(FloatingText(target_x + 30, target_y, "CLEARED!", (255, 100, 100)))
                                    break
                        shovel_drag = False
                        continue

                    if drag:
                        cell = get_grid_cell(x, y)
                        if cell:
                            col, row = cell
                            target_x, target_y = get_cell_pos(col, row)
                            occupied = any(p.rect.topleft == (target_x, target_y) for p in plants)
                            
                            if current_level == 17 and select_plant == "wallnut":
                                if x < 180:
                                    b_nut = BowlingNut(target_x + 30, target_y + 35, is_red=(random.random() < 0.15))
                                    all_sprites.add(b_nut); bowling_nuts.add(b_nut)
                                drag = False; continue

                            if not occupied:
                                new_plant = None
                                if select_plant == "sunflower" and sun_num >= 50: sun_num -= 50; new_plant = Sunflower(target_x, target_y)
                                elif select_plant == "pea" and sun_num >= 100: sun_num -= 100; new_plant = Pea(target_x, target_y)
                                elif select_plant == "gatling" and sun_num >= 225: sun_num -= 225; new_plant = NanoGatlingPea(target_x, target_y)
                                elif select_plant == "wallnut" and sun_num >= 50: sun_num -= 50; new_plant = WallNut(target_x, target_y)
                                elif select_plant == "snowpea" and sun_num >= 175: sun_num -= 175; new_plant = SnowPea(target_x, target_y)
                                elif select_plant == "repeater" and sun_num >= 200: sun_num -= 200; new_plant = Repeater(target_x, target_y)
                                elif select_plant == "cherry" and sun_num >= 150: sun_num -= 150; new_plant = CherryBomb(target_x, target_y)
                                elif select_plant == "chomper" and sun_num >= 150: sun_num -= 150; new_plant = Chomper(target_x, target_y)
                                elif select_plant == "potatomine" and sun_num >= 25: sun_num -= 25; new_plant = PotatoMine(target_x, target_y)
                                
                                if new_plant: all_sprites.add(new_plant); plants.add(new_plant)
                        drag = False
                    else:
                        plant_types = ["sunflower", "pea", "gatling", "wallnut", "snowpea", "repeater", "cherry", "chomper", "potatomine"]
                        for idx, p_type in enumerate(plant_types):
                            card_x = 105 + idx * 60
                            if card_x + 55 >= x >= card_x and 87 >= y >= 8:
                                drag, select_plant, plant_pos = True, p_type, (x, y)
                                shovel_drag = False

            elif event.type == pygame.MOUSEMOTION:
                if drag or shovel_drag: plant_pos = event.pos

        # ================= System Core Logic =================
        if game_state == "PLAYING":
            if now - last_sky_sun_time > 7000:
                last_sky_sun_time = now; sky_sun = Sun(random.randint(150, 750), -50, is_sky_drop=True); all_sprites.add(sky_sun); suns.add(sky_sun)
            
            # 殭屍產生邏輯（到達當前關卡的最大波次後停止產生，準備驗證勝利）
            max_waves = LEVEL_CONFIG[current_level]["wave_count"]
            if zombies_spawned_count < max_waves and now - last_zombie_time > 4500:
                last_zombie_time = now
                y = random.randrange(110, 600, 100)
                z = Zombie(y)
                all_sprites.add(z)
                zombies.add(z)
                zombies_spawned_count += 1

            for bnut in list(bowling_nuts):
                hit_zombies = pygame.sprite.spritecollide(bnut, zombies, False)
                for z in hit_zombies:
                    z.health -= 4; bnut.speed_y = random.choice([-3, 3])
                    all_sprites.add(FloatingText(z.rect.centerx, z.rect.top, "STRIKE! -4", (255, 215, 0)))
                    if bnut.is_red: z.health = 0; bnut.kill(); check_kill_victory()
                    elif z.health <= 0: z.kill(); check_kill_victory()

            hits = pygame.sprite.groupcollide(bullets, zombies, True, False)
            for bullet, z_list in hits.items():
                for z in z_list:
                    z.health -= 2 if getattr(bullet, 'is_laser', False) or getattr(bullet, 'is_golden', False) else 1
                    if z.health <= 0: z.kill(); check_kill_victory()

            all_sprites.update()
            bowling_nuts.update()

        # ================= Interface Rendering Pipeline =================
        is_dim = LEVEL_CONFIG.get(current_level, {}).get("is_dimension", False)
        is_nano_lvl = LEVEL_CONFIG.get(current_level, {}).get("is_nano", False)
        
        if game_state == "PLAYING":
            if is_nano_lvl: draw_nano_cyber_bg(screen, now)
            elif is_dim: draw_dimension_rift_bg(screen, now)
            else: screen.blit(bg_image, (0, 0))
        else: screen.blit(bg_image, (0, 0))

        if game_state == "START":
            title = font_large.render("PLANTS VS ZOMBIES", True, (0, 255, 0))
            prompt = font.render("Press ENTER to Begin Story Prologue", True, (255, 255, 255))
            screen.blit(title, (w//2 - title.get_width()//2, h//2 - 50)); screen.blit(prompt, (w//2 - prompt.get_width()//2, h//2 + 20))

        # 🎬 電影級開場劇情動畫 🎬
        elif game_state == "STORY":
            movie_surface = pygame.Surface((w, h))
            
            if story_page == 0:
                for y_line in range(h):
                    color_ratio = y_line / h; g_val = int(45 + (40 * (1 - color_ratio)))
                    pygame.draw.line(movie_surface, (15, g_val, 20), (0, y_line), (w, y_line))
                for p in pollen_particles:
                    p["y"] -= p["speed"] * 0.4; p["phase"] += 0.04; p_shift = math.sin(p["phase"]) * 1.5
                    if p["y"] < -20: p["y"] = h + 20
                    pygame.draw.circle(movie_surface, (255, 255, 130), (int(p["x"] + p_shift), int(p["y"])), int(p["size"]))
                
                title_text = "第一幕：寧靜的後花園 (ACT I: TRANQUIL GARDEN)"
                lines = [
                    "很久很久以前，你的後花園是一個平靜而充滿戰術智慧的避風港。",
                    "太陽花在溫暖的陽光下悠揚舞蹈，豌豆射手安靜地守護著家園。",
                    "沒有咆哮，也沒有時空裂縫的危機……",
                    "",
                    "【 按 ENTER 鍵 或 點擊螢幕 繼續觀看時空扭曲 】"
                ]
                theme_color = (144, 238, 144)

            elif story_page == 1:
                shake_x = random.randint(-5, 5); shake_y = random.randint(-5, 5)
                for y_line in range(h):
                    color_ratio = y_line / h; r_val = int(20 + (30 * color_ratio))
                    pygame.draw.line(movie_surface, (r_val, 10, 50), (0, y_line), (w, y_line))
                vortex_center = (w//2 + 200, h//2 + 50); radius_grow = (now // 4) % 160
                for r_ring in range(radius_grow, 600, 45):
                    pygame.draw.circle(movie_surface, (155, 50, 255), vortex_center, r_ring, 2)
                
                title_text = "第二幕：時空裂縫爆發 (ACT II: QUANTUM RIFT)"
                lines = [
                    "轟隆！時空突如其來地撕裂成無數個不穩定的碎片區域！",
                    "異次元裂縫橫跨花園，從悖論時空湧出大量的橄欖球殭屍與報紙殭屍。",
                    "你的防線正承受著前所未有的時空風暴……",
                    "",
                    "【 按 ENTER 鍵 或 點擊螢幕 解鎖覺醒試煉 】"
                ]
                theme_color = (238, 130, 238)

            elif story_page == 2:
                for y_line in range(h):
                    color_ratio = y_line / h; r_val = int(55 + (35 * (1 - color_ratio)))
                    pygame.draw.line(movie_surface, (r_val, 15, 15), (0, y_line), (w, y_line))
                
                if (now // 250) % 2 == 0:
                    pygame.draw.rect(movie_surface, (255, 0, 0), (20, 20, w-40, h-40), width=3)
                
                title_text = "第三幕：遠古泰坦試煉 (ACT III: ANCIENT TRIAL)"
                lines = [
                    "警告！巨型泰坦『伽剛特爾』已攜帶巨錘壓境！",
                    "為了對抗毀滅性的力量，植物們必須啟動奈米高能覺醒冥想。",
                    "請即刻引導防禦單位前往『覺醒試煉』與『奈米矩陣』解鎖終極戰力！",
                    "",
                    "【 按 ENTER 鍵 或 點擊螢幕 進入安全防禦登入網關 】"
                ]
                theme_color = (255, 80, 80)

            card_box = pygame.Rect(40, 40, 820, 520)
            draw_glass_card(movie_surface, card_box, theme_color, bg_color=(10, 15, 25, 225), border_radius=12)

            title_surf = font_large.render(title_text, True, theme_color)
            movie_surface.blit(title_surf, (65, 65))
            
            for idx, line in enumerate(lines):
                line_col = (0, 255, 200) if "按 ENTER" in line else (255, 255, 255)
                movie_surface.blit(font.render(line, True, line_col), (65, 150 + idx * 45))

            screen.blit(movie_surface, (shake_x, shake_y))

        elif game_state == "LOGIN":
            screen.fill((20, 20, 35))
            pygame.draw.rect(screen, (0, 255, 0), (w//2 - 180, 160, 360, 260), width=2, border_radius=12)
            screen.blit(font_large.render("SECURITY GATEWAY", True, (0, 255, 0)), (w//2 - 175, 90))
            u_color = (0, 255, 0) if typing_focus == "USER" else (100, 100, 100)
            pygame.draw.rect(screen, u_color, LOGIN_USER_RECT, width=1, border_radius=4)
            screen.blit(font.render(f"Username: {typed_user}", True, (255, 255, 255)), (w//2 - 130, 210))
            p_color = (0, 255, 0) if typing_focus == "PASS" else (100, 100, 100)
            pygame.draw.rect(screen, p_color, LOGIN_PASS_RECT, width=1, border_radius=4)
            screen.blit(font.render(f"Password: {'*' * len(typed_pass)}", True, (255, 255, 255)), (w//2 - 130, 280))
            if login_error_msg: err = font.render(login_error_msg, True, (255, 50, 50)); screen.blit(err, (w//2 - err.get_width()//2, 335))
            screen.blit(font.render("[Click input slots - ENTER to advance]", True, (0, 255, 0)), (w//2 - 150, 380))

        elif game_state == "TASKS":
            draw_nano_cyber_bg(screen, now)
            screen.blit(font_large.render("QUEST & MISSION BOARD", True, (0, 255, 200)), (40, 35))
            d_rect = pygame.Rect(40, 100, 400, 420)
            draw_glass_card(screen, d_rect, (0, 200, 255), (15, 25, 45, 230))
            screen.blit(font_bold.render("📅 DAILY MISSIONS", True, (0, 255, 255)), (60, 120))
            screen.blit(font.render("Exterminate 15 Zombies", True, (255, 255, 255)), (60, 160))
            draw_progress_bar(screen, 60, 190, 260, 22, task_data['zombies_killed'], 15)

            s_rect = pygame.Rect(460, 100, 400, 420)
            draw_glass_card(screen, s_rect, (230, 10, 120), (30, 15, 35, 230))
            screen.blit(font_bold.render("🔥 SEASON OPERATIONS", True, (255, 80, 180)), (480, 120))
            screen.blit(font.render("Conquer Nano Tower Floor 1+", True, (255, 255, 255)), (480, 160))
            draw_progress_bar(screen, 480, 190, 260, 22, tower_floor - 1, 1, bar_color=(255, 0, 120))

        elif game_state == "SKINS":
            draw_nano_cyber_bg(screen, now)
            screen.blit(font_large.render("SKINS & AWAKENING MATRIX", True, (255, 215, 0)), (40, 15))
            
            skins_list = [
                {"id": "CYBER_PEA", "name": "賽博豌豆 (Cyber Peashooter)", "desc": "高科技電光藍色鍍膜 + 全息戰鬥眼罩", "img": pea_img},
                {"id": "NEON_SUN", "name": "霓虹太陽花 (Neon Quantum Sun)", "desc": "炫彩霓虹粉紫鍍膜 + 動態雙層能量光環", "img": sunflower_img},
                {"id": "QUANTUM_NUT", "name": "量子堅果 (Quantum Wall-Nut)", "desc": "量子高能防禦電弧 + 上下金屬高科技護盾", "img": wallnut_img1}
            ]
            for idx, sk in enumerate(skins_list):
                sk_rect = pygame.Rect(40, 65 + idx * 70, 820, 62)
                is_on = sk["id"] in active_skins
                draw_glass_card(screen, sk_rect, (0, 255, 0) if is_on else (100, 100, 100), (15, 25, 45, 230))
                
                p_box = pygame.Rect(sk_rect.x + 12, sk_rect.y + 6, 50, 50)
                pygame.draw.rect(screen, (20, 35, 60), p_box, border_radius=8)
                pygame.draw.rect(screen, (0, 255, 200) if is_on else (80, 80, 80), p_box, width=2, border_radius=8)
                
                p_img = pygame.transform.scale(sk["img"], (38, 42))
                screen.blit(p_img, (sk_rect.x + 18, sk_rect.y + 10))

                screen.blit(font_bold.render(f"{sk['name']} [{ '已啟用 ENABLED' if is_on else '已停用 DISABLED' }]", True, (0, 255, 0) if is_on else (150, 150, 150)), (sk_rect.x + 75, sk_rect.y + 10))
                screen.blit(font.render(sk["desc"], True, (160, 180, 210)), (sk_rect.x + 75, sk_rect.y + 32))

            draw_glass_card(screen, pygame.Rect(40, 275, 820, 90), (255, 215, 0), (35, 25, 15, 230))
            screen.blit(font_bold.render("植物覺醒狀態矩陣 (點擊按鈕切換黃金覺醒力量)", True, (255, 215, 0)), (55, 285))
            
            awk_buttons = [
                ("豌豆覺醒", is_pea_awakened, pygame.Rect(55, 310, 250, 40)),
                ("太陽花覺醒", is_sun_awakened, pygame.Rect(325, 310, 250, 40)),
                ("堅果覺醒", is_nut_awakened, pygame.Rect(595, 310, 250, 40))
            ]
            for name, state_val, b_rect in awk_buttons:
                col = (0, 200, 100) if state_val else (80, 80, 90)
                pygame.draw.rect(screen, col, b_rect, border_radius=6)
                pygame.draw.rect(screen, (255, 255, 255) if state_val else (120, 120, 120), b_rect, width=1, border_radius=6)
                t_txt = font_bold.render(f"{name}: {'[開啟 ON]' if state_val else '[關閉 OFF]'}", True, (255, 255, 255))
                screen.blit(t_txt, (b_rect.centerx - t_txt.get_width()//2, b_rect.centery - t_txt.get_height()//2))

            draw_glass_card(screen, pygame.Rect(40, 380, 820, 195), (0, 200, 255), (20, 15, 35, 230))
            screen.blit(font_bold.render(f"解鎖稱號列表 (目前佩戴: 【{equipped_title}】)", True, (0, 200, 255)), (55, 395))
            
            for idx, t_info in enumerate(ALL_TITLES):
                t_rect = pygame.Rect(55 + (idx % 2) * 390, 425 + (idx // 2) * 45, 370, 38)
                is_unlocked = (t_info["id"] in unlocked_titles) or is_admin_mode
                is_current = (equipped_title == t_info["id"])
                
                btn_col = (0, 200, 100) if is_current else (0, 120, 180) if is_unlocked else (60, 60, 70)
                pygame.draw.rect(screen, btn_col, t_rect, border_radius=6)
                pygame.draw.rect(screen, (255, 255, 255) if is_current else (100, 100, 100), t_rect, width=1, border_radius=6)
                
                t_txt = font_bold.render(f"{t_info['name']} {'[佩戴中 ACTIVE]' if is_current else ''}", True, (255, 255, 255) if is_unlocked else (140, 140, 140))
                screen.blit(t_txt, (t_rect.x + 10, t_rect.y + 8))

        elif game_state == "GACHA":
            draw_nano_cyber_bg(screen, now)
            screen.blit(font_large.render("NANO QUANTUM GACHA", True, (0, 255, 200)), (w//2 - 150, 80))
            if now - gacha_start_time > 2000:
                card_box = pygame.Rect(w//2 - 200, h//2 - 90, 400, 180)
                draw_glass_card(screen, card_box, (0, 255, 200), (15, 25, 45, 240))
                win_title = font_large.render("PRIZE UNLOCKED!", True, (255, 215, 0))
                screen.blit(win_title, (w//2 - win_title.get_width()//2, h//2 - 70))
                p_name = font.render(gacha_prize_info.get("name", ""), True, gacha_prize_info.get("color", (255, 255, 255)))
                screen.blit(p_name, (w//2 - p_name.get_width()//2, h//2 - 10))

        elif game_state == "MENU":
            menu_bg = pygame.Surface((w, h)); menu_bg.set_alpha(220); menu_bg.fill((15, 15, 25)); screen.blit(menu_bg, (0, 0))
            screen.blit(font_large.render("NANO MULTIVERSE CAMPAIGN", True, (255, 255, 255)), (42, 20))
            screen.blit(font.render(f"Profile: {current_user} | 稱號: 【{equipped_title}】", True, (0, 255, 255)), (45, 68))
            
            for lvl, rect in level_buttons:
                color = (120, 30, 160) if LEVEL_CONFIG[lvl]["is_dimension"] else (34, 139, 34) if lvl <= highest_unlocked_level else (50, 50, 50)
                pygame.draw.rect(screen, color, rect, border_radius=8)
                btn_text = font.render(f"Level {lvl}", True, (255, 255, 255) if lvl <= highest_unlocked_level else (100, 100, 100))
                screen.blit(btn_text, (rect.centerx - btn_text.get_width() // 2, rect.centery - btn_text.get_height() // 2))

            draw_glass_card(screen, pygame.Rect(35, 445, 445, 90), (230, 10, 120), (30, 15, 35, 200))
            screen.blit(font_bold.render("SIDE MODE: ENLIGHTENMENT TRIALS", True, (230, 10, 120)), (48, 455))
            for lvl, rect in trial_buttons:
                pygame.draw.rect(screen, (220, 20, 60), rect, border_radius=6)
                tag = f"Trial {lvl-12}"
                btn_text = font.render(tag, True, (255, 255, 255)); screen.blit(btn_text, (rect.centerx - btn_text.get_width() // 2, rect.centery - btn_text.get_height() // 2))

            draw_glass_card(screen, pygame.Rect(510, 310, 350, 225), (0, 206, 209), (15, 25, 45, 200))
            screen.blit(font_bold.render("ARCADE MINI-GAMES", True, (0, 206, 209)), (525, 325))
            for lvl, rect in arcade_buttons:
                pygame.draw.rect(screen, (30, 144, 255), rect, border_radius=6)
                tag = "Bowling" if lvl == 17 else "Sandbox" if lvl == 18 else "Whack-A-Zombie"
                btn_text = font.render(tag, True, (255, 255, 255)); screen.blit(btn_text, (rect.centerx - btn_text.get_width() // 2, rect.centery - btn_text.get_height() // 2))

            draw_glass_card(screen, pygame.Rect(510, 20, 350, 275), (222, 184, 135), (35, 25, 15, 220))
            screen.blit(font_large.render("Dave's Lab", True, (222, 184, 135)), (530, 35))
            screen.blit(font_bold.render(f"Gold Wallet: ${coin_num}", True, (255, 215, 0)), (530, 80))
            
            pygame.draw.rect(screen, (140, 90, 40), shop_sun_rect, border_radius=5)
            screen.blit(font.render(f"+100 Sun Start (Lvl {sun_upgrade_lvl}/3)", True, (255, 255, 255)), (shop_sun_rect.x + 10, shop_sun_rect.y + 8))
            screen.blit(font.render("Cost: 200 Gold", True, (255, 215, 0)), (shop_sun_rect.x + 10, shop_sun_rect.y + 26))

            pygame.draw.rect(screen, (138, 43, 226), shop_gacha_rect, border_radius=5)
            screen.blit(font.render("🎰 Draw Nano Gacha Box", True, (255, 255, 255)), (shop_gacha_rect.x + 10, shop_gacha_rect.y + 8))
            screen.blit(font.render("Cost: 100 Gold / Roll", True, (255, 215, 0)), (shop_gacha_rect.x + 10, shop_gacha_rect.y + 26))

            pygame.draw.rect(screen, (0, 150, 200), btn_tasks_rect, border_radius=8)
            screen.blit(font_bold.render("📋 Quest Board", True, (255, 255, 255)), (btn_tasks_rect.x + 20, btn_tasks_rect.y + 10))
            pygame.draw.rect(screen, (200, 50, 100), btn_tower_rect, border_radius=8)
            screen.blit(font_bold.render(f"🗼 Tower (Fl.{tower_floor})", True, (255, 255, 255)), (btn_tower_rect.x + 15, btn_tower_rect.y + 10))
            pygame.draw.rect(screen, (255, 180, 0), btn_skins_rect, border_radius=8)
            screen.blit(font_bold.render("🎨 Studio & Matrix", True, (0, 0, 0)), (btn_skins_rect.x + 10, btn_skins_rect.y + 10))

        elif game_state == "PLAYING":
            if current_level == 19:
                pygame.draw.rect(screen, (40, 20, 10, 230), (w//2 - 200, 10, 400, 50), border_radius=10)
                pygame.draw.rect(screen, (255, 215, 0), (w//2 - 200, 10, 400, 50), width=2, border_radius=10)
                whack_txt = font_large.render("🔨 WHACK-A-ZOMBIE 🔨", True, (255, 215, 0))
                screen.blit(whack_txt, (w//2 - whack_txt.get_width()//2, 18))
            else:
                if is_nano_lvl:
                    pygame.draw.rect(screen, (10, 20, 40, 230), (5, 5, 840, 85), border_radius=12)
                    pygame.draw.rect(screen, (0, 220, 255), (5, 5, 840, 85), width=2, border_radius=12)
                    cards_to_draw = nano_cards
                elif is_dim:
                    pygame.draw.rect(screen, (30, 10, 45, 230), (5, 5, 840, 85), border_radius=12)
                    pygame.draw.rect(screen, (180, 50, 255), (5, 5, 840, 85), width=2, border_radius=12)
                    cards_to_draw = dimension_cards
                else:
                    pygame.draw.rect(screen, (101, 67, 33), (5, 5, 840, 85), border_radius=8)
                    pygame.draw.rect(screen, (160, 82, 45), (8, 8, 834, 79), border_radius=6)
                    cards_to_draw = classic_cards

                pygame.draw.rect(screen, (15, 35, 60) if (is_nano_lvl or is_dim) else (222, 184, 135), (12, 12, 85, 71), border_radius=6)
                sun_txt = font_bold.render(f"{sun_num}", True, (0, 255, 200) if is_nano_lvl else (255, 150, 255) if is_dim else (0, 0, 0))
                screen.blit(sun_txt, (54 - sun_txt.get_width()//2, 52))

                for idx, c_surf in enumerate(cards_to_draw):
                    screen.blit(c_surf, (105 + idx * 60, 8))

                screen.blit(shovel_card_img, (SHOVEL_RECT.x, SHOVEL_RECT.y))
                if shovel_drag:
                    pygame.draw.rect(screen, (255, 50, 50), SHOVEL_RECT, width=3, border_radius=6)

            if drag: 
                pygame.draw.circle(screen, (0, 255, 200, 150), plant_pos, 25)
            elif shovel_drag:
                screen.blit(shovel_card_img, (plant_pos[0] - 25, plant_pos[1] - 35))
            elif current_level == 19:
                m_pos = pygame.mouse.get_pos()
                screen.blit(hammer_img, (m_pos[0] - 20, m_pos[1] - 20))

            for sprite in all_sprites: screen.blit(sprite.image, sprite.rect)
            for bnut in bowling_nuts: screen.blit(bnut.image, bnut.rect)

        # 🏆 勝利 (VICTORY) / 敗北 (GAME_OVER) 結算畫面渲染 🏆
        elif game_state in ["GAME_OVER", "VICTORY"]:
            over_surf = pygame.Surface((w, h), pygame.SRCALPHA)
            over_surf.fill((0, 0, 0, 190))
            screen.blit(over_surf, (0, 0))
            
            box = pygame.Rect(w//2 - 240, h//2 - 110, 480, 220)
            is_go = game_state == "GAME_OVER"
            draw_glass_card(screen, box, (255, 50, 50) if is_go else (0, 255, 120), (15, 25, 45, 240))
            
            if is_go:
                txt_str = "THE ZOMBIES ATE YOUR BRAINS!"
                txt_col = (255, 80, 80)
                reward_str = "防線崩潰，請重試！"
            else:
                txt_str = f"NANO TOWER FLOOR {tower_floor-1} CLEARED!" if current_level == 20 else "STAGE CLEARED!"
                txt_col = (0, 255, 150)
                reward_str = f"獎勵：塔層數 +1 (現已至 Fl.{tower_floor}) | 金幣 +$300" if current_level == 20 else "通關成功！獎勵：金幣 +$150"

            title_t = font_large.render(txt_str, True, txt_col)
            screen.blit(title_t, (w//2 - title_t.get_width()//2, h//2 - 60))
            
            rew_t = font_bold.render(reward_str, True, (255, 215, 0))
            screen.blit(rew_t, (w//2 - rew_t.get_width()//2, h//2 - 5))

            sub_t = font.render("Press ENTER or Click to return to Main Menu", True, (255, 255, 255))
            screen.blit(sub_t, (w//2 - sub_t.get_width()//2, h//2 + 50))

        pygame.display.flip()
        clock.tick(60)
        await asyncio.sleep(0)

asyncio.run(main())