"""Global configuration, paths, constants, and character definitions."""

import os
import sys

PLIKI_DIR = os.path.dirname(os.path.abspath(__file__))
if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
    ROOT_DIR = sys._MEIPASS
else:
    ROOT_DIR = os.path.dirname(PLIKI_DIR)
TEKSTURY_DIR = os.path.join(ROOT_DIR, "Tekstury")
AUDIO_DIR = os.path.join(ROOT_DIR, "Dzwieki")

SCREEN_W = 1280
SCREEN_H = 720
FPS = 60
TITLE = "ZSZOPY THE GAME"

TILE_SIZE = 48
GRAVITY = 1750.0
MAX_FALL_SPEED = 980.0

# Retro palette
COL_BG_DARK = (24, 28, 36)
COL_PANEL = (32, 38, 50)
COL_PANEL_BORDER = (96, 114, 138)
COL_GOLD = (255, 208, 64)
COL_WHITE = (244, 246, 250)
COL_MUTED = (168, 178, 194)
COL_RED = (232, 68, 72)
COL_GREEN = (78, 206, 108)
COL_DENIM = (74, 138, 224)
COL_CYAN = (104, 236, 255)

CHAR_ORDER = ("bartek", "tomek", "karol", "mati", "wiciu")

LEVEL_ORDER = ("szopa", "plaza", "klub")

LEVELS = {
    "szopa": {
        "id": "szopa",
        "name": "ROZDZIAŁ 1: SZOPA",
        "short_name": "1. SZOPA",
        "subtitle": "Stare Baby i Orzeł w Jeansie",
        "bg_key": "szopa",
        "boss_name": "ORZEŁ W JEANSIE",
    },
    "plaza": {
        "id": "plaza",
        "name": "ROZDZIAŁ 2: PLAŻA NAD BAŁTYKIEM",
        "short_name": "2. BAŁTYK",
        "subtitle": "Mewy, Menele, Molo i Boss Masuj",
        "bg_key": "plaza",
        "boss_name": "BOSS MASUJ",
    },
    "klub": {
        "id": "klub",
        "name": "ROZDZIAŁ 3: KLUB PUNKOWY",
        "short_name": "3. KLUB",
        "subtitle": "3 Punków i Finałowy Boss Kamil Destiny",
        "bg_key": "klub",
        "boss_name": "KAMIL DESTINY",
    },
}

