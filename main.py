#!/usr/bin/env python3
"""Deterministic 1024x1024 PNG: a cat cashier on the night shift.

Pure standard library. Draws a flat-illustration scene on a 2x
supersampled raster, box-downsamples, and encodes PNG with zlib.
Writes $MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png),
or a path given as argv[1] for local testing.
"""
import os
import struct
import sys
import zlib

SS = 2
W = 1024 * SS
H = 1024 * SS
buf = bytearray(W * H * 3)


def C(hexs):
    return (int(hexs[0:2], 16), int(hexs[2:4], 16), int(hexs[4:6], 16))


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = c


def blend(x, y, c, a):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i] = int(buf[i] * (1 - a) + c[0] * a)
        buf[i + 1] = int(buf[i + 1] * (1 - a) + c[1] * a)
        buf[i + 2] = int(buf[i + 2] * (1 - a) + c[2] * a)


def rect(x, y, w, h, c, a=1.0):
    x0, y0 = int(x * SS), int(y * SS)
    x1, y1 = int((x + w) * SS), int((y + h) * SS)
    for yy in range(max(0, y0), min(H, y1)):
        base = yy * W
        for xx in range(max(0, x0), min(W, x1)):
            if a >= 1.0:
                i = (base + xx) * 3
                buf[i], buf[i + 1], buf[i + 2] = c
            else:
                blend(xx, yy, c, a)


def ellipse(cx, cy, rx, ry, c, a=1.0):
    x0, x1 = int((cx - rx) * SS), int((cx + rx) * SS) + 1
    y0, y1 = int((cy - ry) * SS), int((cy + ry) * SS) + 1
    for yy in range(max(0, y0), min(H, y1)):
        dy = (yy / SS - cy) / ry
        if dy * dy >= 1:
            continue
        span = rx * (1 - dy * dy) ** 0.5
        xa, xb = int((cx - span) * SS), int((cx + span) * SS) + 1
        for xx in range(max(0, xa), min(W, xb)):
            if a >= 1.0:
                i = (yy * W + xx) * 3
                buf[i], buf[i + 1], buf[i + 2] = c
            else:
                blend(xx, yy, c, a)


def rrect(x, y, w, h, r, c, a=1.0):
    rect(x + r, y, w - 2 * r, h, c, a)
    rect(x, y + r, w, h - 2 * r, c, a)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        ellipse(cx, cy, r, r, c, a)


def poly(pts, c, a=1.0):
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys) * SS), int(max(ys) * SS) + 1
    n = len(pts)
    for yy in range(max(0, y0), min(H, y1)):
        y = yy / SS
        nodes = []
        for i in range(n):
            x1, y1p = pts[i]
            x2, y2p = pts[(i + 1) % n]
            if (y1p <= y < y2p) or (y2p <= y < y1p):
                nodes.append(x1 + (y - y1p) * (x2 - x1) / (y2p - y1p))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            xa, xb = int(nodes[i] * SS), int(nodes[i + 1] * SS) + 1
            for xx in range(max(0, xa), min(W, xb)):
                if a >= 1.0:
                    j = (yy * W + xx) * 3
                    buf[j], buf[j + 1], buf[j + 2] = c
                else:
                    blend(xx, yy, c, a)


def line(x1, y1, x2, y2, w, c, a=1.0):
    r = w / 2
    x0 = int((min(x1, x2) - r - 1) * SS)
    x1b = int((max(x1, x2) + r + 1) * SS) + 1
    y0 = int((min(y1, y2) - r - 1) * SS)
    y1b = int((max(y1, y2) + r + 1) * SS) + 1
    dx, dy = x2 - x1, y2 - y1
    ln2 = dx * dx + dy * dy or 1
    for yy in range(max(0, y0), min(H, y1b)):
        py = yy / SS
        for xx in range(max(0, x0), min(W, x1b)):
            px = xx / SS
            t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / ln2))
            ddx, ddy = px - (x1 + t * dx), py - (y1 + t * dy)
            if ddx * ddx + ddy * ddy <= r * r:
                if a >= 1.0:
                    j = (yy * W + xx) * 3
                    buf[j], buf[j + 1], buf[j + 2] = c
                else:
                    blend(xx, yy, c, a)


