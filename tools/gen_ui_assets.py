#!/usr/bin/env python3
"""Procedural 1984 Casio CZ-101 Hardware Faceplate UI generator for CZboy.

Aesthetic:
  - Matte jet-charcoal Casio molded ABS deck with fine satin texture & recessed case bezel
  - Authentic 1984 Casio CZ-101 hairline technical schematic grid (DCO -> DCW -> DCA)
    with colour-coded flat Casio section pills (Aqua-Teal, Signal Coral-Orange, Warm Ivory, Silver)
  - Brushed-silver chamfered bezel framing a recessed backlit green-grey Casio LCD
    (2-line readout + live 8-waveform Phase Distortion vector scope + slim LCD meters)
  - Authentic CZ-101 printed 8-waveform reference legend right on the faceplate
  - Flat matte-black cylindrical CZ-style rotary dials (Row 1) + compact sculpted
    Casio CZ-101 mini-sliders with 0..99 hairline scales (Row 2)
"""
import json
import math
import os
import random
import sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIN_DIR = os.path.join(ROOT, "plugins", "phase", "skins")
MANIFEST = os.path.join(ROOT, "tools", "ui_manifest.json")

W, H = 1280, 628
SS = 2
FADER_W, FADER_H = 48, 144
WAVE_W, WAVE_H = 164, 76
DESKTOP_FADER_H = 200

# Purple & Green Industrial Palette (matching Johnny's hardware suite)
WHITE      = (224, 238, 232, 255)  # crisp mint-white
OFF_WHITE  = (168, 200, 184, 255)  # #A8C8B8
MUTED      = (114, 126, 134, 255)
DARK_INK   = (13, 14, 17, 255)     # #0D0E11

CZ_TEAL    = (52, 176, 114, 255)   # #34B072 — green primary accent
CZ_TEAL_HI = (112, 194, 150, 255)  # #70C296 — green highlight / pointers
CZ_CORAL   = (124, 90, 168, 255)   # #7C5AA8 — purple primary accent
CZ_CORAL_H = (164, 134, 204, 255)  # #A486CC — purple highlight / resonant waves
CZ_IVORY   = (216, 239, 228, 255)  # #D8EFE4 — mint-ivory secondary badge & DCA
CZ_SILVER  = (156, 166, 172, 255)
CZ_LINE    = (74, 78, 92, 255)
PURP_BAR   = (90, 62, 122, 255)    # #5A3E7A — purple header/divider
GRN_BAR    = (38, 94, 72, 255)     # #265E48 — green header bar

# Brushed-Silver Framed Backlit Green-Grey LCD
LCD_BG     = (146, 176, 136, 255)
LCD_INK    = (14, 28, 20, 255)
LCD_DIM    = (42, 68, 52, 235)
LCD_GHOST  = (122, 152, 116, 255)


def load_font(px, bold=True):
    candidates = (
        ["/System/Library/Fonts/HelveticaNeue.ttc", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"]
        if bold else
        ["/System/Library/Fonts/HelveticaNeue.ttc", "/System/Library/Fonts/Supplemental/Arial.ttf"]
    )
    for p in candidates:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, int(px), index=1 if (p.endswith(".ttc") and bold) else 0)
            except Exception:
                try:
                    return ImageFont.truetype(p, int(px))
                except Exception:
                    pass
    return ImageFont.load_default(size=int(px))


def draw_text(img, text, x, y, size_px, fill=WHITE, align="center", bold=True, track=0.05):
    font = load_font(size_px * SS, bold=bold)
    tmp = Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    tdr = ImageDraw.Draw(tmp)
    chars = list(text)
    widths = []
    for ch in chars:
        bb = tdr.textbbox((0, 0), ch, font=font)
        widths.append(bb[2] - bb[0])
    pad_tr = int(round(size_px * SS * track))
    total_w = sum(widths) + pad_tr * max(0, len(chars) - 1)
    if align == "center":
        cx = x - total_w / 2.0
    elif align == "right":
        cx = x - total_w
    else:
        cx = x
    cy = y - (size_px * SS) * 0.56
    dr = ImageDraw.Draw(img)
    for ch, cw in zip(chars, widths):
        dr.text((cx, cy), ch, font=font, fill=fill)
        cx += cw + pad_tr


def eval_cz_wave(widx, phase01, dcw=0.86):
    """Evaluate exact CrispyZebra Phase Distortion waveform at phase01 in [0, 1)."""
    local_phase = int(phase01 * 65535.0)
    dcw16 = int(dcw * 64200.0)
    rez16 = int(dcw * 56000.0)

    def cos_inv(p16):
        return -math.cos(2.0 * math.pi * (p16 & 0xFFFF) / 65536.0)

    if widx == 0:  # SAW
        xp = 32768 + ((dcw16 * 32767) >> 16)
        pd = (local_phase * 32768) // max(1, xp) if local_phase < xp else 32768 + ((local_phase - xp) * 32767) // max(1, 65535 - xp)
        return cos_inv(pd)
    elif widx == 1:  # SQUARE
        xp = max(64, 32768 - ((dcw16 * 31600) >> 16))
        if local_phase < xp:
            pd = (local_phase * 32768) // xp
        elif local_phase < 32768:
            pd = 32768
        elif local_phase < 32768 + xp:
            pd = 32768 + ((local_phase - 32768) * 32767) // xp
        else:
            pd = 65535
        return cos_inv(pd)
    elif widx == 2:  # PULSE
        xp = max(128, 65535 - ((dcw16 * 63800) >> 16))
        pd = (local_phase * 65535) // xp if local_phase < xp else 65535
        return cos_inv(pd)
    elif widx == 3:  # DOUBLE SINE
        xp = 65535 - ((dcw16 * 54000) >> 16)
        if local_phase < xp:
            pd = (local_phase * 65535) // max(1, xp)
        else:
            pd = ((local_phase - xp) * 65535) // max(1, 65535 - xp)
        return cos_inv(pd)
    elif widx == 4:  # SAW-PULSE
        xp = 65535 - ((dcw16 * 32767) >> 16)
        t_pk = 32768 + ((dcw16 * 30500) >> 16)
        pk = max(1, (xp * t_pk) >> 16)
        if local_phase < xp:
            pd = (local_phase * 32768) // pk if local_phase < pk else 32768 + ((local_phase - pk) * 32767) // max(1, xp - pk)
        else:
            pd = 65535
        return cos_inv(pd)
    else:  # REZ SAW (5), REZ TRI (6), REZ TRAP (7) — real Casio unipolar (1-cos)*window
        res_p = (local_phase + ((local_phase * rez16 * 10) >> 16)) & 0xFFFF
        core_uni = (1.0 + cos_inv(res_p)) * 0.5
        if widx == 5:
            win = (65535 - local_phase) / 65535.0
            return max(-1.0, min(1.0, (core_uni * win - 0.25) * 1.9))
        elif widx == 6:
            win = (local_phase * 2 if local_phase < 32768 else (65535 - local_phase) * 2) / 65535.0
            return max(-1.0, min(1.0, (core_uni * win - 0.25) * 1.9))
        else:
            if local_phase < 16384:
                win = (local_phase * 4) / 65535.0
            elif local_phase > 49152:
                win = ((65535 - local_phase) * 4) / 65535.0
            else:
                win = 1.0
            return max(-1.0, min(1.0, (core_uni * win - 0.375) * 1.65))


