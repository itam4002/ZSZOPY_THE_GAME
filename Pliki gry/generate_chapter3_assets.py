"""Final Boss Kamil Destiny asset & rock SFX generator for ZSZOPY THE GAME.

Generates 24-unique-sprites-per-second (24 frames per state, 24/24 unique) 16-bit chibi sprites
into Tekstury/BossKamil and distorted AC/DC guitar + bandana whip SFX into Dzwieki/.
"""

from collections import deque
import math
import os
import random

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

from generate_assets import (
    BG_DIR,
    TEKSTURY_DIR,
    TEMPLATKI_DIR,
    TILES_DIR,
    clean_alpha_noise,
    draw_death_stars,
    draw_melee_slash_overlay,
    ensure_dir,
    make_flash_variant,
    make_run_cycle_sprites,
    place_bottom_center,
    save_png_fast,
    write_wav,
)
from generate_chapter2_assets import _erase_rect, _slice_sheet_boxes


def _draw_thunder_solo_fx(w, h, progress, idx):
    """Draw crackling AC/DC Thunderstruck lightning bolts & shockwave rings from SG guitar headstock."""
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    p = max(0.0, min(1.0, float(progress)))
    # Headstock tip position on right-facing solo_sp inside 264x240 canvas
    hx = w // 2 + 64
    hy = h - 108

    # Glowing headstock spark core
    bell = math.sin(p * math.pi)
    core_r = max(3, int(round(5 + 7 * bell)))
    d.ellipse([hx - core_r, hy - core_r, hx + core_r, hy + core_r], fill=(255, 76, 56, int(190 * bell + 40)))
    d.ellipse([hx - core_r // 2, hy - core_r // 2, hx + core_r // 2, hy + core_r // 2], fill=(255, 248, 210, 245))

    # Expanding crimson-gold sonic shockwave ring
    rad_x = int(round(10 + p * 44))
    rad_y = int(round(16 + p * 54))
    alpha_ring = max(35, min(245, int(round(240 * (1.0 - p * 0.72)))))
    d.arc([hx - rad_x // 2, hy - rad_y, hx + rad_x, hy + rad_y], start=-66, end=66, fill=(238, 48, 54, alpha_ring), width=5)
    d.arc([hx - rad_x // 2 + 4, hy - rad_y + 5, hx + rad_x - 4, hy + rad_y - 5], start=-56, end=56, fill=(255, 214, 68, alpha_ring), width=3)

    # Jagged forked lightning bolts shooting outward
    for b_idx, base_ang in enumerate((-0.34, 0.0, 0.32)):
        reach = 18 + p * 56
        pts = [(hx, hy)]
        for seg in range(1, 5):
            frac = seg / 4.0
            jag = math.sin(idx * 1.9 + b_idx * 2.3 + seg * 2.1) * (6.5 * bell + 2.0)
            ang = base_ang
            px = int(round(hx + math.cos(ang) * (reach * frac) - math.sin(ang) * jag))
            py = int(round(hy + math.sin(ang) * (reach * frac) + math.cos(ang) * jag))
            pts.append((px, py))
        d.line(pts, fill=(238, 46, 54, max(45, int(225 * (1.0 - p * 0.55)))), width=5)
        d.line(pts, fill=(255, 216, 72, max(55, int(245 * (1.0 - p * 0.5)))), width=3)
        d.line(pts, fill=(255, 252, 240, max(55, int(250 * (1.0 - p * 0.5)))), width=1)
    return ov


def _draw_bandana_whip_fx(w, h, progress):
    """Draw crimson paisley bandana whip-crack crescent & stun flash."""
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    p = max(0.0, min(1.0, float(progress)))
    bell = math.sin(p * math.pi)
    cx = w // 2 + 42 + int(round(p * 26))
    cy = h - 86

    start_a = int(round(-74 + p * 44))
    end_a = int(round(-8 + min(1.0, p * 1.45) * 76))
    if end_a <= start_a + 8:
        end_a = start_a + 12
    alpha_r = max(35, min(245, int(round(80 + 165 * bell))))
    d.arc([cx - 10, cy - 36, cx + 56, cy + 32], start=start_a, end=end_a, fill=(224, 32, 44, alpha_r), width=max(3, int(round(3 + 6 * bell))))
    if bell > 0.25:
        d.arc(
            [cx - 6, cy - 32, cx + 52, cy + 28],
            start=start_a + 5,
            end=max(start_a + 10, end_a - 5),
            fill=(255, 214, 92, int(round(235 * bell))),
            width=max(2, int(round(2 + 2.5 * bell))),
        )
    # Whip-tip sonic snap star near peak extension
    if 0.28 <= p <= 0.72:
        tx = cx + 48
        ty = cy - 4
        sr = int(round(5 + 7 * bell))
        d.line([(tx - sr, ty), (tx + sr, ty)], fill=(255, 240, 180, 235), width=2)
        d.line([(tx, ty - sr), (tx, ty + sr)], fill=(255, 240, 180, 235), width=2)
    return ov


def _draw_electric_sparks(w, h, sp_h, idx, total=24, intensity=1.0):
    """Draw ambient rock electricity sparks around Kamil Destiny."""
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    top_y = h - 6 - sp_h
    th = 2.0 * math.pi * idx / float(total)
    cx = w // 2
    cy = top_y + sp_h // 2
    count = 4
    for k in range(count):
        a0 = th * 2.0 + k * (2.0 * math.pi / count)
        rx = 46 + 8 * math.sin(th + k)
        ry = 54 + 6 * math.cos(th * 2.0 + k)
        x0 = int(round(cx + math.cos(a0) * rx))
        y0 = int(round(cy + math.sin(a0) * ry))
        x1 = x0 + int(round(math.cos(a0 + 0.9) * (10 * intensity)))
        y1 = y0 - int(round(8 + 6 * intensity))
        xm = (x0 + x1) // 2 + (5 if (idx + k) % 2 == 0 else -5)
        ym = (y0 + y1) // 2
        al = max(40, min(240, int(round(195 * intensity))))
        d.line([(x0, y0), (xm, ym), (x1, y1)], fill=(238, 48, 56, al), width=3)
        d.line([(x0, y0), (xm, ym), (x1, y1)], fill=(255, 226, 92, al), width=1)
    return ov


def generate_kamil_destiny():
    """Generate 24-unique-sprites-per-action 16-bit chibi Final Boss Kamil Destiny + stage portrait."""
    out_dir = ensure_dir(os.path.join(TEKSTURY_DIR, "BossKamil"))

    # 1. Stage / Dialogue Portrait from KamilDestiny.tiff
    raw_tiff = Image.open(os.path.join(TEMPLATKI_DIR, "KamilDestiny.tiff")).convert("RGBA")
    port_crop = raw_tiff.crop((1156, 1264, 1308, 1414))
    port_crop.resize((240, 240), Image.NEAREST).save(os.path.join(out_dir, "portrait.png"))

    # 2. Extract 4 cohesive 16-bit chibi poses (IDLE, WALK, SOLO GROMU, SMAGNIĘCIE CHUSTĄ)
    sheet = Image.open(os.path.join(TEMPLATKI_DIR, "Templatka_Boss_Kamil_chibi.png")).convert("RGBA")
    # min_y_ratio=0.68 protects white teeth, silver dogtag & SG pickups while clearing white gap between legs!
    idle_raw, walk_raw, solo_raw, whip_raw = _slice_sheet_boxes(
        sheet,
        [(75, 355), (362, 675), (690, 975), (992, 1332)],
        min_y_ratio=0.68,
        max_comp=1800,
        min_comp=45,
    )

    CANVAS_W, CANVAS_H = 312, 210
    TARGET_H = 136
    N = 24
    scale = TARGET_H / float(idle_raw.height)

    def scale_u(im):
        return im.resize((max(1, int(round(im.width * scale))), max(1, int(round(im.height * scale)))), Image.LANCZOS)

    idle_sp = scale_u(idle_raw)
    walk_sp = scale_u(walk_raw)
    solo_sp = scale_u(solo_raw)
    whip_sp = scale_u(whip_raw)

    # 1. IDLE (24 distinct rock-groove frames at 24 fps)
    for i in range(N):
        th = 2.0 * math.pi * i / float(N)
        s = math.sin(th)
        c = math.cos(th)
        sp = idle_sp.rotate(1.55 * s + 0.55 * c, resample=Image.BICUBIC, expand=True)
        save_png_fast(
            place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=0.9 * c, dy=-1.4 + 1.4 * s),
            os.path.join(out_dir, f"idle_{i}.png"),
        )

    # 2. WALK (24 distinct stepping frames combining passing crossover & dynamic rocker stride)
    raw_stride = make_run_cycle_sprites(idle_sp, walk_sp, target_h=walk_sp.height, count=N, allow_leg_flip=False)
    walk_built = []
    for i in range(N):
        th = 2.0 * math.pi * i / float(N)
        local = i % 12
        if local in (0, 11):
            lean = -3.0 + 0.65 * math.cos(th) + (-0.4 if local == 11 else 0.4)
            sp = idle_sp.rotate(lean, resample=Image.BICUBIC, expand=True)
            dy = -1.0 + 0.45 * math.sin(th)
        else:
            sp, dy = raw_stride[i]
        walk_built.append((sp, dy))
        save_png_fast(
            place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=2.0 + 0.5 * math.cos(th), dy=dy),
            os.path.join(out_dir, f"walk_{i}.png"),
        )

    # 3. RUSH (24 distinct high-tempo Furia Maturzysty stage-rush frames)
    for i in range(N):
        th = 2.0 * math.pi * i / float(N)
        sp, dy = walk_built[i]
        tilted = sp.rotate(-6.2 + 0.6 * math.sin(th), resample=Image.BICUBIC, expand=True)
        jitter = 1.6 * math.sin(2.0 * th) + 0.65 * math.cos(th)
        fr = place_bottom_center(tilted, CANVAS_W, CANVAS_H, dx=5.5 + jitter, dy=dy - 1.2)
        fr = Image.alpha_composite(fr, _draw_electric_sparks(CANVAS_W, CANVAS_H, sp.height, i, total=N, intensity=0.85))
        save_png_fast(fr, os.path.join(out_dir, f"rush_{i}.png"))

    # 4. INTRO / FURY ROAR (24 distinct concert entrance power-chord frames)
    for i in range(N):
        u = i / float(N - 1)
        th = 2.0 * math.pi * i / float(N)
        base = idle_sp if u < 0.25 else solo_sp
        bell = math.sin(u * math.pi)
        ang = 4.5 * bell + 0.6 * math.cos(th)
        sp = make_flash_variant(base.rotate(ang, resample=Image.BICUBIC, expand=True), (255, 175, 58), 0.22 * bell)
        fr = place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=0.8 * math.cos(th), dy=-2.8 * bell)
        fr = Image.alpha_composite(fr, _draw_electric_sparks(CANVAS_W, CANVAS_H, sp.height, i, total=N, intensity=0.5 + 0.6 * bell))
        save_png_fast(fr, os.path.join(out_dir, f"intro_{i}.png"))

    # 5. ATTACK THUNDER ("Solo Gromu" — 24 distinct Thunderstruck riff frames)
    for i in range(N):
        u = i / float(N - 1)
        if u < 0.20:
            k = u / 0.20
            base = idle_sp
            ang = 8.5 * math.sin(k * math.pi * 0.5)
            dx_f = -5.5 * math.sin(k * math.pi * 0.5)
            dy_f = -k
            fx_p = None
        elif u < 0.78:
            k = (u - 0.20) / 0.58
            bell = math.sin(k * math.pi * 0.88)
            vib = math.sin(i * 1.8) * 1.1
            base = solo_sp
            ang = 3.5 * bell + vib
            dx_f = 2.5 + 5.0 * bell
            dy_f = -(1.5 + 2.5 * bell)
            fx_p = k
        else:
            k = (u - 0.78) / 0.22
            base = solo_sp if k < 0.4 else idle_sp
            ang = 2.5 * (1.0 - k) - 0.4
            dx_f = 3.5 * (1.0 - k) + 0.4
            dy_f = -1.2 * (1.0 - k)
            fx_p = None
        sp = base.rotate(ang, resample=Image.BICUBIC, expand=True)
        if fx_p is not None:
            sp = make_flash_variant(sp, (255, 206, 84), 0.12 * math.sin(fx_p * math.pi))
        fr = place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=dx_f, dy=dy_f)
        if fx_p is not None:
            fr = Image.alpha_composite(fr, _draw_thunder_solo_fx(CANVAS_W, CANVAS_H, fx_p, i))
        save_png_fast(fr, os.path.join(out_dir, f"attack_thunder_{i}.png"))

    # 6. ATTACK BANDANA ("Smagnięcie Chustą" — 24 distinct close-range bandana whip frames)
    for i in range(N):
        u = i / float(N - 1)
        if u < 0.22:
            k = u / 0.22
            base = idle_sp
            ang = 10.5 * math.sin(k * math.pi * 0.5)
            dx_f = -7.0 * math.sin(k * math.pi * 0.5)
            dy_f = -k
            whip_p = None
        elif u < 0.74:
            k = (u - 0.22) / 0.52
            bell = math.sin(k * math.pi * 0.86)
            base = whip_sp
            ang = 2.0 - 11.5 * bell
            dx_f = 3.0 + 13.0 * bell
            dy_f = -(1.2 + 2.4 * bell)
            whip_p = (u - 0.22) / 0.60
        else:
            k = (u - 0.74) / 0.26
            use_whip = k < 0.35
            base = whip_sp if use_whip else idle_sp
            ang = -5.5 * (1.0 - k) - 0.4
            dx_f = 7.0 * (1.0 - k) + 0.5
            dy_f = -1.5 * (1.0 - k)
            whip_p = ((u - 0.22) / 0.60) if use_whip else None
        fr = place_bottom_center(base.rotate(ang, resample=Image.BICUBIC, expand=True), CANVAS_W, CANVAS_H, dx=dx_f, dy=dy_f)
        if whip_p is not None:
            fr = Image.alpha_composite(fr, _draw_bandana_whip_fx(CANVAS_W, CANVAS_H, whip_p))
        save_png_fast(fr, os.path.join(out_dir, f"attack_bandana_{i}.png"))

    # 7. HURT (24 distinct recoil & flash frames)
    for i in range(N):
        u = i / float(N - 1)
        decay = (1.0 - u) ** 1.25
        hurt = make_flash_variant(
            idle_sp.rotate(13.5 * decay, resample=Image.BICUBIC, expand=True),
            (255, int(64 + 98 * u), 70),
            0.62 * decay,
        )
        save_png_fast(
            place_bottom_center(hurt, CANVAS_W, CANVAS_H, dx=-6.5 * decay, dy=-2.0 + 1.8 * u),
            os.path.join(out_dir, f"hurt_{i}.png"),
        )

    # 8. DEATH (24 distinct collapse frames with orbiting stars)
    for i in range(N):
        u = i / float(N - 1)
        fall = math.sin(min(1.0, u / 0.78) * math.pi * 0.5)
        sp = idle_sp.rotate(6.0 + 84.0 * fall, resample=Image.BICUBIC, expand=True)
        fr = place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=-fall * 24.0, dy=fall * 12.0)
        if u >= 0.32:
            fr = Image.alpha_composite(fr, draw_death_stars(CANVAS_W, CANVAS_H, (u - 0.32) / 0.68))
        save_png_fast(fr, os.path.join(out_dir, f"death_{i}.png"))

    print(f"Generated 24-fps unique 16-bit chibi sprites for Kamil Destiny -> {out_dir}")


def generate_kamil_audio():
    """Synthesize distorted AC/DC power-chord Thunderstruck riff & sharp bandana whip SFX."""
    sr = 22050

    def power_chord(root_hz, dur, vol=0.38):
        n = int(sr * dur)
        out = []
        rng = random.Random(int(root_hz))
        for i in range(n):
            t = i / float(sr)
            env = (1.0 - (i / float(n))) ** 0.55
            # Root + fifth (1.498x) + octave (2.0x) passed through tube overdrive tanh clipping
            raw = (
                math.sin(2.0 * math.pi * root_hz * t)
                + 0.85 * math.sin(2.0 * math.pi * (root_hz * 1.498) * t)
                + 0.55 * math.sin(2.0 * math.pi * (root_hz * 2.0) * t)
                + 0.18 * rng.uniform(-1.0, 1.0) * max(0.0, 1.0 - t * 6.0)
            )
            driven = math.tanh(raw * 2.6)
            out.append(driven * vol * env)
        return out

    # Thunderstruck-inspired rapid E5 -> B4 -> E5 -> G#5 overdriven guitar lick + thunder crack
    thunder_samples = (
        power_chord(164.81, 0.09, 0.36)
        + power_chord(246.94, 0.09, 0.36)
        + power_chord(329.63, 0.11, 0.38)
        + power_chord(415.30, 0.22, 0.40)
    )
    write_wav("guitar_thunder.wav", thunder_samples)

    # Supersonic red bandana whip crack
    n_w = int(sr * 0.20)
    rng_w = random.Random(77)
    whip_samples = []
    for i in range(n_w):
        u = i / float(n_w)
        # Brief whoosh (0..0.35) followed by sharp supersonic crack transient at u=0.36
        if u < 0.35:
            k = u / 0.35
            freq = 180.0 + 420.0 * k
            s = math.sin(2.0 * math.pi * freq * (i / float(sr))) * 0.22 * k
        else:
            k = (u - 0.35) / 0.65
            crack_env = (1.0 - k) ** 2.6
            s = (rng_w.uniform(-1.0, 1.0) * 0.75 + math.sin(2.0 * math.pi * (1350.0 - 900.0 * k) * (i / float(sr))) * 0.45) * 0.46 * crack_env
        whip_samples.append(max(-0.95, min(0.95, s)))
    write_wav("bandana_whip.wav", whip_samples)
    print("Generated Kamil Destiny rock & whip SFX")


def _erase_slate_rect(crop, x0_abs, y0_abs, x1_abs, y1_abs, crop_x0, crop_y0):
    """Clear unwanted card/neighbor artifacts directly to transparent alpha."""
    px = crop.load()
    cw, ch = crop.size
    lx0 = max(0, x0_abs - crop_x0)
    lx1 = min(cw, x1_abs - crop_x0)
    ly0 = max(0, y0_abs - crop_y0)
    ly1 = min(ch, y1_abs - crop_y0)
    for y in range(ly0, ly1):
        for x in range(lx0, lx1):
            px[x, y] = (0, 0, 0, 0)


def _extract_slate_sprite(sheet, box, mask_fn=None, remove_pockets=True, crop_tight=True):
    """Extract crisp pixel sprite from dark-slate UI panel gradient without haloes or dark neutral damage."""
    x0, y0, x1, y1 = box
    crop = sheet.crop((x0, y0, x1, y1)).convert("RGBA").copy()
    w, h = crop.size
    px = crop.load()

    # Sample background gradient BEFORE mask_fn creates transparent regions!
    def _sample_row_bg(y_row):
        for sx in (1, w - 2, w // 2, 4, max(0, w - 5)):
            r, g, b, a = px[sx, y_row]
            if a > 200 and (b - r) >= 4 and r <= 54 and b <= 80:
                return (r, g, b)
        return (28, 42, 52)

    tr, tg, tb = _sample_row_bg(1)
    br, bg_c, bb = _sample_row_bg(max(1, h - 2))

    if mask_fn is not None:
        mask_fn(crop, x0, y0)
        px = crop.load()

    def is_slate_bg(r, g, b, a, y):
        if a < 20:
            return True
        t = y / float(max(1, h - 1))
        rr = tr + (br - tr) * t
        rg = tg + (bg_c - tg) * t
        rb = tb + (bb - tb) * t
        dist = abs(r - rr) + abs(g - rg) + abs(b - rb)
        return dist <= 28

    vis = [[False] * w for _ in range(h)]
    q = deque()
    for y in range(h):
        for x in range(w):
            is_edge = x in (0, w - 1) or y in (0, h - 1)
            r, g, b, a = px[x, y]
            if a < 20 or (is_edge and is_slate_bg(r, g, b, a, y)):
                vis[y][x] = True
                q.append((x, y))

    while q:
        cx, cy = q.popleft()
        px[cx, cy] = (0, 0, 0, 0)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = cx + dx, cy + dy
            if 0 <= nx < w and 0 <= ny < h and not vis[ny][nx]:
                if is_slate_bg(*px[nx, ny], ny):
                    vis[ny][nx] = True
                    q.append((nx, ny))

    # Remove small enclosed slate triangles (e.g. between arm/bat/legs) strictly matching bluish slate
    if remove_pockets:
        pvis = [[False] * w for _ in range(h)]
        for sy in range(int(h * 0.30), h):
            for sx in range(w):
                r, g, b, a = px[sx, sy]
                if (
                    not pvis[sy][sx]
                    and a > 0
                    and (b - r) >= 7
                    and r <= 48
                    and g <= 64
                    and b <= 78
                    and is_slate_bg(r, g, b, a, sy)
                ):
                    comp = []
                    pq = deque([(sx, sy)])
                    pvis[sy][sx] = True
                    while pq:
                        cx, cy = pq.popleft()
                        comp.append((cx, cy))
                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            nx, ny = cx + dx, cy + dy
                            if 0 <= nx < w and 0 <= ny < h and not pvis[ny][nx]:
                                nr, ng, nb, na = px[nx, ny]
                                if na > 0 and (nb - nr) >= 6 and nr <= 50 and nb <= 82 and is_slate_bg(nr, ng, nb, na, ny):
                                    pvis[ny][nx] = True
                                    pq.append((nx, ny))
                    if len(comp) <= 1400:
                        for cx, cy in comp:
                            px[cx, cy] = (0, 0, 0, 0)

    # Clean 1px semi-slate fringes around dark outlines
    out = crop.copy()
    opx = out.load()
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            adj_clear = any(px[x + dx, y + dy][3] == 0 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if adj_clear and is_slate_bg(r, g, b, a, y):
                opx[x, y] = (0, 0, 0, 0)

    opx_res = clean_alpha_noise(out, threshold=25, min_component_pixels=24)
    if crop_tight:
        bbox = opx_res.getbbox()
        if bbox:
            return opx_res.crop(bbox)
    return opx_res


def _draw_molotov_flame_fx(w, h, sp_h, idx, total=24):
    """Add crisp flickering embers right around the native flame tip on Punk Miotacz's bottle."""
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    # Bottle mouth/flame center on 90px tall m_idle inside 168x144 canvas
    fx = w // 2 - 27
    fy = h - 6 - sp_h + 18
    th = 2.0 * math.pi * idx / float(total)
    # Soft warm radial glow + 2 flickering rising pixel embers
    a_glow = int(round(52 + 28 * math.sin(th * 2.0)))
    r_glow = 7 + int(round(2.0 * math.cos(th)))
    d.ellipse([fx - r_glow, fy - r_glow, fx + r_glow, fy + r_glow], fill=(255, 168, 44, a_glow))
    for k in range(2):
        phase = (idx / float(total) + k * 0.5) % 1.0
        ex = int(round(fx + math.sin(th * (2 + k) + k) * 3.0))
        ey = int(round(fy - 4 - phase * 11.0))
        col = (255, 226, 96, int(210 * (1.0 - phase))) if k == 0 else (255, 118, 28, int(200 * (1.0 - phase)))
        d.rectangle([ex - 1, ey - 1, ex + 1, ey + 1], fill=col)
    return ov


def generate_punks():
    """Extract and adapt all 3 Punk enemies from Templatka_Punki.tiff into 24-fps chibi sprite banks."""
    sheet = Image.open(os.path.join(TEMPLATKI_DIR, "Templatka_Punki.tiff")).convert("RGBA")
    N = 24
    CANVAS_W, CANVAS_H = 168, 144

    # ------------------------------------------------------------------
    # 1. PUNK SZYBKOBIEGACZ (Fast Charger)
    # ------------------------------------------------------------------
    def p1_run_mask(crop, x0, y0):
        # Remove static horizontal speed streaks behind shoulders while protecting elbow/mohawk
        _erase_slate_rect(crop, 368, 1228, 460, 1256, x0, y0)
        _erase_slate_rect(crop, 368, 1256, 430, 1274, x0, y0)

    def p1_atk_mask(crop, x0, y0):
        # Remove static grey bat swing arcs so our 24-fps arc animates cleanly
        _erase_slate_rect(crop, 708, 1202, 782, 1254, x0, y0)
        _erase_slate_rect(crop, 712, 1254, 742, 1272, x0, y0)

    p1_idle = _extract_slate_sprite(sheet, (196, 1192, 330, 1388))
    p1_run = _extract_slate_sprite(sheet, (368, 1198, 560, 1388), mask_fn=p1_run_mask)
    p1_atk = _extract_slate_sprite(sheet, (575, 1192, 784, 1388), mask_fn=p1_atk_mask)

    # Scale uniformly by scalp-to-feet (~155px -> 88px body; tall mohawk reaches ~104px)
    s1 = 88.0 / 155.0
    sc1 = lambda im: im.resize((max(1, int(round(im.width * s1))), max(1, int(round(im.height * s1)))), Image.LANCZOS)
    r_idle, r_run, r_atk = sc1(p1_idle), sc1(p1_run), sc1(p1_atk)

    runner_dir = ensure_dir(os.path.join(TEKSTURY_DIR, "EnemyPunkRunner"))
    for i in range(N):
        th = 2.0 * math.pi * i / float(N)
        sp = r_idle.rotate(1.4 * math.sin(th) + 0.5 * math.cos(th), resample=Image.BICUBIC, expand=True)
        save_png_fast(
            place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=0.75 * math.cos(th), dy=-1.0 + 1.0 * math.sin(th)),
            os.path.join(runner_dir, f"idle_{i}.png"),
        )

    walk_cycle = make_run_cycle_sprites(r_idle, r_run, target_h=r_run.height, count=N, allow_leg_flip=False)
    for i, (sp, dy) in enumerate(walk_cycle):
        th = 2.0 * math.pi * i / float(N)
        save_png_fast(
            place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=1.0 + 0.45 * math.sin(th), dy=dy),
            os.path.join(runner_dir, f"walk_{i}.png"),
        )
        # Rush: aggressive forward charger lean + motion burst bounce
        rush_sp = sp.rotate(-7.0 + 0.7 * math.cos(th), resample=Image.BICUBIC, expand=True)
        save_png_fast(
            place_bottom_center(rush_sp, CANVAS_W, CANVAS_H, dx=4.5 + 1.1 * math.cos(th), dy=dy - 1.5),
            os.path.join(runner_dir, f"rush_{i}.png"),
        )

    for i in range(N):
        u = i / float(N - 1)
        if u < 0.22:
            k = u / 0.22
            src, ang, dx_f, dy_f, fx_p = r_idle, 11.0 * math.sin(k * math.pi * 0.5), -6.0 * math.sin(k * math.pi * 0.5), -k, None
        elif u < 0.72:
            k = (u - 0.22) / 0.50
            bell = math.sin(k * math.pi * 0.85)
            src, ang, dx_f, dy_f, fx_p = r_atk, 3.0 - 14.0 * bell, 3.0 + 11.0 * bell, -(1.2 + 2.4 * bell), (u - 0.22) / 0.54
        else:
            k = (u - 0.72) / 0.28
            use_atk = k < 0.35
            src = r_atk if use_atk else r_idle
            ang, dx_f, dy_f = -7.5 * (1.0 - k) - 0.4, 7.0 * (1.0 - k) + 0.4, -1.2 * (1.0 - k)
            fx_p = None
        fr = place_bottom_center(src.rotate(ang, resample=Image.BICUBIC, expand=True), CANVAS_W, CANVAS_H, dx=dx_f, dy=dy_f)
        if fx_p is not None:
            bell_arc = math.sin(fx_p * math.pi)
            ov = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
            od = ImageDraw.Draw(ov)
            acx, acy = CANVAS_W // 2 + 28, CANVAS_H - 68
            sa = int(round(-72 + fx_p * 56))
            ea = int(round(sa + 64))
            od.arc([acx - 14, acy - 38, acx + 56, acy + 32], start=sa, end=ea, fill=(235, 68, 72, int(90 + 150 * bell_arc)), width=4)
            od.arc([acx - 11, acy - 35, acx + 53, acy + 29], start=sa + 4, end=ea - 4, fill=(255, 224, 155, int(230 * bell_arc)), width=2)
            fr = Image.alpha_composite(fr, ov)
        save_png_fast(fr, os.path.join(runner_dir, f"attack_bat_{i}.png"))

    for i in range(N):
        u = i / float(N - 1)
        decay = (1.0 - u) ** 1.2
        hurt = make_flash_variant(r_idle.rotate(13.0 * decay, resample=Image.BICUBIC, expand=True), (255, int(68 + 90 * u), 72), 0.62 * decay)
        save_png_fast(place_bottom_center(hurt, CANVAS_W, CANVAS_H, dx=-5.5 * decay, dy=-1.5 + 1.5 * u), os.path.join(runner_dir, f"hurt_{i}.png"))

    for i in range(N):
        u = i / float(N - 1)
        fall = math.sin(min(1.0, u / 0.75) * math.pi * 0.5)
        fr = place_bottom_center(r_idle.rotate(5.0 + 85.0 * fall, resample=Image.BICUBIC, expand=True), CANVAS_W, CANVAS_H, dx=-fall * 18.0, dy=fall * 8.0)
        if u >= 0.32:
            fr = Image.alpha_composite(fr, draw_death_stars(CANVAS_W, CANVAS_H, (u - 0.32) / 0.68))
        save_png_fast(fr, os.path.join(runner_dir, f"death_{i}.png"))

    # ------------------------------------------------------------------
    # 2. PUNK ZADZIMIACZ (Heavy Brawler — Tanky Melee + Bottle Throw + Hurt Pose)
    # ------------------------------------------------------------------
    def p2_idle_mask(crop, x0, y0):
        _erase_slate_rect(crop, 1088, 1242, 1134, 1288, x0, y0)

    def p2_proj_mask(crop, x0, y0):
        # Clear p2_melee trailing outer swoosh on the left (`x<=1364`) & thin throw arcs above/below hand
        _erase_slate_rect(crop, 1344, 1218, 1364, 1338, x0, y0)
        _erase_slate_rect(crop, 1455, 1212, 1522, 1236, x0, y0)
        _erase_slate_rect(crop, 1485, 1294, 1522, 1332, x0, y0)

    def p2_dmg_mask(crop, x0, y0):
        # Clear remaining tip of thrown green bottle (`x<=1602, y<=1290`) while keeping fingers (`y>=1292`) & boot (`y>=1350`)
        _erase_slate_rect(crop, 1578, 1204, 1604, 1290, x0, y0)

    p2_idle = _extract_slate_sprite(sheet, (966, 1204, 1134, 1388), mask_fn=p2_idle_mask)
    p2_melee = _extract_slate_sprite(sheet, (1138, 1204, 1344, 1388))
    p2_proj = _extract_slate_sprite(sheet, (1348, 1204, 1520, 1388), mask_fn=p2_proj_mask)
    p2_dmg = _extract_slate_sprite(sheet, (1582, 1204, 1745, 1388), mask_fn=p2_dmg_mask)

    # Stockier Heavy Brawler scale (~98px tall so he visibly towers as Heavy Brawler)
    s2 = 98.0 / float(p2_idle.height)
    sc2 = lambda im: im.resize((max(1, int(round(im.width * s2))), max(1, int(round(im.height * s2)))), Image.LANCZOS)
    b_idle, b_melee, b_proj, b_dmg = sc2(p2_idle), sc2(p2_melee), sc2(p2_proj), sc2(p2_dmg)

    brawler_dir = ensure_dir(os.path.join(TEKSTURY_DIR, "EnemyPunkBrawler"))
    for i in range(N):
        th = 2.0 * math.pi * i / float(N)
        sp = b_idle.rotate(1.3 * math.sin(th) + 0.45 * math.cos(th), resample=Image.BICUBIC, expand=True)
        save_png_fast(
            place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=0.8 * math.cos(th), dy=-1.0 + 1.0 * math.sin(th)),
            os.path.join(brawler_dir, f"idle_{i}.png"),
        )

    b_walk = make_run_cycle_sprites(b_idle, b_idle, target_h=b_idle.height, count=N, allow_leg_flip=False)
    for i, (sp, dy) in enumerate(b_walk):
        th = 2.0 * math.pi * i / float(N)
        save_png_fast(
            place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=0.8 + 0.5 * math.cos(th), dy=dy),
            os.path.join(brawler_dir, f"walk_{i}.png"),
        )

    for i in range(N):
        u = i / float(N - 1)
        if u < 0.22:
            k = u / 0.22
            src, ang, dx_f, dy_f, fx_p = b_idle, 10.0 * math.sin(k * math.pi * 0.5), -6.5 * math.sin(k * math.pi * 0.5), -k, None
        elif u < 0.72:
            k = (u - 0.22) / 0.50
            bell = math.sin(k * math.pi * 0.85)
            src, ang, dx_f, dy_f, fx_p = b_melee, 2.0 - 11.0 * bell, 4.0 + 12.0 * bell, -(1.2 + 2.2 * bell), (u - 0.22) / 0.54
        else:
            k = (u - 0.72) / 0.28
            src = b_melee if k < 0.35 else b_idle
            ang, dx_f, dy_f, fx_p = -6.0 * (1.0 - k) - 0.4, 7.0 * (1.0 - k) + 0.4, -1.0 * (1.0 - k), None
        fr = place_bottom_center(src.rotate(ang, resample=Image.BICUBIC, expand=True), CANVAS_W, CANVAS_H, dx=dx_f, dy=dy_f)
        if fx_p is not None:
            # Subtle white impact flash around heavy studded glove matching b_melee native arc
            ov = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
            od = ImageDraw.Draw(ov)
            r_imp = int(round(6 + 12 * math.sin(fx_p * math.pi)))
            ix, iy = CANVAS_W // 2 + 46, CANVAS_H - 64
            al = max(30, min(200, int(round(190 * math.sin(fx_p * math.pi)))))
            od.arc([ix - r_imp, iy - r_imp, ix + r_imp, iy + r_imp], start=-55, end=55, fill=(255, 240, 210, al), width=3)
            fr = Image.alpha_composite(fr, ov)
        save_png_fast(fr, os.path.join(brawler_dir, f"attack_melee_{i}.png"))

    for i in range(N):
        u = i / float(N - 1)
        if u < 0.24:
            k = u / 0.24
            src, ang, dx_f, dy_f = b_idle, 11.0 * math.sin(k * math.pi * 0.5), -6.0 * math.sin(k * math.pi * 0.5), -k
        elif u < 0.74:
            k = (u - 0.24) / 0.50
            bell = math.sin(k * math.pi * 0.85)
            src, ang, dx_f, dy_f = b_proj, 2.5 - 9.0 * bell, 4.0 + 10.0 * bell, -(1.0 + 1.8 * bell)
        else:
            k = (u - 0.74) / 0.26
            src = b_proj if k < 0.35 else b_idle
            ang, dx_f, dy_f = -4.5 * (1.0 - k) - 0.4, 6.0 * (1.0 - k) + 0.4, -1.0 * (1.0 - k)
        save_png_fast(
            place_bottom_center(src.rotate(ang, resample=Image.BICUBIC, expand=True), CANVAS_W, CANVAS_H, dx=dx_f, dy=dy_f),
            os.path.join(brawler_dir, f"attack_throw_{i}.png"),
        )

    for i in range(N):
        u = i / float(N - 1)
        decay = (1.0 - u) ** 1.2
        hurt = make_flash_variant(b_dmg.rotate(4.0 * decay + 0.5 * math.sin(u * math.pi), resample=Image.BICUBIC, expand=True), (255, int(74 + 90 * u), 74), 0.52 * decay)
        save_png_fast(place_bottom_center(hurt, CANVAS_W, CANVAS_H, dx=-5.5 * decay, dy=-1.5 + 1.5 * u), os.path.join(brawler_dir, f"hurt_{i}.png"))

    for i in range(N):
        u = i / float(N - 1)
        fall = math.sin(min(1.0, u / 0.75) * math.pi * 0.5)
        fr = place_bottom_center(b_dmg.rotate(4.0 + 82.0 * fall, resample=Image.BICUBIC, expand=True), CANVAS_W, CANVAS_H, dx=-fall * 20.0, dy=fall * 8.0)
        if u >= 0.32:
            fr = Image.alpha_composite(fr, draw_death_stars(CANVAS_W, CANVAS_H, (u - 0.32) / 0.68))
        save_png_fast(fr, os.path.join(brawler_dir, f"death_{i}.png"))

    # ------------------------------------------------------------------
    # 3. PUNK MIOTACZ (Molotov Thrower + Flaming Molotov & Pixel Explosion)
    # ------------------------------------------------------------------
    def p3_throw_mask(crop, x0, y0):
        # Remove the flying Molotov flame tail above Punk 3's throwing arm
        _erase_slate_rect(crop, 2222, 1200, 2295, 1254, x0, y0)

    def p3_mol_mask(crop, x0, y0):
        # Remove Punk 3's bent throwing cuff/arm (`x<=2290, y>=1246`) beneath the flying Molotov flame
        _erase_slate_rect(crop, 2230, 1246, 2292, 1280, x0, y0)

    p3_idle = _extract_slate_sprite(sheet, (1936, 1212, 2094, 1388))
    p3_throw = _extract_slate_sprite(sheet, (2102, 1206, 2290, 1388), mask_fn=p3_throw_mask)
    p3_molotov = _extract_slate_sprite(sheet, (2232, 1192, 2360, 1266), mask_fn=p3_mol_mask, remove_pockets=False)
    p3_boom = _extract_slate_sprite(sheet, (2352, 1236, 2560, 1386), remove_pockets=False)

    s3 = 90.0 / float(p3_idle.height)
    sc3 = lambda im: im.resize((max(1, int(round(im.width * s3))), max(1, int(round(im.height * s3)))), Image.LANCZOS)
    m_idle, m_throw = sc3(p3_idle), sc3(p3_throw)

    molotov_dir = ensure_dir(os.path.join(TEKSTURY_DIR, "EnemyPunkMolotov"))
    # Save flaming Molotov bottle projectile & 8-frame pulsing Explosion cloud
    p3_molotov.resize((42, 42), Image.LANCZOS).save(os.path.join(molotov_dir, "molotov_proj.png"))
    for k in range(8):
        u = k / 7.0
        sc_f = 0.55 + 0.58 * math.sin(u * math.pi * 0.78)
        ew = max(16, int(round(124 * sc_f)))
        eh = max(16, int(round(104 * sc_f)))
        ex_sp = p3_boom.resize((ew, eh), Image.LANCZOS)
        if u > 0.65:
            # Softly fade tail end of explosion
            fade = max(0.25, 1.0 - (u - 0.65) / 0.35 * 0.72)
            ap = ex_sp.getchannel("A").point(lambda a: int(a * fade))
            ex_sp.putalpha(ap)
        save_png_fast(place_bottom_center(ex_sp, 144, 128, dy=-(u * 4.0)), os.path.join(molotov_dir, f"explosion_{k}.png"))

    for i in range(N):
        th = 2.0 * math.pi * i / float(N)
        sp = m_idle.rotate(1.3 * math.sin(th) + 0.5 * math.cos(th), resample=Image.BICUBIC, expand=True)
        fr = place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=0.75 * math.cos(th), dy=-1.0 + 1.0 * math.sin(th))
        fr = Image.alpha_composite(fr, _draw_molotov_flame_fx(CANVAS_W, CANVAS_H, sp.height, i, total=N))
        save_png_fast(fr, os.path.join(molotov_dir, f"idle_{i}.png"))

    m_walk = make_run_cycle_sprites(m_idle, m_idle, target_h=m_idle.height, count=N, allow_leg_flip=False)
    for i, (sp, dy) in enumerate(m_walk):
        th = 2.0 * math.pi * i / float(N)
        fr = place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=0.8 + 0.45 * math.sin(th), dy=dy)
        fr = Image.alpha_composite(fr, _draw_molotov_flame_fx(CANVAS_W, CANVAS_H, sp.height, i, total=N))
        save_png_fast(fr, os.path.join(molotov_dir, f"walk_{i}.png"))

    for i in range(N):
        u = i / float(N - 1)
        if u < 0.22:
            k = u / 0.22
            src, ang, dx_f, dy_f = m_idle, 11.5 * math.sin(k * math.pi * 0.5), -6.5 * math.sin(k * math.pi * 0.5), -k
        elif u < 0.74:
            k = (u - 0.22) / 0.52
            bell = math.sin(k * math.pi * 0.85)
            src, ang, dx_f, dy_f = m_throw, 3.0 - 9.5 * bell, 4.0 + 11.0 * bell, -(1.2 + 2.0 * bell)
        else:
            k = (u - 0.74) / 0.26
            src = m_throw if k < 0.35 else m_idle
            ang, dx_f, dy_f = -4.5 * (1.0 - k) - 0.4, 6.0 * (1.0 - k) + 0.4, -1.0 * (1.0 - k)
        fr = place_bottom_center(src.rotate(ang, resample=Image.BICUBIC, expand=True), CANVAS_W, CANVAS_H, dx=dx_f, dy=dy_f)
        save_png_fast(fr, os.path.join(molotov_dir, f"attack_throw_{i}.png"))

    for i in range(N):
        u = i / float(N - 1)
        if u < 0.22:
            k = u / 0.22
            src, ang, dx_f, fx_p = m_idle, 9.0 * math.sin(k * math.pi * 0.5), -5.0 * math.sin(k * math.pi * 0.5), None
        elif u < 0.70:
            k = (u - 0.22) / 0.48
            bell = math.sin(k * math.pi * 0.85)
            src, ang, dx_f, fx_p = m_throw, -12.0 * bell, 9.0 * bell, (u - 0.22) / 0.50
        else:
            k = (u - 0.70) / 0.30
            src, ang, dx_f, fx_p = m_idle, -4.0 * (1.0 - k) - 0.3, 4.0 * (1.0 - k) + 0.3, None
        fr = place_bottom_center(src.rotate(ang, resample=Image.BICUBIC, expand=True), CANVAS_W, CANVAS_H, dx=dx_f, dy=0.0)
        if fx_p is not None:
            fr = Image.alpha_composite(fr, draw_melee_slash_overlay(CANVAS_W, CANVAS_H, (255, 224, 128), (255, 112, 36), fx_p))
        save_png_fast(fr, os.path.join(molotov_dir, f"attack_melee_{i}.png"))

    for i in range(N):
        u = i / float(N - 1)
        decay = (1.0 - u) ** 1.2
        hurt = make_flash_variant(m_idle.rotate(13.0 * decay, resample=Image.BICUBIC, expand=True), (255, int(68 + 90 * u), 72), 0.62 * decay)
        save_png_fast(place_bottom_center(hurt, CANVAS_W, CANVAS_H, dx=-5.5 * decay, dy=-1.5 + 1.5 * u), os.path.join(molotov_dir, f"hurt_{i}.png"))

    for i in range(N):
        u = i / float(N - 1)
        fall = math.sin(min(1.0, u / 0.75) * math.pi * 0.5)
        fr = place_bottom_center(m_idle.rotate(5.0 + 85.0 * fall, resample=Image.BICUBIC, expand=True), CANVAS_W, CANVAS_H, dx=-fall * 18.0, dy=fall * 8.0)
        if u >= 0.32:
            fr = Image.alpha_composite(fr, draw_death_stars(CANVAS_W, CANVAS_H, (u - 0.32) / 0.68))
        save_png_fast(fr, os.path.join(molotov_dir, f"death_{i}.png"))

    print("Generated 24-fps unique 16-bit chibi sprites for all 3 Punks + Molotov & Explosion!")


