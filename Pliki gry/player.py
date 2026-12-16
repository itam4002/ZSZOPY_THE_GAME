"""Playable hero entity supporting all 5 band members and their [B] special abilities."""

import math
import random
import pygame

from config import CHARACTERS, COL_CYAN, COL_GOLD, COL_GREEN, COL_RED, GRAVITY, MAX_FALL_SPEED
from physics import draw_anchored, move_and_collide
from projectiles import Projectile


class Player:
    """Controls WASD movement/jump/crouch, N weak melee, M ranged special, and B special ability."""

    def __init__(self, char_id, spawn_x, spawn_y):
        self.cfg = CHARACTERS[char_id]
        self.char_id = char_id
        self.width = self.cfg.get("width", 40)
        self.stand_h = self.cfg.get("stand_h", 76)
        self.crouch_h = self.cfg.get("crouch_h", 48)
        self.rect = pygame.Rect(spawn_x, spawn_y - self.stand_h, self.width, self.stand_h)
        self.pos_x = float(self.rect.x)
        self.pos_y = float(self.rect.y)
        self.vx = 0.0
        self.vy = 0.0

        self.facing_right = True
        self.on_ground = False
        self.crouching = False
        self.drop_timer = 0.0
        self.last_safe_pos = (spawn_x, spawn_y - self.stand_h)

        # Stats & pickups
        self.max_hp = self.cfg["max_hp"]
        self.hp = self.max_hp
        self.money = 0
        self.alive = True

        # Jump feel (coyote time & buffer)
        self.coyote_timer = 0.0
        self.jump_buffer = 0.0
        self.was_w_down = False
        self.was_s_down = False
        self.double_tap_s = 0.0

        # Combat state
        self.melee_cd = 0.0
        self.special_cd = 0.0
        self.attack_type = None   # "n" or "m"
        self.attack_timer = 0.0
        self.attack_duration = 0.24
        self.melee_hit_ids = set()

        self.hurt_timer = 0.0
        self.stun_timer = 0.0
        self.invuln_timer = 0.0
        self.death_timer = 0.0
        self.anim_timer = 0.0
        self.air_timer = 0.0
        self.anim_frame = 0

        # Unified [B] Special Ability / Transformation Mode
        self.special_cfg = self.cfg.get("special_mode")
        self.has_special_mode = self.special_cfg is not None
        self.special_charge = 0.0
        self.special_max_charge = self.special_cfg["max_charge"] if self.special_cfg else 100.0
        self.special_mode_timer = 0.0
        self.special_aura_tick = 0.0
        self.lifesteal_bank = 0.0
        self.regen_bank = 0.0
        self.slow_timer = 0.0
        self.slow_mult = 1.0
        self._pending_projectiles = []

    @property
    def is_special_active(self):
        return self.has_special_mode and self.special_mode_timer > 0.0

    @property
    def is_invulnerable(self):
        return self.is_special_active and bool(self.special_cfg.get("invulnerable", False))

    def get_speed(self):
        spd = self.cfg["speed"]
        if self.is_special_active:
            spd *= self.special_cfg.get("speed_mult", 1.0)
        if self.slow_timer > 0.0:
            spd *= self.slow_mult
        return spd

    def get_jump_speed(self):
        spd = self.cfg["jump_speed"]
        if self.is_special_active:
            spd *= self.special_cfg.get("jump_mult", 1.0)
        return spd

    def get_melee_damage(self):
        if self.is_special_active and "melee_damage_override" in self.special_cfg:
            return int(self.special_cfg["melee_damage_override"])
        mult = self.special_cfg.get("damage_dealt_mult", 1.0) if self.is_special_active else 1.0
        return int(round(self.cfg["melee_damage"] * mult))

    def get_melee_range(self):
        if self.is_special_active and "melee_range_override" in self.special_cfg:
            return int(self.special_cfg["melee_range_override"])
        return self.cfg["melee_range"]

    def get_melee_paralyze(self):
        if self.is_special_active:
            return float(self.special_cfg.get("paralyze_duration", 0.0))
        return 0.0

    def add_special_charge(self, amount, effects):
        if not self.has_special_mode or self.is_special_active or not self.alive:
            return
        if self.special_charge >= self.special_max_charge:
            return
        before = self.special_charge
        self.special_charge = min(self.special_max_charge, self.special_charge + amount)
        if before < self.special_max_charge <= self.special_charge:
            label = self.special_cfg["name"]
            effects.add_text(
                self.rect.centerx,
                self.rect.top - 18,
                f"[B] {label} GOTOWY!",
                self.special_cfg["aura_color"],
                size=18,
                life=1.3,
            )

    def record_damage_dealt(self, dealt_dmg, effects, is_melee=True):
        """Charge [B] when normal, or apply lifesteal while special mode is active."""
        if not self.has_special_mode or not self.alive or dealt_dmg <= 0:
            return
        if self.is_special_active:
            rate = self.special_cfg.get("lifesteal", 0.0)
            if rate > 0.0:
                self.lifesteal_bank += dealt_dmg * rate
                heal_pts = int(self.lifesteal_bank)
                if heal_pts > 0:
                    self.lifesteal_bank -= heal_pts
                    healed = self.heal(heal_pts)
                    if healed > 0:
                        effects.add_text(self.rect.centerx, self.rect.top - 18, f"+{healed} HP", COL_GREEN, size=17)
        else:
            gain = self.special_cfg["melee_gain"] if is_melee else self.special_cfg["special_gain"]
            self.add_special_charge(gain, effects)

    def activate_special_mode(self, audio, effects, projectiles=None):
        if not self.has_special_mode or self.is_special_active or not self.alive:
            return False
        if self.special_charge < self.special_max_charge:
            return False
        self.special_charge = 0.0
        self.lifesteal_bank = 0.0
        self.regen_bank = 0.0
        self.hurt_timer = 0.0
        aura_col = self.special_cfg["aura_color"]

        cast_kind = self.special_cfg.get("cast_projectile")
        if cast_kind == "mega_bitcoin":
            direction = 1 if self.facing_right else -1
            spawn_x = self.rect.centerx + direction * 54
            spawn_y = self.rect.centery - 10
            proj = Projectile(
                owner="player",
                kind="mega_bitcoin",
                x=spawn_x,
                y=spawn_y,
                vx=direction * self.special_cfg["cast_speed"],
                vy=0.0,
                damage=self.special_cfg["cast_damage"],
                life=3.2,
                pierce=6,
                color=COL_GOLD,
            )
            if projectiles is not None:
                projectiles.append(proj)
            else:
                self._pending_projectiles.append(proj)
            self.attack_type = "m"
            self.attack_duration = 0.34
            self.attack_timer = self.attack_duration
        else:
            self.special_mode_timer = self.special_cfg["duration"]

        effects.spawn_burst(self.rect.centerx, self.rect.centery, aura_col, count=22, speed=240, gravity=40)
        bubble_txt = self.special_cfg.get("bubble")
        if bubble_txt:
            effects.add_bubble(
                self.rect.centerx,
                self.rect.top - 12,
                bubble_txt,
                bg_color=self.special_cfg["bubble_bg"],
                text_color=self.special_cfg["bubble_fg"],
                border_color=aura_col,
                life=2.1,
                replace=True,
                tag="player",
            )
        audio.play(self.special_cfg["sfx"])
        return True

    def heal(self, amount):
        before = self.hp
        self.hp = min(self.max_hp, self.hp + amount)
        return self.hp - before

    def apply_stun(self, duration, effects=None):
        """Stun player briefly (e.g. Kamil Destiny's Smagnięcie Chustą)."""
        if not self.alive or self.is_invulnerable or duration <= 0.0:
            return False
        self.stun_timer = max(self.stun_timer, float(duration))
        self.attack_type = None
        self.attack_timer = 0.0
        if effects is not None:
            effects.add_text(self.rect.centerx, self.rect.top - 26, "OGŁUSZONY!", (255, 214, 68), size=19, life=1.1)
        return True

    def take_damage(self, amount, knock_dir, audio, effects, ignore_defense=False):
        if not self.alive or self.invuln_timer > 0 or self.is_invulnerable:
            return False
        if self.is_special_active and not ignore_defense:
            mult = self.special_cfg.get("damage_taken_mult", 1.0)
            amount = max(1, int(round(amount * mult)))
        elif self.is_special_active and ignore_defense and self.special_cfg.get("damage_taken_mult", 1.0) < 1.0:
            effects.add_text(self.rect.centerx, self.rect.top - 30, "PRZEBICIE OBRONY!", COL_CYAN, size=16, life=1.0)

        self.hp = max(0, self.hp - amount)
        self.invuln_timer = 0.95
        self.hurt_timer = 0.24
        self.vx = knock_dir * 260.0
        self.vy = -260.0
        effects.trigger_shake(0.16, 7)
        effects.spawn_burst(self.rect.centerx, self.rect.centery, COL_RED, count=10, speed=210)
        effects.add_text(self.rect.centerx, self.rect.top - 10, f"-{amount}", COL_RED, size=22)
        audio.play("hit")
        if self.hp <= 0:
            self.alive = False
            self.death_timer = 0.0
        return True

    def respawn_from_pit(self, audio, effects):
        """Fall in pit deals 35 HP (0 if invulnerable) and resets to last safe ledge."""
        self.take_damage(35, 0, audio, effects)
        if self.alive:
            sx, sy = self.last_safe_pos
            self.rect.topleft = (sx, sy)
            self.pos_x = float(sx)
            self.pos_y = float(sy)
            self.vx = 0.0
            self.vy = 0.0

    def _set_crouch(self, want_crouch, solid_rects):
        if want_crouch and not self.crouching:
            bottom = self.rect.bottom
            self.rect.height = self.crouch_h
            self.rect.bottom = bottom
            self.pos_y = float(self.rect.y)
            self.crouching = True
        elif not want_crouch and self.crouching:
            test_rect = pygame.Rect(self.rect.x, self.rect.bottom - self.stand_h, self.width, self.stand_h)
            if not any(test_rect.colliderect(b) for b in solid_rects):
                self.rect = test_rect
                self.pos_y = float(self.rect.y)
                self.crouching = False

    def get_active_melee_rect(self):
        """Return melee hitbox during the active strike window of N."""
        if self.attack_type != "n":
            return None
        elapsed = self.attack_duration - self.attack_timer
        if 0.03 <= elapsed <= self.attack_duration - 0.04:
            reach = self.get_melee_range()
            top = self.rect.top + 8
            height = self.rect.height - 14
            if self.facing_right:
                return pygame.Rect(self.rect.centerx + 4, top, reach, height)
            return pygame.Rect(self.rect.centerx - 4 - reach, top, reach, height)
        return None

    def update(self, dt, keys, solid_rects, oneway_rects, projectiles, audio, effects):
        self.anim_timer += dt
        if self._pending_projectiles:
            projectiles.extend(self._pending_projectiles)
            self._pending_projectiles.clear()

        if not self.alive:
            self.death_timer += dt
            self.vy = min(MAX_FALL_SPEED, self.vy + GRAVITY * dt)
            self.vx *= 0.88
            self.pos_x, self.pos_y, self.vx, self.vy, self.on_ground, _ = move_and_collide(
                self.rect, self.pos_x, self.pos_y, self.vx, self.vy, dt, solid_rects, oneway_rects
            )
            return

        # Cooldowns
        self.melee_cd = max(0.0, self.melee_cd - dt)
        self.special_cd = max(0.0, self.special_cd - dt)
        self.invuln_timer = max(0.0, self.invuln_timer - dt)
        self.hurt_timer = max(0.0, self.hurt_timer - dt)
        self.stun_timer = max(0.0, self.stun_timer - dt)
        self.drop_timer = max(0.0, self.drop_timer - dt)
        self.double_tap_s = max(0.0, self.double_tap_s - dt)
        self.slow_timer = max(0.0, self.slow_timer - dt)

        if self.is_special_active:
            was_active = True
            self.special_mode_timer = max(0.0, self.special_mode_timer - dt)

            # Passive HP regen during special mode (e.g. Mati Hippie +1 HP/sec)
            regen = self.special_cfg.get("regen_per_sec", 0.0)
            if regen > 0.0:
                self.regen_bank += dt * regen
                pts = int(self.regen_bank)
                if pts > 0:
                    self.regen_bank -= pts
                    healed = self.heal(pts)
                    if healed > 0:
                        effects.add_text(self.rect.centerx, self.rect.top - 16, f"+{healed} HP", COL_GREEN, size=16)

            self.special_aura_tick += dt
            if self.special_aura_tick >= 0.14:
                self.special_aura_tick = 0.0
                effects.spawn_burst(
                    self.rect.centerx,
                    self.rect.centery,
                    self.special_cfg["aura_color"],
                    count=2,
                    speed=80,
                    size=4,
                    life=0.45,
                    gravity=-35,
                )

            if was_active and self.special_mode_timer <= 0.0:
                post_slow = self.special_cfg.get("post_slow_duration", 0.0)
                if post_slow > 0.0:
                    self.slow_timer = post_slow
                    self.slow_mult = self.special_cfg.get("post_slow_mult", 0.5)
                    effects.add_text(self.rect.centerx, self.rect.top - 22, "ZJAZD! 50% PRĘDKOŚCI (3s)", (255, 168, 72), size=17, life=1.8)

        if keys[pygame.K_b] and self.stun_timer <= 0.0:
            self.activate_special_mode(audio, effects, projectiles=projectiles)

        if self.attack_timer > 0:
            self.attack_timer = max(0.0, self.attack_timer - dt)
            if self.attack_timer == 0.0:
                self.attack_type = None

        stunned = self.stun_timer > 0.0

        # Movement input (WASD)
        move_dir = 0
        if not stunned:
            if keys[pygame.K_a]:
                move_dir -= 1
            if keys[pygame.K_d]:
                move_dir += 1

        s_down = keys[pygame.K_s] and not stunned
        s_pressed = s_down and not self.was_s_down
        self.was_s_down = s_down

        if s_pressed:
            if self.double_tap_s > 0 and self.on_ground:
                self.drop_timer = 0.22
                self.on_ground = False
                self.double_tap_s = 0.0
            else:
                self.double_tap_s = 0.26

        if s_down and keys[pygame.K_SPACE] and self.on_ground:
            self.drop_timer = 0.22
            self.on_ground = False

        want_crouch = s_down and self.on_ground and self.drop_timer <= 0
        self._set_crouch(want_crouch, solid_rects)

        if self.hurt_timer <= 0:
            if move_dir != 0:
                self.facing_right = move_dir > 0
            target_vx = move_dir * self.get_speed() * (0.48 if self.crouching else 1.0)
            accel = 18.0 if self.on_ground else 11.0
            self.vx += (target_vx - self.vx) * min(1.0, accel * dt)
            if abs(self.vx) < 4 and move_dir == 0:
                self.vx = 0.0

        # Jump (W)
        w_down = keys[pygame.K_w] and not stunned
        if w_down and not self.was_w_down:
            self.jump_buffer = 0.12
        self.was_w_down = w_down

        if self.on_ground:
            self.coyote_timer = 0.10
            self.air_timer = 0.0
        else:
            self.coyote_timer = max(0.0, self.coyote_timer - dt)
            self.air_timer += dt
        self.jump_buffer = max(0.0, self.jump_buffer - dt)

        if self.jump_buffer > 0 and self.coyote_timer > 0 and self.hurt_timer <= 0:
            self._set_crouch(False, solid_rects)
            self.vy = -self.get_jump_speed()
            self.on_ground = False
            self.coyote_timer = 0.0
            self.jump_buffer = 0.0
            effects.spawn_dust(self.rect.centerx, self.rect.bottom, count=5)
            audio.play("jump")

        if not w_down and self.vy < -240.0:
            self.vy *= 0.85

        # Combat: N (melee) & M (ranged/special)
        melee_cd_mult = self.special_cfg.get("melee_cooldown_mult", 1.0) if self.is_special_active else 1.0
        spec_cd_mult = self.special_cfg.get("special_cooldown_mult", 1.0) if self.is_special_active else 1.0

        if self.hurt_timer <= 0 and not stunned:
            if keys[pygame.K_n] and self.melee_cd <= 0 and self.attack_type is None:
                self.attack_type = "n"
                self.attack_duration = max(0.14, 0.22 * melee_cd_mult)
                self.attack_timer = self.attack_duration
                self.melee_cd = self.cfg["melee_cooldown"] * melee_cd_mult
                self.melee_hit_ids.clear()
                audio.play("attack_n")
            elif keys[pygame.K_m] and self.special_cd <= 0 and self.attack_type is None:
                self.attack_type = "m"
                self.attack_duration = max(0.16, 0.28 * spec_cd_mult)
                self.attack_timer = self.attack_duration
                self.special_cd = self.cfg["special_cooldown"] * spec_cd_mult
                self._fire_special(projectiles, effects, audio)

        # Gravity & collisions
        self.vy = min(MAX_FALL_SPEED, self.vy + GRAVITY * dt)
        was_on_ground = self.on_ground
        self.pos_x, self.pos_y, self.vx, self.vy, self.on_ground, _ = move_and_collide(
            self.rect,
            self.pos_x,
            self.pos_y,
            self.vx,
            self.vy,
            dt,
            solid_rects,
            oneway_rects,
            drop_through=(self.drop_timer > 0),
        )
        if self.on_ground and not was_on_ground:
            effects.spawn_dust(self.rect.centerx, self.rect.bottom, count=6)

        if self.on_ground and not self.crouching:
            self.last_safe_pos = (self.rect.x, self.rect.y)

    def _fire_special(self, projectiles, effects, audio):
        direction = 1 if self.facing_right else -1
        spawn_x = self.rect.centerx + direction * 28
        spawn_y = self.rect.centery - 6
        if self.is_special_active and "special_damage_override" in self.special_cfg:
            dmg = int(self.special_cfg["special_damage_override"])
        else:
            dmg_mult = self.special_cfg.get("damage_dealt_mult", 1.0) if self.is_special_active else 1.0
            dmg = int(round(self.cfg["special_damage"] * dmg_mult))

        proj_kind = None
        if self.is_special_active:
            proj_kind = self.special_cfg.get("special_proj_kind")
        if not proj_kind:
            proj_kind = self.cfg.get("special_proj_kind", "sonic")

        if proj_kind == "viking_axe":
            projectiles.append(
                Projectile(
                    owner="player", kind="viking_axe", x=spawn_x, y=spawn_y,
                    vx=direction * (self.cfg["special_speed"] * 0.92), vy=0.0,
                    damage=dmg, life=1.15, pierce=2, color=COL_RED,
                )
            )
            effects.spawn_burst(spawn_x, spawn_y, COL_RED, count=10, speed=180, gravity=0)
        elif proj_kind == "syringe":
            para = self.special_cfg.get("paralyze_duration", 2.2)
            for dy in (-10, 7):
                projectiles.append(
                    Projectile(
                        owner="player", kind="syringe", x=spawn_x, y=spawn_y + dy,
                        vx=direction * 760.0, vy=0.0,
                        damage=max(16, int(dmg * 0.55)), life=0.95, pierce=1,
                        color=COL_GREEN, paralyze_dur=para,
                    )
                )
            effects.spawn_burst(spawn_x, spawn_y, COL_GREEN, count=8, speed=150, gravity=0)
        elif proj_kind == "dzem_lp":
            projectiles.append(
                Projectile(
                    owner="player", kind="dzem_lp", x=spawn_x, y=spawn_y,
                    vx=direction * self.cfg["special_speed"], vy=0.0,
                    damage=dmg, life=1.25, pierce=2, color=(235, 146, 68),
                )
            )
            effects.spawn_burst(spawn_x, spawn_y, (235, 146, 68), count=8, speed=160, gravity=0)
        elif proj_kind == "minion_grenade":
            projectiles.append(
                Projectile(
                    owner="player", kind="minion_grenade", x=spawn_x, y=spawn_y - 6,
                    vx=direction * self.cfg["special_speed"], vy=-340.0,
                    damage=0, life=3.0, pierce=1, gravity=1320.0,
                    color=COL_GOLD, bounces_left=random.choice((2, 3)),
                    explode_radius=128, explode_damage=dmg, explode_on_end=True,
                )
            )
            effects.spawn_burst(spawn_x, spawn_y, COL_GOLD, count=8, speed=150, gravity=0)
        elif proj_kind == "batarang":
            projectiles.append(
                Projectile(
                    owner="player", kind="batarang", x=spawn_x, y=spawn_y,
                    vx=direction * 740.0, vy=0.0,
                    damage=dmg, life=1.15, pierce=2, color=(88, 134, 255),
                )
            )
            effects.spawn_burst(spawn_x, spawn_y, (88, 134, 255), count=10, speed=170, gravity=0)
        elif proj_kind == "sonic":
            projectiles.append(
                Projectile(
                    owner="player", kind="sonic", x=spawn_x, y=spawn_y,
                    vx=direction * self.cfg["special_speed"], vy=0.0,
                    damage=dmg, life=0.95, pierce=2, color=COL_GOLD,
                )
            )
            effects.spawn_burst(spawn_x, spawn_y, COL_GOLD, count=7, speed=140, gravity=0)
        elif proj_kind == "bass_bolt":
            projectiles.append(
                Projectile(
                    owner="player", kind="bass_bolt", x=spawn_x, y=spawn_y,
                    vx=direction * self.cfg["special_speed"], vy=0.0,
                    damage=dmg, life=1.05, pierce=1, color=COL_CYAN,
                )
            )
            effects.spawn_burst(spawn_x, spawn_y, COL_CYAN, count=8, speed=160, gravity=0)
        else:
            projectiles.append(
                Projectile(
                    owner="player", kind="bitcoin", x=spawn_x, y=spawn_y,
                    vx=direction * self.cfg["special_speed"], vy=0.0,
                    damage=dmg, life=1.55, pierce=1, color=COL_GOLD,
                )
            )
            effects.spawn_burst(spawn_x, spawn_y, COL_GOLD, count=10, speed=175, gravity=0)
        audio.play("attack_m")

    def _get_anim_state_and_index(self):
        if not self.alive:
            return "death", min(23, int(self.death_timer * 24.0))
        if self.hurt_timer > 0:
            h_prog = max(0.0, min(0.999, 1.0 - (self.hurt_timer / 0.22)))
            return "hurt", min(23, int(h_prog * 24))
        if self.stun_timer > 0:
            return "hurt", int(self.anim_timer * 24.0) % 24
        if self.attack_type == "n":
            prog = max(0.0, min(0.999, 1.0 - (self.attack_timer / self.attack_duration)))
            return "attack_n", min(23, int(prog * 24))
        if self.attack_type == "m":
            prog = max(0.0, min(0.999, 1.0 - (self.attack_timer / self.attack_duration)))
            return "attack_m", min(23, int(prog * 24))
        if not self.on_ground:
            return "jump", int(self.air_timer * 24.0) % 24
        if self.crouching:
            return "crouch", int(self.anim_timer * 24.0) % 24
        if abs(self.vx) > 25:
            return "run", int(self.anim_timer * 24.0) % 24
        return "idle", int(self.anim_timer * 24.0) % 24

    def draw(self, surface, assets, cam_x, cam_y):
        state, idx = self._get_anim_state_and_index()
        if self.is_special_active and self.special_cfg.get("anim_key"):
            sprite_key = self.special_cfg["anim_key"]
        else:
            sprite_key = self.char_id
        frame = assets.get_frame(sprite_key, state, idx, self.facing_right)

        if self.is_special_active:
            col = self.special_cfg["aura_color"]
            pulse = int(42 + 6 * math.sin(self.anim_timer * 7.0))
            aura = pygame.Surface((pulse * 2 + 12, pulse * 2 + 12), pygame.SRCALPHA)
            acx, acy = aura.get_width() // 2, aura.get_height() // 2
            pygame.draw.circle(aura, (*col, 50), (acx, acy), pulse)
            pygame.draw.circle(aura, (*col, 165), (acx, acy), pulse, 2)
            ax = self.rect.centerx - acx - int(cam_x)
            ay = self.rect.centery - 6 - acy - int(cam_y)
            surface.blit(aura, (ax, ay))

        if self.slow_timer > 0.0:
            s_badge = pygame.Surface((36, 10), pygame.SRCALPHA)
            pygame.draw.rect(s_badge, (255, 128, 42, 200), (0, 0, 36, 10), border_radius=4)
            surface.blit(s_badge, (self.rect.centerx - 18 - int(cam_x), self.rect.top - 14 - int(cam_y)))

        if self.stun_timer > 0.0 and self.alive:
            scx = self.rect.centerx - int(cam_x)
            scy = self.rect.top - 16 - int(cam_y)
            for k in range(3):
                ang = self.anim_timer * 7.5 + k * (2.0 * math.pi / 3.0)
                sx = int(scx + math.cos(ang) * 18)
                sy = int(scy + math.sin(ang) * 6)
                pygame.draw.circle(surface, (232, 48, 56), (sx, sy), 4)
                pygame.draw.circle(surface, COL_GOLD, (sx, sy), 2)

        blink = 135 if (self.invuln_timer > 0 and not self.is_invulnerable and int(self.invuln_timer * 18) % 2 == 0 and self.alive) else 255
        draw_anchored(surface, frame, self.rect, cam_x, cam_y, bottom_margin=6, blink_alpha=blink)
