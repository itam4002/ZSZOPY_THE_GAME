"""Title/Character Select screen (5 heroes + 2 chapters), retro HUD, Pause, Victory, and Game Over UI."""

import pygame

from config import (
    CHAR_ORDER,
    CHARACTERS,
    COL_CYAN,
    COL_DENIM,
    COL_GOLD,
    COL_GREEN,
    COL_MUTED,
    COL_PANEL,
    COL_PANEL_BORDER,
    COL_RED,
    COL_WHITE,
    LEVEL_ORDER,
    LEVELS,
    SCREEN_H,
    SCREEN_W,
)


def _draw_text_shadow(surface, font, text, color, x, y, center=False):
    sh = font.render(text, True, (12, 14, 20))
    fg = font.render(text, True, color)
    px = x - fg.get_width() // 2 if center else x
    surface.blit(sh, (px + 2, y + 2))
    surface.blit(fg, (px, y))
    return fg.get_rect(topleft=(px, y))


def _draw_fitted_text(surface, assets, size, bold, text, color, x, y, max_w, center=False):
    """Shrink font size if needed so single-line text always fits inside max_w."""
    cur_size = size
    font = assets.get_font(cur_size, bold=bold)
    while cur_size > 10 and font.size(text)[0] > max_w:
        cur_size -= 1
        font = assets.get_font(cur_size, bold=bold)
    return _draw_text_shadow(surface, font, text, color, x, y, center=center)


def _draw_wrapped_text(surface, font, text, color, x, y, max_w, line_gap=3, max_lines=3):
    """Wrap text across lines so it never overflows max_w."""
    words = text.split()
    lines = []
    cur = ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if font.size(cand)[0] <= max_w or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)

    cy = y
    for line in lines[:max_lines]:
        _draw_text_shadow(surface, font, line, color, x, cy)
        cy += font.get_linesize() + line_gap