def generate_club_background_and_tiles():
    """Blur Klub_Background.tiff into a seamless panorama and create rock-punk club platform tiles."""
    bg_raw = Image.open(os.path.join(BG_DIR, "Klub_Background.tiff")).convert("RGBA")
    target_h = 720
    target_w = int(round(bg_raw.width * (target_h / bg_raw.height)))
    bg_scaled = bg_raw.resize((target_w, target_h), Image.LANCZOS)
    bg_mirror = bg_scaled.transpose(Image.FLIP_LEFT_RIGHT)
    # Restore un-flipped 'ZSZOPY' stage banner lettering onto mirrored half with soft feathered blend
    bx0, by0, bx1, by1 = 744, 192, 934, 276
    banner_patch = bg_scaled.crop((bx0, by0, bx1, by1))
    mask = Image.new("L", banner_patch.size, 0)
    md = ImageDraw.Draw(mask)
    md.rectangle([8, 8, banner_patch.width - 9, banner_patch.height - 9], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(radius=6.0))
    bg_mirror.paste(banner_patch, (target_w - bx1, by0), mask)

    bg_pano = Image.new("RGBA", (target_w * 2, target_h))
    bg_pano.paste(bg_scaled, (0, 0))
    bg_pano.paste(bg_mirror, (target_w, 0))
    bg_blurred = bg_pano.filter(ImageFilter.GaussianBlur(radius=5.5))
    bg_blurred = ImageEnhance.Brightness(bg_blurred).enhance(0.80)
    bg_blurred.save(os.path.join(BG_DIR, "Klub_Background_blurred.png"))

    ensure_dir(TILES_DIR)
    rng = random.Random(303)
    TILE = 48

    # 1. Club concrete stone tile floor top
    c_top = Image.new("RGBA", (TILE, TILE), (56, 58, 66, 255))
    d = ImageDraw.Draw(c_top)
    d.rectangle([0, 0, TILE, 8], fill=(82, 86, 98, 255))
    d.line([(0, 0), (TILE, 0)], fill=(116, 122, 138, 255), width=2)
    d.line([(0, 8), (TILE, 8)], fill=(34, 36, 44, 255), width=2)
    for px_x in (0, 24):
        d.line([(px_x, 9), (px_x, TILE)], fill=(38, 40, 48, 255), width=2)
    for _ in range(36):
        rx, ry = rng.randint(2, TILE - 6), rng.randint(10, TILE - 5)
        col = rng.choice([(44, 46, 54, 255), (72, 75, 84, 255), (66, 44, 48, 255)])
        d.rectangle([rx, ry, rx + 3, ry + 2], fill=col)
    c_top.save(os.path.join(TILES_DIR, "club_floor_top.png"))

    # 2. Club brick/basement fill
    c_fill = Image.new("RGBA", (TILE, TILE), (42, 34, 38, 255))
    d = ImageDraw.Draw(c_fill)
    for row in range(0, TILE, 12):
        d.line([(0, row), (TILE, row)], fill=(26, 20, 24, 255), width=2)
        off = 12 if (row // 12) % 2 else 0
        for col_x in range(off, TILE, 24):
            d.line([(col_x, row), (col_x, row + 12)], fill=(26, 20, 24, 255), width=2)
    c_fill.save(os.path.join(TILES_DIR, "club_floor_fill.png"))

    # 3. Concert steel lighting truss platform (one-way)
    truss = Image.new("RGBA", (TILE, 24), (0, 0, 0, 0))
    d = ImageDraw.Draw(truss)
    d.rectangle([0, 0, TILE - 1, 23], fill=(44, 48, 58, 255), outline=(20, 22, 28, 255), width=2)
    d.rectangle([2, 2, TILE - 3, 5], fill=(148, 158, 174, 255))
    d.rectangle([2, 18, TILE - 3, 21], fill=(116, 124, 140, 255))
    d.line([(4, 6), (22, 17), (44, 6)], fill=(124, 134, 150, 255), width=3)
    d.rectangle([20, 1, 28, 5], fill=(228, 48, 56, 255))
    truss.save(os.path.join(TILES_DIR, "club_truss.png"))

    # 4. Stage wood & gold-piped amp deck platform (one-way)
    amp_p = Image.new("RGBA", (TILE, 24), (0, 0, 0, 0))
    d = ImageDraw.Draw(amp_p)
    d.rectangle([0, 0, TILE - 1, 23], fill=(92, 62, 42, 255), outline=(28, 18, 14, 255), width=2)
    d.line([(2, 3), (TILE - 3, 3)], fill=(142, 98, 66, 255), width=2)
    d.rectangle([2, 17, TILE - 3, 21], fill=(218, 174, 58, 255))
    for rx in (12, 36):
        d.line([(rx, 2), (rx, 16)], fill=(48, 32, 22, 255), width=2)
    amp_p.save(os.path.join(TILES_DIR, "club_amp_platform.png"))

    # 5. Marshall/Flight-case speaker amp crate (solid obstacle)
    crate = Image.new("RGBA", (TILE, TILE), (30, 32, 38, 255))
    d = ImageDraw.Draw(crate)
    d.rectangle([0, 0, TILE - 1, TILE - 1], outline=(168, 174, 186, 255), width=2)
    d.rectangle([5, 5, TILE - 6, TILE - 6], fill=(42, 44, 52, 255), outline=(218, 174, 58, 255), width=2)
    d.ellipse([11, 11, TILE - 12, TILE - 12], fill=(24, 26, 30, 255), outline=(74, 78, 90, 255), width=2)
    d.ellipse([19, 19, TILE - 20, TILE - 20], fill=(82, 86, 98, 255))
    crate.save(os.path.join(TILES_DIR, "club_amp_crate.png"))

    # 6. Final Stage hardwood arena floor
    st = Image.new("RGBA", (TILE, TILE), (78, 52, 38, 255))
    d = ImageDraw.Draw(st)
    d.rectangle([0, 0, TILE, 7], fill=(122, 82, 56, 255))
    d.line([(0, 7), (TILE, 7)], fill=(228, 48, 56, 255), width=2)
    for ry in (18, 32):
        d.line([(0, ry), (TILE, ry)], fill=(44, 28, 20, 255), width=2)
    for px_x in (14, 34):
        d.line([(px_x, 8), (px_x, TILE)], fill=(54, 34, 24, 255), width=1)
    st.save(os.path.join(TILES_DIR, "club_stage_floor.png"))
    print("Generated blurred Klub_Background_blurred.png & 6 club tiles")


def main():
    generate_kamil_destiny()
    generate_kamil_audio()
    generate_punks()
    generate_club_background_and_tiles()


if __name__ == "__main__":
    main()
