import asyncio
import json
import math
import os
import random
import sys
import pygame

# ================= 🎛️ 雙賽季主題設定 (S1 奈米 / S2 賽博) =================
CURRENT_SEASON = "S1"

THEMES = {
    "S1": {
        "name": "NANO EVOLUTION",
        "primary_color": (0, 255, 128),
        "secondary_color": (0, 210, 255),
        "bg_color": (12, 22, 28),
        "grid_color": (25, 50, 45),
        "splash_img": "splash_s1_nano.png",
        "bg_img": "bg_s1_nano.png",
        "loading_texts": [
            "Connecting to Quantum Grid...",
            "Loading S1 Nano-Pea Modules...",
            "Synchronizing Emerald Core...",
            "Nano Defense Ready!"
        ]
    },
    "S2": {
        "name": "CYBER APOCALYPSE",
        "primary_color": (255, 0, 128),
        "secondary_color": (0, 240, 255),
        "bg_color": (18, 12, 28),
        "grid_color": (50, 25, 55),
        "splash_img": "splash_s2_cyber.png",
        "bg_img": "bg_s2_cyber.png",
        "loading_texts": [
            "Connecting to Cyber Wasteland...",
            "Hacking Gargantua Firewall...",
            "Overclocking Plasma Core...",
            "Cyber Defense Online!"
        ]
    }
}

# ================= 遊戲初始化設定 =================
w = 900
h = 600
pygame.init()
pygame.mixer.init() # 初始化音效模組
screen = pygame.display.set_mode((w, h))
pygame.display.set_caption("Plants vs Zombies - Nano Evolution & Multiverse")

# ================= 🔤 中文字型載入器 🔤 =================
def get_cjk_font(size, bold=False):
    font_names = ["microsoftjhenghei", "pingfangtc", "simhei", "arial", "sans-serif"]
    try:
        return pygame.font.SysFont(font_names, size, bold=bold)
    except Exception:
        return pygame.font.Font(None, size)

font = get_cjk_font(19)
font_bold = get_cjk_font(21, bold=True)
font_large = get_cjk_font(40, bold=True)

