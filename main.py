#!/usr/bin/env python3
"""Santa's reindeer caught napping on Christmas Eve.

A wordless procedural picture drawn with the standard library only:
a reindeer fast asleep in the snow, harness half on (collar buckled,
belly strap dangling loose), reins slack on the ground, while the
loaded sleigh waits and Santa stands by with his hands on his hips.
Rendered at 2x and box-downsampled for smooth edges; deterministic.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2                      # supersampling factor
CW, CH = W * SS, H * SS
px = bytearray(CW * CH * 3)


def put(x, y, c):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        px[i:i + 3] = bytes(c)


def blend(x, y, c, a):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        for k in range(3):
            px[i + k] = int(px[i + k] * (1 - a) + c[k] * a)


def rect(x0, y0, x1, y1, c):
    x0, y0, x1, y1 = int(x0 * SS), int(y0 * SS), int(x1 * SS), int(y1 * SS)
    row = bytes(c) * max(0, x1 - x0)
    for y in range(max(0, y0), min(CH, y1)):
        i = (y * CW + max(0, x0)) * 3
        px[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, c, rot=0.0):
    cr, sr = math.cos(rot), math.sin(rot)
    ext = math.hypot(rx, ry) + 2
    for y in range(int((cy - ext) * SS), int((cy + ext) * SS)):
        for x in range(int((cx - ext) * SS), int((cx + ext) * SS)):
            dx, dy = x / SS - cx, y / SS - cy
            u = (dx * cr + dy * sr) / rx
            v = (-dx * sr + dy * cr) / ry
            if u * u + v * v <= 1.0:
                put(x, y, c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def poly(points, c):
    ys = [p[1] for p in points]
    for y in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        fy = y / SS
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= fy < y2) or (y2 <= fy < y1):
                nodes.append(x1 + (fy - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            rect(nodes[i], fy, nodes[i + 1], fy + 1 / SS, c)


def thick_line(x1, y1, x2, y2, w, c):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * SS))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, c)


def curve(points, w, c):
    """Smooth stroke through control points (Catmull-Rom)."""
    pts = [points[0]] + list(points) + [points[-1]]
    for i in range(len(pts) - 3):
        p0, p1, p2, p3 = pts[i:i + 4]
        for s in range(41):
            t = s / 40
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                       (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
                       (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                       (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
                       (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            circle(x, y, w / 2, c)


def glow(cx, cy, r, c, strength=0.5):
    for y in range(int((cy - r) * SS), int((cy + r) * SS)):
        for x in range(int((cx - r) * SS), int((cx + r) * SS)):
            d = math.hypot(x / SS - cx, y / SS - cy) / r
            if d < 1:
                blend(x, y, c, strength * (1 - d) ** 2)


def lerp(a, b, t):
    return tuple(int(a[k] + (b[k] - a[k]) * t) for k in range(3))


# palette
SKY_TOP = (16, 24, 64)
SKY_LOW = (52, 84, 138)
MOON = (250, 240, 200)
SNOW = (238, 244, 252)
SNOW_SH = (196, 212, 238)
PINE = (24, 66, 58)
PINE_D = (16, 48, 44)
BROWN = (146, 96, 58)
BROWN_D = (110, 68, 40)
CREAM = (240, 214, 176)
RED = (196, 40, 44)
RED_D = (150, 28, 34)
GOLD = (238, 184, 64)
LEATHER = (96, 52, 30)
SANTA = (206, 44, 48)
SKIN = (246, 196, 158)
WHITE = (252, 252, 250)
BLACK = (30, 26, 30)


def sky():
    for y in range(H):
        t = y / H
        c = lerp(SKY_TOP, SKY_LOW, min(1.0, t * 1.5))
        rect(0, y, W, y + 1, c)
    # deterministic stars
    seed = 1234567
    for _ in range(240):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % W
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = seed % 560
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        r = 1 + (seed % 3)
        circle(x, y, r, (255, 252, 230))
    # moon with a sleepy crater face
    glow(862, 138, 150, (250, 240, 190), 0.35)
    circle(862, 138, 74, MOON)
    circle(838, 118, 13, (232, 218, 172))
    circle(888, 160, 9, (232, 218, 172))
    circle(852, 168, 7, (232, 218, 172))
    # northern-light ribbons drifting over the rooftops
    for base, col, amp in ((250, (86, 220, 170), 46), (316, (120, 160, 240), 60),
                           (386, (170, 120, 230), 40)):
        for x in range(0, W, 8):
            y = base + amp * math.sin(x / 190.0 + base)
            for dy in range(-24, 25, 8):
                for yy in range(int((y + dy) * SS) - 6, int((y + dy) * SS) + 7):
                    for xx in range(x * SS - 6, x * SS + 7):
                        blend(xx, yy, col, 0.05 * (1 - abs(dy) / 26))


def pine(x, base, h, c):
    rect(x - 5, base - h * 0.12, x + 5, base, (70, 44, 28))
    for i, frac in enumerate((1.0, 0.78, 0.55, 0.34)):
        w = h * 0.34 * frac
        yb = base - h * 0.10 - i * h * 0.21
        poly([(x - w, yb), (x + w, yb), (x, yb - h * 0.34)], c)
        poly([(x - w * 0.7, yb - h * 0.10), (x + w * 0.7, yb - h * 0.10),
              (x, yb - h * 0.30)], SNOW)


def ground():
    # far hills
    ellipse(180, 760, 420, 150, (120, 150, 196))
    ellipse(880, 740, 460, 170, (110, 142, 190))
    for x, h in ((60, 210), (150, 150), (930, 190), (990, 140), (40, 130)):
        pine(x, 700, h, PINE_D)
    # snow field
    rect(0, 690, W, H, SNOW)
    ellipse(240, 712, 340, 60, SNOW)
    ellipse(820, 706, 380, 66, SNOW)
    ellipse(512, 1024, 700, 190, (246, 249, 253))
    # soft shadows under the actors
    ellipse(400, 872, 250, 34, SNOW_SH)
    ellipse(800, 872, 210, 30, SNOW_SH)
    ellipse(642, 878, 62, 14, SNOW_SH)


def sleigh():
    # runners
    curve([(668, 856), (760, 866), (920, 864), (972, 838), (978, 806)],
          9, GOLD)
    curve([(690, 840), (800, 848), (930, 846)], 6, (196, 142, 40))
    for x in (716, 806, 896):
        thick_line(x, 820, x - 6, 856, 8, GOLD)
    # body: a boat-shaped red hull with gold trim
    poly([(676, 760), (700, 826), (760, 844), (900, 844), (952, 800),
          (958, 748), (916, 762), (880, 790), (730, 790), (700, 748)],
         RED)
    curve([(676, 760), (760, 796), (880, 794), (958, 748)], 10, GOLD)
    ellipse(816, 812, 120, 26, RED_D)
    # gift sack and presents spilling over the back
    ellipse(872, 716, 86, 76, (44, 116, 76))
    ellipse(872, 716, 86, 76, (44, 116, 76))
    poly([(826, 656), (862, 616), (896, 652), (884, 676), (840, 676)],
         (36, 96, 62))
    rect(742, 700, 806, 764, (52, 96, 178))
    rect(768, 700, 780, 764, GOLD)
    rect(742, 726, 806, 738, GOLD)
    rect(792, 664, 848, 720, (150, 60, 150))
    rect(814, 664, 826, 720, (250, 220, 120))
    circle(820, 656, 12, (250, 220, 120))
    # lantern hanging at the front, still lit and waiting
    glow(668, 742, 86, (255, 196, 92), 0.55)
    thick_line(676, 760, 660, 716, 6, LEATHER)
    rect(642, 716, 678, 766, (60, 44, 30))
    rect(648, 724, 672, 758, (255, 206, 102))
    circle(660, 741, 10, (255, 240, 190))


def santa():
    # standing by the sleigh, hands on hips, one boot tapping
    x = 736
    # legs and boots
    thick_line(x - 8, 806, x - 16, 862, 24, SANTA)
    thick_line(x + 16, 806, x + 34, 850, 24, SANTA)   # tapping leg, lifted
    ellipse(x - 20, 868, 24, 10, BLACK)
    ellipse(x + 44, 852, 24, 10, BLACK)
    # tap motion arcs by the raised boot
    for r in (26, 40):
        for a in range(-50, 55, 6):
            t = math.radians(a)
            circle(x + 52 + r * math.cos(t), 856 + r * math.sin(t) * 0.6,
                   3, (150, 170, 205))
    # round belly coat with fur trim and belt
    ellipse(x, 742, 56, 78, SANTA)
    rect(x - 56, 756, x + 56, 782, BLACK)
    rect(x - 14, 758, x + 14, 780, GOLD)
    rect(x - 14, 764, x + 14, 774, BLACK)
    curve([(x, 672), (x, 756)], 14, WHITE)
    ellipse(x, 812, 50, 10, WHITE)
    # arms akimbo
    curve([(x - 44, 700), (x - 84, 740), (x - 52, 776)], 24, SANTA)
    curve([(x + 44, 700), (x + 84, 740), (x + 52, 776)], 24, SANTA)
    circle(x - 50, 778, 13, SKIN)
    circle(x + 50, 778, 13, SKIN)
    # head, beard, hat, unimpressed face looking at the reindeer
    circle(x, 640, 40, SKIN)
    ellipse(x, 678, 42, 44, WHITE)
    ellipse(x, 652, 30, 20, SKIN)
    circle(x - 14, 646, 4, BLACK)
    circle(x + 8, 646, 4, BLACK)
    thick_line(x - 22, 634, x - 6, 630, 5, WHITE)     # raised brow
    thick_line(x + 2, 630, x + 18, 634, 5, WHITE)
    ellipse(x - 2, 660, 9, 7, (240, 150, 130))        # nose
    poly([(x - 44, 622), (x + 44, 622), (x + 30, 566), (x - 6, 552)],
         SANTA)
    curve([(x + 30, 566), (x + 66, 580), (x + 72, 616)], 20, SANTA)
    circle(x + 72, 624, 15, WHITE)
    rect(x - 46, 612, x + 46, 634, WHITE)


def reindeer():
    # body lying on its side in the snow, belly toward the viewer
    ellipse(408, 796, 196, 84, BROWN, rot=-0.04)
    ellipse(420, 826, 160, 56, CREAM, rot=-0.04)      # pale belly
    ellipse(560, 788, 74, 66, BROWN)                   # shoulder
    # folded legs tucked under, hooves poking out
    for lx, ly in ((300, 858), (372, 866), (492, 862), (548, 850)):
        ellipse(lx, ly, 44, 20, BROWN_D, rot=0.12)
        ellipse(lx + 40, ly + 4, 18, 13, BLACK)
    # tail: a little cream puff
    circle(222, 764, 26, CREAM)
    # neck rising then drooping: head resting on a snow pillow
    curve([(548, 772), (600, 724), (618, 768)], 64, BROWN)
    ellipse(632, 852, 62, 22, SNOW)                    # snow pillow
    ellipse(632, 844, 54, 18, (248, 250, 253))
    # head sideways on the pillow
    ellipse(622, 786, 66, 48, BROWN, rot=0.5)
    ellipse(664, 820, 44, 30, CREAM, rot=0.5)          # muzzle
    circle(692, 836, 15, (214, 52, 52))                # dim red nose
    circle(687, 830, 5, (246, 150, 140))
    # closed eye: a contented curve, plus a smile
    curve([(612, 776), (628, 786), (644, 778)], 6, BLACK)
    curve([(648, 836), (664, 844), (680, 840)], 5, (90, 54, 34))
    ellipse(606, 806, 16, 10, (232, 150, 120))         # rosy cheek
    # ear flopped back
    ellipse(574, 748, 34, 16, BROWN_D, rot=-0.7)
    ellipse(576, 750, 20, 8, CREAM, rot=-0.7)
    # antlers, one upright, one sunk in the snow
    curve([(592, 736), (566, 664), (548, 606)], 13, (196, 160, 110))
    curve([(572, 682), (522, 652), (492, 654)], 10, (196, 160, 110))
    curve([(556, 634), (516, 600), (490, 598)], 9, (196, 160, 110))
    curve([(620, 728), (640, 656), (664, 606)], 13, (206, 170, 118))
    curve([(634, 678), (684, 648), (714, 654)], 10, (206, 170, 118))
    curve([(652, 632), (692, 600), (716, 602)], 9, (206, 170, 118))
    # a sprig of holly caught in one antler
    for dx, dy in ((-8, 0), (8, -4), (0, 8)):
        ellipse(664 + dx, 606 + dy, 13, 7, (44, 128, 70), rot=dx * 0.06)
    circle(664, 608, 7, RED)
    circle(676, 616, 6, RED)


def harness():
    # collar on and buckled, bells along it
    curve([(566, 716), (606, 756), (600, 812), (556, 830)], 20, RED)
    curve([(566, 716), (606, 756), (600, 812), (556, 830)], 8, RED_D)
    for bx, by in ((580, 742), (600, 782), (584, 818)):
        circle(bx, by, 12, GOLD)
        circle(bx - 4, by - 4, 4, (255, 240, 190))
    # belly strap: half on, the loose end dangling into the snow
    curve([(452, 726), (470, 792), (452, 852)], 18, RED)
    curve([(452, 852), (500, 884), (566, 880), (612, 892)], 14, RED)
    rect(600, 878, 636, 904, GOLD)                     # unbuckled buckle
    rect(608, 885, 628, 897, SNOW)
    # the other strap never made it on: coiled beside the reindeer
    for r in (46, 32, 18):
        for a in range(0, 360, 4):
            t = math.radians(a)
            circle(268 + r * math.cos(t), 884 + r * 0.42 * math.sin(t),
                   7, RED if r != 32 else RED_D)
    # slack reins from collar to sleigh, sagging onto the snow
    curve([(596, 792), (640, 852), (700, 842), (742, 792)], 7, LEATHER)
    curve([(590, 812), (648, 878), (716, 862), (756, 806)], 7, LEATHER)


def sleep_bubbles():
    # wordless snore bubbles drifting up from the nose
    for cx, cy, r in ((664, 768, 9), (626, 718, 14), (578, 664, 20),
                      (522, 606, 27)):
        for a in range(0, 360, 3):
            t = math.radians(a)
            circle(cx + r * math.cos(t), cy + r * math.sin(t), 4,
                   (220, 234, 252))
        circle(cx - r * 0.35, cy - r * 0.35, max(3, r * 0.22),
               (240, 248, 255))


def snowfall():
    seed = 987654
    for _ in range(320):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % W
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = seed % H
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        r = 2 + (seed % 4)
        blend(x * SS, y * SS, WHITE, 0.0)  # keep ordering deterministic
        circle(x, y, r, (250, 252, 255))


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            acc = [0, 0, 0]
            for dy in range(SS):
                base = ((y * SS + dy) * CW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    acc[0] += px[i]
                    acc[1] += px[i + 1]
                    acc[2] += px[i + 2]
            n = SS * SS
            raw += bytes((acc[0] // n, acc[1] // n, acc[2] // n))

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    sky()
    ground()
    sleigh()
    reindeer()
    harness()
    santa()
    sleep_bubbles()
    snowfall()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    size = write_png(os.path.join(out_dir, "entry.png"))
    print(f"entry.png {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