def make_cz101_chassis(seed=101):
    """Authentic 1984 Casio CZ-101 flat matte jet-charcoal molded ABS console body."""
    w, h = W * SS, H * SS
    rng = random.Random(seed)
    base = Image.new("RGBA", (w, h), (13, 14, 17, 255))
    dr = ImageDraw.Draw(base)

    # Subtle matte dark-chassis top-edge falloff (#0D0E11)
    for y in range(h):
        t = y / float(h)
        d = int(round(4.0 * (1.0 - t * 1.15)))
        c = (max(10, 13 + d), max(11, 14 + d), max(14, 17 + d), 255)
        dr.line([(0, y), (w, y)], fill=c)

    # Fine molded ABS micro-grain
    grain = Image.new("RGBA", (w // 2, h // 2), (0, 0, 0, 0))
    px = grain.load()
    for gy in range(h // 2):
        for gx in range(w // 2):
            v = rng.randint(-4, 4)
            if v > 0:
                px[gx, gy] = (230, 234, 238, v * 2)
            elif v < 0:
                px[gx, gy] = (4, 6, 8, -v * 2)
    grain = grain.resize((w, h), Image.NEAREST)
    base = Image.alpha_composite(base, grain)
    dr = ImageDraw.Draw(base)

    # Recessed matte outer casing bevel
    dr.rectangle([0, 0, w - 1, 5 * SS], fill=(28, 30, 36, 255))
    dr.rectangle([0, h - 5 * SS, w - 1, h - 1], fill=(8, 9, 11, 255))
    dr.rectangle([0, 0, 5 * SS, h - 1], fill=(22, 24, 29, 255))
    dr.rectangle([w - 5 * SS, 0, w - 1, h - 1], fill=(10, 11, 14, 255))

    # Crisp top fascia separator rules (silver + purple #5A3E7A + green #34B072)
    dr.rectangle([10 * SS, 8 * SS, w - 10 * SS, 118 * SS], fill=(16, 17, 21, 255))
    dr.line([(10 * SS, 118 * SS), (w - 10 * SS, 118 * SS)], fill=(136, 146, 154, 200), width=SS)
    dr.line([(10 * SS, 121 * SS), (w - 10 * SS, 121 * SS)], fill=(90, 62, 122, 235), width=int(1.5 * SS))
    dr.line([(10 * SS, 124 * SS), (w - 10 * SS, 124 * SS)], fill=(52, 176, 114, 205), width=SS)

    return base


def draw_silver_cz_lcd(img, x, y, w, h):
    """Authentic 1984 Casio CZ-101 brushed-silver plastic bezel + green-grey LCD."""
    dr = ImageDraw.Draw(img)
    x0, y0, x1, y1 = int(x * SS), int(y * SS), int((x + w) * SS), int((y + h) * SS)

    # Outer recessed black shadow slot
    dr.rounded_rectangle([x0 - 6 * SS, y0 - 6 * SS, x1 + 6 * SS, y1 + 6 * SS],
                         radius=5 * SS, fill=(10, 12, 14, 255))
    # Brushed-silver chamfered Casio LCD bezel
    dr.rounded_rectangle([x0 - 4 * SS, y0 - 4 * SS, x1 + 4 * SS, y1 + 4 * SS],
                         radius=4 * SS, fill=(168, 174, 180, 255), outline=(210, 216, 222, 255), width=SS)
    dr.rounded_rectangle([x0 - 2 * SS, y0 - 2 * SS, x1 + 2 * SS, y1 + 2 * SS],
                         radius=3 * SS, fill=(96, 102, 108, 255))

    # Green-grey LCD glass surface
    lw, lh = x1 - x0, y1 - y0
    lcd = Image.new("RGBA", (lw, lh), LCD_BG)
    ldr = ImageDraw.Draw(lcd)
    for yy in range(lh):
        t = yy / float(max(1, lh - 1))
        d = int(round(9 * (1.0 - abs(t - 0.30) * 1.45)))
        ldr.line([(0, yy), (lw, yy)], fill=(
            max(100, min(180, LCD_BG[0] + d)),
            max(120, min(200, LCD_BG[1] + d)),
            max(80,  min(150, LCD_BG[2] + d)),
            255,
        ))
    # Inner bezel glass shadow
    ldr.rectangle([0, 0, lw - 1, 3 * SS], fill=(72, 92, 62, 150))
    ldr.rectangle([0, 0, 3 * SS, lh - 1], fill=(72, 92, 62, 120))
    # Crisp 2-line Casio LCD separator on left readout half + vertical divider before scope
    div_x = 266 * SS
    ldr.line([(10 * SS, lh // 2), (div_x - 10 * SS, lh // 2)], fill=(96, 118, 82, 150), width=SS)
    ldr.line([(div_x, 6 * SS), (div_x, lh - 6 * SS)], fill=(78, 100, 66, 180), width=SS)
    img.alpha_composite(lcd, (x0, y0))

    dr = ImageDraw.Draw(img)
    dr.rectangle([x0, y0, x1, y1], outline=(28, 38, 28, 220), width=SS)


def draw_waveform_legend_chart(img, x, y, w, h):
    """Authentic Casio CZ-101 printed 8-waveform silkscreen reference chart on the faceplate."""
    dr = ImageDraw.Draw(img)
    x0, y0, x1, y1 = int(x * SS), int(y * SS), int((x + w) * SS), int((y + h) * SS)
    dr.rounded_rectangle([x0, y0, x1, y1], radius=3 * SS, fill=(17, 20, 24, 255), outline=CZ_LINE, width=SS)
    labels = ["SAW", "SQR", "PLS", "DSIN", "S-PL", "RZ-S", "RZ-T", "RZ-P"]
    cw = (w - 14) / 4.0
    ch = (h - 4) / 2.0
    for idx, lbl in enumerate(labels):
        col = idx % 4
        row = idx // 4
        cx = x + 7 + col * cw
        cy = y + 2 + row * ch
        # Draw tiny crisp silkscreen waveform glyph
        gx0 = (cx + 6) * SS
        gx1 = (cx + cw - 6) * SS
        gy_mid = (cy + 14) * SS
        gh = 8.0 * SS
        pts = []
        for s in range(36):
            t = s / 35.0
            v = eval_cz_wave(idx, t, dcw=0.80)
            pts.append((gx0 + t * (gx1 - gx0), gy_mid - v * gh))
        line_col = CZ_CORAL_H if idx >= 5 else CZ_TEAL_HI
        dr.line(pts, fill=line_col, width=int(1.25 * SS))
        draw_text(img, lbl, (cx + cw / 2) * SS, (cy + 28) * SS, 22, fill=OFF_WHITE, align="center", bold=True, track=0.04)


def draw_cz101_header(img, page_tag):
    """Draw the iconic 1984 Casio CZ-101 header: nameplate + silver LCD + waveform legend."""
    dr = ImageDraw.Draw(img)

    # Left: Bold flat 1980s-style PHASE logotype
    draw_text(img, "PH", 28 * SS, 36 * SS, 33, fill=WHITE, align="left", bold=True, track=0.02)
    draw_text(img, "ASE", 74 * SS, 36 * SS, 33, fill=CZ_TEAL_HI, align="left", bold=True, track=0.02)

    # Purple and green rules under the nameplate.
    dr.rectangle([28 * SS, 57 * SS, 316 * SS, 60 * SS], fill=CZ_TEAL)
    dr.rectangle([28 * SS, 62 * SS, 224 * SS, 64 * SS], fill=CZ_CORAL)
    draw_text(img, page_tag, 28 * SS, 86 * SS, 22, fill=OFF_WHITE, align="left", bold=True, track=0.02)

    # The two status lines, scope and stereo meters share a silver LCD.
    draw_silver_cz_lcd(img, 344, 18, 538, 88)
    draw_text(img, "L", 834 * SS, 94 * SS, 22, fill=LCD_INK, align="center", bold=True)
    draw_text(img, "R", 862 * SS, 94 * SS, 22, fill=LCD_INK, align="center", bold=True)

    # Right: Authentic CZ-101 Waveform Table printed on faceplate (x=904..1254, y=16..108)
    draw_waveform_legend_chart(img, 904, 16, 350, 92)


def draw_cz_schematic_box(img, x, y, w, h, title, accent, bank):
    """Draw a faceplate section and its Q-Link bank heading."""
    dr = ImageDraw.Draw(img)
    x0, y0, x1, y1 = (n * SS for n in (x, y, x + w, y + h))
    dr.rounded_rectangle([x0, y0 + 10 * SS, x1, y1], radius=4 * SS,
                         fill=(20, 21, 25, 255), outline=CZ_LINE, width=SS)
    dr.line([(x0 + 4 * SS, y0 + 10 * SS), (x1 - 4 * SS, y0 + 10 * SS)],
            fill=accent, width=2 * SS)

    left = x0 + 14 * SS
    right = left + 194 * SS
    dr.rectangle([left, y0, right, y0 + 29 * SS], fill=accent)
    ink = WHITE if accent == CZ_CORAL else DARK_INK
    draw_text(img, title, (left + right) / 2, y0 + 14 * SS, 22, fill=ink, track=0.02)

    right = x1 - 12 * SS
    dr.rectangle([right - 100 * SS, y0, right, y0 + 28 * SS], fill=(20, 21, 25, 255))
    draw_text(img, f"BANK {bank}", right - 50 * SS, y0 + 14 * SS, 22, fill=OFF_WHITE, track=0.02)


def draw_signal_arrow(img, x0, x1, y, accent=CZ_TEAL_HI):
    """Draw a crisp Casio schematic signal-flow arrow connecting blocks."""
    dr = ImageDraw.Draw(img)
    yy = int(y * SS)
    xa, xb = int(x0 * SS), int(x1 * SS)
    dr.line([(xa, yy), (xb - 6 * SS, yy)], fill=accent, width=int(2.0 * SS))
    dr.polygon([(xb, yy), (xb - 9 * SS, yy - 5 * SS), (xb - 9 * SS, yy + 5 * SS)], fill=accent)


def draw_dial_scale(img, dr, cx, cy, radius, label, ticks, start_deg, end_deg, accent, bipolar):
    cx_s, cy_s = cx * SS, cy * SS

    def point(angle, r):
        a = math.radians(angle - 90.0)
        return (cx_s + r * SS * math.cos(a), cy_s + r * SS * math.sin(a))

    for i in range(ticks):
        angle = start_deg + i / (ticks - 1) * (end_deg - start_deg)
        major = i in (0, ticks // 2, ticks - 1)
        colour = accent if bipolar and i == ticks // 2 else (OFF_WHITE if major else accent)
        dr.line([point(angle, radius + 5), point(angle, radius + (11 if major else 8))],
                fill=colour, width=(2 if major else 1) * SS)

    draw_text(img, label, cx_s, (cy + 62) * SS, 22, fill=WHITE, track=0.012)


def draw_mini_slider_scale(img, dr, cx, cy, fw, fh, label, bipolar, accent):
    """Draw unobstructed scale marks beside the slider and its larger caption."""
    xl = (cx - fw * 0.48) * SS
    xr = (cx + fw * 0.48) * SS
    for i in range(9):
        yy = (cy + fh * 0.39 * (1 - i / 4.0)) * SS
        major = i in (0, 4, 8)
        length = (9 if major else 5) * SS
        colour = accent if i == (4 if bipolar else 8) else (OFF_WHITE if major else MUTED)
        dr.line([(xl - length, yy), (xl - 2 * SS, yy)], fill=colour, width=SS)
        dr.line([(xr + 2 * SS, yy), (xr + length, yy)], fill=colour, width=SS)

    draw_text(img, label, cx * SS, (cy + fh / 2 + 17) * SS, 22, fill=WHITE, track=0.012)


def make_flat_cz_dial(filename, sz, frames, indicator_rgb, start_deg=-135, end_deg=135):
    """Render 4x-supersampled flat matte-black Casio CZ-style cylindrical rotary dial."""
    os_f = 4
    s = sz * os_f
    strip = Image.new("RGBA", (sz, sz * frames), (0, 0, 0, 0))
    cx = cy = s / 2.0
    r_outer = s * 0.43
    r_top   = s * 0.36

    for fi in range(frames):
        u = fi / float(max(1, frames - 1))
        deg = start_deg + u * (end_deg - start_deg)
        rad = math.radians(deg - 90.0)

        im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)

        # Clean low-profile contact shadow
        sh = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        sdr = ImageDraw.Draw(sh)
        sdr.ellipse([cx - r_outer, cy - r_outer + 3.5 * os_f, cx + r_outer, cy + r_outer + 3.5 * os_f],
                    fill=(0, 0, 0, 155))
        sh = sh.filter(ImageFilter.GaussianBlur(radius=2.2 * os_f))
        im = Image.alpha_composite(im, sh)
        dr = ImageDraw.Draw(im)

        # Matte-black cylindrical skirt + subtle precision rim
        dr.ellipse([cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer],
                   fill=(24, 27, 31, 255), outline=(66, 72, 80, 255), width=int(1.6 * os_f))

        # Ultra-fine Casio micro-knurling ticks around bevel
        for fl in range(36):
            a = rad + fl * (2.0 * math.pi / 36.0)
            p0 = (cx + (r_top + 1 * os_f) * math.cos(a), cy + (r_top + 1 * os_f) * math.sin(a))
            p1 = (cx + (r_outer - 1.5 * os_f) * math.cos(a), cy + (r_outer - 1.5 * os_f) * math.sin(a))
            dr.line([p0, p1], fill=(42, 46, 52, 190), width=os_f)

        # Flat matte-black machined top disc (completely flat, no dome cap!)
        dr.ellipse([cx - r_top, cy - r_top, cx + r_top, cy + r_top],
                   fill=(32, 36, 41, 255), outline=(56, 62, 68, 255), width=os_f)
        # Subtle top chamfer light arc
        dr.arc([cx - r_top + os_f, cy - r_top + os_f, cx + r_top - os_f, cy + r_top - os_f],
               start=210, end=330, fill=(84, 92, 100, 140), width=int(1.4 * os_f))
        # Subtle recessed inner lathe ring
        r_mid = r_top * 0.62
        dr.ellipse([cx - r_mid, cy - r_mid, cx + r_mid, cy + r_mid],
                   outline=(22, 25, 29, 180), width=os_f)

        # Crisp recessed coloured Casio pointer bar flush with the flat top
        ir, ig, ib = indicator_rgb
        p_in  = (cx + (r_top * 0.24) * math.cos(rad), cy + (r_top * 0.24) * math.sin(rad))
        p_out = (cx + (r_top - 1.5 * os_f) * math.cos(rad), cy + (r_top - 1.5 * os_f) * math.sin(rad))
        dr.line([p_in, p_out], fill=(10, 12, 14, 220), width=int(5.0 * os_f))
        dr.line([p_in, p_out], fill=(ir, ig, ib, 255), width=int(3.2 * os_f))

        fr = im.resize((sz, sz), Image.LANCZOS)
        strip.paste(fr, (0, fi * sz))

    strip.save(os.path.join(SKIN_DIR, filename))


def make_cz_mini_slider(filename, fw, fh, frames, stripe_rgb):
    """Render 4x-supersampled compact 1984 Casio CZ-101 vertical mini-slider filmstrip."""
    os_f = 4
    w, h = fw * os_f, fh * os_f
    strip = Image.new("RGBA", (fw, fh * frames), (0, 0, 0, 0))
    cx = w / 2.0
    slot_w = 4.2 * os_f
    pad_y = 14 * os_f
    travel = h - 2 * pad_y
    cap_w = fw * 0.78 * os_f
    cap_h = 20.0 * os_f

    sr, sg, sb = stripe_rgb

    for fi in range(frames):
        u = fi / float(max(1, frames - 1))
        ky = h - pad_y - u * travel

        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)

        # Recessed Casio rectangular channel housing
        dr.rectangle([cx - slot_w - 3 * os_f, pad_y - 6 * os_f, cx + slot_w + 3 * os_f, h - pad_y + 6 * os_f],
                     fill=(13, 15, 18, 255), outline=(52, 57, 64, 255), width=os_f)
        # Inner slider slot
        dr.rectangle([cx - 2.2 * os_f, pad_y - 2 * os_f, cx + 2.2 * os_f, h - pad_y + 2 * os_f],
                     fill=(6, 7, 9, 255))
        # Subtle active level line inside slot
        dr.rectangle([cx - 1.6 * os_f, ky, cx + 1.6 * os_f, h - pad_y + 1 * os_f], fill=(sr, sg, sb, 165))

        # Crisp shadow behind compact rectangular Casio slider thumb
        sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        sdr = ImageDraw.Draw(sh)
        sdr.rectangle([cx - cap_w / 2, ky - cap_h / 2 + 2.5 * os_f,
                       cx + cap_w / 2, ky + cap_h / 2 + 2.5 * os_f], fill=(0, 0, 0, 175))
        sh = sh.filter(ImageFilter.GaussianBlur(radius=1.8 * os_f))
        im = Image.alpha_composite(im, sh)
        dr = ImageDraw.Draw(im)

        # Authentic flat matte-black Casio CZ-101 rectangular slider thumb with grip ridges
        x0, y0, x1, y1 = cx - cap_w / 2, ky - cap_h / 2, cx + cap_w / 2, ky + cap_h / 2
        dr.rounded_rectangle([x0, y0, x1, y1], radius=2 * os_f,
                             fill=(34, 38, 43, 255), outline=(78, 84, 92, 255), width=os_f)
        # Top/bottom moulded bevel ridges (classic Casio slider feel)
        dr.rectangle([x0 + 2 * os_f, y0 + 2 * os_f, x1 - 2 * os_f, y0 + 5.2 * os_f], fill=(56, 62, 70, 255))
        dr.rectangle([x0 + 2 * os_f, y1 - 5.2 * os_f, x1 - 2 * os_f, y1 - 2 * os_f], fill=(22, 25, 29, 255))
        # Razor-sharp recessed coloured Casio centre index bar
        dr.rectangle([x0 + 2 * os_f, ky - 2.0 * os_f, x1 - 2 * os_f, ky + 2.0 * os_f], fill=(sr, sg, sb, 255))

        fr = im.resize((fw, fh), Image.LANCZOS)
        strip.paste(fr, (0, fi * fh))

    strip.save(os.path.join(SKIN_DIR, filename))


def make_wave_lcd_strip(filename, w, h):
    """Render compact 8-frame Casio LCD Phase Distortion waveform scope inside the silver LCD."""
    names = ["SAW", "SQR", "PLS", "DBL SINE", "SAW PULSE", "REZ SAW", "REZ TRI", "REZ TRAP"]
    strip = Image.new("RGBA", (w, h * 8), (0, 0, 0, 0))
    for wi, title in enumerate(names):
        im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)

        draw_text(im, title, 8 * SS, 14 * SS, 22, fill=LCD_INK, align="left", bold=True, track=0.06)
        gx0, gy0, gx1, gy1 = 6 * SS, 29 * SS, (w - 6) * SS, (h - 6) * SS
        dr.rectangle([gx0, gy0, gx1, gy1], outline=(76, 98, 64, 175), width=SS)
        mid_y = (gy0 + gy1) / 2.0
        dr.line([(gx0 + 2 * SS, mid_y), (gx1 - 2 * SS, mid_y)], fill=(96, 118, 82, 140), width=SS)

        pts = []
        gw = gx1 - gx0 - 6 * SS
        gh = (gy1 - gy0) * 0.40
        for i in range(160):
            t = i / 159.0
            v = eval_cz_wave(wi, (t * 2.0) % 1.0, dcw=0.84)
            pts.append((gx0 + 3 * SS + t * gw, mid_y - v * gh))
        dr.line(pts, fill=LCD_INK, width=int(2.0 * SS), joint="curve")

        fr = im.resize((w, h), Image.LANCZOS)
        strip.paste(fr, (0, wi * h))

    strip.save(os.path.join(SKIN_DIR, filename))


def make_meter_lcd_strip(filename, w=20, h=62):
    """Render slim 8-frame Casio LCD bargraph level meter (0..7 segments)."""
    strip = Image.new("RGBA", (w, h * 8), (0, 0, 0, 0))
    for lvl in range(8):
        im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        seg_h = 4.8 * SS
        gap = 2.5 * SS
        y_bot = (h - 3) * SS
        for s in range(7):
            y1 = y_bot - s * (seg_h + gap)
            y0 = y1 - seg_h
            col = ((156, 36, 28, 255) if s == 6 else LCD_INK) if s < lvl else LCD_GHOST
            dr.rectangle([2 * SS, y0, (w - 2) * SS, y1], fill=col)
        fr = im.resize((w, h), Image.LANCZOS)
        strip.paste(fr, (0, lvl * h))
    strip.save(os.path.join(SKIN_DIR, filename))


def build_page1():
    img = make_cz101_chassis(seed=101)
    draw_cz101_header(img, "VOICE & ENVELOPES")
    dr = ImageDraw.Draw(img)

    # 2x2 Casio CZ-101 Technical Schematic Grid (Row 1 = Flat CZ Dials, Row 2 = Casio Mini-Sliders)
    draw_cz_schematic_box(img, 26,  136, 590, 224, "DCO 1", CZ_TEAL, 1)
    draw_cz_schematic_box(img, 664, 136, 590, 224, "DCW & OUT", CZ_CORAL, 2)
    draw_cz_schematic_box(img, 26,  374, 590, 234, "DCW EG", CZ_CORAL, 3)
    draw_cz_schematic_box(img, 664, 374, 590, 234, "DCA EG", CZ_IVORY, 4)

    # Signal-flow arrow between DCO 1 -> DCW & OUT
    draw_signal_arrow(img, 622, 658, 254, accent=CZ_TEAL_HI)

    y_row1 = 254
    dials_spec = [
        # Bank 1: DCO 1 (4 flat matte-black CZ dials in one wide row)
        (1, "line_mode",  104, y_row1, 66, "dial_cz_teal_4way.png",  4, "LINE MODE", "choice", -75, 75, CZ_TEAL_HI),
        (2, "l1_wave1",   250, y_row1, 66, "dial_cz_teal_8way.png",  8, "WAVE 1",    "choice", -135, 135, CZ_TEAL_HI),
        (3, "l1_wave2",   396, y_row1, 66, "dial_cz_teal_9way.png",  9, "WAVE 2",    "choice", -140, 140, CZ_TEAL_HI),
        (4, "mod_mode",   542, y_row1, 66, "dial_cz_coral_4way.png", 4, "MOD MODE","choice", -75, 75, CZ_CORAL_H),

        # Bank 2: DCW TIMBRE & MASTER (4 flat matte-black CZ dials)
        (5,  "dcw_timbre", 742, y_row1, 72, "dial_cz_coral_hero.png", 65, "TIMBRE",     "pot", -135, 135, CZ_CORAL_H),
        (15, "dcw_env",    888, y_row1, 66, "dial_cz_coral_pot.png",  65, "DCW ENV",    "pot", -135, 135, CZ_CORAL_H),
        (14, "chorus",    1034, y_row1, 66, "dial_cz_teal_pot.png",   65, "CHORUS",     "pot", -135, 135, CZ_TEAL_HI),
        (0,  "volume",    1180, y_row1, 70, "dial_cz_white_hero.png", 65, "VOLUME",     "pot", -135, 135, WHITE),
    ]

    # Row 2: Compact Casio CZ-101 Mini-Sliders (DCW EG & DCA EG)
    y_row2 = 500
    fw, fh = FADER_W, FADER_H
    sliders_spec = [
        # Bank 3: DCW ENVELOPE
        (6,  "dcw_att", 110, y_row2, fw, fh, "slider_cz_coral.png", 65, "ATTACK", False, CZ_CORAL_H),
        (7,  "dcw_dec", 252, y_row2, fw, fh, "slider_cz_coral.png", 65, "DECAY", False, CZ_CORAL_H),
        (8,  "dcw_sus", 394, y_row2, fw, fh, "slider_cz_coral.png", 65, "SUSTAIN",    False, CZ_CORAL_H),
        (13, "dcw_rel", 536, y_row2, fw, fh, "slider_cz_coral.png", 65, "RELEASE",  False, CZ_CORAL_H),

        # Bank 4: DCA ENVELOPE
        (9,  "dca_att",  748, y_row2, fw, fh, "slider_cz_ivory.png", 65, "ATTACK", False, CZ_IVORY),
        (10, "dca_dec",  890, y_row2, fw, fh, "slider_cz_ivory.png", 65, "DECAY", False, CZ_IVORY),
        (11, "dca_sus", 1032, y_row2, fw, fh, "slider_cz_ivory.png", 65, "SUSTAIN",    False, CZ_IVORY),
        (12, "dca_rel", 1174, y_row2, fw, fh, "slider_cz_ivory.png", 65, "RELEASE",  False, CZ_IVORY),
    ]

    knobs = []
    for pidx, kid, cx, cy, sz, strip, frames, lbl, kind, a0, a1, acc in dials_spec:
        draw_dial_scale(img, dr, cx, cy, sz * 0.43, lbl, frames if kind == "choice" else 11,
                        a0, a1, acc, kind == "bipolar")
        knobs.append({
            "param": pidx, "id": kid, "cx": cx, "cy": cy, "w": sz, "h": sz,
            "strip": strip, "frames": frames, "bipolar": (kind == "bipolar"),
        })

    for pidx, kid, cx, cy, fw_, fh_, strip, frames, lbl, bip, acc in sliders_spec:
        draw_mini_slider_scale(img, dr, cx, cy, fw_, fh_, lbl, bip, acc)
        knobs.append({
            "param": pidx, "id": kid, "cx": cx, "cy": cy, "w": fw_, "h": fh_,
            "strip": strip, "frames": frames, "bipolar": bip,
        })

    strips = [
        {"param": 2,  "id": "wave_lcd_p1", "cx": 729, "cy": 61, "w": WAVE_W, "h": WAVE_H, "strip": "wave_lcd_8.png",  "frames": 8},
        {"param": 32, "id": "meter_l_p1",  "cx": 834, "cy": 51, "w": 20,  "h": 54, "strip": "meter_lcd_8.png", "frames": 8},
        {"param": 33, "id": "meter_r_p1",  "cx": 862, "cy": 51, "w": 20,  "h": 54, "strip": "meter_lcd_8.png", "frames": 8},
    ]

    labels = [
        {"param": 34, "id": "stat_info_p1", "x": 355, "y": 24, "w": 291, "h": 34, "size": 22, "color": "ff162418"},
        {"param": 35, "id": "stat_wave_p1", "x": 355, "y": 65, "w": 291, "h": 34, "size": 22, "color": "ff162418"},
    ]

    out = img.resize((W, H), Image.LANCZOS).convert("RGB")
    out.save(os.path.join(SKIN_DIR, "bg_phase.png"))
    return {"knobs": knobs, "strips": strips, "labels": labels}


def build_page2():
    img = make_cz101_chassis(seed=102)
    draw_cz101_header(img, "LINE 2 / MODULATION")
    dr = ImageDraw.Draw(img)

    draw_cz_schematic_box(img, 26,  136, 590, 224, "DCO 2", CZ_TEAL, 1)
    draw_cz_schematic_box(img, 664, 136, 590, 224, "PITCH / MODE", CZ_CORAL, 2)
    draw_cz_schematic_box(img, 26,  374, 590, 234, "LINE 2 MIX", CZ_IVORY, 3)
    draw_cz_schematic_box(img, 664, 374, 590, 234, "VIB & SPACE", CZ_TEAL, 4)

    draw_signal_arrow(img, 622, 658, 254, accent=CZ_CORAL_H)

    y_row1 = 254
    dials_spec = [
        # Bank 1: DCO 2 (4 flat matte-black CZ dials)
        (16, "l2_wave1",  104, y_row1, 66, "dial_cz_teal_8way.png",  8,  "L2 WAVE 1", "choice", -135, 135, CZ_TEAL_HI),
        (17, "l2_wave2",  250, y_row1, 66, "dial_cz_teal_9way.png",  9,  "L2 WAVE 2", "choice", -140, 140, CZ_TEAL_HI),
        (18, "l2_oct",    396, y_row1, 66, "dial_cz_teal_5way.png",  5,  "L2 OCTAVE", "choice", -100, 100, CZ_TEAL_HI),
        (19, "l2_semi",   542, y_row1, 66, "dial_cz_white_pot.png",  65, "L2 SEMI",   "bipolar", -135, 135, CZ_TEAL_HI),

        # Bank 2: VOICE & PITCH EG (4 flat matte-black CZ dials)
        (28, "voice_mode", 742, y_row1, 66, "dial_cz_teal_3way.png",  3,  "VOICE MODE", "choice", -65, 65, CZ_TEAL_HI),
        (20, "l2_fine",    888, y_row1, 66, "dial_cz_white_pot.png",  65, "L2 FINE",    "bipolar", -135, 135, CZ_TEAL_HI),
        (24, "pitch_env", 1034, y_row1, 66, "dial_cz_coral_pot.png",  65, "PITCH ENV",  "pot", -135, 135, CZ_CORAL_H),
        (25, "pitch_dec", 1180, y_row1, 66, "dial_cz_coral_pot.png",  65, "PITCH DEC",  "pot", -135, 135, CZ_CORAL_H),
    ]

    # Row 2: Compact Casio CZ-101 Mini-Sliders (LINE 2 LAYER & VIBRATO / TOUCH)
    y_row2 = 500
    fw, fh = FADER_W, FADER_H
    sliders_spec = [
        # Bank 3: LINE 2 MIX & LAYER
        (21, "l2_mix",     110, y_row2, fw, fh, "slider_cz_teal.png",  65, "L2 MIX",    False, CZ_TEAL_HI),
        (22, "l2_dcw",     252, y_row2, fw, fh, "slider_cz_coral.png", 65, "L2 DCW",    False, CZ_CORAL_H),
        (23, "l2_env_ofs", 394, y_row2, fw, fh, "slider_cz_ivory.png", 65, "L2 ENV OFS", True,  CZ_IVORY),
        (29, "glide",      536, y_row2, fw, fh, "slider_cz_teal.png",  65, "GLIDE",  False, CZ_TEAL_HI),

        # Bank 4: VIBRATO & AMBIENT SPACE FX
        (26, "vib_rate",     748, y_row2, fw, fh, "slider_cz_ivory.png", 65, "VIB RATE",    False, CZ_IVORY),
        (27, "vib_depth",    890, y_row2, fw, fh, "slider_cz_ivory.png", 65, "VIB DEPTH",    False, CZ_IVORY),
        (30, "space_send",  1032, y_row2, fw, fh, "slider_cz_coral.png", 65, "SEND",       False, CZ_CORAL_H),
        (31, "space_decay", 1174, y_row2, fw, fh, "slider_cz_teal.png",  65, "DECAY",      False, CZ_TEAL_HI),
    ]

    knobs = []
    for pidx, kid, cx, cy, sz, strip, frames, lbl, kind, a0, a1, acc in dials_spec:
        draw_dial_scale(img, dr, cx, cy, sz * 0.43, lbl, frames if kind == "choice" else 11,
                        a0, a1, acc, kind == "bipolar")
        knobs.append({
            "param": pidx, "id": kid, "cx": cx, "cy": cy, "w": sz, "h": sz,
            "strip": strip, "frames": frames, "bipolar": (kind == "bipolar"),
        })

    for pidx, kid, cx, cy, fw_, fh_, strip, frames, lbl, bip, acc in sliders_spec:
        draw_mini_slider_scale(img, dr, cx, cy, fw_, fh_, lbl, bip, acc)
        knobs.append({
            "param": pidx, "id": kid, "cx": cx, "cy": cy, "w": fw_, "h": fh_,
            "strip": strip, "frames": frames, "bipolar": bip,
        })

    strips = [
        {"param": 16, "id": "wave_lcd_p2", "cx": 729, "cy": 61, "w": WAVE_W, "h": WAVE_H, "strip": "wave_lcd_8.png",  "frames": 8},
        {"param": 32, "id": "meter_l_p2",  "cx": 834, "cy": 51, "w": 20,  "h": 54, "strip": "meter_lcd_8.png", "frames": 8},
        {"param": 33, "id": "meter_r_p2",  "cx": 862, "cy": 51, "w": 20,  "h": 54, "strip": "meter_lcd_8.png", "frames": 8},
    ]

    labels = [
        {"param": 34, "id": "stat_info_p2", "x": 355, "y": 24, "w": 291, "h": 34, "size": 22, "color": "ff162418"},
        {"param": 35, "id": "stat_wave_p2", "x": 355, "y": 65, "w": 291, "h": 34, "size": 22, "color": "ff162418"},
    ]

    out = img.resize((W, H), Image.LANCZOS).convert("RGB")
    out.save(os.path.join(SKIN_DIR, "bg_line2.png"))
    return {"knobs": knobs, "strips": strips, "labels": labels}


def make_sounds_tile():
    """Draw Phase's Sounds instrument tile."""
    w, h = 270, 110
    img = Image.new("RGBA", (w * SS, h * SS), (19, 21, 29, 255))
    dr = ImageDraw.Draw(img)
    dr.rectangle([0, 0, w * SS - 1, h * SS - 1], outline=CZ_LINE, width=SS)
    dr.line([(22 * SS, 25 * SS), (83 * SS, 25 * SS)], fill=CZ_CORAL_H, width=2 * SS)
    dr.text((21 * SS, 55 * SS), "Phase", font=ImageFont.load_default(size=40 * SS),
            fill=WHITE, stroke_width=1, anchor="lm")
    dr.text((22 * SS, 81 * SS), "PHASE DISTORTION", font=ImageFont.load_default(size=11 * SS),
            fill=OFF_WHITE, anchor="lm")
    draw_silver_cz_lcd(img, 176, 26, 72, 58)
    for y, wave in ((42, 0), (68, 1)):
        trace = [((183 + i) * SS, round((y - 7 * eval_cz_wave(wave, (i % 29) / 29)) * SS))
                 for i in range(58)]
        dr.line(trace, fill=LCD_INK, width=2 * SS, joint="curve")
    return img.resize((w, h), Image.LANCZOS).convert("RGB")


def make_track_edit_icon(path):
    sys.path.insert(0, os.path.join(os.environ["MPC_SDK"], "tools"))
    from skin_art import track_edit_icon

    size = 256
    artwork = Image.new("RGB", (size, size), CZ_TEAL_HI[:3])
    draw = ImageDraw.Draw(artwork)
    draw.ellipse((9, 9, 247, 247), fill=PURP_BAR[:3], outline=CZ_CORAL_H[:3], width=7)
    for y, wave in ((76, 0), (188, 1)):
        trace = [(40 + i, y - 12 * eval_cz_wave(wave, (i % 88) / 88)) for i in range(176)]
        draw.line(trace, fill=CZ_TEAL_HI[:3], width=5, joint="curve")
    track_edit_icon(artwork, path)


def main():
    os.makedirs(SKIN_DIR, exist_ok=True)
    # Clean out any old filmstrips from earlier layouts so skins/ stays tidy
    for fn in os.listdir(SKIN_DIR):
        if fn.endswith(".png"):
            os.remove(os.path.join(SKIN_DIR, fn))

    browser_images = os.path.join(SKIN_DIR, "browser_images")
    os.makedirs(browser_images, exist_ok=True)
    make_sounds_tile().save(os.path.join(browser_images, "soundsmode.png"), optimize=True)
    make_track_edit_icon(os.path.join(browser_images, "trackedit.png"))

    print("Rendering Phase Page 1 (PD Schematic + Silver LCD + Mini-Sliders)...")
    p1 = build_page1()
    print("Rendering Phase Page 2 (Line 2 Detune / Layer / Pitch EG / Vibrato)...")
    p2 = build_page2()

    print("Rendering 4x-supersampled Flat Matte-Black CZ Dials, Casio Mini-Sliders & LCD Strips...")
    make_wave_lcd_strip("wave_lcd_8.png", WAVE_W, WAVE_H)
    make_meter_lcd_strip("meter_lcd_8.png", 20, 54)

    # Flat matte-black rotary dials (Green #70C296 & Purple #A486CC / #C4A6EE)
    make_flat_cz_dial("dial_cz_teal_pot.png",    66, 65, (112, 194, 150))
    make_flat_cz_dial("dial_cz_teal_3way.png",   66, 3,  (112, 194, 150), -65, 65)
    make_flat_cz_dial("dial_cz_teal_4way.png",   66, 4,  (112, 194, 150), -75, 75)
    make_flat_cz_dial("dial_cz_teal_5way.png",   66, 5,  (112, 194, 150), -100, 100)
    make_flat_cz_dial("dial_cz_teal_8way.png",   66, 8,  (112, 194, 150), -135, 135)
    make_flat_cz_dial("dial_cz_teal_9way.png",   66, 9,  (112, 194, 150), -140, 140)

    make_flat_cz_dial("dial_cz_coral_hero.png",  72, 65, (180, 146, 224))
    make_flat_cz_dial("dial_cz_coral_pot.png",   66, 65, (180, 146, 224))
    make_flat_cz_dial("dial_cz_coral_4way.png",  66, 4,  (180, 146, 224), -75, 75)

    make_flat_cz_dial("dial_cz_white_hero.png",  70, 65, (216, 239, 228))
    make_flat_cz_dial("dial_cz_white_pot.png",   66, 65, (216, 239, 228))

    # Compact mini-sliders (Purple #A486CC, Mint-Ivory #D8EFE4, Green #70C296)
    make_cz_mini_slider("slider_cz_coral.png", FADER_W, FADER_H, 65, (164, 134, 204))
    make_cz_mini_slider("slider_cz_ivory.png", FADER_W, FADER_H, 65, (216, 239, 228))
    make_cz_mini_slider("slider_cz_teal.png", FADER_W, FADER_H, 65, (112, 194, 150))

    make_cz_mini_slider("desktop_fader.png", FADER_W, DESKTOP_FADER_H, 65, (112, 194, 150))

    with open(MANIFEST, "w", encoding="utf-8") as fh:
        json.dump({"page1": p1, "page2": p2}, fh, indent=2)
    print(f"Done! Wrote Phase skins to {SKIN_DIR}")


if __name__ == "__main__":
    main()
