#!/usr/bin/env python3
"""One Image: Santa's Reindeer Caught Napping on the Job.

A pure-stdlib Python program that draws ONE wordless 1024x1024 PNG.

Scene choices (the gag must read at thumbnail size in ~2 seconds):
  * One huge focal character: a reindeer sprawled flat on its side in
    the snow, head pillowed on its folded front legs, eyes shut, red
    nose glowing, big "Zzz" symbols drifting up from its head.
  * The joke props: its harness is only half on -- one red strap with
    gold bells sits across its chest while the other strap has slipped
    off and lies in a loose loop on the snow, still hooked around one
    outstretched hoof. The reins trail slack across the snow to the
    sleigh, which waits behind it, loaded with a bulging gift sack.
  * Supporting details: a tilted alarm clock half-buried by its nose
    (overslept!), an untouched carrot, a Santa hat flopped over one
    antler, a warm lantern on the sleigh, moon, stars and pines.

No words or letters are drawn anywhere in the image; the Zzz are plain
zig-zag symbols. No third-party libraries: the PNG is encoded by hand
(zlib + struct) and the scene is drawn with a small software
rasterizer (ellipses, polygons, thick lines, beziers, glows).
Deterministic: identical bytes on every run.

Usage:
    MAKEFUN_OUTPUT_DIR=/tmp/out-santa python3 main.py
    # writes $MAKEFUN_OUTPUT_DIR/entry.png (default dir: /output)
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024


# ---------------------------------------------------------------- PNG encoder

def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(path, rgb, width, height):
    """Write raw RGB bytes (width*height*3) as a PNG, filter 0 rows."""
    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += _chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------- colours

def mix(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


# ---------------------------------------------------------------- canvas

class Canvas:
    def __init__(self, width, height, fill=(0, 0, 0)):
        self.w = width
        self.h = height
        self.px = bytearray(bytes(fill) * (width * height))

    def _rowfill(self, y, x0, x1, c):
        x0 = max(0, x0)
        x1 = min(self.w, x1)
        n = x1 - x0
        if n <= 0 or not (0 <= y < self.h):
            return
        i = (y * self.w + x0) * 3
        self.px[i:i + 3 * n] = bytes(c) * n

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def blend(self, x, y, c, a):
        if 0 <= x < self.w and 0 <= y < self.h and a > 0:
            i = (y * self.w + x) * 3
            for k in range(3):
                self.px[i + k] = int(self.px[i + k] * (1 - a) + c[k] * a)

    def rect(self, x0, y0, x1, y1, c, a=1.0):
        x0 = max(0, int(x0)); y0 = max(0, int(y0))
        x1 = min(self.w, int(x1)); y1 = min(self.h, int(y1))
        if a >= 1.0:
            for y in range(y0, y1):
                self._rowfill(y, x0, x1, c)
        else:
            for y in range(y0, y1):
                for x in range(x0, x1):
                    self.blend(x, y, c, a)

    def vgrad(self, c_top, c_bottom, y1=None):
        y1 = self.h if y1 is None else y1
        for y in range(y1):
            t = y / max(1, y1 - 1)
            self.rect(0, y, self.w, y + 1, mix(c_top, c_bottom, t))

    def ellipse(self, cx, cy, rx, ry, c, a=1.0):
        rx = max(1, int(rx)); ry = max(1, int(ry))
        for y in range(int(cy - ry), int(cy + ry) + 1):
            dy = (y - cy) / ry
            if abs(dy) > 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            x0, x1 = int(cx - dx), int(cx + dx) + 1
            if a >= 1.0:
                self._rowfill(y, x0, x1, c)
            else:
                for x in range(max(0, x0), min(self.w, x1)):
                    self.blend(x, y, c, a)

    def circle(self, cx, cy, r, c, a=1.0):
        self.ellipse(cx, cy, r, r, c, a)

    def rellipse(self, cx, cy, rx, ry, ang, c):
        """Filled ellipse rotated by ang radians (bounding-box scan)."""
        ca, sa = math.cos(ang), math.sin(ang)
        ext = int(math.hypot(rx, ry)) + 2
        for y in range(int(cy - ext), int(cy + ext) + 1):
            if not (0 <= y < self.h):
                continue
            run = None
            for x in range(int(cx - ext), int(cx + ext) + 1):
                dx, dy = x - cx, y - cy
                u = (dx * ca + dy * sa) / rx
                v = (-dx * sa + dy * ca) / ry
                inside = u * u + v * v <= 1.0
                if inside and run is None:
                    run = x
                elif not inside and run is not None:
                    self._rowfill(y, run, x, c)
                    run = None
            if run is not None:
                self._rowfill(y, run, int(cx + ext) + 1, c)

    def polygon(self, pts, c, a=1.0):
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        y0, y1 = int(min(ys)), int(max(ys))
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x1, y1p = pts[i]
                x2, y2p = pts[(i + 1) % n]
                if (y1p <= y < y2p) or (y2p <= y < y1p):
                    t = (y - y1p) / (y2p - y1p)
                    xs.append(x1 + t * (x2 - x1))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                x0, x1 = int(xs[j]), int(xs[j + 1]) + 1
                if a >= 1.0:
                    self._rowfill(y, x0, x1, c)
                else:
                    for x in range(max(0, x0), min(self.w, x1)):
                        self.blend(x, y, c, a)

    def line(self, x0, y0, x1, y1, c, w=1, a=1.0):
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        dx = abs(x1 - x0); dy = abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        x, y = x0, y0
        r = max(0, w // 2)
        while True:
            if w >= 7:  # round brush for thick strokes
                self.circle(x, y, r, c, a)
            else:
                for oy in range(-r, r + 1):
                    for ox in range(-r, r + 1):
                        if a >= 1.0:
                            self.set(x + ox, y + oy, c)
                        else:
                            self.blend(x + ox, y + oy, c, a)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy; x += sx
            if e2 < dx:
                err += dx; y += sy

    def polyline(self, pts, c, w=3, a=1.0):
        for i in range(len(pts) - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                      c, w, a)

    def bezier(self, p0, p1, p2, c, w=3, a=1.0, steps=60):
        """Quadratic bezier stroke."""
        prev = p0
        for i in range(1, steps + 1):
            t = i / steps
            x = ((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0]
                 + t * t * p2[0])
            y = ((1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1]
                 + t * t * p2[1])
            self.line(prev[0], prev[1], x, y, c, w, a)
            prev = (x, y)

    def arc(self, cx, cy, r, a0, a1, c, w=3):
        steps = max(8, int(abs(a1 - a0) * r / 3))
        px = py = None
        for i in range(steps + 1):
            t = a0 + (a1 - a0) * i / steps
            x = cx + r * math.cos(t)
            y = cy + r * math.sin(t)
            if px is not None:
                self.line(px, py, x, y, c, w)
            px, py = x, y

    def glow(self, cx, cy, radius, c, strength=1.0):
        px = self.px
        r = int(radius)
        cr, cg, cb = c
        base = 0.55 * strength
        x0 = max(0, int(cx - r)); x1 = min(self.w, int(cx + r) + 1)
        y0 = max(0, int(cy - r)); y1 = min(self.h, int(cy + r) + 1)
        for y in range(y0, y1):
            dy = (y - cy) / radius
            for x in range(x0, x1):
                dx = (x - cx) / radius
                d2 = dx * dx + dy * dy
                if d2 >= 1:
                    continue
                d = math.sqrt(d2)
                a = (1 - d) * (1 - d) * base
                i = (y * self.w + x) * 3
                px[i] = int(px[i] * (1 - a) + cr * a)
                px[i + 1] = int(px[i + 1] * (1 - a) + cg * a)
                px[i + 2] = int(px[i + 2] * (1 - a) + cb * a)

    def vignette(self, strength=0.35):
        px = self.px
        cx, cy = self.w / 2, self.h / 2
        maxd = math.hypot(cx, cy)
        for y in range(0, self.h, 2):
            dy = (y - cy) / maxd
            for x in range(0, self.w, 2):
                dx = (x - cx) / maxd
                a = (dx * dx + dy * dy) * strength
                if a <= 0:
                    continue
                i = (y * self.w + x) * 3
                px[i] = int(px[i] * (1 - a) + 4 * a)
                px[i + 1] = int(px[i + 1] * (1 - a) + 6 * a)
                px[i + 2] = int(px[i + 2] * (1 - a) + 18 * a)


# ---------------------------------------------------------------- palette

SKY_TOP = (13, 22, 58)
SKY_BOT = (52, 74, 128)
SNOW = (238, 244, 252)
SNOW_SHADE = (196, 212, 238)
PINE = (18, 52, 54)
PINE_LIT = (28, 76, 74)
BROWN = (146, 94, 58)
BROWN_DARK = (112, 68, 40)
BROWN_LIGHT = (186, 134, 92)
CREAM = (240, 220, 192)
ANTLER = (96, 66, 42)
RED = (196, 34, 44)
RED_DARK = (150, 24, 34)
GOLD = (244, 190, 64)
GOLD_DARK = (206, 150, 40)
SACK = (44, 110, 66)
SACK_DARK = (32, 86, 50)
INK = (38, 26, 20)


def lcg(seed):
    """Tiny deterministic pseudo-random source for stars/snow."""
    state = seed
    while True:
        state = (state * 1103515245 + 12345) & 0x7FFFFFFF
        yield state / 0x7FFFFFFF


# ---------------------------------------------------------------- scenery

def draw_sky(cv):
    cv.vgrad(SKY_TOP, SKY_BOT, y1=720)
    cv.rect(0, 720, W, H, SKY_BOT)
    # stars
    rnd = lcg(20261224)
    for _ in range(170):
        x = int(next(rnd) * W)
        y = int(next(rnd) * 600)
        r = 1 + int(next(rnd) * 3)
        b = 150 + int(next(rnd) * 105)
        cv.circle(x, y, r, (b, b, min(255, b + 25)))
        if r >= 3:  # sparkle cross on the brightest few
            cv.line(x - 7, y, x + 7, y, (200, 214, 255), 2)
            cv.line(x, y - 7, x, y + 7, (200, 214, 255), 2)
    # moon, top right, with a warm halo
    cv.glow(856, 148, 230, (255, 236, 190), 0.85)
    cv.circle(856, 148, 84, (250, 240, 205))
    cv.circle(856, 148, 84, (252, 244, 216))
    for (x, y, r) in ((824, 118, 15), (884, 176, 11), (862, 104, 8),
                      (820, 182, 9)):
        cv.circle(x, y, r, (236, 222, 182))
    cv.arc(856, 148, 84, 0.35 * math.pi, 1.15 * math.pi, (228, 210, 168), 5)


def draw_pine(cv, cx, base_y, h, c=PINE, lit=PINE_LIT):
    """Layered pine silhouette with a dusting of snow."""
    cv.rect(cx - 9, base_y - 34, cx + 9, base_y, (70, 48, 32))
    tiers = 4
    for i in range(tiers):
        t = i / tiers
        half = int((1 - t * 0.72) * h * 0.30)
        top_y = base_y - 26 - int(h * (0.30 + 0.70 * t))
        bot_y = base_y - 26 - int(h * (0.30 * t))
        cv.polygon([(cx - half, bot_y), (cx + half, bot_y), (cx, top_y)], c)
        cv.polygon([(cx - half, bot_y), (cx, bot_y), (cx, top_y)], lit)
        # snow along the lower edge of each tier
        cv.line(cx - half + 6, bot_y - 3, cx - 4, bot_y - 3, SNOW, 5)
        cv.line(cx + 4, bot_y - 3, cx + half - 6, bot_y - 3, SNOW_SHADE, 5)


def draw_snow_ground(cv):
    # rolling hill: filled sine silhouette
    pts = []
    for x in range(0, W + 1, 16):
        y = 690 + 26 * math.sin(x / 210.0) + 12 * math.sin(x / 83.0 + 1.7)
        pts.append((x, y))
    cv.polygon(pts + [(W, H), (0, H)], SNOW)
    # shaded drift band lower down for depth
    pts2 = [(x, 880 + 20 * math.sin(x / 260.0 + 0.6)) for x in range(0, W + 1, 16)]
    cv.polygon(pts2 + [(W, H), (0, H)], mix(SNOW, SNOW_SHADE, 0.55))
    # sparkle dots
    rnd = lcg(777)
    for _ in range(90):
        x = int(next(rnd) * W)
        y = 720 + int(next(rnd) * 290)
        cv.circle(x, y, 2, (255, 255, 255))
    # a little snowman witness at the far left, hands on hips, unimpressed
    cv.ellipse(64, 726, 34, 26, SNOW)
    cv.circle(64, 686, 24, SNOW)
    cv.circle(64, 648, 17, SNOW)
    cv.circle(58, 644, 3, INK)
    cv.circle(71, 644, 3, INK)
    cv.polygon([(64, 650), (64, 657), (86, 653)], (238, 128, 44))  # carrot nose
    cv.arc(64, 664, 8, 1.15 * math.pi, 1.85 * math.pi, INK, 3)     # frown
    cv.line(44, 690, 22, 716, (96, 66, 42), 5)                     # stick arms
    cv.line(84, 690, 106, 716, (96, 66, 42), 5)
    cv.rect(46, 664, 82, 674, RED)                                 # scarf
    cv.rect(72, 674, 84, 706, RED_DARK)


# ---------------------------------------------------------------- the sleigh

def draw_sleigh(cv):
    """Santa's sleigh waiting behind the reindeer, sack bulging."""
    # soft shadow on the snow
    cv.ellipse(800, 742, 210, 24, SNOW_SHADE)
    # gift sack first (behind the sleigh body)
    cv.ellipse(838, 512, 118, 104, SACK)
    cv.ellipse(806, 478, 84, 74, shade(SACK, 1.12))
    cv.polygon([(786, 428), (884, 428), (856, 478), (814, 478)], SACK_DARK)
    cv.rect(782, 420, 888, 440, (120, 84, 48))           # tied neck band
    # presents poking out of the top
    cv.rect(792, 372, 850, 428, (64, 110, 200))          # blue box
    cv.rect(814, 372, 828, 428, GOLD)
    cv.rect(792, 394, 850, 406, GOLD)
    cv.rect(848, 388, 898, 436, (226, 70, 90))           # pink box
    cv.rect(866, 388, 880, 436, (250, 240, 205))
    cv.circle(806, 366, 12, GOLD)                        # bow blobs
    cv.circle(838, 366, 12, GOLD)
    # a teddy bear peeking out, also waiting
    cv.circle(918, 452, 26, BROWN_LIGHT)
    cv.circle(898, 432, 11, BROWN_LIGHT)
    cv.circle(938, 432, 11, BROWN_LIGHT)
    cv.circle(898, 432, 5, CREAM)
    cv.circle(938, 432, 5, CREAM)
    cv.ellipse(918, 462, 13, 10, CREAM)
    cv.circle(909, 448, 3, INK)
    cv.circle(927, 448, 3, INK)
    cv.circle(918, 458, 4, INK)
    # sleigh body: classic curved hull
    hull = [(648, 596), (700, 560), (920, 560), (972, 596),
            (946, 672), (700, 688), (664, 648)]
    cv.polygon(hull, RED)
    cv.polygon([(648, 596), (700, 560), (920, 560), (972, 596),
                (958, 622), (664, 622)], RED_DARK)
    cv.polyline([(648, 596), (700, 560), (920, 560), (972, 596)], GOLD, 9)
    # gold swirl decoration on the side
    cv.arc(806, 642, 26, 0.2 * math.pi, 1.9 * math.pi, GOLD, 7)
    cv.circle(806, 642, 7, GOLD)
    cv.arc(892, 640, 17, 1.1 * math.pi, 2.8 * math.pi, GOLD, 6)
    # seat back
    cv.polygon([(916, 560), (972, 596), (958, 622), (916, 600)], RED_DARK)
    # runners: long gold blades with curled fronts
    cv.line(640, 724, 966, 724, GOLD_DARK, 10)
    cv.arc(640, 694, 32, 0.5 * math.pi, 1.55 * math.pi, GOLD_DARK, 10)
    cv.line(700, 688, 700, 720, GOLD_DARK, 9)
    cv.line(900, 682, 900, 720, GOLD_DARK, 9)
    # lantern hanging at the front, warm glow spilling on the snow
    cv.bezier((676, 566), (648, 500), (616, 492), GOLD_DARK, 8)  # post
    cv.glow(612, 528, 150, (255, 196, 110), 0.9)
    cv.line(616, 492, 612, 508, INK, 5)
    cv.rect(594, 508, 630, 554, (70, 52, 34))
    cv.rect(600, 516, 624, 546, (255, 214, 130))
    cv.circle(612, 531, 9, (255, 244, 200))
    cv.polygon([(590, 510), (634, 510), (612, 492)], (70, 52, 34))


