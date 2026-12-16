"""Level layout, collectibles (Money / Health), backgrounds, tiles, and chapter bosses."""

import math
import pygame

from boss import OrzelBoss
from boss_kamil import KamilDestinyBoss
from boss_masuj import MasujBoss
from config import COL_CYAN, COL_GOLD, COL_GREEN, LEVELS, SCREEN_H, SCREEN_W, TILE_SIZE
from enemy import StaraBaba
from enemy_beach import Menel, Mewa
from enemy_club import PunkBrawler, PunkMolotov, PunkRunner


class Collectible:
    """Money ('Mocny Full', +1) and Health ('Snajper Wiśniowy') pickups."""

    def __init__(self, kind, x, y, vx=0.0, vy=0.0, gravity=0.0):
        self.kind = kind  # "money" or "health"
        self.x = float(x)
        self.y = float(y)
        self.base_y = float(y)
        self.vx = float(vx)
        self.vy = float(vy)
        self.gravity = gravity
        self.age = 0.0
        self.collected = False
        self.rect = pygame.Rect(int(x - 16), int(y - 22), 32, 44)

    def update(self, dt, solid_rects, oneway_rects):
        self.age += dt
        if self.gravity > 0:
            self.vy += self.gravity * dt
            self.x += self.vx * dt
            self.y += self.vy * dt
            self.vx *= 0.94
            self.rect.center = (int(self.x), int(self.y))
            for block in solid_rects + oneway_rects:
                if self.vy > 0 and self.rect.colliderect(block):
                    self.rect.bottom = block.top
                    self.y = float(self.rect.centery)
                    self.base_y = self.y
                    self.vy = 0.0
                    self.vx = 0.0
                    self.gravity = 0.0
                    break
        else:
            bob = math.sin(self.age * 4.5) * 4.0
            self.rect.center = (int(self.x), int(self.base_y + bob))

    def draw(self, surface, assets, cam_x, cam_y):
        icon = assets.icons[self.kind]
        px = self.rect.centerx - icon.get_width() // 2 - int(cam_x)
        py = self.rect.centery - icon.get_height() // 2 - int(cam_y)
        surface.blit(icon, (px, py))


class CollectibleManager:
    def __init__(self):
        self.items = []

    def add_static(self, kind, x, y):
        self.items.append(Collectible(kind, x, y))

    def spawn_drop(self, kind, x, y, vx=0.0, vy=-260.0):
        self.items.append(Collectible(kind, x, y, vx=vx, vy=vy, gravity=980.0))

    def update(self, dt, player, solid_rects, oneway_rects, audio, effects):
        for item in self.items:
            item.update(dt, solid_rects, oneway_rects)
            if not item.collected and player.alive and item.rect.colliderect(player.rect):
                item.collected = True
                if item.kind == "money":
                    player.money += 1
                    effects.spawn_burst(item.rect.centerx, item.rect.centery, COL_GOLD, count=8, speed=150)
                    effects.add_text(item.rect.centerx, item.rect.top - 8, "+1 MONEY", COL_GOLD, size=18)
                    audio.play("coin")
                else:
                    healed = player.heal(35)
                    txt = f"+{healed} HP" if healed > 0 else "FULL HP!"
                    effects.spawn_burst(item.rect.centerx, item.rect.centery, COL_GREEN, count=10, speed=160)
                    effects.add_text(item.rect.centerx, item.rect.top - 8, txt, COL_GREEN, size=18)
                    audio.play("heal")
        self.items = [it for it in self.items if not it.collected]

    def draw(self, surface, assets, cam_x, cam_y):
        for item in self.items:
            item.draw(surface, assets, cam_x, cam_y)


