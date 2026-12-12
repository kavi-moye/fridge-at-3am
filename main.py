"""One Image: The Fridge at 3 A.M.

Pure-stdlib renderer: draws the leftovers' secret board meeting (milk on
guard duty, cake pretending it was never touched) and writes a 1024x1024
PNG to /output/entry.png. Rendered at 2x and box-downsampled for smooth
edges; no third-party packages needed.
"""

import math
import os
import struct
import zlib

S = 2                 # supersampling factor
W = H = 1024
IW, IH = W * S, H * S


def hx(c):
    return (int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16))


class Canvas:
    def __init__(self):
        self.px = bytearray(IW * IH * 3)

    def _span(self, y, x0, x1, col, alpha=1.0):
        if y < 0 or y >= IH:
            return
        x0 = max(0, x0)
        x1 = min(IW - 1, x1)
        if x1 < x0:
            return
        base = (y * IW + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 1.0:
            self.px[base:base + n * 3] = bytes(col) * n
        else:
            ia = 1.0 - alpha
            r, g, b = col
            for i in range(base, base + n * 3, 3):
                self.px[i] = int(self.px[i] * ia + r * alpha)
                self.px[i + 1] = int(self.px[i + 1] * ia + g * alpha)
                self.px[i + 2] = int(self.px[i + 2] * ia + b * alpha)

    def rect(self, x, y, w, h, col, alpha=1.0):
        for yy in range(int(y * S), int((y + h) * S)):
            self._span(yy, int(x * S), int((x + w) * S) - 1, col, alpha)

    def rrect(self, x, y, w, h, rad, col, alpha=1.0):
        for yy in range(int(y * S), int((y + h) * S)):
            fy = yy / S
            dy = max(y + rad - fy, fy - (y + h - rad), 0.0)
            inset = rad - math.sqrt(max(rad * rad - dy * dy, 0.0)) if dy else 0.0
            self._span(yy, int((x + inset) * S), int((x + w - inset) * S) - 1, col, alpha)

    def ellipse(self, cx, cy, rx, ry, col, alpha=1.0):
        for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
            fy = (yy / S - cy) / ry
            if abs(fy) > 1:
                continue
            dx = rx * math.sqrt(1 - fy * fy)
            self._span(yy, int((cx - dx) * S), int((cx + dx) * S), col, alpha)

    def poly(self, pts, col, alpha=1.0):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
            fy = yy / S
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= fy < y2) or (y2 <= fy < y1):
                    nodes.append(x1 + (fy - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(yy, int(nodes[i] * S), int(nodes[i + 1] * S), col, alpha)

    def line(self, x1, y1, x2, y2, width, col, alpha=1.0):
        r = width / 2
        steps = max(int(math.hypot(x2 - x1, y2 - y1) * S), 1)
        for i in range(steps + 1):
            t = i / steps
            self.ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, r, col, alpha)

    def arc(self, cx, cy, r, a0, a1, width, col):
        steps = 40
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + r * math.cos(a), cy + r * math.sin(a))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], width, col)
            prev = p


def eyes(c, cx, cy, gap, r=17, look=(0, 0), lids=False):
    for sgn in (-1, 1):
        ex = cx + sgn * gap
        c.ellipse(ex, cy, r, r * 1.15, hx("#ffffff"))
        c.ellipse(ex + look[0], cy + look[1], r * 0.45, r * 0.5, hx("#1c2430"))
        c.ellipse(ex + look[0] + 3, cy + look[1] - 4, 3.5, 3.5, hx("#ffffff"))
        if lids:
            c.ellipse(ex, cy - r * 0.75, r, r * 0.55, hx("#2b3a55"))


