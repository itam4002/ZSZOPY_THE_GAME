"""Asset generator for ZSZOPY THE GAME.

Extracts character sprites and collectibles from Tekstury/Templatki, Tekstury/Points,
and Tekstury/Background, generates multi-frame retro animations, blurred background,
platform tiles, and 8-bit chiptune WAV sound effects.
"""

from collections import deque
import math
import os
import random
import struct
import wave

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEKSTURY_DIR = os.path.join(ROOT_DIR, "Tekstury")
TEMPLATKI_DIR = os.path.join(TEKSTURY_DIR, "Templatki")
POINTS_DIR = os.path.join(TEKSTURY_DIR, "Points")
BG_DIR = os.path.join(TEKSTURY_DIR, "Background")
TILES_DIR = os.path.join(TEKSTURY_DIR, "Tiles")
AUDIO_DIR = os.path.join(ROOT_DIR, "Dzwieki")


def ensure_dir(path):
    os.makedirs(path, exist_ok=True)
    return path


def clean_alpha_noise(im, threshold=28, min_component_pixels=0):
    """Zero out nearly-transparent edge noise, optionally drop small stray specks, and crop."""
    rgba = im.convert("RGBA")
    px = rgba.load()
    w, h = rgba.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a < threshold:
                px[x, y] = (0, 0, 0, 0)

    if min_component_pixels > 0:
        visited = [[False] * w for _ in range(h)]
        for sy in range(h):
            for sx in range(w):
                if visited[sy][sx] or px[sx, sy][3] == 0:
                    continue
                comp = []
                q = deque([(sx, sy)])
                visited[sy][sx] = True
                while q:
                    cx, cy = q.popleft()
                    comp.append((cx, cy))
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nx, ny = cx + dx, cy + dy
                        if 0 <= nx < w and 0 <= ny < h and not visited[ny][nx] and px[nx, ny][3] > 0:
                            visited[ny][nx] = True
                            q.append((nx, ny))
                if len(comp) < min_component_pixels:
                    for cx, cy in comp:
                        px[cx, cy] = (0, 0, 0, 0)

    bbox = rgba.getbbox()
    return rgba.crop(bbox) if bbox else rgba


def remove_interior_white_pockets(im, min_y_ratio=0.35, max_component=4000):
    """Remove enclosed pure-white background pockets (e.g. between arm and torso)."""
    rgba = im.convert("RGBA")
    w, h = rgba.size
    px = rgba.load()
    visited = [[False] * w for _ in range(h)]
    start_y = int(h * min_y_ratio)
    for sy in range(start_y, h):
        for sx in range(w):
            if visited[sy][sx]:
                continue
            r, g, b, a = px[sx, sy]
            if a > 0 and min(r, g, b) > 243 and (max(r, g, b) - min(r, g, b)) < 14:
                comp = []
                q = deque([(sx, sy)])
                visited[sy][sx] = True
                while q:
                    cx, cy = q.popleft()
                    comp.append((cx, cy))
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nx, ny = cx + dx, cy + dy
                        if 0 <= nx < w and start_y <= ny < h and not visited[ny][nx]:
                            nr, ng, nb, na = px[nx, ny]
                            if na > 0 and min(nr, ng, nb) > 238 and (max(nr, ng, nb) - min(nr, ng, nb)) < 18:
                                visited[ny][nx] = True
                                q.append((nx, ny))
                if len(comp) <= max_component:
                    for cx, cy in comp:
                        px[cx, cy] = (0, 0, 0, 0)
    return rgba


def flood_remove_background(im, is_bg_fn, defringe=True):
    """Remove exterior background via 4-connected flood-fill from image borders."""
    rgba = im.convert("RGBA")
    w, h = rgba.size
    px = rgba.load()
    visited = [[False] * w for _ in range(h)]
    q = deque()

    for x in range(w):
        q.append((x, 0))
        q.append((x, h - 1))
    for y in range(h):
        q.append((0, y))
        q.append((w - 1, y))

    while q:
        x, y = q.popleft()
        if x < 0 or x >= w or y < 0 or y >= h or visited[y][x]:
            continue
        visited[y][x] = True
        r, g, b, a = px[x, y]
        if a == 0 or is_bg_fn(r, g, b, a, x, y, w, h):
            px[x, y] = (0, 0, 0, 0)
            q.append((x + 1, y))
            q.append((x - 1, y))
            q.append((x, y + 1))
            q.append((x, y - 1))

    if defringe:
        # Softly trim bright/slate anti-aliased fringe pixels directly bordering transparent pixels
        to_fade = []
        for y in range(1, h - 1):
            for x in range(1, w - 1):
                r, g, b, a = px[x, y]
                if a == 0:
                    continue
                if any(px[x + dx, y + dy][3] == 0 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    if is_bg_fn(r, g, b, a, x, y, w, h, soft=True):
                        to_fade.append((x, y, r, g, b, a))
        for x, y, r, g, b, a in to_fade:
            px[x, y] = (r, g, b, int(a * 0.25))

    bbox = rgba.getbbox()
    return rgba.crop(bbox) if bbox else rgba


def is_slate_panel_bg(r, g, b, a, x, y, w, h, soft=False):
    """Match slate-blue mini-sprite box background and floor drop shadow."""
    bg = (63, 80, 96)
    dist = abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2])
    limit = 65 if soft else 42
    if dist < limit:
        return True
    # Also remove elliptical dark-slate shadow under feet (bottom 15% of crop)
    if y > int(h * 0.84) and b >= r and 20 <= r <= 68 and (b - r) >= 8 and (max(r, g, b) - min(r, g, b)) <= 40:
        return True
    return False


def is_white_bg(r, g, b, a, x, y, w, h, soft=False):
    """Match pure/near-white flat background."""
    thresh = 205 if soft else 230
    return min(r, g, b) > thresh and (max(r, g, b) - min(r, g, b)) < 32


def place_bottom_center(sprite, canvas_w, canvas_h, bottom_margin=6, dx=0, dy=0):
    """Place sprite with feet anchored at bottom-center, supporting subpixel float offsets."""
    canvas = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    ix = int(math.floor(dx))
    iy = int(math.floor(dy))
    fx = float(dx) - ix
    fy = float(dy) - iy
    px = (canvas_w - sprite.width) // 2 + ix
    py = canvas_h - bottom_margin - sprite.height + iy
    canvas.paste(sprite, (px, py), sprite)
    if abs(fx) > 0.004 or abs(fy) > 0.004:
        canvas = canvas.transform(canvas.size, Image.AFFINE, (1.0, 0.0, -fx, 0.0, 1.0, -fy), resample=Image.BICUBIC)
    return canvas


def scale_to_height(im, target_h, crisp=False):
    ratio = target_h / float(im.height)
    new_w = max(1, int(round(im.width * ratio)))
    resample = Image.NEAREST if crisp else Image.LANCZOS
    return im.resize((new_w, target_h), resample)


def make_flash_variant(im, tint_rgb=(255, 70, 70), mix=0.55):
    """Create retro hurt/hit flash frame preserving alpha."""
    out = im.copy()
    px = out.load()
    w, h = out.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a > 0:
                nr = int(r * (1 - mix) + tint_rgb[0] * mix)
                ng = int(g * (1 - mix) + tint_rgb[1] * mix)
                nb = int(b * (1 - mix) + tint_rgb[2] * mix)
                px[x, y] = (nr, ng, nb, a)
    return out


