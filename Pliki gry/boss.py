"""Boss AI: Orzeł Ubrany w Jeans (Eagle in Denim)."""

import random
import pygame

from config import BOSS_QUOTES, COL_CYAN, COL_DENIM, COL_GOLD, COL_WHITE, GRAVITY, MAX_FALL_SPEED
from physics import draw_anchored, move_and_collide
from projectiles import Projectile


class OrzelBoss:
    """Multi-phase Boss fighting inside the Szopa Arena."""

    WIDTH = 104
    HEIGHT = 148

    def __init__(self, x, floor_y, arena_left, arena_right):
        self.arena_left = arena_left
        self.arena_right = arena_right
        self.floor_y = floor_y
        # Starts hovering high above the arena before dramatic entry drop
        self.rect = pygame.Rect(x, floor_y - 460, self.WIDTH, self.HEIGHT)
        self.pos_x = float(self.rect.x)
        self.pos_y = float(self.rect.y)
        self.vx = 0.0
        self.vy = 0.0
        self.facing_right = False

        self.max_hp = 520
        self.hp = self.max_hp
        self.active = False
        self.alive = True
        self.defeated_done = False
        self.loot_dropped = False

        self.state = "waiting"
        # States: waiting, intro_drop, idle, jeans_attack, fly_up, hover, dive, lut_attack, death
        self.state_timer = 0.0
        self.hurt_timer = 0.0
        self.slow_timer = 0.0
        self.death_timer = 0.0
        self.anim_timer = 0.0
        self.attack_cycle = 0
        self.shot_done = False
        self.dive_target = (x, floor_y)
        self.on_ground = False

    def paralyze(self, duration, effects=None):
        """Syringe hit briefly slows Orzel without locking the boss fight."""
        if not self.alive or not self.active or self.state == "intro_drop":
            return
        self.slow_timer = max(self.slow_timer, min(1.0, duration * 0.45))
        if effects:
            effects.add_text(self.rect.centerx, self.rect.top - 22, "SPOWOLNIONY!", (128, 244, 148), size=16)

    @property
    def phase2(self):
        return self.hp <= self.max_hp * 0.5

    def activate(self, audio, effects):
        if self.active:
            return
        self.active = True
        self.state = "intro_drop"
        self.vy = 180.0
        audio.play("boss_roar")
        effects.add_bubble(
            self.rect.centerx,
            self.rect.top - 10,
            BOSS_QUOTES["land"],
            bg_color=(235, 245, 255),
            border_color=COL_DENIM,
            life=2.3,
        )

    def take_damage(self, amount, knock_dir, audio, effects):
        if not self.alive or not self.active or self.state == "intro_drop":
            return False
        self.hp = max(0, self.hp - amount)
        self.hurt_timer = 0.14
        effects.spawn_burst(self.rect.centerx, self.rect.centery, COL_DENIM, count=9, speed=210)
        effects.add_text(self.rect.centerx, self.rect.top - 12, f"-{amount}", COL_GOLD, size=22)
        audio.play("hit")
        if self.hp <= 0:
            self.alive = False
            self.state = "death"
            self.death_timer = 0.0
            self.vx = 0.0
            effects.trigger_shake(0.45, 11)
            audio.play("boss_roar")
            effects.add_bubble(
                self.rect.centerx,
                self.rect.top - 12,
                "MOJE JEANSY... NIEEEE!",
                bg_color=(255, 232, 232),
                border_color=(180, 40, 40),
                life=2.2,
            )
        return True

    def _say(self, effects, text, bg=(235, 245, 255), border=COL_DENIM, life=1.8):
        effects.add_bubble(self.rect.centerx, self.rect.top - 8, text, bg_color=bg, border_color=border, life=life)

    def _clamp_arena(self):
        if self.rect.left < self.arena_left + 16:
            self.rect.left = self.arena_left + 16
            self.pos_x = float(self.rect.x)
        if self.rect.right > self.arena_right - 16:
            self.rect.right = self.arena_right - 16
            self.pos_x = float(self.rect.x)

    def update(self, dt, player, solid_rects, oneway_rects, projectiles, collectibles, audio, effects):
        self.anim_timer += dt
        self.hurt_timer = max(0.0, self.hurt_timer - dt)
        self.slow_timer = max(0.0, self.slow_timer - dt)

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
                for i in range(10):
                    collectibles.spawn_drop(
                        "money",
                        self.rect.centerx + (i - 5) * 26,
                        self.rect.top + 20,
                        vx=random.uniform(-240, 240),
                        vy=random.uniform(-480, -240),
                    )
            if self.death_timer >= 2.3:
                self.defeated_done = True
            return

        dx = player.rect.centerx - self.rect.centerx

        if self.state == "intro_drop":
            self.vy = min(MAX_FALL_SPEED, self.vy + GRAVITY * 0.9 * dt)
            self.pos_x, self.pos_y, self.vx, self.vy, self.on_ground, _ = move_and_collide(
                self.rect, self.pos_x, self.pos_y, self.vx, self.vy, dt, solid_rects
            )
            if self.on_ground:
                effects.trigger_shake(0.28, 10)
                effects.spawn_dust(self.rect.centerx, self.rect.bottom, count=18)
                self._say(effects, BOSS_QUOTES["land"], life=2.0)
                self.state = "idle"
                self.state_timer = 0.85
            return

        if self.state == "idle":
            self.facing_right = dx >= 0
            self.state_timer -= dt
            spd_mult = 0.55 if self.slow_timer > 0.0 else 1.0
            walk_speed = (165.0 if self.phase2 else 120.0) * spd_mult
            self.vx = (1 if dx >= 0 else -1) * walk_speed if abs(dx) > 150 else 0.0
            self.vy = min(MAX_FALL_SPEED, self.vy + GRAVITY * dt)
            self.pos_x, self.pos_y, self.vx, self.vy, self.on_ground, _ = move_and_collide(
                self.rect, self.pos_x, self.pos_y, self.vx, self.vy, dt, solid_rects
            )
            self._clamp_arena()

            if self.state_timer <= 0:
                self._choose_next_attack(player, audio, effects)

        elif self.state == "jeans_attack":
            self.state_timer -= dt
            self.vx = 0.0
            self.vy = min(MAX_FALL_SPEED, self.vy + GRAVITY * dt)
            self.pos_x, self.pos_y, self.vx, self.vy, self.on_ground, _ = move_and_collide(
                self.rect, self.pos_x, self.pos_y, self.vx, self.vy, dt, solid_rects
            )
            if not self.shot_done and self.state_timer <= 0.38:
                self.shot_done = True
                self._fire_jeans_barrage(projectiles, audio)
            if self.state_timer <= 0:
                self.state = "idle"
                self.state_timer = 0.55 if self.phase2 else 0.85

        elif self.state == "fly_up":
            self.state_timer -= dt
            self.facing_right = dx >= 0
            target_y = self.floor_y - 380
            self.vy = (target_y - self.rect.bottom) * 4.5
            self.vx = max(-360.0, min(360.0, dx * 1.4))
            self.pos_x += self.vx * dt
            self.pos_y += self.vy * dt
            self.rect.topleft = (int(self.pos_x), int(self.pos_y))
            self._clamp_arena()
            if self.state_timer <= 0:
                self.state = "dive"
                self.state_timer = 1.2
                self.dive_target = (player.rect.centerx, self.floor_y)
                tx = self.dive_target[0] - self.rect.centerx
                ty = self.floor_y - self.rect.bottom
                dist = max(1.0, (tx * tx + ty * ty) ** 0.5)
                dive_spd = 720.0 if self.phase2 else 590.0
                self.vx = (tx / dist) * dive_spd
                self.vy = (ty / dist) * dive_spd
                self.facing_right = self.vx >= 0
                audio.play("boss_roar")

        elif self.state == "dive":
            self.state_timer -= dt
            self.pos_x, self.pos_y, self.vx, self.vy, self.on_ground, _ = move_and_collide(
                self.rect, self.pos_x, self.pos_y, self.vx, self.vy, dt, solid_rects
            )
            self._clamp_arena()
            if player.alive and self.rect.colliderect(player.rect):
                player.take_damage(24, 1 if self.vx >= 0 else -1, audio, effects)
            if self.on_ground or self.state_timer <= 0:
                self.vx = 0.0
                self.vy = 0.0
                effects.trigger_shake(0.24, 9)
                effects.spawn_dust(self.rect.centerx, self.rect.bottom, count=14)
                self._say(effects, BOSS_QUOTES["land"], life=1.7)
                self.state = "idle"
                self.state_timer = 0.65 if self.phase2 else 0.95

        elif self.state == "lut_attack":
            self.state_timer -= dt
            self.vx = 0.0
            self.vy = min(MAX_FALL_SPEED, self.vy + GRAVITY * dt)
            self.pos_x, self.pos_y, self.vx, self.vy, self.on_ground, _ = move_and_collide(
                self.rect, self.pos_x, self.pos_y, self.vx, self.vy, dt, solid_rects
            )
            if not self.shot_done and self.state_timer <= 0.45:
                self.shot_done = True
                self._fire_zimny_lut(player, projectiles, audio, effects)
            if self.state_timer <= 0:
                self.state = "idle"
                self.state_timer = 0.70 if self.phase2 else 1.05

        # Contact melee damage on touch (outside death/intro)
        if player.alive and self.state not in ("waiting", "intro_drop", "death"):
            hitbox = self.rect.inflate(-18, -14)
            if hitbox.colliderect(player.rect):
                knock = 1 if player.rect.centerx >= self.rect.centerx else -1
                player.take_damage(18, knock, audio, effects)

    def _choose_next_attack(self, player, audio, effects):
        self.attack_cycle = (self.attack_cycle + 1) % 3
        self.shot_done = False
        self.facing_right = player.rect.centerx >= self.rect.centerx

        if self.attack_cycle == 0:
            self.state = "jeans_attack"
            self.state_timer = 0.72
            self._say(effects, random.choice(BOSS_QUOTES["jeans"]), bg=(220, 236, 255), border=COL_DENIM)
        elif self.attack_cycle == 1:
            self.state = "fly_up"
            self.state_timer = 0.95 if self.phase2 else 1.15
            self._say(effects, BOSS_QUOTES["taunt"], bg=(255, 245, 210), border=COL_GOLD, life=1.2)
            audio.play("boss_roar")
        else:
            self.state = "lut_attack"
            self.state_timer = 0.85
            self._say(effects, BOSS_QUOTES["lut"], bg=(210, 250, 255), border=COL_CYAN, life=1.8)
            audio.play("attack_m")

    def _fire_jeans_barrage(self, projectiles, audio):
        direction = 1 if self.facing_right else -1
        spread = (-130, -45, 45, 130) if self.phase2 else (-95, 0, 95)
        speed = 460.0 if self.phase2 else 390.0
        for vy in spread:
            projectiles.append(
                Projectile(
                    owner="enemy",
                    kind="feather",
                    x=self.rect.centerx + direction * 44,
                    y=self.rect.centery - 18,
                    vx=direction * speed,
                    vy=vy,
                    damage=16,
                    life=2.6,
                )
            )
        audio.play("attack_m")

    def _fire_zimny_lut(self, player, projectiles, audio, effects):
        effects.trigger_shake(0.22, 8)
        effects.spawn_burst(self.rect.centerx, self.rect.centery, COL_CYAN, count=18, speed=260, gravity=0)
        # 1. Twin floor-hugging icy shockwaves (left & right across the arena)
        sw_speed = 380.0 if self.phase2 else 310.0
        for dir_sign in (-1, 1):
            projectiles.append(
                Projectile(
                    owner="enemy",
                    kind="shockwave",
                    x=self.rect.centerx + dir_sign * 42,
                    y=self.floor_y - 22,
                    vx=dir_sign * sw_speed,
                    vy=0.0,
                    damage=20,
                    life=2.8,
                )
            )
        # 2. Aimed icy solder bolts
        dx = player.rect.centerx - self.rect.centerx
        dy = player.rect.centery - (self.rect.centery - 20)
        dist = max(1.0, (dx * dx + dy * dy) ** 0.5)
        bolt_spd = 470.0 if self.phase2 else 400.0
        angles = (-0.16, 0.0, 0.16) if self.phase2 else (-0.1, 0.1)
        import math

        base_a = math.atan2(dy, dx)
        for off in angles:
            a = base_a + off
            projectiles.append(
                Projectile(
                    owner="enemy",
                    kind="lut_bolt",
                    x=self.rect.centerx,
                    y=self.rect.centery - 20,
                    vx=math.cos(a) * bolt_spd,
                    vy=math.sin(a) * bolt_spd,
                    damage=18,
                    life=2.2,
                )
            )
        audio.play("boss_roar")

    def _get_anim(self):
        if not self.alive:
            return "death", min(23, int(self.death_timer * 20.0))
        if self.hurt_timer > 0:
            h_prog = max(0.0, min(0.999, 1.0 - (self.hurt_timer / 0.16)))
            return "hurt", min(23, int(h_prog * 24))
        if self.state == "jeans_attack":
            prog = max(0.0, min(0.999, 1.0 - (self.state_timer / 0.72)))
            return "attack_jeans", min(23, int(prog * 24))
        if self.state == "lut_attack":
            prog = max(0.0, min(0.999, 1.0 - (self.state_timer / 0.85)))
            return "attack_lut", min(23, int(prog * 24))
        if self.state in ("intro_drop", "fly_up"):
            return "fly", int(self.anim_timer * 32.0) % 24
        if self.state == "dive":
            return "dive", int(self.anim_timer * 28.0) % 24
        if abs(self.vx) > 15:
            return "walk", int(self.anim_timer * 28.0) % 24
        return "idle", int(self.anim_timer * 22.0) % 24

    def draw(self, surface, assets, cam_x, cam_y):
        if self.state == "waiting":
            return
        state, idx = self._get_anim()
        frame = assets.get_frame("boss", state, idx, self.facing_right)
        draw_anchored(surface, frame, self.rect, cam_x, cam_y, bottom_margin=6)
