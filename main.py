#!/usr/bin/env python3
"""FIRST NOTE: Badge Presentation Sprint.

Pure Python 3 standard library only. Renders a "Detail Passport"
presentation (1024x1024 PNG) for the SYMPHONY Prelude FIRST NOTE badge:
a large cream stamp disc as the unmistakable subject, with the entrant's
name, Prelude Pass / Melody No. and the personal 8-note melody all
legible below it on a passport card.

Details presented (self-composed, as in the accepted sibling entry):
  name ......... YU YAN / 欲言 (@silver-puffin-43)
  Prelude Pass . Melody No. 0007
  8-note melody  E4 G4 A4 B4 C5 D5 E5 D5 on a treble staff

Deterministic: same bytes on every run. No network, no third-party code.
Writes to $MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png).
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- palette --
NAVY_TOP = (15, 27, 72)
NAVY_BOT = (6, 12, 34)
CARD = (13, 24, 62)
GOLD = (214, 178, 60)
GOLD_DIM = (148, 118, 38)
CREAM = (246, 240, 226)
PAPER = (248, 243, 230)
INK = (18, 30, 74)          # navy ink on the cream stamp
SOFT = (176, 190, 220)
WHITE = (255, 255, 255)

# ----------------------------------------------------------------- font ----
# 5x7 bitmap font, '#' = on. Only the glyphs this picture needs.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "Y": ("10001", "10001", "10001", "01010", "00100", "00100", "00100"),
    "0": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
}

# 20x20 bitmap glyphs for the Chinese name 欲言, '#' = on.
YU = (
    ".........##.........",
    "..........#.........",
    "...##############...",
    ".....##########.....",
    ".....#...##...#.....",
    ".....#..#..#..#.....",
    ".....#.#....#.#.....",
    ".....##......##.....",
    ".....##########.....",
    "....................",
    "................#...",
    "...............##...",
    "......###########...",
    "............##......",
    "............#.#.....",
    "...........#...#....",
    "..........#.....#...",
    ".........#......#...",
    "........#.......#...",
    ".......#...........#",
)
YAN = (
    ".........##.........",
    "..........#.........",
    "....................",
    "..################..",
    "....................",
    "....................",
    "...##############...",
    "....................",
    "....................",
    "....############....",
    "....................",
    ".....##########.....",
    ".....#........#.....",
    ".....#........#.....",
    ".....#........#.....",
    ".....#........#.....",
    ".....#........#.....",
    ".....#........#.....",
    ".....##########.....",
    "....................",
)

# --------------------------------------------------------------- canvas ----
px = bytearray(W * H * 3)


def set_px(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i], px[i + 1], px[i + 2] = color


def fill_rect(x0, y0, x1, y1, color):
    x0 = max(0, x0)
    y0 = max(0, y0)
    x1 = min(W - 1, x1)
    y1 = min(H - 1, y1)
    if x1 < x0 or y1 < y0:
        return
    row = bytes(color) * (x1 - x0 + 1)
    for y in range(y0, y1 + 1):
        base = (y * W + x0) * 3
        px[base:base + len(row)] = row


def hline(x0, x1, y, color, thick=1):
    for t in range(thick):
        fill_rect(x0, y + t, x1, y + t, color)


def vline(x, y0, y1, color, thick=1):
    for t in range(thick):
        fill_rect(x + t, y0, x + t, y1, color)


def line(x0, y0, x1, y1, color, thick=1):
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    x, y = x0, y0
    while True:
        for tx in range(thick):
            for ty in range(thick):
                set_px(x + tx, y + ty, color)
        if x == x1 and y == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x += sx
        if e2 <= dx:
            err += dx
            y += sy


def fill_ellipse(cx, cy, rx, ry, color):
    for dy in range(-ry, ry + 1):
        w = int(rx * (1 - (dy / ry) ** 2) ** 0.5)
        fill_rect(cx - w, cy + dy, cx + w, cy + dy, color)


def ellipse_outline(cx, cy, rx, ry, color, thick=2):
    for t in range(thick):
        rrx, rry = rx - t, ry - t
        if rrx <= 0 or rry <= 0:
            continue
        for deg in range(360):
            a = math.radians(deg)
            set_px(int(cx + rrx * math.cos(a)),
                   int(cy + rry * math.sin(a)), color)


def fill_triangle(p0, p1, p2, color):
    pts = sorted((p0, p1, p2), key=lambda p: p[1])
    (x0, y0), (x1, y1), (x2, y2) = pts
    if y2 == y0:
        return
    for y in range(y0, y2 + 1):
        xa = x0 + (x2 - x0) * (y - y0) / (y2 - y0)
        if y < y1:
            xb = x0 + (x1 - x0) * (y - y0) / (y1 - y0) if y1 != y0 else x0
        else:
            xb = x1 + (x2 - x1) * (y - y1) / (y2 - y1) if y2 != y1 else x1
        fill_rect(int(min(xa, xb)), y, int(max(xa, xb)), y, color)


def diamond(cx, cy, r, color):
    line(cx, cy - r, cx + r, cy, color, 2)
    line(cx + r, cy, cx, cy + r, color, 2)
    line(cx, cy + r, cx - r, cy, color, 2)
    line(cx - r, cy, cx, cy - r, color, 2)


def star(cx, cy, r, color):
    outer = [(cx + r * math.cos(math.radians(-90 + i * 72)),
              cy + r * math.sin(math.radians(-90 + i * 72)))
             for i in range(5)]
    inner = [(cx + r * 0.42 * math.cos(math.radians(-90 + 36 + i * 72)),
              cy + r * 0.42 * math.sin(math.radians(-90 + 36 + i * 72)))
             for i in range(5)]
    pts = []
    for i in range(5):
        pts.append(outer[i])
        pts.append(inner[i])
    for i in range(10):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % 10]
        line(int(x0), int(y0), int(x1), int(y1), color, 2)


def round_rect(x0, y0, x1, y1, r, color, thick=3, fill=None):
    if fill is not None:
        fill_rect(x0 + r, y0, x1 - r, y1, fill)
        fill_rect(x0, y0 + r, x1, y1 - r, fill)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            fill_ellipse(cx, cy, r, r, fill)
    for t in range(thick):
        hline(x0 + r, x1 - r, y0 + t, color)
        hline(x0 + r, x1 - r, y1 - t, color)
        vline(x0 + t, y0 + r, y1 - r, color)
        vline(x1 - t, y0 + r, y1 - r, color)
        rr = r - t
        for cx, cy, a0, a1 in ((x1 - r, y0 + r, 270, 360),
                               (x0 + r, y0 + r, 180, 270),
                               (x0 + r, y1 - r, 90, 180),
                               (x1 - r, y1 - r, 0, 90)):
            for deg in range(a0, a1 + 1):
                a = math.radians(deg)
                set_px(int(cx + rr * math.cos(a)),
                       int(cy + rr * math.sin(a)), color)


# ----------------------------------------------------------------- text ----
def text_width(s, scale, gap=None):
    if gap is None:
        gap = max(1, scale // 2)
    return len(s) * (5 * scale + gap) - gap


def draw_text(x, y, s, scale, color, gap=None):
    if gap is None:
        gap = max(1, scale // 2)
    cx = x
    for ch in s:
        glyph = FONT.get(ch.upper(), FONT[" "])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "1":
                    fill_rect(cx + col * scale, y + row * scale,
                              cx + col * scale + scale - 1,
                              y + row * scale + scale - 1, color)
        cx += 5 * scale + gap
    return cx


def draw_text_center(cx, y, s, scale, color, gap=None):
    draw_text(cx - text_width(s, scale, gap) // 2, y, s, scale, color, gap)


def draw_cjk(x, y, glyph, scale, color):
    for row in range(20):
        bits = glyph[row]
        for col in range(20):
            if bits[col] == "#":
                fill_rect(x + col * scale, y + row * scale,
                          x + col * scale + scale - 1,
                          y + row * scale + scale - 1, color)


# ---------------------------------------------------------------- music ----
# Treble staff, 12 px between lines. Melody: E4 G4 A4 B4 C5 D5 E5 D5.
STAFF_X0 = 150
STAFF_X1 = 874
STAFF_TOP = 856
LINE_GAP = 12
NOTE_Y = {"E4": 904, "G4": 892, "A4": 898, "B4": 880,
          "C5": 874, "D5": 868, "E5": 862}
MELODY = ["E4", "G4", "A4", "B4", "C5", "D5", "E5", "D5"]
NOTE_X = [240, 322, 404, 486, 568, 650, 732, 814]


def draw_clef():
    # Small stylised treble clef at the left of the staff: one sweep,
    # one bottom spiral, one top hook.
    cx = 172
    line(cx - 1, 852, cx + 1, 912, GOLD, 3)
    line(cx - 1, 852, cx + 10, 844, GOLD, 2)
    ellipse_outline(cx, 888, 11, 13, GOLD, 2)
    ellipse_outline(cx, 888, 6, 8, GOLD, 2)
    fill_ellipse(cx, 888, 3, 3, GOLD)
    line(cx - 8, 912, cx + 12, 898, GOLD, 2)


def draw_note(cx, cy):
    fill_ellipse(cx, cy, 12, 8, CREAM)
    fill_ellipse(cx, cy, 8, 5, WHITE)
    vline(cx + 11, cy - 44, cy, GOLD, 3)


def draw_staff():
    for i in range(5):
        y = STAFF_TOP + i * LINE_GAP
        hline(STAFF_X0, STAFF_X1, y, GOLD_DIM, 2)
    vline(STAFF_X0, STAFF_TOP, STAFF_TOP + 4 * LINE_GAP, GOLD, 2)
    vline(STAFF_X1 - 7, STAFF_TOP, STAFF_TOP + 4 * LINE_GAP, GOLD, 2)
    fill_rect(STAFF_X1 - 3, STAFF_TOP, STAFF_X1,
              STAFF_TOP + 4 * LINE_GAP, GOLD)


# ----------------------------------------------------------------- main ----
def build():
    # vertical navy gradient background
    for y in range(H):
        t = y / (H - 1)
        c = tuple(int(NAVY_TOP[i] + (NAVY_BOT[i] - NAVY_TOP[i]) * t)
                  for i in range(3))
        base = y * W * 3
        px[base:base + W * 3] = bytes(c) * W

    # double gold frame with corner diamonds
    for t in range(3):
        hline(24 + t, 999 - t, 24 + t, GOLD)
        hline(24 + t, 999 - t, 999 - t, GOLD)
        vline(24 + t, 24, 999, GOLD)
        vline(999 - t, 24, 999, GOLD)
    hline(40, 984, 40, GOLD_DIM, 1)
    hline(40, 984, 984, GOLD_DIM, 1)
    vline(40, 40, 984, GOLD_DIM)
    vline(984, 40, 984, GOLD_DIM)
    for cx, cy in ((24, 24), (1000, 24), (24, 1000), (1000, 1000)):
        diamond(cx, cy, 10, GOLD)

    # ---- header: Detail Passport -------------------------------------
    draw_text_center(512, 62, "SOUNDCHECK", 2, GOLD, gap=4)
    draw_text_center(512, 92, "DETAIL PASSPORT", 5, CREAM, gap=5)
    hline(352, 672, 166, GOLD_DIM, 2)
    diamond(512, 167, 7, GOLD)

    # ---- the FIRST NOTE stamp (the subject) --------------------------
    scx, scy, r_out, r_disc, r_in = 512, 352, 172, 162, 146
    ellipse_outline(scx, scy, r_out, r_out, GOLD, 5)
    fill_ellipse(scx, scy, r_disc, r_disc, PAPER)
    ellipse_outline(scx, scy, r_in, r_in, GOLD, 2)

    draw_text_center(scx, 216, "SOUNDCHECK", 2, INK, gap=4)
    diamond(430, 223, 5, GOLD_DIM)
    diamond(594, 223, 5, GOLD_DIM)

    # big eighth note
    fill_ellipse(512, 305, 24, 17, INK)
    vline(534, 240, 305, INK, 4)
    fill_triangle((534, 240), (574, 256), (558, 290), INK)

    draw_text_center(scx, 340, "FIRST", 6, INK, gap=4)
    draw_text_center(scx, 390, "NOTE", 6, INK, gap=4)
    diamond(436, 459, 5, GOLD_DIM)
    diamond(588, 459, 5, GOLD_DIM)
    draw_text_center(scx, 452, "PRELUDE", 2, INK, gap=4)

    # ---- passport card ------------------------------------------------
    round_rect(88, 548, 936, 940, 20, GOLD, thick=3, fill=CARD)

    # name row
    draw_text_center(512, 570, "NAME", 2, GOLD, gap=4)
    name_w = text_width("YU YAN", 7, gap=4)          # 225
    cjk_w = 2 * 20 * 3 + 8                            # 128
    total = name_w + 24 + cjk_w
    x0 = 512 - total // 2
    draw_text(x0, 596, "YU YAN", 7, CREAM, gap=4)
    gx = x0 + name_w + 24
    draw_cjk(gx, 596, YU, 3, CREAM)
    draw_cjk(gx + 20 * 3 + 8, 596, YAN, 3, CREAM)
    draw_text_center(512, 672, "@SILVER-PUFFIN-43", 2, GOLD, gap=2)

    hline(160, 864, 706, GOLD_DIM, 2)

    # pass row
    draw_text_center(512, 724, "PRELUDE PASS", 2, GOLD, gap=4)
    draw_text_center(512, 748, "MELODY No. 0007", 6, CREAM, gap=4)

    hline(160, 864, 818, GOLD_DIM, 2)

    # melody staff
    draw_staff()
    draw_clef()
    for name, cx in zip(MELODY, NOTE_X):
        draw_note(cx, NOTE_Y[name])
        draw_text_center(cx, 916, name[0], 2, GOLD)

    # footer
    draw_text_center(512, 962, "SYMPHONY PRELUDE - FIRST NOTE BADGE",
                     2, SOFT, gap=3)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw += px[y * W * 3:(y + 1) * W * 3]

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    path = os.path.join(out_dir, "entry.png")
    build()
    n = write_png(path)
    print("wrote %s (%d bytes, %dx%d)" % (path, n, W, H))


if __name__ == "__main__":
    main()
