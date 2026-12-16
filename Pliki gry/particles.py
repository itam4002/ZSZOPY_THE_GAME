"""Particles, floating combat numbers, comic speech bubbles, and screen shake."""

import random
import pygame

from config import SCREEN_H, SCREEN_W


class Particle:
    def __init__(self, x, y, vx, vy, color, size, life, gravity=320.0):
        self.x = float(x)
        self.y = float(y)
        self.vx = float(vx)
        self.vy = float(vy)
        self.color = color
        self.size = size
        self.life = life
        self.max_life = life
        self.gravity = gravity

    def update(self, dt):
        self.life -= dt
        self.vy += self.gravity * dt
        self.x += self.vx * dt
        self.y += self.vy * dt

    def draw(self, surface, cam_x, cam_y):
        if self.life <= 0:
            return
        alpha = max(0, min(255, int(255 * (self.life / self.max_life))))
        s = pygame.Surface((self.size, self.size), pygame.SRCALPHA)
        s.fill((*self.color[:3], alpha))
        surface.blit(s, (int(self.x - cam_x), int(self.y - cam_y)))


class FloatingText:
    def __init__(self, x, y, text, color, life=0.85, size=20):
        self.x = float(x)
        self.y = float(y)
        self.text = text
        self.color = color
        self.life = life
        self.max_life = life
        self.size = size

    def update(self, dt):
        self.life -= dt
        self.y -= 42.0 * dt

    def draw(self, surface, assets, cam_x, cam_y):
        if self.life <= 0:
            return
        font = assets.get_font(self.size, bold=True)
        shadow = font.render(self.text, True, (18, 20, 26))
        surf = font.render(self.text, True, self.color)
        alpha = max(0, min(255, int(255 * min(1.0, self.life / (self.max_life * 0.4)))))
        shadow.set_alpha(alpha)
        surf.set_alpha(alpha)
        px = int(self.x - cam_x - surf.get_width() // 2)
        py = int(self.y - cam_y)
        surface.blit(shadow, (px + 2, py + 2))
        surface.blit(surf, (px, py))


class SpeechBubble:
    """Comic speech bubble anchored in world space (used for Boss/Baba callouts)."""

    def __init__(self, x, y, text, bg_color=(255, 250, 225), text_color=(24, 24, 32), border_color=(24, 24, 32), life=1.8, tag="boss"):
        self.x = float(x)
        self.y = float(y)
        self.text = text
        self.bg_color = bg_color
        self.text_color = text_color
        self.border_color = border_color
        self.life = life
        self.max_life = life
        self.tag = tag

    def update(self, dt, follow_x=None, follow_y=None):
        self.life -= dt
        if follow_x is not None:
            self.x = follow_x
        if follow_y is not None:
            self.y = follow_y

    def draw(self, surface, assets, cam_x, cam_y):
        if self.life <= 0:
            return
        font = assets.get_font(20, bold=True)
        txt = font.render(self.text, True, self.text_color)
        pad_x, pad_y = 14, 8
        w = txt.get_width() + pad_x * 2
        h = txt.get_height() + pad_y * 2
        bx = int(self.x - cam_x - w // 2)
        by = int(self.y - cam_y - h)
        bx = max(12, min(SCREEN_W - w - 12, bx))
        by = max(12, min(SCREEN_H - h - 24, by))

        rect = pygame.Rect(bx, by, w, h)
        pygame.draw.rect(surface, self.bg_color, rect, border_radius=8)
        pygame.draw.rect(surface, self.border_color, rect, 3, border_radius=8)
        # Small speech pointer triangle clamped inside bubble bounds
        tip_x = max(bx + 16, min(bx + w - 16, int(self.x - cam_x)))
        pts = [(tip_x - 8, by + h - 2), (tip_x + 8, by + h - 2), (tip_x, by + h + 10)]
        pygame.draw.polygon(surface, self.bg_color, pts)
        pygame.draw.lines(surface, self.border_color, False, [pts[0], pts[2], pts[1]], 3)
        surface.blit(txt, (bx + pad_x, by + pad_y))


class SpriteBlast:
    """Short animated pixel-art explosion burst rendered in world space (e.g. Molotov impact)."""

    def __init__(self, x, y, life=0.38):
        self.x = float(x)
        self.y = float(y)
        self.life = life
        self.max_life = life

    def update(self, dt):
        self.life -= dt

    def draw(self, surface, assets, cam_x, cam_y):
        if self.life <= 0:
            return
        frames = getattr(assets, "explosion_frames", None)
        if not frames:
            return
        prog = max(0.0, min(0.999, 1.0 - (self.life / max(0.01, self.max_life))))
        idx = min(len(frames) - 1, int(prog * len(frames)))
        fr = frames[idx]
        px = int(self.x - cam_x - fr.get_width() // 2)
        py = int(self.y - cam_y - fr.get_height() + 26)
        surface.blit(fr, (px, py))


class EffectManager:
    """Manages active particles, floating text, speech bubbles, blast sprites, and screen shake."""

    def __init__(self):
        self.particles = []
        self.texts = []
        self.bubbles = []
        self.blasts = []
        self.shake_timer = 0.0
        self.shake_power = 0

    def trigger_shake(self, duration=0.18, power=7):
        self.shake_timer = max(self.shake_timer, duration)
        self.shake_power = max(self.shake_power, power)

    def spawn_burst(self, x, y, color, count=10, speed=180, size=5, life=0.45, gravity=340.0):
        for _ in range(count):
            vx = random.uniform(-speed, speed)
            vy = random.uniform(-speed * 1.1, speed * 0.4)
            self.particles.append(Particle(x, y, vx, vy, color, size, random.uniform(life * 0.6, life), gravity))

    def spawn_dust(self, x, y, count=6):
        self.spawn_burst(x, y, (196, 184, 162), count=count, speed=95, size=5, life=0.35, gravity=80.0)

    def spawn_blast(self, x, y, life=0.38):
        self.blasts.append(SpriteBlast(x, y, life=life))

    def add_text(self, x, y, text, color, size=20, life=0.85):
        self.texts.append(FloatingText(x, y, text, color, life=life, size=size))

    def add_bubble(self, x, y, text, bg_color=(255, 248, 220), text_color=(24, 24, 32), border_color=(24, 24, 32), life=1.8, replace=True, tag="boss"):
        if replace:
            self.bubbles = [b for b in self.bubbles if b.tag != tag]
        self.bubbles.append(SpeechBubble(x, y, text, bg_color, text_color, border_color, life, tag=tag))

    def update(self, dt, follow_map=None):
        if self.shake_timer > 0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            if self.shake_timer == 0.0:
                self.shake_power = 0

        for p in self.particles:
            p.update(dt)
        self.particles = [p for p in self.particles if p.life > 0]

        for t in self.texts:
            t.update(dt)
        self.texts = [t for t in self.texts if t.life > 0]

        for bl in self.blasts:
            bl.update(dt)
        self.blasts = [bl for bl in self.blasts if bl.life > 0]

        fmap = follow_map or {}
        for b in self.bubbles:
            pos = fmap.get(b.tag)
            fx, fy = pos if pos is not None else (None, None)
            b.update(dt, follow_x=fx, follow_y=fy)
        self.bubbles = [b for b in self.bubbles if b.life > 0]

    def get_shake_offset(self):
        if self.shake_timer <= 0:
            return 0, 0
        p = self.shake_power
        return random.randint(-p, p), random.randint(-p, p)

    def draw(self, surface, assets, cam_x, cam_y):
        for bl in self.blasts:
            bl.draw(surface, assets, cam_x, cam_y)
        for p in self.particles:
            p.draw(surface, cam_x, cam_y)
        for t in self.texts:
            t.draw(surface, assets, cam_x, cam_y)
        for b in self.bubbles:
            b.draw(surface, assets, cam_x, cam_y)
