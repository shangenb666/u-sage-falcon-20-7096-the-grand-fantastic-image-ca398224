#!/usr/bin/env python3
"""The Grand Fantastic Image - one PNG, standard library only.

A colossal whale-shaped island-city drifts above a sea of clouds at
dawn: lit windows along its flank, tiny roofed houses and pine trees on
its back, waterfalls pouring off its fins and belly into the mist, a
ringed moon still up, and silhouetted cliffs in the foreground. No
people anywhere. Drawn procedurally with a hand-written PNG encoder.
"""
import math
import random
import struct
import zlib

W = H = 1024


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def blend(self, x, y, c, a):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            for k in range(3):
                self.px[i + k] = int(self.px[i + k] * (1 - a) + c[k] * a)

    def rect(self, x0, y0, x1, y1, c):
        x0, x1 = max(0, int(x0)), min(self.w, int(x1))
        if x1 <= x0:
            return
        row = bytes(c) * (x1 - x0)
        for y in range(max(0, int(y0)), min(self.h, int(y1))):
            i = (y * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def sky(self, stops):
        for y in range(self.h):
            t = y / self.h
            for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
                if t0 <= t <= t1:
                    f = (t - t0) / max(1e-9, t1 - t0)
                    c = tuple(int(c0[k] + (c1[k] - c0[k]) * f) for k in range(3))
                    break
            else:
                c = stops[-1][1]
            self.rect(0, y, self.w, y + 1, c)

    def ellipse(self, cx, cy, rx, ry, c):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.rect(cx - dx, y, cx + dx, y + 1, c)

    def circle(self, cx, cy, r, c):
        self.ellipse(cx, cy, r, r, c)

    def glow(self, cx, cy, r, c, strength=0.55):
        for y in range(int(cy - r), int(cy + r) + 1):
            for x in range(int(cx - r), int(cx + r) + 1):
                d = math.hypot(x - cx, y - cy) / r
                if d < 1:
                    self.blend(x, y, c, strength * (1 - d) ** 2)

    def poly(self, pts, c, alpha=None):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                if alpha is None:
                    self.rect(xs[i], y, xs[i + 1], y + 1, c)
                else:
                    for x in range(int(xs[i]), int(xs[i + 1])):
                        self.blend(x, y, c, alpha)

    def line(self, x0, y0, x1, y1, c, width=5):
        steps = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, c)

    def arc(self, cx, cy, r, a0, a1, c, width=5):
        prev = None
        for i in range(61):
            a = a0 + (a1 - a0) * i / 60
            p = (cx + r * math.cos(a), cy + r * math.sin(a))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], c, width)
            prev = p

    def earc(self, cx, cy, rx, ry, a0, a1, c, width=5):
        """Arc along an ellipse (for rim light on a flattened body)."""
        prev = None
        for i in range(81):
            a = a0 + (a1 - a0) * i / 80
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], c, width)
            prev = p

    def png(self):
        raw = b"".join(b"\x00" + bytes(self.px[y * self.w * 3:(y + 1) * self.w * 3])
                       for y in range(self.h))

        def chunk(tag, data):
            return (struct.pack(">I", len(data)) + tag + data
                    + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def pine(cv, x, y, s, c):
    cv.rect(x - 3 * s, y - 14 * s, x + 3 * s, y, (46, 32, 26))
    for i in range(3):
        wdt = (26 - i * 6) * s
        top = y - (58 - i * 16) * s
        cv.poly([(x - wdt, top + 30 * s), (x + wdt, top + 30 * s), (x, top)], c)


def house(cv, x, y, s, wall, roof):
    cv.rect(x - 26 * s, y - 34 * s, x + 26 * s, y, wall)
    cv.poly([(x - 34 * s, y - 32 * s), (x + 34 * s, y - 32 * s), (x, y - 62 * s)], roof)
    cv.rect(x - 7 * s, y - 24 * s, x + 7 * s, y - 8 * s, (255, 205, 110))
    cv.glow(x, y - 16 * s, 26 * s, (255, 190, 90), 0.35)


def waterfall(cv, x, y0, y1, width, rng):
    # Spaced strands with gaps, so it reads as falling water, not a pillar.
    for i in range(0, width, 4):
        xx = x + i - width // 2
        sway = int(7 * math.sin((y1 - y0) / 90 + i))
        col = (205, 240, 252) if i % 8 else (160, 215, 242)
        cv.line(xx, y0, xx + sway, y1, col, 3)
    for _ in range(26):
        cv.circle(x + rng.uniform(-width, width), y1 + rng.uniform(-8, 22),
                  rng.uniform(4, 13), (235, 248, 255))
    cv.glow(x, y1, width * 2.2, (200, 235, 255), 0.30)


def draw():
    rng = random.Random(20261212)
    cv = Canvas(W, H)
    # Dawn sky: indigo zenith melting through teal to a peach horizon.
    cv.sky([(0.0, (24, 26, 72)), (0.30, (62, 70, 132)), (0.52, (110, 130, 170)),
            (0.68, (240, 170, 126)), (0.82, (252, 210, 156)), (1.0, (250, 224, 182))])
    # Stars fading out toward the horizon.
    for _ in range(260):
        x, y = rng.uniform(0, W), rng.uniform(0, 520)
        b = int(255 * (1 - y / 620) * rng.uniform(0.35, 1.0))
        cv.circle(x, y, rng.choice([1.4, 1.8, 2.4]), (b, b, min(255, b + 20)))
    # Low sun glow on the left horizon.
    cv.glow(150, 700, 380, (255, 190, 110), 0.55)
    cv.circle(150, 700, 52, (255, 226, 160))
    # Ringed moon, upper right.
    cv.glow(812, 168, 190, (200, 215, 255), 0.35)
    cv.circle(812, 168, 84, (232, 238, 250))
    cv.circle(780, 140, 18, (205, 215, 235))
    cv.circle(845, 196, 13, (205, 215, 235))
    cv.circle(828, 128, 9, (212, 222, 240))
    for rx, ry, col, wd in [(168, 40, (250, 215, 160), 9), (196, 50, (220, 190, 150), 6),
                            (142, 32, (255, 235, 190), 5)]:
        prev = None
        for i in range(121):
            a = i * math.tau / 120
            p = (812 + rx * math.cos(a), 168 + ry * math.sin(a))
            if prev and not (math.sin(a) < 0 and abs(math.cos(a)) < 0.82):
                cv.line(prev[0], prev[1], p[0], p[1], col, wd)
            prev = p
    # Distant mountain ranges, two depths of haze.
    cv.poly([(0, 640), (150, 500), (300, 610), (470, 480), (640, 600),
             (800, 510), (1024, 620), (1024, 760), (0, 760)], (86, 92, 140))
    cv.poly([(0, 700), (200, 580), (390, 680), (580, 565), (770, 675),
             (930, 590), (1024, 660), (1024, 800), (0, 800)], (58, 66, 112))

    # ---- The whale-island-city ----
    # Tail fluke sweeping up at the right.
    cv.poly([(770, 470), (920, 330), (946, 420), (884, 452), (952, 540),
             (860, 556), (778, 540)], (52, 84, 128))
    cv.poly([(770, 470), (920, 330), (946, 420), (884, 452)], (74, 112, 158))
    # Body: layered ellipses for a rounded, tapering mass.
    cv.ellipse(470, 500, 380, 168, (52, 84, 128))
    cv.ellipse(440, 478, 372, 158, (66, 104, 150))
    cv.ellipse(420, 452, 350, 138, (84, 126, 172))
    # Pale belly with throat grooves.
    cv.ellipse(430, 578, 302, 90, (196, 220, 234))
    for i in range(5):
        cv.earc(430, 578, 284 - i * 34, 80 - i * 12, math.pi * 0.18, math.pi * 0.82,
                (158, 190, 212), 4)
    # Dawn rim light hugging the curve of the back.
    cv.earc(440, 478, 366, 152, math.pi * 1.06, math.pi * 1.86, (255, 205, 150), 9)
    cv.earc(440, 478, 350, 142, math.pi * 1.12, math.pi * 1.70, (255, 232, 190), 5)
    # Pectoral fin, reaching down like a wing.
    cv.poly([(520, 580), (660, 740), (700, 736), (610, 560)], (58, 94, 140))
    cv.poly([(520, 580), (660, 740), (676, 736), (586, 566)], (78, 118, 162))
    # Gentle eye and mouth line near the head (left).
    cv.circle(196, 500, 17, (18, 26, 44))
    cv.circle(202, 493, 6, (255, 255, 255))
    cv.earc(360, 500, 250, 118, math.pi * 0.58, math.pi * 0.94, (40, 66, 104), 6)
    # Lit windows in two tidy rows along the flank, like a harbour town.
    for row, yy in enumerate((424, 462)):
        for x in range(268 + row * 26, 752, 52):
            if rng.random() < 0.22:
                continue
            y = yy + 26 * math.sin((x - 240) / 540 * math.pi)
            cv.rect(x, y, x + 11, y + 14, (255, 208, 116))
            cv.glow(x + 5, y + 7, 20, (255, 190, 90), 0.30)
    for _ in range(30):
        cv.circle(rng.uniform(180, 800), rng.uniform(400, 560),
                  rng.uniform(3, 7), (150, 195, 220))
    # The city on its back: houses, pines, a lighthouse at the head.
    ridge = [(250, 372), (330, 338), (420, 322), (520, 326), (620, 348), (710, 384)]
    for (x, y), s, wall, roof in [
            ((300, 352), 0.9, (238, 226, 205), (178, 84, 70)),
            ((392, 328), 1.15, (245, 235, 214), (150, 74, 84)),
            ((492, 324), 1.0, (232, 220, 200), (96, 110, 150)),
            ((586, 340), 0.85, (240, 228, 206), (178, 120, 70)),
            ((668, 366), 0.7, (236, 224, 202), (150, 84, 90))]:
        house(cv, x, y, s, wall, roof)
    for x, y, s in [(258, 366, 0.9), (348, 336, 1.1), (448, 324, 0.95),
                    (545, 330, 1.05), (632, 354, 0.85), (716, 392, 0.75), (222, 392, 0.7)]:
        pine(cv, x, y, s, (30, 74, 66))
    # Lighthouse with a sweeping beam.
    cv.poly([(196, 404), (222, 404), (216, 316), (202, 316)], (244, 240, 232))
    cv.rect(200, 352, 218, 372, (208, 76, 70))
    cv.rect(198, 306, 220, 320, (52, 58, 84))
    cv.circle(209, 300, 10, (255, 224, 130))
    cv.poly([(209, 300), (30, 210), (44, 300)], (255, 236, 170), alpha=0.30)
    cv.glow(209, 300, 60, (255, 230, 150), 0.6)
    # Waterfalls off belly, fin and tail into the cloud sea.
    waterfall(cv, 330, 648, 880, 30, rng)
    waterfall(cv, 560, 662, 905, 22, rng)
    waterfall(cv, 672, 724, 920, 18, rng)
    waterfall(cv, 884, 548, 860, 16, rng)

    # ---- Sea of clouds, layered front to back ----
    for layer, (base, col, hi) in enumerate([
            (800, (238, 205, 185), (252, 230, 205)),
            (862, (244, 218, 198), (255, 242, 224)),
            (932, (250, 232, 214), (255, 250, 240))]):
        for x in range(-80, W + 80, 92):
            cx = x + rng.uniform(-26, 26)
            cy = base + rng.uniform(-16, 16)
            rx, ry = rng.uniform(95, 165), rng.uniform(34, 54)
            cv.ellipse(cx, cy + 12, rx, ry, col)
            cv.ellipse(cx - 14, cy - 8, rx * 0.82, ry * 0.8, hi)
    # Birds, tiny and far.
    for bx, by, s in [(300, 210, 16), (362, 182, 12), (660, 250, 14),
                      (716, 218, 10), (180, 300, 12), (560, 150, 11)]:
        cv.arc(bx - s, by, s, math.pi * 1.15, math.pi * 1.95, (30, 36, 66), 4)
        cv.arc(bx + s, by, s, math.pi * 1.05, math.pi * 1.85, (30, 36, 66), 4)
    # Foreground silhouetted cliffs with pines, framing the scene.
    cv.poly([(0, 1024), (0, 800), (90, 756), (190, 838), (250, 1024)], (24, 30, 56))
    cv.poly([(1024, 1024), (1024, 826), (940, 776), (850, 858), (790, 1024)], (24, 30, 56))
    for x, y, s in [(52, 806, 1.5), (118, 792, 1.15), (176, 856, 1.3),
                    (972, 830, 1.45), (908, 824, 1.1), (852, 884, 1.25)]:
        pine(cv, x, y, s, (16, 24, 46))
    # Warm window sparks on the cliffs: the city continues below.
    for x, y in [(70, 910), (128, 950), (946, 930), (892, 966)]:
        cv.rect(x, y, x + 10, y + 13, (255, 208, 116))
        cv.glow(x + 5, y + 6, 22, (255, 190, 90), 0.35)
    return cv


def main() -> None:
    data = draw().png()
    try:
        with open("/output/entry.png", "wb") as handle:
            handle.write(data)
    except OSError:
        pass
    print(f"grand fantastic image: {len(data)} bytes")


if __name__ == "__main__":
    main()
