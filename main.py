"""One Egg, One Legendary Breakfast -- make.fun entry.

Draws a warm top-down breakfast scene (1024x1024) with a from-scratch
PNG encoder. Python 3.13 standard library only: zlib, struct, math, os.
Deterministic, no network, no randomness, no file reads.

The scene: one legendary sunny-side-up egg -- a large glossy golden
yolk in a crisp-edged white -- as the hero on a warm ceramic plate,
with crispy bacon, golden buttered toast, avocado slices, a small cup
of black coffee with steam, and a glass of orange juice, on a wooden
table in soft morning light.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024
MAX_BYTES = 1_048_576

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _c(v):
    """Clamp a number to a byte value."""
    if v < 0:
        return 0
    if v > 255:
        return 255
    return int(v)


def _mix(c1, c2, t):
    """Linear blend between two RGB colours."""
    return (_c(c1[0] + (c2[0] - c1[0]) * t),
            _c(c1[1] + (c2[1] - c1[1]) * t),
            _c(c1[2] + (c2[2] - c1[2]) * t))


class Canvas:
    """A 1024x1024 RGB buffer with soft-edged shape drawing."""

    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 3)

    def blend(self, x, y, rgb, a):
        """Blend colour rgb over pixel (x, y) with coverage a (0..1).

        Callers clip to the canvas; this is the hot path.
        """
        if a <= 0.0:
            return
        i = (y * self.w + x) * 3
        b = self.buf
        if a >= 1.0:
            b[i] = rgb[0]
            b[i + 1] = rgb[1]
            b[i + 2] = rgb[2]
            return
        b[i] = _c(b[i] + (rgb[0] - b[i]) * a)
        b[i + 1] = _c(b[i + 1] + (rgb[1] - b[i + 1]) * a)
        b[i + 2] = _c(b[i + 2] + (rgb[2] - b[i + 2]) * a)

    def disc(self, cx, cy, r, rgb, alpha=1.0):
        """Filled circle with a soft anti-aliased edge."""
        x0 = max(0, int(cx - r - 1))
        x1 = min(self.w - 1, int(cx + r + 1))
        y0 = max(0, int(cy - r - 1))
        y1 = min(self.h - 1, int(cy + r + 1))
        for y in range(y0, y1 + 1):
            dy = y - cy
            for x in range(x0, x1 + 1):
                dx = x - cx
                d = math.sqrt(dx * dx + dy * dy)
                cov = r + 0.5 - d
                if cov <= 0.0:
                    continue
                a = alpha if cov >= 1.0 else alpha * cov
                self.blend(x, y, rgb, a)

    def soft_disc(self, cx, cy, r, rgb, alpha=1.0):
        """Disc whose alpha fades quadratically to zero at the edge
        (soft drop shadows and glows)."""
        x0 = max(0, int(cx - r - 1))
        x1 = min(self.w - 1, int(cx + r + 1))
        y0 = max(0, int(cy - r - 1))
        y1 = min(self.h - 1, int(cy + r + 1))
        for y in range(y0, y1 + 1):
            dy = (y - cy) / r
            for x in range(x0, x1 + 1):
                dx = (x - cx) / r
                t = dx * dx + dy * dy
                if t >= 1.0:
                    continue
                self.blend(x, y, rgb, alpha * (1.0 - t))

    def ellipse(self, cx, cy, rx, ry, rgb, alpha=1.0, rot=0.0):
        """Filled ellipse, optionally rotated, soft edge."""
        cosr = math.cos(rot)
        sinr = math.sin(rot)
        reach = max(rx, ry)
        x0 = max(0, int(cx - reach - 1))
        x1 = min(self.w - 1, int(cx + reach + 1))
        y0 = max(0, int(cy - reach - 1))
        y1 = min(self.h - 1, int(cy + reach + 1))
        edge = min(rx, ry)
        for y in range(y0, y1 + 1):
            dy = y - cy
            for x in range(x0, x1 + 1):
                dx = x - cx
                u = (dx * cosr + dy * sinr) / rx
                v = (-dx * sinr + dy * cosr) / ry
                d = math.sqrt(u * u + v * v)
                if d >= 1.0:
                    cov = (1.0 - d) * edge + 0.5
                    if cov <= 0.0:
                        continue
                else:
                    cov = 1.0
                a = alpha if cov >= 1.0 else alpha * cov
                self.blend(x, y, rgb, a)

    def soft_ellipse(self, cx, cy, rx, ry, rgb, alpha=1.0, rot=0.0):
        """Ellipse with quadratically fading alpha (soft shadows)."""
        cosr = math.cos(rot)
        sinr = math.sin(rot)
        reach = max(rx, ry)
        x0 = max(0, int(cx - reach - 1))
        x1 = min(self.w - 1, int(cx + reach + 1))
        y0 = max(0, int(cy - reach - 1))
        y1 = min(self.h - 1, int(cy + reach + 1))
        for y in range(y0, y1 + 1):
            dy = y - cy
            for x in range(x0, x1 + 1):
                dx = x - cx
                u = (dx * cosr + dy * sinr) / rx
                v = (-dx * sinr + dy * cosr) / ry
                t = u * u + v * v
                if t >= 1.0:
                    continue
                self.blend(x, y, rgb, alpha * (1.0 - t))

    def radial_disc(self, cx, cy, r, c_in, c_out, alpha=1.0):
        """Disc shaded from c_in at the centre to c_out at the rim."""
        x0 = max(0, int(cx - r - 1))
        x1 = min(self.w - 1, int(cx + r + 1))
        y0 = max(0, int(cy - r - 1))
        y1 = min(self.h - 1, int(cy + r + 1))
        for y in range(y0, y1 + 1):
            dy = y - cy
            for x in range(x0, x1 + 1):
                dx = x - cx
                d = math.sqrt(dx * dx + dy * dy)
                cov = r + 0.5 - d
                if cov <= 0.0:
                    continue
                t = d / r
                if t > 1.0:
                    t = 1.0
                col = _mix(c_in, c_out, t * t * 0.55 + t * 0.45)
                a = alpha if cov >= 1.0 else alpha * cov
                self.blend(x, y, col, a)

    def blob(self, cx, cy, r0, rgb, edge_rgb, alpha=1.0):
        """Organic wobbly blob (the fried-egg white): radius modulated
        by angle, with a slightly darker tint near the edge."""
        reach = r0 * 1.16
        x0 = max(0, int(cx - reach - 1))
        x1 = min(self.w - 1, int(cx + reach + 1))
        y0 = max(0, int(cy - reach - 1))
        y1 = min(self.h - 1, int(cy + reach + 1))
        for y in range(y0, y1 + 1):
            dy = y - cy
            for x in range(x0, x1 + 1):
                dx = x - cx
                d = math.sqrt(dx * dx + dy * dy)
                theta = math.atan2(dy, dx)
                rr = r0 * (1.0 + 0.05 * math.sin(3.0 * theta + 0.7)
                           + 0.04 * math.sin(5.0 * theta + 2.1)
                           + 0.03 * math.cos(7.0 * theta + 1.3))
                cov = rr + 0.5 - d
                if cov <= 0.0:
                    continue
                t = d / rr
                col = rgb
                if t > 0.82:
                    col = _mix(rgb, edge_rgb, (t - 0.82) / 0.18)
                a = alpha if cov >= 1.0 else alpha * cov
                self.blend(x, y, col, a)

    def triangle(self, p1, p2, p3, rgb, alpha=1.0):
        """Filled triangle with soft anti-aliased edges."""
        x0 = max(0, int(min(p1[0], p2[0], p3[0]) - 1))
        x1 = min(self.w - 1, int(max(p1[0], p2[0], p3[0]) + 1))
        y0 = max(0, int(min(p1[1], p2[1], p3[1]) - 1))
        y1 = min(self.h - 1, int(max(p1[1], p2[1], p3[1]) + 1))
        denom = ((p2[1] - p3[1]) * (p1[0] - p3[0])
                 + (p3[0] - p2[0]) * (p1[1] - p3[1]))
        if denom == 0:
            return
        e12 = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        e23 = math.hypot(p3[0] - p2[0], p3[1] - p2[1])
        e31 = math.hypot(p1[0] - p3[0], p1[1] - p3[1])
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                w1 = ((p2[1] - p3[1]) * (x - p3[0])
                      + (p3[0] - p2[0]) * (y - p3[1])) / denom
                w2 = ((p3[1] - p1[1]) * (x - p3[0])
                      + (p1[0] - p3[0]) * (y - p3[1])) / denom
                w3 = 1.0 - w1 - w2
                if w1 < 0.0 or w2 < 0.0 or w3 < 0.0:
                    continue
                d1 = abs((x - p1[0]) * (p2[1] - p1[1])
                         - (y - p1[1]) * (p2[0] - p1[0])) / e12
                d2 = abs((x - p2[0]) * (p3[1] - p2[1])
                         - (y - p2[1]) * (p3[0] - p2[0])) / e23
                d3 = abs((x - p3[0]) * (p1[1] - p3[1])
                         - (y - p3[1]) * (p1[0] - p3[0])) / e31
                cov = min(d1, d2, d3) + 0.5
                a = alpha if cov >= 1.0 else alpha * cov
                self.blend(x, y, rgb, a)

    def rrect(self, x0, y0, x1, y1, rad, rgb, alpha=1.0):
        """Filled rounded rectangle with a soft edge."""
        ix0 = max(0, int(x0 - 1))
        ix1 = min(self.w - 1, int(x1 + 1))
        iy0 = max(0, int(y0 - 1))
        iy1 = min(self.h - 1, int(y1 + 1))
        cx0, cx1 = x0 + rad, x1 - rad
        cy0, cy1 = y0 + rad, y1 - rad
        for y in range(iy0, iy1 + 1):
            cy = y if cy0 <= y <= cy1 else (cy0 if y < cy0 else cy1)
            for x in range(ix0, ix1 + 1):
                cx = x if cx0 <= x <= cx1 else (cx0 if x < cx0 else cx1)
                d = math.sqrt((x - cx) ** 2 + (y - cy) ** 2) - rad
                cov = 0.5 - d
                if cov <= 0.0:
                    continue
                a = alpha if cov >= 1.0 else alpha * cov
                self.blend(x, y, rgb, a)


# ----------------------------------------------------------------------
# Scene colours
# ----------------------------------------------------------------------
TABLE_SHADOW = (38, 20, 10)
PLATE_RIM = (234, 223, 198)
PLATE_RING = (226, 210, 174)
PLATE_TOP = (252, 247, 234)
WHITE = (253, 251, 243)
WHITE_EDGE = (238, 229, 208)
YOLK_IN = (255, 210, 63)
YOLK_OUT = (245, 154, 27)
YOLK_DEEP = (232, 122, 12)
BACON_EDGE = (126, 42, 22)
BACON = (180, 68, 42)
BACON_FAT = (246, 217, 184)
TOAST_CRUST = (168, 100, 31)
TOAST = (239, 180, 90)
BUTTER = (255, 217, 77)
AVO_SKIN = (94, 140, 58)
AVO_FLESH = (196, 222, 143)
AVO_INNER = (220, 235, 176)
TOMATO = (217, 56, 43)
TOMATO_IN = (242, 96, 74)
HERB = (62, 122, 52)
CHIVE = (78, 143, 58)
COFFEE = (42, 22, 12)
CREMA = (107, 66, 38)
JUICE = (246, 139, 31)
JUICE_TOP = (249, 168, 60)
CUP = (253, 251, 246)
SAUCER = (242, 234, 216)
STRAW = (217, 56, 43)


def _draw_table(cv):
    """Warm wooden table: horizontal planks, grain, morning light
    from the top-left, gentle vignette at the corners."""
    buf = cv.buf
    w = cv.w
    grain = [int(6.0 * math.sin(x * 0.045)
                 + 4.0 * math.sin(x * 0.013 + 2.0)) for x in range(w)]
    for y in range(H):
        plank = y // 146
        br = 139 + 11 * math.sin(plank * 2.3)
        bg = 85 + 7 * math.sin(plank * 1.7)
        bb = 49 + 5 * math.sin(plank * 2.9)
        seam = 0.80 if (y % 146) < 3 else 1.0
        dy = y - 512
        row = y * w * 3
        for x in range(w):
            dx = x - 512
            f = (1.16 - 0.00013 * (x + y)) * seam
            f -= 0.00000006 * (dx * dx + dy * dy)
            g = grain[x]
            i = row + x * 3
            buf[i] = _c(br * f + g)
            buf[i + 1] = _c(bg * f + g * 0.7)
            buf[i + 2] = _c(bb * f + g * 0.5)


def _shrink_triangle(p1, p2, p3, s):
    """Scale a triangle toward its centroid by factor s."""
    cx = (p1[0] + p2[0] + p3[0]) / 3.0
    cy = (p1[1] + p2[1] + p3[1]) / 3.0

    def sh(p):
        return (cx + (p[0] - cx) * s, cy + (p[1] - cy) * s)

    return sh(p1), sh(p2), sh(p3)


def _bacon_strip(cv, x0, x1, y_base, amp, phase):
    """A wavy bacon strip: overlapping discs make the wavy band,
    lighter discs along it read as fat stripes."""
    # Crispy darker edge, then the red meat, then fat marbling.
    for r, col in ((25, BACON_EDGE), (21, BACON)):
        x = x0
        while x <= x1:
            y = y_base + amp * math.sin((x - x0) * 0.03 + phase)
            cv.disc(x, y, r, col)
            x += 6
    for off in (-9, 2, 11):
        x = x0 + 4
        while x <= x1:
            y = (y_base + amp * math.sin((x - x0) * 0.03 + phase)
                 + off * math.cos((x - x0) * 0.02 + phase))
            cv.disc(x, y, 6, BACON_FAT, alpha=0.9)
            x += 10
    # A few charred crispy spots.
    for sx, sy in ((x0 + 30, y_base - 6), (x0 + 90, y_base + 8),
                   (x0 + 55, y_base + 12)):
        cv.disc(sx, sy, 5, (96, 30, 16), alpha=0.75)


def _toast(cv, p1, p2, p3, butter_xy):
    """Golden toast triangle: dark crust shell, golden crumb,
    toast speckles, a melting butter pat."""
    cv.triangle(p1, p2, p3, TOAST_CRUST)
    q1, q2, q3 = _shrink_triangle(p1, p2, p3, 0.86)
    cv.triangle(q1, q2, q3, TOAST)
    cx = (p1[0] + p2[0] + p3[0]) / 3.0
    cy = (p1[1] + p2[1] + p3[1]) / 3.0
    for sx, sy, sr in ((cx - 18, cy - 8, 4), (cx + 14, cy + 6, 3),
                       (cx + 2, cy - 20, 3), (cx - 6, cy + 18, 4)):
        cv.disc(sx, sy, sr, (196, 128, 48), alpha=0.55)
    bx, by = butter_xy
    cv.rrect(bx - 20, by - 12, bx + 20, by + 12, 6, BUTTER)
    cv.rrect(bx - 16, by - 9, bx + 8, by - 2, 4, (255, 236, 150),
             alpha=0.8)


def _avocado_slice(cv, cx, cy, rot):
    """One avocado slice: dark skin rim, pale green flesh, lighter
    centre -- drawn as three nested rotated ellipses."""
    cv.ellipse(cx, cy, 58, 30, AVO_SKIN, rot=rot)
    cv.ellipse(cx, cy, 50, 23, AVO_FLESH, rot=rot)
    cv.ellipse(cx, cy, 38, 15, AVO_INNER, rot=rot)


def _coffee(cv):
    """Small cup of black coffee on a saucer, top-right, with steam."""
    cv.soft_ellipse(852, 236, 78, 58, TABLE_SHADOW, alpha=0.22)
    cv.ellipse(848, 222, 98, 72, SAUCER)
    cv.ellipse(848, 222, 82, 58, PLATE_TOP)
    # Handle: a ring of small discs arcing off the right side.
    for k in range(9):
        ang = math.radians(-62 + k * 15.5)
        hx = 902 + 26 * math.cos(ang)
        hy = 208 + 26 * math.sin(ang)
        cv.disc(hx, hy, 8, CUP)
    cv.disc(848, 208, 64, CUP)
    cv.disc(848, 208, 60, (228, 220, 204))
    cv.disc(848, 208, 48, COFFEE)
    cv.ellipse(836, 198, 22, 12, CREMA, alpha=0.55, rot=-0.4)
    cv.ellipse(860, 216, 14, 8, CREMA, alpha=0.35, rot=0.3)
    # Steam: three wavy columns of faint white puffs.
    for col_x, phase in ((822, 0.0), (848, 1.9), (874, 3.6)):
        y = 192
        while y > 118:
            sx = col_x + 8 * math.sin(y * 0.07 + phase)
            cv.disc(sx, y, 8, (255, 255, 255), alpha=0.16)
            y -= 9


def _juice(cv):
    """Glass of orange juice, bottom-right, with a red straw."""
    cv.soft_ellipse(864, 930, 78, 22, TABLE_SHADOW, alpha=0.25)
    # Straw first so the glass overlaps its base.
    x, y = 902, 782
    while y > 700:
        cv.disc(x, y, 6, STRAW)
        x += 0.55
        y -= 6
    cv.rrect(806, 772, 918, 922, 16, JUICE)
    cv.ellipse(862, 778, 56, 16, JUICE_TOP)
    cv.ellipse(862, 778, 46, 11, (252, 190, 96))
    # Glass highlight stripe and a pale rim at the top.
    cv.rrect(822, 792, 838, 908, 6, (255, 255, 255), alpha=0.30)
    cv.ellipse(862, 778, 56, 16, (255, 255, 255), alpha=0.18)
    cv.disc(884, 830, 10, (255, 255, 255), alpha=0.22)


# ----------------------------------------------------------------------
# 5x7 bitmap font for the caption (uppercase A-Z, space, middle dot)
# ----------------------------------------------------------------------
_FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    "·": ("00000", "00000", "00000", "00100", "00000", "00000", "00000"),
}


def _draw_text(cv, text, cx, y, scale, rgb, shadow_rgb):
    """Draw centred 5x7 text; shadow pass first, then the face."""
    advance = 6 * scale
    total = len(text) * advance - scale
    x_start = cx - total // 2
    for ox, oy, col in ((2, 2, shadow_rgb), (0, 0, rgb)):
        x = x_start + ox
        for ch in text:
            glyph = _FONT.get(ch, _FONT[" "])
            for row_i, row in enumerate(glyph):
                for col_i, bit in enumerate(row):
                    if bit == "1":
                        cv.rrect(x + col_i * scale, y + oy + row_i * scale,
                                 x + col_i * scale + scale,
                                 y + oy + row_i * scale + scale,
                                 1, col)
            x += advance


def render():
    """Draw the whole breakfast scene into a fresh Canvas."""
    cv = Canvas(W, H)
    _draw_table(cv)

    # --- Plate -------------------------------------------------------
    cv.soft_ellipse(478, 556, 335, 330, TABLE_SHADOW, alpha=0.28)
    cv.disc(460, 530, 330, PLATE_RIM)
    cv.disc(460, 530, 306, PLATE_RING)
    cv.disc(460, 530, 298, PLATE_TOP)
    cv.soft_ellipse(330, 380, 180, 90, (255, 255, 255), alpha=0.16,
                    rot=-0.5)

    # --- Drinks on the table (behind the plate's neighbours) --------
    _coffee(cv)
    _juice(cv)

    # --- Toast, top-right of the plate -------------------------------
    _toast(cv, (585, 268), (690, 295), (640, 378), (640, 322))
    _toast(cv, (545, 300), (668, 318), (602, 428), (606, 366))

    # --- Bacon, right side of the plate ------------------------------
    _bacon_strip(cv, 688, 775, 470, 10, 0.0)
    _bacon_strip(cv, 684, 772, 542, 10, 1.4)

    # --- Avocado fan, bottom-right of the plate ----------------------
    for ax, ay, rot in ((600, 640, -0.61), (640, 665, -0.31),
                        (680, 675, 0.0), (715, 660, 0.31),
                        (745, 630, 0.61)):
        _avocado_slice(cv, ax, ay, rot)

    # --- The hero: one sunny-side-up egg, centre-left ----------------
    cv.blob(425, 505, 190, WHITE, WHITE_EDGE)
    # Soft shadow under the yolk so it sits on the white.
    cv.soft_disc(421, 503, 96, (120, 90, 40), alpha=0.18)
    # A thin deeper-orange rim makes the yolk read as a plump dome.
    cv.disc(415, 495, 94, YOLK_DEEP)
    cv.radial_disc(415, 495, 92, YOLK_IN, YOLK_OUT)
    # Glossy wet highlight, upper-left of the yolk.
    cv.ellipse(388, 462, 30, 18, (255, 255, 255), alpha=0.50, rot=-0.45)
    cv.ellipse(410, 478, 14, 9, (255, 255, 255), alpha=0.65, rot=-0.45)
    cv.disc(404, 452, 6, (255, 255, 255), alpha=0.80)
    cv.disc(436, 448, 4, (255, 255, 255), alpha=0.55)
    # Chopped chives scattered on the white.
    for cx, cy, rot in ((350, 450, 0.5), (480, 430, -0.4),
                        (520, 520, 0.9), (380, 580, 0.2),
                        (470, 590, -0.7), (330, 520, 1.1),
                        (540, 460, 0.3), (420, 420, -0.9)):
        cv.ellipse(cx, cy, 6, 2, CHIVE, rot=rot)

    # --- Tomato halves and herbs --------------------------------------
    for tx, ty, tr in ((320, 690, 26), (385, 725, 24)):
        cv.disc(tx, ty, tr, TOMATO)
        cv.disc(tx, ty, tr - 8, TOMATO_IN)
        cv.disc(tx - 6, ty - 6, 5, (255, 255, 255), alpha=0.35)
    for hx, hy, rot in ((290, 590, 0.5), (520, 690, -0.6),
                        (560, 640, 1.0)):
        cv.ellipse(hx, hy, 16, 7, HERB, rot=rot)

    # --- Caption -------------------------------------------------------
    _draw_text(cv, "ONE EGG · ONE LEGENDARY BREAKFAST", 512, 968, 3,
               (248, 241, 222), (60, 32, 14))
    return cv


# ----------------------------------------------------------------------
# PNG encoder (from scratch: signature, IHDR, IDAT, IEND, CRC32)
# ----------------------------------------------------------------------
def _chunk(typ, data):
    out = struct.pack(">I", len(data)) + typ + data
    out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
    return out


def write_png(path, w, h, buf):
    """Write an RGB buffer as a truecolour PNG (filter 0 per row)."""
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)  # filter type 0: None
        raw += buf[y * stride:(y + 1) * stride]
    png = (PNG_SIGNATURE + _chunk(b"IHDR", ihdr)
           + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + _chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def validate_png(path):
    """Re-read the file and check signature, size and IHDR dims."""
    with open(path, "rb") as f:
        data = f.read()
    if len(data) < 33:
        raise ValueError("file too short to be a PNG")
    if data[:8] != PNG_SIGNATURE:
        raise ValueError("bad PNG signature")
    size = len(data)
    if size > MAX_BYTES:
        raise ValueError("file over 1 MiB: %d bytes" % size)
    length = struct.unpack(">I", data[8:12])[0]
    if data[12:16] != b"IHDR" or length != 13:
        raise ValueError("missing IHDR")
    w, h = struct.unpack(">II", data[16:24])
    if (w, h) != (W, H):
        raise ValueError("wrong dimensions: %dx%d" % (w, h))
    return w, h, size


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    cv = render()
    write_png(path, W, H, cv.buf)
    w, h, size = validate_png(path)
    print("wrote %s (%dx%d, %d bytes)" % (path, w, h, size))


if __name__ == "__main__":
    main()
