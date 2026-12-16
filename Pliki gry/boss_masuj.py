"""Boss AI for Chapter 2 (Baltic Beach): Masuj & his 20s Masuj Prometeusz phase."""

import math
import random
import pygame

from config import COL_GOLD, COL_RED, COL_WHITE, GRAVITY, MASUJ_QUOTES, MAX_FALL_SPEED
from physics import draw_anchored, move_and_collide
from projectiles import Projectile


class FireHazard:
    """Ground fire patch ignited beneath the player during Masuj Prometeusz's 20s wrath."""

    def __init__(self, x, floor_y, width=88, warn_time=0.58, burn_time=2.3):
        self.x = float(x)
        self.floor_y = float(floor_y)
        self.width = width
        self.warn_timer = warn_time
        self.burn_timer = burn_time
        self.age = 0.0
        self.rect = pygame.Rect(int(x - width // 2), int(floor_y - 68), width, 68)

    @property
    def is_burning(self):
        return self.warn_timer <= 0.0 and self.burn_timer > 0.0

    @property
    def expired(self):
        return self.warn_timer <= 0.0 and self.burn_timer <= 0.0

    def update(self, dt):
        self.age += dt
        if self.warn_timer > 0.0:
            self.warn_timer = max(0.0, self.warn_timer - dt)
        else:
            self.burn_timer = max(0.0, self.burn_timer - dt)

    def draw(self, surface, cam_x, cam_y):
        cx = int(self.x - cam_x)
        fy = int(self.floor_y - cam_y)
        if self.warn_timer > 0.0:
            pulse = int(140 + 100 * abs(math.sin(self.age * 16)))
            warn = pygame.Surface((self.width, 16), pygame.SRCALPHA)
            pygame.draw.ellipse(warn, (255, 118, 28, pulse), (0, 2, self.width, 12))
            pygame.draw.ellipse(warn, (255, 224, 96, pulse), (8, 4, self.width - 16, 8))
            surface.blit(warn, (cx - self.width // 2, fy - 14))
        elif self.burn_timer > 0.0:
            for i in range(5):
                fx = cx - self.width // 2 + 10 + i * (self.width - 20) // 4
                fh = int(46 + 18 * abs(math.sin(self.age * 15 + i * 1.1)))
                outer = [(fx - 13, fy), (fx, fy - fh), (fx + 13, fy)]
                inner = [(fx - 7, fy), (fx, fy - int(fh * 0.68)), (fx + 7, fy)]
                pygame.draw.polygon(surface, (248, 86, 22), outer)
                pygame.draw.polygon(surface, (255, 212, 64), inner)


class MasujBoss:
    """Chapter 2 Boss emerging from his blue dome tent; transforms into Masuj Prometeusz at <=33% HP."""

    WIDTH = 86
    HEIGHT = 132

    def __init__(self, x, floor_y, arena_left, arena_right):
        self.arena_left = arena_left
        self.arena_right = arena_right
        self.floor_y = floor_y
        self.tent_x = arena_right - 255
        self.rect = pygame.Rect(self.tent_x + 48, floor_y - self.HEIGHT, self.WIDTH, self.HEIGHT)
        self.pos_x = float(self.rect.x)
        self.pos_y = float(self.rect.y)
        self.vx = 0.0
        self.vy = 0.0
        self.facing_right = False
        self.on_ground = True

        self.max_hp = 780
        self.hp = self.max_hp
        self.active = False
        self.alive = True
        self.defeated_done = False
        self.loot_dropped = False

        # States: waiting, intro_exit, idle, szlug_attack, booze_attack, splash_attack, stagger_charge, prometheus, death
        self.state = "waiting"
        self.state_timer = 0.0
        self.hurt_timer = 0.0
        self.death_timer = 0.0
        self.anim_timer = 0.0
        self.slow_timer = 0.0
        self.attack_cycle = 0
        self.shot_done = False

        # Prometheus 20s survival phase (triggers at <= 33% HP)
        self.prometheus_started = False
        self.prometheus_used = False
        self.prometheus_timer = 0.0
        self.fire_spawn_cd = 0.0
        self.fire_hazards = []
        self.drunk_quote_cd = 0.0

    @property
    def is_prometheus(self):
        return self.state == "prometheus" and self.alive

    @property
    def is_invulnerable_phase(self):
        return self.state in ("waiting", "intro_exit", "prometheus")

    def paralyze(self, duration, effects=None):
        """Syringes briefly chill Masuj without locking the boss fight."""
        if not self.alive or self.is_invulnerable_phase:
            return
        self.slow_timer = max(self.slow_timer, min(1.1, duration * 0.45))
        if effects:
            effects.add_text(self.rect.centerx, self.rect.top - 22, "SPOWOLNIONY!", (128, 244, 148), size=16)

    def _say(self, effects, text, bg=(232, 242, 255), border=(52, 118, 210), fg=(22, 34, 64), life=2.1):
        effects.add_bubble(
            self.rect.centerx,
            self.rect.top - 10,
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
        self.state = "intro_exit"
        self.state_timer = 1.15
        self.vx = -125.0
        audio.play("boss_roar")
        self._say(effects, MASUJ_QUOTES["intro"], bg=(230, 242, 255), border=(46, 116, 214), life=2.5)

    def take_damage(self, amount, knock_dir, audio, effects):
        if not self.alive or not self.active or self.is_invulnerable_phase:
            if self.is_prometheus:
                effects.add_text(self.rect.centerx, self.rect.top - 14, "OGIEŃ CHRONI! UNIKAJ!", (255, 168, 64), size=17)
            return False

        self.hp = max(0, self.hp - amount)
        self.hurt_timer = 0.14
        effects.spawn_burst(self.rect.centerx, self.rect.centery, (82, 165, 245), count=9, speed=210)
        effects.add_text(self.rect.centerx, self.rect.top - 12, f"-{amount}", COL_GOLD, size=22)
        audio.play("hit")

        if self.hp <= 0:
            self._finish_boss(audio, effects, MASUJ_QUOTES["drunk"])
            return True

        # Trigger Masuj Prometeusz at <= 33% HP!
        if not self.prometheus_started and self.hp <= int(self.max_hp * 0.33):
            self._start_prometheus(audio, effects)
        return True

    def _start_prometheus(self, audio, effects):
        self.prometheus_started = True
        self.state = "prometheus"
        self.prometheus_timer = 20.0
        self.fire_spawn_cd = 0.35
        self.vx = 0.0
        self.vy = -260.0
        audio.play("fire")
        effects.trigger_shake(0.45, 11)
        effects.spawn_burst(self.rect.centerx, self.rect.centery, (255, 128, 32), count=28, speed=280)
        self._say(
            effects,
            MASUJ_QUOTES["prometheus"],
            bg=(255, 224, 192),
            border=(235, 72, 24),
            fg=(128, 18, 6),
            life=2.8,
        )

    def _finish_boss(self, audio, effects, quote):
        self.hp = 0
        self.alive = False
        self.state = "death"
        self.death_timer = 0.0
        self.vx = 0.0
        self.vy = -120.0
        self.fire_hazards.clear()
        effects.trigger_shake(0.45, 12)
        audio.play("boss_roar")
        self._say(effects, quote, bg=(255, 232, 224), border=COL_RED, fg=(120, 20, 20), life=2.4)

    def _clamp_arena(self):
        if self.rect.left < self.arena_left + 18:
            self.rect.left = self.arena_left + 18
            self.pos_x = float(self.rect.x)
        if self.rect.right > self.arena_right - 18:
            self.rect.right = self.arena_right - 18
            self.pos_x = float(self.rect.x)

    def update(self, dt, player, solid_rects, oneway_rects, projectiles, collectibles, audio, effects):
        self.anim_timer += dt
        self.hurt_timer = max(0.0, self.hurt_timer - dt)
        self.slow_timer = max(0.0, self.slow_timer - dt)
        self.drunk_quote_cd = max(0.0, self.drunk_quote_cd - dt)

        for hz in self.fire_hazards:
            hz.update(dt)
            if hz.is_burning and player.alive and hz.rect.colliderect(player.rect):
                knock = 1 if player.rect.centerx >= hz.x else -1
                player.take_damage(18, knock, audio, effects)
        self.fire_hazards = [hz for hz in self.fire_hazards if not hz.expired]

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
                for i in range(12):
                    collectibles.spawn_drop(
                        "money",
                        self.rect.centerx + (i - 6) * 24,
                        self.rect.top + 18,
                        vx=random.uniform(-250, 250),
                        vy=random.uniform(-490, -240),
                    )
            if self.death_timer >= 2.3:
                self.defeated_done = True
            return

        dx = player.rect.centerx - self.rect.centerx
        spd_mult = 0.55 if self.slow_timer > 0.0 else 1.0

        if self.state == "intro_exit":
            self.state_timer -= dt
            self.facing_right = False
            self.vy = min(MAX_FALL_SPEED, self.vy + GRAVITY * dt)
            self.pos_x, self.pos_y, self.vx, self.vy, self.on_ground, _ = move_and_collide(
                self.rect, self.pos_x, self.pos_y, self.vx, self.vy, dt, solid_rects
            )
            if self.state_timer <= 0.0:
                self.vx = 0.0
                self.state = "idle"
                self.state_timer = 0.75
            return

        if self.state == "prometheus":
            self.prometheus_timer = max(0.0, self.prometheus_timer - dt)
            # Hover in fiery Prometheus glory above arena center
            center_x = (self.arena_left + self.arena_right) * 0.5
            hover_x = center_x + math.sin(self.anim_timer * 1.4) * 180.0 - self.WIDTH * 0.5
            hover_y = self.floor_y - 315.0 + math.cos(self.anim_timer * 2.5) * 18.0
            self.vx = (hover_x - self.pos_x) * 2.4
            self.vy = (hover_y - self.pos_y) * 2.8
            self.pos_x += self.vx * dt
            self.pos_y += self.vy * dt
            self.rect.topleft = (int(self.pos_x), int(self.pos_y))
            self.facing_right = dx >= 0

            if int(self.anim_timer * 14) % 2 == 0:
                effects.spawn_burst(self.rect.centerx, self.rect.centery, (255, 132, 34), count=2, speed=110, life=0.4)

            self.fire_spawn_cd -= dt
            if self.fire_spawn_cd <= 0.0 and player.alive:
                self.fire_spawn_cd = 0.85
                arena_plats = [
                    r for r in oneway_rects if r.right > self.arena_left and r.left < self.arena_right
                ]
                player_plats = [
                    r
                    for r in arena_plats
                    if r.left - 12 <= player.rect.centerx <= r.right + 12
                    and abs(player.rect.bottom - r.top) <= 56
                ]
                if player_plats:
                    plat = min(player_plats, key=lambda r: abs(player.rect.bottom - r.top))
                    fx = max(plat.left + 26, min(plat.right - 26, player.rect.centerx))
                    pw = min(88, max(54, plat.w - 14))
                    self.fire_hazards.append(FireHazard(fx, plat.top, width=pw, warn_time=0.58, burn_time=2.35))
                    if random.random() < 0.65:
                        rx = random.randint(self.arena_left + 80, self.arena_right - 80)
                        self.fire_hazards.append(FireHazard(rx, self.floor_y, width=78, warn_time=0.65, burn_time=1.8))
                else:
                    # Ignite floor directly under player's feet + ignite elevated arena platforms too
                    fx = max(self.arena_left + 50, min(self.arena_right - 50, player.rect.centerx))
                    self.fire_hazards.append(FireHazard(fx, self.floor_y, width=92, warn_time=0.58, burn_time=2.35))
                    if arena_plats:
                        p = random.choice(arena_plats)
                        px = p.centerx if p.w <= 96 else random.randint(p.left + 32, p.right - 32)
                        pw = min(84, max(52, p.w - 14))
                        self.fire_hazards.append(FireHazard(px, p.top, width=pw, warn_time=0.58, burn_time=2.2))
                    if random.random() < 0.45:
                        rx = random.randint(self.arena_left + 80, self.arena_right - 80)
                        self.fire_hazards.append(FireHazard(rx, self.floor_y, width=78, warn_time=0.65, burn_time=1.8))
                audio.play("fire")

            if self.prometheus_timer <= 0.0:
                # 20s Prometheus survival finished -> drop back to combat so player finishes him!
                self.prometheus_used = True
                self.state = "idle"
                self.state_timer = 0.85
                self.vx = 0.0
                self.vy = 0.0
                self._say(effects, MASUJ_QUOTES["drunk"], bg=(255, 224, 192), border=(235, 72, 24), fg=(128, 18, 6), life=2.2)
            return

        if self.state == "idle":
            self.facing_right = dx >= 0
            self.state_timer -= dt
            walk_spd = 135.0 * spd_mult
            self.vx = (1 if dx >= 0 else -1) * walk_spd if abs(dx) > 135 else 0.0
            self.vy = min(MAX_FALL_SPEED, self.vy + GRAVITY * dt)
            self.pos_x, self.pos_y, self.vx, self.vy, self.on_ground, _ = move_and_collide(
                self.rect, self.pos_x, self.pos_y, self.vx, self.vy, dt, solid_rects
            )
            self._clamp_arena()
            if self.state_timer <= 0.0:
                self._choose_next_attack(player, audio, effects)

        elif self.state == "szlug_attack":
            self.state_timer -= dt
            self.vx = 0.0
            self.vy = min(MAX_FALL_SPEED, self.vy + GRAVITY * dt)
            self.pos_x, self.pos_y, self.vx, self.vy, self.on_ground, _ = move_and_collide(
                self.rect, self.pos_x, self.pos_y, self.vx, self.vy, dt, solid_rects
            )
            if not self.shot_done and self.state_timer <= 0.34:
                self.shot_done = True
                direction = 1 if self.facing_right else -1
                for dy, spd_x in ((-16, 470.0), (14, 520.0)):
                    projectiles.append(
                        Projectile(
                            owner="enemy",
                            kind="szlug",
                            x=self.rect.centerx + direction * 36,
                            y=self.rect.top + 48 + dy,
                            vx=direction * spd_x,
                            vy=dy * 1.4,
                            damage=16,
                            life=2.1,
                            gravity=25.0,
                        )
                    )
                audio.play("attack_m")
            if self.state_timer <= 0.0:
                self.state = "idle"
                self.state_timer = 0.72

        elif self.state == "booze_attack":
            self.state_timer -= dt
            self.vx = 0.0
            self.vy = min(MAX_FALL_SPEED, self.vy + GRAVITY * dt)
            self.pos_x, self.pos_y, self.vx, self.vy, self.on_ground, _ = move_and_collide(
                self.rect, self.pos_x, self.pos_y, self.vx, self.vy, dt, solid_rects
            )
            if not self.shot_done and self.state_timer <= 0.36:
                self.shot_done = True
                direction = 1 if self.facing_right else -1
                # Throws both Vodka & Beer bottles in varied arcs!
                for idx, drink in enumerate(("vodka", "piwo")):
                    spd = 290.0 + idx * 135.0
                    projectiles.append(
                        Projectile(
                            owner="enemy",
                            kind="bottle",
                            x=self.rect.centerx + direction * 30,
                            y=self.rect.top + 32,
                            vx=direction * spd,
                            vy=-360.0 - idx * 90.0,
                            damage=18,
                            life=2.4,
                            text=drink,
                            gravity=860.0,
                        )
                    )
                audio.play("insult")
            if self.state_timer <= 0.0:
                self.state = "idle"
                self.state_timer = 0.80

        elif self.state == "splash_attack":
            self.state_timer -= dt
            self.vx = 0.0
            self.vy = min(MAX_FALL_SPEED, self.vy + GRAVITY * dt)
            self.pos_x, self.pos_y, self.vx, self.vy, self.on_ground, _ = move_and_collide(
                self.rect, self.pos_x, self.pos_y, self.vx, self.vy, dt, solid_rects
            )
            if not self.shot_done and self.state_timer <= 0.34:
                self.shot_done = True
                direction = 1 if self.facing_right else -1
                for ang in (-145, -45, 35):
                    projectiles.append(
                        Projectile(
                            owner="enemy",
                            kind="vodka_splash",
                            x=self.rect.centerx + direction * 34,
                            y=self.rect.centery - 8,
                            vx=direction * 355.0,
                            vy=float(ang),
                            damage=16,
                            life=1.7,
                            gravity=320.0,
                        )
                    )
                audio.play("attack_n")
            if self.state_timer <= 0.0:
                self.state = "idle"
                self.state_timer = 0.72

        elif self.state == "stagger_charge":
            self.state_timer -= dt
            self.vy = min(MAX_FALL_SPEED, self.vy + GRAVITY * dt)
            self.pos_x, self.pos_y, self.vx, self.vy, self.on_ground, _ = move_and_collide(
                self.rect, self.pos_x, self.pos_y, self.vx, self.vy, dt, solid_rects
            )
            self._clamp_arena()
            if self.state_timer <= 0.0:
                self.vx = 0.0
                self.state = "idle"
                self.state_timer = 0.78

        if player.alive and not self.is_invulnerable_phase:
            hitbox = self.rect.inflate(-16, -12)
            if hitbox.colliderect(player.rect):
                knock = 1 if player.rect.centerx >= self.rect.centerx else -1
                player.take_damage(18, knock, audio, effects)

    def _choose_next_attack(self, player, audio, effects):
        self.attack_cycle = (self.attack_cycle + 1) % 4
        self.shot_done = False
        self.facing_right = player.rect.centerx >= self.rect.centerx

        if self.attack_cycle == 0:
            self.state = "szlug_attack"
            self.state_timer = 0.68
            if random.random() < 0.5:
                self._say(effects, MASUJ_QUOTES["intro"], life=1.7)
        elif self.attack_cycle == 1:
            self.state = "booze_attack"
            self.state_timer = 0.74
            self._say(effects, MASUJ_QUOTES["drunk"], bg=(255, 244, 210), border=COL_GOLD, fg=(96, 52, 8), life=1.9)
        elif self.attack_cycle == 2:
            self.state = "stagger_charge"
            self.state_timer = 0.88
            direction = 1 if self.facing_right else -1
            self.vx = direction * (350.0 if self.slow_timer <= 0 else 210.0)
            audio.play("boss_roar")
        else:
            self.state = "splash_attack"
            self.state_timer = 0.70
            self._say(effects, MASUJ_QUOTES["drunk"], bg=(220, 246, 255), border=(84, 178, 240), life=1.6)

    def _get_anim(self):
        if self.state == "death":
            return "death", min(23, int(self.death_timer * 24.0))
        if self.state == "prometheus":
            return "prometeusz", int(self.anim_timer * 24.0) % 24
        if self.hurt_timer > 0.0:
            h_prog = max(0.0, min(0.999, 1.0 - (self.hurt_timer / 0.16)))
            return "hurt", min(23, int(h_prog * 24))
        if self.state == "intro_exit":
            prog = max(0.0, min(0.999, 1.0 - (self.state_timer / 1.15)))
            return "tent_exit", min(23, int(prog * 24))
        if self.state == "szlug_attack":
            prog = max(0.0, min(0.999, 1.0 - (self.state_timer / 0.68)))
            return "attack_szlug", min(23, int(prog * 24))
        if self.state in ("booze_attack", "splash_attack"):
            prog = max(0.0, min(0.999, 1.0 - (self.state_timer / 0.74)))
            return "attack_booze", min(23, int(prog * 24))
        if self.state == "stagger_charge":
            return "attack_charge", int(self.anim_timer * 24.0) % 24
        if abs(self.vx) > 15:
            return "walk", int(self.anim_timer * 24.0) % 24
        return "idle", int(self.anim_timer * 24.0) % 24

    def draw_tent(self, surface, assets, cam_x, cam_y):
        tent = assets.icons.get("tent")
        if tent:
            tw = 198
            th = int(tent.get_height() * (tw / max(1, tent.get_width())))
            scaled = pygame.transform.scale(tent, (tw, th))
            tx = self.tent_x - int(cam_x) + 18
            ty = self.floor_y - th + 6 - int(cam_y)
            surface.blit(scaled, (tx, ty))

    def draw(self, surface, assets, cam_x, cam_y):
        self.draw_tent(surface, assets, cam_x, cam_y)
        for hz in self.fire_hazards:
            hz.draw(surface, cam_x, cam_y)

        if self.state == "waiting":
            return

        state, idx = self._get_anim()
        frame = assets.get_frame("boss_masuj", state, idx, self.facing_right)
        draw_anchored(surface, frame, self.rect, cam_x, cam_y, bottom_margin=6)
