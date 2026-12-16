"""Rock-Punk Club enemies (Level 3):
- PunkRunner (Punk Szybkobiegacz): Fast Charger with spiked baseball bat
- PunkBrawler (Punk Zadzimiacz): Heavy Brawler with studded fist melee & bottle throw
- PunkMolotov (Punk Miotacz): Tactician hurling exploding Molotov cocktails
"""

import random
import pygame

from config import COL_GOLD, GRAVITY, MAX_FALL_SPEED
from enemy import BaseEnemy
from physics import draw_anchored, has_ground_ahead, move_and_collide
from projectiles import Projectile


class PunkRunner(BaseEnemy):
    """Punk Szybkobiegacz (Fast Charger): sprints aggressively and lashes out with spiked bat."""

    WIDTH = 44
    HEIGHT = 80
    SPRITE_KEY = "punk_runner"

    def __init__(self, x, bottom_y, drops_health=False):
        super().__init__(x, bottom_y, max_hp=74, drops_health=drops_health)
        self.vx = 115.0
        self.bat_cd = 0.0
        self.bat_struck = False

    def update(self, dt, player, solid_rects, oneway_rects, projectiles, collectibles, audio, effects):
        self.anim_timer += dt

        if not self.alive:
            self._update_dead(dt, solid_rects, oneway_rects, collectibles)
            return

        if self.paralyze_timer > 0.0:
            self._update_paralyzed(dt, solid_rects, oneway_rects, floating=False)
            return

        self.bat_cd = max(0.0, self.bat_cd - dt)

        if self.hurt_timer > 0:
            self.hurt_timer = max(0.0, self.hurt_timer - dt)
            if self.hurt_timer == 0.0:
                self.state = "walk"

        dx = player.rect.centerx - self.rect.centerx
        dy = abs(player.rect.centery - self.rect.centery)
        abs_dx = abs(dx)

        if self.state in ("walk", "rush"):
            if player.alive and abs_dx < 560 and dy < 200:
                self.facing_right = dx >= 0
                if abs_dx <= 88 and dy < 72 and self.bat_cd <= 0.0:
                    self.state = "bat"
                    self.state_timer = 0.38
                    self.bat_struck = False
                    self.vx = 0.0
                else:
                    move_dir = 1 if dx >= 0 else -1
                    if has_ground_ahead(self.rect, move_dir > 0, solid_rects, oneway_rects):
                        self.state = "rush"
                        self.vx = move_dir * (248.0 if abs_dx > 92 else 170.0)
                    else:
                        self.state = "walk"
                        self.vx = 0.0
            else:
                self.state = "walk"
                if not has_ground_ahead(self.rect, self.patrol_dir > 0, solid_rects, oneway_rects):
                    self.patrol_dir *= -1
                self.facing_right = self.patrol_dir > 0
                self.vx = self.patrol_dir * 116.0

        elif self.state == "bat":
            self.state_timer -= dt
            if not self.bat_struck and self.state_timer <= 0.21:
                self.bat_struck = True
                audio.play("cane")
                direction = 1 if self.facing_right else -1
                reach_box = pygame.Rect(
                    self.rect.centerx if self.facing_right else self.rect.centerx - 82,
                    self.rect.top + 8,
                    82,
                    self.HEIGHT - 12,
                )
                if player.alive and reach_box.colliderect(player.rect):
                    player.take_damage(18, direction, audio, effects)
            if self.state_timer <= 0.0:
                self.state = "walk"
                self.bat_cd = 0.72

        self.vy = min(MAX_FALL_SPEED, self.vy + GRAVITY * dt)
        self.pos_x, self.pos_y, self.vx, self.vy, self.on_ground, hit_wall = move_and_collide(
            self.rect, self.pos_x, self.pos_y, self.vx, self.vy, dt, solid_rects, oneway_rects
        )
        if hit_wall and self.state in ("walk", "rush"):
            self.patrol_dir *= -1

    def _get_anim(self):
        if self.state == "death":
            return "death", min(23, int(self.death_timer * 24.0))
        if self.state == "hurt" or self.paralyze_timer > 0.0:
            if self.paralyze_timer > 0.0:
                return "hurt", int(self.anim_timer * 24.0) % 24
            h_prog = max(0.0, min(0.999, 1.0 - (self.hurt_timer / 0.22)))
            return "hurt", min(23, int(h_prog * 24))
        if self.state == "bat":
            prog = max(0.0, min(0.999, 1.0 - (self.state_timer / 0.38)))
            return "attack_bat", min(23, int(prog * 24))
        if self.state == "rush" and abs(self.vx) > 25:
            return "rush", int(self.anim_timer * 24.0) % 24
        if abs(self.vx) > 12:
            return "walk", int(self.anim_timer * 24.0) % 24
        return "idle", int(self.anim_timer * 24.0) % 24

    def draw(self, surface, assets, cam_x, cam_y):
        state, idx = self._get_anim()
        frame = assets.get_frame(self.SPRITE_KEY, state, idx, self.facing_right)
        draw_anchored(surface, frame, self.rect, cam_x, cam_y, bottom_margin=6)
        self.draw_hp_and_status(surface, assets, cam_x, cam_y)


