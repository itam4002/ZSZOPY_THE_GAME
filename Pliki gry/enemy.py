"""Base enemy logic (paralysis, loot, HP bar) and Stara Baba enemy AI."""

import random
import pygame

from config import BABA_INSULTS, COL_GOLD, COL_GREEN, COL_RED, GRAVITY, MAX_FALL_SPEED
from physics import draw_anchored, has_ground_ahead, move_and_collide
from projectiles import Projectile


class BaseEnemy:
    """Shared enemy behavior: paralysis, damage reactions, loot drops, and HP/status bars."""

    WIDTH = 48
    HEIGHT = 78
    SPRITE_KEY = "enemy"

    def __init__(self, x, bottom_y, max_hp=70, drops_health=False):
        self.rect = pygame.Rect(x, bottom_y - self.HEIGHT, self.WIDTH, self.HEIGHT)
        self.pos_x = float(self.rect.x)
        self.pos_y = float(self.rect.y)
        self.vx = 0.0
        self.vy = 0.0
        self.facing_right = random.choice([True, False])
        self.patrol_dir = 1 if self.facing_right else -1
        self.on_ground = False

        self.max_hp = max_hp
        self.hp = max_hp
        self.alive = True
        self.removed = False
        self.drops_health = drops_health
        self.dropped_loot = False

        self.state = "walk"
        self.state_timer = 0.0
        self.hurt_timer = 0.0
        self.paralyze_timer = 0.0
        self.death_timer = 0.0
        self.anim_timer = random.uniform(0.0, 2.0)

    def paralyze(self, duration, effects=None):
        """Immobilizes enemy from Mati's Hippie syringe attacks."""
        if not self.alive or duration <= 0.0:
            return
        was = self.paralyze_timer > 0.0
        self.paralyze_timer = max(self.paralyze_timer, duration)
        self.vx = 0.0
        if effects and not was:
            effects.spawn_burst(self.rect.centerx, self.rect.centery, COL_GREEN, count=6, speed=120)
            effects.add_text(self.rect.centerx, self.rect.top - 22, "PARALIŻ!", COL_GREEN, size=16, life=1.0)

    def take_damage(self, amount, knock_dir, audio, effects):
        if not self.alive:
            return False
        self.hp = max(0, self.hp - amount)
        self.hurt_timer = 0.22
        if self.paralyze_timer <= 0:
            self.state = "hurt"
        self.vx = knock_dir * 210.0
        self.vy = -180.0
        effects.spawn_burst(self.rect.centerx, self.rect.centery, COL_GOLD, count=8, speed=180)
        effects.add_text(self.rect.centerx, self.rect.top - 8, f"-{amount}", (255, 225, 110), size=19)
        audio.play("hit")
        if self.hp <= 0:
            self.alive = False
            self.state = "death"
            self.paralyze_timer = 0.0
            self.death_timer = 0.0
        return True

    def _update_dead(self, dt, solid_rects, oneway_rects, collectibles):
        self.death_timer += dt
        self.vx *= 0.85
        self.vy = min(MAX_FALL_SPEED, self.vy + GRAVITY * dt)
        self.pos_x, self.pos_y, self.vx, self.vy, self.on_ground, _ = move_and_collide(
            self.rect, self.pos_x, self.pos_y, self.vx, self.vy, dt, solid_rects, oneway_rects
        )
        if not self.dropped_loot:
            self.dropped_loot = True
            collectibles.spawn_drop("money", self.rect.centerx, self.rect.top + 10)
            if self.drops_health:
                collectibles.spawn_drop("health", self.rect.centerx + 24, self.rect.top + 6)
        if self.death_timer > 0.9:
            self.removed = True

    def _update_paralyzed(self, dt, solid_rects, oneway_rects, floating=False):
        self.paralyze_timer = max(0.0, self.paralyze_timer - dt)
        self.vx *= 0.78
        if not floating:
            self.vy = min(MAX_FALL_SPEED, self.vy + GRAVITY * dt)
            self.pos_x, self.pos_y, self.vx, self.vy, self.on_ground, _ = move_and_collide(
                self.rect, self.pos_x, self.pos_y, self.vx, self.vy, dt, solid_rects, oneway_rects
            )
        else:
            self.vy *= 0.78
            self.pos_x += self.vx * dt
            self.pos_y += self.vy * dt
            self.rect.topleft = (int(self.pos_x), int(self.pos_y))

    def draw_hp_and_status(self, surface, assets, cam_x, cam_y):
        if self.alive and self.paralyze_timer > 0.0:
            px = self.rect.centerx - int(cam_x)
            py = self.rect.top - 18 - int(cam_y)
            pygame.draw.circle(surface, (112, 245, 132), (px - 10, py), 4)
            pygame.draw.circle(surface, (195, 255, 132), (px, py - 3), 5)
            pygame.draw.circle(surface, (112, 245, 132), (px + 10, py), 4)
        if self.alive and self.hp < self.max_hp:
            bar_w = 46
            bx = self.rect.centerx - bar_w // 2 - int(cam_x)
            by = self.rect.top - 12 - int(cam_y)
            pygame.draw.rect(surface, (28, 28, 34), (bx - 1, by - 1, bar_w + 2, 7))
            fill = int(bar_w * (self.hp / self.max_hp))
            pygame.draw.rect(surface, COL_RED, (bx, by, fill, 5))


