"""Shared platformer physics, collision resolution, and anchored sprite rendering."""

import pygame


def move_and_collide(rect, pos_x, pos_y, vx, vy, dt, solid_rects, oneway_rects=(), drop_through=False):
    """Move an entity rect with AABB resolution against solid & one-way platforms."""
    hit_wall = False
    on_ground = False

    # Horizontal step
    pos_x += vx * dt
    rect.x = int(round(pos_x))
    for block in solid_rects:
        if rect.colliderect(block):
            if vx > 0:
                rect.right = block.left
                hit_wall = True
            elif vx < 0:
                rect.left = block.right
                hit_wall = True
            pos_x = float(rect.x)
            vx = 0.0

    # Vertical step
    prev_bottom = rect.bottom
    pos_y += vy * dt
    rect.y = int(round(pos_y))
    for block in solid_rects:
        if rect.colliderect(block):
            if vy > 0:
                rect.bottom = block.top
                on_ground = True
                vy = 0.0
            elif vy < 0:
                rect.top = block.bottom
                vy = 0.0
            pos_y = float(rect.y)

    if vy >= 0 and not drop_through:
        for plat in oneway_rects:
            if rect.colliderect(plat) and prev_bottom <= plat.top + 10:
                rect.bottom = plat.top
                pos_y = float(rect.y)
                vy = 0.0
                on_ground = True

    # Keep resting grounded entities reliably snapped without 1-frame flicker
    if not on_ground and vy >= 0:
        ground_probe = pygame.Rect(rect.x + 2, rect.bottom, max(2, rect.width - 4), 2)
        for block in solid_rects:
            if ground_probe.colliderect(block):
                rect.bottom = block.top
                pos_y = float(rect.y)
                vy = 0.0
                on_ground = True
                break
        if not on_ground and not drop_through:
            for plat in oneway_rects:
                if ground_probe.colliderect(plat) and prev_bottom <= plat.top + 10:
                    rect.bottom = plat.top
                    pos_y = float(rect.y)
                    vy = 0.0
                    on_ground = True
                    break

    return pos_x, pos_y, vx, vy, on_ground, hit_wall


def has_ground_ahead(rect, facing_right, solid_rects, oneway_rects=()):
    """Probe slightly ahead and below entity feet to detect ledges."""
    probe_x = rect.right + 8 if facing_right else rect.left - 12
    probe = pygame.Rect(probe_x, rect.bottom + 2, 6, 14)
    for block in solid_rects:
        if probe.colliderect(block):
            return True
    for plat in oneway_rects:
        if probe.colliderect(plat):
            return True
    return False


def draw_anchored(surface, frame, rect, cam_x, cam_y, bottom_margin=6, blink_alpha=255):
    """Blit sprite centered horizontally on rect and feet-anchored to rect.bottom."""
    img = frame
    if blink_alpha < 255:
        img = frame.copy()
        img.set_alpha(blink_alpha)
    draw_x = rect.centerx - img.get_width() // 2 - int(cam_x)
    draw_y = rect.bottom - (img.get_height() - bottom_margin) - int(cam_y)
    surface.blit(img, (draw_x, draw_y))