def draw(c):
    ink = hx("#22304a")
    # dark kitchen, fridge interior glowing against it
    c.rect(0, 0, W, H, hx("#0a0f24"))
    c.rrect(96, 56, 832, 916, 46, hx("#9fd8e8"))
    for i in range(46):  # vertical gradient inside the fridge
        t = i / 45
        col = tuple(int(a + (b - a) * t) for a, b in
                    zip(hx("#e8fbff"), hx("#7fc4dd")))
        c.rect(112, 72 + i * 19.4, 800, 20, col)
    c.rrect(96, 56, 832, 916, 46, hx("#000000"), alpha=0.0)
    # bulb glow
    for r, a in [(270, 0.10), (200, 0.12), (140, 0.16), (84, 0.22)]:
        c.ellipse(512, 205, r, r * 0.55, hx("#fff6c9"), alpha=a)
    c.ellipse(512, 128, 34, 26, hx("#fffbe8"))
    c.rect(494, 92, 36, 16, hx("#5b7a94"))
    # shelves
    for y in (318, 884):
        c.rect(122, y, 780, 14, hx("#dff6fd"))
        c.rect(122, y + 14, 780, 6, hx("#5f9db8"))
    # top-shelf jars and bottles (sleepy silhouettes)
    for x, w, h, col in [(168, 62, 118, "#e2574c"), (248, 48, 92, "#f2b134"),
                         (700, 54, 106, "#7bc96f"), (772, 44, 84, "#b388eb")]:
        c.rrect(x, 318 - h, w, h, 12, hx(col))
        c.rect(x + 8, 318 - h - 16, w - 16, 18, hx("#43597a"))
    # clock: 3 a.m. sharp
    c.ellipse(512, 232, 52, 52, hx("#ffffff"))
    c.ellipse(512, 232, 52, 52, hx("#ffffff"))
    c.arc(512, 232, 50, 0, math.tau, 7, ink)
    c.line(512, 232, 512, 198, 8, ink)
    c.line(512, 232, 544, 232, 8, ink)
    c.ellipse(512, 232, 7, 7, ink)

    # ---- the meeting table: one big plate ----
    c.ellipse(512, 800, 356, 92, hx("#000000"), alpha=0.18)
    c.ellipse(512, 762, 348, 104, hx("#f4fbff"))
    c.ellipse(512, 752, 300, 84, hx("#dceef7"))
    # agenda papers with a chart
    c.poly([(420, 742), (520, 726), (536, 786), (436, 800)], hx("#ffffff"))
    c.line(438, 782, 470, 756, 6, hx("#e2574c"))
    c.line(470, 756, 496, 768, 6, hx("#e2574c"))
    c.line(496, 768, 522, 738, 6, hx("#e2574c"))
    c.poly([(560, 736), (648, 748), (636, 800), (552, 788)], hx("#fffdf2"))
    for i in range(3):
        c.line(572, 756 + i * 14, 630, 764 + i * 14, 5, hx("#9db8cc"))
    # tiny mugs
    for x in (356, 668):
        c.rrect(x, 742, 34, 30, 6, hx("#e2574c"))
        c.arc(x + 40, 757, 11, -1.2, 1.2, 6, hx("#e2574c"))

    # ---- pizza slice, chairing, one arm raised ----
    c.poly([(268, 470), (396, 470), (332, 700)], hx("#f6c453"))
    c.poly([(268, 470), (396, 470), (388, 512), (276, 512)], hx("#e08a3c"))
    for x, y in [(312, 548), (356, 566), (332, 622)]:
        c.ellipse(x, y, 21, 21, hx("#c73e33"))
        c.ellipse(x - 5, y - 6, 6, 6, hx("#e88a7d"))
    c.line(282, 560, 216, 478, 17, ink)          # raised arm
    c.ellipse(212, 470, 15, 15, hx("#f6c453"))
    c.line(382, 580, 438, 660, 17, ink)
    eyes(c, 332, 528, 26, look=(4, -3))
    c.arc(332, 566, 20, 0.25, math.pi - 0.25, 7, ink)   # smug grin

    # ---- broccoli, taking minutes, very serious ----
    c.poly([(486, 560), (538, 560), (528, 706), (496, 706)], hx("#8fce6e"))
    for x, y, r in [(512, 452, 74), (448, 492, 52), (576, 492, 52),
                    (472, 430, 48), (552, 430, 48)]:
        c.ellipse(x, y, r, r, hx("#2e8b57"))
    for x, y, r in [(486, 436, 30), (540, 452, 26), (512, 492, 28)]:
        c.ellipse(x, y, r, r, hx("#43b06f"))
    eyes(c, 512, 524, 27, look=(-5, 4), lids=True)
    c.line(492, 556, 532, 556, 7, ink)           # flat, unimpressed mouth
    c.line(496, 626, 424, 700, 16, ink)
    c.line(528, 626, 596, 694, 16, ink)
    c.line(424, 700, 398, 668, 7, hx("#43597a"))  # pencil

    # ---- cheese wedge, presenting the chart ----
    c.poly([(636, 700), (800, 700), (800, 486)], hx("#ffd23f"))
    c.poly([(636, 700), (800, 700), (800, 648), (688, 648)], hx("#f0b429"))
    for x, y, r in [(748, 560, 20), (712, 632, 15), (772, 640, 12)]:
        c.ellipse(x, y, r, r, hx("#e8a317"))
    c.line(742, 596, 648, 690, 16, ink)          # pointing at the papers
    eyes(c, 750, 548, 22, look=(-6, 5))
    c.ellipse(750, 592, 12, 15, hx("#7a4a12"))   # mid-sentence "o"

    # ---- milk carton on guard duty, flashlight sweeping ----
    c.poly([(330, 742), (470, 820), (470, 668)], hx("#ffe98a"), alpha=0.40)
    c.rrect(128, 612, 118, 268, 10, hx("#ffffff"))
    c.poly([(128, 612), (187, 552), (246, 612)], hx("#4a90d9"))
    c.rect(128, 700, 118, 66, hx("#4a90d9"))
    c.ellipse(187, 733, 26, 26, hx("#ffffff"))
    c.ellipse(187, 733, 15, 15, hx("#4a90d9"))
    # sunglasses
    c.rrect(140, 636, 42, 26, 9, hx("#141a26"))
    c.rrect(192, 636, 42, 26, 9, hx("#141a26"))
    c.line(182, 646, 192, 646, 7, hx("#141a26"))
    c.line(172, 692, 202, 692, 7, ink)           # stern mouth
    c.line(244, 760, 300, 726, 16, ink)
    c.rrect(292, 706, 44, 30, 7, hx("#43597a"))  # flashlight
    c.ellipse(338, 721, 10, 15, hx("#fff6c9"))
    c.line(130, 770, 92, 838, 16, ink)

    # ---- cake, one slice gone, pretending otherwise ----
    c.ellipse(818, 884, 96, 24, hx("#000000"), alpha=0.16)
    c.rrect(726, 742, 184, 128, 14, hx("#fff3f6"))
    c.rect(726, 742, 184, 34, hx("#f7a8b8"))
    for x in range(746, 896, 36):
        c.ellipse(x, 778, 17, 20, hx("#f7a8b8"))  # icing drips
    c.poly([(828, 742), (910, 742), (910, 870), (868, 870)], hx("#ffe3ea"))
    c.poly([(828, 742), (910, 742), (869, 812)], hx("#a8d8ea"))  # the missing slice
    for x in (762, 806):
        c.ellipse(x, 724, 17, 17, hx("#c73e33"))   # cherries
        c.line(x, 710, x + 8, 694, 5, hx("#2e8b57"))
    eyes(c, 792, 820, 24, r=15, look=(7, -4))      # glancing away, guilty
    c.arc(792, 852, 15, math.pi + 0.4, math.tau - 0.4, 6, ink)
    c.poly([(856, 764), (870, 792), (842, 792)], hx("#7fd4f7"))  # sweat drop
    c.arc(784, 700, 40, math.pi + 0.2, math.tau - 0.2, 8, hx("#ffd23f"))  # innocent halo

    # cold mist at the bottom
    for x, y, rx in [(300, 936, 210), (560, 952, 260), (800, 934, 200)]:
        c.ellipse(x, y, rx, 34, hx("#ffffff"), alpha=0.20)


def downsample(c):
    out = bytearray(W * H * 3)
    px = c.px
    for y in range(H):
        r0 = (2 * y) * IW * 3
        r1 = (2 * y + 1) * IW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3]) >> 2
            out[j + 1] = (px[i0 + 1] + px[i0 + 4] + px[i1 + 1] + px[i1 + 4]) >> 2
            out[j + 2] = (px[i0 + 2] + px[i0 + 5] + px[i1 + 2] + px[i1 + 5]) >> 2
    return out


def write_png(path, rgb):
    raw = b"".join(b"\x00" + bytes(rgb[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    c = Canvas()
    draw(c)
    os.makedirs("/output", exist_ok=True)
    size = write_png("/output/entry.png", downsample(c))
    assert size <= 1_048_576, size


if __name__ == "__main__":
    main()