class Level:
    """Multi-chapter level loader supporting 'szopa' (Ch 1), 'plaza' (Ch 2), and 'klub' (Ch 3)."""

    WORLD_HEIGHT = SCREEN_H
    FLOOR_Y = 624

    def __init__(self, level_id="szopa"):
        self.level_id = level_id
        self.cfg = LEVELS[level_id]
        self.solid_tiles = []
        self.oneway_tiles = []
        self.solid_rects = []
        self.oneway_rects = []
        self.gate_closed = False
        self.water_phase = 0.0

        self.enemies = []
        self.collectibles = CollectibleManager()
        self.spawn_point = (120, self.FLOOR_Y)

        if level_id == "klub":
            self.WORLD_WIDTH = 7200
            self.ARENA_LEFT = 5856
            self.ARENA_RIGHT = 7152
            self.boss = KamilDestinyBoss(6860, self.FLOOR_Y, self.ARENA_LEFT, self.ARENA_RIGHT)
            self._build_klub_geometry()
            self._populate_klub_entities()
        elif level_id == "plaza":
            self.WORLD_WIDTH = 5040
            self.ARENA_LEFT = 3744
            self.ARENA_RIGHT = 4992
            self.boss = MasujBoss(4760, self.FLOOR_Y, self.ARENA_LEFT, self.ARENA_RIGHT)
            self._build_plaza_geometry()
            self._populate_plaza_entities()
        else:
            self.WORLD_WIDTH = 4560
            self.ARENA_LEFT = 3264
            self.ARENA_RIGHT = 4512
            self.boss = OrzelBoss(4160, self.FLOOR_Y, self.ARENA_LEFT, self.ARENA_RIGHT)
            self._build_szopa_geometry()
            self._populate_szopa_entities()

        self.gate_rect = pygame.Rect(self.ARENA_LEFT - 24, 0, 24, self.FLOOR_Y)
        self.refresh_collision_lists()

    def _add_ground_span(self, col_start, col_end, top_row=13, tile_name="ground_top", fill_name="ground_fill"):
        for c in range(col_start, col_end):
            x = c * TILE_SIZE
            top_y = top_row * TILE_SIZE
            r_top = pygame.Rect(x, top_y, TILE_SIZE, TILE_SIZE)
            self.solid_tiles.append((r_top, tile_name))
            r_fill = pygame.Rect(x, top_y + TILE_SIZE, TILE_SIZE, TILE_SIZE)
            self.solid_tiles.append((r_fill, fill_name))

    def _add_crates(self, col, bottom_row, count_up=1, tile_name="crate"):
        for i in range(count_up):
            r = pygame.Rect(col * TILE_SIZE, (bottom_row - 1 - i) * TILE_SIZE, TILE_SIZE, TILE_SIZE)
            self.solid_tiles.append((r, tile_name))

    def _add_platform(self, x, y, tile_count, tile_name="wood_platform"):
        for i in range(tile_count):
            r = pygame.Rect(x + i * TILE_SIZE, y, TILE_SIZE, 24)
            self.oneway_tiles.append((r, tile_name))

    def _build_szopa_geometry(self):
        self.left_wall = pygame.Rect(-24, 0, 24, SCREEN_H + 100)
        self.right_wall = pygame.Rect(self.ARENA_RIGHT, 0, 24, SCREEN_H + 100)

        self._add_ground_span(0, 18)
        self._add_ground_span(20, 34)
        self._add_ground_span(36, 48)
        self._add_ground_span(50, 66)
        self._add_ground_span(68, 94, tile_name="arena_floor", fill_name="arena_floor")

        self._add_crates(8, 13, 1)
        self._add_crates(16, 13, 2)
        self._add_crates(28, 13, 1)
        self._add_crates(44, 13, 2)
        self._add_crates(63, 13, 1)

        self._add_platform(288, 518, 4, "wood_platform")
        self._add_platform(540, 420, 4, "roof_platform")
        self._add_platform(830, 522, 3, "wood_platform")

        self._add_platform(1080, 516, 5, "wood_platform")
        self._add_platform(1320, 416, 4, "roof_platform")
        self._add_platform(1590, 524, 3, "wood_platform")

        self._add_platform(1820, 516, 5, "roof_platform")
        self._add_platform(2040, 414, 4, "wood_platform")
        self._add_platform(2260, 522, 3, "wood_platform")

        self._add_platform(2520, 514, 5, "wood_platform")
        self._add_platform(2760, 416, 5, "roof_platform")
        self._add_platform(3030, 518, 4, "wood_platform")

        # Eagle Arena platforms
        self._add_platform(3420, 514, 5, "wood_platform")
        self._add_platform(4116, 514, 5, "wood_platform")
        self._add_platform(3768, 418, 5, "roof_platform")

    def _populate_szopa_entities(self):
        self.enemies = [
            StaraBaba(620, self.FLOOR_Y),
            StaraBaba(1160, 516),
            StaraBaba(1380, self.FLOOR_Y, drops_health=True),
            StaraBaba(1890, 516),
            StaraBaba(2120, self.FLOOR_Y),
            StaraBaba(2600, 514, drops_health=True),
            StaraBaba(2760, self.FLOOR_Y),
            StaraBaba(2880, 416),
            StaraBaba(3080, self.FLOOR_Y),
        ]

        money_coords = [
            (320, 478), (370, 478), (420, 478),
            (600, 380), (650, 380),
            (890, 480),
            (1130, 476), (1200, 476),
            (1380, 374), (1440, 374),
            (1655, 482),
            (1880, 476), (1950, 476),
            (2100, 374), (2160, 374),
            (2330, 480),
            (2580, 474), (2650, 474),
            (2830, 374), (2900, 374),
            (3090, 478), (3150, 478),
        ]
        for mx, my in money_coords:
            self.collectibles.add_static("money", mx, my)
        for hx, hy in ((690, 380), (2200, 374), (3140, 586)):
            self.collectibles.add_static("health", hx, hy)

    def _build_plaza_geometry(self):
        self.left_wall = pygame.Rect(-24, 0, 24, SCREEN_H + 100)
        self.right_wall = pygame.Rect(self.ARENA_RIGHT, 0, 24, SCREEN_H + 100)

        # Sandy Baltic beach islands separated by sea-water gaps requiring platform jumps
        self._add_ground_span(0, 16, tile_name="sand_top", fill_name="sand_fill")       # 0..768
        self._add_ground_span(27, 41, tile_name="sand_top", fill_name="sand_fill")      # 1296..1968
        self._add_ground_span(52, 66, tile_name="sand_top", fill_name="sand_fill")      # 2496..3168
        self._add_ground_span(78, 104, tile_name="breakwater_floor", fill_name="breakwater_floor")  # 3744..4992 Arena

        # Cooler crates on sandy dunes
        self._add_crates(7, 13, 1, "cooler_crate")
        self._add_crates(34, 13, 1, "cooler_crate")
        self._add_crates(38, 13, 2, "cooler_crate")
        self._add_crates(63, 13, 1, "cooler_crate")

        # Zone 1 platforms
        self._add_platform(220, 524, 4, "parawan_platform")
        self._add_platform(480, 424, 4, "pier_platform")

        # Sea Gap 1: Molo pier hops (max Mati jump-safe steps)
        self._add_platform(820, 558, 3, "pier_platform")
        self._add_platform(1048, 496, 3, "parawan_platform")

        # Zone 2 platforms
        self._add_platform(1380, 520, 4, "pier_platform")
        self._add_platform(1610, 426, 4, "parawan_platform")

        # Sea Gap 2: Elevated piers
        self._add_platform(2030, 548, 3, "pier_platform")
        self._add_platform(2250, 466, 3, "parawan_platform")

        # Zone 3 platforms
        self._add_platform(2580, 518, 4, "pier_platform")
        self._add_platform(2820, 418, 5, "parawan_platform")

        # Sea Gap 3: Narrower pier gauntlet before Masuj's Tent Arena!
        self._add_platform(3236, 566, 2, "pier_platform")
        self._add_platform(3416, 496, 2, "parawan_platform")
        self._add_platform(3596, 550, 2, "pier_platform")

        # Breakwater Arena platforms (crucial for escaping Prometheus ground fire!)
        self._add_platform(3860, 522, 5, "pier_platform")
        self._add_platform(4380, 522, 5, "pier_platform")
        self._add_platform(4120, 424, 5, "parawan_platform")

    def _populate_plaza_entities(self):
        self.enemies = [
            Menel(560, self.FLOOR_Y),
            Mewa(880, 250, patrol_span=170),
            Mewa(1140, 220, patrol_span=150, drops_health=True),
            Menel(1480, 520),
            Menel(1740, self.FLOOR_Y, drops_health=True),
            Mewa(1960, 240, patrol_span=180),
            Mewa(2280, 210, patrol_span=160),
            Menel(2680, self.FLOOR_Y),
            Menel(2920, 418, drops_health=True),
            Mewa(3120, 230, patrol_span=180),
            Mewa(3480, 200, patrol_span=160),
            Menel(3040, self.FLOOR_Y),
        ]

        money_coords = [
            (260, 484), (320, 484), (520, 384), (580, 384),
            (870, 518), (920, 518), (1100, 456), (1150, 456),
            (1420, 480), (1490, 480), (1660, 386), (1730, 386),
            (2080, 508), (2130, 508), (2300, 426), (2350, 426),
            (2640, 478), (2710, 478), (2880, 378), (2960, 378),
            (3270, 526), (3450, 456), (3630, 510),
        ]
        for mx, my in money_coords:
            self.collectibles.add_static("money", mx, my)
        for hx, hy in ((620, 384), (1760, 386), (2990, 378), (3640, 510)):
            self.collectibles.add_static("health", hx, hy)

    def _build_klub_geometry(self):
        self.left_wall = pygame.Rect(-24, 0, 24, SCREEN_H + 100)
        self.right_wall = pygame.Rect(self.ARENA_RIGHT, 0, 24, SCREEN_H + 100)

        # Longest level of all (WORLD_WIDTH=7200): 4 club combat sections + subwoofer pits -> Kamil Destiny Stage!
        self._add_ground_span(0, 30, tile_name="club_floor_top", fill_name="club_floor_fill")       # 0..1440
        self._add_ground_span(36, 58, tile_name="club_floor_top", fill_name="club_floor_fill")      # 1728..2784
        self._add_ground_span(66, 93, tile_name="club_floor_top", fill_name="club_floor_fill")      # 3168..4464
        self._add_ground_span(102, 122, tile_name="club_floor_top", fill_name="club_floor_fill")    # 4896..5856
        self._add_ground_span(122, 149, tile_name="club_stage_floor", fill_name="club_floor_fill")  # 5856..7152 Stage Arena

        # Solid Marshall/flight-case amp obstacles across the club floor
        for col, h_cnt in ((9, 1), (20, 2), (28, 1), (44, 1), (54, 2), (73, 1), (82, 2), (90, 1), (109, 2)):
            self._add_crates(col, 13, h_cnt, "club_amp_crate")

        # Zone 1: Wejście i Barykadki Klubowe (x=0..1440)
        self._add_platform(240, 520, 4, "club_amp_platform")
        self._add_platform(500, 422, 4, "club_truss")
        self._add_platform(800, 516, 4, "club_amp_platform")
        self._add_platform(1080, 424, 4, "club_truss")

        # Pit 1: Bass Subwoofer Gap (1440..1728)
        self._add_platform(1456, 556, 3, "club_truss")
        self._add_platform(1636, 492, 2, "club_truss")

        # Zone 2: Parkiet Pogo & Bar (x=1728..2784)
        self._add_platform(1840, 518, 5, "club_amp_platform")
        self._add_platform(2120, 420, 5, "club_truss")
        self._add_platform(2420, 514, 4, "club_amp_platform")

        # Pit 2: Lighting Rig Gap (2784..3168)
        self._add_platform(2808, 550, 3, "club_truss")
        self._add_platform(2996, 476, 3, "club_truss")

        # Zone 3: Zaplecze & Magazyn Wzmacniaczy (x=3168..4464)
        self._add_platform(3260, 516, 4, "club_amp_platform")
        self._add_platform(3510, 418, 4, "club_truss")
        self._add_platform(3780, 518, 5, "club_amp_platform")
        self._add_platform(4040, 418, 5, "club_truss")
        self._add_platform(4300, 518, 3, "club_amp_platform")

        # Pit 3: Rampa Koncertowa Gap (4464..4896)
        self._add_platform(4488, 554, 2, "club_truss")
        self._add_platform(4648, 482, 2, "club_truss")
        self._add_platform(4798, 546, 2, "club_truss")

        # Zone 4: Przedscenie — Ostatnia Linia Punków (x=4896..5856)
        self._add_platform(4980, 516, 4, "club_amp_platform")
        self._add_platform(5260, 420, 4, "club_truss")
        self._add_platform(5540, 516, 4, "club_amp_platform")

        # Final Stage Arena Platforms (Kamil Destiny boss fight!)
        self._add_platform(5976, 516, 5, "club_amp_platform")
        self._add_platform(6528, 516, 5, "club_amp_platform")
        self._add_platform(6252, 418, 5, "club_truss")

    def _populate_klub_entities(self):
        self.enemies = [
            # Zone 1
            PunkRunner(540, self.FLOOR_Y),
            PunkBrawler(880, self.FLOOR_Y),
            PunkMolotov(1160, 424),
            # Zone 2
            PunkRunner(1920, self.FLOOR_Y),
            PunkMolotov(2200, 420, drops_health=True),
            PunkBrawler(2440, self.FLOOR_Y),
            PunkRunner(2500, 514),
            # Zone 3
            PunkBrawler(3340, self.FLOOR_Y),
            PunkMolotov(3580, 418),
            PunkRunner(3860, self.FLOOR_Y),
            PunkRunner(3900, 518),
            PunkMolotov(4140, 418, drops_health=True),
            PunkBrawler(4320, self.FLOOR_Y),
            # Zone 4
            PunkRunner(5060, self.FLOOR_Y),
            PunkMolotov(5320, 420),
            PunkBrawler(5480, self.FLOOR_Y, drops_health=True),
            PunkRunner(5620, 516),
        ]

        money_coords = [
            (280, 480), (340, 480), (540, 382), (600, 382), (860, 476), (1140, 384),
            (1500, 516), (1665, 452),
            (1900, 478), (1970, 478), (2180, 380), (2250, 380), (2490, 474),
            (2860, 510), (3050, 436),
            (3320, 476), (3570, 378), (3840, 478), (3920, 478), (4100, 378), (4180, 378), (4350, 478),
            (4520, 514), (4680, 442), (4830, 506),
            (5040, 476), (5320, 380), (5600, 476), (5660, 476),
        ]
        for mx, my in money_coords:
            self.collectibles.add_static("money", mx, my)
        for hx, hy in ((650, 382), (2290, 380), (3620, 378), (4840, 506), (5760, 586)):
            self.collectibles.add_static("health", hx, hy)

    def refresh_collision_lists(self):
        self.solid_rects = [r for r, _ in self.solid_tiles] + [self.left_wall, self.right_wall]
        if self.gate_closed:
            self.solid_rects.append(self.gate_rect)
        self.oneway_rects = [r for r, _ in self.oneway_tiles]

    def close_boss_gate(self):
        if not self.gate_closed:
            self.gate_closed = True
            self.refresh_collision_lists()

    def draw_background(self, surface, assets, cam_x):
        bg = assets.get_background(self.cfg["bg_key"])
        bg_w = bg.get_width()
        parallax_x = int(cam_x * 0.28) % bg_w
        surface.blit(bg, (-parallax_x, 0))
        if bg_w - parallax_x < SCREEN_W:
            surface.blit(bg, (bg_w - parallax_x, 0))

        tint = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        tint.fill((12, 16, 22, 28))
        surface.blit(tint, (0, 0))

    def draw_tiles(self, surface, assets, cam_x, cam_y):
        if self.level_id == "plaza":
            # Shimmering Baltic Sea waves along lower sea level across all gaps
            sea_y = self.FLOOR_Y + 26
            sea_rect = pygame.Rect(0, sea_y - int(cam_y), SCREEN_W, SCREEN_H - sea_y + int(cam_y) + 20)
            pygame.draw.rect(surface, (28, 92, 134), sea_rect)
            t = pygame.time.get_ticks() * 0.004
            for x in range(0, SCREEN_W + 48, 48):
                wy = sea_y + 4 + int(math.sin(t + (x + cam_x) * 0.04) * 4) - int(cam_y)
                pygame.draw.line(surface, (118, 206, 232), (x, wy), (x + 28, wy), 3)
        elif self.level_id == "klub":
            # Neon rock-club basement pit glow tucked cleanly below concrete floor depth
            pit_y = self.FLOOR_Y + 46
            pit_rect = pygame.Rect(0, pit_y - int(cam_y), SCREEN_W, SCREEN_H - pit_y + int(cam_y) + 20)
            pygame.draw.rect(surface, (36, 16, 28), pit_rect)
            t = pygame.time.get_ticks() * 0.006
            for x in range(0, SCREEN_W + 64, 64):
                glow_col = (218, 42, 62) if int((x + cam_x * 0.2) // 64) % 2 == 0 else (238, 174, 48)
                wy = pit_y + 10 + int(math.sin(t + (x + cam_x) * 0.05) * 3) - int(cam_y)
                pygame.draw.line(surface, glow_col, (x + 4, wy), (x + 44, wy), 3)

        view = pygame.Rect(int(cam_x) - 64, int(cam_y) - 64, SCREEN_W + 128, SCREEN_H + 128)
        for rect, name in self.solid_tiles:
            if rect.colliderect(view):
                surface.blit(assets.tiles[name], (rect.x - int(cam_x), rect.y - int(cam_y)))
        for rect, name in self.oneway_tiles:
            if rect.colliderect(view):
                surface.blit(assets.tiles[name], (rect.x - int(cam_x), rect.y - int(cam_y)))

        if self.gate_closed:
            gx = self.gate_rect.x - int(cam_x)
            pygame.draw.rect(surface, (62, 68, 78), (gx, 0, self.gate_rect.width, self.FLOOR_Y))
            for bar_y in range(24, self.FLOOR_Y, 48):
                pygame.draw.rect(surface, (112, 122, 138), (gx + 4, bar_y, 16, 26))
        else:
            sx = self.ARENA_LEFT - 135 - int(cam_x)
            if -160 < sx < SCREEN_W + 60:
                sy = self.FLOOR_Y - 76 - int(cam_y)
                font = assets.get_font(15, bold=True)
                lbl_txt = (
                    "SCENA BOSA ->"
                    if self.level_id == "klub"
                    else ("NAMIOT BOSA ->" if self.level_id == "plaza" else "BOSS ->")
                )
                lbl = font.render(lbl_txt, True, COL_GOLD)
                bw = lbl.get_width() + 26
                bx = sx - bw // 2 + 31
                pygame.draw.rect(surface, (108, 72, 42), (sx + 26, sy + 28, 10, 48))
                pygame.draw.rect(surface, (148, 102, 58), (bx, sy, bw, 34), border_radius=4)
                pygame.draw.rect(surface, (42, 26, 14), (bx, sy, bw, 34), 2, border_radius=4)
                surface.blit(lbl, (bx + 13, sy + 7))

        if self.boss.active:
            font = assets.get_font(16, bold=True)
            if self.level_id == "klub" or getattr(self.boss, "is_kamil", False):
                arena_title = "FINAŁOWA SCENA: KAMIL DESTINY"
            elif self.level_id == "plaza":
                arena_title = "ARENA PLAŻOWA: NAMIOT MASUJA"
            else:
                arena_title = "ARENA ORŁA W JEANSACH"
            tag = font.render(arena_title, True, COL_CYAN)
            surface.blit(tag, (SCREEN_W // 2 - tag.get_width() // 2, 18))