def make_crouch_sprite(idle_sprite):
    """Compress lower legs/hips vertically while keeping head crisp."""
    w, h = idle_sprite.size
    split_y = int(h * 0.44)
    head_torso = idle_sprite.crop((0, 0, w, split_y))
    legs = idle_sprite.crop((0, split_y, w, h))
    squashed_legs = legs.resize((w, max(8, int(legs.height * 0.52))), Image.LANCZOS)
    crouched = Image.new("RGBA", (w, head_torso.height + squashed_legs.height - 4), (0, 0, 0, 0))
    crouched.paste(head_torso.rotate(-4, resample=Image.BICUBIC, expand=False), (2, 0), head_torso)
    crouched.paste(squashed_legs, (0, head_torso.height - 4), squashed_legs)
    return crouched


def make_run_cycle_sprites(idle_sp, run_sp, target_h=90, count=24, allow_leg_flip=False):
    """Synthesize a smooth 24-frame dual-stride run cycle with 24 strictly unique sprites."""
    run = scale_to_height(run_sp, target_h)
    w, h = run.size
    hip = int(h * 0.72)
    upper = run.crop((0, 0, w, hip))
    lower = run.crop((0, hip - 4, w, h))
    lower_flip = lower.transpose(Image.FLIP_LEFT_RIGHT) if allow_leg_flip else lower

    def build_stride(use_flip, leg_scale_x, leg_scale_y, leg_shift_x, lean_deg):
        src_leg = lower_flip if use_flip else lower
        nw = max(8, int(round(w * leg_scale_x)))
        nh = max(8, int(round(src_leg.height * leg_scale_y)))
        l_res = src_leg.resize((nw, nh), Image.LANCZOS)
        comb = Image.new("RGBA", (w + 22, h + 12), (0, 0, 0, 0))
        lx = 11 + (w - nw) // 2 + leg_shift_x
        ly = hip - 4
        comb.paste(l_res, (lx, ly), l_res)
        comb.alpha_composite(upper, (11, 0))
        rot = comb.rotate(-lean_deg, resample=Image.BICUBIC, expand=True)
        bbox = rot.getbbox()
        return rot.crop(bbox) if bbox else rot

    frames = []
    half = max(1, count // 2)
    for i in range(count):
        local = i % half
        ph = local / float(half)
        th_full = 2.0 * math.pi * i / float(count)
        use_flip = allow_leg_flip and (i >= half)
        # Dual stride over 0..2pi + full-cycle counter-rock so every frame 0..23 is distinct
        sx = 0.86 + 0.14 * math.sin(ph * math.pi) + 0.025 * math.cos(th_full)
        sy = 0.91 + 0.095 * math.cos(ph * math.pi * 2.0) + 0.015 * math.sin(th_full)
        sh = int(round(math.cos(ph * math.pi) * 2.5 + 0.7 * math.sin(th_full)))
        lean = 2.2 + 2.4 * math.sin(ph * math.pi) + 0.85 * math.cos(th_full)
        dy_f = -3.4 * max(0.0, math.sin(ph * math.pi)) - 0.55 * math.cos(th_full)
        frames.append((build_stride(use_flip, sx, sy, sh, lean), dy_f))
    return frames


def save_png_fast(im, path):
    """Save lossless RGBA PNG quickly using compress_level=1."""
    im.save(path, compress_level=1)


def draw_melee_slash_overlay(canvas_w, canvas_h, color_main, color_glow, progress):
    """Create a smooth continuous pixel-art melee swing crescent on the right side (progress in 0.0..1.0)."""
    ov = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(ov)
    p = max(0.0, min(1.0, (progress / 4.0) if isinstance(progress, int) else float(progress)))
    cx = canvas_w // 2 + 10 + int(round(p * 6))
    cy = canvas_h - 46
    bell = math.sin(p * math.pi)
    start_a = int(round(-82 + p * 48))
    end_a = int(round(-5 + min(1.0, p * 1.45) * 76))
    if end_a <= start_a + 6:
        end_a = start_a + 12
    rx_l = int(round(-6 + p * 10))
    rx_r = int(round(38 + bell * 17))
    ry_t = int(round(-24 - bell * 11))
    ry_b = int(round(16 + bell * 12))
    alpha_g = max(30, min(245, int(round(75 + bell * 170))))
    w_glow = max(3, int(round(3 + bell * 6)))
    draw.arc([cx + rx_l, cy + ry_t, cx + rx_r, cy + ry_b], start=start_a, end=end_a, fill=color_glow + (alpha_g,), width=w_glow)
    if bell > 0.28:
        alpha_m = max(40, min(255, int(round(bell * 255))))
        w_main = max(2, int(round(2 + bell * 2.5)))
        draw.arc(
            [cx + rx_l + 3, cy + ry_t + 4, cx + rx_r - 4, cy + ry_b - 4],
            start=start_a + 5,
            end=max(start_a + 10, end_a - 5),
            fill=color_main + (alpha_m,),
            width=w_main,
        )
    return ov


def draw_sonic_overlay(canvas_w, canvas_h, color_main, color_glow, progress):
    """Create smoothly expanding sonic/energy rings across 24-frame attack M."""
    ov = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(ov)
    p = max(0.0, min(1.0, (progress / 4.0) if isinstance(progress, int) else float(progress)))
    cx = canvas_w // 2 + 22
    cy = canvas_h - 54
    rad = int(round(8 + p * 34))
    alpha = max(35, min(245, int(round(245 * (1.0 - p * 0.82)))))
    draw.arc([cx - rad // 2, cy - rad, cx + rad, cy + rad], start=-58, end=58, fill=color_glow + (alpha,), width=5)
    draw.arc([cx - rad // 2 + 4, cy - rad + 4, cx + rad - 4, cy + rad - 4], start=-48, end=48, fill=color_main + (alpha,), width=2)
    return ov


def draw_death_stars(canvas_w, canvas_h, progress):
    ov = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(ov)
    base_a = (progress * 0.7) if isinstance(progress, int) else (float(progress) * 2.0 * math.pi)
    for k in range(3):
        ang = base_a + k * (2.0 * math.pi / 3.0)
        sx = int(canvas_w // 2 + math.cos(ang) * 20)
        sy = int(canvas_h - 42 + math.sin(ang) * 7)
        draw.rectangle([sx - 2, sy - 2, sx + 2, sy + 2], fill=(255, 225, 70, 230))
    return ov


def _build_player_anim_frames(
    name,
    out_dir,
    idle_raw,
    run_raw,
    jump_raw,
    attack_raw,
    target_h,
    melee_colors,
    sonic_colors,
    uniform_scale=False,
    use_idle_for_melee=False,
    prefix="",
    include_hurt_death=True,
    width_mult=1.0,
    attack_m_raw=None,
    alt_melee_colors=None,
):
    """Build ultra-smooth 24-frame-per-action player animation sets (all states = 24 frames) into out_dir."""
    ensure_dir(out_dir)
    CANVAS_W, CANVAS_H = 144, 128
    N = 24

    def apply_size(im, h_target):
        if uniform_scale:
            scale = h_target / float(idle_raw.height)
            nw = max(1, int(round(im.width * scale * width_mult)))
            nh = max(1, int(round(im.height * scale)))
            return im.resize((nw, nh), Image.LANCZOS)
        scaled = scale_to_height(im, h_target)
        if abs(width_mult - 1.0) > 0.01:
            scaled = scaled.resize((max(1, int(round(scaled.width * width_mult))), scaled.height), Image.LANCZOS)
        return scaled

    idle_base = apply_size(idle_raw, target_h)
    run_base = apply_size(run_raw, target_h)
    jump_base = apply_size(jump_raw, target_h if uniform_scale else target_h + 4)
    atk_base = apply_size(attack_raw, target_h)
    atk_m_base = apply_size(attack_m_raw, target_h) if attack_m_raw is not None else atk_base

    # 1. IDLE (24 distinct elliptical breathing & posture frames)
    for i in range(N):
        th = 2.0 * math.pi * i / float(N)
        s = math.sin(th)
        c = math.cos(th)
        dx_f = 0.75 * c
        dy_f = -1.1 + 1.1 * s
        ang = 1.45 * s + 0.55 * c
        sp = idle_base.rotate(ang, resample=Image.BICUBIC, expand=True)
        save_png_fast(place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=dx_f, dy=dy_f), os.path.join(out_dir, f"{prefix}idle_{i}.png"))

    # 2. RUN (24 distinct alternating stride frames)
    run_frames = make_run_cycle_sprites(idle_base, run_base, target_h=idle_base.height, count=N)
    for i, (sp, dy) in enumerate(run_frames):
        th = 2.0 * math.pi * i / float(N)
        save_png_fast(place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=2.0 + 0.45 * math.sin(th), dy=dy), os.path.join(out_dir, f"{prefix}run_{i}.png"))

    # 3. JUMP (24 fluid parabolic arc frames: takeoff -> ascent -> apex -> descent -> landing)
    for i in range(N):
        u = i / float(N - 1)
        ang = 9.0 - 17.0 * u
        dy_f = -math.sin(u * math.pi) * 5.5
        sp = jump_base.rotate(ang, resample=Image.BICUBIC, expand=True)
        save_png_fast(place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=(u - 0.5) * 1.2, dy=dy_f), os.path.join(out_dir, f"{prefix}jump_{i}.png"))

    # 4. CROUCH (24 distinct ducked breathing frames)
    crouch_sp = make_crouch_sprite(idle_base)
    for i in range(N):
        th = 2.0 * math.pi * i / float(N)
        s = math.sin(th)
        c = math.cos(th)
        c_im = crouch_sp.rotate(1.15 * s + 0.45 * c, resample=Image.BICUBIC, expand=True)
        save_png_fast(place_bottom_center(c_im, CANVAS_W, CANVAS_H, dx=0.65 * c, dy=0.55 * (1.0 - s)), os.path.join(out_dir, f"{prefix}crouch_{i}.png"))

    # 5. ATTACK N (24 smooth melee swing frames: windup -> whip strike -> followthrough -> recover)
    strike_base = idle_base if use_idle_for_melee else atk_base
    for i in range(N):
        u = i / float(N - 1)
        if u < 0.24:
            k = u / 0.24
            src = idle_base
            ang = 2.0 + 11.0 * math.sin(k * math.pi * 0.5)
            dx_f = -6.0 * math.sin(k * math.pi * 0.5)
            dy_f = -k * 1.0
            slash_p = None if u < 0.16 else (u - 0.16) / 0.68
        elif u < 0.68:
            k = (u - 0.24) / 0.44
            bell = math.sin(k * math.pi * 0.85)
            src = strike_base
            ang = 3.0 - 16.0 * bell
            dx_f = 2.0 + 11.0 * bell
            dy_f = -(1.0 + 2.2 * bell)
            slash_p = (u - 0.16) / 0.68
        else:
            k = (u - 0.68) / 0.32
            src = strike_base if k < 0.35 else idle_base
            ang = -9.0 * (1.0 - k) - 0.4
            dx_f = 9.0 * (1.0 - k) + 0.6
            dy_f = -2.0 * (1.0 - k)
            slash_p = ((u - 0.16) / 0.68) if u <= 0.84 else None
        sp = src.rotate(ang, resample=Image.BICUBIC, expand=True)
        frame = place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=dx_f, dy=dy_f)
        if slash_p is not None:
            cols = alt_melee_colors if (alt_melee_colors is not None and (i // 2) % 2 == 1) else melee_colors
            frame = Image.alpha_composite(frame, draw_melee_slash_overlay(CANVAS_W, CANVAS_H, cols[0], cols[1], slash_p))
        save_png_fast(frame, os.path.join(out_dir, f"{prefix}attack_n_{i}.png"))

    # 6. ATTACK M (24 smooth ranged cast/throw frames — all 24 strictly unique)
    for i in range(N):
        u = i / float(N - 1)
        if u < 0.22:
            k = u / 0.22
            ang = 1.2 + 8.0 * math.sin(k * math.pi * 0.5)
            dx_f = -0.7 - 4.5 * math.sin(k * math.pi * 0.5)
            dy_f = -k * 1.0
            ring_p = None
        elif u < 0.72:
            k = (u - 0.22) / 0.50
            bell = math.sin(k * math.pi * 0.85)
            ang = 5.0 * (1.0 - min(1.0, k * 2.2)) - 6.0 * bell
            dx_f = -1.0 + 9.5 * bell
            dy_f = -(1.0 + 2.0 * bell)
            ring_p = k
        else:
            k = (u - 0.72) / 0.28
            ang = -4.0 * (1.0 - k) - 0.5
            dx_f = 5.0 * (1.0 - k) + 0.5
            dy_f = -1.5 * (1.0 - k)
            ring_p = None
        sp = atk_m_base.rotate(ang, resample=Image.BICUBIC, expand=True)
        frame = place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=dx_f, dy=dy_f)
        if ring_p is not None:
            frame = Image.alpha_composite(frame, draw_sonic_overlay(CANVAS_W, CANVAS_H, sonic_colors[0], sonic_colors[1], ring_p))
        save_png_fast(frame, os.path.join(out_dir, f"{prefix}attack_m_{i}.png"))

    if include_hurt_death:
        # 7. HURT (24 smooth recoil & flash frames)
        for i in range(N):
            u = i / float(N - 1)
            decay = (1.0 - u) ** 1.25
            ang = 15.0 * decay
            mix = 0.64 * decay
            col = (255, int(round(58 + 110 * u)), int(round(58 + 30 * u)))
            dx = -int(round(6.5 * math.sin(min(1.0, u * 1.3) * math.pi * 0.85) * (1.0 - 0.5 * u)))
            dy = -int(round(2.5 * math.sin(u * math.pi)))
            h_sp = make_flash_variant(idle_base.rotate(ang, resample=Image.BICUBIC, expand=True), col, mix)
            save_png_fast(place_bottom_center(h_sp, CANVAS_W, CANVAS_H, dx=dx, dy=dy), os.path.join(out_dir, f"{prefix}hurt_{i}.png"))

        # 8. DEATH (24 smooth collapse & dizzy-star frames)
        for i in range(N):
            u = i / float(N - 1)
            fall = math.sin(min(1.0, u / 0.78) * math.pi * 0.5)
            ang = 6.0 + 84.0 * fall
            sp = idle_base.rotate(ang, resample=Image.BICUBIC, expand=True)
            if u >= 0.55:
                sp = make_flash_variant(sp, (180, 180, 190), 0.25 * ((u - 0.55) / 0.45))
            dx = -int(round(fall * 16.0))
            dy = int(round(fall * 10.0))
            frame = place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=dx, dy=dy)
            if u >= 0.32:
                frame = Image.alpha_composite(frame, draw_death_stars(CANVAS_W, CANVAS_H, (u - 0.32) / 0.68))
            save_png_fast(frame, os.path.join(out_dir, f"{prefix}death_{i}.png"))

    print(f"Generated sprites for {name} -> {out_dir}")


def generate_player_character(name, tt_img, segment_boxes, portrait_box, out_dir, melee_colors, sonic_colors):
    """Extract and generate full animation set + portrait for Bartek or Tomek."""
    ensure_dir(out_dir)

    # Extract 4 template sprites (IDLE, RUN, JUMP, ATTACK)
    extracted = []
    for x0, x1 in segment_boxes:
        crop = tt_img.crop((x0, 1120, x1, 1380))
        sp = flood_remove_background(crop, is_slate_panel_bg, defringe=True)
        extracted.append(sp)

    idle_raw, run_raw, jump_raw, attack_raw = extracted
    portrait_crop = tt_img.crop(portrait_box)
    portrait_crop.resize((320, 290), Image.LANCZOS).save(os.path.join(out_dir, "portrait.png"))

    _build_player_anim_frames(
        name=name,
        out_dir=out_dir,
        idle_raw=idle_raw,
        run_raw=run_raw,
        jump_raw=jump_raw,
        attack_raw=attack_raw,
        target_h=90,
        melee_colors=melee_colors,
        sonic_colors=sonic_colors,
    )


def is_halo_safe_white(r, g, b, a, x, y, w, h, soft=False):
    """Match pure white background while preserving warm pale-gold halo pixels."""
    thresh = 232 if soft else 242
    return min(r, g, b) > thresh and (max(r, g, b) - min(r, g, b)) < 16


def generate_bartek_buddha(out_dir):
    """Generate Golden Peaceful Buddha animation frames for Bartek's B special mode."""
    ensure_dir(out_dir)
    sheet = Image.open(os.path.join(TEMPLATKI_DIR, "Templatka_Bartek_Budda.png")).convert("RGBA")
    boxes = [(100, 415), (445, 835), (915, 1320)]

    extracted = []
    for x0, x1 in boxes:
        crop = sheet.crop((x0, 90, x1, sheet.height - 60))
        sp = flood_remove_background(crop, is_halo_safe_white, defringe=True)
        extracted.append(sp)

    meditate_raw, float_raw, radiate_raw = extracted
    TARGET_H = 92
    scale = TARGET_H / float(meditate_raw.height)

    def scale_u(im):
        return im.resize((max(1, int(round(im.width * scale))), max(1, int(round(im.height * scale)))), Image.LANCZOS)

    med_base = scale_u(meditate_raw)
    flt_base = scale_u(float_raw)
    rad_base = scale_u(radiate_raw)

    CANVAS_W, CANVAS_H = 144, 128
    N = 24

    # Serene levitation idle (24 distinct frames)
    for i in range(N):
        th = 2.0 * math.pi * i / float(N)
        dy_f = -4.0 - math.sin(th) * 3.5
        dx_f = 0.85 * math.cos(th)
        sp = med_base.rotate(math.sin(th) * 1.1, resample=Image.BICUBIC, expand=True)
        save_png_fast(place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=dx_f, dy=dy_f), os.path.join(out_dir, f"buddha_idle_{i}.png"))

    # Peaceful floating glide (24 distinct frames)
    for i in range(N):
        th = 2.0 * math.pi * i / float(N)
        dy_f = -5.0 - math.sin(th) * 3.5
        ang = -2.2 * math.cos(th)
        sp = flt_base.rotate(ang, resample=Image.BICUBIC, expand=True)
        save_png_fast(place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=2.0 + 0.6 * math.sin(th), dy=dy_f), os.path.join(out_dir, f"buddha_run_{i}.png"))

    # Ascending / descending levitation jump (24 distinct frames)
    for i in range(N):
        u = i / float(N - 1)
        ang = 6.0 - 10.0 * u
        dy_f = -3.0 - math.sin(u * math.pi) * 7.5
        save_png_fast(
            place_bottom_center(flt_base.rotate(ang, resample=Image.BICUBIC, expand=True), CANVAS_W, CANVAS_H, dx=(u - 0.5) * 1.0, dy=dy_f),
            os.path.join(out_dir, f"buddha_jump_{i}.png"),
        )

    # Low lotus meditation crouch (24 distinct frames)
    crouch = med_base.resize((med_base.width + 3, int(med_base.height * 0.88)), Image.LANCZOS)
    for i in range(N):
        th = 2.0 * math.pi * i / float(N)
        dy_f = -1.6 - 1.6 * math.sin(th)
        dx_f = 0.65 * math.cos(th)
        c_im = crouch.rotate(0.95 * math.sin(th) + 0.35 * math.cos(th), resample=Image.BICUBIC, expand=True)
        save_png_fast(place_bottom_center(c_im, CANVAS_W, CANVAS_H, dx=dx_f, dy=dy_f), os.path.join(out_dir, f"buddha_crouch_{i}.png"))

    # Attack N & M in Buddha form (24 distinct smooth frames radiating peaceful golden aura)
    for i in range(N):
        u = i / float(N - 1)
        bell = math.sin(u * math.pi)
        ang = 4.2 * (1.0 - min(1.0, u * 2.2)) - 5.5 * bell - 0.4 * u
        dx_f = -3.0 + 11.0 * bell + 0.5 * u
        dy_f = -(3.0 + 4.5 * bell + 0.3 * u)
        fx_p = ((u - 0.14) / 0.72) if 0.14 <= u <= 0.86 else None
        sp_n = rad_base.rotate(ang, resample=Image.BICUBIC, expand=True)
        frame_n = place_bottom_center(sp_n, CANVAS_W, CANVAS_H, dx=dx_f, dy=dy_f)
        frame_m = place_bottom_center(sp_n, CANVAS_W, CANVAS_H, dx=dx_f, dy=dy_f)
        if fx_p is not None:
            frame_n = Image.alpha_composite(frame_n, draw_melee_slash_overlay(CANVAS_W, CANVAS_H, (255, 248, 190), (255, 204, 56), fx_p))
            frame_m = Image.alpha_composite(frame_m, draw_sonic_overlay(CANVAS_W, CANVAS_H, (255, 248, 200), (255, 210, 72), fx_p))
        save_png_fast(frame_n, os.path.join(out_dir, f"buddha_attack_n_{i}.png"))
        save_png_fast(frame_m, os.path.join(out_dir, f"buddha_attack_m_{i}.png"))

    print(f"Generated Golden Buddha sprites for Bartek -> {out_dir}")


