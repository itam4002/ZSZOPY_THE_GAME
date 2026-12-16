"""Baltic Beach enemies: Mewa (flying seagull that ascends and poops) and Menel."""

import math
import random
import pygame

from config import GRAVITY, MAX_FALL_SPEED
from enemy import BaseEnemy
from physics import draw_anchored, has_ground_ahead, move_and_collide
from projectiles import Projectile


class Mewa(BaseEnemy):
    """Baltic seagull: patrols in flight, ascends upward, and drops poop projectiles."""

    WIDTH = 48
    HEIGHT = 38
    SPRITE_KEY = "mewa"

    def __init__(self, x, sky_y, patrol_span=190, drops_health=False):
        super().__init__(x, sky_y + self.HEIGHT, max_hp=48, drops_health=drops_health)
        self.home_x = float(x)
        self.base_y = float(sky_y)
        self.target_y = float(sky_y)
        self.patrol_span = float(patrol_span)
        self.vx = 135.0
        self.state = "fly"
        self.poop_cd = random.uniform(0.9, 1.8)
        self.ascend_cd = random.uniform(2.2, 3.6)
        self.ascend_timer = 0.0
        self.poop_fired = False

    def update(self, dt, player, solid_rects, oneway_rects, projectiles, collectibles, audio, effects):
        self.anim_timer += dt

        if not self.alive:
            self._update_dead(dt, solid_rects, oneway_rects, collectibles)
            return

        if self.paralyze_timer > 0.0:
            self._update_paralyzed(dt, solid_rects, oneway_rects, floating=True)
            return

        self.poop_cd = max(0.0, self.poop_cd - dt)
        self.ascend_cd = max(0.0, self.ascend_cd - dt)

        if self.hurt_timer > 0:
            self.hurt_timer = max(0.0, self.hurt_timer - dt)
            if self.hurt_timer == 0.0 and self.state == "hurt":
                self.state = "fly"

        dx = player.rect.centerx - self.rect.centerx
        abs_dx = abs(dx)

        # Ascend upward when player threatens from below or on timer ("podlatywać w górę")
        if self.ascend_timer > 0.0:
            self.ascend_timer = max(0.0, self.ascend_timer - dt)
            self.target_y = max(130.0, self.base_y - 115.0)
        else:
            self.target_y = self.base_y

        if (
            self.state == "fly"
            and self.ascend_cd <= 0.0
            and player.alive
            and abs_dx < 170
            and player.rect.top < self.rect.bottom + 140
        ):
            self.ascend_timer = 1.65
            self.ascend_cd = random.uniform(3.0, 4.5)
            audio.play("mewa")

        if self.state == "fly":
            if player.alive and abs_dx < 440 and abs(player.rect.centerx - self.home_x) < self.patrol_span + 280:
                move_dir = 1 if dx >= 0 else -1
                if abs_dx > 28:
                    self.vx = move_dir * 165.0
                self.facing_right = dx >= 0
                # Drop poop when flying above the player
                if abs_dx < 110 and self.rect.bottom < player.rect.top + 30 and self.poop_cd <= 0.0:
                    self.state = "poop"
                    self.state_timer = 0.36
                    self.poop_fired = False
            else:
                if self.pos_x < self.home_x - self.patrol_span:
                    self.patrol_dir = 1
                elif self.pos_x > self.home_x + self.patrol_span:
                    self.patrol_dir = -1
                self.facing_right = self.patrol_dir > 0
                self.vx = self.patrol_dir * 130.0

        elif self.state == "poop":
            self.state_timer -= dt
            self.vx *= 0.92
            if not self.poop_fired and self.state_timer <= 0.18:
                self.poop_fired = True
                projectiles.append(
                    Projectile(
                        owner="enemy",
                        kind="mewa_poop",
                        x=self.rect.centerx,
                        y=self.rect.bottom - 2,
                        vx=self.vx * 0.25,
                        vy=145.0,
                        damage=14,
                        life=2.2,
                        gravity=920.0,
                    )
                )
                audio.play("mewa")
            if self.state_timer <= 0.0:
                self.state = "fly"
                self.poop_cd = random.uniform(1.4, 2.2)

        desired_y = self.target_y + math.sin(self.anim_timer * 4.5) * 14.0
        self.vy = (desired_y - self.pos_y) * 3.8
        self.pos_x += self.vx * dt
        max_wander = self.patrol_span + 220.0
        self.pos_x = max(self.home_x - max_wander, min(self.home_x + max_wander, self.pos_x))
        self.pos_y += self.vy * dt
        self.rect.topleft = (int(self.pos_x), int(self.pos_y))

        # Contact damage if bumping player mid-air
        if player.alive and self.hurt_timer <= 0 and self.rect.colliderect(player.rect):
            knock = 1 if player.rect.centerx >= self.rect.centerx else -1
            player.take_damage(12, knock, audio, effects)

    def _get_anim(self):
        if self.state == "death":
            return "death", min(23, int(self.death_timer * 24.0))
        if self.state == "hurt" or self.paralyze_timer > 0.0:
            return "hurt", int(self.anim_timer * 24.0) % 24
        if self.state == "poop":
            prog = max(0.0, min(0.999, 1.0 - (self.state_timer / 0.36)))
            return "poop", min(23, int(prog * 24))
        return "fly", int(self.anim_timer * 24.0) % 24

    def draw(self, surface, assets, cam_x, cam_y):
        state, idx = self._get_anim()
        frame = assets.get_frame(self.SPRITE_KEY, state, idx, self.facing_right)
        draw_anchored(surface, frame, self.rect, cam_x, cam_y, bottom_margin=4)
        self.draw_hp_and_status(surface, assets, cam_x, cam_y)