FONT = {
    "M": ["10001", "11011", "10101", "10001", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    " ": ["00000"] * 7,
}


def text(s, x, y, px, c):
    cx = x
    for ch in s:
        glyph = FONT.get(ch, FONT[" "])
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    rect(cx + col_i * px, y + row_i * px, px, px, c)
        cx += 6 * px
    return cx - x


# palette
INK = C("22303c")
WALL_T, WALL_B = C("17475c"), C("2a6b74")
CREAM = C("fff3d6")
ORANGE, ORANGE_D, ORANGE_L = C("f29a3c"), C("d97a24"), C("ffc06e")
PINK, PINK_L = C("ef7d9b"), C("ffb3c2")
TEAL, TEAL_D = C("159a8c"), C("0d6e68")
RED = C("e8452c")
YELLOW = C("ffd23f")
NAVY = C("10243f")


def scene():
    # wall gradient
    for yy in range(1024):
        t = yy / 1024
        c = tuple(int(WALL_T[i] * (1 - t) + WALL_B[i] * t) for i in range(3))
        rect(0, yy, 1024, 1, c)
    # hanging fluorescent lights
    for lx in (180, 620):
        line(lx, 0, lx, 52, 6, INK)
        line(lx + 220, 0, lx + 220, 52, 6, INK)
        rrect(lx - 30, 48, 280, 30, 15, C("e8fbff"))
        ellipse(lx + 110, 130, 210, 60, C("fff6c9"), 0.16)
    # window with night sky, moon, OPEN sign
    rrect(36, 118, 268, 356, 18, C("0d2c46"))
    rrect(52, 134, 236, 324, 12, NAVY)
    for sx, sy in ((90, 180), (150, 150), (240, 200), (110, 260),
                   (260, 300), (80, 340), (200, 160)):
        ellipse(sx, sy, 4, 4, C("ffeeb0"))
    ellipse(238, 196, 34, 34, C("ffe9a8"))
    ellipse(222, 186, 30, 30, NAVY)
    rect(164, 134, 10, 324, C("0d2c46"))
    rrect(74, 372, 192, 62, 14, C("1b1030"))
    text("OPEN", 102, 386, 6, PINK_L)
    # snack shelves behind, centre-top
    for row, sy in enumerate((150, 252, 354)):
        rect(336, sy + 74, 452, 12, C("0f3a4a"))
        for i in range(7):
            x = 350 + i * 63
            cols = ["e8452c", "ffd23f", "3ec1d3", "ef7d9b",
                    "7ac74f", "f29a3c", "9b7ede"]
            rrect(x, sy + 8, 48, 66, 7, C(cols[(i + row * 2) % 7]))
            rect(x + 7, sy + 26, 34, 16, CREAM)
            ellipse(x + 24, sy + 56, 9, 7, C("ffffff"))
    # drinks fridge, right
    rrect(812, 118, 178, 470, 16, C("0f3a4a"))
    rrect(828, 136, 146, 386, 10, C("bfeef5"))
    for row in range(4):
        fy = 150 + row * 94
        rect(828, fy + 72, 146, 8, C("7fc7d4"))
        for i in range(4):
            cols = ["e8452c", "ffd23f", "3ec1d3", "7ac74f"]
            rrect(840 + i * 34, fy + 16, 24, 56, 6, C(cols[(i + row) % 4]))
            rect(846 + i * 34, fy + 8, 12, 10, INK)
    rect(812, 530, 178, 58, C("0d6e68"))
    # striped store valance across the top
    for i in range(16):
        rect(i * 64, 0, 64, 26, TEAL if i % 2 else CREAM)
    rect(0, 26, 1024, 8, RED)
    # wall clock showing 3:00
    ellipse(742, 108, 50, 50, INK)
    ellipse(742, 108, 44, 44, CREAM)
    for ang in range(12):
        import math
        a = ang * math.pi / 6
        ellipse(742 + 34 * math.sin(a), 108 - 34 * math.cos(a), 3, 3, INK)
    line(742, 108, 742, 80, 7, INK)      # minute hand up
    line(742, 108, 766, 108, 7, RED)     # hour hand at 3
    ellipse(742, 108, 6, 6, INK)

    # ---- cat body (behind counter) ----
    cx = 448
    # tail curling up on the left, striped
    line(292, 724, 216, 612, 44, ORANGE)
    line(216, 612, 222, 506, 40, ORANGE)
    ellipse(224, 492, 26, 32, ORANGE_L)
    for ty in (566, 626, 680):
        line(196, ty, 240, ty - 14, 12, ORANGE_D)
    # torso in uniform vest
    ellipse(cx, 700, 178, 168, ORANGE)
    poly([(cx - 150, 760), (cx - 96, 548), (cx - 24, 620),
          (cx - 24, 790), (cx - 150, 790)], TEAL)
    poly([(cx + 150, 760), (cx + 96, 548), (cx + 24, 620),
          (cx + 24, 790), (cx + 150, 790)], TEAL)
    poly([(cx - 30, 606), (cx + 30, 606), (cx, 700)], CREAM)
    ellipse(cx, 716, 9, 9, INK)
    # name tag on the viewer's left of the vest, clear of both paws
    rrect(cx - 124, 622, 98, 42, 8, CREAM)
    text("MISO", cx - 112, 633, 3, INK)
    ellipse(cx - 116, 630, 5, 5, RED)
    # ears (one flopped with tiredness)
    poly([(cx - 170, 380), (cx - 156, 202), (cx - 36, 292)], ORANGE)
    poly([(cx - 148, 344), (cx - 140, 244), (cx - 66, 300)], PINK_L)
    poly([(cx + 164, 380), (cx + 208, 256), (cx + 40, 290)], ORANGE)
    poly([(cx + 146, 348), (cx + 178, 288), (cx + 72, 302)], PINK_L)
    # head
    ellipse(cx, 436, 196, 172, ORANGE)
    ellipse(cx, 542, 104, 66, C("ffe3ba"))          # muzzle patch
    # tabby stripes on forehead and cheeks
    for sx in (-58, 0, 58):
        line(cx + sx, 282, cx + sx * 0.8, 332, 17, ORANGE_D)
    for sgn in (-1, 1):
        line(cx + sgn * 176, 452, cx + sgn * 132, 466, 13, ORANGE_D)
        line(cx + sgn * 172, 500, cx + sgn * 130, 502, 13, ORANGE_D)
    # little work cap, tilted
    poly([(cx - 118, 322), (cx - 88, 252), (cx - 10, 230),
          (cx + 78, 240), (cx + 112, 308), (cx + 30, 292),
          (cx - 52, 302)], TEAL)
    ellipse(cx + 112, 314, 66, 18, TEAL_D)           # brim
    ellipse(cx - 6, 234, 15, 12, YELLOW)            # cap button
    # sleepy half-lidded eyes, glancing right toward the customer
    for sgn in (-1, 1):
        ex = cx + sgn * 82
        ellipse(ex, 452, 38, 36, C("ffffff"))
        ellipse(ex + 14, 462, 17, 21, C("3a7d44"))
        ellipse(ex + 16, 464, 9, 14, INK)
        ellipse(ex + 20, 456, 4, 5, C("ffffff"))
        # heavy eyelid drooping over the top half of the eye
        ellipse(ex, 424, 40, 30, ORANGE)
        line(ex - 38, 448, ex + 38, 444, 9, ORANGE_D)
        # eye bag
        line(ex - 26, 498, ex + 26, 498, 6, ORANGE_D)
    # raised brow, flat tired mouth, nose
    line(cx - 124, 398, cx - 46, 390, 10, ORANGE_D)
    line(cx + 46, 382, cx + 124, 394, 10, ORANGE_D)
    poly([(cx - 17, 508), (cx + 17, 508), (cx, 528)], PINK)
    line(cx, 528, cx, 540, 6, INK)
    line(cx - 34, 548, cx + 38, 544, 8, INK)         # deadpan mouth
    ellipse(cx - 140, 512, 30, 17, PINK, 0.35)
    ellipse(cx + 140, 512, 30, 17, PINK, 0.35)
    for sgn in (-1, 1):
        for i, wy in enumerate((512, 536, 560)):
            line(cx + sgn * 92, wy - 8, cx + sgn * 196, wy + (i - 1) * 14,
                 5, C("ffffff"))

    # ---- counter ----
    rect(0, 742, 1024, 282, C("14505c"))
    rect(0, 706, 1024, 44, C("e8dcc0"))
    rect(0, 742, 1024, 12, C("c9b98f"))
    for px in (90, 330, 570, 810):
        rrect(px, 792, 170, 180, 14, C("0f4250"))
        rrect(px + 14, 806, 142, 152, 10, C("175d6b"))
    # paw-print logo medallion on the counter front
    ellipse(512, 882, 86, 86, CREAM)
    ellipse(512, 882, 74, 74, TEAL)
    ellipse(512, 904, 34, 27, CREAM)
    for tx, ty in ((466, 862), (494, 844), (526, 844), (554, 862)):
        ellipse(tx, ty, 14, 18, CREAM)
    # candy rack along the counter front, left and right of the logo
    for base_x in (116, 716):
        for i in range(6):
            cols = ["e8452c", "ffd23f", "3ec1d3", "ef7d9b",
                    "7ac74f", "f29a3c"]
            rrect(base_x + i * 34, 828, 26, 44, 5, C(cols[i]))
            rect(base_x + i * 34 + 4, 842, 18, 10, CREAM)
        rect(base_x - 6, 876, 216, 10, C("0f4250"))
    # cat's left paw resting by a coffee cup
    line(cx - 150, 660, 252, 716, 62, ORANGE)
    ellipse(238, 722, 46, 30, ORANGE_L)
    for tx in (-24, 0, 24):
        line(238 + tx, 706, 238 + tx, 726, 6, ORANGE_D)
    # coffee cup with steam
    poly([(128, 648), (196, 648), (186, 722), (138, 722)], CREAM)
    rect(124, 636, 76, 16, RED)
    rect(140, 672, 44, 26, TEAL)
    for sx in (146, 172):
        line(sx, 622, sx - 10, 592, 7, C("ffffff"), 0.75)
        line(sx - 10, 592, sx + 2, 564, 7, C("ffffff"), 0.55)

    # ---- till / register, right of cat ----
    rrect(668, 560, 196, 158, 16, C("2c4a57"))
    rrect(688, 580, 156, 74, 10, C("b8f0c8"))
    text("3:00", 716, 600, 5, C("14532d"))
    for r in range(2):
        for i in range(5):
            rrect(692 + i * 32, 668 + r * 24, 24, 16, 4,
                  CREAM if (i + r) % 3 else YELLOW)
    # cash drawer slot under the keys
    rect(688, 700, 156, 10, INK)
    ellipse(766, 705, 16, 5, CREAM)
    # receipt curling out
    poly([(806, 560), (846, 560), (852, 470), (812, 462)], C("ffffff"))
    for ry in (486, 506, 526):
        line(820, ry, 844, ry + 2, 5, C("9db4bd"))
    # scanner plate on the counter with red glow
    rrect(560, 700, 150, 34, 10, INK)
    rrect(578, 708, 114, 18, 8, RED)
    ellipse(635, 712, 120, 26, RED, 0.22)
    # tuna can being scanned, clear of the paw so the joke reads
    rrect(584, 640, 96, 66, 10, C("cfd8dc"))
    rect(584, 658, 96, 30, C("3ec1d3"))
    ellipse(638, 673, 19, 11, C("ffffff"))
    poly([(619, 673), (603, 661), (603, 685)], C("ffffff"))
    ellipse(646, 670, 3, 3, INK)
    line(584, 694, 680, 694, 7, RED)
    # cat's right arm stretched over the can, paw pressing its lid
    line(cx + 140, 652, 606, 632, 58, ORANGE)
    ellipse(622, 626, 47, 29, ORANGE_L)
    for tx in (-26, 0, 26):
        line(622 + tx, 608, 622 + tx, 630, 6, ORANGE_D)
    line(552, 596, 590, 620, 13, ORANGE_D)

    # ---- tiny mouse customer with a coin, yawning ----
    mx, my = 936, 652
    line(mx + 30, my + 26, mx + 78, my + 44, 8, PINK_L)   # tail
    ellipse(mx, my, 44, 40, C("9aa7b1"))
    ellipse(mx - 30, my - 42, 20, 20, C("9aa7b1"))
    ellipse(mx - 30, my - 42, 11, 11, PINK_L)
    ellipse(mx + 22, my - 46, 20, 20, C("9aa7b1"))
    ellipse(mx + 22, my - 46, 11, 11, PINK_L)
    ellipse(mx - 34, my + 4, 26, 20, C("c3ccd4"))          # snout
    ellipse(mx - 58, my, 7, 6, PINK)
    ellipse(mx - 8, my - 18, 8, 10, INK)                   # eye
    ellipse(mx - 28, my + 22, 10, 12, C("7a2e35"))         # yawn
    ellipse(mx - 62, my + 44, 24, 24, YELLOW)              # coin
    ellipse(mx - 62, my + 44, 16, 16, C("f5b921"))
    ellipse(mx - 44, my + 38, 12, 10, C("c3ccd4"))         # paw on coin
    # (the mouse's purchase is the tuna can under the cat's paw)


def encode_png():
    # box downsample 2x -> 1024
    rows = []
    for y in range(1024):
        row = bytearray(1024 * 3)
        for x in range(1024):
            for ch in range(3):
                s = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * W + x * SS) * 3 + ch
                    for dx in range(SS):
                        s += buf[base + dx * 3]
                row[x * 3 + ch] = s // (SS * SS)
        rows.append(b"\x00" + bytes(row))
    raw = b"".join(rows)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    scene()
    png = encode_png()
    if len(sys.argv) > 1:
        out = sys.argv[1]
    else:
        out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
        out = os.path.join(out_dir, "entry.png")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "wb") as f:
        f.write(png)
    print(out, len(png))


if __name__ == "__main__":
    main()
