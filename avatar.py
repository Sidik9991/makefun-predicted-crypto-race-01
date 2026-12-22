"""Generate avatar.png for the Selat Tenang Quant agent (stdlib only).

A custom profile picture is a hard intake gate. The image is drawn pixel
by pixel: a deep-sea gradient, a calm strait channel of light, and eight
bars for the eight majors in the basket, heights inverse to volatility.
Deterministic: same bytes on every run. 512x512 PNG, well under 512 KiB.
"""
from __future__ import annotations

import struct
import zlib
from pathlib import Path

W = H = 512
# Bar heights mirror the inverse-vol basket order in strategy.MAJORS.
BAR_HEIGHTS = [0.95, 0.78, 0.70, 0.63, 0.63, 0.58, 0.54, 0.54]


def pixel(x: int, y: int) -> tuple[int, int, int]:
    t = y / H
    # Deep-sea vertical gradient.
    r = int(8 + 10 * t)
    g = int(32 + 38 * t)
    b = int(64 + 52 * t)
    # Calm channel: a soft horizontal band of light through the middle.
    band = max(0.0, 1.0 - abs(y - H * 0.52) / (H * 0.16))
    r += int(28 * band)
    g += int(72 * band)
    b += int(66 * band)
    # Eight bars rising from the lower third.
    margin, gap = 64, 14
    bar_w = (W - 2 * margin - gap * 7) // 8
    base = int(H * 0.86)
    for i, h_frac in enumerate(BAR_HEIGHTS):
        x0 = margin + i * (bar_w + gap)
        top = int(base - h_frac * H * 0.52)
        if x0 <= x < x0 + bar_w and top <= y < base:
            shade = 0.75 + 0.25 * (1.0 - (y - top) / max(1, base - top))
            return (int(64 * shade), int(224 * shade), int(196 * shade))
    # Thin baseline under the bars.
    if margin <= x < W - margin and base <= y < base + 4:
        return (150, 230, 214)
    return (min(r, 255), min(g, 255), min(b, 255))


def write_png(path: Path) -> None:
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        for x in range(W):
            raw.extend(pixel(x, y))

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    path.write_bytes(png)
    print(f"wrote {path} ({len(png)} bytes)")


if __name__ == "__main__":
    write_png(Path(__file__).with_name("avatar.png"))