def generate_tomek_viking(out_dir):
    """Generate Angry Viking Berserker sprites for Tomek's B special mode."""
    ensure_dir(out_dir)
    sheet = Image.open(os.path.join(TEMPLATKI_DIR, "Templatka_Tomek_Wiking.png")).convert("RGBA")
    boxes = [(95, 365), (372, 678), (678, 985), (1000, 1305)]

    extracted = []
    for x0, x1 in boxes:
        crop = sheet.crop((x0, 90, x1, sheet.height - 60))
        sp = flood_remove_background(crop, is_white_bg, defringe=True)
        sp = remove_interior_white_pockets(sp, min_y_ratio=0.35, max_component=3500)
        extracted.append(sp)

    idle_raw, run_raw, jump_raw, attack_raw = extracted
    _build_player_anim_frames(
        name="Tomek (Wiking)",
        out_dir=out_dir,
        idle_raw=idle_raw,
        run_raw=run_raw,
        jump_raw=jump_raw,
        attack_raw=attack_raw,
        target_h=94,
        melee_colors=((255, 220, 210), (236, 48, 48)),
        sonic_colors=((255, 215, 200), (240, 56, 48)),
        uniform_scale=True,
        prefix="viking_",
        include_hurt_death=True,
    )


def generate_karol(out_dir):
    """Generate shortest playable hero Guitarist Karol + Bitcoin projectile sprite."""
    ensure_dir(out_dir)
    sheet = Image.open(os.path.join(TEMPLATKI_DIR, "Templatka_Karol_chibi.png")).convert("RGBA")
    boxes = [(40, 338), (338, 670), (668, 990), (1008, 1315)]

    extracted = []
    for x0, x1 in boxes:
        crop = sheet.crop((x0, 100, x1, sheet.height - 80))
        sp = flood_remove_background(crop, is_white_bg, defringe=True)
        sp = remove_interior_white_pockets(sp, min_y_ratio=0.40, max_component=2500)
        extracted.append(sp)

    idle_raw, run_raw, jump_raw, attack_raw = extracted

    # Portrait matching Bartek/Tomek concert stage cards
    port = Image.open(os.path.join(TEMPLATKI_DIR, "Templatka_Karol_portrait.png")).convert("RGBA")
    port.crop((60, 70, 964, 960)).resize((320, 290), Image.LANCZOS).save(os.path.join(out_dir, "portrait.png"))

    # Crisp golden Bitcoin coin sprite extracted from Templatka_Karol.tiff
    raw_karol = Image.open(os.path.join(TEMPLATKI_DIR, "Templatka_Karol.tiff")).convert("RGBA")
    coin_crop = raw_karol.crop((1520, 340, 1825, 645))
    cpx = coin_crop.load()
    for cy in range(coin_crop.height):
        for cx in range(coin_crop.width):
            if cpx[cx, cy][3] < 165:
                cpx[cx, cy] = (0, 0, 0, 0)
    cw, ch = coin_crop.size
    vis = [[False] * cw for _ in range(ch)]
    comps = []
    for sy in range(ch):
        for sx in range(cw):
            if not vis[sy][sx] and cpx[sx, sy][3] > 0:
                q = deque([(sx, sy)])
                vis[sy][sx] = True
                comp = []
                while q:
                    px_x, px_y = q.popleft()
                    comp.append((px_x, px_y))
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nx, ny = px_x + dx, px_y + dy
                        if 0 <= nx < cw and 0 <= ny < ch and not vis[ny][nx] and cpx[nx, ny][3] > 0:
                            vis[ny][nx] = True
                            q.append((nx, ny))
                comps.append(comp)
    keep = set(max(comps, key=len))
    for cy in range(ch):
        for cx in range(cw):
            if (cx, cy) not in keep:
                cpx[cx, cy] = (0, 0, 0, 0)
    coin_clean = coin_crop.crop(coin_crop.getbbox()).resize((32, 32), Image.LANCZOS)
    coin_clean.save(os.path.join(out_dir, "bitcoin.png"))

    # Karol is noticeably the shortest of all characters (74 px vs 90 px Bartek/Tomek)
    _build_player_anim_frames(
        name="Karol",
        out_dir=out_dir,
        idle_raw=idle_raw,
        run_raw=run_raw,
        jump_raw=jump_raw,
        attack_raw=attack_raw,
        target_h=74,
        melee_colors=((255, 225, 160), (235, 65, 80)),
        sonic_colors=((255, 235, 120), (255, 175, 40)),
        uniform_scale=True,
        use_idle_for_melee=True,
    )