CHARACTERS = {
    "bartek": {
        "id": "bartek",
        "name": "BARTEK",
        "role": "P1 - WOKALISTA",
        "folder": "Bartek",
        "width": 40,
        "stand_h": 76,
        "crouch_h": 48,
        "max_hp": 100,
        "speed": 345.0,
        "jump_speed": 735.0,
        "melee_name": "Cios Mikrofonem",
        "melee_damage": 20,
        "melee_cooldown": 0.26,
        "melee_range": 74,
        "special_name": "Wokalny Wrzask",
        "special_damage": 38,
        "special_cooldown": 0.85,
        "special_speed": 640.0,
        "special_proj_kind": "sonic",
        "accent": (255, 198, 68),
        "special_mode": {
            "name": "ZŁOTY BUDDA",
            "anim_key": "bartek_buddha",
            "max_charge": 100.0,
            "duration": 10.0,
            "melee_gain": 20.0,
            "special_gain": 28.0,
            "invulnerable": True,
            "damage_taken_mult": 0.0,
            "damage_dealt_mult": 1.0,
            "lifesteal": 0.0,
            "sfx": "buddha",
            "bubble": "OMMM... ZŁOTY BUDDA!",
            "bubble_bg": (255, 248, 200),
            "bubble_fg": (96, 56, 8),
            "aura_color": (255, 224, 96),
            "hud_tag": "NIETYKALNY",
            "special_proj_kind": None,
        },
        "desc": "Szybki wokalista! [B] Złoty Budda daje 10s nietykalności.",
    },
    "tomek": {
        "id": "tomek",
        "name": "TOMEK",
        "role": "P2 - BASISTA",
        "folder": "Tomek",
        "width": 40,
        "stand_h": 76,
        "crouch_h": 48,
        "max_hp": 125,
        "speed": 305.0,
        "jump_speed": 710.0,
        "melee_name": "Zamach Basem",
        "melee_damage": 28,
        "melee_cooldown": 0.32,
        "melee_range": 86,
        "special_name": "Basowy Piorun",
        "special_damage": 48,
        "special_cooldown": 1.00,
        "special_speed": 720.0,
        "special_proj_kind": "bass_bolt",
        "accent": (98, 196, 255),
        "special_mode": {
            "name": "WŚCIEKŁY WIKING",
            "anim_key": "tomek_viking",
            "max_charge": 100.0,
            "duration": 10.0,
            "melee_gain": 20.0,
            "special_gain": 28.0,
            "invulnerable": False,
            "damage_taken_mult": 0.90,
            "damage_dealt_mult": 2.0,
            "lifesteal": 0.05,
            "sfx": "viking",
            "bubble": "VALHALLA! SIEKIERA W DŁOŃ!",
            "bubble_bg": (255, 228, 224),
            "bubble_fg": (132, 18, 18),
            "aura_color": (236, 58, 52),
            "hud_tag": "2x DMG | +5% HP | -10% OBR.",
            "special_proj_kind": "viking_axe",
        },
        "desc": "Twardy basista! [B] Wiking: 2x DMG, +5% leczenia i -10% obr.",
    },
    "karol": {
        "id": "karol",
        "name": "KAROL",
        "role": "P3 - GITARZYSTA",
        "folder": "Karol",
        "width": 38,
        "stand_h": 64,
        "crouch_h": 42,
        "max_hp": 95,
        "speed": 355.0,
        "jump_speed": 730.0,
        "melee_name": "Cios Gitarą V",
        "melee_damage": 22,
        "melee_cooldown": 0.27,
        "melee_range": 78,
        "special_name": "Rzut Bitcoinem",
        "special_damage": 68,
        "special_cooldown": 1.05,
        "special_speed": 500.0,
        "special_proj_kind": "bitcoin",
        "accent": (245, 108, 92),
        "special_mode": {
            "name": "MEGA BITCOIN",
            "anim_key": None,
            "max_charge": 100.0,
            "duration": 0.0,
            "melee_gain": 22.0,
            "special_gain": 32.0,
            "invulnerable": False,
            "damage_taken_mult": 1.0,
            "damage_dealt_mult": 1.0,
            "lifesteal": 0.0,
            "cast_projectile": "mega_bitcoin",
            "cast_damage": 100,
            "cast_speed": 215.0,
            "sfx": "coin",
            "bubble": "HODL! MEGA BITCOIN 100 DMG!",
            "bubble_bg": (255, 244, 198),
            "bubble_fg": (138, 66, 8),
            "aura_color": (255, 198, 48),
            "hud_tag": "4x BITCOIN 100 DMG",
            "special_proj_kind": None,
        },
        "desc": "Najniższy z ekipy! [B] Rzut 4x większym Bitcoinem (100 obr.).",
    },
    "mati": {
        "id": "mati",
        "name": "MATI",
        "role": "P4 - GIT. RYTMICZNY",
        "folder": "Mati",
        "width": 46,
        "stand_h": 78,
        "crouch_h": 50,
        "max_hp": 160,
        "speed": 255.0,
        "jump_speed": 705.0,
        "melee_name": "Cios Gitarą",
        "melee_damage": 25,
        "melee_cooldown": 0.32,
        "melee_range": 84,
        "special_name": "Płyta Dżemu",
        "special_damage": 42,
        "special_cooldown": 0.95,
        "special_speed": 590.0,
        "special_proj_kind": "dzem_lp",
        "accent": (235, 146, 68),
        "special_mode": {
            "name": "HIPIS RYŚKA",
            "anim_key": "mati_hippie",
            "max_charge": 100.0,
            "duration": 10.0,
            "melee_gain": 20.0,
            "special_gain": 28.0,
            "invulnerable": False,
            "damage_taken_mult": 1.0,
            "damage_dealt_mult": 1.0,
            "lifesteal": 0.0,
            "regen_per_sec": 1.0,
            "post_slow_duration": 3.0,
            "post_slow_mult": 0.50,
            "rapid_syringes": True,
            "melee_cooldown_mult": 0.55,
            "special_cooldown_mult": 0.34,
            "paralyze_duration": 2.2,
            "sfx": "hippie",
            "bubble": "WEHIKUŁ CZASU! DWA STRZAŁY!",
            "bubble_bg": (234, 255, 224),
            "bubble_fg": (42, 92, 28),
            "aura_color": (132, 232, 118),
            "hud_tag": "+1 HP/s | PARALIŻ | -50% SPD 3s",
            "special_proj_kind": "syringe",
        },
        "desc": "Najwolniejszy z ekipy i najwięcej HP! Rzuca Dżemem. [B] Hipis + strzykawki.",
    },
    "wiciu": {
        "id": "wiciu",
        "name": "WICIU",
        "role": "P5 - PERKUSISTA",
        "folder": "Wiciu",
        "width": 38,
        "stand_h": 74,
        "crouch_h": 46,
        "max_hp": 105,
        "speed": 335.0,
        "jump_speed": 725.0,
        "melee_name": "Cios Pałeczkami",
        "melee_damage": 13,
        "melee_cooldown": 0.24,
        "melee_range": 108,
        "special_name": "Granat Minionek",
        "special_damage": 54,
        "special_cooldown": 1.05,
        "special_speed": 470.0,
        "special_proj_kind": "minion_grenade",
        "accent": (250, 218, 64),
        "special_mode": {
            "name": "BATMAN",
            "anim_key": "wiciu_batman",
            "max_charge": 100.0,
            "duration": 10.0,
            "melee_gain": 20.0,
            "special_gain": 28.0,
            "invulnerable": False,
            "damage_taken_mult": 0.50,
            "damage_dealt_mult": 1.0,
            "melee_damage_override": 30,
            "melee_range_override": 76,
            "special_damage_override": 52,
            "speed_mult": 1.30,
            "jump_mult": 1.16,
            "lifesteal": 0.0,
            "sfx": "batman",
            "bubble": None,
            "bubble_bg": (32, 38, 56),
            "bubble_fg": (255, 214, 58),
            "aura_color": (88, 134, 255),
            "hud_tag": "-50% OBR | +SKOK | +SPD | BATARANG",
            "special_proj_kind": "batarang",
        },
        "desc": "Perkusista z Minionkiem! Najdłuższy cios pałeczkami. [B] Batman.",
    },
}

# Censored Polish insults thrown by Stara Baba
BABA_INSULTS = [
    "K***A!",
    "JA PI**DOLĘ!",
    "SPI**DALAJ!",
    "CH*LERA!",
    "G**NO!",
    "PI**DOL SIĘ!",
    "@#$%&!",
    "ŁOBUZ J*BANY!",
]

# Boss dialogue callouts
BOSS_QUOTES = {
    "land": "ORZEŁ WYLĄDOWAŁ!",
    "jeans": [
        "KOCHAM JEANS!",
        "DENIM NA ZAWSZE!",
        "KOCHAM JEANS!",
    ],
    "lut": "ZIMNY LUT!",
    "taunt": "SZOPA JEST MOJA!",
}

MASUJ_QUOTES = {
    "intro": "Masuj? Masuj mi jaja?",
    "drunk": "Ale się najebałem",
    "prometheus": "Prometeusz cie ukarał",
}

KAMIL_QUOTES = {
    "matura": "Zaraz mam maturę, ale gram koncert!",
    "rap": "Jebać rap!",
    "acdc": "Kocham AC/DC!",
}