class PunkBrawler(BaseEnemy):
    """Punk Zadzimiacz (Heavy Brawler): tanky bruiser with heavy punch & beer bottle throws."""

    WIDTH = 56
    HEIGHT = 88
    SPRITE_KEY = "punk_brawler"

    def __init__(self, x, bottom_y, drops_health=False):
        super().__init__(x, bottom_y, max_hp=140, drops_health=drops_health)
        self.vx = 78.0
        self.melee_cd = 0.0
        self.throw_cd = random.uniform(1.0, 2.0)
        self.melee_struck = False
        self.throw_fired = False

    def take_damage(self, amount, knock_dir, audio, effects):
        if not self.alive:
            return False
        self.hp = max(0, self.hp - amount)
        self.hurt_timer = 0.24
        if self.paralyze_timer <= 0:
            self.state = "hurt"
        # Heavy Brawler resists some knockback
        self.vx = knock_dir * 128.0
        self.vy = -120.0
        effects.spawn_burst(self.rect.centerx, self.rect.centery, COL_GOLD, count=9, speed=180)
        effects.add_text(self.rect.centerx, self.rect.top - 8, f"-{amount}", (255, 225, 110), size=19)
        audio.play("hit")
        if self.hp <= 0:
            self.alive = False
            self.state = "death"
            self.paralyze_timer = 0.0
            self.death_timer = 0.0
        return True

    def update(self, dt, player, solid_rects, oneway_rects, projectiles, collectibles, audio, effects):
        self.anim_timer += dt

        if not self.alive:
            self._update_dead(dt, solid_rects, oneway_rects, collectibles)
            return

        if self.paralyze_timer > 0.0:
            self._update_paralyzed(dt, solid_rects, oneway_rects, floating=False)
            return

        self.melee_cd = max(0.0, self.melee_cd - dt)
        self.throw_cd = max(0.0, self.throw_cd - dt)

        if self.hurt_timer > 0:
            self.hurt_timer = max(0.0, self.hurt_timer - dt)
            if self.hurt_timer == 0.0:
                self.state = "walk"

        dx = player.rect.centerx - self.rect.centerx
        dy = abs(player.rect.centery - self.rect.centery)
        abs_dx = abs(dx)

        if self.state == "walk":
            if player.alive and abs_dx < 520 and dy < 200:
                self.facing_right = dx >= 0
                if abs_dx <= 94 and dy < 76 and self.melee_cd <= 0.0:
                    self.state = "melee"
                    self.state_timer = 0.50
                    self.melee_struck = False
                    self.vx = 0.0
                elif 135 <= abs_dx <= 490 and dy < 165 and self.throw_cd <= 0.0:
                    self.state = "throw"
                    self.state_timer = 0.46
                    self.throw_fired = False
                    self.vx = 0.0
                else:
                    move_dir = 1 if dx >= 0 else -1
                    if has_ground_ahead(self.rect, move_dir > 0, solid_rects, oneway_rects):
                        self.vx = move_dir * (118.0 if abs_dx < 260 else 94.0)
                    else:
                        self.vx = 0.0
            else:
                if not has_ground_ahead(self.rect, self.patrol_dir > 0, solid_rects, oneway_rects):
                    self.patrol_dir *= -1
                self.facing_right = self.patrol_dir > 0
                self.vx = self.patrol_dir * 78.0

        elif self.state == "melee":
            self.state_timer -= dt
            if not self.melee_struck and self.state_timer <= 0.26:
                self.melee_struck = True
                audio.play("cane")
                effects.trigger_shake(0.14, 6)
                direction = 1 if self.facing_right else -1
                reach_box = pygame.Rect(
                    self.rect.centerx if self.facing_right else self.rect.centerx - 88,
                    self.rect.top + 10,
                    88,
                    self.HEIGHT - 16,
                )
                if player.alive and reach_box.colliderect(player.rect):
                    player.take_damage(24, direction, audio, effects)
            if self.state_timer <= 0.0:
                self.state = "walk"
                self.melee_cd = 1.05

        elif self.state == "throw":
            self.state_timer -= dt
            if not self.throw_fired and self.state_timer <= 0.24:
                self.throw_fired = True
                direction = 1 if self.facing_right else -1
                speed_x = max(270.0, min(440.0, abs_dx * 1.05))
                projectiles.append(
                    Projectile(
                        owner="enemy",
                        kind="bottle",
                        x=self.rect.centerx + direction * 30,
                        y=self.rect.top + 26,
                        vx=direction * speed_x,
                        vy=-295.0,
                        damage=17,
                        life=2.2,
                        text="piwo",
                        gravity=880.0,
                    )
                )
                audio.play("attack_n")
            if self.state_timer <= 0.0:
                self.state = "walk"
                self.throw_cd = random.uniform(1.85, 2.65)

        self.vy = min(MAX_FALL_SPEED, self.vy + GRAVITY * dt)
        self.pos_x, self.pos_y, self.vx, self.vy, self.on_ground, hit_wall = move_and_collide(
            self.rect, self.pos_x, self.pos_y, self.vx, self.vy, dt, solid_rects, oneway_rects
        )
        if hit_wall and self.state == "walk":
            self.patrol_dir *= -1

    def _get_anim(self):
        if self.state == "death":
            return "death", min(23, int(self.death_timer * 24.0))
        if self.state == "hurt" or self.paralyze_timer > 0.0:
            if self.paralyze_timer > 0.0:
                return "hurt", int(self.anim_timer * 24.0) % 24
            h_prog = max(0.0, min(0.999, 1.0 - (self.hurt_timer / 0.24)))
            return "hurt", min(23, int(h_prog * 24))
        if self.state == "melee":
            prog = max(0.0, min(0.999, 1.0 - (self.state_timer / 0.50)))
            return "attack_melee", min(23, int(prog * 24))
        if self.state == "throw":
            prog = max(0.0, min(0.999, 1.0 - (self.state_timer / 0.46)))
            return "attack_throw", min(23, int(prog * 24))
        if abs(self.vx) > 12:
            return "walk", int(self.anim_timer * 24.0) % 24
        return "idle", int(self.anim_timer * 24.0) % 24

    def draw(self, surface, assets, cam_x, cam_y):
        state, idx = self._get_anim()
        frame = assets.get_frame(self.SPRITE_KEY, state, idx, self.facing_right)
        draw_anchored(surface, frame, self.rect, cam_x, cam_y, bottom_margin=6)
        self.draw_hp_and_status(surface, assets, cam_x, cam_y)