def generate_stara_baba(out_dir):
    """Generate chibi pixel-art Stara Baba sprites matching Bartek & Tomek."""
    ensure_dir(out_dir)
    sheet = Image.open(os.path.join(TEMPLATKI_DIR, "Templatka_Enemy_chibi.png")).convert("RGBA")
    boxes = [(55, 305), (320, 646), (646, 977), (977, 1315)]

    raw_poses = []
    for x0, x1 in boxes:
        crop = sheet.crop((x0, 120, x1, sheet.height - 80))
        sp = flood_remove_background(crop, is_white_bg, defringe=True)
        sp = remove_interior_white_pockets(sp, min_y_ratio=0.45, max_component=3500)
        raw_poses.append(sp)

    idle_raw, walk_raw, cane_raw, shout_raw = raw_poses
    TARGET_H = 92
    scale = TARGET_H / float(idle_raw.height)

    def scale_uniform(im):
        return im.resize((max(1, int(round(im.width * scale))), max(1, int(round(im.height * scale)))), Image.LANCZOS)

    idle_base = scale_uniform(idle_raw)
    walk_base = scale_uniform(walk_raw)
    cane_base = scale_uniform(cane_raw)
    shout_base = scale_uniform(shout_raw)

    CANVAS_W, CANVAS_H = 152, 128
    N = 24

    # 1. IDLE (24 distinct fluid breathing frames)
    for i in range(N):
        th = 2.0 * math.pi * i / float(N)
        s = math.sin(th)
        c = math.cos(th)
        sp = idle_base.rotate(s * 1.45 + c * 0.5, resample=Image.BICUBIC, expand=True)
        save_png_fast(
            place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=0.75 * c, dy=-1.0 + 1.0 * s),
            os.path.join(out_dir, f"idle_{i}.png"),
        )

    # 2. WALK (24 distinct fluid frames without skirt breaks)
    walk_frames = make_run_cycle_sprites(idle_base, walk_base, target_h=walk_base.height, count=N, allow_leg_flip=False)
    for i, (sp, dy) in enumerate(walk_frames):
        th = 2.0 * math.pi * i / float(N)
        save_png_fast(place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=1.0 + 0.45 * math.sin(th), dy=dy), os.path.join(out_dir, f"walk_{i}.png"))

    # 3. ATTACK CANE (24 fluid frames)
    for i in range(N):
        u = i / float(N - 1)
        if u < 0.25:
            k = u / 0.25
            src = idle_base
            ang = 10.0 * math.sin(k * math.pi * 0.5)
            dx_f = -5.0 * math.sin(k * math.pi * 0.5)
            dy_f = -k
        elif u < 0.70:
            k = (u - 0.25) / 0.45
            bell = math.sin(k * math.pi * 0.88)
            src = cane_base
            ang = 2.0 - 9.0 * bell
            dx_f = 3.0 + 9.0 * bell
            dy_f = -(1.0 + 2.0 * bell)
        else:
            k = (u - 0.70) / 0.30
            src = idle_base
            ang = -4.0 * (1.0 - k) - 0.4
            dx_f = 5.0 * (1.0 - k) + 0.4
            dy_f = 0.0
        save_png_fast(
            place_bottom_center(src.rotate(ang, resample=Image.BICUBIC, expand=True), CANVAS_W, CANVAS_H, dx=dx_f, dy=dy_f),
            os.path.join(out_dir, f"attack_cane_{i}.png"),
        )

    # 4. ATTACK INSULT (24 distinct fluid frames)
    for i in range(N):
        u = i / float(N - 1)
        bell = math.sin(u * math.pi)
        ang = 5.0 * (1.0 - min(1.0, u * 2.2)) - 4.5 * bell - 0.4 * u
        dx_f = -2.0 + 9.0 * bell + 0.5 * u
        dy_f = -3.0 * bell - 0.3 * u
        sp = shout_base.rotate(ang, resample=Image.BICUBIC, expand=True)
        if 0.35 <= u <= 0.65:
            sp = make_flash_variant(sp, (255, 110, 70), 0.15 * math.sin(((u - 0.35) / 0.30) * math.pi))
        save_png_fast(place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=dx_f, dy=dy_f), os.path.join(out_dir, f"attack_insult_{i}.png"))

    # 5. HURT (24 frames) & DEATH (24 frames)
    for i in range(N):
        u = i / float(N - 1)
        decay = (1.0 - u) ** 1.25
        hurt = make_flash_variant(idle_base.rotate(13.0 * decay, resample=Image.BICUBIC, expand=True), (255, int(65 + 95 * u), 70), 0.60 * decay)
        save_png_fast(place_bottom_center(hurt, CANVAS_W, CANVAS_H, dx=-int(round(5.5 * decay)), dy=-2 + int(round(2 * u))), os.path.join(out_dir, f"hurt_{i}.png"))

    for i in range(N):
        u = i / float(N - 1)
        fall = math.sin(min(1.0, u / 0.78) * math.pi * 0.5)
        sp = idle_base.rotate(6.0 + 84.0 * fall, resample=Image.BICUBIC, expand=True)
        frame = place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=-int(round(fall * 15)), dy=int(round(fall * 10)))
        if u >= 0.32:
            frame = Image.alpha_composite(frame, draw_death_stars(CANVAS_W, CANVAS_H, (u - 0.32) / 0.68))
        save_png_fast(frame, os.path.join(out_dir, f"death_{i}.png"))

    print(f"Generated sprites for Stara Baba -> {out_dir}")


