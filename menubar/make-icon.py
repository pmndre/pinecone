#!/usr/bin/env python3
"""Generates menubar/icon.icns: Pinecone's macOS app icon.

Matches Pine's macOS tile geometry (824/1024 rounded square, rx=186/824, mark=464/824) with flipped
colours (dark top-lit tile, subtle light hairline, white mark) and the chevron flipped to the lower
left (the C chevron of the PINECONE word mark). Pure stdlib, deterministic.

    python3 menubar/make-icon.py
"""
import math
import struct
import zlib
from pathlib import Path

MARK_GRID = 800.0
# Lower-left chevron on the 800x800 pmndre grid (U=280, S=240, G=40): vertical + horizontal arms.
MARK_PARTS = [
    (0.0, 280.0, 240.0, 560.0),
    (0.0, 560.0, 520.0, 800.0),
]

ICNS_ENTRIES = [
    (b"icp4", 16),
    (b"icp5", 32),
    (b"ic11", 32),
    (b"ic12", 64),
    (b"ic07", 128),
    (b"ic08", 256),
    (b"ic13", 256),
    (b"ic09", 512),
    (b"ic14", 512),
    (b"ic10", 1024),
]


def mark_coverage(px, py, ox, oy, span):
    scale = span / MARK_GRID
    cov = 0.0
    for rx0, ry0, rx1, ry1 in MARK_PARTS:
        x0, x1 = ox + rx0 * scale, ox + rx1 * scale
        dx = min(px + 1.0, x1) - max(px, x0)
        if dx <= 0.0:
            continue
        y0, y1 = oy + ry0 * scale, oy + ry1 * scale
        dy = min(py + 1.0, y1) - max(py, y0)
        if dy > 0.0:
            cov += dx * dy
    return 1.0 if cov > 1.0 else cov


def sd_rounded_box(x, y, cx, cy, half, r):
    qx = abs(x - cx) - (half - r)
    qy = abs(y - cy) - (half - r)
    return math.hypot(max(qx, 0.0), max(qy, 0.0)) + min(max(qx, qy), 0.0) - r


def encode_png(size, pixels):
    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    stride = size * 4
    raw = bytearray((stride + 1) * size)
    for y in range(size):
        raw[y * (stride + 1) + 1 : (y + 1) * (stride + 1)] = pixels[y * stride : (y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b"")


def render_tile(size):
    pad = size * (100.0 / 1024.0)
    tile = size - 2.0 * pad
    half = tile / 2.0
    cx = cy = size / 2.0
    radius = tile * (186.0 / 824.0)
    border_w = max(1.0, size / 1024.0)
    border_op = 0.10
    mark_span = tile * (464.0 / 824.0)
    mark_ox = (size - mark_span) / 2.0
    mark_oy = (size - mark_span) / 2.0
    samples = 4
    inv_s = 1.0 / (samples * samples)
    pixels = bytearray(size * size * 4)

    for y in range(size):
        ty = min(1.0, max(0.0, (y + 0.5 - pad) / tile))
        bg = 24.0 * (1.0 - ty)  # #181818 -> #000000
        row_off = y * size * 4
        for x in range(size):
            sd_c = sd_rounded_box(x + 0.5, y + 0.5, cx, cy, half, radius)
            if sd_c > 1.5:
                continue
            idx = row_off + x * 4
            if sd_c < -(border_w + 1.5):
                cov = mark_coverage(x, y, mark_ox, mark_oy, mark_span)
                v = round(bg * (1.0 - cov) + 255.0 * cov)
                pixels[idx] = pixels[idx + 1] = pixels[idx + 2] = v
                pixels[idx + 3] = 255
                continue
            sum_v = 0.0
            sum_a = 0.0
            for sy in range(samples):
                py = y + (sy + 0.5) / samples
                sty = min(1.0, max(0.0, (py - pad) / tile))
                s_bg = 24.0 * (1.0 - sty)
                for sx in range(samples):
                    px = x + (sx + 0.5) / samples
                    sd = sd_rounded_box(px, py, cx, cy, half, radius)
                    if sd <= 0.0:
                        sum_v += s_bg + (255.0 - s_bg) * border_op if sd > -border_w else s_bg
                        sum_a += 1.0
            if sum_a > 0.0:
                v = round(sum_v / sum_a)
                pixels[idx] = pixels[idx + 1] = pixels[idx + 2] = v
                pixels[idx + 3] = round(sum_a * inv_s * 255.0)
    return encode_png(size, pixels)


def encode_icns(png_by_size):
    chunks = [kind + struct.pack(">I", 8 + len(png_by_size[sz])) + png_by_size[sz] for kind, sz in ICNS_ENTRIES]
    total = 8 + sum(len(c) for c in chunks)
    return b"icns" + struct.pack(">I", total) + b"".join(chunks)


def main():
    here = Path(__file__).resolve().parent
    pngs = {sz: render_tile(sz) for sz in sorted({sz for _, sz in ICNS_ENTRIES})}
    out = here / "icon.icns"
    out.write_bytes(encode_icns(pngs))
    readme_icon = here.parent / "docs" / "images" / "icon.png"
    readme_icon.write_bytes(pngs[512])
    print(f"wrote {out} ({out.stat().st_size} bytes) and {readme_icon} ({readme_icon.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
