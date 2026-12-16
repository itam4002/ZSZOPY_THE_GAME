"""Chapter 2 & new heroes asset generator for ZSZOPY THE GAME (High-Fluidity Consistent Edition).

Generates cohesive, fluid multi-frame sprites:
- Mati (+ Hippie Rysiek Riedel mode, clean poses, 12/12/6/6/8/8/3/6 frames)
- Wiciu (seamless 16-bit chibi body + authentic head + belt Minionek + dual drumsticks, + Batman)
- Mewa (12-frame wingbeat) & Menel (crafted directly from Stara Baba's 16-bit chibi pixel style)
- Boss Masuj (direction-safe 12-frame stride without broken knees, lightly burning Prometeusz,
  9 smooth states, and shabby patched cheap blue camping tent)
"""

from collections import deque
import math
import os
import random

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

from generate_assets import (
    AUDIO_DIR,
    BG_DIR,
    TEKSTURY_DIR,
    TEMPLATKI_DIR,
    TILES_DIR,
    _build_player_anim_frames,
    clean_alpha_noise,
    draw_death_stars,
    draw_melee_slash_overlay,
    draw_sonic_overlay,
    ensure_dir,
    flood_remove_background,
    is_white_bg,
    make_crouch_sprite,
    make_flash_variant,
    make_run_cycle_sprites,
    place_bottom_center,
    remove_interior_white_pockets,
    save_png_fast,
    scale_to_height,
    write_wav,
)


def _slice_sheet_boxes(sheet, boxes, min_y_ratio=0.35, max_comp=3500, mask_fn=None, min_comp=40):
    extracted = []
    for idx, (x0, x1) in enumerate(boxes):
        crop = sheet.crop((x0, 70, x1, sheet.height - 50)).copy()
        if mask_fn is not None:
            mask_fn(idx, crop, x0)
        sp = flood_remove_background(crop, is_white_bg, defringe=True)
        sp = remove_interior_white_pockets(sp, min_y_ratio=min_y_ratio, max_component=max_comp)
        sp = clean_alpha_noise(sp, threshold=25, min_component_pixels=min_comp)
        extracted.append(sp)
    return extracted


def _erase_rect(crop, x0_abs, y0_abs, x1_abs, y1_abs, crop_x0, crop_y0=70):
    px = crop.load()
    cw, ch = crop.size
    lx0 = max(0, x0_abs - crop_x0)
    lx1 = min(cw, x1_abs - crop_x0)
    ly0 = max(0, y0_abs - crop_y0)
    ly1 = min(ch, y1_abs - crop_y0)
    for y in range(ly0, ly1):
        for x in range(lx0, lx1):
            px[x, y] = (255, 255, 255, 255)


def _add_pixel_outline(im, outline_col=(24, 22, 28, 255), thickness=2):
    out = im.copy()
    w, h = out.size
    src, dst = im.load(), out.load()
    for y in range(h):
        for x in range(w):
            if src[x, y][3] == 0:
                found = False
                for dy in range(-thickness, thickness + 1):
                    for dx in range(-thickness, thickness + 1):
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < w and 0 <= ny < h and src[nx, ny][3] > 140:
                            found = True
                            break
                    if found:
                        break
                if found:
                    dst[x, y] = outline_col
    return out


def generate_mati():
    """Generate Mati (stocky rhythm guitarist without baked LP artifacts + Hippie Rysiek Riedel mode)."""
    out_dir = ensure_dir(os.path.join(TEKSTURY_DIR, "Mati"))

    port = Image.open(os.path.join(TEMPLATKI_DIR, "Templatka_Mati_portrait.png")).convert("RGBA")
    port.crop((50, 70, 974, 970)).resize((320, 290), Image.LANCZOS).save(os.path.join(out_dir, "portrait.png"))

    # Clean Dżem LP from Templatka_Mati.tiff
    raw_mati = Image.open(os.path.join(TEMPLATKI_DIR, "Templatka_Mati.tiff")).convert("RGBA")
    lp_crop = raw_mati.crop((1425, 825, 1890, 1170))
    px = lp_crop.load()
    for y in range(lp_crop.height):
        for x in range(lp_crop.width):
            if px[x, y][3] < 165:
                px[x, y] = (0, 0, 0, 0)
    w, h = lp_crop.size
    vis = [[False] * w for _ in range(h)]
    comps = []
    for sy in range(h):
        for sx in range(w):
            if not vis[sy][sx] and px[sx, sy][3] > 0:
                q = deque([(sx, sy)])
                vis[sy][sx] = True
                c = []
                while q:
                    cx, cy = q.popleft()
                    c.append((cx, cy))
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nx, ny = cx + dx, cy + dy
                        if 0 <= nx < w and 0 <= ny < h and not vis[ny][nx] and px[nx, ny][3] > 0:
                            vis[ny][nx] = True
                            q.append((nx, ny))
                comps.append(c)
    keep = set(max(comps, key=len))
    for y in range(h):
        for x in range(w):
            if (x, y) not in keep:
                px[x, y] = (0, 0, 0, 0)
    lp_crop.crop(lp_crop.getbbox()).resize((36, 36), Image.LANCZOS).save(os.path.join(out_dir, "dzem_lp.png"))

    chibi_sheet = Image.open(os.path.join(TEMPLATKI_DIR, "Templatka_Mati_chibi.png")).convert("RGBA")

    def mati_mask(idx, crop, x0):
        if idx == 3:
            _erase_rect(crop, 1196, 300, 1340, 560, x0)
            _erase_rect(crop, 1178, 430, 1210, 520, x0)

    idle_r, run_r, jump_r, atk_r = _slice_sheet_boxes(
        chibi_sheet, [(85, 355), (360, 668), (668, 975), (995, 1315)], min_y_ratio=0.35, mask_fn=mati_mask, min_comp=90
    )

    _build_player_anim_frames(
        name="Mati",
        out_dir=out_dir,
        idle_raw=idle_r,
        run_raw=run_r,
        jump_raw=jump_r,
        attack_raw=atk_r,
        target_h=95,
        melee_colors=((255, 232, 165), (236, 138, 42)),
        sonic_colors=((255, 220, 120), (235, 145, 45)),
        uniform_scale=True,
        use_idle_for_melee=False,
        width_mult=1.12,
    )

    # Hippie Rysiek Riedel mode (24 smooth frames per action, twin syringe alternating green/purple slashes)
    hippie_sheet = Image.open(os.path.join(TEMPLATKI_DIR, "Templatka_Mati_Hipis.png")).convert("RGBA")
    h_idle, h_run, h_jump, h_atk = _slice_sheet_boxes(
        hippie_sheet, [(60, 328), (365, 654), (654, 945), (995, 1310)], min_y_ratio=0.32, min_comp=120
    )
    _build_player_anim_frames(
        name="Mati (Hipis)",
        out_dir=out_dir,
        idle_raw=h_idle,
        run_raw=h_run,
        jump_raw=h_jump,
        attack_raw=h_atk,
        target_h=96,
        melee_colors=((175, 255, 175), (72, 224, 118)),
        sonic_colors=((195, 255, 170), (165, 85, 240)),
        uniform_scale=True,
        prefix="hippie_",
        width_mult=1.08,
        alt_melee_colors=((228, 185, 255), (170, 88, 242)),
    )