class StaraBaba(BaseEnemy):
    """Enemy with cane melee ('uderzenie z laski') and ranged censored insults."""

    WIDTH = 48
    HEIGHT = 78
    SPRITE_KEY = "enemy"

    def __init__(self, x, bottom_y, drops_health=False):
        super().__init__(x, bottom_y, max_hp=70, drops_health=drops_health)
        self.vx = 95.0
        self.cane_cd = 0.0
        self.insult_cd = random.uniform(0.8, 1.8)
        self.cane_struck = False
        self.insult_fired = False

    def update(self, dt, player, solid_rects, oneway_rects, projectiles, collectibles, audio, effects):
        self.anim_timer += dt

        if not self.alive:
            self._update_dead(dt, solid_rects, oneway_rects, collectibles)
            return

        if self.paralyze_timer > 0.0:
            self._update_paralyzed(dt, solid_rects, oneway_rects, floating=False)
            return

        self.cane_cd = max(0.0, self.cane_cd - dt)
        self.insult_cd = max(0.0, self.insult_cd - dt)

        if self.hurt_timer > 0:
            self.hurt_timer = max(0.0, self.hurt_timer - dt)
            if self.hurt_timer == 0.0:
                self.state = "walk"

        dx = player.rect.centerx - self.rect.centerx
        dy = abs(player.rect.centery - self.rect.centery)
        abs_dx = abs(dx)

        if self.state == "walk":
            if player.alive and abs_dx < 520 and dy < 180:
                self.facing_right = dx >= 0
                if abs_dx <= 88 and dy < 72 and self.cane_cd <= 0:
                    self.state = "cane"
                    self.state_timer = 0.48
                    self.cane_struck = False
                    self.vx = 0.0
                elif 125 <= abs_dx <= 490 and dy < 110 and self.insult_cd <= 0:
                    self.state = "insult"
                    self.state_timer = 0.45
                    self.insult_fired = False
                    self.vx = 0.0
                else:
                    move_dir = 1 if dx >= 0 else -1
                    if has_ground_ahead(self.rect, move_dir > 0, solid_rects, oneway_rects):
                        self.vx = move_dir * (128.0 if abs_dx < 260 else 95.0)
                    else:
                        self.vx = 0.0
            else:
                if not has_ground_ahead(self.rect, self.patrol_dir > 0, solid_rects, oneway_rects):
                    self.patrol_dir *= -1
                self.facing_right = self.patrol_dir > 0
                self.vx = self.patrol_dir * 82.0

        elif self.state == "cane":
            self.state_timer -= dt
            if not self.cane_struck and self.state_timer <= 0.28:
                self.cane_struck = True
                audio.play("cane")
                direction = 1 if self.facing_right else -1
                reach_box = pygame.Rect(
                    self.rect.centerx if self.facing_right else self.rect.centerx - 74,
                    self.rect.top + 10,
                    74,
                    self.HEIGHT - 16,
                )
                if player.alive and reach_box.colliderect(player.rect):
                    player.take_damage(18, direction, audio, effects)
            if self.state_timer <= 0:
                self.state = "walk"
                self.cane_cd = 1.05

        elif self.state == "insult":
            self.state_timer -= dt
            if not self.insult_fired and self.state_timer <= 0.24:
                self.insult_fired = True
                direction = 1 if self.facing_right else -1
                insult_text = random.choice(BABA_INSULTS)
                proj_y = self.rect.top + 22
                projectiles.append(
                    Projectile(
                        owner="enemy",
                        kind="insult",
                        x=self.rect.centerx + direction * 34,
                        y=proj_y,
                        vx=direction * 355.0,
                        vy=-22.0,
                        damage=14,
                        life=2.1,
                        text=insult_text,
                        gravity=28.0,
                    )
                )
                audio.play("insult")
            if self.state_timer <= 0:
                self.state = "walk"
                self.insult_cd = random.uniform(1.75, 2.55)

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
        if self.state == "cane":
            prog = max(0.0, min(0.999, 1.0 - (self.state_timer / 0.48)))
            return "attack_cane", min(23, int(prog * 24))
        if self.state == "insult":
            prog = max(0.0, min(0.999, 1.0 - (self.state_timer / 0.45)))
            return "attack_insult", min(23, int(prog * 24))
        if abs(self.vx) > 12:
            return "walk", int(self.anim_timer * 24.0) % 24
        return "idle", int(self.anim_timer * 24.0) % 24

    def draw(self, surface, assets, cam_x, cam_y):
        state, idx = self._get_anim()
        frame = assets.get_frame(self.SPRITE_KEY, state, idx, self.facing_right)
        draw_anchored(surface, frame, self.rect, cam_x, cam_y, bottom_margin=6)
        self.draw_hp_and_status(surface, assets, cam_x, cam_y)