def generate_boss_orzel(out_dir):
    """Generate Boss 'Orzeł Ubrany w Jeans' 24-frame sprites in Tekstury/Boss from Templatka_Boss.png."""
    ensure_dir(out_dir)
    sheet = Image.open(os.path.join(TEMPLATKI_DIR, "Templatka_Boss.png")).convert("RGBA")
    half_w = sheet.width // 2
    brawler_raw = flood_remove_background(sheet.crop((0, 0, half_w, sheet.height)), is_white_bg, defringe=True)
    brawler_raw = remove_interior_white_pockets(brawler_raw, min_y_ratio=0.36, max_component=5000)
    fly_raw = flood_remove_background(sheet.crop((half_w, 0, sheet.width, sheet.height)), is_white_bg, defringe=True)
    fly_raw = remove_interior_white_pockets(fly_raw, min_y_ratio=0.36, max_component=5000)

    CANVAS_W, CANVAS_H = 260, 236
    brawler = scale_to_height(brawler_raw, 174)
    fly_base = scale_to_height(fly_raw, 198)
    N = 24

    # 1. IDLE (24 distinct frames)
    for i in range(N):
        th = 2.0 * math.pi * i / float(N)
        s = math.sin(th)
        c = math.cos(th)
        sp = brawler.rotate(1.65 * s + 0.55 * c, resample=Image.BICUBIC, expand=True)
        save_png_fast(place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=1.05 * c, dy=-1.5 + 1.5 * s), os.path.join(out_dir, f"idle_{i}.png"))

    # 2. WALK (24 smooth brawler steps)
    for i in range(N):
        th = 2.0 * math.pi * i / float(N)
        ang = math.sin(th) * 3.5 + math.cos(th) * 0.6
        dx_f = math.cos(th) * 2.5
        dy_f = -abs(math.sin(th)) * 3.5 - 0.4 * math.sin(th)
        sp = brawler.rotate(ang, resample=Image.BICUBIC, expand=True)
        save_png_fast(place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=dx_f, dy=dy_f), os.path.join(out_dir, f"walk_{i}.png"))

    # 3. FLY (24 fluid wingbeat frames)
    for i in range(N):
        th = 2.0 * math.pi * i / float(N)
        sx = 1.0 + 0.055 * math.sin(th)
        sy = 1.0 - 0.065 * math.sin(th)
        ang = 3.2 * math.cos(th) + 0.8 * math.sin(th)
        dx_f = 1.2 * math.cos(th)
        dy_f = -7.0 - math.sin(th) * 5.5
        w, h = fly_base.size
        sp = fly_base.resize((int(w * sx), int(h * sy)), Image.LANCZOS).rotate(ang, resample=Image.BICUBIC, expand=True)
        save_png_fast(place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=dx_f, dy=dy_f), os.path.join(out_dir, f"fly_{i}.png"))

    # 4. DIVE / SWOOP (24 frames)
    for i in range(N):
        u = i / float(N - 1)
        ang = -10.0 - 9.5 * math.sin(u * math.pi) - 0.5 * u
        sp = fly_base.rotate(ang, resample=Image.BICUBIC, expand=True)
        frame = place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=4.0 + u * 0.8, dy=-4.0 - math.sin(u * math.pi))
        ov = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        for s in range(3):
            y0 = 32 + s * 36 + int(round(u * 24.0))
            d.line([(16, y0), (62, y0 - 16)], fill=(180, 225, 255, 175), width=3)
        save_png_fast(Image.alpha_composite(frame, ov), os.path.join(out_dir, f"dive_{i}.png"))

    # 5. ATTACK JEANS (24 distinct frames)
    for i in range(N):
        u = i / float(N - 1)
        bell = math.sin(u * math.pi)
        ang = 3.5 * (1.0 - min(1.0, u * 2.2)) - 6.5 * bell - 0.5 * u
        sp = brawler.rotate(ang, resample=Image.BICUBIC, expand=True)
        sp = make_flash_variant(sp, (70, 145, 255), 0.08 + 0.16 * bell)
        frame = place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=5.0 * bell + 0.5 * u, dy=-(3.5 * bell + 0.3 * u))
        if 0.15 <= u <= 0.85:
            ov = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)
            alpha = int(round(75 + 145 * bell))
            pad = int(round(30 - 10 * bell))
            d.ellipse([pad, 34, CANVAS_W - pad, CANVAS_H - 14], outline=(90, 175, 255, alpha), width=4)
            frame = Image.alpha_composite(frame, ov)
        save_png_fast(frame, os.path.join(out_dir, f"attack_jeans_{i}.png"))

    # 6. ATTACK ZIMNY LUT (24 frames)
    for i in range(N):
        u = i / float(N - 1)
        bell = math.sin(u * math.pi)
        sp = fly_base if 0.14 <= u <= 0.86 else brawler
        sp = make_flash_variant(sp, (100, 235, 255), 0.12 + 0.22 * bell)
        frame = place_bottom_center(sp, CANVAS_W, CANVAS_H, dy=-int(round(6.5 * bell)))
        ov = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        cx, cy = CANVAS_W // 2 + 44, CANVAS_H // 2 - 20
        for b in range(4):
            ang = b * 1.4 + u * 3.2
            reach = 18 + bell * 36
            x2 = int(cx + math.cos(ang) * reach)
            y2 = int(cy + math.sin(ang) * reach)
            d.line([(cx, cy), ((cx + x2) // 2 + 6, (cy + y2) // 2 - 5), (x2, y2)], fill=(150, 245, 255, 235), width=3)
        save_png_fast(Image.alpha_composite(frame, ov), os.path.join(out_dir, f"attack_lut_{i}.png"))

    # 7. HURT (24 frames) & DEATH (24 frames)
    for i in range(N):
        u = i / float(N - 1)
        decay = (1.0 - u) ** 1.25
        hurt = make_flash_variant(brawler.rotate(13.0 * decay, resample=Image.BICUBIC, expand=True), (255, int(68 + 90 * u), 70), 0.60 * decay)
        save_png_fast(place_bottom_center(hurt, CANVAS_W, CANVAS_H, dx=-int(round(6 * decay)), dy=-2), os.path.join(out_dir, f"hurt_{i}.png"))

    for i in range(N):
        u = i / float(N - 1)
        fall = math.sin(min(1.0, u / 0.78) * math.pi * 0.5)
        sp = brawler.rotate(6.0 + 84.0 * fall, resample=Image.BICUBIC, expand=True)
        frame = place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=-int(round(fall * 22)), dy=int(round(fall * 12)))
        if u >= 0.32:
            frame = Image.alpha_composite(frame, draw_death_stars(CANVAS_W, CANVAS_H, (u - 0.32) / 0.68))
        save_png_fast(frame, os.path.join(out_dir, f"death_{i}.png"))

    print(f"Generated sprites for Boss Orzeł -> {out_dir}")


def generate_points_and_background():
    """Clean Money.png & Health.tiff and create blurred Szopa background."""
    money_raw = Image.open(os.path.join(POINTS_DIR, "Money.png"))
    money_clean = flood_remove_background(money_raw, is_white_bg, defringe=True)
    scale_to_height(money_clean, 44).save(os.path.join(POINTS_DIR, "Money_clean.png"))

    health_raw = Image.open(os.path.join(POINTS_DIR, "Health.tiff"))
    health_clean = clean_alpha_noise(health_raw, threshold=28)
    scale_to_height(health_clean, 52).save(os.path.join(POINTS_DIR, "Health_clean.png"))

    bg_raw = Image.open(os.path.join(BG_DIR, "Szopa_Background.png")).convert("RGBA")
    target_h = 720
    target_w = int(round(bg_raw.width * (target_h / bg_raw.height)))
    bg_scaled = bg_raw.resize((target_w, target_h), Image.LANCZOS)
    # Create seamless horizontal loop: [original | mirrored] before Gaussian blur
    bg_mirror = bg_scaled.transpose(Image.FLIP_LEFT_RIGHT)
    bg_pano = Image.new("RGBA", (target_w * 2, target_h))
    bg_pano.paste(bg_scaled, (0, 0))
    bg_pano.paste(bg_mirror, (target_w, 0))
    bg_blurred = bg_pano.filter(ImageFilter.GaussianBlur(radius=6.5))
    # Gentle darkening/contrast tweak so foreground platforms & sprites stand out crisply
    bg_blurred = ImageEnhance.Brightness(bg_blurred).enhance(0.80)
    bg_blurred.save(os.path.join(BG_DIR, "Szopa_Background_blurred.png"))
    print("Generated clean Money, Health, and blurred Szopa background")


def generate_tiles():
    """Create retro pixel-art tiles matching the Polish farmyard / Szopa theme."""
    ensure_dir(TILES_DIR)
    random.seed(42)
    TILE = 48

    # 1. Farmyard dirt + grass top ground tile
    ground = Image.new("RGBA", (TILE, TILE), (92, 62, 42, 255))
    d = ImageDraw.Draw(ground)
    for _ in range(42):
        rx = random.randint(2, TILE - 6)
        ry = random.randint(14, TILE - 6)
        col = random.choice([(72, 48, 32, 255), (112, 78, 52, 255), (84, 58, 40, 255)])
        d.rectangle([rx, ry, rx + 3, ry + 2], fill=col)
    # Grass & gravel top edge
    d.rectangle([0, 0, TILE, 11], fill=(88, 128, 54, 255))
    d.rectangle([0, 0, TILE, 4], fill=(122, 166, 72, 255))
    for x in range(0, TILE, 4):
        drop = random.choice([10, 12, 14])
        d.rectangle([x, 8, x + 3, drop], fill=(72, 108, 44, 255))
    d.line([(0, 0), (TILE, 0)], fill=(154, 198, 94, 255), width=2)
    ground.save(os.path.join(TILES_DIR, "ground_top.png"))

    # 2. Deep dirt fill tile
    dirt = Image.new("RGBA", (TILE, TILE), (78, 52, 36, 255))
    d = ImageDraw.Draw(dirt)
    for _ in range(55):
        rx = random.randint(1, TILE - 5)
        ry = random.randint(1, TILE - 5)
        col = random.choice([(58, 38, 26, 255), (96, 66, 46, 255), (68, 46, 32, 255)])
        d.rectangle([rx, ry, rx + 4, ry + 3], fill=col)
    dirt.save(os.path.join(TILES_DIR, "ground_fill.png"))

    # 3. Wooden shed plank platform (one-way or solid platform matching Szopa barn wood)
    plank = Image.new("RGBA", (TILE, 24), (0, 0, 0, 0))
    d = ImageDraw.Draw(plank)
    d.rectangle([0, 0, TILE - 1, 23], fill=(124, 82, 48, 255), outline=(42, 26, 16, 255), width=2)
    d.line([(2, 3), (TILE - 3, 3)], fill=(156, 108, 66, 255), width=2)
    d.line([(2, 12), (TILE - 3, 12)], fill=(90, 56, 32, 255), width=2)
    d.line([(2, 20), (TILE - 3, 20)], fill=(68, 42, 24, 255), width=2)
    # Iron nails
    for nx in (8, TILE - 10):
        d.rectangle([nx, 6, nx + 2, 8], fill=(60, 66, 74, 255))
        d.rectangle([nx, 15, nx + 2, 17], fill=(60, 66, 74, 255))
    plank.save(os.path.join(TILES_DIR, "wood_platform.png"))

    # 4. Corrugated rusty shed roof platform
    roof = Image.new("RGBA", (TILE, 24), (0, 0, 0, 0))
    d = ImageDraw.Draw(roof)
    d.rectangle([0, 0, TILE - 1, 23], fill=(104, 108, 114, 255), outline=(36, 38, 42, 255), width=2)
    for x in range(4, TILE - 4, 8):
        d.rectangle([x, 3, x + 3, 20], fill=(138, 144, 150, 255))
        d.rectangle([x + 4, 3, x + 6, 20], fill=(78, 82, 88, 255))
    # Rust patches
    d.rectangle([10, 8, 18, 15], fill=(142, 78, 42, 210))
    d.rectangle([30, 12, 38, 18], fill=(128, 68, 36, 210))
    roof.save(os.path.join(TILES_DIR, "roof_platform.png"))

    # 5. Wooden crate / hay bale prop block
    crate = Image.new("RGBA", (TILE, TILE), (138, 94, 52, 255))
    d = ImageDraw.Draw(crate)
    d.rectangle([0, 0, TILE - 1, TILE - 1], outline=(46, 28, 16, 255), width=3)
    d.rectangle([6, 6, TILE - 7, TILE - 7], fill=(116, 76, 40, 255), outline=(58, 36, 20, 255), width=2)
    d.line([(6, 6), (TILE - 7, TILE - 7)], fill=(154, 108, 62, 255), width=4)
    d.line([(TILE - 7, 6), (6, TILE - 7)], fill=(96, 62, 34, 255), width=3)
    crate.save(os.path.join(TILES_DIR, "crate.png"))

    # 6. Brick boss arena floor tile
    arena = Image.new("RGBA", (TILE, TILE), (96, 94, 98, 255))
    d = ImageDraw.Draw(arena)
    d.rectangle([0, 0, TILE, 6], fill=(148, 144, 142, 255))
    d.line([(0, 6), (TILE, 6)], fill=(48, 46, 50, 255), width=2)
    for row_y in (8, 22, 36):
        offset = 0 if (row_y // 14) % 2 == 0 else 12
        d.line([(0, row_y + 12), (TILE, row_y + 12)], fill=(58, 56, 60, 255), width=2)
        for bx in range(offset, TILE, 24):
            d.line([(bx, row_y), (bx, row_y + 12)], fill=(58, 56, 60, 255), width=2)
    arena.save(os.path.join(TILES_DIR, "arena_floor.png"))
    print("Generated platform and terrain tiles ->", TILES_DIR)


def write_wav(filename, samples, sample_rate=22050):
    path = os.path.join(AUDIO_DIR, filename)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for s in samples:
            val = max(-32767, min(32767, int(s * 32767)))
            frames.extend(struct.pack("<h", val))
        wf.writeframes(bytes(frames))


def generate_retro_audio():
    """Generate retro 8-bit chiptune WAV sound effects."""
    ensure_dir(AUDIO_DIR)
    sr = 22050

    def square_sweep(f0, f1, dur, vol=0.28):
        n = int(sr * dur)
        out = []
        phase = 0.0
        for i in range(n):
            t = i / n
            freq = f0 + (f1 - f0) * t
            phase += freq / sr
            sq = 1.0 if (phase % 1.0) < 0.5 else -1.0
            env = (1.0 - t) ** 0.7
            out.append(sq * vol * env)
        return out

    def noise_burst(dur, vol=0.28):
        n = int(sr * dur)
        out = []
        rng = random.Random(7)
        for i in range(n):
            env = (1.0 - i / n) ** 1.3
            out.append(rng.uniform(-1.0, 1.0) * vol * env)
        return out

    def note_seq(freqs, note_dur, vol=0.25):
        out = []
        for f in freqs:
            n = int(sr * note_dur)
            for i in range(n):
                env = 1.0 - (i / n) * 0.4
                sq = 1.0 if ((i * f / sr) % 1.0) < 0.5 else -1.0
                out.append(sq * vol * env)
        return out

    write_wav("jump.wav", square_sweep(210, 560, 0.14, 0.22))
    write_wav("attack_n.wav", square_sweep(340, 140, 0.09, 0.25) + noise_burst(0.04, 0.15))
    write_wav("attack_m.wav", square_sweep(190, 740, 0.12, 0.26) + square_sweep(640, 260, 0.14, 0.20))
    write_wav("hit.wav", noise_burst(0.11, 0.30))
    write_wav("cane.wav", square_sweep(280, 95, 0.12, 0.26))
    write_wav("insult.wav", note_seq([440, 392, 523], 0.055, 0.22))
    write_wav("coin.wav", note_seq([659, 988], 0.065, 0.24))
    write_wav("heal.wav", note_seq([523, 659, 784, 1046], 0.07, 0.24))
    write_wav("boss_roar.wav", square_sweep(170, 82, 0.32, 0.30) + noise_burst(0.18, 0.20))
    write_wav("victory.wav", note_seq([523, 659, 784, 1046, 784, 1046], 0.11, 0.25))
    write_wav("gameover.wav", note_seq([392, 349, 311, 261], 0.16, 0.25))

    # Peaceful serene gong + ascending lotus chime for Golden Buddha mode
    buddha_dur = 0.75
    buddha_samples = []
    n_bud = int(sr * buddha_dur)
    for i in range(n_bud):
        t = i / n_bud
        env = math.exp(-3.4 * t)
        chord = (
            math.sin(2 * math.pi * 261.63 * i / sr) * 0.45
            + math.sin(2 * math.pi * 392.00 * i / sr) * 0.30
            + math.sin(2 * math.pi * 523.25 * i / sr) * 0.25
            + math.sin(2 * math.pi * 783.99 * i / sr) * 0.15 * math.exp(-5.0 * t)
        )
        buddha_samples.append(chord * 0.36 * env)
    write_wav("buddha.wav", buddha_samples)

    # Fierce Norse war-horn + berserker roar for Tomek Viking mode
    write_wav(
        "viking.wav",
        square_sweep(130, 196, 0.25, 0.28) + square_sweep(196, 146, 0.35, 0.30) + noise_burst(0.14, 0.18),
    )

    # Upbeat retro 8-bit bass/lead loop for gameplay background music
    step_dur = 0.135
    bass_notes = [110, 110, 130.8, 146.8, 110, 110, 164.8, 146.8] * 4
    lead_notes = [
        440, 0, 523.25, 587.33, 659.25, 0, 587.33, 523.25,
        440, 0, 392.0, 440, 523.25, 493.88, 440, 0,
        440, 523.25, 659.25, 0, 783.99, 659.25, 587.33, 523.25,
        587.33, 0, 523.25, 440, 392.0, 440, 329.63, 440,
    ]
    bgm = []
    n_step = int(sr * step_dur)
    for b_freq, l_freq in zip(bass_notes, lead_notes):
        for i in range(n_step):
            t = i / n_step
            b_env = max(0.2, 1.0 - t * 0.7)
            b_wave = (1.0 if ((i * b_freq / sr) % 1.0) < 0.35 else -1.0) * 0.11 * b_env
            l_wave = 0.0
            if l_freq > 0:
                l_env = max(0.15, 1.0 - t * 0.6)
                l_wave = (1.0 if ((i * l_freq / sr) % 1.0) < 0.5 else -1.0) * 0.08 * l_env
            bgm.append(b_wave + l_wave)
    write_wav("bgm_retro.wav", bgm)
    print("Generated 8-bit retro audio ->", AUDIO_DIR)


def main():
    tt = Image.open(os.path.join(TEMPLATKI_DIR, "Templatka_Bartek_Tomek.tiff")).convert("RGBA")

    generate_player_character(
        name="Bartek",
        tt_img=tt,
        segment_boxes=[(232, 388), (454, 646), (704, 898), (950, 1218)],
        portrait_box=(265, 255, 938, 1050),
        out_dir=os.path.join(TEKSTURY_DIR, "Bartek"),
        melee_colors=((255, 245, 190), (255, 190, 60)),
        sonic_colors=((230, 250, 255), (120, 220, 255)),
    )
    generate_bartek_buddha(os.path.join(TEKSTURY_DIR, "Bartek"))
    generate_player_character(
        name="Tomek",
        tt_img=tt,
        segment_boxes=[(1560, 1744), (1782, 2006), (2026, 2246), (2304, 2556)],
        portrait_box=(1758, 255, 2465, 1050),
        out_dir=os.path.join(TEKSTURY_DIR, "Tomek"),
        melee_colors=((220, 240, 255), (110, 175, 255)),
        sonic_colors=((200, 245, 255), (70, 185, 255)),
    )
    generate_tomek_viking(os.path.join(TEKSTURY_DIR, "Tomek"))
    generate_karol(os.path.join(TEKSTURY_DIR, "Karol"))
    generate_stara_baba(os.path.join(TEKSTURY_DIR, "Enemy"))
    generate_boss_orzel(os.path.join(TEKSTURY_DIR, "Boss"))
    generate_points_and_background()
    generate_tiles()
    generate_retro_audio()


if __name__ == "__main__":
    main()
