# main.py — Draw the Cutest Puppy: a golden puppy portrait, drawn entirely in code.
# SPDX-License-Identifier: MIT
"""Draw one cute puppy with pure-stdlib Python.

A 1024x1024 raster is painted in memory with hand-written primitives
(filled ellipses, rotated ellipses, rounded rectangles, soft alpha blobs
and a radial fur gradient), then written out as a PNG with a small
zlib+struct encoder. No Pillow, no network, no randomness: two runs
produce byte-identical output.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024
OUT = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
OUT_PATH = os.path.join(OUT, "entry.png")


def clamp(v, lo=0, hi=255):
    return lo if v < lo else hi if v > hi else v


def lerp(a, b, t):
    return a + (b - a) * t


def smoothstep(edge0, edge1, x):
    t = (x - edge0) / (edge1 - edge0)
    if t < 0.0:
        t = 0.0
    elif t > 1.0:
        t = 1.0
    return t * t * (3.0 - 2.0 * t)


class Canvas:
    """RGB canvas backed by a flat bytearray, row-major."""

    def __init__(self, w, h, rgb):
        self.w = w
        self.h = h
        self.px = bytearray(rgb * (w * h))

    def set(self, x, y, rgb):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = rgb[0]
            self.px[i + 1] = rgb[1]
            self.px[i + 2] = rgb[2]

    def blend(self, x, y, rgb, alpha):
        """Blend one pixel; alpha in [0, 1]."""
        if 0 <= x < self.w and 0 <= y < self.h and alpha > 0.0:
            i = (y * self.w + x) * 3
            if alpha >= 1.0:
                self.px[i] = rgb[0]
                self.px[i + 1] = rgb[1]
                self.px[i + 2] = rgb[2]
            else:
                a = alpha
                self.px[i] = clamp(int(self.px[i] * (1 - a) + rgb[0] * a))
                self.px[i + 1] = clamp(int(self.px[i + 1] * (1 - a) + rgb[1] * a))
                self.px[i + 2] = clamp(int(self.px[i + 2] * (1 - a) + rgb[2] * a))

    def fill_rect(self, x0, y0, x1, y1, rgb):
        x0 = max(0, x0)
        y0 = max(0, y0)
        x1 = min(self.w, x1)
        y1 = min(self.h, y1)
        row = bytes(rgb) * (x1 - x0)
        for y in range(y0, y1):
            i = (y * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def ellipse(self, cx, cy, rx, ry, rgb, alpha=1.0, soft=0.0):
        """Filled ellipse; soft>0 feather the edge by that many pixels."""
        x0 = max(0, int(cx - rx - soft - 1))
        x1 = min(self.w - 1, int(cx + rx + soft + 1))
        y0 = max(0, int(cy - ry - soft - 1))
        y1 = min(self.h - 1, int(cy + ry + soft + 1))
        for y in range(y0, y1 + 1):
            dy = (y - cy) / ry
            dx = math.sqrt(max(0.0, 1.0 - dy * dy))
            xa = int(cx - dx * rx)
            xb = int(cx + dx * rx)
            if soft <= 0.0:
                if alpha >= 1.0:
                    i = (y * self.w + xa) * 3
                    self.px[i:i + (xb - xa + 1) * 3] = bytes(rgb) * (xb - xa + 1)
                else:
                    for x in range(xa, xb + 1):
                        self.blend(x, y, rgb, alpha)
            else:
                for x in range(xa - 2, xb + 3):
                    d = math.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)
                    a = alpha * (1.0 - smoothstep(1.0 - soft / max(rx, ry), 1.0, d))
                    if a > 0.01:
                        self.blend(x, y, rgb, a)

    def rot_ellipse(self, cx, cy, rx, ry, angle_deg, rgb, alpha=1.0, soft=1.5):
        """Filled ellipse rotated by angle_deg (clockwise, degrees)."""
        th = math.radians(angle_deg)
        co = math.cos(th)
        si = math.sin(th)
        # bounding radius of the rotated ellipse
        bx = math.sqrt((rx * co) ** 2 + (ry * si) ** 2)
        by = math.sqrt((rx * si) ** 2 + (ry * co) ** 2)
        x0 = max(0, int(cx - bx - soft - 1))
        x1 = min(self.w - 1, int(cx + bx + soft + 1))
        y0 = max(0, int(cy - by - soft - 1))
        y1 = min(self.h - 1, int(cy + by + soft + 1))
        inv_rx2 = 1.0 / (rx * rx)
        inv_ry2 = 1.0 / (ry * ry)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                dx = x - cx
                dy = y - cy
                # inverse rotation
                u = dx * co + dy * si
                v = -dx * si + dy * co
                d2 = u * u * inv_rx2 + v * v * inv_ry2
                if d2 <= 1.0:
                    a = alpha
                    if soft > 0.0:
                        a *= 1.0 - smoothstep(0.94, 1.0, math.sqrt(d2))
                    if a > 0.01:
                        self.blend(x, y, rgb, a)

    def circle(self, cx, cy, r, rgb, alpha=1.0, soft=0.0):
        self.ellipse(cx, cy, r, r, rgb, alpha, soft)

    def rounded_rect(self, x0, y0, x1, y1, rad, rgb, alpha=1.0):
        """Filled rounded rectangle."""
        self.fill_rect(x0 + rad, y0, x1 - rad, y1, rgb) if alpha >= 1.0 else None
        # body + sides via scanline with corner circles
        for y in range(y0, y1):
            if y < y0 + rad:
                dy = y0 + rad - y
                dx = int(math.sqrt(max(0, rad * rad - dy * dy)))
                xa, xb = x0 + rad - dx, x1 - rad + dx
            elif y >= y1 - rad:
                dy = y - (y1 - rad)
                dx = int(math.sqrt(max(0, rad * rad - dy * dy)))
                xa, xb = x0 + rad - dx, x1 - rad + dx
            else:
                xa, xb = x0, x1
            if alpha >= 1.0:
                i = (y * self.w + xa) * 3
                self.px[i:i + (xb - xa) * 3] = bytes(rgb) * (xb - xa)
            else:
                for x in range(xa, xb):
                    self.blend(x, y, rgb, alpha)

    def thick_line(self, x0, y0, x1, y1, width, rgb, alpha=1.0):
        """Anti-aliased-ish thick line via distance sampling."""
        length = math.hypot(x1 - x0, y1 - y0)
        steps = int(length) + 1
        r = width / 2.0
        for s in range(steps + 1):
            t = s / steps
            cx = x0 + (x1 - x0) * t
            cy = y0 + (y1 - y0) * t
            self.circle(int(cx), int(cy), max(1, int(r)), rgb, alpha, soft=1.0)

    def curve(self, pts, width, rgb, alpha=1.0):
        """Smooth polyline through pts (Catmull-Rom sampling)."""
        if len(pts) < 2:
            return
        ext = [pts[0]] + pts + [pts[-1]]
        for i in range(len(ext) - 3):
            p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
            for s in range(17):
                t = s / 16.0
                t2 = t * t
                t3 = t2 * t
                x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t
                           + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                           + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
                y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t
                           + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                           + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
                self.circle(int(x), int(y), max(1, int(width / 2)), rgb, alpha, soft=1.0)

    def soft_blob(self, cx, cy, rx, ry, rgb, alpha):
        """A very soft radial blob (Gaussian-ish falloff) for blush/shading."""
        x0 = max(0, int(cx - rx * 2))
        x1 = min(self.w - 1, int(cx + rx * 2))
        y0 = max(0, int(cy - ry * 2))
        y1 = min(self.h - 1, int(cy + ry * 2))
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                d2 = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
                a = alpha * math.exp(-d2 * 2.2)
                if a > 0.01:
                    self.blend(x, y, rgb, a)


def paw_print(c, cx, cy, scale, rgb, alpha):
    """One little paw print: big pad + three toe beans."""
    c.ellipse(cx, cy + 10 * scale, 26 * scale, 20 * scale, rgb, alpha, soft=1.0)
    for dx, dy in ((-26, -14), (0, -24), (26, -14)):
        c.ellipse(cx + dx * scale, cy + dy * scale, 12 * scale, 15 * scale,
                  rgb, alpha, soft=1.0)


def heart(c, cx, cy, s, rgb, alpha):
    """Tiny heart from two circles + a soft triangle-ish bottom."""
    c.circle(int(cx - 0.45 * s), int(cy - 0.25 * s), int(0.55 * s), rgb, alpha, soft=1.0)
    c.circle(int(cx + 0.45 * s), int(cy - 0.25 * s), int(0.55 * s), rgb, alpha, soft=1.0)
    # bottom point: stack shrinking circles
    for i in range(9):
        t = i / 8.0
        wdt = max(2, int(s * (0.95 - 0.95 * t)))
        yy = int(cy + t * s * 0.95)
        c.ellipse(cx, yy, wdt, max(2, int(s * 0.28)), rgb, alpha, soft=1.0)


# ---------------------------------------------------------------- palette
CREAM_BG_TOP = (253, 243, 227)   # #FDF3E3 warm cream
CREAM_BG_BOT = (247, 224, 196)   # slightly deeper cream at the bottom
FUR = (232, 196, 138)            # #E8C48A golden light fur
FUR_DARK = (217, 164, 91)        # #D9A45B deeper golden fur
FUR_LIGHT = (245, 224, 184)      # #F5E0B8 pale cream fur
EAR = (176, 118, 62)             # warm medium brown ears
EAR_DARK = (146, 94, 46)         # darker ear inner
EAR_LIGHT = (203, 148, 88)       # ear highlight
MUZZLE = (250, 233, 200)         # pale muzzle
NOSE = (96, 58, 44)              # dark brown nose
NOSE_HI = (150, 96, 74)
EYE = (58, 32, 22)               # deep brown eyes
TONGUE = (244, 143, 158)         # pink tongue
TONGUE_DARK = (228, 110, 130)
BLUSH = (244, 150, 140)
MOUTH = (120, 72, 52)
COLLAR = (214, 84, 84)           # soft red collar
GOLD = (240, 196, 96)
PAW_FAINT = (222, 186, 138)
HEART_FAINT = (240, 170, 160)


def draw_background(c):
    """Warm cream vertical gradient + gentle vignette + faint decor."""
    for y in range(H):
        t = y / (H - 1)
        r = int(lerp(CREAM_BG_TOP[0], CREAM_BG_BOT[0], t))
        g = int(lerp(CREAM_BG_TOP[1], CREAM_BG_BOT[1], t))
        b = int(lerp(CREAM_BG_TOP[2], CREAM_BG_BOT[2], t))
        i = y * W * 3
        c.px[i:i + W * 3] = bytes((r, g, b)) * W
    # soft vignette: darken the corners a touch
    cx, cy = W / 2, H / 2
    for y in range(0, H, 2):
        for x in range(0, W, 2):
            d = math.sqrt(((x - cx) / (W * 0.72)) ** 2 + ((y - cy) / (H * 0.72)) ** 2)
            a = 0.10 * smoothstep(0.75, 1.35, d)
            if a > 0.005:
                c.blend(x, y, (214, 170, 120), a)
                c.blend(x + 1, y, (214, 170, 120), a)
                c.blend(x, y + 1, (214, 170, 120), a)
                c.blend(x + 1, y + 1, (214, 170, 120), a)
    # faint paw prints and hearts scattered around the edges
    paw_print(c, 130, 170, 0.55, PAW_FAINT, 0.45)
    paw_print(c, 905, 150, 0.5, PAW_FAINT, 0.40)
    paw_print(c, 95, 830, 0.6, PAW_FAINT, 0.40)
    paw_print(c, 920, 850, 0.55, PAW_FAINT, 0.38)
    paw_print(c, 880, 480, 0.42, PAW_FAINT, 0.30)
    paw_print(c, 140, 500, 0.42, PAW_FAINT, 0.30)
    heart(c, 210, 300, 16, HEART_FAINT, 0.45)
    heart(c, 830, 300, 14, HEART_FAINT, 0.40)
    heart(c, 180, 700, 13, HEART_FAINT, 0.35)
    heart(c, 850, 690, 15, HEART_FAINT, 0.38)


def fur_gradient(c, cx, cy, rx, ry):
    """Radial shading over the face: pale centre, golden rim."""
    x0 = max(0, int(cx - rx))
    x1 = min(W - 1, int(cx + rx))
    y0 = max(0, int(cy - ry))
    y1 = min(H - 1, int(cy + ry))
    for y in range(y0, y1 + 1, 1):
        for x in range(x0, x1 + 1, 1):
            d = math.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)
            if d >= 1.0:
                continue
            # warm centre light, golden edge, slightly deeper at the top
            t = smoothstep(0.15, 1.0, d)
            r = int(lerp(FUR_LIGHT[0], FUR_DARK[0], t * 0.85))
            g = int(lerp(FUR_LIGHT[1], FUR_DARK[1], t * 0.85))
            b = int(lerp(FUR_LIGHT[2], FUR_DARK[2], t * 0.85))
            c.blend(x, y, (r, g, b), 0.55)


def draw_eye(c, cx, cy, r):
    """One huge glossy eye: dark iris, big white catchlights, sparkle."""
    # soft shadow socket behind the eye
    c.soft_blob(cx, cy, r * 1.25, r * 1.15, (190, 140, 90), 0.35)
    c.circle(cx, cy, r, EYE, soft=1.5)
    # iris ring: slightly lighter brown rim
    c.circle(cx, cy, int(r * 0.82), (74, 44, 28), soft=1.0)
    c.circle(cx, cy, int(r * 0.62), (46, 26, 18), soft=1.0)
    # big main highlight, upper-left
    c.circle(cx - int(r * 0.38), cy - int(r * 0.42), int(r * 0.34),
             (255, 255, 255), soft=1.0)
    # small secondary highlight, lower-right
    c.circle(cx + int(r * 0.42), cy + int(r * 0.38), int(r * 0.16),
             (255, 255, 255), alpha=0.9, soft=1.0)
    # tiny sparkle dot
    c.circle(cx - int(r * 0.05), cy - int(r * 0.62), int(r * 0.09),
             (255, 255, 255), soft=0.5)


def draw_puppy(c):
    # ---- floppy ears first (behind the head) ----
    # left ear: long, hanging down the left side
    c.rot_ellipse(208, 575, 108, 255, 24, EAR, soft=2.0)
    c.rot_ellipse(230, 580, 80, 222, 24, EAR_DARK, soft=2.0)
    c.rot_ellipse(248, 575, 54, 190, 24, EAR_LIGHT, alpha=0.55, soft=2.0)
    # right ear: mirror
    c.rot_ellipse(816, 575, 108, 255, -24, EAR, soft=2.0)
    c.rot_ellipse(794, 580, 80, 222, -24, EAR_DARK, soft=2.0)
    c.rot_ellipse(776, 575, 54, 190, -24, EAR_LIGHT, alpha=0.55, soft=2.0)

    # ---- head ----
    c.ellipse(512, 480, 330, 305, FUR, soft=2.0)
    fur_gradient(c, 512, 480, 330, 305)
    # forehead tuft: one wide, flat swirl of hair hugging the top of the head
    c.ellipse(452, 232, 66, 44, FUR, soft=2.0)
    c.ellipse(512, 218, 72, 48, FUR_LIGHT, soft=2.0)
    c.ellipse(572, 232, 66, 44, FUR, soft=2.0)
    c.soft_blob(512, 222, 95, 42, FUR_LIGHT, 0.5)

    # ---- muzzle ----
    c.ellipse(512, 640, 205, 140, MUZZLE, soft=2.0)
    c.ellipse(512, 655, 165, 105, (252, 240, 210), soft=2.0)

    # ---- eyes: big, round, looking at the viewer ----
    draw_eye(c, 392, 420, 62)
    draw_eye(c, 632, 420, 62)
    # gentle upper lids / lashes hint
    c.curve([(330, 372), (392, 348), (454, 372)], 7, FUR_DARK, alpha=0.85)
    c.curve([(570, 372), (632, 348), (694, 372)], 7, FUR_DARK, alpha=0.85)

    # ---- blush ----
    c.soft_blob(300, 545, 62, 40, BLUSH, 0.55)
    c.soft_blob(724, 545, 62, 40, BLUSH, 0.55)

    # ---- nose ----
    c.ellipse(512, 585, 62, 44, NOSE, soft=1.5)
    c.ellipse(512, 578, 44, 28, (110, 68, 52), soft=1.5)
    c.ellipse(494, 572, 16, 10, NOSE_HI, alpha=0.9, soft=1.0)
    # nostrils
    c.ellipse(478, 592, 10, 7, (40, 22, 16), soft=1.0)
    c.ellipse(546, 592, 10, 7, (40, 22, 16), soft=1.0)

    # ---- mouth + little tongue ----
    c.curve([(512, 628), (512, 655), (478, 678), (452, 668)], 6, MOUTH)
    c.curve([(512, 628), (512, 655), (546, 678), (572, 668)], 6, MOUTH)
    # tongue peeking out, slightly to the puppy's left
    c.rounded_rect(472, 668, 552, 752, 34, TONGUE)
    c.ellipse(512, 748, 40, 16, TONGUE, soft=1.5)
    c.ellipse(512, 700, 26, 34, TONGUE_DARK, alpha=0.35, soft=2.0)
    c.thick_line(512, 690, 512, 742, 4, TONGUE_DARK, alpha=0.45)

    # ---- collar with a golden heart tag ----
    c.curve([(300, 742), (400, 782), (512, 792), (624, 782), (724, 742)],
            26, COLLAR, alpha=0.95)
    c.circle(512, 812, 30, GOLD, soft=1.5)
    c.circle(512, 812, 22, (246, 210, 120), soft=1.0)
    heart(c, 512, 812, 11, COLLAR, 0.95)

    # ---- two tiny front paws at the bottom ----
    c.ellipse(392, 905, 118, 72, FUR, soft=2.0)
    c.ellipse(632, 905, 118, 72, FUR, soft=2.0)
    c.ellipse(392, 890, 92, 50, FUR_LIGHT, soft=2.0)
    c.ellipse(632, 890, 92, 50, FUR_LIGHT, soft=2.0)
    # toe lines
    for dx in (-38, 0, 38):
        c.thick_line(392 + dx, 872, 392 + dx, 918, 4, FUR_DARK, alpha=0.5)
        c.thick_line(632 + dx, 872, 632 + dx, 918, 4, FUR_DARK, alpha=0.5)
    # soft ground shadow under the paws
    c.soft_blob(512, 968, 300, 26, (210, 165, 115), 0.35)


def write_png(c, path):
    """Minimal PNG writer: filter 0 per row, zlib level 9."""
    raw = bytearray()
    for y in range(c.h):
        raw.append(0)
        i = y * c.w * 3
        raw += c.px[i:i + c.w * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", c.w, c.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    c = Canvas(W, H, (253, 243, 227))
    draw_background(c)
    draw_puppy(c)
    n = write_png(c, OUT_PATH)
    print(f"wrote {OUT_PATH} ({n} bytes, {W}x{H})")


if __name__ == "__main__":
    main()