# 碰撞區域與常數
SHOVEL_RECT = pygame.Rect(785, 8, 55, 79)
LOGIN_USER_RECT = pygame.Rect(w // 2 - 140, 200, 280, 36)
LOGIN_PASS_RECT = pygame.Rect(w // 2 - 140, 270, 280, 36)
SAVE_FILE = "saves.json"

# ================= 📐 GRID SYSTEM 📐 =================
GRID_START_X = 80
GRID_START_Y = 100
CELL_W = 80
CELL_H = 95

def get_grid_cell(x, y):
    if x < GRID_START_X or y < GRID_START_Y:
        return None
    col = (x - GRID_START_X) // CELL_W
    row = (y - GRID_START_Y) // CELL_H
    if 0 <= col < 9 and 0 <= row < 5:
        return int(col), int(row)
    return None

def get_cell_pos(col, row):
    return GRID_START_X + col * CELL_W, GRID_START_Y + row * CELL_H

# ================= 🛡️ 智慧檔案載入系統 (支援多資料夾自動掃描) 🛡️ =================
def load_image_safe(filename, size=None, fallback_func=None):
    """會自動尋找根目錄、images/ 和 assets/ 資料夾中的圖檔"""
    search_paths = [filename, f"images/{filename}", f"assets/{filename}"]
    
    for path in search_paths:
        try:
            img = pygame.image.load(path).convert_alpha()
            if size:
                img = pygame.transform.scale(img, size)
            return img
        except Exception:
            continue
            
    # 如果真的找不到圖，才使用程式備援繪圖
    if fallback_func:
        return fallback_func()
    
    w_img, h_img = size if size else (60, 60)
    surf = pygame.Surface((w_img, h_img), pygame.SRCALPHA)
    pygame.draw.circle(surf, (100, 200, 100), (w_img // 2, h_img // 2), min(w_img, h_img) // 2)
    return surf

def load_sound_safe(filename):
    search_paths = [filename, f"sounds/{filename}", f"audio/{filename}", f"assets/{filename}"]
    for path in search_paths:
        try:
            return pygame.mixer.Sound(path)
        except Exception:
            continue
    return None

# 音效載入
shoot_sound = load_sound_safe("shoot.wav")
eat_sound = load_sound_safe("eat.wav")
coin_sound = load_sound_safe("coin.wav")
boom_sound = load_sound_safe("boom.wav")

def play_bgm():
    """尋找並播放背景音樂"""
    search_paths = ["bgm.ogg", "sounds/bgm.ogg", "audio/bgm.ogg", "assets/bgm.ogg", "bgm.mp3"]
    for path in search_paths:
        try:
            pygame.mixer.music.load(path)
            pygame.mixer.music.play(-1)
            pygame.mixer.music.set_volume(0.3)
            return True
        except Exception:
            continue
    return False

# ================= 🎨 UI HELPERS 🎨 =================
def draw_glass_card(surface, rect, border_color, bg_color=(15, 20, 35, 220), border_radius=10, border_width=2):
    card_surf = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    pygame.draw.rect(card_surf, bg_color, (0, 0, rect.width, rect.height), border_radius=border_radius)
    pygame.draw.rect(card_surf, border_color, (0, 0, rect.width, rect.height), width=border_width, border_radius=border_radius)
    pygame.draw.line(card_surf, (255, 255, 255, 40), (border_radius, 3), (rect.width - border_radius, 3), 2)
    surface.blit(card_surf, rect.topleft)

def draw_progress_bar(surface, x, y, width, height, current, max_val, bar_color=(0, 255, 200), bg_color=(30, 40, 60)):
    pygame.draw.rect(surface, bg_color, (x, y, width, height), border_radius=height // 2)
    progress_ratio = max(0.0, min(1.0, current / max_val if max_val > 0 else 0))
    fill_w = int(width * progress_ratio)
    if fill_w > 0:
        pygame.draw.rect(surface, bar_color, (x, y, fill_w, height), border_radius=height // 2)
        pygame.draw.rect(surface, (255, 255, 255, 120), (x, y, fill_w, height // 3), border_radius=height // 2)
    pygame.draw.rect(surface, (100, 120, 150), (x, y, width, height), width=1, border_radius=height // 2)
    pct_str = f"{int(current)}/{int(max_val)}"
    txt = font.render(pct_str, True, (255, 255, 255))
    surface.blit(txt, (x + width // 2 - txt.get_width() // 2, y + height // 2 - txt.get_height() // 2))

# ================= 🚀 動態載入畫面 (LOADING SCREEN) =================
async def run_loading_screen(screen, clock, theme_key, duration_seconds=2.0):
    font_title = get_cjk_font(28, bold=True)
    font_status = get_cjk_font(16)
    t = THEMES[theme_key]
    
    bg_img = load_image_safe(t["splash_img"], size=screen.get_size())

    start_time = pygame.time.get_ticks()
    total_ms = duration_seconds * 1000
    
    loading = True
    while loading:
        current_time = pygame.time.get_ticks()
        elapsed = current_time - start_time
        progress = min(1.0, elapsed / total_ms)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False

        w_s, h_s = screen.get_size()
        
        # 繪製背景
        if bg_img:
            screen.blit(bg_img, (0, 0))
            dark_mask = pygame.Surface((w_s, h_s), pygame.SRCALPHA)
            dark_mask.fill((0, 0, 0, 130))
            screen.blit(dark_mask, (0, 0))
        else:
            screen.fill(t["bg_color"])

        # 標題
        title_surf = font_title.render(f"SEASON {theme_key} : {t['name']}", True, t["primary_color"])
        screen.blit(title_surf, title_surf.get_rect(center=(w_s // 2, h_s // 2 - 50)))

        # 進度條
        bar_w, bar_h = 380, 18
        bar_x, bar_y = (w_s - bar_w) // 2, h_s // 2 + 30
        pygame.draw.rect(screen, (20, 25, 35), (bar_x, bar_y, bar_w, bar_h), border_radius=9)
        fill_w = int(bar_w * progress)
        if fill_w > 0:
            pygame.draw.rect(screen, t["primary_color"], (bar_x, bar_y, fill_w, bar_h), border_radius=9)
        pygame.draw.rect(screen, t["secondary_color"], (bar_x, bar_y, bar_w, bar_h), width=2, border_radius=9)

        # 提示文字
        texts = t["loading_texts"]
        text_idx = min(int(progress * len(texts)), len(texts) - 1)
        status_surf = font_status.render(f"{texts[text_idx]} ({int(progress*100)}%)", True, (220, 230, 240))
        screen.blit(status_surf, status_surf.get_rect(center=(w_s // 2, bar_y - 20)))

        pygame.display.flip()
        clock.tick(60)
        await asyncio.sleep(0)

        if progress >= 1.0:
            loading = False

    return True

# ================= 🎨 全套程序化無圖檔繪製器 (FALLBACKS) 🎨 =================
def create_procedural_bg():
    surf = pygame.Surface((w, h))
    surf.fill((34, 139, 34))
    for row in range(5):
        for col in range(9):
            color = (50, 160, 50) if (row + col) % 2 == 0 else (40, 140, 40)
            rect = (GRID_START_X + col * CELL_W, GRID_START_Y + row * CELL_H, CELL_W, CELL_H)
            pygame.draw.rect(surf, color, rect)
    return surf

def create_procedural_pea():
    surf = pygame.Surface((60, 65), pygame.SRCALPHA)
    pygame.draw.ellipse(surf, (34, 139, 34), (10, 45, 40, 18))
    pygame.draw.rect(surf, (50, 205, 50), (27, 30, 6, 20))
    pygame.draw.circle(surf, (50, 205, 50), (25, 28), 18)
    pygame.draw.ellipse(surf, (34, 139, 34), (32, 22, 16, 12))
    pygame.draw.circle(surf, (255, 255, 255), (26, 23), 4)
    pygame.draw.circle(surf, (0, 0, 0), (27, 23), 2)
    return surf

def create_procedural_sunflower():
    surf = pygame.Surface((60, 65), pygame.SRCALPHA)
    pygame.draw.ellipse(surf, (34, 139, 34), (10, 45, 40, 18))
    pygame.draw.rect(surf, (50, 205, 50), (27, 35, 6, 15))
    for angle in range(0, 360, 45):
        rad = math.radians(angle)
        px, py = 30 + math.cos(rad) * 18, 28 + math.sin(rad) * 18
        pygame.draw.circle(surf, (255, 215, 0), (int(px), int(py)), 8)
    pygame.draw.circle(surf, (139, 69, 19), (30, 28), 14)
    return surf

def create_procedural_wallnut(stage=1):
    surf = pygame.Surface((60, 70), pygame.SRCALPHA)
    color = (180, 115, 50) if stage == 1 else (150, 90, 30) if stage == 2 else (120, 70, 20)
    pygame.draw.ellipse(surf, color, (5, 5, 50, 60))
    return surf

def create_procedural_zombie():
    surf = pygame.Surface((75, 85), pygame.SRCALPHA)
    pygame.draw.rect(surf, (70, 80, 90), (22, 40, 30, 35), border_radius=4)
    pygame.draw.circle(surf, (110, 140, 110), (37, 25), 18)
    return surf

def create_procedural_gatling_pea():
    surf = create_procedural_pea()
    pygame.draw.rect(surf, (30, 35, 40), (33, 22, 18, 13), border_radius=3)
    return surf

def create_procedural_card(name, cost, plant_img, style="CLASSIC"):
    surf = pygame.Surface((55, 79), pygame.SRCALPHA)
    bg_col = (15, 25, 45, 230) if style == "NANO" else (30, 10, 45, 230) if style == "DIMENSION" else (222, 184, 135)
    pygame.draw.rect(surf, bg_col, (0, 0, 55, 79), border_radius=8)
    if plant_img:
        surf.blit(pygame.transform.scale(plant_img, (40, 42)), (7, 6))
    cost_txt = font_bold.render(str(cost), True, (255, 255, 255) if style != "CLASSIC" else (0, 0, 0))
    surf.blit(cost_txt, (27 - cost_txt.get_width() // 2, 56))
    return surf

def create_shovel_card():
    surf = pygame.Surface((55, 79), pygame.SRCALPHA)
    pygame.draw.rect(surf, (139, 69, 19), (0, 0, 55, 79), border_radius=6)
    pygame.draw.polygon(surf, (200, 200, 200), [(15, 40), (40, 40), (35, 62), (20, 62)])
    return surf

def create_hammer_icon():
    surf = pygame.Surface((45, 45), pygame.SRCALPHA)
    pygame.draw.rect(surf, (180, 180, 190), (10, 5, 25, 16), border_radius=3)
    return surf

def create_procedural_lawnmower():
    surf = pygame.Surface((60, 45), pygame.SRCALPHA)
    pygame.draw.rect(surf, (200, 30, 30), (4, 12, 52, 22), border_radius=4)
    return surf

# ================= 💾 JSON 存檔系統與權限管理 💾 =================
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
    {"id": "菜鳥園丁", "name": "【菜鳥園丁】", "desc": "預設獲得"},
    {"id": "奈米先鋒", "name": "【奈米先鋒】", "desc": "解鎖奈米核心防線"},
    {"id": "霓虹大師", "name": "【霓虹大師】", "desc": "擁有霓虹光芒力量"},
    {"id": "鋼鐵防線", "name": "【鋼鐵防線】", "desc": "堅果覺醒狀態"},
    {"id": "時空主宰", "name": "【時空主宰】", "desc": "征服異次元關卡"},
]

task_data = {"zombies_killed": 0, "plants_placed": 0, "levels_cleared": 0}

def load_all_saves():
    global user_database
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                user_database = json.load(f)
        except Exception:
            user_database = {}
    else:
        user_database = {}

    # 確保管理員帳號永遠存在
    if "admin" not in user_database:
        user_database["admin"] = {
            "password": "adminpass",
            "highest_unlocked_level": 21,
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
            "is_admin": True,
        }

def save_current_user_data():
    global user_database, current_user
    if not current_user or current_user == "Guest":
        return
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
        "is_admin": is_admin_mode,
    }
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(user_database, f, indent=4, ensure_ascii=False)
    except Exception as e:
        print(f"[Database Error]: {e}")

load_all_saves()

# ================= 素材載入器（含程序繪製 Fallback） =================
bg_image = load_image_safe("bgimg.png", (w, h), fallback_func=create_procedural_bg)
pea_images = [load_image_safe(f"pea_{i}.png", (60, 65), fallback_func=create_procedural_pea) for i in range(1, 11)]
zombie_images = [load_image_safe(f"zombie_{i}.png", (75, 85), fallback_func=create_procedural_zombie) for i in range(1, 11)]
bullet_img = load_image_safe("bullet.png", (16, 16))
sunflower_images = [load_image_safe(f"sunflower_{i}.png", (60, 65), fallback_func=create_procedural_sunflower) for i in range(1, 11)]

snowpea_img = load_image_safe("snowpea.png", (60, 65), fallback_func=create_procedural_snowpea)
wallnut_img1 = load_image_safe("wallnut_1.png", (60, 70), fallback_func=lambda: create_procedural_wallnut(1))
wallnut_img2 = load_image_safe("wallnut_2.png", (60, 70), fallback_func=lambda: create_procedural_wallnut(2))
wallnut_img3 = load_image_safe("wallnut_3.png", (60, 70), fallback_func=lambda: create_procedural_wallnut(3))
repeater_img = load_image_safe("repeater.png", (60, 65), fallback_func=create_procedural_repeater)
gatling_img = load_image_safe("gatling.png", (60, 65), fallback_func=create_procedural_gatling_pea)
chomper_img = load_image_safe("chomper.png", (65, 65), fallback_func=create_procedural_chomper)
potatomine_img = load_image_safe("potatomine.png", (65, 65), fallback_func=create_procedural_potatomine)
cherry_img = load_image_safe("cherry.png", (65, 65), fallback_func=create_procedural_cherry)

lawnmower_img = create_procedural_lawnmower()
shovel_card_img = create_shovel_card()
hammer_img = create_hammer_icon()

kingzombie_img = load_image_safe("zombie_king.png", (75, 85), fallback_func=create_procedural_zombie)

raw_plant_imgs = [sunflower_images[0], pea_images[0], gatling_img, wallnut_img1, snowpea_img, repeater_img, cherry_img, chomper_img, potatomine_img]
costs = [50, 100, 225, 50, 175, 200, 150, 150, 25]
names = ["Sun", "Pea", "Gatling", "Nut", "Snow", "Repeat", "Cherry", "Chomp", "Potato"]

classic_cards = [create_procedural_card(names[i], costs[i], raw_plant_imgs[i], "CLASSIC") for i in range(9)]
dimension_cards = [create_procedural_card(names[i], costs[i], raw_plant_imgs[i], "DIMENSION") for i in range(9)]
nano_cards = [create_procedural_card(names[i], costs[i], raw_plant_imgs[i], "NANO") for i in range(9)]

LEVEL_CONFIG = {
    1: {"start_sun": 250, "is_dimension": False, "is_nano": False},
    2: {"start_sun": 400, "is_dimension": False, "is_nano": False},
    3: {"start_sun": 550, "is_dimension": False, "is_nano": False},
    17: {"start_sun": 9999, "is_dimension": False, "is_nano": False},
    18: {"start_sun": 6000, "is_dimension": True, "is_nano": False},
    19: {"start_sun": 0, "is_dimension": False, "is_nano": False},
    20: {"start_sun": 1000, "is_dimension": False, "is_nano": True},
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
    t = THEMES[CURRENT_SEASON]
    surface.fill(t["bg_color"])
    grid_size = 40
    offset = (now // 20) % grid_size
    for x in range(0, w + grid_size, grid_size):
        pygame.draw.line(surface, t["grid_color"], (x, 0), (x, h), 1)
    for y in range(0, h + grid_size, grid_size):
        pygame.draw.line(surface, t["grid_color"], (0, y + offset), (w, y + offset), 1)

# ================= 🤖 子彈與物件類別 🤖 =================
class Bullet(pygame.sprite.Sprite):
    def __init__(self, x, y, is_ice=False, is_laser=False, is_golden=False):
        super().__init__()
        self.is_ice, self.is_laser, self.is_golden = is_ice, is_laser, is_golden
        self.image = pygame.Surface((20, 14), pygame.SRCALPHA)
        t = THEMES[CURRENT_SEASON]
        if self.is_golden:
            pygame.draw.ellipse(self.image, (255, 215, 0), (0, 1, 20, 12))
            pygame.draw.ellipse(self.image, (255, 255, 200), (4, 3, 12, 6))
        elif self.is_laser:
            pygame.draw.rect(self.image, t["primary_color"], (0, 2, 18, 8), border_radius=4)
        elif self.is_ice:
            pygame.draw.circle(self.image, (0, 191, 255), (9, 6), 6)
        else:
            self.image = bullet_img.copy()
        self.rect = self.image.get_rect(topleft=(x, y))

    def update(self):
        self.rect.x += 10 if (self.is_laser or self.is_golden) else 6
        if self.rect.right > w:
            self.kill()

class NanoGatlingPea(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.base_image = gatling_img.copy()
        self.rect = self.base_image.get_rect(topleft=(x, y))
        self.last_shoot_time = pygame.time.get_ticks()
        self.health = 10

    def update(self):
        now = pygame.time.get_ticks()
        old_center = self.rect.center
        surf = pygame.Surface((80, 85), pygame.SRCALPHA)
        pulse = int(100 + math.sin(now / 120) * 80)
        pygame.draw.circle(surf, (*THEMES[CURRENT_SEASON]["primary_color"], pulse), (40, 42), 32, width=3)
        surf.blit(self.base_image, (10, 10))
        self.image = surf
        self.rect = self.image.get_rect(center=old_center)
        if now - self.last_shoot_time > 1100:
            if shoot_sound: shoot_sound.play()
            for offset_y in [-12, -4, 4, 12]:
                b = Bullet(self.rect.right - 10, self.rect.top + 25 + offset_y, is_laser=True, is_golden=is_pea_awakened)
                all_sprites.add(b)
                bullets.add(b)
            self.last_shoot_time = now

class BowlingNut(pygame.sprite.Sprite):
    def __init__(self, x, y, is_red=False):
        super().__init__()
        self.is_red = is_red
        self.image = wallnut_img1.copy()
        if self.is_red:
            self.image.fill((255, 50, 50), special_flags=pygame.BLEND_RGB_MULT)
        self.rect = self.image.get_rect(center=(x, y))
        self.speed_x, self.speed_y = 7, 0

    def update(self):
        self.rect.x += self.speed_x; self.rect.y += self.speed_y
        if self.rect.top < 100 or self.rect.bottom > 590:
            self.speed_y = -self.speed_y
        if self.rect.left > w:
            self.kill()

class Sun(pygame.sprite.Sprite):
    def __init__(self, x, y, is_sky_drop=False):
        super().__init__()
        self.image = pygame.Surface((44, 44), pygame.SRCALPHA)
        pygame.draw.circle(self.image, (255, 230, 0), (22, 22), 15)
        self.rect = self.image.get_rect(center=(x, y))
        self.spawn_time = pygame.time.get_ticks()
        self.target_y = random.randint(200, 500) if is_sky_drop else y + random.randint(10, 30)
        self.speed = 1.5 if is_sky_drop else 2

    def update(self):
        if self.rect.y < self.target_y:
            self.rect.y += self.speed
        if pygame.time.get_ticks() - self.spawn_time > 8000:
            self.kill()

class Sunflower(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.images = sunflower_images
        self.image = self.images[0]
        self.rect = self.image.get_rect(topleft=(x, y))
        self.last_sun_time = pygame.time.get_ticks()
        self.health = 3

    def update(self):
        now = pygame.time.get_ticks()
        if now - self.last_sun_time > 4500:
            s1, s2 = Sun(self.rect.centerx - 18, self.rect.top - 20), Sun(self.rect.centerx + 18, self.rect.top - 20)
            all_sprites.add(s1, s2); suns.add(s1, s2)
            self.last_sun_time = now

class Pea(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.images = pea_images
        self.image = self.images[0]
        self.rect = self.image.get_rect(topleft=(x, y))
        self.last_shoot_time = pygame.time.get_ticks()
        self.health = 3

    def update(self):
        now = pygame.time.get_ticks()
        if now - self.last_shoot_time > 1800:
            if shoot_sound: shoot_sound.play()
            b = Bullet(self.rect.right - 30, self.rect.top, is_laser=True)
            all_sprites.add(b); bullets.add(b)
            self.last_shoot_time = now

class WallNut(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.image = wallnut_img1
        self.rect = self.image.get_rect(topleft=(x, y))
        self.health = 60 if is_nut_awakened else 25

class Zombie(pygame.sprite.Sprite):
    def __init__(self, y):
        super().__init__()
        self.image = zombie_images[0]
        self.rect = self.image.get_rect(midright=(w, y))
        self.last_eat_time = pygame.time.get_ticks()
        self.health = 4

    def update(self):
        now = pygame.time.get_ticks()
        eating_target = None
        for p in plants:
            if abs(p.rect.centery - self.rect.centery) < 40 and self.rect.colliderect(p.rect):
                eating_target = p; break

        if eating_target:
            if now - self.last_eat_time > 800:
                self.last_eat_time = now
                eating_target.health -= 1
                if eat_sound: eat_sound.play()
                if eating_target.health <= 0: eating_target.kill()
        else:
            self.rect.x -= 0.8

        global game_state
        if self.rect.left <= 0 and game_state == "PLAYING":
            game_state = "GAME_OVER"

class LawnMower(pygame.sprite.Sprite):
    def __init__(self, y):
        super().__init__()
        self.image = lawnmower_img
        self.rect = self.image.get_rect(x=20, centery=y + 35)
        self.activated = False

    def update(self):
        if self.activated:
            self.rect.x += 8
            if self.rect.left > w: self.kill()
            for z in pygame.sprite.spritecollide(self, zombies, False): z.kill()
        elif pygame.sprite.spritecollide(self, zombies, False):
            self.activated = True

class FloatingText(pygame.sprite.Sprite):
    def __init__(self, x, y, text, color=(255, 0, 0)):
        super().__init__()
        self.image = font.render(text, True, color)
        self.rect = self.image.get_rect(center=(x, y))
        self.alpha = 255
    def update(self):
        self.rect.y -= 1; self.alpha -= 8
        if self.alpha <= 0: self.kill()

class Particle(pygame.sprite.Sprite):
    def __init__(self, x, y, color):
        super().__init__()
        self.image = pygame.Surface((6, 6)); self.image.fill(color)
        self.rect = self.image.get_rect(center=(x, y))
        self.speed_x, self.speed_y = random.uniform(-5, 6), random.uniform(-5, 6)
        self.lifetime = 30
    def update(self):
        self.rect.x += self.speed_x; self.rect.y += self.speed_y; self.lifetime -= 1
        if self.lifetime <= 0: self.kill()

# ================= 全域變數初始化 =================
clock = pygame.time.Clock()
all_sprites, zombies, plants, bullets, suns, mowers, bowling_nuts = pygame.sprite.Group(), pygame.sprite.Group(), pygame.sprite.Group(), pygame.sprite.Group(), pygame.sprite.Group(), pygame.sprite.Group(), pygame.sprite.Group()

game_state = "START"
current_level = highest_unlocked_level = 1
coin_num = sun_upgrade_lvl = 0
sun_num = 250
last_zombie_time = last_sky_sun_time = 0
drag = shovel_drag = False
select_plant = None
plant_pos = (0, 0)
bgm_started = False  # 音樂啟動旗標

pollen_particles = [{"x": random.randint(50, 850), "y": random.randint(50, 550), "speed": random.uniform(0.5, 2.0), "size": random.randint(3, 7), "phase": random.uniform(0, 5)} for _ in range(35)]

level_buttons = [(i, pygame.Rect(40 + (0 if i <= 6 else 1) * 200, 110 + ((i - 1) % 6) * 55, 180, 42)) for i in range(1, 13)]
trial_buttons = [(13, pygame.Rect(40, 475, 180, 42)), (14, pygame.Rect(240, 475, 180, 42))]
arcade_buttons = [(17, pygame.Rect(540, 370, 310, 42)), (18, pygame.Rect(540, 425, 310, 42)), (19, pygame.Rect(540, 480, 310, 42))]
shop_sun_rect = pygame.Rect(540, 175, 310, 50)
shop_gacha_rect = pygame.Rect(540, 235, 310, 50)

btn_tasks_rect = pygame.Rect(40, 550, 180, 40)
btn_skins_rect = pygame.Rect(240, 550, 180, 40)
btn_season_rect = pygame.Rect(640, 20, 220, 38) # UI 賽季切換按鈕

def reset_game():
    global sun_num, drag, shovel_drag, last_zombie_time, last_sky_sun_time
    all_sprites.empty(); zombies.empty(); plants.empty(); bullets.empty(); suns.empty(); mowers.empty(); bowling_nuts.empty()
    sun_num = LEVEL_CONFIG.get(current_level, {}).get("start_sun", 250) + (sun_upgrade_lvl * 100)
    for row_y in [110, 210, 310, 410, 510]:
        m = LawnMower(row_y); all_sprites.add(m); mowers.add(m)
    drag = shovel_drag = False
    last_zombie_time = last_sky_sun_time = pygame.time.get_ticks()

# ================= 🔒 管理員主題切換處理器 🔒 =================
async def handle_season_switch():
    global CURRENT_SEASON
    if not is_admin_mode:
        m_pos = pygame.mouse.get_pos()
        all_sprites.add(FloatingText(m_pos[0], m_pos[1], "🔒 權限不足：僅管理員可切換賽季！", (255, 50, 50)))
        return
    CURRENT_SEASON = "S2" if CURRENT_SEASON == "S1" else "S1"
    await run_loading_screen(screen, clock, CURRENT_SEASON, duration_seconds=1.8)

# ================= 🌐 MAIN ASYNC LOOP 🌐 =================
async def main():
    global game_state, current_user, current_password_hash, is_admin_mode, highest_unlocked_level
    global coin_num, sun_upgrade_lvl, is_pea_awakened, is_sun_awakened, is_nut_awakened, is_snow_awakened
    global typed_user, typed_pass, typing_focus, login_error_msg, current_level, sun_num
    global last_zombie_time, last_sky_sun_time, drag, shovel_drag, select_plant, plant_pos
    global nano_energy, tower_floor, active_skins, equipped_title, unlocked_titles, task_data, CURRENT_SEASON, bgm_started

    await run_loading_screen(screen, clock, CURRENT_SEASON, duration_seconds=2.0)

    running = True
    while running:
        now = pygame.time.get_ticks()

        # 事件處理
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.MOUSEBUTTONDOWN:
                x, y = event.pos

                # 🎵 在第一次點擊時啟動音樂 (突破瀏覽器靜音限制)
                if not bgm_started:
                    play_bgm()
                    bgm_started = True

                # 🔒 切換賽季 UI 按鈕點擊判定
                if btn_season_rect.collidepoint((x, y)) and game_state in ["MENU", "PLAYING"]:
                    await handle_season_switch()
                    continue

                if game_state == "TASKS" or game_state == "SKINS" or game_state == "GACHA":
                    game_state = "MENU"
                    continue

                if game_state == "LOGIN":
                    if LOGIN_USER_RECT.collidepoint((x, y)):
                        typing_focus = "USER"
                    elif LOGIN_PASS_RECT.collidepoint((x, y)):
                        typing_focus = "PASS"
                    continue

                if game_state == "MENU":
                    if btn_tasks_rect.collidepoint((x, y)): game_state = "TASKS"; continue
                    if btn_skins_rect.collidepoint((x, y)): game_state = "SKINS"; continue

                    for lvl, rect in level_buttons + trial_buttons + arcade_buttons:
                        if rect.collidepoint((x, y)):
                            current_level = lvl; reset_game(); game_state = "PLAYING"; break

                    if shop_sun_rect.collidepoint((x, y)) and coin_num >= 200 and sun_upgrade_lvl < 3:
                        coin_num -= 200; sun_upgrade_lvl += 1; save_current_user_data()
                        if coin_sound: coin_sound.play()
                    if shop_gacha_rect.collidepoint((x, y)) and coin_num >= 100:
                        coin_num -= 100; game_state = "GACHA"

                elif game_state == "PLAYING":
                    # 撿取陽光
                    sun_clicked = False
                    for s in suns:
                        if s.rect.collidepoint((x, y)):
                            s.kill(); sun_num += 50; sun_clicked = True; break
                    if sun_clicked: continue

                    # 鏟子
                    if SHOVEL_RECT.collidepoint((x, y)):
                        shovel_drag = not shovel_drag; drag = False; continue

                    if shovel_drag:
                        cell = get_grid_cell(x, y)
                        if cell:
                            col, row = cell
                            target_x, target_y = get_cell_pos(col, row)
                            for p in list(plants):
                                if p.rect.topleft == (target_x, target_y):
                                    p.kill(); all_sprites.add(FloatingText(target_x + 30, target_y, "CLEARED!", (255, 100, 100))); break
                        shovel_drag = False
                        continue

                    # 種植
                    if drag:
                        cell = get_grid_cell(x, y)
                        if cell:
                            col, row = cell
                            target_x, target_y = get_cell_pos(col, row)
                            occupied = any(p.rect.topleft == (target_x, target_y) for p in plants)
                            if not occupied:
                                new_plant = None
                                if select_plant == "sunflower" and sun_num >= 50:
                                    sun_num -= 50; new_plant = Sunflower(target_x, target_y)
                                elif select_plant == "pea" and sun_num >= 100:
                                    sun_num -= 100; new_plant = Pea(target_x, target_y)
                                elif select_plant == "gatling" and sun_num >= 225:
                                    sun_num -= 225; new_plant = NanoGatlingPea(target_x, target_y)
                                elif select_plant == "wallnut" and sun_num >= 50:
                                    sun_num -= 50; new_plant = WallNut(target_x, target_y)

                                if new_plant:
                                    all_sprites.add(new_plant); plants.add(new_plant)
                        drag = False
                    else:
                        for idx, p_type in enumerate(["sunflower", "pea", "gatling", "wallnut"]):
                            card_x = 105 + idx * 60
                            if card_x + 55 >= x >= card_x and 87 >= y >= 8:
                                drag, select_plant, plant_pos = True, p_type, (x, y); shovel_drag = False

            elif event.type == pygame.MOUSEMOTION:
                if drag or shovel_drag: plant_pos = event.pos

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_t:
                    await handle_season_switch()

                elif game_state == "LOGIN":
                    if event.key == pygame.K_RETURN:
                        if typing_focus == "USER" and len(typed_user.strip()) > 0:
                            typing_focus = "PASS"
                        else:
                            u = typed_user.strip()
                            p = typed_pass.strip()
                            # 帳號判定改為不區分大小寫
                            user_matched = None
                            for db_u in user_database.keys():
                                if db_u.lower() == u.lower():
                                    user_matched = db_u
                                    break
                            
                            if len(u) == 0:
                                login_error_msg = "帳號不能為空！"
                            elif user_matched:
                                if user_database[user_matched]["password"] == p:
                                    current_user, current_password_hash = user_matched, p
                                    highest_unlocked_level = user_database[user_matched]["highest_unlocked_level"]
                                    coin_num = user_database[user_matched]["coin_num"]
                                    sun_upgrade_lvl = user_database[user_matched]["sun_upgrade_lvl"]
                                    is_admin_mode = user_database[user_matched].get("is_admin", False)
                                    game_state = "MENU"
                                else:
                                    login_error_msg = "密碼錯誤！請重試。"
                            else:
                                current_user, current_password_hash = u, p
                                highest_unlocked_level = 1
                                coin_num = sun_upgrade_lvl = 0
                                is_admin_mode = False
                                save_current_user_data()
                                game_state = "MENU"
                    elif event.key == pygame.K_BACKSPACE:
                        if typing_focus == "USER": typed_user = typed_user[:-1]
                        else: typed_pass = typed_pass[:-1]
                    elif event.key == pygame.K_TAB:
                        typing_focus = "PASS" if typing_focus == "USER" else "USER"
                    else:
                        if len(event.unicode) > 0 and (event.unicode.isalnum() or event.unicode in "._-*@"):
                            if typing_focus == "USER" and len(typed_user) < 12: typed_user += event.unicode
                            elif typing_focus == "PASS" and len(typed_pass) < 14: typed_pass += event.unicode

                elif event.key == pygame.K_RETURN and game_state in ["START", "STORY", "GAME_OVER", "VICTORY"]:
                    game_state = "STORY" if game_state == "START" else "LOGIN" if game_state == "STORY" else "MENU"

        # 遊戲戰鬥核心邏輯
        if game_state == "PLAYING":
            if now - last_sky_sun_time > 7000:
                last_sky_sun_time = now; sky_sun = Sun(random.randint(150, 750), -50, is_sky_drop=True)
                all_sprites.add(sky_sun); suns.add(sky_sun)

            if now - last_zombie_time > 5000:
                last_zombie_time = now; z = Zombie(random.randrange(110, 600, 100))
                all_sprites.add(z); zombies.add(z)

            hits = pygame.sprite.groupcollide(bullets, zombies, True, False)
            for bullet, z_list in hits.items():
                for z in z_list:
                    z.health -= 2 if getattr(bullet, "is_laser", False) else 1
                    if z.health <= 0: z.kill()

            all_sprites.update()

        # ================= Interface Rendering Pipeline =================
        t_curr = THEMES[CURRENT_SEASON]
        
        if game_state == "PLAYING":
            draw_nano_cyber_bg(screen, now)
        else:
            try:
                bg_img = pygame.image.load(t_curr["bg_img"]).convert()
                screen.blit(pygame.transform.scale(bg_img, screen.get_size()), (0, 0))
            except Exception:
                draw_nano_cyber_bg(screen, now)

        if game_state == "START":
            title = font_large.render("PLANTS VS ZOMBIES", True, t_curr["primary_color"])
            prompt = font.render("Press ENTER to Begin Story Prologue", True, (255, 255, 255))
            screen.blit(title, (w // 2 - title.get_width() // 2, h // 2 - 50))
            screen.blit(prompt, (w // 2 - prompt.get_width() // 2, h // 2 + 20))

        elif game_state == "LOGIN":
            screen.fill((20, 20, 35))
            pygame.draw.rect(screen, (0, 255, 0), (w // 2 - 180, 160, 360, 260), width=2, border_radius=12)
            screen.blit(font_large.render("SECURITY GATEWAY", True, (0, 255, 0)), (w // 2 - 175, 90))
            u_color = (0, 255, 0) if typing_focus == "USER" else (100, 100, 100)
            pygame.draw.rect(screen, u_color, LOGIN_USER_RECT, width=1, border_radius=4)
            screen.blit(font.render(f"Username: {typed_user}", True, (255, 255, 255)), (w // 2 - 130, 210))
            p_color = (0, 255, 0) if typing_focus == "PASS" else (100, 100, 100)
            pygame.draw.rect(screen, p_color, LOGIN_PASS_RECT, width=1, border_radius=4)
            screen.blit(font.render(f"Password: {'*' * len(typed_pass)}", True, (255, 255, 255)), (w // 2 - 130, 280))
            
            # 管理員提示字
            admin_hint = font.render("Admin Access: admin / adminpass", True, (150, 150, 150))
            screen.blit(admin_hint, (w // 2 - admin_hint.get_width() // 2, 440))
            
            if login_error_msg:
                err = font.render(login_error_msg, True, (255, 50, 50))
                screen.blit(err, (w // 2 - err.get_width() // 2, 335))
            screen.blit(font.render("[Click input slots - ENTER to advance]", True, (0, 255, 0)), (w // 2 - 150, 380))

        elif game_state == "MENU":
            menu_bg = pygame.Surface((w, h)); menu_bg.set_alpha(220); menu_bg.fill((15, 15, 25)); screen.blit(menu_bg, (0, 0))
            screen.blit(font_large.render(f"PvZ : {t_curr['name']}", True, (255, 255, 255)), (42, 20))
            screen.blit(font.render(f"Profile: {current_user} | Coins: ${coin_num}", True, (0, 255, 255)), (45, 68))

            # 🔒 UI 頂部「管理員賽季切換按鈕」
            s_btn_color = t_curr["primary_color"] if is_admin_mode else (80, 80, 90)
            pygame.draw.rect(screen, s_btn_color, btn_season_rect, border_radius=8)
            pygame.draw.rect(screen, t_curr["secondary_color"], btn_season_rect, width=2, border_radius=8)
            s_txt_str = f"S1/S2: {CURRENT_SEASON} " + ("" if is_admin_mode else "🔒")
            s_btn_txt = font_bold.render(s_txt_str, True, (0, 0, 0) if is_admin_mode else (180, 180, 180))
            screen.blit(s_btn_txt, (btn_season_rect.centerx - s_btn_txt.get_width() // 2, btn_season_rect.centery - s_btn_txt.get_height() // 2))

            for lvl, rect in level_buttons:
                pygame.draw.rect(screen, (34, 139, 34) if lvl <= highest_unlocked_level else (50, 50, 50), rect, border_radius=8)
                btn_text = font.render(f"Level {lvl}", True, (255, 255, 255) if lvl <= highest_unlocked_level else (100, 100, 100))
                screen.blit(btn_text, (rect.centerx - btn_text.get_width() // 2, rect.centery - btn_text.get_height() // 2))

            pygame.draw.rect(screen, (0, 150, 200), btn_tasks_rect, border_radius=8)
            screen.blit(font_bold.render("📋 Quest Board", True, (255, 255, 255)), (btn_tasks_rect.x + 20, btn_tasks_rect.y + 10))
            pygame.draw.rect(screen, (255, 180, 0), btn_skins_rect, border_radius=8)
            screen.blit(font_bold.render("🎨 Studio & Matrix", True, (0, 0, 0)), (btn_skins_rect.x + 10, btn_skins_rect.y + 10))

            # 彈出提示繪製
            for sprite in all_sprites: screen.blit(sprite.image, sprite.rect)

        elif game_state == "PLAYING":
            pygame.draw.rect(screen, t_curr["bg_color"], (5, 5, 840, 85), border_radius=12)
            pygame.draw.rect(screen, t_curr["secondary_color"], (5, 5, 840, 85), width=2, border_radius=12)
            
            for idx, c_surf in enumerate(nano_cards[:4]): screen.blit(c_surf, (105 + idx * 60, 8))
            screen.blit(shovel_card_img, (SHOVEL_RECT.x, SHOVEL_RECT.y))
            
            sun_txt = font_bold.render(f"{sun_num}", True, (0, 255, 200))
            screen.blit(sun_txt, (54 - sun_txt.get_width() // 2, 52))

            # 🔒 戰鬥中賽季切換按鈕
            s_btn_color = t_curr["primary_color"] if is_admin_mode else (80, 80, 90)
            pygame.draw.rect(screen, s_btn_color, btn_season_rect, border_radius=8)
            pygame.draw.rect(screen, t_curr["secondary_color"], btn_season_rect, width=2, border_radius=8)
            s_btn_txt = font_bold.render(f"S1/S2: {CURRENT_SEASON} " + ("" if is_admin_mode else "🔒"), True, (0, 0, 0) if is_admin_mode else (180, 180, 180))
            screen.blit(s_btn_txt, (btn_season_rect.centerx - s_btn_txt.get_width() // 2, btn_season_rect.centery - s_btn_txt.get_height() // 2))

            if drag: pygame.draw.circle(screen, (0, 255, 200, 150), plant_pos, 25)
            elif shovel_drag: screen.blit(shovel_card_img, (plant_pos[0] - 25, plant_pos[1] - 35))

            for sprite in all_sprites: screen.blit(sprite.image, sprite.rect)

        elif game_state in ["GAME_OVER", "VICTORY"]:
            over_surf = pygame.Surface((w, h), pygame.SRCALPHA); over_surf.fill((0, 0, 0, 190)); screen.blit(over_surf, (0, 0))
            box = pygame.Rect(w // 2 - 220, h // 2 - 100, 440, 200)
            is_go = game_state == "GAME_OVER"
            draw_glass_card(screen, box, (255, 50, 50) if is_go else (0, 255, 100), (15, 25, 45, 240))
            txt_str = "THE ZOMBIES ATE YOUR BRAINS!" if is_go else "STAGE CLEARED!"
            title_t = font_large.render(txt_str, True, (255, 80, 80) if is_go else (0, 255, 150))
            screen.blit(title_t, (w // 2 - title_t.get_width() // 2, h // 2 - 50))

        pygame.display.flip()
        clock.tick(60)
        await asyncio.sleep(0)

if __name__ == "__main__":
    asyncio.run(main())