class GameUI:
    """Renders menu, HUD, boss bars, and end screens."""

    def __init__(self):
        self.card_rects = {}
        self.slider_tab_rects = {}
        self.slider_prev_rect = pygame.Rect(22, 254, 60, 88)
        self.slider_next_rect = pygame.Rect(SCREEN_W - 82, 254, 60, 88)
        self.level_rects = {}
        self.start_btn_rect = pygame.Rect(SCREEN_W // 2 - 220, 594, 440, 46)
        self.fs_btn_rect = pygame.Rect(SCREEN_W - 226, 14, 210, 34)
        self.vol_down_rect = pygame.Rect(16, 14, 34, 34)
        self.mute_btn_rect = pygame.Rect(54, 14, 152, 34)
        self.vol_up_rect = pygame.Rect(210, 14, 34, 34)

    def _draw_volume_widget(self, surface, assets, x, y, muted, volume_pct):
        self.vol_down_rect = pygame.Rect(x, y, 34, 34)
        self.mute_btn_rect = pygame.Rect(x + 38, y, 160, 34)
        self.vol_up_rect = pygame.Rect(x + 202, y, 34, 34)
        font = assets.get_font(14, bold=True)

        for rect, sym in ((self.vol_down_rect, "-"), (self.vol_up_rect, "+")):
            pygame.draw.rect(surface, COL_PANEL, rect, border_radius=8)
            pygame.draw.rect(surface, COL_PANEL_BORDER, rect, 2, border_radius=8)
            st = font.render(sym, True, COL_GOLD)
            surface.blit(st, (rect.centerx - st.get_width() // 2, rect.centery - st.get_height() // 2))

        pygame.draw.rect(surface, COL_PANEL, self.mute_btn_rect, border_radius=8)
        bd = COL_RED if muted else COL_PANEL_BORDER
        pygame.draw.rect(surface, bd, self.mute_btn_rect, 2, border_radius=8)
        lbl = "DŹWIĘK: WYCISZ" if muted else f"GŁOŚNOŚĆ: {volume_pct}%"
        col = COL_RED if muted else COL_CYAN
        _draw_fitted_text(
            surface, assets, 14, True, lbl, col, self.mute_btn_rect.centerx, self.mute_btn_rect.y + 8, self.mute_btn_rect.w - 10, center=True
        )

    def draw_character_select(
        self,
        surface,
        assets,
        selected_id,
        selected_level,
        anim_time,
        muted,
        fullscreen,
        volume_pct=70,
    ):
        lvl_cfg = LEVELS[selected_level]
        bg = assets.get_background(lvl_cfg["bg_key"])
        offset = int((anim_time * 24) % max(1, bg.get_width() - SCREEN_W))
        surface.blit(bg, (-offset, 0))
        overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        overlay.fill((14, 18, 26, 162))
        surface.blit(overlay, (0, 0))

        title_font = assets.get_font(44, bold=True)
        _draw_text_shadow(surface, title_font, "ZSZOPY THE GAME", COL_GOLD, SCREEN_W // 2, 10, center=True)
        _draw_fitted_text(
            surface,
            assets,
            16,
            True,
            "PRZEWIJAJ POSTACIE NA SUWAKU (A/D lub < / >) I WYBIERZ ROZDZIAŁ (1/2/3)",
            COL_WHITE,
            SCREEN_W // 2,
            56,
            820,
            center=True,
        )

        # Top-left Volume widget & Top-right Fullscreen toggle pill
        self._draw_volume_widget(surface, assets, 16, 14, muted, volume_pct)

        fs_lbl = "[F] OKNO" if fullscreen else "[F] PEŁNY EKRAN"
        pygame.draw.rect(surface, COL_PANEL, self.fs_btn_rect, border_radius=8)
        pygame.draw.rect(surface, COL_PANEL_BORDER, self.fs_btn_rect, 2, border_radius=8)
        fs_txt = assets.get_font(14, bold=True).render(fs_lbl, True, COL_CYAN)
        surface.blit(
            fs_txt,
            (
                self.fs_btn_rect.centerx - fs_txt.get_width() // 2,
                self.fs_btn_rect.centery - fs_txt.get_height() // 2,
            ),
        )

        # Chapter selector pills (y=84..118) supporting 3 chapters cleanly centered
        self.level_rects.clear()
        n_lvls = len(LEVEL_ORDER)
        pill_w, pill_h, pill_gap = (330, 34, 16) if n_lvls >= 3 else (340, 34, 18)
        pill_x0 = (SCREEN_W - (pill_w * n_lvls + pill_gap * (n_lvls - 1))) // 2
        for i, lid in enumerate(LEVEL_ORDER):
            lcfg = LEVELS[lid]
            is_lvl = lid == selected_level
            px = pill_x0 + i * (pill_w + pill_gap)
            lrect = pygame.Rect(px, 84, pill_w, pill_h)
            self.level_rects[lid] = lrect
            bg_c = (44, 62, 88) if is_lvl else (24, 28, 38)
            bd_c = COL_CYAN if is_lvl else COL_PANEL_BORDER
            pygame.draw.rect(surface, bg_c, lrect, border_radius=8)
            pygame.draw.rect(surface, bd_c, lrect, 3 if is_lvl else 1, border_radius=8)
            txt_c = COL_GOLD if is_lvl else COL_MUTED
            _draw_fitted_text(surface, assets, 15, True, lcfg["name"], txt_c, lrect.centerx, lrect.y + 8, pill_w - 20, center=True)

        # --- Large Character Carousel / Slider (y=128..468) ---
        self.card_rects.clear()
        self.slider_tab_rects.clear()
        sel_idx = CHAR_ORDER.index(selected_id)
        prev_id = CHAR_ORDER[(sel_idx - 1) % len(CHAR_ORDER)]
        next_id = CHAR_ORDER[(sel_idx + 1) % len(CHAR_ORDER)]
        sel_cfg = CHARACTERS[selected_id]

        # Left / Right big arrow buttons
        self.slider_prev_rect = pygame.Rect(22, 254, 60, 88)
        self.slider_next_rect = pygame.Rect(SCREEN_W - 82, 254, 60, 88)
        arrow_font = assets.get_font(28, bold=True)
        key_font = assets.get_font(13, bold=True)
        for btn_rect, arrow_ch, key_lbl in (
            (self.slider_prev_rect, "<", "[A]"),
            (self.slider_next_rect, ">", "[D]"),
        ):
            pygame.draw.rect(surface, (32, 40, 56), btn_rect, border_radius=12)
            pygame.draw.rect(surface, sel_cfg["accent"], btn_rect, 3, border_radius=12)
            at = arrow_font.render(arrow_ch, True, COL_GOLD)
            kt = key_font.render(key_lbl, True, COL_CYAN)
            surface.blit(at, (btn_rect.centerx - at.get_width() // 2, btn_rect.y + 14))
            surface.blit(kt, (btn_rect.centerx - kt.get_width() // 2, btn_rect.bottom - 24))

        def _blit_zoomed_sprite(cid, state_name, box_rect, zoom_mult, floor_pad=8):
            frames = assets.animations[cid][state_name]
            f_idx = int(anim_time * 24.0) % max(1, len(frames))
            sp_full = assets.get_frame(cid, state_name, f_idx, facing_right=True)
            # Trim excess transparent side margins symmetrically around center so zoom_mult scales up big!
            b_rect = sp_full.get_bounding_rect()
            cx_f = sp_full.get_width() // 2
            half_w = min(cx_f, max(38, max(cx_f - b_rect.left, b_rect.right - cx_f) + 6))
            sp = sp_full.subsurface((cx_f - half_w, 0, half_w * 2, sp_full.get_height()))
            zw = max(1, int(round(sp.get_width() * zoom_mult)))
            zh = max(1, int(round(sp.get_height() * zoom_mult)))
            max_w = box_rect.w - 8
            max_h = box_rect.h - 10
            if zw > max_w or zh > max_h:
                clamp_f = min(max_w / float(sp.get_width()), max_h / float(sp.get_height()))
                zw = max(1, int(round(sp.get_width() * clamp_f)))
                zh = max(1, int(round(sp.get_height() * clamp_f)))
            zoomed = pygame.transform.scale(sp, (zw, zh))
            fy = box_rect.bottom - floor_pad
            pygame.draw.line(surface, (76, 92, 118), (box_rect.x + 12, fy), (box_rect.right - 12, fy), 2)
            scaled_margin = int(round(6 * (zh / float(max(1, sp.get_height())))))
            sx = box_rect.centerx - zw // 2
            sy = fy - (zh - scaled_margin)
            surface.blit(zoomed, (sx, sy))

        # Side Neighbor Cards (Prev on left, Next on right)
        side_specs = (
            (prev_id, pygame.Rect(94, 156, 222, 286), "[A] POPRZEDNIA"),
            (next_id, pygame.Rect(SCREEN_W - 94 - 222, 156, 222, 286), "NASTĘPNA [D]"),
        )
        for n_cid, srect, hint_lbl in side_specs:
            ncfg = CHARACTERS[n_cid]
            self.card_rects[n_cid] = srect
            pygame.draw.rect(surface, (23, 28, 38), srect, border_radius=12)
            pygame.draw.rect(surface, COL_PANEL_BORDER, srect, 2, border_radius=12)

            p_img = pygame.transform.smoothscale(assets.portraits[n_cid], (92, 112))
            surface.blit(p_img, (srect.x + 12, srect.y + 12))
            pygame.draw.rect(surface, COL_PANEL_BORDER, (srect.x + 12, srect.y + 12, 92, 112), 2, border_radius=6)

            s_prev = pygame.Rect(srect.x + 112, srect.y + 12, 98, 112)
            pygame.draw.rect(surface, (36, 44, 58), s_prev, border_radius=6)
            _blit_zoomed_sprite(n_cid, "idle", s_prev, 1.25, floor_pad=10)

            _draw_fitted_text(surface, assets, 20, True, ncfg["name"], ncfg["accent"], srect.x + 12, srect.y + 132, srect.w - 24)
            _draw_fitted_text(surface, assets, 12, True, ncfg["role"], COL_MUTED, srect.x + 12, srect.y + 158, srect.w - 24)
            _draw_fitted_text(
                surface, assets, 13, False, f"HP: {ncfg['max_hp']}  |  SPD: {int(ncfg['speed'])}", COL_WHITE, srect.x + 12, srect.y + 184, srect.w - 24
            )
            sp_m = ncfg["special_mode"]["name"] if ncfg.get("special_mode") else "-"
            _draw_fitted_text(surface, assets, 12, False, f"[B] {sp_m}", COL_GOLD, srect.x + 12, srect.y + 208, srect.w - 24)

            pill_r = pygame.Rect(srect.x + 14, srect.bottom - 38, srect.w - 28, 26)
            pygame.draw.rect(surface, (34, 42, 56), pill_r, border_radius=6)
            _draw_fitted_text(surface, assets, 12, True, hint_lbl, COL_CYAN, pill_r.centerx, pill_r.y + 5, pill_r.w - 12, center=True)

        # Center Showcase Hero Card (620 x 338 — BIG portrait & BIG animated 24-fps model!)
        crect = pygame.Rect((SCREEN_W - 620) // 2, 130, 620, 338)
        self.card_rects[selected_id] = crect
        pygame.draw.rect(surface, (34, 43, 60), crect, border_radius=14)
        pygame.draw.rect(surface, sel_cfg["accent"], crect, 4, border_radius=14)

        # Big Portrait (166 x 192)
        c_port = pygame.transform.smoothscale(assets.portraits[selected_id], (166, 192))
        px0, py0 = crect.x + 16, crect.y + 16
        surface.blit(c_port, (px0, py0))
        pygame.draw.rect(surface, sel_cfg["accent"], (px0, py0, 166, 192), 2, border_radius=8)

        # Big Live Sprite Showcase Box (166 x 192) cycling idle -> run -> attack_n -> attack_m
        demo_cycle = (("idle", "POSTAWA"), ("run", "BIEG"), ("attack_n", "ATAK [N]"), ("attack_m", "ATAK [M]"))
        demo_state, demo_lbl = demo_cycle[int(anim_time / 1.25) % len(demo_cycle)]
        pbox = pygame.Rect(crect.x + 192, crect.y + 16, 166, 192)
        pygame.draw.rect(surface, (46, 58, 76), pbox, border_radius=8)
        pygame.draw.rect(surface, (76, 94, 122), pbox, 2, border_radius=8)
        _blit_zoomed_sprite(selected_id, demo_state, pbox, 1.65, floor_pad=14)
        _draw_fitted_text(surface, assets, 11, True, demo_lbl, COL_CYAN, pbox.x + 8, pbox.y + 6, pbox.w - 16)

        # Right Column: Hero Title, Stat Bars & Moves (x = crect.x + 370 .. crect.right - 16)
        rx = crect.x + 370
        rw = crect.right - 16 - rx
        _draw_fitted_text(surface, assets, 27, True, sel_cfg["name"], sel_cfg["accent"], rx, crect.y + 14, rw)
        _draw_fitted_text(surface, assets, 13, True, sel_cfg["role"], COL_WHITE, rx, crect.y + 46, rw)

        # Mini visual stat bars for HP & Speed
        hp_ratio = min(1.0, sel_cfg["max_hp"] / 160.0)
        spd_ratio = min(1.0, sel_cfg["speed"] / 360.0)
        _draw_fitted_text(surface, assets, 13, True, f"HEALTH: {sel_cfg['max_hp']}", COL_GREEN, rx, crect.y + 70, 118)
        pygame.draw.rect(surface, (22, 26, 34), (rx + 116, crect.y + 73, rw - 116, 12), border_radius=4)
        pygame.draw.rect(surface, COL_GREEN, (rx + 116, crect.y + 73, int((rw - 116) * hp_ratio), 12), border_radius=4)

        _draw_fitted_text(surface, assets, 13, True, f"SPD: {int(sel_cfg['speed'])}", COL_CYAN, rx, crect.y + 92, 118)
        pygame.draw.rect(surface, (22, 26, 34), (rx + 116, crect.y + 95, rw - 116, 12), border_radius=4)
        pygame.draw.rect(surface, COL_CYAN, (rx + 116, crect.y + 95, int((rw - 116) * spd_ratio), 12), border_radius=4)

        spec_mode = sel_cfg.get("special_mode")
        spec_name = spec_mode["name"] if spec_mode else "-"
        move_lines = (
            (f"SKOK: {int(sel_cfg['jump_speed'])}  |  ZASIĘG: {sel_cfg['melee_range']}", COL_MUTED),
            (f"[N] {sel_cfg['melee_name']} ({sel_cfg['melee_damage']} DMG)", COL_WHITE),
            (f"[M] {sel_cfg['special_name']} ({sel_cfg['special_damage']} DMG)", COL_WHITE),
            (f"[B] {spec_name}", COL_GOLD),
        )
        my = crect.y + 116
        for m_txt, m_col in move_lines:
            _draw_fitted_text(surface, assets, 13, True, m_txt, m_col, rx, my, rw)
            my += 23

        # Bottom Showcase Strip inside Center Card (y = crect.y + 216 .. crect.bottom - 12)
        div_y = crect.y + 216
        pygame.draw.line(surface, (62, 76, 98), (crect.x + 16, div_y), (crect.right - 16, div_y), 2)
        if spec_mode:
            spec_banner = f"TRYB SPECJALNY [B]: {spec_mode['name']}  ({spec_mode['hud_tag']})"
            _draw_fitted_text(surface, assets, 14, True, spec_banner, spec_mode["aura_color"], crect.x + 16, div_y + 8, crect.w - 32)
        _draw_wrapped_text(
            surface,
            assets.get_font(14, bold=False),
            sel_cfg["desc"],
            COL_GOLD,
            crect.x + 16,
            div_y + 32,
            crect.w - 32,
            line_gap=3,
            max_lines=3,
        )

        badge = assets.get_font(13, bold=True).render(f"WYBRANO ({sel_idx + 1}/{len(CHAR_ORDER)})", True, (18, 22, 28))
        bw = badge.get_width() + 18
        bx = crect.right - bw - 14
        pygame.draw.rect(surface, sel_cfg["accent"], (bx, crect.y - 12, bw, 24), border_radius=6)
        surface.blit(badge, (bx + 9, crect.y - 8))

        # --- Interactive Horizontal Character Slider Track ("Suwak") at y=478..512 ---
        track_w = 860
        track_x = (SCREEN_W - track_w) // 2
        track_rect = pygame.Rect(track_x, 478, track_w, 34)
        pygame.draw.rect(surface, (20, 25, 34), track_rect, border_radius=10)
        pygame.draw.rect(surface, COL_PANEL_BORDER, track_rect, 2, border_radius=10)
        seg_w = track_w // len(CHAR_ORDER)
        for idx, cid in enumerate(CHAR_ORDER):
            cfg = CHARACTERS[cid]
            is_s = cid == selected_id
            sx = track_x + idx * seg_w
            sw = seg_w if idx < len(CHAR_ORDER) - 1 else (track_rect.right - sx)
            s_rect = pygame.Rect(sx + 3, track_rect.y + 3, sw - 6, track_rect.h - 6)
            self.slider_tab_rects[cid] = s_rect
            if is_s:
                pygame.draw.rect(surface, (44, 58, 82), s_rect, border_radius=7)
                pygame.draw.rect(surface, cfg["accent"], s_rect, 3, border_radius=7)
                t_col = COL_GOLD
            else:
                pygame.draw.rect(surface, (28, 34, 46), s_rect, border_radius=7)
                t_col = COL_MUTED
            _draw_fitted_text(
                surface, assets, 13, True, f"{idx + 1}. {cfg['name']}", t_col, s_rect.centerx, s_rect.y + 6, s_rect.w - 10, center=True
            )

        # Chapter & Boss bar (y=520..578)
        spot_rect = pygame.Rect(140, 520, 1000, 58)
        pygame.draw.rect(surface, (26, 32, 44), spot_rect, border_radius=10)
        pygame.draw.rect(surface, COL_CYAN, spot_rect, 2, border_radius=10)
        lvl_line = f"{lvl_cfg['name']}: {lvl_cfg['subtitle']}"
        boss_line = f"BOSS ROZDZIAŁU: {lvl_cfg['boss_name']}   |   POSTAĆ: {sel_cfg['name']} ({sel_cfg['role']})"
        _draw_fitted_text(surface, assets, 15, True, lvl_line, COL_WHITE, spot_rect.centerx, spot_rect.y + 8, spot_rect.w - 32, center=True)
        _draw_fitted_text(surface, assets, 14, True, boss_line, COL_CYAN, spot_rect.centerx, spot_rect.y + 31, spot_rect.w - 32, center=True)

        # Start button
        btn_font = assets.get_font(22, bold=True)
        btn_txt = btn_font.render(f"ROZPOCZNIJ: {lvl_cfg['short_name']} [ENTER]", True, (22, 24, 30))
        btn_w = max(460, btn_txt.get_width() + 56)
        self.start_btn_rect = pygame.Rect(SCREEN_W // 2 - btn_w // 2, 594, btn_w, 46)
        pygame.draw.rect(surface, COL_GOLD, self.start_btn_rect, border_radius=10)
        pygame.draw.rect(surface, (24, 20, 12), self.start_btn_rect, 3, border_radius=10)
        surface.blit(
            btn_txt,
            (
                self.start_btn_rect.centerx - btn_txt.get_width() // 2,
                self.start_btn_rect.centery - btn_txt.get_height() // 2,
            ),
        )

        # Controls footer
        mute_lbl = "WYCISZONY" if muted else f"{volume_pct}%"
        scr_lbl = "PEŁNY" if fullscreen else "OKNO"
        ctrl_line = (
            f"WASD: Ruch  |  N: Słaby  |  M: Specjalny  |  B: Tryb [B]  |  "
            f"F: Ekran ({scr_lbl})  |  -/+: Głośność ({mute_lbl})  |  K: Wycisz"
        )
        _draw_fitted_text(surface, assets, 13, True, ctrl_line, COL_MUTED, SCREEN_W // 2, 666, SCREEN_W - 40, center=True)

    def draw_hud(self, surface, assets, player, level, enemies_left, muted, fullscreen, volume_pct=70):
        name_font = assets.get_font(19, bold=True)
        hud_font = assets.get_font(17, bold=True)
        small_font = assets.get_font(14, bold=True)

        title_str = f"{player.cfg['name']} ({player.cfg['role']})"
        money_str = f"MONEY: {player.money}"
        max_cd = player.cfg["special_cooldown"]
        ready_ratio = 1.0 - min(1.0, player.special_cd / max_cd)
        cd_lbl = "M: GOTOWE" if ready_ratio >= 0.99 else "M: ŁADUJE..."

        cd_x = max(246, 58 + hud_font.size(money_str)[0] + 24)
        cd_w = 152

        spec_lbl = ""
        spec_ratio = 0.0
        if player.has_special_mode:
            mode_name = player.special_cfg["name"]
            if player.is_special_active:
                dur = max(0.01, player.special_cfg["duration"])
                spec_lbl = f"{mode_name}: {player.special_mode_timer:.1f}s ({player.special_cfg['hud_tag']})"
                spec_ratio = min(1.0, player.special_mode_timer / dur)
            elif player.slow_timer > 0.0:
                spec_lbl = f"ZJAZD: 50% PRĘDKOŚCI ({player.slow_timer:.1f}s)"
                spec_ratio = min(1.0, player.slow_timer / 3.0)
            elif player.special_charge >= player.special_max_charge:
                spec_lbl = f"[B] {mode_name} GOTOWY!"
                spec_ratio = 1.0
            else:
                spec_lbl = f"[B] {mode_name}: {int(player.special_charge)}%"
                spec_ratio = player.special_charge / float(player.special_max_charge)

        panel_h = 156 if player.has_special_mode else 114
        panel_w = max(
            416,
            name_font.size(title_str)[0] + 32,
            cd_x + cd_w + 18 - 16,
            (small_font.size(spec_lbl)[0] + 36) if player.has_special_mode else 0,
        )
        panel = pygame.Rect(16, 14, panel_w, panel_h)
        bg_s = pygame.Surface((panel.w, panel.h), pygame.SRCALPHA)
        bg_s.fill((*COL_PANEL, 210))
        surface.blit(bg_s, panel.topleft)
        pygame.draw.rect(surface, COL_PANEL_BORDER, panel, 2, border_radius=10)

        _draw_text_shadow(surface, name_font, title_str, player.cfg["accent"], 28, 22)

        surface.blit(assets.icons["health_hud"], (28, 48))
        bar_x, bar_y, bar_w, bar_h = 58, 54, 224, 20
        pygame.draw.rect(surface, (28, 24, 28), (bar_x - 2, bar_y - 2, bar_w + 4, bar_h + 4), border_radius=4)
        hp_ratio = max(0.0, player.hp / float(player.max_hp))
        hp_col = COL_GREEN if hp_ratio > 0.45 else (COL_GOLD if hp_ratio > 0.22 else COL_RED)
        pygame.draw.rect(surface, hp_col, (bar_x, bar_y, int(bar_w * hp_ratio), bar_h), border_radius=3)
        _draw_text_shadow(surface, small_font, f"HEALTH: {player.hp}/{player.max_hp}", COL_WHITE, bar_x + 8, bar_y + 2)

        surface.blit(assets.icons["money_hud"], (28, 86))
        _draw_text_shadow(surface, hud_font, money_str, COL_GOLD, 58, 93)

        cd_y, cd_h = 96, 14
        pygame.draw.rect(surface, (26, 30, 38), (cd_x, cd_y, cd_w, cd_h), border_radius=4)
        cd_col = COL_CYAN if ready_ratio >= 0.99 else (88, 128, 168)
        pygame.draw.rect(surface, cd_col, (cd_x, cd_y, int(cd_w * ready_ratio), cd_h), border_radius=4)
        _draw_text_shadow(surface, small_font, cd_lbl, COL_WHITE, cd_x + 4, cd_y - 16)

        if player.has_special_mode:
            bx, by, bw, bh = 28, 144, panel.w - 24, 14
            aura_col = (255, 142, 48) if player.slow_timer > 0.0 and not player.is_special_active else player.special_cfg["aura_color"]
            lbl_col = aura_col if (player.is_special_active or spec_ratio >= 1.0 or player.slow_timer > 0.0) else COL_MUTED
            _draw_text_shadow(surface, small_font, spec_lbl, lbl_col, bx, by - 18)
            pygame.draw.rect(surface, (26, 30, 38), (bx, by, bw, bh), border_radius=4)
            dim_col = tuple(max(40, int(c * 0.68)) for c in aura_col)
            bar_col = aura_col if (player.is_special_active or spec_ratio >= 1.0 or player.slow_timer > 0.0) else dim_col
            if spec_ratio > 0:
                pygame.draw.rect(surface, bar_col, (bx, by, int(bw * spec_ratio), bh), border_radius=4)
            border_c = aura_col if (spec_ratio >= 1.0 or player.is_special_active) else COL_PANEL_BORDER
            pygame.draw.rect(surface, border_c, (bx, by, bw, bh), 1, border_radius=4)

        # Top-right objective & controls
        boss = level.boss
        is_plaza = level.level_id == "plaza"
        is_klub = level.level_id == "klub"
        is_kamil = getattr(boss, "is_kamil", False)
        if boss.active and boss.alive:
            if is_kamil:
                obj_txt = "FINAŁ: KAMIL DESTINY!"
            elif is_plaza and boss.is_prometheus:
                obj_txt = f"PROMETEUSZ: UNIKAJ OGNIA ({boss.prometheus_timer:.1f}s)!"
            elif is_plaza and getattr(boss, "prometheus_used", False):
                obj_txt = "DOBIJ MASUJA!"
            else:
                obj_txt = "WALKA Z BOSSEM!"
        elif not boss.alive:
            if is_kamil:
                obj_txt = "KAMIL DESTINY POKONANY!"
            else:
                obj_txt = "MASUJ POKONANY!" if is_plaza else "ORZEŁ POKONANY!"
        else:
            enemy_label = "PUNKI" if is_klub else ("WROGOWIE PLAŻY" if is_plaza else "STARE BABY")
            obj_txt = f"{enemy_label}: {enemies_left}  |  IDŹ W PRAWO"

        sound_state = "WYCISZ" if muted else f"{volume_pct}%"
        scr_state = "PEŁNY" if fullscreen else "OKNO"
        hint_txt = f"[P] Pauza  [F] {scr_state}  [-/+] Dźw:{sound_state}  [K] Wycisz"

        obj_w = max(328, small_font.size(obj_txt)[0] + 32, small_font.size(hint_txt)[0] + 32)
        obj_panel = pygame.Rect(SCREEN_W - obj_w - 16, 14, obj_w, 64)
        obj_s = pygame.Surface((obj_panel.w, obj_panel.h), pygame.SRCALPHA)
        obj_s.fill((*COL_PANEL, 200))
        surface.blit(obj_s, obj_panel.topleft)
        pygame.draw.rect(surface, COL_PANEL_BORDER, obj_panel, 2, border_radius=10)

        _draw_text_shadow(surface, small_font, obj_txt, COL_GOLD, obj_panel.x + 16, obj_panel.y + 10)
        _draw_text_shadow(surface, small_font, hint_txt, COL_MUTED, obj_panel.x + 16, obj_panel.y + 36)

        # Boss Health Bar
        if boss.active and boss.alive:
            if is_kamil:
                boss_title = "OSTATNI BOSS: KAMIL DESTINY"
                if boss.fury_ratio >= 0.15:
                    fury_pct = int(round((boss.tempo_mult - 1.0) * 100))
                    boss_title += f"  [FURIA MATURZYSTY: +{fury_pct}%]"
                ratio = max(0.0, boss.hp / float(boss.max_hp))
                bar_col = (228, 46, 54) if boss.fury_ratio < 0.55 else (255, 166, 38)
                border_col = COL_GOLD if boss.fury_ratio >= 0.34 else (228, 46, 54)
                val_txt = f"{boss.hp} / {boss.max_hp} HP"
            elif is_plaza:
                if boss.is_prometheus:
                    boss_title = f"MASUJ PROMETEUSZ — UNIKAJ OGNIA! ({boss.prometheus_timer:.1f}s)"
                    ratio = max(0.0, boss.prometheus_timer / 20.0)
                    bar_col = (255, 118, 28)
                    border_col = (255, 152, 48)
                    val_txt = f"PRZETRWAJ OGIEŃ: {boss.prometheus_timer:.1f} / 20.0 s"
                else:
                    boss_title = "BOSS MASUJ (DOBIJ GO!)" if getattr(boss, "prometheus_used", False) else "BOSS MASUJ (PLAŻOWY KRÓL NAMIOTU)"
                    ratio = max(0.0, boss.hp / float(boss.max_hp))
                    bar_col = (74, 152, 232)
                    border_col = COL_DENIM
                    val_txt = f"{boss.hp} / {boss.max_hp} HP"
            else:
                boss_title = "ORZEŁ UBRANY W JEANS"
                if boss.phase2:
                    boss_title += "  [ZIMNY LUT - WŚCIEKŁOŚĆ!]"
                ratio = max(0.0, boss.hp / float(boss.max_hp))
                bar_col = COL_DENIM if not boss.phase2 else (216, 68, 72)
                border_col = COL_DENIM
                val_txt = f"{boss.hp} / {boss.max_hp} HP"

            bw = max(620, hud_font.size(boss_title)[0] + 48)
            bh = 24
            bx = (SCREEN_W - bw) // 2
            by = SCREEN_H - 52
            box = pygame.Rect(bx - 12, by - 28, bw + 24, 60)
            bs = pygame.Surface((box.w, box.h), pygame.SRCALPHA)
            bs.fill((18, 22, 32, 220))
            surface.blit(bs, box.topleft)
            pygame.draw.rect(surface, border_col, box, 2, border_radius=8)

            _draw_text_shadow(surface, hud_font, boss_title, COL_GOLD, SCREEN_W // 2, by - 24, center=True)
            pygame.draw.rect(surface, (28, 30, 38), (bx, by, bw, bh), border_radius=5)
            pygame.draw.rect(surface, bar_col, (bx + 2, by + 2, int((bw - 4) * ratio), bh - 4), border_radius=4)
            _draw_text_shadow(surface, small_font, val_txt, COL_WHITE, SCREEN_W // 2, by + 3, center=True)

    def draw_overlay_screen(self, surface, assets, mode, player, level, enemies_defeated, elapsed_s, fullscreen, muted=False, volume_pct=70):
        ov = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        ov.fill((10, 14, 22, 195))
        surface.blit(ov, (0, 0))

        title_font = assets.get_font(52, bold=True)
        sub_font = assets.get_font(23, bold=True)
        info_font = assets.get_font(20, bold=True)

        if mode == "PAUSED":
            _draw_text_shadow(surface, title_font, "PAUZA", COL_GOLD, SCREEN_W // 2, 145, center=True)
            _draw_text_shadow(surface, sub_font, "[P] Wznów grę", COL_WHITE, SCREEN_W // 2, 236, center=True)
            fs_txt = "[F / F11] Przełącz na okno" if fullscreen else "[F / F11] Przełącz na pełny ekran"
            _draw_text_shadow(surface, sub_font, fs_txt, COL_CYAN, SCREEN_W // 2, 280, center=True)
            _draw_text_shadow(surface, sub_font, "[R] Zacznij poziom od nowa", COL_WHITE, SCREEN_W // 2, 324, center=True)
            _draw_text_shadow(surface, sub_font, "[C] Zmień postać / rozdział", COL_WHITE, SCREEN_W // 2, 368, center=True)
            _draw_text_shadow(surface, sub_font, "[ESC] Wyjdź do menu", COL_MUTED, SCREEN_W // 2, 412, center=True)
            self._draw_volume_widget(surface, assets, SCREEN_W // 2 - 118, 466, muted, volume_pct)
            _draw_text_shadow(surface, assets.get_font(15, bold=True), "[- / +] Zmień głośność   |   [K] Wycisz dźwięk", COL_MUTED, SCREEN_W // 2, 512, center=True)
            return

        is_plaza = level.level_id == "plaza"
        is_kamil = getattr(level.boss, "is_kamil", False)
        if mode == "VICTORY":
            _draw_text_shadow(surface, title_font, "ZWYCIĘSTWO!", COL_GOLD, SCREEN_W // 2, 120, center=True)
            if is_kamil:
                win_msg = "Kamil Destiny pokonany! Scena rockowa należy do ZSZOPY!"
            elif is_plaza:
                win_msg = "Boss Masuj pokonany! Plaża nad Bałtykiem uratowana!"
            else:
                win_msg = "Orzeł Ubrany w Jeans pokonany! Szopa uratowana!"
            _draw_fitted_text(surface, assets, 24, True, win_msg, COL_CYAN, SCREEN_W // 2, 190, SCREEN_W - 80, center=True)
        else:
            _draw_text_shadow(surface, title_font, "KONIEC GRY", COL_RED, SCREEN_W // 2, 125, center=True)
            lose_msg = f"{player.cfg['name']} padł ({level.cfg['short_name']})..."
            _draw_fitted_text(surface, assets, 24, True, lose_msg, COL_WHITE, SCREEN_W // 2, 195, SCREEN_W - 80, center=True)

        money_font = assets.get_font(34, bold=True)
        money_txt = money_font.render(f"MONEY: {player.money}", True, COL_GOLD)
        stat1 = f"Pokonani przeciwnicy: {enemies_defeated}"
        stat2 = f"Czas gry: {elapsed_s:.1f} s"
        row_w = assets.icons["money"].get_width() + 14 + money_txt.get_width()
        box_w = max(520, row_w + 64, info_font.size(stat1)[0] + 64)
        box = pygame.Rect(SCREEN_W // 2 - box_w // 2, 255, box_w, 192)
        pygame.draw.rect(surface, COL_PANEL, box, border_radius=12)
        pygame.draw.rect(surface, COL_GOLD, box, 3, border_radius=12)

        row_x = SCREEN_W // 2 - row_w // 2
        surface.blit(assets.icons["money"], (row_x, box.y + 24))
        _draw_text_shadow(surface, money_font, f"MONEY: {player.money}", COL_GOLD, row_x + assets.icons["money"].get_width() + 14, box.y + 30)
        _draw_text_shadow(surface, info_font, stat1, COL_WHITE, SCREEN_W // 2, box.y + 94, center=True)
        _draw_text_shadow(surface, info_font, stat2, COL_MUTED, SCREEN_W // 2, box.y + 134, center=True)

        if mode == "VICTORY" and level.level_id == "szopa" and not is_kamil:
            prompt = "[ENTER / N] Rozdział 2: Plaża nad Bałtykiem   |   [R] Powtórz   |   [C] Menu   |   [ESC] Wyjdź"
        elif mode == "VICTORY" and level.level_id == "plaza" and not is_kamil:
            prompt = "[ENTER / N] Rozdział 3: Klub Punkowy   |   [R] Powtórz   |   [C] Menu   |   [ESC] Wyjdź"
        else:
            prompt = "[ENTER / R] Zagraj ponownie   |   [C] Zmień postać   |   [F] Ekran   |   [ESC] Wyjdź"
        _draw_fitted_text(surface, assets, 21, True, prompt, COL_WHITE, SCREEN_W // 2, 515, SCREEN_W - 60, center=True)
