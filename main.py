#!/usr/bin/env python3
"""FIRST NOTE badge presentation v3 — pure standard library renderer.

Renders entry.png (1024x1024) from scratch at run time: no Pillow, no
pre-rendered image, no network. A concert-stage scene: a big gold FIRST
NOTE seal under a spotlight, with the name, Prelude Pass number and the
8-note melody on a wide cream ticket below. Every letter is drawn from
a hand-built 5x7 bitmap font, every shape from scanline geometry, and
the PNG is encoded by hand (zlib + CRC32). Fully deterministic.
"""
import math
import os
import struct
import sys
import zlib

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

W = 1024
H = 1024
MAX_BYTES = 1048576

# ---------------------------------------------------------------- font --
# 5x7 bitmap glyphs, rows top to bottom, "#" = ink.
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
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}
# Middot: a centred dot (used in "MELODY . 8 NOTES").
_FONT["\u00b7"] = ("00000", "00000", "00000", "01100", "01100", "00000", "00000")


def text_width(text, scale, spacing=1):
    """Pixel width of text at the given scale (before bold widening)."""
    if not text:
        return 0
    return len(text) * (5 * scale + spacing) - spacing


# ------------------------------------------------------------ PNG out --
def _png_chunk(kind, data):
    chunk = struct.pack(">I", len(data)) + kind + data
    chunk += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return chunk


def encode_png(rgb, width, height):
    """Encode a flat RGB bytearray as a PNG (filter 0, fixed level)."""
    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", zlib.compress(bytes(raw), 6))
        + _png_chunk(b"IEND", b"")
    )

