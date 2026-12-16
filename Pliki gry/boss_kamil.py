"""Final Boss AI: KAMIL DESTINY — Lord of the Stage, AC/DC & Green Day Fanatic.

Abilities & Passive:
- Solo Gromu (Ranged): Thunderstruck riff firing a piercing shockwave + lightning beam
  from his cherry-red SG guitar headstock that pierces all ranged defenses.
- Smagnięcie Chustą (Melee): Lightning-fast close-range red paisley bandana whip strike
  that stuns the player ("wybija z głowy słuchanie czegokolwiek poza klasycznym rockiem").
- Furia Maturzysty (Passive): The lower his HP, the faster he plays — movement, windups,
  and attack cooldowns accelerate smoothly while a crackling aura of pure electricity
  rises around him.
Quotes:
- "Zaraz mam maturę, ale gram koncert!"
- "Jebać rap!"
- "Kocham AC/DC!"
"""

import math
import random
import pygame

from config import COL_CYAN, COL_GOLD, COL_RED, COL_WHITE, GRAVITY, KAMIL_QUOTES, MAX_FALL_SPEED
from physics import draw_anchored, move_and_collide
from projectiles import Projectile


class KamilDestinyBoss:
    """Final Boss Kamil Destiny with 24-fps chibi animations and Furia Maturzysty scaling."""

    WIDTH = 82
    HEIGHT = 130
    is_kamil = True

    def __init__(self, x, floor_y, arena_left, arena_right):
        self.arena_left = arena_left
        self.arena_right = arena_right
        self.floor_y = floor_y
        self.rect = pygame.Rect(int(x), int(floor_y - self.HEIGHT), self.WIDTH, self.HEIGHT)
        self.pos_x = float(self.rect.x)
        self.pos_y = float(self.rect.y)
        self.vx = 0.0
        self.vy = 0.0
        self.facing_right = False
        self.on_ground = True

        self.max_hp = 960
        self.hp = self.max_hp
        self.active = False
        self.alive = True
        self.defeated_done = False
        self.loot_dropped = False

        # States: waiting, intro, idle, solo_gromu, bandana_whip, stage_rush, death
        self.state = "waiting"
        self.state_timer = 0.0
        self.state_duration = 1.0
        self.hurt_timer = 0.0
        self.death_timer = 0.0
        self.anim_timer = 0.0
        self.slow_timer = 0.0
        self.aura_spark_cd = 0.0
        self.attack_cycle = 0
        self.shot_done = False
        self.second_bolt_done = False
        self.whip_struck = False
        self.rush_hit_cd = 0.0
        self.fury_milestone = 0  # 0 -> 1 (<=66% HP) -> 2 (<=33% HP)

    @property
    def fury_ratio(self):
        """0.0 at 100% HP -> 1.0 near 0% HP (Furia Maturzysty passive)."""
        if self.max_hp <= 0:
            return 0.0
        return max(0.0, min(1.0, 1.0 - (self.hp / float(self.max_hp))))

    @property
    def tempo_mult(self):
        """Attack & riff speed multiplier scaling smoothly from 1.0x up to ~1.95x at low HP."""
        return 1.0 + 0.95 * (self.fury_ratio ** 1.05)

    @property
    def is_invulnerable_phase(self):
        return self.state in ("waiting", "intro")

    def paralyze(self, duration, effects=None):
        """Syringes briefly slow Kamil without interrupting his rock concert."""
        if not self.alive or self.is_invulnerable_phase:
            return
        self.slow_timer = max(self.slow_timer, min(1.0, duration * 0.40))
        if effects:
            effects.add_text(self.rect.centerx, self.rect.top - 22, "SPOWOLNIONY!", (128, 244, 148), size=16)

    def _say(self, effects, text, bg=(255, 232, 224), border=(224, 38, 46), fg=(104, 14, 18), life=2.3):
        effects.add_bubble(
            self.rect.centerx,
            self.rect.top - 12,
            text,
            bg_color=bg,
            text_color=fg,
            border_color=border,
            life=life,
            replace=True,
            tag="boss",
        )

    def activate(self, audio, effects):
        if self.active:
            return
        self.active = True
        self.state = "intro"
        self.state_duration = 1.20
        self.state_timer = self.state_duration
        self.vx = 0.0
        audio.play("guitar_thunder")
        effects.trigger_shake(0.35, 9)
        self._say(effects, KAMIL_QUOTES["matura"], life=2.8)

    def take_damage(self, amount, knock_dir, audio, effects):
        if not self.alive or not self.active or self.is_invulnerable_phase:
            return False

        self.hp = max(0, self.hp - amount)
        self.hurt_timer = 0.16
        effects.spawn_burst(self.rect.centerx, self.rect.centery, (255, 196, 56), count=10, speed=220)
        effects.add_text(self.rect.centerx, self.rect.top - 12, f"-{amount}", COL_GOLD, size=22)
        audio.play("hit")

        if self.hp <= 0:
            self._finish_boss(audio, effects)
            return True

        # Furia Maturzysty milestones (66% & 33% HP) trigger electric burst & quote
        ratio = self.hp / float(self.max_hp)
        if self.fury_milestone < 1 and ratio <= 0.66:
            self.fury_milestone = 1
            audio.play("guitar_thunder")
            effects.trigger_shake(0.28, 8)
            effects.spawn_burst(self.rect.centerx, self.rect.centery, COL_GOLD, count=20, speed=250)
            self._say(effects, KAMIL_QUOTES["acdc"], bg=(255, 242, 206), border=(238, 52, 48), life=2.4)
        elif self.fury_milestone < 2 and ratio <= 0.33:
            self.fury_milestone = 2
            audio.play("guitar_thunder")
            effects.trigger_shake(0.38, 11)
            effects.spawn_burst(self.rect.centerx, self.rect.centery, COL_RED, count=26, speed=290)
            self._say(effects, KAMIL_QUOTES["matura"], bg=(255, 224, 214), border=COL_GOLD, life=2.6)
        return True

    def _finish_boss(self, audio, effects):
        self.hp = 0
        self.alive = False
        self.state = "death"
        self.death_timer = 0.0
        self.vx = 0.0
        self.vy = -140.0
        effects.trigger_shake(0.50, 13)
        audio.play("boss_roar")
        self._say(effects, KAMIL_QUOTES["acdc"], life=2.5)

    def _clamp_arena(self):
        if self.rect.left < self.arena_left + 18:
            self.rect.left = self.arena_left + 18
            self.pos_x = float(self.rect.x)
        if self.rect.right > self.arena_right - 18:
            self.rect.right = self.arena_right - 18
            self.pos_x = float(self.rect.x)

    def _fire_solo_gromu(self, player, projectiles, audio, effects, follow_up=False):
        """Spawn piercing Thunderstruck shockwave + lightning beam from SG headstock."""
        direction = 1 if self.facing_right else -1
        sx = self.rect.centerx + direction * 46
        sy = self.rect.top + 48
        spd_boost = 1.0 + 0.42 * self.fury_ratio

        # Aim slightly toward player elevation if player is on a platform
        dy_aim = max(-175.0, min(175.0, (player.rect.centery - sy) * 0.72))

        if not follow_up:
            # 1) Piercing sonic-thunder shockwave crescent
            projectiles.append(
                Projectile(
                    owner="enemy",
                    kind="thunder_wave",
                    x=sx,
                    y=sy + 6,
                    vx=direction * 500.0 * spd_boost,
                    vy=dy_aim * 0.45,
                    damage=22,
                    life=2.4,
                    pierce=99,
                    ignore_defense=True,
                )
            )
        # 2) High-velocity piercing AC/DC lightning bolt beam
        bolt_angles = (0.0, -0.18, 0.18) if (follow_up or self.fury_ratio >= 0.45) else (0.0, -0.14)
        for ang_off in bolt_angles:
            b_spd = 650.0 * spd_boost
            projectiles.append(
                Projectile(
                    owner="enemy",
                    kind="thunder_bolt",
                    x=sx + direction * 10,
                    y=sy,
                    vx=direction * b_spd * math.cos(ang_off),
                    vy=dy_aim + b_spd * math.sin(ang_off) * 0.55,
                    damage=18,
                    life=2.2,
                    pierce=99,
                    ignore_defense=True,
                )
            )
        audio.play("guitar_thunder")
        effects.trigger_shake(0.18, 7)
        effects.spawn_burst(sx, sy, COL_GOLD, count=12, speed=230)

    def _strike_bandana_whip(self, player, audio, effects):
        """Close-range crimson bandana whip attack that deals damage AND stuns the player."""
        audio.play("bandana_whip")
        direction = 1 if self.facing_right else -1
        reach = 136
        whip_box = pygame.Rect(
            self.rect.centerx if self.facing_right else self.rect.centerx - reach,
            self.rect.top + 14,
            reach,
            self.HEIGHT - 24,
        )
        tip_x = whip_box.right if self.facing_right else whip_box.left
        effects.spawn_burst(tip_x, self.rect.centery - 6, COL_RED, count=10, speed=210)
        if player.alive and whip_box.colliderect(player.rect):
            player.take_damage(20, direction, audio, effects)
            player.apply_stun(0.95, effects)

    def _choose_next_attack(self, player, audio, effects):
        dx = player.rect.centerx - self.rect.centerx
        abs_dx = abs(dx)
        self.facing_right = dx >= 0
        self.shot_done = False
        self.second_bolt_done = False
        self.whip_struck = False
        self.attack_cycle += 1

        # Speed scaling from Furia Maturzysty (attacks wind up & cycle faster as HP drops)
        speed_div = 1.0 + 0.70 * self.fury_ratio

        if abs_dx <= 148 and self.attack_cycle % 3 != 0:
            self.state = "bandana_whip"
            self.state_duration = max(0.32, 0.54 / speed_div)
            self.state_timer = self.state_duration
            self._say(effects, KAMIL_QUOTES["rap"], life=1.9)
        elif self.attack_cycle % 3 == 2:
            self.state = "stage_rush"
            self.state_duration = max(0.58, 0.92 / (1.0 + 0.35 * self.fury_ratio))
            self.state_timer = self.state_duration
            rush_spd = (330.0 + 135.0 * self.fury_ratio) * (0.58 if self.slow_timer > 0 else 1.0)
            self.vx = (1 if self.facing_right else -1) * rush_spd
            if self.on_ground and abs(player.rect.centery - self.rect.centery) > 70:
                self.vy = -590.0
                self.on_ground = False
            quote = KAMIL_QUOTES["rap"] if self.attack_cycle % 2 == 0 else KAMIL_QUOTES["matura"]
            self._say(effects, quote, life=2.0)
        else:
            self.state = "solo_gromu"
            self.state_duration = max(0.44, 0.78 / speed_div)
            self.state_timer = self.state_duration
            quote = KAMIL_QUOTES["acdc"] if self.attack_cycle % 2 == 1 else KAMIL_QUOTES["matura"]
            self._say(effects, quote, life=2.1)

    def update(self, dt, player, solid_rects, oneway_rects, projectiles, collectibles, audio, effects):
        self.anim_timer += dt
        self.hurt_timer = max(0.0, self.hurt_timer - dt)
        self.slow_timer = max(0.0, self.slow_timer - dt)
        self.rush_hit_cd = max(0.0, self.rush_hit_cd - dt)

        if not self.active:
            return

        if not self.alive:
            self.death_timer += dt
            self.vy = min(MAX_FALL_SPEED, self.vy + GRAVITY * dt)
            self.pos_x, self.pos_y, self.vx, self.vy, self.on_ground, _ = move_and_collide(
                self.rect, self.pos_x, self.pos_y, self.vx, self.vy, dt, solid_rects
            )
            if not self.loot_dropped:
                self.loot_dropped = True
                for i in range(16):
                    collectibles.spawn_drop(
                        "money",
                        self.rect.centerx + (i - 8) * 20,
                        self.rect.top + 16,
                        vx=random.uniform(-270, 270),
                        vy=random.uniform(-510, -240),
                    )
            if self.death_timer >= 2.2:
                self.defeated_done = True
            return

        # Furia Maturzysty ambient electric sparks around Kamil (scales with missing HP)
        fury = self.fury_ratio
        if fury > 0.06:
            self.aura_spark_cd -= dt
            spark_interval = max(0.045, 0.22 - 0.16 * fury)
            if self.aura_spark_cd <= 0.0:
                self.aura_spark_cd = spark_interval
                col = COL_GOLD if random.random() < 0.58 else (COL_RED if random.random() < 0.7 else COL_CYAN)
                ox = random.uniform(-36, 36)
                oy = random.uniform(-52, 48)
                effects.spawn_burst(
                    self.rect.centerx + ox,
                    self.rect.centery + oy,
                    col,
                    count=1 + int(fury * 2.5),
                    speed=95 + int(fury * 120),
                    size=3,
                    life=0.32,
                    gravity=-60,
                )

        dx = player.rect.centerx - self.rect.centerx
        slow_mult = 0.58 if self.slow_timer > 0.0 else 1.0

        if self.state == "intro":
            self.state_timer -= dt
            self.facing_right = dx >= 0
            self.vy = min(MAX_FALL_SPEED, self.vy + GRAVITY * dt)
            self.pos_x, self.pos_y, self.vx, self.vy, self.on_ground, _ = move_and_collide(
                self.rect, self.pos_x, self.pos_y, 0.0, self.vy, dt, solid_rects
            )
            if self.state_timer <= 0.0:
                self.state = "idle"
                self.state_timer = 0.55
            return

        if self.state == "idle":
            self.facing_right = dx >= 0
            self.state_timer -= dt
            walk_spd = (152.0 + 95.0 * fury) * slow_mult
            if abs(dx) > 120:
                self.vx = (1 if dx >= 0 else -1) * walk_spd
            else:
                self.vx = 0.0
            self.vy = min(MAX_FALL_SPEED, self.vy + GRAVITY * dt)
            self.pos_x, self.pos_y, self.vx, self.vy, self.on_ground, _ = move_and_collide(
                self.rect, self.pos_x, self.pos_y, self.vx, self.vy, dt, solid_rects, oneway_rects
            )
            self._clamp_arena()
            if self.state_timer <= 0.0 and player.alive:
                self._choose_next_attack(player, audio, effects)

        elif self.state == "solo_gromu":
            self.state_timer -= dt
            self.vx = 0.0
            self.vy = min(MAX_FALL_SPEED, self.vy + GRAVITY * dt)
            self.pos_x, self.pos_y, self.vx, self.vy, self.on_ground, _ = move_and_collide(
                self.rect, self.pos_x, self.pos_y, 0.0, self.vy, dt, solid_rects, oneway_rects
            )
            prog = 1.0 - (self.state_timer / max(0.01, self.state_duration))
            if not self.shot_done and prog >= 0.34:
                self.shot_done = True
                self._fire_solo_gromu(player, projectiles, audio, effects, follow_up=False)
            if fury >= 0.50 and not self.second_bolt_done and prog >= 0.68:
                self.second_bolt_done = True
                self._fire_solo_gromu(player, projectiles, audio, effects, follow_up=True)
            if self.state_timer <= 0.0:
                self.state = "idle"
                self.state_timer = max(0.24, 0.68 / self.tempo_mult)

        elif self.state == "bandana_whip":
            self.state_timer -= dt
            # Subtle forward step during bandana lash
            step_v = (110.0 if self.facing_right else -110.0) * slow_mult if self.state_timer > self.state_duration * 0.35 else 0.0
            self.vy = min(MAX_FALL_SPEED, self.vy + GRAVITY * dt)
            self.pos_x, self.pos_y, self.vx, self.vy, self.on_ground, _ = move_and_collide(
                self.rect, self.pos_x, self.pos_y, step_v, self.vy, dt, solid_rects, oneway_rects
            )
            self._clamp_arena()
            prog = 1.0 - (self.state_timer / max(0.01, self.state_duration))
            if not self.whip_struck and prog >= 0.38:
                self.whip_struck = True
                self._strike_bandana_whip(player, audio, effects)
            if self.state_timer <= 0.0:
                self.state = "idle"
                self.state_timer = max(0.22, 0.58 / self.tempo_mult)

        elif self.state == "stage_rush":
            self.state_timer -= dt
            self.vy = min(MAX_FALL_SPEED, self.vy + GRAVITY * dt)
            prev_vx = self.vx
            self.pos_x, self.pos_y, self.vx, self.vy, self.on_ground, hit_wall = move_and_collide(
                self.rect, self.pos_x, self.pos_y, prev_vx, self.vy, dt, solid_rects, oneway_rects
            )
            if hit_wall or self.rect.left <= self.arena_left + 20 or self.rect.right >= self.arena_right - 20:
                self._clamp_arena()
                self.vx = -prev_vx
                self.facing_right = self.vx >= 0
            if player.alive and self.rush_hit_cd <= 0.0 and self.rect.colliderect(player.rect):
                self.rush_hit_cd = 0.45
                knock = 1 if self.facing_right else -1
                if player.take_damage(20, knock, audio, effects):
                    # Close encounter Transitions right into a quick bandana whip follow-up!
                    player.apply_stun(0.55, effects)
            if self.state_timer <= 0.0:
                self.vx = 0.0
                # If right next to player after rush, chain immediately into Smagnięcie Chustą!
                if player.alive and abs(player.rect.centerx - self.rect.centerx) <= 136:
                    self.facing_right = (player.rect.centerx - self.rect.centerx) >= 0
                    self.state = "bandana_whip"
                    self.state_duration = max(0.30, 0.50 / (1.0 + 0.70 * fury))
                    self.state_timer = self.state_duration
                    self.whip_struck = False
                else:
                    self.state = "idle"
                    self.state_timer = max(0.22, 0.56 / self.tempo_mult)

    def _get_anim(self):
        """Play all Kamil Destiny actions smoothly at 24 distinct sprites per second."""
        if not self.alive or self.state == "death":
            return "death", min(23, int(self.death_timer * 24.0))
        if self.hurt_timer > 0.0:
            h_prog = max(0.0, min(0.999, 1.0 - (self.hurt_timer / 0.16)))
            return "hurt", min(23, int(h_prog * 24))
        if self.state == "intro":
            prog = max(0.0, min(0.999, 1.0 - (self.state_timer / max(0.01, self.state_duration))))
            return "intro", min(23, int(prog * 24))
        if self.state == "solo_gromu":
            prog = max(0.0, min(0.999, 1.0 - (self.state_timer / max(0.01, self.state_duration))))
            return "attack_thunder", min(23, int(prog * 24))
        if self.state == "bandana_whip":
            prog = max(0.0, min(0.999, 1.0 - (self.state_timer / max(0.01, self.state_duration))))
            return "attack_bandana", min(23, int(prog * 24))
        if self.state == "stage_rush":
            return "rush", int(self.anim_timer * 24.0) % 24
        if abs(self.vx) > 15:
            return "walk", int(self.anim_timer * 24.0) % 24
        return "idle", int(self.anim_timer * 24.0) % 24

    def _draw_electricity_aura(self, surface, cam_x, cam_y):
        """Render crackling Furia Maturzysty aura of pure electricity around Kamil as HP drops."""
        fury = self.fury_ratio
        if fury <= 0.04 or not self.alive:
            return
        cx = self.rect.centerx - int(cam_x)
        cy = self.rect.centery - 6 - int(cam_y)
        rx = int(48 + 16 * fury + 4 * math.sin(self.anim_timer * 14.0))
        ry = int(66 + 14 * fury + 4 * math.cos(self.anim_timer * 16.0))

        # Translucent glowing electric field
        aura_s = pygame.Surface((rx * 2 + 24, ry * 2 + 24), pygame.SRCALPHA)
        acx, acy = aura_s.get_width() // 2, aura_s.get_height() // 2
        glow_alpha = int(22 + 58 * fury)
        pygame.draw.ellipse(aura_s, (238, 48, 54, glow_alpha), (acx - rx, acy - ry, rx * 2, ry * 2))
        pygame.draw.ellipse(aura_s, (255, 212, 68, min(220, int(70 + 135 * fury))), (acx - rx, acy - ry, rx * 2, ry * 2), 2)
        surface.blit(aura_s, (cx - acx, cy - acy))

        # Crackling jagged lightning arcs orbiting Kamil's body
        arc_count = 2 + int(fury * 5.0)
        for k in range(arc_count):
            base_a = self.anim_timer * (5.5 + 6.0 * fury) + k * (2.0 * math.pi / max(1, arc_count))
            pts = []
            for seg in range(5):
                a = base_a + (seg - 2) * 0.24
                jag = math.sin(self.anim_timer * 38.0 + k * 3.1 + seg * 2.3) * (5.0 + 7.0 * fury)
                px = int(cx + math.cos(a) * (rx + jag))
                py = int(cy + math.sin(a) * (ry + jag))
                pts.append((px, py))
            pygame.draw.lines(surface, (238, 46, 54), False, pts, 4)
            pygame.draw.lines(surface, COL_GOLD, False, pts, 2)
            if fury > 0.45:
                pygame.draw.lines(surface, COL_WHITE, False, pts, 1)

    def draw(self, surface, assets, cam_x, cam_y):
        if self.state == "waiting":
            return
        self._draw_electricity_aura(surface, cam_x, cam_y)
        state, idx = self._get_anim()
        frame = assets.get_frame("boss_kamil", state, idx, self.facing_right)
        draw_anchored(surface, frame, self.rect, cam_x, cam_y, bottom_margin=6)