class Menel(BaseEnemy):
    """Baltic Beach vagrant: swings broken beer bottle up close and hurls bottles."""

    WIDTH = 46
    HEIGHT = 76
    SPRITE_KEY = "menel"

    def __init__(self, x, bottom_y, drops_health=False):
        super().__init__(x, bottom_y, max_hp=88, drops_health=drops_health)
        self.vx = 98.0
        self.bottle_cd = 0.0
        self.throw_cd = random.uniform(1.0, 2.0)
        self.melee_struck = False
        self.throw_fired = False

    def update(self, dt, player, solid_rects, oneway_rects, projectiles, collectibles, audio, effects):
        self.anim_timer += dt

        if not self.alive:
            self._update_dead(dt, solid_rects, oneway_rects, collectibles)
            return

        if self.paralyze_timer > 0.0:
            self._update_paralyzed(dt, solid_rects, oneway_rects, floating=False)
            return

        self.bottle_cd = max(0.0, self.bottle_cd - dt)
        self.throw_cd = max(0.0, self.throw_cd - dt)

        if self.hurt_timer > 0:
            self.hurt_timer = max(0.0, self.hurt_timer - dt)
            if self.hurt_timer == 0.0:
                self.state = "walk"

        dx = player.rect.centerx - self.rect.centerx
        dy = abs(player.rect.centery - self.rect.centery)
        abs_dx = abs(dx)

        if self.state == "walk":
            if player.alive and abs_dx < 540 and dy < 200:
                self.facing_right = dx >= 0
                if abs_dx <= 84 and dy < 72 and self.bottle_cd <= 0:
                    self.state = "bottle"
                    self.state_timer = 0.46
                    self.melee_struck = False
                    self.vx = 0.0
                elif 130 <= abs_dx <= 500 and dy < 160 and self.throw_cd <= 0:
                    self.state = "throw"
                    self.state_timer = 0.44
                    self.throw_fired = False
                    self.vx = 0.0
                else:
                    move_dir = 1 if dx >= 0 else -1
                    if has_ground_ahead(self.rect, move_dir > 0, solid_rects, oneway_rects):
                        self.vx = move_dir * (135.0 if abs_dx < 260 else 102.0)
                    else:
                        self.vx = 0.0
            else:
                if not has_ground_ahead(self.rect, self.patrol_dir > 0, solid_rects, oneway_rects):
                    self.patrol_dir *= -1
                self.facing_right = self.patrol_dir > 0
                self.vx = self.patrol_dir * 86.0

        elif self.state == "bottle":
            self.state_timer -= dt
            if not self.melee_struck and self.state_timer <= 0.25:
                self.melee_struck = True
                audio.play("cane")
                direction = 1 if self.facing_right else -1
                reach_box = pygame.Rect(
                    self.rect.centerx if self.facing_right else self.rect.centerx - 76,
                    self.rect.top + 8,
                    76,
                    self.HEIGHT - 14,
                )
                if player.alive and reach_box.colliderect(player.rect):
                    player.take_damage(20, direction, audio, effects)
            if self.state_timer <= 0:
                self.state = "walk"
                self.bottle_cd = 1.0

        elif self.state == "throw":
            self.state_timer -= dt
            if not self.throw_fired and self.state_timer <= 0.22:
                self.throw_fired = True
                direction = 1 if self.facing_right else -1
                speed_x = max(260.0, min(430.0, abs_dx * 1.05))
                projectiles.append(
                    Projectile(
                        owner="enemy",
                        kind="bottle",
                        x=self.rect.centerx + direction * 26,
                        y=self.rect.top + 22,
                        vx=direction * speed_x,
                        vy=-285.0,
                        damage=16,
                        life=2.2,
                        text="piwo",
                        gravity=880.0,
                    )
                )
                audio.play("attack_n")
            if self.state_timer <= 0:
                self.state = "walk"
                self.throw_cd = random.uniform(1.65, 2.45)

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
            return "hurt", int(self.anim_timer * 24.0) % 24
        if self.state == "bottle":
            prog = max(0.0, min(0.999, 1.0 - (self.state_timer / 0.46)))
            return "attack_bottle", min(23, int(prog * 24))
        if self.state == "throw":
            prog = max(0.0, min(0.999, 1.0 - (self.state_timer / 0.44)))
            return "attack_throw", min(23, int(prog * 24))
        if abs(self.vx) > 12:
            return "walk", int(self.anim_timer * 24.0) % 24
        return "idle", int(self.anim_timer * 24.0) % 24

    def draw(self, surface, assets, cam_x, cam_y):
        state, idx = self._get_anim()
        frame = assets.get_frame(self.SPRITE_KEY, state, idx, self.facing_right)
        draw_anchored(surface, frame, self.rect, cam_x, cam_y, bottom_margin=6)
        self.draw_hp_and_status(surface, assets, cam_x, cam_y)
