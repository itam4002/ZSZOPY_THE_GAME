"""Main Game state machine, fullscreen scaling, camera, explosions, and combat loop."""

import pygame

from assets import AssetStore
from audio import SoundManager
from config import CHAR_ORDER, COL_GOLD, FPS, LEVEL_ORDER, SCREEN_H, SCREEN_W, TITLE
from level import Level
from particles import EffectManager
from player import Player
from ui import GameUI


class Game:
    """Orchestrates title/character+level select, gameplay, explosions, boss fights, and end screens."""

    def __init__(self, start_fullscreen=True):
        pygame.init()
        self.fullscreen = start_fullscreen
        self.canvas = pygame.Surface((SCREEN_W, SCREEN_H))
        self.screen = None
        self.viewport = pygame.Rect(0, 0, SCREEN_W, SCREEN_H)
        self.view_scale = 1.0
        self._apply_display_mode()
        pygame.display.set_caption(TITLE)
        self.clock = pygame.time.Clock()

        self.assets = AssetStore()
        self.audio = SoundManager()
        self.ui = GameUI()

        self.state = "MENU"  # MENU, PLAYING, PAUSED, VICTORY, GAME_OVER
        self.selected_char = "bartek"
        self.selected_level = "szopa"
        self.anim_time = 0.0

        self.level = None
        self.player = None
        self.projectiles = []
        self.effects = EffectManager()
        self.cam_x = 0.0
        self.cam_y = 0.0
        self.enemies_defeated = 0
        self.play_time = 0.0
        self.gameover_wait = 0.0

    def _apply_display_mode(self):
        if self.fullscreen:
            try:
                sizes = pygame.display.get_desktop_sizes()
                dw, dh = sizes[0] if sizes else (0, 0)
            except Exception:
                dw, dh = 0, 0
            try:
                if dw > 0 and dh > 0:
                    self.screen = pygame.display.set_mode((dw, dh), pygame.FULLSCREEN)
                else:
                    self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H), pygame.FULLSCREEN)
            except pygame.error:
                self.fullscreen = False
                self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H), pygame.RESIZABLE)
        else:
            self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H), pygame.RESIZABLE)
        self._update_viewport()

    def _update_viewport(self):
        sw, sh = self.screen.get_size()
        scale = min(sw / float(SCREEN_W), sh / float(SCREEN_H))
        vw = max(1, int(round(SCREEN_W * scale)))
        vh = max(1, int(round(SCREEN_H * scale)))
        vx = (sw - vw) // 2
        vy = (sh - vh) // 2
        self.viewport = pygame.Rect(vx, vy, vw, vh)
        self.view_scale = scale

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        self._apply_display_mode()

    def _screen_to_canvas(self, pos):
        mx, my = pos
        cx = int((mx - self.viewport.x) / max(0.001, self.view_scale))
        cy = int((my - self.viewport.y) / max(0.001, self.view_scale))
        return cx, cy

    def start_level(self, char_id, level_id=None):
        self.selected_char = char_id
        if level_id is not None:
            self.selected_level = level_id
        self.level = Level(self.selected_level)
        sx, sy = self.level.spawn_point
        self.player = Player(char_id, sx, sy)
        self.projectiles = []
        self.effects = EffectManager()
        self.cam_x = 0.0
        self.cam_y = 0.0
        self.enemies_defeated = 0
        self.play_time = 0.0
        self.gameover_wait = 0.0
        self.state = "PLAYING"
        self.audio.start_music()

    def _handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False

            if event.type == pygame.VIDEORESIZE and not self.fullscreen:
                self._update_viewport()

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_k:
                    self.audio.toggle_mute()
                elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                    self.audio.change_volume(-0.1)
                    self.audio.play("coin")
                elif event.key in (pygame.K_EQUALS, pygame.K_PLUS, pygame.K_KP_PLUS):
                    self.audio.change_volume(0.1)
                    self.audio.play("coin")
                elif event.key in (pygame.K_f, pygame.K_F11):
                    self.toggle_fullscreen()

                if self.state == "MENU":
                    if event.key in (pygame.K_a, pygame.K_LEFT):
                        idx = CHAR_ORDER.index(self.selected_char)
                        self.selected_char = CHAR_ORDER[(idx - 1) % len(CHAR_ORDER)]
                        self.audio.play("coin")
                    elif event.key in (pygame.K_d, pygame.K_RIGHT):
                        idx = CHAR_ORDER.index(self.selected_char)
                        self.selected_char = CHAR_ORDER[(idx + 1) % len(CHAR_ORDER)]
                        self.audio.play("coin")
                    elif event.key == pygame.K_1:
                        self.selected_level = LEVEL_ORDER[0]
                        self.audio.play("coin")
                    elif event.key == pygame.K_2:
                        self.selected_level = LEVEL_ORDER[1]
                        self.audio.play("coin")
                    elif event.key == pygame.K_3:
                        self.selected_level = LEVEL_ORDER[2]
                        self.audio.play("coin")
                    elif event.key in (pygame.K_w, pygame.K_s, pygame.K_UP, pygame.K_DOWN):
                        idx = LEVEL_ORDER.index(self.selected_level)
                        self.selected_level = LEVEL_ORDER[(idx + 1) % len(LEVEL_ORDER)]
                        self.audio.play("coin")
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        self.start_level(self.selected_char, self.selected_level)
                    elif event.key == pygame.K_ESCAPE:
                        return False

                elif self.state == "PLAYING":
                    if event.key in (pygame.K_p, pygame.K_ESCAPE):
                        self.state = "PAUSED"

                elif self.state == "PAUSED":
                    if event.key == pygame.K_p:
                        self.state = "PLAYING"
                    elif event.key == pygame.K_r:
                        self.start_level(self.selected_char, self.selected_level)
                    elif event.key in (pygame.K_c, pygame.K_ESCAPE):
                        self.audio.stop_music()
                        self.state = "MENU"

                elif self.state in ("VICTORY", "GAME_OVER"):
                    if self.state == "VICTORY" and self.selected_level == "szopa" and event.key in (pygame.K_RETURN, pygame.K_n):
                        self.start_level(self.selected_char, "plaza")
                    elif self.state == "VICTORY" and self.selected_level == "plaza" and event.key in (pygame.K_RETURN, pygame.K_n):
                        self.start_level(self.selected_char, "klub")
                    elif event.key in (pygame.K_RETURN, pygame.K_r):
                        self.start_level(self.selected_char, self.selected_level)
                    elif event.key == pygame.K_c:
                        self.audio.stop_music()
                        self.state = "MENU"
                    elif event.key == pygame.K_ESCAPE:
                        return False

            if event.type == pygame.MOUSEWHEEL and self.state == "MENU":
                step = -1 if (event.y > 0 or event.x < 0) else (1 if (event.y < 0 or event.x > 0) else 0)
                if step != 0:
                    idx = CHAR_ORDER.index(self.selected_char)
                    self.selected_char = CHAR_ORDER[(idx + step) % len(CHAR_ORDER)]
                    self.audio.play("coin")

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx, my = self._screen_to_canvas(event.pos)
                if self.state == "MENU":
                    if self.ui.fs_btn_rect.collidepoint(mx, my):
                        self.toggle_fullscreen()
                    elif self.ui.vol_down_rect.collidepoint(mx, my):
                        self.audio.change_volume(-0.1)
                        self.audio.play("coin")
                    elif self.ui.vol_up_rect.collidepoint(mx, my):
                        self.audio.change_volume(0.1)
                        self.audio.play("coin")
                    elif self.ui.mute_btn_rect.collidepoint(mx, my):
                        self.audio.toggle_mute()
                    elif self.ui.slider_prev_rect.collidepoint(mx, my):
                        idx = CHAR_ORDER.index(self.selected_char)
                        self.selected_char = CHAR_ORDER[(idx - 1) % len(CHAR_ORDER)]
                        self.audio.play("coin")
                    elif self.ui.slider_next_rect.collidepoint(mx, my):
                        idx = CHAR_ORDER.index(self.selected_char)
                        self.selected_char = CHAR_ORDER[(idx + 1) % len(CHAR_ORDER)]
                        self.audio.play("coin")
                    for lid, rect in self.ui.level_rects.items():
                        if rect.collidepoint(mx, my):
                            self.selected_level = lid
                            self.audio.play("coin")
                    for cid, rect in self.ui.card_rects.items():
                        if rect.collidepoint(mx, my):
                            self.selected_char = cid
                            self.audio.play("coin")
                    for cid, rect in self.ui.slider_tab_rects.items():
                        if rect.collidepoint(mx, my):
                            self.selected_char = cid
                            self.audio.play("coin")
                    if self.ui.start_btn_rect.collidepoint(mx, my):
                        self.start_level(self.selected_char, self.selected_level)
                elif self.state == "PAUSED":
                    if self.ui.vol_down_rect.collidepoint(mx, my):
                        self.audio.change_volume(-0.1)
                        self.audio.play("coin")
                    elif self.ui.vol_up_rect.collidepoint(mx, my):
                        self.audio.change_volume(0.1)
                        self.audio.play("coin")
                    elif self.ui.mute_btn_rect.collidepoint(mx, my):
                        self.audio.toggle_mute()

        return True

    def _process_projectile_explosions(self):
        for proj in self.projectiles:
            if not proj.pending_explosion:
                continue
            proj.pending_explosion = False
            proj.exploded = True
            self.audio.play("explosion")
            if proj.kind == "molotov":
                self.effects.spawn_blast(proj.x, proj.y, life=0.38)
            self.effects.trigger_shake(0.24, 9)
            self.effects.spawn_burst(proj.x, proj.y, (255, 202, 56), count=22, speed=260)
            self.effects.spawn_burst(proj.x, proj.y, (255, 86, 36), count=14, speed=180)
            self.effects.add_text(proj.x, proj.y - 26, "BOOM!", (255, 198, 52), size=24)

            blast = pygame.Rect(
                int(proj.x - proj.explode_radius),
                int(proj.y - proj.explode_radius),
                proj.explode_radius * 2,
                proj.explode_radius * 2,
            )
            if proj.owner == "enemy":
                if self.player.alive and not self.player.is_invulnerable and id(self.player) not in proj.hit_ids and blast.colliderect(self.player.rect):
                    dx = self.player.rect.centerx - proj.x
                    dy = self.player.rect.centery - proj.y
                    if dx * dx + dy * dy <= (proj.explode_radius + 30) ** 2:
                        proj.hit_ids.add(id(self.player))
                        knock = 1 if dx >= 0 else -1
                        self.player.take_damage(proj.explode_damage, knock, self.audio, self.effects, ignore_defense=proj.ignore_defense)
                continue

            for enemy in self.level.enemies:
                if enemy.alive and blast.colliderect(enemy.rect):
                    dx = enemy.rect.centerx - proj.x
                    dy = enemy.rect.centery - proj.y
                    if dx * dx + dy * dy <= (proj.explode_radius + 36) ** 2:
                        knock = 1 if dx >= 0 else -1
                        if enemy.take_damage(proj.explode_damage, knock, self.audio, self.effects):
                            self.player.record_damage_dealt(proj.explode_damage, self.effects, is_melee=False)
                        if not enemy.alive:
                            self.enemies_defeated += 1

            boss = self.level.boss
            if boss.alive and boss.active and blast.colliderect(boss.rect):
                dx = boss.rect.centerx - proj.x
                dy = boss.rect.centery - proj.y
                if dx * dx + dy * dy <= (proj.explode_radius + 55) ** 2:
                    knock = 1 if dx >= 0 else -1
                    if boss.take_damage(proj.explode_damage, knock, self.audio, self.effects):
                        self.player.record_damage_dealt(proj.explode_damage, self.effects, is_melee=False)

    def _resolve_combat_hits(self):
        melee_rect = self.player.get_active_melee_rect()
        if melee_rect:
            knock = 1 if self.player.facing_right else -1
            dmg = self.player.get_melee_damage()
            paralyze_dur = self.player.get_melee_paralyze()

            for enemy in self.level.enemies:
                if enemy.alive and id(enemy) not in self.player.melee_hit_ids and melee_rect.colliderect(enemy.rect):
                    self.player.melee_hit_ids.add(id(enemy))
                    if enemy.take_damage(dmg, knock, self.audio, self.effects):
                        self.player.record_damage_dealt(dmg, self.effects, is_melee=True)
                    if paralyze_dur > 0.0 and enemy.alive:
                        enemy.paralyze(paralyze_dur, self.effects)
                    if not enemy.alive:
                        self.enemies_defeated += 1

            boss = self.level.boss
            if boss.alive and boss.active and id(boss) not in self.player.melee_hit_ids and melee_rect.colliderect(boss.rect):
                self.player.melee_hit_ids.add(id(boss))
                if boss.take_damage(dmg, knock, self.audio, self.effects):
                    self.player.record_damage_dealt(dmg, self.effects, is_melee=True)
                if paralyze_dur > 0.0 and boss.alive:
                    boss.paralyze(paralyze_dur, self.effects)

            for proj in self.projectiles:
                if (
                    proj.owner == "enemy"
                    and proj.kind in ("insult", "bottle", "szlug")
                    and proj.life > 0
                    and melee_rect.colliderect(proj.rect)
                ):
                    proj.life = 0.0
                    self.player.add_special_charge(
                        self.player.special_cfg["melee_gain"] if self.player.has_special_mode else 0.0,
                        self.effects,
                    )
                    self.effects.spawn_burst(proj.x, proj.y, COL_GOLD, count=7, speed=150)
                    self.effects.add_text(proj.x, proj.y - 10, "ODBITE!", COL_GOLD, size=16)

        for proj in self.projectiles:
            if proj.life <= 0:
                continue
            if proj.owner == "player":
                for enemy in self.level.enemies:
                    if enemy.alive and id(enemy) not in proj.hit_ids and proj.rect.colliderect(enemy.rect):
                        proj.hit_ids.add(id(enemy))
                        if proj.kind == "minion_grenade":
                            proj.trigger_explosion()
                            break
                        knock = 1 if proj.vx >= 0 else -1
                        if enemy.take_damage(proj.damage, knock, self.audio, self.effects):
                            self.player.record_damage_dealt(proj.damage, self.effects, is_melee=False)
                        if proj.paralyze_dur > 0.0 and enemy.alive:
                            enemy.paralyze(proj.paralyze_dur, self.effects)
                        if not enemy.alive:
                            self.enemies_defeated += 1
                        proj.pierce -= 1
                        if proj.pierce <= 0:
                            proj.life = 0.0
                            break

                boss = self.level.boss
                if proj.life > 0 and boss.alive and boss.active and id(boss) not in proj.hit_ids and proj.rect.colliderect(boss.rect):
                    proj.hit_ids.add(id(boss))
                    if proj.kind == "minion_grenade":
                        proj.trigger_explosion()
                        continue
                    knock = 1 if proj.vx >= 0 else -1
                    if boss.take_damage(proj.damage, knock, self.audio, self.effects):
                        self.player.record_damage_dealt(proj.damage, self.effects, is_melee=False)
                    if proj.paralyze_dur > 0.0 and boss.alive:
                        boss.paralyze(proj.paralyze_dur, self.effects)
                    proj.pierce -= 1
                    if proj.pierce <= 0:
                        proj.life = 0.0

            elif proj.owner == "enemy" and self.player.alive:
                if self.player.is_invulnerable:
                    continue
                if id(self.player) not in proj.hit_ids and proj.rect.colliderect(self.player.rect):
                    proj.hit_ids.add(id(self.player))
                    if proj.kind == "molotov":
                        knock = 1 if proj.vx >= 0 else -1
                        self.player.take_damage(proj.damage, knock, self.audio, self.effects, ignore_defense=proj.ignore_defense)
                        proj.trigger_explosion()
                        continue
                    knock = 1 if proj.vx >= 0 else -1
                    hit = self.player.take_damage(
                        proj.damage,
                        knock,
                        self.audio,
                        self.effects,
                        ignore_defense=proj.ignore_defense,
                    )
                    if hit and proj.stun_dur > 0.0:
                        self.player.apply_stun(proj.stun_dur, self.effects)
                    proj.pierce -= 1
                    if proj.pierce <= 0:
                        proj.life = 0.0

        self._process_projectile_explosions()

    def _update_camera(self, dt):
        if self.level.boss.active:
            target_x = float(self.level.ARENA_LEFT - 16)
        else:
            target_x = float(self.player.rect.centerx - SCREEN_W * 0.38)
            max_x = float(self.level.WORLD_WIDTH - SCREEN_W)
            target_x = max(0.0, min(max_x, target_x))
        self.cam_x += (target_x - self.cam_x) * min(1.0, 8.0 * dt)
        self.cam_y = 0.0

    def update(self, dt):
        self.anim_time += dt
        if self.state != "PLAYING":
            return

        self.play_time += dt
        keys = pygame.key.get_pressed()

        self.player.update(
            dt,
            keys,
            self.level.solid_rects,
            self.level.oneway_rects,
            self.projectiles,
            self.audio,
            self.effects,
        )

        if self.player.alive and self.player.rect.top > SCREEN_H + 80:
            self.player.respawn_from_pit(self.audio, self.effects)

        if not self.level.boss.active and self.player.rect.centerx >= self.level.ARENA_LEFT + 110:
            self.level.close_boss_gate()
            self.level.boss.activate(self.audio, self.effects)

        for enemy in self.level.enemies:
            enemy.update(
                dt,
                self.player,
                self.level.solid_rects,
                self.level.oneway_rects,
                self.projectiles,
                self.level.collectibles,
                self.audio,
                self.effects,
            )
        self.level.enemies = [e for e in self.level.enemies if not e.removed]

        self.level.boss.update(
            dt,
            self.player,
            self.level.solid_rects,
            self.level.oneway_rects,
            self.projectiles,
            self.level.collectibles,
            self.audio,
            self.effects,
        )

        for proj in self.projectiles:
            proj.update(dt, self.level.solid_rects, self.level.oneway_rects)
        self._resolve_combat_hits()
        self.projectiles = [p for p in self.projectiles if p.life > 0]

        self.level.collectibles.update(
            dt,
            self.player,
            self.level.solid_rects,
            self.level.oneway_rects,
            self.audio,
            self.effects,
        )
        follow_map = {"player": (self.player.rect.centerx, self.player.rect.top - 10)}
        if self.level.boss.active:
            follow_map["boss"] = (self.level.boss.rect.centerx, self.level.boss.rect.top - 8)
        self.effects.update(dt, follow_map=follow_map)
        self._update_camera(dt)

        if self.level.boss.defeated_done:
            self.audio.stop_music()
            self.audio.play("victory")
            self.state = "VICTORY"
        elif not self.player.alive:
            self.gameover_wait += dt
            if self.gameover_wait >= 1.2:
                self.audio.stop_music()
                self.audio.play("gameover")
                self.state = "GAME_OVER"

    def _present(self):
        if self.viewport.size == (SCREEN_W, SCREEN_H) and self.viewport.topleft == (0, 0):
            self.screen.blit(self.canvas, (0, 0))
        else:
            self.screen.fill((0, 0, 0))
            scaled = pygame.transform.smoothscale(self.canvas, self.viewport.size)
            self.screen.blit(scaled, self.viewport.topleft)
        pygame.display.flip()

    def draw(self):
        if self.state == "MENU":
            self.ui.draw_character_select(
                self.canvas,
                self.assets,
                self.selected_char,
                self.selected_level,
                self.anim_time,
                self.audio.muted,
                self.fullscreen,
                self.audio.volume_percent,
            )
            self._present()
            return

        sx, sy = self.effects.get_shake_offset()
        cam_x = self.cam_x + sx
        cam_y = self.cam_y + sy

        self.level.draw_background(self.canvas, self.assets, cam_x)
        self.level.draw_tiles(self.canvas, self.assets, cam_x, cam_y)
        self.level.collectibles.draw(self.canvas, self.assets, cam_x, cam_y)

        for enemy in self.level.enemies:
            enemy.draw(self.canvas, self.assets, cam_x, cam_y)

        self.level.boss.draw(self.canvas, self.assets, cam_x, cam_y)
        self.player.draw(self.canvas, self.assets, cam_x, cam_y)

        for proj in self.projectiles:
            proj.draw(self.canvas, self.assets, cam_x, cam_y)

        self.effects.draw(self.canvas, self.assets, cam_x, cam_y)

        enemies_left = sum(1 for e in self.level.enemies if e.alive)
        self.ui.draw_hud(
            self.canvas,
            self.assets,
            self.player,
            self.level,
            enemies_left,
            self.audio.muted,
            self.fullscreen,
            self.audio.volume_percent,
        )

        if self.state in ("PAUSED", "VICTORY", "GAME_OVER"):
            self.ui.draw_overlay_screen(
                self.canvas,
                self.assets,
                self.state,
                self.player,
                self.level,
                self.enemies_defeated,
                self.play_time,
                self.fullscreen,
                self.audio.muted,
                self.audio.volume_percent,
            )

        self._present()

    def run(self):
        running = True
        while running:
            dt = min(0.05, self.clock.tick(FPS) / 1000.0)
            running = self._handle_events()
            self.update(dt)
            self.draw()
        pygame.quit()


def run_game():
    """Entry function called by ZSZOPY.py."""
    game = Game()
    game.run()