# ---------------------------------------------------------------- reindeer

def draw_antler(cv, base, flip):
    """One big branching antler. flip=+1 leans right, -1 leans left."""
    bx, by = base
    main = [(bx, by), (bx + flip * 26, by - 78), (bx + flip * 66, by - 142),
            (bx + flip * 118, by - 178)]
    cv.polyline(main, ANTLER, 17)
    cv.polyline(main, shade(ANTLER, 1.25), 8)
    # tines
    cv.line(bx + flip * 20, by - 60, bx + flip * 74, by - 96, ANTLER, 12)
    cv.line(bx + flip * 52, by - 122, bx + flip * 116, by - 140, ANTLER, 11)
    cv.line(bx + flip * 92, by - 160, bx + flip * 150, by - 158, ANTLER, 10)
    cv.line(bx + flip * 118, by - 178, bx + flip * 138, by - 214, ANTLER, 10)


def bell(cv, cx, cy, r=15):
    cv.circle(cx, cy, r, GOLD)
    cv.circle(cx - r // 3, cy - r // 3, max(3, r // 3), (255, 230, 160))
    cv.line(cx - r + 3, cy + r // 3, cx + r - 3, cy + r // 3, GOLD_DARK, 4)
    cv.circle(cx, cy + r // 2, 4, GOLD_DARK)


def draw_reindeer(cv):
    # shadow / flattened snow bed where it sprawled
    cv.ellipse(400, 892, 330, 42, SNOW_SHADE)
    cv.ellipse(400, 884, 300, 36, mix(SNOW, SNOW_SHADE, 0.4))

    # ---- far-side legs (darker), sprawled out behind the body
    cv.rellipse(560, 852, 120, 34, 0.25, BROWN_DARK)     # hind leg stretched
    cv.rellipse(668, 884, 34, 24, 0.25, INK)             # its hoof
    cv.rellipse(300, 866, 105, 30, -0.12, BROWN_DARK)    # front leg stretched

    # ---- body: big barrel lying on its side
    cv.ellipse(420, 752, 268, 142, BROWN)
    cv.ellipse(420, 716, 252, 118, shade(BROWN, 1.08))
    # cream belly patch
    cv.ellipse(448, 806, 196, 84, CREAM)
    cv.ellipse(448, 792, 178, 72, shade(CREAM, 1.04))
    # dappled spots on the flank
    for (x, y, r) in ((520, 690, 17), (586, 724, 13), (472, 664, 12),
                      (620, 676, 10)):
        cv.ellipse(x, y, r, int(r * 0.7), shade(CREAM, 0.96), a=0.85)
    # fluffy tail puff at the rear
    cv.circle(682, 700, 40, CREAM)
    cv.circle(668, 682, 28, (252, 244, 228))

    # ---- near hind leg kicked up in the air, bent, hoof dangling
    cv.rellipse(596, 700, 92, 40, -0.55, BROWN)
    cv.rellipse(656, 640, 72, 30, 0.75, BROWN)
    cv.rellipse(692, 688, 30, 22, 0.75, INK)             # hoof in the air
    cv.ellipse(678, 668, 18, 11, CREAM)                  # fetlock fluff

    # ---- neck + head resting low, pillowed on folded front legs
    cv.rellipse(238, 742, 110, 78, 0.5, BROWN)           # neck
    # folded front legs as a pillow under the chin
    cv.rellipse(196, 866, 128, 36, -0.06, BROWN)
    cv.rellipse(210, 838, 112, 32, 0.10, shade(BROWN, 1.06))
    cv.rellipse(344, 848, 32, 23, 0.1, INK)              # hooves poking out
    cv.rellipse(306, 894, 32, 23, -0.06, INK)

    # antlers behind the head (drawn before the skull)
    draw_antler(cv, (206, 668), flip=-1)
    draw_antler(cv, (268, 656), flip=1)
    # Santa hat flopped over the left antler, pom-pom dangling
    cv.polygon([(96, 512), (172, 478), (184, 546), (112, 560)], RED)
    cv.rellipse(146, 554, 50, 16, -0.16, (252, 250, 246))
    cv.circle(178, 480, 18, (252, 250, 246))

    # head
    cv.ellipse(212, 758, 118, 96, BROWN)
    cv.ellipse(196, 736, 100, 80, shade(BROWN, 1.07))
    # muzzle reaching left-down toward the snow
    cv.rellipse(112, 806, 78, 52, 0.35, BROWN_LIGHT)
    cv.rellipse(96, 820, 56, 38, 0.35, CREAM)
    # the famous red nose, glowing softly
    cv.glow(58, 842, 84, (255, 90, 80), 0.8)
    cv.circle(56, 842, 30, (226, 40, 48))
    cv.circle(46, 830, 11, (255, 150, 140))
    # closed eye: a happy downward arc with lashes
    cv.arc(196, 744, 30, 0.12 * math.pi, 0.88 * math.pi, INK, 8)
    for (x, y, dx, dy) in ((172, 762, -8, 10), (196, 770, 0, 12),
                           (220, 762, 8, 10)):
        cv.line(x, y, x + dx, y + dy, INK, 5)
    # ear flopped sideways over the strap, fast asleep
    cv.rellipse(336, 688, 56, 25, 0.7, BROWN_DARK)
    cv.rellipse(338, 690, 38, 14, 0.7, (226, 170, 160))
    # rosy cheek + content little smile + a drool bubble of deep sleep
    cv.ellipse(150, 792, 26, 16, (238, 150, 140), a=0.75)
    cv.arc(120, 852, 22, 0.15 * math.pi, 0.75 * math.pi, INK, 6)
    cv.circle(88, 884, 13, (190, 224, 252), a=0.85)
    cv.circle(83, 879, 4, (255, 255, 255), a=0.9)

    # ---- harness, half on: chest strap with bells still in place
    strap = [(268, 640), (318, 648), (292, 852), (238, 844)]
    cv.polygon(strap, RED)
    cv.polyline([(268, 640), (318, 648), (292, 852)], RED_DARK, 6)
    for (x, y) in ((292, 692), (284, 752), (274, 812)):
        bell(cv, x, y, 17)
    # collar around the neck
    cv.bezier((196, 668), (150, 742), (196, 826), RED, 20)
    bell(cv, 168, 800, 16)

    # ---- the other strap: slipped off, loose loop on the snow,
    #      still hooked around the outstretched front hoof
    cv.bezier((300, 700), (430, 880), (560, 918), RED, 15)
    cv.bezier((560, 918), (660, 946), (700, 884), RED_DARK, 15)
    cv.bezier((700, 884), (724, 838), (668, 820), RED, 15)
    bell(cv, 492, 908, 16)
    bell(cv, 640, 928, 16)
    bell(cv, 706, 852, 15)
    # slack reins trailing from the collar across the snow to the sleigh
    cv.bezier((220, 700), (470, 800), (648, 640), (150, 96, 58), 8)
    cv.bezier((220, 716), (480, 836), (648, 664), (128, 80, 46), 8)


def draw_zzz(cv):
    """Three zig-zag sleep symbols drifting up from the head."""
    def zed(cx, cy, s, c, w):
        pts = [(cx - s, cy - s), (cx + s, cy - s),
               (cx - s, cy + s), (cx + s, cy + s)]
        # soft halo pass, then the solid stroke
        cv.polyline(pts, (120, 170, 240), w + 9)
        cv.polyline(pts, c, w)
    zed(316, 584, 26, (214, 234, 255), 13)
    zed(428, 478, 38, (226, 242, 255), 17)
    zed(556, 356, 54, (240, 248, 255), 22)


def draw_props(cv):
    # tilted alarm clock half-buried by the nose: overslept!
    cx, cy = 150, 952
    cv.ellipse(cx, cy + 34, 66, 14, SNOW_SHADE)
    cv.circle(cx - 44, cy - 48, 20, GOLD)                # bells
    cv.circle(cx + 44, cy - 48, 20, GOLD)
    cv.line(cx - 34, cy - 34, cx - 14, cy - 18, GOLD_DARK, 7)
    cv.line(cx + 34, cy - 34, cx + 14, cy - 18, GOLD_DARK, 7)
    cv.circle(cx, cy, 56, RED)
    cv.circle(cx, cy, 46, (252, 248, 238))
    for k in range(12):                                  # dot markers, no numerals
        a = k * math.pi / 6
        cv.circle(cx + int(38 * math.cos(a)), cy + int(38 * math.sin(a)),
                  4, INK)
    cv.line(cx, cy, cx, cy - 34, INK, 7)                 # hands at twelve...
    cv.line(cx, cy, cx + 26, cy + 8, INK, 7)             # ...and a bit past
    cv.circle(cx, cy, 7, RED)
    cv.line(cx - 36, cy + 48, cx - 48, cy + 66, GOLD_DARK, 7)   # feet
    cv.line(cx + 36, cy + 48, cx + 48, cy + 66, GOLD_DARK, 7)
    # untouched carrot lying in the snow, ignored
    cv.polygon([(330, 962), (344, 990), (452, 1002)], (238, 128, 44))
    cv.polygon([(330, 962), (344, 990), (452, 1002)], (238, 128, 44))
    for (x, y) in ((366, 976), (398, 986), (424, 994)):
        cv.line(x, y - 8, x + 4, y + 8, (206, 100, 28), 5)
    for (dx, dy) in ((-34, -22), (-40, 2), (-26, 22)):
        cv.line(334, 976, 334 + dx, 976 + dy, (64, 150, 70), 7)
    # a few hoofprints trailing in from the right, then stopping
    for (x, y) in ((880, 900), (796, 930), (716, 952)):
        cv.ellipse(x, y, 17, 10, SNOW_SHADE)
        cv.line(x, y - 9, x, y + 9, SNOW, 4)


def draw_snowfall(cv):
    rnd = lcg(4242)
    for _ in range(140):
        x = int(next(rnd) * W)
        y = int(next(rnd) * H)
        r = 2 + int(next(rnd) * 4)
        cv.circle(x, y, r, (255, 255, 255), a=0.55)


# ---------------------------------------------------------------- scene

def draw_scene(cv):
    draw_sky(cv)
    draw_pine(cv, 52, 730, 330)
    draw_pine(cv, 976, 724, 380)
    draw_pine(cv, 902, 706, 240)
    draw_snow_ground(cv)
    draw_sleigh(cv)
    draw_reindeer(cv)
    draw_zzz(cv)
    draw_props(cv)
    draw_snowfall(cv)
    cv.vignette(0.30)
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    path = os.path.join(out_dir, "entry.png")
    cv = Canvas(W, H)
    draw_scene(cv)
    size = write_png(path, bytes(cv.px), W, H)
    print(f"wrote {path} ({W}x{H}, {size} bytes)")


if __name__ == "__main__":
    main()