def generate_wiciu():
    """Generate clean 16-bit Chibi Wiciu (authentic pixel head + crisp shaded white T-shirt, belt Minionek,
    jeans, sneakers, drumsticks) + Batman mode (clean punches without Batarang on N)."""
    out_dir = ensure_dir(os.path.join(TEKSTURY_DIR, "Wiciu"))

    port = Image.open(os.path.join(TEMPLATKI_DIR, "Templatka_Wiciu_portrait.png")).convert("RGBA")
    port.crop((50, 70, 974, 970)).resize((320, 290), Image.LANCZOS).save(os.path.join(out_dir, "portrait.png"))

    raw_wiciu = Image.open(os.path.join(TEMPLATKI_DIR, "Templatka_Wiciu.tiff")).convert("RGBA")

    # Minionek projectile
    min_crop = raw_wiciu.crop((1380, 340, 1860, 780))
    mpx = min_crop.load()
    for y in range(min_crop.height):
        for x in range(min_crop.width):
            if mpx[x, y][3] < 130:
                mpx[x, y] = (0, 0, 0, 0)
    mw, mh = min_crop.size
    vis = [[False] * mw for _ in range(mh)]
    comps = []
    for sy in range(mh):
        for sx in range(mw):
            if not vis[sy][sx] and mpx[sx, sy][3] > 0:
                q = deque([(sx, sy)])
                vis[sy][sx] = True
                c = []
                while q:
                    cx, cy = q.popleft()
                    c.append((cx, cy))
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nx, ny = cx + dx, cy + dy
                        if 0 <= nx < mw and 0 <= ny < mh and not vis[ny][nx] and mpx[nx, ny][3] > 0:
                            vis[ny][nx] = True
                            q.append((nx, ny))
                comps.append(c)
    keep = set(max(comps, key=len))
    for y in range(mh):
        for x in range(mw):
            if (x, y) not in keep:
                mpx[x, y] = (0, 0, 0, 0)
    min_icon = min_crop.crop(min_crop.getbbox()).resize((36, 36), Image.LANCZOS)
    min_icon.save(os.path.join(out_dir, "minionek.png"))

    # --- Authentic 16-bit Chibi Wiciu Sprite Sheet (matching Bartek, Tomek, Karol, Mati — 24 frames per action!) ---
    w_sheet = Image.open(os.path.join(TEMPLATKI_DIR, "Templatka_Wiciu_chibi.png")).convert("RGBA")

    def wiciu_mask(idx, crop, x0):
        if idx == 3:
            _erase_rect(crop, 1236, 0, w_sheet.width, w_sheet.height, x0)

    # min_y_ratio=0.70 protects 100% of Wiciu's white T-shirt while cleaning white gap between legs
    w_idle, w_run, w_jump, w_atk = _slice_sheet_boxes(
        w_sheet,
        [(95, 335), (360, 652), (656, 942), (995, 1285)],
        min_y_ratio=0.70,
        max_comp=1200,
        mask_fn=wiciu_mask,
        min_comp=40,
    )
    _build_player_anim_frames(
        name="Wiciu",
        out_dir=out_dir,
        idle_raw=w_idle,
        run_raw=w_run,
        jump_raw=w_jump,
        attack_raw=w_atk,
        target_h=88,
        melee_colors=((255, 248, 200), (242, 198, 56)),
        sonic_colors=((255, 242, 118), (248, 194, 42)),
        uniform_scale=True,
    )

    # --- Batman Mode (24 smooth frames per action, clean fist punch on N & Batarang on M) ---
    bat_sheet = Image.open(os.path.join(TEMPLATKI_DIR, "Templatka_Wiciu_Batman.png")).convert("RGBA")

    def bat_mask_clean_punch(idx, crop, x0):
        if idx == 3:
            _erase_rect(crop, 1218, 250, 1340, 560, x0)
            _erase_rect(crop, 1192, 260, 1225, 360, x0)
            _erase_rect(crop, 1192, 412, 1225, 530, x0)

    b_idle, b_run, b_jump, b_punch = _slice_sheet_boxes(
        bat_sheet, [(45, 300), (310, 618), (618, 922), (922, 1310)], min_y_ratio=0.35, mask_fn=bat_mask_clean_punch
    )
    _, _, _, b_throw = _slice_sheet_boxes(
        bat_sheet, [(45, 300), (310, 618), (618, 922), (922, 1310)], min_y_ratio=0.35
    )

    _build_player_anim_frames(
        name="Wiciu (Batman)",
        out_dir=out_dir,
        idle_raw=b_idle,
        run_raw=b_run,
        jump_raw=b_jump,
        attack_raw=b_punch,
        target_h=90,
        melee_colors=((210, 228, 255), (76, 136, 240)),
        sonic_colors=((255, 224, 110), (96, 150, 230)),
        uniform_scale=True,
        prefix="batman_",
        attack_m_raw=b_throw,
    )


def _draw_pixel_grid(grid, palette, scale=2):
    h = len(grid)
    w = len(grid[0])
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch in palette:
                px[x, y] = palette[ch]
    return im.resize((w * scale, h * scale), Image.NEAREST)


