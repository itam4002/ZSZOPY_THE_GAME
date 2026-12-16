"""Asset loading and sprite animation caching."""

import os
import pygame

from config import CHARACTERS, SCREEN_H, TEKSTURY_DIR


class AssetStore:
    """Loads sprites, tiles, blurred background, icons, and fonts."""

    def __init__(self):
        self.animations = {}
        self.flipped_animations = {}
        self.portraits = {}
        self.tiles = {}
        self.icons = {}
        self.explosion_frames = []
        self.backgrounds = {}
        self.background = None
        self.fonts = {}
        self._load_all()

    def _load_img(self, *parts):
        path = os.path.join(TEKSTURY_DIR, *parts)
        return pygame.image.load(path).convert_alpha()

    def _load_anim_group(self, folder, states, prefix=""):
        normal = {}
        flipped = {}
        for state, count in states.items():
            frames = []
            flipped_frames = []
            for idx in range(count):
                img = self._load_img(folder, f"{prefix}{state}_{idx}.png")
                frames.append(img)
                flipped_frames.append(pygame.transform.flip(img, True, False))
            normal[state] = frames
            flipped[state] = flipped_frames
        return normal, flipped

    def _load_all(self):
        player_states = {
            "idle": 24,
            "run": 24,
            "jump": 24,
            "crouch": 24,
            "attack_n": 24,
            "attack_m": 24,
            "hurt": 24,
            "death": 24,
        }
        for key, cfg in CHARACTERS.items():
            folder = cfg["folder"]
            n, f = self._load_anim_group(folder, player_states)
            self.animations[key] = n
            self.flipped_animations[key] = f
            self.portraits[key] = self._load_img(folder, "portrait.png")

        buddha_states = {
            "idle": 24,
            "run": 24,
            "jump": 24,
            "crouch": 24,
            "attack_n": 24,
            "attack_m": 24,
        }
        n, f = self._load_anim_group("Bartek", {k: v for k, v in buddha_states.items()}, prefix="buddha_")
        self.animations["bartek_buddha"] = n
        self.flipped_animations["bartek_buddha"] = f

        n, f = self._load_anim_group("Tomek", player_states, prefix="viking_")
        self.animations["tomek_viking"] = n
        self.flipped_animations["tomek_viking"] = f

        n, f = self._load_anim_group("Mati", player_states, prefix="hippie_")
        self.animations["mati_hippie"] = n
        self.flipped_animations["mati_hippie"] = f

        n, f = self._load_anim_group("Wiciu", player_states, prefix="batman_")
        self.animations["wiciu_batman"] = n
        self.flipped_animations["wiciu_batman"] = f

        baba_states = {
            "idle": 24,
            "walk": 24,
            "attack_cane": 24,
            "attack_insult": 24,
            "hurt": 24,
            "death": 24,
        }
        n, f = self._load_anim_group("Enemy", baba_states)
        self.animations["enemy"] = n
        self.flipped_animations["enemy"] = f

        mewa_states = {
            "fly": 24,
            "poop": 24,
            "hurt": 24,
            "death": 24,
        }
        n, f = self._load_anim_group("EnemyMewa", mewa_states)
        n["idle"] = n["fly"]
        f["idle"] = f["fly"]
        self.animations["mewa"] = n
        self.flipped_animations["mewa"] = f

        menel_states = {
            "idle": 24,
            "walk": 24,
            "attack_bottle": 24,
            "attack_throw": 24,
            "hurt": 24,
            "death": 24,
        }
        n, f = self._load_anim_group("EnemyMenel", menel_states)
        self.animations["menel"] = n
        self.flipped_animations["menel"] = f

        boss_states = {
            "idle": 24,
            "walk": 24,
            "fly": 24,
            "dive": 24,
            "attack_jeans": 24,
            "attack_lut": 24,
            "hurt": 24,
            "death": 24,
        }
        n, f = self._load_anim_group("Boss", boss_states)
        self.animations["boss"] = n
        self.flipped_animations["boss"] = f

        masuj_states = {
            "idle": 24,
            "walk": 24,
            "tent_exit": 24,
            "attack_szlug": 24,
            "attack_booze": 24,
            "attack_charge": 24,
            "prometeusz": 24,
            "hurt": 24,
            "death": 24,
        }
        n, f = self._load_anim_group("BossMasuj", masuj_states)
        self.animations["boss_masuj"] = n
        self.flipped_animations["boss_masuj"] = f

        kamil_states = {
            "idle": 24,
            "walk": 24,
            "rush": 24,
            "intro": 24,
            "attack_thunder": 24,
            "attack_bandana": 24,
            "hurt": 24,
            "death": 24,
        }
        n, f = self._load_anim_group("BossKamil", kamil_states)
        self.animations["boss_kamil"] = n
        self.flipped_animations["boss_kamil"] = f
        self.portraits["boss_kamil"] = self._load_img("BossKamil", "portrait.png")

        # Level 3 Rock-Punk Club enemies (3 Punks x 24 distinct sprites per action)
        punk_runner_states = {
            "idle": 24,
            "walk": 24,
            "rush": 24,
            "attack_bat": 24,
            "hurt": 24,
            "death": 24,
        }
        n, f = self._load_anim_group("EnemyPunkRunner", punk_runner_states)
        self.animations["punk_runner"] = n
        self.flipped_animations["punk_runner"] = f

        punk_brawler_states = {
            "idle": 24,
            "walk": 24,
            "attack_melee": 24,
            "attack_throw": 24,
            "hurt": 24,
            "death": 24,
        }
        n, f = self._load_anim_group("EnemyPunkBrawler", punk_brawler_states)
        self.animations["punk_brawler"] = n
        self.flipped_animations["punk_brawler"] = f

        punk_molotov_states = {
            "idle": 24,
            "walk": 24,
            "attack_throw": 24,
            "attack_melee": 24,
            "hurt": 24,
            "death": 24,
        }
        n, f = self._load_anim_group("EnemyPunkMolotov", punk_molotov_states)
        self.animations["punk_molotov"] = n
        self.flipped_animations["punk_molotov"] = f

        self.icons["molotov"] = self._load_img("EnemyPunkMolotov", "molotov_proj.png")
        self.explosion_frames = [self._load_img("EnemyPunkMolotov", f"explosion_{k}.png") for k in range(8)]

        # Collectibles, projectiles & HUD icons
        self.icons["money"] = self._load_img("Points", "Money_clean.png")
        self.icons["health"] = self._load_img("Points", "Health_clean.png")
        self.icons["bitcoin"] = self._load_img("Karol", "bitcoin.png")
        self.icons["dzem_lp"] = self._load_img("Mati", "dzem_lp.png")
        self.icons["minionek"] = self._load_img("Wiciu", "minionek.png")
        self.icons["tent"] = self._load_img("BossMasuj", "tent.png")
        self.icons["money_hud"] = pygame.transform.smoothscale(self.icons["money"], (24, 34))
        self.icons["health_hud"] = pygame.transform.smoothscale(self.icons["health"], (22, 34))

        # Blurred backgrounds per level
        for bg_key, filename in (
            ("szopa", "Szopa_Background_blurred.png"),
            ("plaza", "Plaza_Background_blurred.png"),
            ("klub", "Klub_Background_blurred.png"),
        ):
            bg = self._load_img("Background", filename)
            if bg.get_height() != SCREEN_H:
                w = int(bg.get_width() * (SCREEN_H / bg.get_height()))
                bg = pygame.transform.smoothscale(bg, (w, SCREEN_H))
            self.backgrounds[bg_key] = bg
        self.background = self.backgrounds["szopa"]

        # Platform tiles
        for tile_name in (
            "ground_top",
            "ground_fill",
            "wood_platform",
            "roof_platform",
            "crate",
            "arena_floor",
            "sand_top",
            "sand_fill",
            "pier_platform",
            "parawan_platform",
            "cooler_crate",
            "breakwater_floor",
            "club_floor_top",
            "club_floor_fill",
            "club_truss",
            "club_amp_platform",
            "club_amp_crate",
            "club_stage_floor",
        ):
            self.tiles[tile_name] = self._load_img("Tiles", f"{tile_name}.png")

    def get_background(self, key="szopa"):
        return self.backgrounds.get(key, self.background)

    def get_frame(self, entity_key, state, index, facing_right=True):
        bank = self.animations if facing_right else self.flipped_animations
        frames = bank[entity_key].get(state) or bank[entity_key]["idle"]
        return frames[index % len(frames)]

    def get_font(self, size, bold=True):
        key = (size, bold)
        if key not in self.fonts:
            font_path = pygame.font.match_font("menlo,monaco,couriernew,dejavusans,arial", bold=bold)
            if font_path:
                self.fonts[key] = pygame.font.Font(font_path, size)
            else:
                self.fonts[key] = pygame.font.SysFont(None, size, bold=bold)
        return self.fonts[key]
