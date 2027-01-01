#!/usr/bin/env python3
"""生成多尺寸 ICO 与窗口 PNG 图标（纯标准库）"""
from pathlib import Path
import struct
import zlib

OUT = Path(__file__).resolve().parent
BG = (30, 90, 168, 255)
BG_DARK = (20, 65, 130, 255)
WHITE = (255, 255, 255, 255)
GREEN = (46, 204, 113, 255)


def make_pixels(size: int) -> list[list[tuple[int, int, int, int]]]:
    px = [[(0, 0, 0, 0) for _ in range(size)] for _ in range(size)]
    r = size * 0.18
    cx = cy = (size - 1) / 2
    for y in range(size):
        for x in range(size):
            # 圆角矩形判定
            dx = max(abs(x - cx) - (size / 2 - r), 0)
            dy = max(abs(y - cy) - (size / 2 - r), 0)
            if dx * dx + dy * dy > r * r:
                continue
            px[y][x] = BG if x + y < size * 1.2 else BG_DARK

    # 白色表格网格
    x0, y0 = int(size * 0.20), int(size * 0.24)
    x1, y1 = int(size * 0.76), int(size * 0.78)
    t = max(1, size // 24)
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            if x < x0 + t or x > x1 - t or y < y0 + t or y > y1 - t:
                px[y][x] = WHITE
            elif abs(x - (x0 + x1) // 2) <= t // 2:
                px[y][x] = WHITE
            elif abs(y - (y0 + y1) // 2) <= t // 2:
                px[y][x] = WHITE

    # 右下绿色对勾
    gt = max(2, size // 14)
    cx0, cy0 = size * 0.56, size * 0.68
    for step in range(int(size * 0.26)):
        gx, gy = int(cx0 + step * 0.75), int(cy0 - step * 0.75)
        for yy in range(gy - gt // 2, gy + gt // 2 + 1):
            for xx in range(gx - gt // 2, gx + gt // 2 + 1):
                if 0 <= xx < size and 0 <= yy < size:
                    px[yy][xx] = GREEN
    cx1, cy1 = cx0 + size * 0.26 * 0.75, cy0 - size * 0.26 * 0.75
    for step in range(int(size * 0.40)):
        gx, gy = int(cx1 + step * 0.72), int(cy1 + step * 0.72)
        for yy in range(gy - gt // 2, gy + gt // 2 + 1):
            for xx in range(gx - gt // 2, gx + gt // 2 + 1):
                if 0 <= xx < size and 0 <= yy < size:
                    px[yy][xx] = GREEN
    return px


def png_bytes(size: int) -> bytes:
    px = make_pixels(size)
    raw = b"".join(b"\x00" + b"".join(bytes(c) for c in row) for row in px)

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b""))


def main():
    sizes = (16, 32, 48, 64, 256)
    imgs = {s: png_bytes(s) for s in sizes}
    (OUT / "icon.png").write_bytes(imgs[64])

    header = struct.pack("<HHH", 0, 1, len(sizes))
    offset = 6 + 16 * len(sizes)
    entries = b""
    for s in sizes:
        data = imgs[s]
        entries += struct.pack("<BBBBHHII", s if s < 256 else 0, s if s < 256 else 0,
                               0, 0, 1, 32, len(data), offset)
        offset += len(data)
    (OUT / "icon.ico").write_bytes(header + entries + b"".join(imgs[s] for s in sizes))
    print("ICON_OK", [(s, len(imgs[s])) for s in sizes])


if __name__ == "__main__":
    main()