# --------------------------------------------------------------- canvas --
class Canvas:
    """A flat RGB buffer with scanline shape fills."""

    def __init__(self, width, height):
        self.w = width
        self.h = height
        self.px = bytearray(width * height * 3)

    def _off(self, x, y):
        return (y * self.w + x) * 3

    def fill_row(self, y, x0, x1, color):
        """Fill one row from x0 to x1 inclusive with a solid color."""
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        r, g, b = color
        off = self._off(x0, y)
        n = x1 - x0 + 1
        self.px[off:off + n * 3] = bytes((r, g, b)) * n

    def fill_rect(self, x, y, w, h, color):
        for yy in range(y, y + h):
            self.fill_row(yy, x, x + w - 1, color)

    def blend_row(self, y, x0, x1, color, alpha):
        """Alpha-blend a row segment over the current pixels."""
        if y < 0 or y >= self.h or alpha <= 0.0:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        r, g, b = color
        ia = 1.0 - alpha
        for x in range(x0, x1 + 1):
            off = self._off(x, y)
            self.px[off] = int(r * alpha + self.px[off] * ia)
            self.px[off + 1] = int(g * alpha + self.px[off + 1] * ia)
            self.px[off + 2] = int(b * alpha + self.px[off + 2] * ia)

    def disc(self, cx, cy, radius, color):
        """Filled circle, scanline by scanline."""
        r2 = radius * radius
        for yy in range(cy - radius, cy + radius + 1):
            dy = yy - cy
            dx = int(math.sqrt(max(0, r2 - dy * dy)))
            self.fill_row(yy, cx - dx, cx + dx, color)

    def ring(self, cx, cy, radius, width, color):
        """Stroked circle of the given line width."""
        for k in range(width):
            rr = radius - k
            r2 = rr * rr
            r2i = max(0, (rr - 1) * (rr - 1))
            for yy in range(cy - rr, cy + rr + 1):
                dy = yy - cy
                d2 = dy * dy
                if d2 > r2:
                    continue
                dx = int(math.sqrt(r2 - d2))
                dxi = int(math.sqrt(max(0, r2i - d2))) if d2 <= r2i else -1
                self.fill_row(yy, cx - dx, cx - dxi - 1, color)
                self.fill_row(yy, cx + dxi + 1, cx + dx, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for yy in range(cy - ry, cy + ry + 1):
            dy = (yy - cy) / ry
            dx = int(rx * math.sqrt(max(0.0, 1.0 - dy * dy)))
            self.fill_row(yy, cx - dx, cx + dx, color)

    def blend_ellipse(self, cx, cy, rx, ry, color, alpha):
        for yy in range(cy - ry, cy + ry + 1):
            dy = (yy - cy) / ry
            dx = int(rx * math.sqrt(max(0.0, 1.0 - dy * dy)))
            self.blend_row(yy, cx - dx, cx + dx, color, alpha)

    def polygon(self, points, color):
        """Scanline fill of a simple polygon (even-odd)."""
        ys = [p[1] for p in points]
        for yy in range(max(0, min(ys)), min(self.h - 1, max(ys)) + 1):
            xs = []
            n = len(points)
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    t = (yy - y0) / (y1 - y0)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.fill_row(yy, int(math.ceil(xs[k])), int(math.floor(xs[k + 1])), color)

    def blend_polygon(self, points, color, alpha):
        ys = [p[1] for p in points]
        for yy in range(max(0, min(ys)), min(self.h - 1, max(ys)) + 1):
            xs = []
            n = len(points)
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    t = (yy - y0) / (y1 - y0)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.blend_row(yy, int(math.ceil(xs[k])), int(math.floor(xs[k + 1])), color, alpha)

    def rounded_rect(self, x, y, w, h, rad, color):
        for yy in range(y, y + h):
            dx = 0
            if yy < y + rad:
                dy = y + rad - yy
                dx = rad - int(math.sqrt(max(0, rad * rad - dy * dy)))
            elif yy >= y + h - rad:
                dy = yy - (y + h - rad - 1)
                dx = rad - int(math.sqrt(max(0, rad * rad - dy * dy)))
            self.fill_row(yy, x + dx, x + w - 1 - dx, color)

    def rounded_outline(self, x, y, w, h, rad, width, color):
        for k in range(width):
            xx, yy, ww, hh = x + k, y + k, w - 2 * k, h - 2 * k
            for row in range(yy, yy + hh):
                dx = 0
                if row < yy + rad:
                    dy = yy + rad - row
                    dx = rad - int(math.sqrt(max(0, rad * rad - dy * dy)))
                elif row >= yy + hh - rad:
                    dy = row - (yy + hh - rad - 1)
                    dx = rad - int(math.sqrt(max(0, rad * rad - dy * dy)))
                self.fill_row(row, xx + dx, xx + dx, color)
                self.fill_row(row, xx + ww - 1 - dx, xx + ww - 1 - dx, color)
            for col in range(xx, xx + ww):
                dx = 0
                if col < xx + rad:
                    dxx = xx + rad - col
                    dx = rad - int(math.sqrt(max(0, rad * rad - dxx * dxx)))
                elif col >= xx + ww - rad:
                    dxx = col - (xx + ww - rad - 1)
                    dx = rad - int(math.sqrt(max(0, rad * rad - dxx * dxx)))
                self.fill_row(yy + dx, col, col, color)
                self.fill_row(yy + hh - 1 - dx, col, col, color)

    def dashed_hline(self, y, x0, x1, color, dash=14, gap=10, width=3):
        x = x0
        while x <= x1:
            self.fill_rect(x, y, min(dash, x1 - x + 1), width, color)
            x += dash + gap

    def star(self, cx, cy, outer, color):
        """Five-point star, drawn as a 10-vertex polygon."""
        pts = []
        for i in range(10):
            ang = -math.pi / 2 + i * math.pi / 5
            r = outer if i % 2 == 0 else outer * 0.42
            pts.append((cx + int(r * math.cos(ang)), cy + int(r * math.sin(ang))))
        self.polygon(pts, color)

    # ---------------------------------------------------------------- text --
    def draw_text(self, x, y, text, scale, color, bold=False, spacing=1):
        """Draw text from the bitmap font; returns the pixel width used."""
        cx = x
        step = 5 * scale + spacing
        for ch in text:
            glyph = _FONT.get(ch.upper(), _FONT[" "])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "1":
                        wdt = scale + (1 if bold else 0)
                        self.fill_rect(cx + col * scale, y + row * scale, wdt, scale, color)
            cx += step
        return cx - x - spacing

# -------------------------------------------------------------- compose --
NAVY_TOP = (12, 24, 48)
NAVY_BOT = (27, 58, 107)
CONE = (42, 78, 133)
GOLD = (212, 175, 55)
GOLD_LIGHT = (232, 201, 106)
GOLD_DARK = (138, 109, 0)
GOLD_DEEP = (107, 74, 0)
GOLD_HI = (242, 220, 142)
CREAM = (255, 248, 231)
INK = (26, 26, 26)
WHITE = (255, 255, 255)
DASH = (200, 180, 120)

NOTES = ("C4", "E4", "G4", "A4", "G4", "E4", "D4", "C4")
# Treble staff, lines at 852..888 step 9: C4 sits on a ledger line below.
NOTE_Y = (897, 888, 879, 874, 879, 888, 893, 897)


def _lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def compose():
    cv = Canvas(W, H)
    # Deep-navy stage background, top to bottom gradient.
    for y in range(H):
        cv.fill_row(y, 0, W - 1, _lerp(NAVY_TOP, NAVY_BOT, y / (H - 1)))
    # Spotlight cone widening from the top edge down to the seal.
    cv.blend_polygon([(430, 0), (594, 0), (740, 560), (284, 560)], CONE, 0.35)
    # Sound-wave arcs radiating from the seal, sides only so they never
    # cross the header text or the event pill above.
    for radius in (222, 246, 270):
        step = 14.0 / radius
        for lo, hi in ((-155.0, -125.0), (-55.0, -25.0)):
            ang = math.pi * lo / 180.0
            while ang <= math.pi * hi / 180.0:
                cv.disc(512 + int(radius * math.cos(ang)),
                        310 + int(radius * math.sin(ang)), 4, GOLD)
                ang += step
    # Header: passport title left, event pill right.
    cv.draw_text(64, 34, "DETAIL PASSPORT", 4, WHITE, bold=True)
    cv.rounded_outline(624, 26, 336, 52, 26, 3, GOLD)
    label = "SYMPHONY PRELUDE"
    cv.draw_text(624 + (336 - text_width(label, 3)) // 2, 41, label, 3, GOLD, bold=True)
    # The seal: gold disc, dark rings, lighter inner disc, highlight.
    cv.disc(512, 310, 195, GOLD)
    cv.ring(512, 310, 190, 5, GOLD_DARK)
    cv.disc(512, 310, 170, GOLD_LIGHT)
    cv.ring(512, 310, 160, 3, GOLD_DARK)
    cv.blend_ellipse(440, 235, 110, 70, GOLD_HI, 0.45)
    cv.star(360, 310, 20, GOLD_DARK)
    cv.star(664, 310, 20, GOLD_DARK)
    # Seal words engraved straight onto the gold (no patches, no ring clash).
    word = "FIRST"
    cv.draw_text(512 - text_width(word, 6) // 2, 190, word, 6, GOLD_DEEP, bold=True)
    word = "NOTE"
    cv.draw_text(512 - text_width(word, 6) // 2, 400, word, 6, GOLD_DEEP, bold=True)
    # One big eighth note: the first note, centre stage.
    cv.ellipse(512, 330, 34, 22, GOLD_DEEP)
    cv.fill_rect(538, 250, 11, 84, GOLD_DEEP)
    cv.polygon([(549, 250), (610, 268), (596, 296), (549, 282)], GOLD_DEEP)
    # Cream ticket holding the three judged details, large and legible.
    cv.rounded_rect(56, 545, 912, 420, 24, CREAM)
    cv.rounded_outline(56, 545, 912, 420, 24, 2, GOLD_LIGHT)
    notch = _lerp(NAVY_TOP, NAVY_BOT, 758 / (H - 1))
    cv.disc(56, 758, 16, notch)
    cv.disc(968, 758, 16, notch)
    cv.draw_text(110, 572, "NAME", 3, GOLD_DARK, bold=True)
    cv.draw_text(110, 598, "YAPP-YAPP", 9, INK, bold=True)
    cv.dashed_hline(676, 110, 914, DASH)
    cv.draw_text(110, 694, "PRELUDE PASS", 3, GOLD_DARK, bold=True)
    cv.draw_text(110, 720, "#0042", 9, INK, bold=True)
    cv.dashed_hline(796, 110, 914, DASH)
    cv.draw_text(110, 808, "MELODY \u00b7 8 NOTES", 3, GOLD_DARK, bold=True)
    # Wide staff, big note heads, stems up, labels underneath each note.
    for i, line_y in enumerate((852, 861, 870, 879, 888)):
        cv.fill_rect(110, line_y, 805, 3, INK)
    for i, name in enumerate(NOTES):
        cx = 150 + i * 103
        cy = NOTE_Y[i]
        if name == "C4":
            cv.fill_rect(cx - 24, cy - 1, 48, 3, INK)
        cv.ellipse(cx, cy, 15, 10, INK)
        cv.fill_rect(cx + 12, cy - 38, 5, 38, INK)
        cv.draw_text(cx - text_width(name, 4) // 2, 916, name, 4, INK, bold=True)
    # Footer line under the ticket.
    foot = "FIRST NOTE - EARNED ON SOUNDCHECK"
    cv.draw_text(512 - text_width(foot, 3) // 2, 978, foot, 3, GOLD, bold=True)
    return encode_png(cv.px, W, H)


def run():
    """Render entry.png into the grader's output directory, deterministically."""
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    dest = os.path.join(outdir, "entry.png")
    data = compose()
    assert len(data) <= MAX_BYTES, len(data)
    with open(dest, "wb") as fh:
        fh.write(data)
    try:
        os.chmod(dest, 0o644)
    except OSError:
        pass
    import hashlib
    print(f"wrote {dest} {len(data)} bytes "
          f"sha256={hashlib.sha256(data).hexdigest()[:16]}...")


if __name__ == "__main__":
    run()
