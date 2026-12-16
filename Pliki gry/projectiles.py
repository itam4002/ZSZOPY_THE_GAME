"""Projectiles for all heroes, beach enemies, Stara Baba insults, and Bosses."""

import math
import random
import pygame

from config import COL_CYAN, COL_DENIM, COL_GOLD, COL_GREEN, COL_RED, COL_WHITE


class Projectile:
    """Represents player attacks, bouncing Minion grenades, Mega Bitcoins, and enemy/boss attacks."""

    def __init__(
        self,
        owner,
        kind,
        x,
        y,
        vx,
        vy,
        damage,
        life=2.2,
        text=None,
        pierce=1,
        gravity=0.0,
        color=COL_CYAN,
        paralyze_dur=0.0,
        bounces_left=0,
        explode_radius=0,
        explode_damage=0,
        explode_on_end=False,
        ignore_defense=False,
        stun_dur=0.0,
    ):
        self.owner = owner  # "player" or "enemy"
        self.kind = kind
        self.x = float(x)
        self.y = float(y)
        self.vx = float(vx)
        self.vy = float(vy)
        self.damage = damage
        self.life = life
        self.max_life = life
        self.text = text
        self.pierce = pierce
        self.gravity = gravity
        self.color = color
        self.paralyze_dur = paralyze_dur
        self.bounces_left = bounces_left
        self.explode_radius = explode_radius
        self.explode_damage = explode_damage
        self.explode_on_end = explode_on_end
        self.ignore_defense = ignore_defense
        self.stun_dur = stun_dur
        self.pending_explosion = False
        self.exploded = False
        self.hit_ids = set()
        self.age = 0.0

        # Geometric Brownian Motion (GBM) state for Bitcoin projectiles
        self.base_y = float(y)
        self.gbm_sx = 1.0
        self.gbm_sy = 100.0
        self.trail = [(self.x, self.y)]

        w, h = self._default_size(kind, text)
        self.rect = pygame.Rect(int(x - w // 2), int(y - h // 2), w, h)

    @staticmethod
    def _default_size(kind, text):
        sizes = {
            "sonic": (42, 46),
            "bass_bolt": (44, 26),
            "viking_axe": (42, 42),
            "bitcoin": (34, 34),
            "mega_bitcoin": (128, 128),
            "dzem_lp": (42, 42),
            "syringe": (34, 14),
            "minion_grenade": (36, 36),
            "batarang": (42, 22),
            "feather": (34, 18),
            "lut_bolt": (38, 22),
            "shockwave": (36, 44),
            "mewa_poop": (16, 20),
            "bottle": (24, 32),
            "molotov": (32, 32),
            "szlug": (28, 12),
            "vodka_splash": (28, 28),
            "fire_orb": (28, 28),
            "thunder_wave": (50, 62),
            "thunder_bolt": (72, 30),
        }
        if kind == "insult":
            est_w = max(72, len(text or "!@#") * 12 + 20)
            return est_w, 30
        return sizes.get(kind, (24, 24))

    def trigger_explosion(self):
        if self.explode_radius > 0 and not self.exploded:
            self.pending_explosion = True
        self.life = 0.0

    def update(self, dt, solid_rects, oneway_rects=()):
        self.age += dt
        self.life -= dt

        if self.kind in ("bitcoin", "mega_bitcoin") and dt > 0:
            # Geometric Brownian Motion: S(t+dt) = S(t) * exp((mu - 0.5*sigma^2)*dt + sigma*sqrt(dt)*Z)
            sqrt_dt = math.sqrt(dt)
            zx = random.gauss(0.0, 1.0)
            zy = random.gauss(0.0, 1.0)
            sig_x = 0.45 if self.kind == "bitcoin" else 0.25
            sig_y = 0.55 if self.kind == "bitcoin" else 0.35
            amp = 1.1 if self.kind == "bitcoin" else 0.85
            self.gbm_sx *= math.exp((0.15 - 0.5 * sig_x * sig_x) * dt + sig_x * sqrt_dt * zx)
            self.gbm_sx = max(0.55, min(1.9, self.gbm_sx))
            self.gbm_sy *= math.exp((-0.08 - 0.5 * sig_y * sig_y) * dt + sig_y * sqrt_dt * zy)
            self.x += self.vx * self.gbm_sx * dt
            self.y = self.base_y + (self.gbm_sy - 100.0) * amp
            self.trail.append((self.x, self.y))
            if len(self.trail) > 24:
                self.trail.pop(0)
            self.rect.center = (int(self.x), int(self.y))
        elif self.kind == "minion_grenade":
            prev_bottom = self.rect.bottom
            self.vy += self.gravity * dt
            self.x += self.vx * dt
            self.rect.centerx = int(self.x)
            for block in solid_rects:
                if self.rect.colliderect(block):
                    if self.vx > 0:
                        self.rect.right = block.left
                    elif self.vx < 0:
                        self.rect.left = block.right
                    self.vx = -self.vx * 0.72
                    self.x = float(self.rect.centerx)
                    break

            self.y += self.vy * dt
            self.rect.centery = int(self.y)
            bounced = False
            candidates = list(solid_rects)
            if self.vy > 0:
                candidates.extend(p for p in oneway_rects if prev_bottom <= p.top + 10)
            for block in candidates:
                if self.rect.colliderect(block):
                    if self.vy >= 0:
                        self.rect.bottom = block.top
                        self.y = float(self.rect.centery)
                        if self.bounces_left > 0:
                            self.bounces_left -= 1
                            self.vy = -max(270.0, abs(self.vy) * 0.68)
                            self.vx *= 0.86
                            bounced = True
                        else:
                            self.trigger_explosion()
                    else:
                        self.rect.top = block.bottom
                        self.y = float(self.rect.centery)
                        self.vy = abs(self.vy) * 0.6
                    break
            if not bounced and self.life <= 0 and self.explode_on_end:
                self.trigger_explosion()
            return
        else:
            prev_bottom = self.rect.bottom
            self.vy += self.gravity * dt
            self.x += self.vx * dt
            self.y += self.vy * dt
            self.rect.center = (int(self.x), int(self.y))

        # Collisions against solid geometry
        if self.kind in ("shockwave", "thunder_wave", "thunder_bolt"):
            pass
        elif self.kind == "molotov":
            for block in solid_rects:
                if self.rect.colliderect(block):
                    self.trigger_explosion()
                    break
            if self.life > 0 and self.vy > 0:
                for plat in oneway_rects:
                    if prev_bottom <= plat.top + 12 and self.rect.colliderect(plat):
                        self.rect.bottom = plat.top
                        self.y = float(self.rect.centery)
                        self.trigger_explosion()
                        break
        elif self.kind in ("bitcoin", "mega_bitcoin"):
            for block in solid_rects:
                if self.rect.colliderect(block):
                    if block.top >= 618:
                        self.rect.bottom = block.top - 1
                        self.y = float(self.rect.centery)
                        self.gbm_sy = min(self.gbm_sy, 100.0 + (self.y - self.base_y) / 1.0)
                    elif self.kind == "bitcoin":
                        self.life = 0.0
                        break
        else:
            for block in solid_rects:
                if self.rect.colliderect(block):
                    self.life = 0.0
                    break

        if self.life <= 0 and self.explode_on_end:
            self.trigger_explosion()

    def draw(self, surface, assets, cam_x, cam_y):
        cx = int(self.x - cam_x)
        cy = int(self.y - cam_y)
        facing = 1 if self.vx >= 0 else -1

        if self.kind == "sonic":
            for i in range(3):
                off = i * 8 * facing
                rect = pygame.Rect(cx - 18 + off, cy - 22 + i * 3, 36, 44 - i * 6)
                start_a = -1.0 if facing > 0 else math.pi - 1.0
                end_a = 1.0 if facing > 0 else math.pi + 1.0
                col = COL_GOLD if i == 0 else COL_CYAN
                pygame.draw.arc(surface, col, rect, start_a, end_a, 4)

        elif self.kind == "bass_bolt":
            pts = [
                (cx - 18 * facing, cy - 4),
                (cx - 4 * facing, cy - 10),
                (cx + 4 * facing, cy + 6),
                (cx + 20 * facing, cy),
            ]
            pygame.draw.lines(surface, COL_CYAN, False, pts, 5)
            pygame.draw.circle(surface, COL_WHITE, (cx + 14 * facing, cy), 6)
            font = assets.get_font(20, bold=True)
            note = font.render("♪", True, COL_GOLD)
            surface.blit(note, (cx - 10, cy - 22))

        elif self.kind == "viking_axe":
            axe_surf = pygame.Surface((46, 46), pygame.SRCALPHA)
            pygame.draw.line(axe_surf, (136, 82, 42), (23, 4), (23, 42), 5)
            pygame.draw.polygon(axe_surf, (205, 215, 228), [(23, 10), (7, 4), (4, 17), (7, 29), (23, 22)])
            pygame.draw.polygon(axe_surf, (205, 215, 228), [(23, 10), (39, 4), (42, 17), (39, 29), (23, 22)])
            pygame.draw.lines(axe_surf, COL_RED, False, [(7, 5), (4, 17), (7, 28)], 3)
            pygame.draw.lines(axe_surf, COL_RED, False, [(39, 5), (42, 17), (39, 28)], 3)
            ang = -(self.age * 720.0 * facing) % 360.0
            spun = pygame.transform.rotate(axe_surf, ang)
            surface.blit(spun, (cx - spun.get_width() // 2, cy - spun.get_height() // 2))

        elif self.kind == "bitcoin":
            if len(self.trail) >= 2:
                pts = [(int(px - cam_x), int(py - cam_y)) for px, py in self.trail]
                pygame.draw.lines(surface, (255, 195, 52), False, pts, 3)
            coin = assets.icons["bitcoin"]
            ang = -(self.age * 420.0 * facing) % 360.0
            spun = pygame.transform.rotate(coin, ang)
            surface.blit(spun, (cx - spun.get_width() // 2, cy - spun.get_height() // 2))

        elif self.kind == "mega_bitcoin":
            if len(self.trail) >= 2:
                pts = [(int(px - cam_x), int(py - cam_y)) for px, py in self.trail]
                pygame.draw.lines(surface, (255, 218, 84), False, pts, 6)
            base_coin = assets.icons["bitcoin"]
            big_size = (base_coin.get_width() * 4, base_coin.get_height() * 4)
            big_coin = pygame.transform.scale(base_coin, big_size)
            # Golden energy aura around 4x Bitcoin
            aura_r = max(big_size) // 2 + 8
            aura = pygame.Surface((aura_r * 2 + 4, aura_r * 2 + 4), pygame.SRCALPHA)
            pygame.draw.circle(aura, (255, 206, 56, 75), (aura_r + 2, aura_r + 2), aura_r)
            pygame.draw.circle(aura, (255, 236, 130, 195), (aura_r + 2, aura_r + 2), aura_r, 3)
            surface.blit(aura, (cx - aura_r - 2, cy - aura_r - 2))
            ang = -(self.age * 190.0 * facing) % 360.0
            spun = pygame.transform.rotate(big_coin, ang)
            surface.blit(spun, (cx - spun.get_width() // 2, cy - spun.get_height() // 2))

        elif self.kind == "dzem_lp":
            lp = assets.icons["dzem_lp"]
            ang = -(self.age * 520.0 * facing) % 360.0
            spun = pygame.transform.rotate(lp, ang)
            surface.blit(spun, (cx - spun.get_width() // 2, cy - spun.get_height() // 2))

        elif self.kind == "syringe":
            s_surf = pygame.Surface((38, 16), pygame.SRCALPHA)
            # Syringe barrel, emerald serum & gleaming needle
            pygame.draw.rect(s_surf, (220, 240, 246), (6, 4, 18, 8), border_radius=2)
            pygame.draw.rect(s_surf, (96, 242, 138), (9, 5, 13, 6))
            pygame.draw.line(s_surf, (165, 255, 200), (0, 8), (6, 8), 2)
            pygame.draw.line(s_surf, (235, 242, 248), (24, 8), (37, 8), 2)
            if facing < 0:
                s_surf = pygame.transform.flip(s_surf, True, False)
            surface.blit(s_surf, (cx - s_surf.get_width() // 2, cy - s_surf.get_height() // 2))

        elif self.kind == "minion_grenade":
            m_icon = assets.icons["minionek"]
            ang = -(self.age * 460.0 * facing) % 360.0
            spun = pygame.transform.rotate(m_icon, ang)
            surface.blit(spun, (cx - spun.get_width() // 2, cy - spun.get_height() // 2))
            if self.bounces_left <= 1 and int(self.age * 16) % 2 == 0:
                pygame.draw.circle(surface, (255, 76, 52), (cx, cy), 19, 3)

        elif self.kind == "batarang":
            bat = pygame.Surface((44, 24), pygame.SRCALPHA)
            pts = [
                (2, 14), (10, 4), (18, 10), (22, 2), (26, 10),
                (34, 4), (42, 14), (30, 18), (22, 14), (14, 18),
            ]
            pygame.draw.polygon(bat, (28, 32, 42), pts)
            pygame.draw.polygon(bat, COL_GOLD, pts, 2)
            ang = -(self.age * 920.0 * facing) % 360.0
            spun = pygame.transform.rotate(bat, ang)
            surface.blit(spun, (cx - spun.get_width() // 2, cy - spun.get_height() // 2))

        elif self.kind == "insult":
            font = assets.get_font(17, bold=True)
            txt = font.render(self.text or "@#$%!", True, (255, 240, 235))
            w = txt.get_width() + 18
            h = txt.get_height() + 10
            self.rect.size = (w, h)
            self.rect.center = (int(self.x), int(self.y))
            box = pygame.Rect(cx - w // 2, cy - h // 2, w, h)
            pygame.draw.rect(surface, (168, 28, 36), box, border_radius=7)
            pygame.draw.rect(surface, COL_GOLD, box, 2, border_radius=7)
            surface.blit(txt, (box.x + 9, box.y + 5))

        elif self.kind == "feather":
            pts = [
                (cx - 14 * facing, cy - 6),
                (cx + 14 * facing, cy),
                (cx - 14 * facing, cy + 6),
                (cx - 8 * facing, cy),
            ]
            pygame.draw.polygon(surface, COL_DENIM, pts)
            pygame.draw.polygon(surface, (185, 220, 255), pts, 2)
            pygame.draw.circle(surface, COL_GOLD, (cx + 2 * facing, cy), 3)

        elif self.kind == "lut_bolt":
            jitter = int(math.sin(self.age * 35) * 4)
            pts = [
                (cx - 16 * facing, cy - 6 + jitter),
                (cx - 2 * facing, cy + 5 - jitter),
                (cx + 8 * facing, cy - 5 + jitter),
                (cx + 18 * facing, cy + 2),
            ]
            pygame.draw.lines(surface, (130, 245, 255), False, pts, 5)
            pygame.draw.circle(surface, COL_WHITE, (cx + 14 * facing, cy + 2), 6)

        elif self.kind == "shockwave":
            h_wave = int(34 + 10 * abs(math.sin(self.age * 16)))
            pts = [
                (cx - 16, cy + 20),
                (cx - 6, cy + 20 - h_wave),
                (cx + 4, cy + 20 - h_wave // 2),
                (cx + 16, cy + 20),
            ]
            pygame.draw.polygon(surface, (85, 225, 255), pts)
            pygame.draw.polygon(surface, COL_WHITE, pts, 2)

        elif self.kind == "mewa_poop":
            pygame.draw.ellipse(surface, (242, 244, 240), (cx - 7, cy - 9, 14, 18))
            pygame.draw.ellipse(surface, (95, 108, 86), (cx - 4, cy - 4, 8, 9))
            pygame.draw.ellipse(surface, (55, 62, 58), (cx - 7, cy - 9, 14, 18), 1)

        elif self.kind == "bottle":
            b_surf = pygame.Surface((22, 32), pygame.SRCALPHA)
            is_vodka = (self.text or "").lower() == "vodka"
            body_col = (195, 232, 250) if is_vodka else (62, 138, 56)
            label_col = (225, 48, 48) if is_vodka else (246, 206, 68)
            pygame.draw.rect(b_surf, body_col, (5, 11, 12, 19), border_radius=3)
            pygame.draw.rect(b_surf, body_col, (8, 3, 6, 10))
            pygame.draw.rect(b_surf, label_col, (6, 16, 10, 7))
            pygame.draw.rect(b_surf, (28, 32, 38), (5, 11, 12, 19), 1, border_radius=3)
            ang = -(self.age * 580.0 * facing) % 360.0
            spun = pygame.transform.rotate(b_surf, ang)
            surface.blit(spun, (cx - spun.get_width() // 2, cy - spun.get_height() // 2))

        elif self.kind == "molotov":
            m_icon = assets.icons.get("molotov")
            if m_icon is not None:
                ang = -(self.age * 460.0 * facing) % 360.0
                spun = pygame.transform.rotate(m_icon, ang)
                surface.blit(spun, (cx - spun.get_width() // 2, cy - spun.get_height() // 2))
            else:
                pygame.draw.circle(surface, (255, 118, 32), (cx, cy), 12)
                pygame.draw.circle(surface, COL_GOLD, (cx, cy - 6), 6)

        elif self.kind == "szlug":
            sz = pygame.Surface((30, 12), pygame.SRCALPHA)
            pygame.draw.rect(sz, (218, 152, 74), (1, 3, 8, 6))
            pygame.draw.rect(sz, (245, 245, 242), (9, 3, 15, 6))
            pygame.draw.rect(sz, (255, 92, 32), (24, 3, 4, 6))
            pygame.draw.circle(sz, (255, 200, 72), (26, 6), 3)
            if facing < 0:
                sz = pygame.transform.flip(sz, True, False)
            surface.blit(sz, (cx - sz.get_width() // 2, cy - sz.get_height() // 2))

        elif self.kind == "vodka_splash":
            for i in range(4):
                ox = int(math.cos(self.age * 10 + i * 1.57) * 7)
                oy = int(math.sin(self.age * 10 + i * 1.57) * 7)
                pygame.draw.circle(surface, (175, 232, 255), (cx + ox, cy + oy), 7)
            pygame.draw.circle(surface, COL_WHITE, (cx, cy), 8, 2)

        elif self.kind == "fire_orb":
            pygame.draw.circle(surface, (255, 96, 24), (cx, cy), 12)
            pygame.draw.circle(surface, (255, 214, 64), (cx, cy), 6)

        elif self.kind == "thunder_wave":
            # AC/DC Solo Gromu sonic-electric shockwave ring + glowing rock note
            for i, col in enumerate(((236, 46, 52), (255, 198, 48), COL_WHITE)):
                off = i * 7 * facing
                rect = pygame.Rect(cx - 22 + off, cy - 28 + i * 4, 44, 56 - i * 8)
                start_a = -1.15 if facing > 0 else math.pi - 1.15
                end_a = 1.15 if facing > 0 else math.pi + 1.15
                pygame.draw.arc(surface, col, rect, start_a, end_a, max(2, 5 - i))
            # Rock sixteenth-note emblem inside wave
            nx = cx - 4 * facing
            ny = cy + 4
            pygame.draw.circle(surface, (236, 46, 52), (nx, ny), 5)
            pygame.draw.line(surface, COL_GOLD, (nx + 4, ny), (nx + 4, ny - 16), 3)
            pygame.draw.line(surface, COL_GOLD, (nx + 4, ny - 16), (nx + 12, ny - 11), 3)

        elif self.kind == "thunder_bolt":
            # Piercing Thunderstruck jagged lightning beam
            j1 = int(math.sin(self.age * 46.0) * 7)
            j2 = int(math.cos(self.age * 52.0) * 7)
            pts = [
                (cx - 34 * facing, cy - 3 + j1),
                (cx - 14 * facing, cy + 8 - j2),
                (cx + 4 * facing, cy - 9 + j1),
                (cx + 20 * facing, cy + 5 + j2),
                (cx + 36 * facing, cy),
            ]
            pygame.draw.lines(surface, (238, 48, 54), False, pts, 7)
            pygame.draw.lines(surface, COL_GOLD, False, pts, 4)
            pygame.draw.lines(surface, COL_WHITE, False, pts, 2)
            pygame.draw.circle(surface, COL_WHITE, (cx + 32 * facing, cy), 6)