class PunkMolotov(BaseEnemy):
    """Punk Miotacz (Molotov Thrower): hurls arcing flaming Molotov cocktails that explode on impact."""

    WIDTH = 46
    HEIGHT = 80
    SPRITE_KEY = "punk_molotov"

    def __init__(self, x, bottom_y, drops_health=False):
        super().__init__(x, bottom_y, max_hp=82, drops_health=drops_health)
        self.vx = 92.0
        self.throw_cd = random.uniform(0.8, 1.7)
        self.melee_cd = 0.0
        self.throw_fired = False
        self.melee_struck = False

    def update(self, dt, player, solid_rects, oneway_rects, projectiles, collectibles, audio, effects):
        self.anim_timer += dt

        if not self.alive:
            self._update_dead(dt, solid_rects, oneway_rects, collectibles)
            return

        if self.paralyze_timer > 0.0:
            self._update_paralyzed(dt, solid_rects, oneway_rects, floating=False)
            return

        self.throw_cd = max(0.0, self.throw_cd - dt)
        self.melee_cd = max(0.0, self.melee_cd - dt)

        if self.hurt_timer > 0:
            self.hurt_timer = max(0.0, self.hurt_timer - dt)
            if self.hurt_timer == 0.0:
                self.state = "walk"

        dx = player.rect.centerx - self.rect.centerx
        dy_signed = player.rect.centery - self.rect.centery
        dy = abs(dy_signed)
        abs_dx = abs(dx)

        if self.state == "walk":
            if player.alive and abs_dx < 620 and dy < 260:
                self.facing_right = dx >= 0
                if abs_dx <= 76 and dy < 68 and self.melee_cd <= 0.0:
                    self.state = "melee"
                    self.state_timer = 0.42
                    self.melee_struck = False
                    self.vx = 0.0
                elif 105 <= abs_dx <= 590 and dy < 235 and self.throw_cd <= 0.0:
                    self.state = "throw"
                    self.state_timer = 0.48
                    self.throw_fired = False
                    self.vx = 0.0
                elif abs_dx < 110:
                    # Tactical grenadier backs up when player crowds him
                    back_dir = -1 if dx >= 0 else 1
                    if has_ground_ahead(self.rect, back_dir > 0, solid_rects, oneway_rects):
                        self.vx = back_dir * 112.0
                    else:
                        self.vx = 0.0
                elif abs_dx > 340:
                    fwd_dir = 1 if dx >= 0 else -1
                    if has_ground_ahead(self.rect, fwd_dir > 0, solid_rects, oneway_rects):
                        self.vx = fwd_dir * 105.0
                    else:
                        self.vx = 0.0
                else:
                    self.vx = 0.0
            else:
                if not has_ground_ahead(self.rect, self.patrol_dir > 0, solid_rects, oneway_rects):
                    self.patrol_dir *= -1
                self.facing_right = self.patrol_dir > 0
                self.vx = self.patrol_dir * 86.0

        elif self.state == "throw":
            self.state_timer -= dt
            if not self.throw_fired and self.state_timer <= 0.24:
                self.throw_fired = True
                direction = 1 if self.facing_right else -1
                speed_x = max(220.0, min(465.0, abs_dx * 1.02))
                vy_arc = -340.0 + max(-150.0, min(90.0, dy_signed * 0.45))
                projectiles.append(
                    Projectile(
                        owner="enemy",
                        kind="molotov",
                        x=self.rect.centerx + direction * 24,
                        y=self.rect.top + 18,
                        vx=direction * speed_x,
                        vy=vy_arc,
                        damage=16,
                        life=2.4,
                        gravity=900.0,
                        explode_radius=68,
                        explode_damage=20,
                        explode_on_end=True,
                    )
                )
                audio.play("attack_n")
            if self.state_timer <= 0.0:
                self.state = "walk"
                self.throw_cd = random.uniform(1.8, 2.6)

        elif self.state == "melee":
            self.state_timer -= dt
            if not self.melee_struck and self.state_timer <= 0.22:
                self.melee_struck = True
                audio.play("cane")
                direction = 1 if self.facing_right else -1
                reach_box = pygame.Rect(
                    self.rect.centerx if self.facing_right else self.rect.centerx - 74,
                    self.rect.top + 10,
                    74,
                    self.HEIGHT - 14,
                )
                if player.alive and reach_box.colliderect(player.rect):
                    player.take_damage(14, direction, audio, effects)
            if self.state_timer <= 0.0:
                self.state = "walk"
                self.melee_cd = 1.0

        self.vy = min(MAX_FALL_SPEED, self.vy + GRAVITY * dt)
        self.pos_x, self.pos_y, self.vx, self.vy, self.on_ground, hit_wall = move_and_collide(
            self.rect, self.pos_x, self.pos_y, self.vx, self.vy, dt, solid_rects, oneway_rects
        )
        if hit_wall and self.state == "walk":
            self.patrol_dir *= -1

    def _get_anim(self):
        if self.state == "death":
            return "death", min(23, int(self.death_timer * 24.0))
        if self.state == "hurt" or self.paralyze_timer > 0.0:
            if self.paralyze_timer > 0.0:
                return "hurt", int(self.anim_timer * 24.0) % 24
            h_prog = max(0.0, min(0.999, 1.0 - (self.hurt_timer / 0.22)))
            return "hurt", min(23, int(h_prog * 24))
        if self.state == "throw":
            prog = max(0.0, min(0.999, 1.0 - (self.state_timer / 0.48)))
            return "attack_throw", min(23, int(prog * 24))
        if self.state == "melee":
            prog = max(0.0, min(0.999, 1.0 - (self.state_timer / 0.42)))
            return "attack_melee", min(23, int(prog * 24))
        if abs(self.vx) > 12:
            return "walk", int(self.anim_timer * 24.0) % 24
        return "idle", int(self.anim_timer * 24.0) % 24

    def draw(self, surface, assets, cam_x, cam_y):
        state, idx = self._get_anim()
        frame = assets.get_frame(self.SPRITE_KEY, state, idx, self.facing_right)
        draw_anchored(surface, frame, self.rect, cam_x, cam_y, bottom_margin=6)
        self.draw_hp_and_status(surface, assets, cam_x, cam_y)