def generate_mewa_and_menel():
    """Generate 12-frame wingbeat Mewa + Menel built seamlessly from Stara Baba's 16-bit chibi pixel style."""
    mewa_dir = ensure_dir(os.path.join(TEKSTURY_DIR, "EnemyMewa"))
    pal_mewa = {
        "O": (20, 24, 34, 255), "W": (244, 246, 250, 255), "S": (196, 206, 220, 255),
        "G": (122, 134, 152, 255), "D": (74, 84, 100, 255), "Y": (248, 194, 48, 255),
        "A": (218, 128, 32, 255), "R": (220, 50, 50, 255),
    }
    mewa_fly_up = [
        "........OOOOO...........", ".......OWWWWWOO.........", "......OWWWSSGGGO........",
        ".....OWWWSSGGGGGO.......", "......OWWWSGGGGO........", ".......OWWWSSGO..OOOO...",
        "....OOOOOWWWWO..OWWWWO..", "..OOWWWWWWWWWWOOOWORWOO.", ".OWWWWWWWWWWWWWWWYYYYYO.",
        "OOGGGGGWWWWWWWWWWAAYYO..", ".OODDDDWWWWWWWWWWOOOO...", "....OOOWWWSSWWWWO.......",
        "......OOWSSSSWOO........", ".......O.O..O.O.........", "........A....A..........",
    ]
    mewa_fly_mid = [
        "........................", "........................", "................OOOO....",
        "....OOOOO......OWWWWO...", "..OOWWWWWOOOOOOOWORWOO..", ".OWWWWWWWWWWWWWWWYYYYYO.",
        "OOGGGWWWWWWWWWWWWAAYYO..", ".OODDWWSSGGGGGWWWOOOO...", "....OOWWWSSGGGWWWO......",
        ".....OWWWSSGGGGGO.......", "......OOWWSSGGGO........", ".......OOOWWSSGO........",
        ".........O.O..O.O.......", "..........A....A........",
    ]
    mewa_fly_down = [
        "........................", "........................", "................OOOO....",
        "....OOOOOOOO...OWWWWO...", "..OOWWWWWWWWOOOOWORWOO..", ".OWWWWWWWWWWWWWWWYYYYYO.",
        "OOGGGWWWWWWWWWWWWAAYYO..", ".OODDDWWWWWWWWWWWOOOO...", ".....OOWSSWWWWOO........",
        "......OWWSSGGGO.........", ".....OWWSSGGGGGO........", "....OWWSSGGGGGGGO.......",
        "....OOWWSSGGGGOO........", ".....O.O....O.O.........", "......A......A..........",
    ]
    mewa_poop = [
        "........................", "........OOOOO...........", ".......OWWWWWOO.........",
        "......OWWSSGGGGO........", "....OOOOWWWSSGO..OOOO...", "..OOWWWWWWWWWWOOOWORWOO.",
        ".OWWWWWWWWWWWWWWWYYYYOO.", "OOGGGWWWWWWWWWWWWOOOO...", ".OODDWWWWWWWWWWWWYYYYO..",
        "....OOWWSSSSSSWOO.OOO...", ".....O.O....O.O.........", "......A......A..........",
    ]

    CANVAS_M_W, CANVAS_M_H = 88, 76
    up_sp = _draw_pixel_grid(mewa_fly_up, pal_mewa, 2)
    mid_sp = _draw_pixel_grid(mewa_fly_mid, pal_mewa, 2)
    dn_sp = _draw_pixel_grid(mewa_fly_down, pal_mewa, 2)
    N = 24
    for i in range(N):
        th = 2.0 * math.pi * i / float(N)
        s = math.sin(th)
        c = math.cos(th)
        src = up_sp if s > 0.33 else (dn_sp if s < -0.33 else mid_sp)
        dy_f = -7.0 - s * 5.0
        dx_f = 1.15 * c
        ang = s * 4.8 + c * 0.9
        save_png_fast(
            place_bottom_center(src.rotate(ang, resample=Image.BICUBIC, expand=True), CANVAS_M_W, CANVAS_M_H, dx=dx_f, dy=dy_f),
            os.path.join(mewa_dir, f"fly_{i}.png"),
        )
    poop_sp = _draw_pixel_grid(mewa_poop, pal_mewa, 2)
    for i in range(N):
        u = i / float(N - 1)
        bell = math.sin(u * math.pi)
        ang = 5.0 * (1.0 - min(1.0, u * 2.2)) - 6.0 * bell - 0.5 * u
        dy_f = -7.0 + 5.0 * bell + 0.4 * u
        dx_f = 0.6 * u
        save_png_fast(
            place_bottom_center(poop_sp.rotate(ang, resample=Image.BICUBIC, expand=True), CANVAS_M_W, CANVAS_M_H, dx=dx_f, dy=dy_f),
            os.path.join(mewa_dir, f"poop_{i}.png"),
        )
    for i in range(N):
        u = i / float(N - 1)
        decay = (1.0 - u) ** 1.25
        hm = make_flash_variant(mid_sp.rotate(15.0 * decay, resample=Image.BICUBIC, expand=True), (255, int(65 + 95 * u), 70), 0.60 * decay)
        save_png_fast(place_bottom_center(hm, CANVAS_M_W, CANVAS_M_H, dy=-4), os.path.join(mewa_dir, f"hurt_{i}.png"))
    for i in range(N):
        u = i / float(N - 1)
        ang = 18.0 + 142.0 * math.sin(u * math.pi * 0.5)
        dm = dn_sp.rotate(ang, resample=Image.BICUBIC, expand=True)
        save_png_fast(place_bottom_center(dm, CANVAS_M_W, CANVAS_M_H, dy=int(round(u * 12))), os.path.join(mewa_dir, f"death_{i}.png"))

    # --- Menel: photo-matched 16-bit chibi (messy blonde/grey hair & bushy beard, red Liverpool-style jersey, black track pants w/ white stripes, green bottle) ---
    menel_dir = ensure_dir(os.path.join(TEKSTURY_DIR, "EnemyMenel"))
    eb = Image.open(os.path.join(TEMPLATKI_DIR, "Templatka_Enemy_chibi.png")).convert("RGBA")
    e_boxes = [(55, 305), (320, 646), (646, 977), (977, 1315)]

    # Trouser & sneaker anchor specs (waist -> ankle + shoe forward dir) per pose
    pant_specs = {
        0: [((84, 214), (78, 308), 18, 12, False, 1), ((124, 214), (132, 308), 18, 12, True, 1)],
        1: [((104, 212), (46, 286), 17, 11, True, -1), ((148, 212), (170, 298), 17, 11, True, 1)],
        2: [((100, 212), (56, 308), 17, 11, True, 1), ((144, 212), (156, 308), 17, 11, True, 1)],
        3: [((108, 212), (86, 298), 17, 11, True, 1), ((150, 212), (160, 296), 17, 11, True, 1)],
    }

    poses = []
    for idx, (x0, x1) in enumerate(e_boxes):
        sp = flood_remove_background(eb.crop((x0, 120, x1, eb.height - 80)), is_white_bg, defringe=True)
        sp = remove_interior_white_pockets(sp, min_y_ratio=0.45, max_component=3500)
        w, h = sp.size
        px = sp.load()

        # Trim Baba's floating FX arcs & wooden cane cleanly while keeping fists intact
        if idx == 0:
            for y in range(184, h):
                for x in range(162, w):
                    if y > 202 or x > 184:
                        px[x, y] = (0, 0, 0, 0)
        elif idx == 1:
            for y in range(85, 278):
                for x in range(202, w):
                    if not (212 <= x <= 248 and 130 <= y <= 168):
                        px[x, y] = (0, 0, 0, 0)
        elif idx == 2:
            for y in range(0, 192):
                for x in range(212, w):
                    if not (200 <= x <= 235 and 140 <= y <= 182):
                        px[x, y] = (0, 0, 0, 0)
            for y in range(132, 240):
                for x in range(220, w):
                    if not (198 <= x <= 235 and 140 <= y <= 182):
                        px[x, y] = (0, 0, 0, 0)
        elif idx == 3:
            for y in range(30, 178):
                for x in range(250, w):
                    px[x, y] = (0, 0, 0, 0)
            for y in range(175, h):
                for x in range(186, w):
                    if not (184 <= x <= 216 and 168 <= y <= 200):
                        px[x, y] = (0, 0, 0, 0)

        face_zones = {0: (68, 52, 152, 132), 1: (132, 52, 214, 132), 2: (106, 52, 186, 132), 3: (110, 52, 190, 132)}
        fx0, fy0, fx1, fy1 = face_zones[idx]
        face_cx = (fx0 + fx1) // 2 + 2

        for y in range(h):
            for x in range(w):
                r, g, b, a = px[x, y]
                if a < 40:
                    continue

                # Smooth rounded skull oval (eliminates tall boxy cylinder & trailing headscarf flaps)
                if y < 126:
                    ov = ((x - face_cx) / 44.0) ** 2 + ((y - 72.0) / 55.0) ** 2
                    if ov > 1.0:
                        px[x, y] = (0, 0, 0, 0)
                        continue
                # Trim trailing back apron overhang behind torso (poses 1, 2, 3) & skirt below shirt hem y=220
                if idx in (1, 2, 3) and y >= 178 and x < face_cx - 64:
                    px[x, y] = (0, 0, 0, 0)
                    continue
                if y >= 220:
                    if not (idx == 0 and x < 44 and y < 224):
                        px[x, y] = (0, 0, 0, 0)
                        continue

                if max(r, g, b) < 38:
                    continue
                lum = 0.299 * r + 0.587 * g + 0.114 * b

                # Keep weathered eyes/forehead/cheek skin + rosy alcoholic nose
                if fx0 <= x <= fx1 and fy0 <= y <= fy1:
                    nx_c = face_cx + 8
                    if abs(x - nx_c) <= 10 and 86 <= y <= 104:
                        px[x, y] = (min(255, int(r * 1.16)), int(g * 0.58), int(b * 0.54), a)
                    continue

                # Messy dirty-blonde & grey hair around crown/temples
                if y < 74:
                    t = max(0.0, min(1.0, (lum - 45.0) / 165.0))
                    px[x, y] = (int(134 + t * 92), int(120 + t * 84), int(98 + t * 72), a)
                elif y < 126:
                    if x < fx0 + 6 or x > fx1 - 6:
                        t = max(0.0, min(1.0, (lum - 45.0) / 165.0))
                        px[x, y] = (int(124 + t * 86), int(108 + t * 78), int(86 + t * 66), a)
                elif y < 222:
                    # Short-sleeved red Liverpool football jersey + tanned bare forearms below sleeves
                    is_arm_distal = (
                        (idx == 0 and ((x < 40 and y > 172) or (x > 146 and y > 164)))
                        or (idx == 1 and ((x < 90 and y > 152) or (x > 196 and y > 136)))
                        or (idx == 2 and ((x < 64 and 155 <= y <= 188) or (x > 178 and y > 142)))
                        or (idx == 3 and ((x < 56 and y > 164) or (x > 170 and y > 156)))
                    )
                    if is_arm_distal:
                        t = max(0.0, min(1.0, (lum - 50.0) / 165.0))
                        px[x, y] = (int(164 + t * 68), int(112 + t * 56), int(84 + t * 48), a)
                    else:
                        t = max(0.0, min(1.0, (lum - 35.0) / 170.0))
                        px[x, y] = (int(148 + t * 92), int(16 + t * 44), int(30 + t * 44), a)
                else:
                    # Shoes at y >= 296 -> worn black trainers with grey soles
                    if lum > 110 and y > 306:
                        px[x, y] = (176, 178, 186, a)
                    else:
                        t = max(0.0, min(1.0, (lum - 30.0) / 130.0))
                        px[x, y] = (int(34 + t * 44), int(36 + t * 46), int(44 + t * 52), a)

        # Draw sculpted slim black sweatpants legs + seamless shaded sneakers at ankles
        pants_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        pd = ImageDraw.Draw(pants_layer)
        for p_top, p_bot, w_top, w_bot, stripe_side, toe_dir in pant_specs[idx]:
            tx, ty = p_top
            bx_l, by_l = p_bot
            mx_c = (tx + bx_l) // 2 + (4 if idx != 0 else 0)
            my_c = (ty + by_l) // 2
            w_mid = (w_top + w_bot) // 2 + 1
            poly = [
                (tx - w_top, ty),
                (tx + w_top, ty),
                (mx_c + w_mid, my_c),
                (bx_l + w_bot, by_l),
                (bx_l - w_bot, by_l),
                (mx_c - w_mid, my_c),
            ]
            pd.polygon(poly, fill=(32, 35, 44, 255), outline=(22, 18, 22, 255))
            poly_hi = [
                (tx - w_top // 3, ty + 2),
                (tx + w_top // 2, ty + 2),
                (mx_c + w_mid // 2, my_c),
                (bx_l + w_bot // 2, by_l - 2),
                (bx_l - w_bot // 4, by_l - 2),
            ]
            pd.polygon(poly_hi, fill=(52, 56, 68, 255))
            if stripe_side:
                sx0, sy0 = tx + w_top - 4, ty + 10
                sx_m, sy_m = mx_c + w_mid - 4, my_c
                sx1, sy1 = bx_l + w_bot - 4, by_l - 4
                pd.line([(sx0, sy0), (sx_m, sy_m), (sx1, sy1)], fill=(224, 228, 236, 255), width=3)
                lx = int(sx0 + (sx_m - sx0) * 0.45)
                ly = int(sy0 + (sy_m - sy0) * 0.45)
                pd.rectangle([lx - 8, ly - 2, lx - 2, ly + 4], fill=(232, 236, 242, 255))
                pd.rectangle([lx - 8, ly + 8, lx - 3, ly + 12], fill=(232, 236, 242, 255))
            # Seamless sneaker overlapping trouser cuff at (bx_l, by_l)
            sx_a = bx_l - w_bot - 2 if toe_dir > 0 else bx_l - w_bot - 14
            sx_b = bx_l + w_bot + 14 if toe_dir > 0 else bx_l + w_bot + 2
            sy_top, sy_bot = by_l - 2, min(h - 4, by_l + 18)
            pd.rounded_rectangle([sx_a, sy_top, sx_b, sy_bot], radius=5, fill=(44, 46, 54, 255), outline=(22, 18, 22, 255), width=2)
            pd.rectangle([sx_a + 2, sy_bot - 5, sx_b - 2, sy_bot - 1], fill=(176, 178, 186, 255))

        # Layer cleanly: pants over background, then torso/shoes on top of waist/ankles
        sp_pants = Image.alpha_composite(pants_layer, sp)
        sp = _add_pixel_outline(sp_pants, (28, 20, 22, 255), thickness=2)
        d = ImageDraw.Draw(sp)

        # Messy ruffled dirty-blonde/grey hair tufts across natural rounded crown (NO hat!)
        hair_cx = face_cx
        for tx_off, ty_h, tw_h in ((-24, 18, 12), (-10, 12, 16), (6, 11, 16), (22, 17, 14), (-34, 34, 10), (34, 32, 10)):
            hx = hair_cx + tx_off
            hy = ty_h
            d.polygon([(hx - tw_h // 2, hy + 16), (hx, hy), (hx + tw_h // 2 + 2, hy + 15)], fill=(176, 162, 136, 255), outline=(44, 36, 28, 255))
            d.line([(hx - 2, hy + 4), (hx + 1, hy + 13)], fill=(214, 204, 182, 255), width=2)

        # Heavy bushy dirty-blonde/greyish beard & mustache matching photo
        chin_x = face_cx + 4
        if idx == 3:
            # Open mouth yelling surrounded by bushy blonde beard
            d.polygon([(chin_x - 32, 102), (chin_x + 28, 102), (chin_x + 22, 134), (chin_x, 142), (chin_x - 24, 134)], fill=(170, 148, 114, 255), outline=(48, 38, 28, 255))
            d.ellipse([chin_x - 10, 108, chin_x + 12, 126], fill=(108, 30, 32, 255), outline=(42, 24, 24, 255))
        else:
            d.polygon([(chin_x - 32, 100), (chin_x + 30, 100), (chin_x + 24, 132), (chin_x + 2, 142), (chin_x - 24, 132)], fill=(170, 148, 114, 255), outline=(48, 38, 28, 255))
            d.polygon([(chin_x - 22, 106), (chin_x + 22, 106), (chin_x + 14, 134), (chin_x - 16, 134)], fill=(198, 178, 144, 255))
            d.line([(chin_x - 16, 106), (chin_x + 16, 106)], fill=(120, 96, 68, 255), width=3)
            # Ragged beard pixel texture tufts
            for bx_o in (-16, -6, 6, 16):
                d.line([(chin_x + bx_o, 116), (chin_x + bx_o - 2, 138)], fill=(134, 114, 82, 255), width=2)

        # Crimson Liverpool Polo details: white collar, shoulder piping, Reebok bar, crest & Carlsberg script
        tx_c = chin_x + (6 if idx == 1 else 0)
        # White polo collar
        d.polygon([(tx_c - 24, 136), (tx_c - 6, 148), (tx_c + 16, 148), (tx_c + 24, 134), (tx_c + 14, 140), (tx_c - 10, 140)], fill=(238, 242, 248, 255), outline=(44, 20, 26, 255))
        # White shoulder/sleeve piping lines
        d.line([(tx_c - 38, 148), (tx_c - 52, 172)], fill=(238, 242, 248, 255), width=2)
        d.line([(tx_c + 24, 146), (tx_c + 44, 172)], fill=(238, 242, 248, 255), width=2)
        # White Reebok bar + Liverpool shield crest
        d.rectangle([tx_c - 10, 152, tx_c + 10, 156], fill=(242, 244, 250, 255))
        d.polygon([(tx_c - 5, 160), (tx_c + 7, 160), (tx_c + 6, 170), (tx_c + 1, 175), (tx_c - 4, 170)], fill=(244, 246, 250, 255), outline=(110, 18, 28, 255))
        # White curved Carlsberg-style script across chest/belly
        d.line([(tx_c - 24, 184), (tx_c - 14, 180), (tx_c - 2, 184), (tx_c + 10, 180), (tx_c + 22, 184)], fill=(244, 246, 252, 255), width=4)
        d.line([(tx_c - 18, 190), (tx_c + 20, 188)], fill=(244, 246, 252, 255), width=2)

        # Crisp green glass beer bottle held in Menel's hand
        bx, by, ang = {0: (170, 180, 10), 1: (236, 146, -24), 2: (226, 154, -72), 3: (202, 178, 8)}[idx]
        bt = Image.new("RGBA", (38, 78), (0, 0, 0, 0))
        bd = ImageDraw.Draw(bt)
        bd.rectangle([7, 24, 31, 72], fill=(56, 152, 62, 255), outline=(22, 26, 22, 255), width=3)
        bd.rectangle([13, 4, 25, 26], fill=(74, 178, 78, 255), outline=(22, 26, 22, 255), width=3)
        bd.rectangle([9, 40, 29, 58], fill=(232, 180, 56, 255), outline=(22, 26, 22, 255), width=2)
        bd.line([(12, 28), (12, 68)], fill=(158, 232, 146, 255), width=3)
        bt_r = bt.rotate(ang, resample=Image.NEAREST, expand=True)
        sp.alpha_composite(bt_r, (max(0, min(w - bt_r.width, bx - bt_r.width // 2)), max(0, min(h - bt_r.height, by - bt_r.height // 2))))
        poses.append(clean_alpha_noise(sp, threshold=25, min_component_pixels=85))

    idle_raw, walk_raw, melee_raw, throw_raw = poses
    TARGET_H = 92
    scale = TARGET_H / float(idle_raw.height)

    def scale_u(im):
        return im.resize((max(1, int(round(im.width * scale))), max(1, int(round(im.height * scale)))), Image.LANCZOS)

    idle_b = scale_u(idle_raw)
    walk_b = scale_u(walk_raw)
    melee_b = scale_u(melee_raw)
    throw_b = scale_u(throw_raw)
    CANVAS_W, CANVAS_H = 152, 128

    # 1. IDLE (24 distinct frames)
    for i in range(N):
        th = 2.0 * math.pi * i / float(N)
        s = math.sin(th)
        c = math.cos(th)
        sp = idle_b.rotate(s * 1.4 + c * 0.45, resample=Image.BICUBIC, expand=True)
        save_png_fast(
            place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=0.75 * c, dy=-1.0 + 1.0 * s),
            os.path.join(menel_dir, f"idle_{i}.png"),
        )

    # 2. WALK (24 distinct smooth frames, zero trouser cuts!)
    walk_frames = make_run_cycle_sprites(idle_b, walk_b, target_h=walk_b.height, count=N, allow_leg_flip=False)
    for i, (sp, dy) in enumerate(walk_frames):
        th = 2.0 * math.pi * i / float(N)
        save_png_fast(place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=1.0 + 0.45 * math.sin(th), dy=dy), os.path.join(menel_dir, f"walk_{i}.png"))

    # 3. ATTACK BOTTLE (24 frames)
    for i in range(N):
        u = i / float(N - 1)
        if u < 0.24:
            k = u / 0.24
            base = idle_b
            ang = 10.0 * math.sin(k * math.pi * 0.5)
            dx = -int(round(5.0 * math.sin(k * math.pi * 0.5)))
            dy = -int(round(k))
            arc_p = None if u < 0.16 else (u - 0.16) / 0.68
        elif u < 0.70:
            k = (u - 0.24) / 0.46
            bell = math.sin(k * math.pi * 0.85)
            base = melee_b
            ang = 2.0 - 9.5 * bell
            dx = int(round(3.0 + 9.0 * bell))
            dy = -int(round(1.0 + 2.0 * bell))
            arc_p = (u - 0.16) / 0.68
        else:
            k = (u - 0.70) / 0.30
            base = idle_b
            ang = -4.0 * (1.0 - k)
            dx = int(round(5.0 * (1.0 - k)))
            dy = 0
            arc_p = ((u - 0.16) / 0.68) if u <= 0.84 else None
        fr = place_bottom_center(base.rotate(ang, resample=Image.BICUBIC, expand=True), CANVAS_W, CANVAS_H, dx=dx, dy=dy)
        if arc_p is not None:
            fr = Image.alpha_composite(fr, draw_melee_slash_overlay(CANVAS_W, CANVAS_H, (186, 255, 160), (88, 212, 92), arc_p))
        save_png_fast(fr, os.path.join(menel_dir, f"attack_bottle_{i}.png"))

    # 4. ATTACK THROW (24 frames)
    for i in range(N):
        u = i / float(N - 1)
        bell = math.sin(u * math.pi)
        ang = 6.0 * (1.0 - min(1.0, u * 2.2)) - 6.5 * bell
        dx = int(round(-3.0 + 11.0 * bell))
        dy = -int(round(3.0 * bell))
        fr = place_bottom_center(throw_b.rotate(ang, resample=Image.BICUBIC, expand=True), CANVAS_W, CANVAS_H, dx=dx, dy=dy)
        if 0.18 <= u <= 0.82:
            fr = Image.alpha_composite(fr, draw_sonic_overlay(CANVAS_W, CANVAS_H, (176, 248, 148), (82, 186, 76), (u - 0.18) / 0.64))
        save_png_fast(fr, os.path.join(menel_dir, f"attack_throw_{i}.png"))

    # 5. HURT (24 frames) & DEATH (24 frames)
    for i in range(N):
        u = i / float(N - 1)
        decay = (1.0 - u) ** 1.25
        hm = make_flash_variant(idle_b.rotate(13.0 * decay, resample=Image.BICUBIC, expand=True), (255, int(65 + 90 * u), 70), 0.60 * decay)
        save_png_fast(place_bottom_center(hm, CANVAS_W, CANVAS_H, dx=-int(round(5.5 * decay)), dy=-2), os.path.join(menel_dir, f"hurt_{i}.png"))
    for i in range(N):
        u = i / float(N - 1)
        fall = math.sin(min(1.0, u / 0.78) * math.pi * 0.5)
        dm = idle_b.rotate(6.0 + 84.0 * fall, resample=Image.BICUBIC, expand=True)
        fr = place_bottom_center(dm, CANVAS_W, CANVAS_H, dx=-int(round(fall * 15)), dy=int(round(fall * 10)))
        if u >= 0.32:
            fr = Image.alpha_composite(fr, draw_death_stars(CANVAS_W, CANVAS_H, (u - 0.32) / 0.68))
        save_png_fast(fr, os.path.join(menel_dir, f"death_{i}.png"))

    print("Generated fluid 24-frame Mewa & photo-matched Menel sprites")


def _draw_szlug_fx(w, h, progress):
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    p = max(0.0, min(1.0, float(progress)))
    cx = int(round(w // 2 + 44 + p * 34))
    cy = int(round(h - 74 - math.sin(p * math.pi) * 6))
    if p < 0.85:
        d.line([(cx - 5, cy + 2), (cx + 7, cy - 2)], fill=(246, 244, 238, 255), width=3)
        d.ellipse([cx + 4, cy - 5, cx + 10, cy + 1], fill=(255, 108, 24, 245))
        d.ellipse([cx + 5, cy - 4, cx + 9, cy], fill=(255, 232, 118, 255))
    for k in range(3):
        sx = int(round(cx - 4 + p * 16 + k * 7))
        sy = int(round(cy - 6 - p * 14 - k * 5))
        r = 3 + k
        alpha = max(25, int(round((175 - k * 30) * (1.0 - p * 0.75))))
        d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(228, 232, 240, alpha))
    return ov


def _draw_booze_fx(w, h, progress):
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    p = max(0.0, min(1.0, float(progress)))
    cx, cy = w // 2 + 64, h - 118
    for k in range(6):
        ang = -0.65 + k * 0.26
        dist = 8 + p * 36
        bx = int(round(cx + math.cos(ang) * dist))
        by = int(round(cy + math.sin(ang) * dist + p * p * 12))
        alpha = max(45, int(round(230 * (1.0 - p * 0.65))))
        col = (195, 236, 255, alpha) if k % 2 == 0 else (255, 212, 74, alpha)
        d.ellipse([bx - 4, by - 4, bx + 4, by + 4], fill=col)
    return ov


def _draw_light_burn_flames(w, h, sp_h, idx, total=24):
    """Draw small localized flames licking shoulders, raised hand, and shoes on normally-dressed chibi Masuj."""
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    top_y = h - 6 - sp_h
    th = 2.0 * math.pi * idx / float(total)
    anchors = (
        (w // 2 - 36, top_y + 54, 15 + int(round(math.sin(th) * 4))),
        (w // 2 + 24, top_y + 56, 15 + int(round(math.cos(th) * 4))),
        (w // 2 + 40, top_y + 46, 18 + int(round(math.sin(th + 1.2) * 5))),
        (w // 2 - 22, h - 8, 18 + int(round(math.cos(th + 0.5) * 4))),
        (w // 2 + 22, h - 8, 18 + int(round(math.sin(th + 2.0) * 4))),
    )
    for fx, fy, fh in anchors:
        sway = int(round(math.sin(th + fx * 0.06) * 2.5))
        d.polygon([(fx - 7, fy), (fx + sway, fy - fh), (fx + 7, fy)], fill=(255, 102, 20, 205))
        d.polygon([(fx - 3, fy), (fx + sway, fy - max(6, fh - 6)), (fx + 3, fy)], fill=(255, 224, 78, 240))
    return ov


def _chibi_warp_masuj(im, target_h=142):
    """Smooth piecewise vertical + head-width warp giving Masuj sturdy 16-bit chibi-brawler proportions
    matching Bartek, Tomek, Karol, and Wiciu at a consistent 142px height."""
    w, h = im.size
    out_h, out_w = int(h * 0.84), int(w * 1.24)
    dst = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
    spx, dpx = im.load(), dst.load()
    cx_src, cx_dst = w * 0.50, out_w * 0.50
    for dy in range(out_h):
        yn = dy / float(max(1, out_h - 1))
        if yn < 0.37:
            sn = (yn / 0.37) * 0.28
        elif yn < 0.70:
            sn = 0.28 + ((yn - 0.37) / 0.33) * 0.30
        else:
            sn = 0.58 + ((yn - 0.70) / 0.30) * 0.42
        sy = min(h - 1, max(0, int(round(sn * (h - 1)))))
        xscale = 1.06 + 0.16 * max(0.0, min(1.0, (0.40 - yn) / 0.16))
        for dx in range(out_w):
            sx = int(round(cx_src + (dx - cx_dst) / xscale))
            if 0 <= sx < w:
                dpx[dx, dy] = spx[sx, sy]
    bb = dst.getbbox()
    return scale_to_height(dst.crop(bb) if bb else dst, target_h)


def generate_masuj_and_tent():
    """Generate sturdy 16-bit chibi Boss Masuj (24 frames per action, intact arms, direction-safe, lightly burning Prometeusz) + shabby Tent."""
    out_dir = ensure_dir(os.path.join(TEKSTURY_DIR, "BossMasuj"))
    sheet = Image.open(os.path.join(TEMPLATKI_DIR, "Templatka_Boss_Masuj.png")).convert("RGBA")

    def masuj_mask_booze(idx, crop, x0):
        if idx == 1:
            _erase_rect(crop, 642, 420, 720, sheet.height, x0)
        elif idx == 2:
            _erase_rect(crop, 600, 70, 662, 410, x0)
            _erase_rect(crop, 922, 310, 995, 390, x0)
            _erase_rect(crop, 990, 262, sheet.width, sheet.height, x0)

    def masuj_mask_szlug(idx, crop, x0):
        if idx == 1:
            _erase_rect(crop, 642, 420, 720, sheet.height, x0)
        elif idx == 2:
            _erase_rect(crop, 600, 70, 662, 410, x0)
            _erase_rect(crop, 922, 310, 995, 390, x0)
            _erase_rect(crop, 968, 140, sheet.width, 234, x0)
            _erase_rect(crop, 975, 234, sheet.width, 262, x0)
            _erase_rect(crop, 985, 262, sheet.width, sheet.height, x0)

    p1, p2, p3_booze = _slice_sheet_boxes(
        sheet, [(40, 320), (345, 662), (648, 1028)], min_y_ratio=0.35, max_comp=3500, mask_fn=masuj_mask_booze, min_comp=80
    )
    _, _, p3_szlug = _slice_sheet_boxes(
        sheet, [(40, 320), (345, 662), (648, 1028)], min_y_ratio=0.35, max_comp=3500, mask_fn=masuj_mask_szlug, min_comp=80
    )

    CANVAS_W, CANVAS_H = 264, 240
    TARGET_H = 142
    N = 24

    # Flip Pose 1 horizontally so ALL Masuj poses face RIGHT consistently at exact same 142px chibi height!
    idle_sp = _chibi_warp_masuj(p1.transpose(Image.FLIP_LEFT_RIGHT), TARGET_H)
    run_sp = _chibi_warp_masuj(p2, TARGET_H)
    booze_sp = _chibi_warp_masuj(p3_booze, TARGET_H)
    szlug_sp = _chibi_warp_masuj(p3_szlug, TARGET_H)

    # 1. IDLE (24 distinct swaggering breathing frames)
    for i in range(N):
        th = 2.0 * math.pi * i / float(N)
        s = math.sin(th)
        c = math.cos(th)
        sp = idle_sp.rotate(s * 1.45 + c * 0.5, resample=Image.BICUBIC, expand=True)
        save_png_fast(
            place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=0.95 * c, dy=-1.4 + 1.4 * s),
            os.path.join(out_dir, f"idle_{i}.png"),
        )

    # 2. WALK (24 distinct fluid stepping frames without broken knees!)
    raw_stride = make_run_cycle_sprites(idle_sp, run_sp, target_h=TARGET_H, count=N, allow_leg_flip=False)
    walk_built = []
    for i in range(N):
        th = 2.0 * math.pi * i / float(N)
        local = i % 12
        # Smooth passing-leg crossover at frames 0, 11 of each 12-frame half-cycle using right-facing idle_sp!
        if local in (0, 11):
            lean = -3.0 + (0.65 * math.cos(th)) + (-0.4 if local == 11 else 0.4)
            sp = idle_sp.rotate(lean, resample=Image.BICUBIC, expand=True)
            dy = -1.0 + 0.45 * math.sin(th)
        else:
            sp, dy = raw_stride[i]
        walk_built.append((sp, dy))
        save_png_fast(place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=2.0 + 0.45 * math.cos(th), dy=dy), os.path.join(out_dir, f"walk_{i}.png"))

    # 3. TENT EXIT (24 frames emerging smoothly from dark tent shadow into beach sunlight!)
    for i in range(N):
        t = i / float(N - 1)
        base, w_dy = walk_built[i] if 0.12 <= t <= 0.82 else (idle_sp, 0)
        sp = make_flash_variant(base, (18, 28, 52), max(0.0, 0.76 * ((1.0 - t) ** 1.15)))
        dx = int(round(-24 * (1.0 - t)))
        save_png_fast(place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=dx, dy=w_dy), os.path.join(out_dir, f"tent_exit_{i}.png"))

    # 4. ATTACK SZLUG (24 frames — intact bottle arm & lower flicking hand launching burning szlug!)
    for i in range(N):
        u = i / float(N - 1)
        if u < 0.22:
            k = u / 0.22
            base = run_sp
            ang = 9.0 * math.sin(k * math.pi * 0.5)
            dx = -int(round(7.0 * math.sin(k * math.pi * 0.5)))
            dy = -int(round(k))
            fx_p = None
        elif u < 0.74:
            k = (u - 0.22) / 0.52
            bell = math.sin(k * math.pi * 0.85)
            base = szlug_sp
            ang = 3.0 - 9.0 * bell
            dx = int(round(2.0 + 10.0 * bell))
            dy = -int(round(1.0 + 2.0 * bell))
            fx_p = k
        else:
            k = (u - 0.74) / 0.26
            base = szlug_sp if k < 0.45 else idle_sp
            ang = -4.0 * (1.0 - k)
            dx = int(round(6.0 * (1.0 - k)))
            dy = 0
            fx_p = None
        fr = place_bottom_center(base.rotate(ang, resample=Image.BICUBIC, expand=True), CANVAS_W, CANVAS_H, dx=dx, dy=dy)
        if fx_p is not None:
            fr = Image.alpha_composite(fr, _draw_szlug_fx(CANVAS_W, CANVAS_H, fx_p))
        save_png_fast(fr, os.path.join(out_dir, f"attack_szlug_{i}.png"))

    # 5. ATTACK BOOZE (24 frames — intact pouring arm splashing beer/vodka!)
    for i in range(N):
        u = i / float(N - 1)
        if u < 0.22:
            k = u / 0.22
            base = run_sp
            ang = 10.0 * math.sin(k * math.pi * 0.5)
            dx = -int(round(8.0 * math.sin(k * math.pi * 0.5)))
            dy = -int(round(k))
            fx_p = None
        elif u < 0.75:
            k = (u - 0.22) / 0.53
            bell = math.sin(k * math.pi * 0.85)
            base = booze_sp
            ang = 3.0 - 9.5 * bell
            dx = int(round(3.0 + 10.0 * bell))
            dy = -int(round(1.0 + 2.2 * bell))
            fx_p = k
        else:
            k = (u - 0.75) / 0.25
            base = booze_sp if k < 0.45 else idle_sp
            ang = -4.0 * (1.0 - k)
            dx = int(round(6.0 * (1.0 - k)))
            dy = 0
            fx_p = None
        fr = place_bottom_center(base.rotate(ang, resample=Image.BICUBIC, expand=True), CANVAS_W, CANVAS_H, dx=dx, dy=dy)
        if fx_p is not None:
            fr = Image.alpha_composite(fr, _draw_booze_fx(CANVAS_W, CANVAS_H, fx_p))
        save_png_fast(fr, os.path.join(out_dir, f"attack_booze_{i}.png"))

    # 6. ATTACK CHARGE (24 distinct direction-safe drunken brawler sprint frames)
    for i in range(N):
        th = 2.0 * math.pi * i / float(N)
        sp, dy = walk_built[i]
        tilted = sp.rotate(-6.0 + 0.55 * math.sin(th), resample=Image.BICUBIC, expand=True)
        jitter = 1.6 * math.sin(2.0 * th) + 0.6 * math.cos(th)
        save_png_fast(
            place_bottom_center(tilted, CANVAS_W, CANVAS_H, dx=6.0 + jitter, dy=dy - 1.0),
            os.path.join(out_dir, f"attack_charge_{i}.png"),
        )

    # 7. LIGHTLY BURNING PROMETEUSZ (24 frames using normal dressed chibi Masuj with localized flames!)
    for i in range(N):
        th = 2.0 * math.pi * i / float(N)
        base = run_sp if (i // 4) % 2 == 1 else idle_sp
        glow_mix = 0.15 + 0.07 * abs(math.sin(th * 2.0))
        sp = make_flash_variant(base.rotate(math.sin(th) * 2.4, resample=Image.BICUBIC, expand=True), (255, 118, 28), glow_mix)
        dy = -2 - int(round(abs(math.cos(th)) * 3.5))
        fr = place_bottom_center(sp, CANVAS_W, CANVAS_H, dy=dy)
        fr = Image.alpha_composite(fr, _draw_light_burn_flames(CANVAS_W, CANVAS_H, sp.height, i, total=N))
        save_png_fast(fr, os.path.join(out_dir, f"prometeusz_{i}.png"))

    # 8. HURT (24 frames) & 9. DEATH (24 smooth collapse frames)
    for i in range(N):
        u = i / float(N - 1)
        decay = (1.0 - u) ** 1.25
        hurt = make_flash_variant(idle_sp.rotate(13.0 * decay, resample=Image.BICUBIC, expand=True), (255, int(70 + 95 * u), 72), 0.60 * decay)
        save_png_fast(place_bottom_center(hurt, CANVAS_W, CANVAS_H, dx=-int(round(6.5 * decay)), dy=-2), os.path.join(out_dir, f"hurt_{i}.png"))

    for i in range(N):
        u = i / float(N - 1)
        fall = math.sin(min(1.0, u / 0.78) * math.pi * 0.5)
        sp = idle_sp.rotate(6.0 + 84.0 * fall, resample=Image.BICUBIC, expand=True)
        fr = place_bottom_center(sp, CANVAS_W, CANVAS_H, dx=-int(round(fall * 24)), dy=int(round(fall * 12)))
        if u >= 0.32:
            fr = Image.alpha_composite(fr, draw_death_stars(CANVAS_W, CANVAS_H, (u - 0.32) / 0.68))
        save_png_fast(fr, os.path.join(out_dir, f"death_{i}.png"))

    # --- Much Shabbier, Cheaper, Patched Blue Camping Tent (no lanterns, mattresses, or beer crates!) ---
    tw, th = 230, 160
    tent = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    td = ImageDraw.Draw(tent)
    O = (22, 26, 36, 255)
    # Sagging crooked polyester ridge
    td.polygon([(18, 146), (34, 88), (74, 48), (112, 36), (146, 56), (186, 86), (206, 146)], fill=(56, 102, 156, 255), outline=O)
    td.polygon([(34, 88), (74, 48), (104, 146), (18, 146)], fill=(40, 76, 118, 255), outline=O)
    td.polygon([(146, 56), (186, 86), (206, 146), (168, 146)], fill=(34, 62, 98, 255), outline=O)
    # Grey duct-tape patch over tear
    td.rectangle([42, 86, 72, 108], fill=(146, 142, 134, 255), outline=O, width=2)
    td.line([(44, 88), (70, 106)], fill=(70, 68, 64, 255), width=2)
    td.line([(70, 88), (44, 106)], fill=(70, 68, 64, 255), width=2)
    # Crooked exposed pole & sagging tarp door
    td.line([(20, 146), (68, 42), (120, 32), (178, 80), (208, 146)], fill=(46, 48, 56, 255), width=3)
    td.polygon([(82, 146), (102, 74), (126, 74), (148, 146)], fill=(18, 22, 32, 255), outline=O)
    td.polygon([(126, 74), (156, 82), (162, 136), (148, 146)], fill=(72, 126, 184, 255), outline=O)
    # Loose crooked tent peg & mud stains + 1 crushed empty beer can
    td.line([(10, 148), (22, 128)], fill=(116, 118, 124, 255), width=2)
    for dx, dy in ((28, 136), (52, 130), (168, 134), (188, 140)):
        td.ellipse([dx, dy, dx + 14, dy + 8], fill=(78, 70, 56, 190))
    td.rectangle([58, 140, 72, 149], fill=(182, 54, 46, 255), outline=O, width=2)
    td.line([(59, 143), (71, 143)], fill=(224, 224, 232, 255), width=2)
    tent.resize((115, 80), Image.NEAREST).resize((198, 138), Image.NEAREST).save(os.path.join(out_dir, "tent.png"))
    print("Generated direction-safe Masuj & shabby cheap Tent ->", out_dir)


def generate_baltic_background_and_tiles():
    """Blur Baltic beach background seamlessly and create beach platform tiles."""
    bg_raw = Image.open(os.path.join(BG_DIR, "Plaza_Background.png")).convert("RGBA")
    target_h = 720
    target_w = int(round(bg_raw.width * (target_h / bg_raw.height)))
    bg_scaled = bg_raw.resize((target_w, target_h), Image.LANCZOS)
    bg_mirror = bg_scaled.transpose(Image.FLIP_LEFT_RIGHT)
    bg_pano = Image.new("RGBA", (target_w * 2, target_h))
    bg_pano.paste(bg_scaled, (0, 0))
    bg_pano.paste(bg_mirror, (target_w, 0))
    bg_blurred = bg_pano.filter(ImageFilter.GaussianBlur(radius=6.0))
    bg_blurred = ImageEnhance.Brightness(bg_blurred).enhance(0.84)
    bg_blurred.save(os.path.join(BG_DIR, "Plaza_Background_blurred.png"))

    ensure_dir(TILES_DIR)
    rng = random.Random(77)
    TILE = 48

    sand_top = Image.new("RGBA", (TILE, TILE), (214, 184, 122, 255))
    d = ImageDraw.Draw(sand_top)
    d.rectangle([0, 0, TILE, 8], fill=(238, 212, 148, 255))
    d.line([(0, 0), (TILE, 0)], fill=(252, 232, 174, 255), width=2)
    for _ in range(45):
        rx, ry = rng.randint(2, TILE - 6), rng.randint(4, TILE - 5)
        col = rng.choice([(194, 162, 102, 255), (232, 204, 144, 255), (174, 144, 92, 255)])
        d.rectangle([rx, ry, rx + 3, ry + 2], fill=col)
    sand_top.save(os.path.join(TILES_DIR, "sand_top.png"))

    sand_fill = Image.new("RGBA", (TILE, TILE), (192, 160, 104, 255))
    d = ImageDraw.Draw(sand_fill)
    for _ in range(50):
        rx, ry = rng.randint(1, TILE - 5), rng.randint(1, TILE - 5)
        col = rng.choice([(172, 142, 90, 255), (210, 178, 120, 255)])
        d.rectangle([rx, ry, rx + 4, ry + 3], fill=col)
    sand_fill.save(os.path.join(TILES_DIR, "sand_fill.png"))

    pier = Image.new("RGBA", (TILE, 24), (0, 0, 0, 0))
    d = ImageDraw.Draw(pier)
    d.rectangle([0, 0, TILE - 1, 23], fill=(142, 114, 82, 255), outline=(44, 34, 24, 255), width=2)
    d.line([(2, 3), (TILE - 3, 3)], fill=(176, 146, 108, 255), width=2)
    for px_x in (16, 32):
        d.line([(px_x, 2), (px_x, 21)], fill=(68, 52, 36, 255), width=2)
    pier.save(os.path.join(TILES_DIR, "pier_platform.png"))

    parawan = Image.new("RGBA", (TILE, 24), (0, 0, 0, 0))
    d = ImageDraw.Draw(parawan)
    d.rectangle([0, 0, TILE - 1, 23], fill=(235, 236, 242, 255), outline=(32, 36, 48, 255), width=2)
    for sx in range(2, TILE - 4, 12):
        d.rectangle([sx, 2, sx + 5, 21], fill=(56, 134, 212, 255))
    d.line([(0, 3), (TILE, 3)], fill=(255, 220, 96, 255), width=2)
    parawan.save(os.path.join(TILES_DIR, "parawan_platform.png"))

    cooler = Image.new("RGBA", (TILE, TILE), (68, 142, 214, 255))
    d = ImageDraw.Draw(cooler)
    d.rectangle([0, 0, TILE - 1, TILE - 1], outline=(24, 38, 62, 255), width=3)
    d.rectangle([2, 2, TILE - 3, 13], fill=(238, 242, 248, 255))
    d.rectangle([14, 20, TILE - 15, 28], fill=(238, 242, 248, 255))
    cooler.save(os.path.join(TILES_DIR, "cooler_crate.png"))

    bw = Image.new("RGBA", (TILE, TILE), (122, 126, 132, 255))
    d = ImageDraw.Draw(bw)
    d.rectangle([0, 0, TILE, 7], fill=(166, 170, 174, 255))
    d.line([(0, 7), (TILE, 7)], fill=(62, 66, 72, 255), width=2)
    for ry in (14, 30):
        d.line([(0, ry), (TILE, ry)], fill=(76, 80, 86, 255), width=2)
    bw.save(os.path.join(TILES_DIR, "breakwater_floor.png"))
    print("Generated Baltic beach background & tiles")


def generate_chapter2_audio():
    """Generate Chapter 2 & new hero SFX WAVs."""
    ensure_dir(AUDIO_DIR)
    sr = 22050

    def sweep(f0, f1, dur, vol=0.28):
        n = int(sr * dur)
        out, phase = [], 0.0
        for i in range(n):
            t = i / n
            phase += (f0 + (f1 - f0) * t) / sr
            sq = 1.0 if (phase % 1.0) < 0.5 else -1.0
            out.append(sq * vol * ((1.0 - t) ** 0.7))
        return out

    def boom(dur, vol=0.36):
        n = int(sr * dur)
        rng = random.Random(99)
        return [rng.uniform(-1.0, 1.0) * vol * ((1.0 - i / n) ** 1.1) for i in range(n)]

    write_wav("hippie.wav", sweep(240, 480, 0.22, 0.25) + sweep(480, 320, 0.28, 0.24))
    write_wav("batman.wav", sweep(196, 130, 0.18, 0.28) + sweep(130, 261, 0.28, 0.30))
    write_wav("explosion.wav", sweep(160, 48, 0.24, 0.32) + boom(0.28, 0.36))
    write_wav("mewa.wav", sweep(780, 1080, 0.08, 0.22) + sweep(1020, 640, 0.11, 0.20))
    write_wav("fire.wav", boom(0.32, 0.34) + sweep(120, 260, 0.20, 0.22))
    print("Generated Chapter 2 SFX")


def main():
    generate_mati()
    generate_wiciu()
    generate_mewa_and_menel()
    generate_masuj_and_tent()
    generate_baltic_background_and_tiles()
    generate_chapter2_audio()


if __name__ == "__main__":
    main()
