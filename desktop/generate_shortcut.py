#!/usr/bin/env python3
"""生成 Windows .lnk 快捷方式（纯标准库，MS-SHLLINK 规范）"""
import struct
from pathlib import Path

BASE = Path(__file__).resolve().parent
TARGET = BASE / "CsvDoctor.cmd"
ICON = BASE / "icon.ico"
DESKTOP = Path.home() / "Desktop"
OUT = DESKTOP / "CsvDoctor.lnk"

CLSID = bytes([0x01, 0x14, 0x02, 0x00, 0x00, 0x00, 0x00, 0x00,
               0xC0, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x46])


def unicode_str(s: str) -> bytes:
    enc = s.encode("utf-16-le")
    return struct.pack("<H", len(s)) + enc


def build_lnk(target: Path, workdir: Path, icon: Path, label: str) -> bytes:
    flags = 0x02 | 0x04 | 0x10 | 0x40 | 0x80  # LinkInfo | Name | WorkingDir | IconLocation | IsUnicode
    header = struct.pack("<I", 0x4C) + CLSID + struct.pack(
        "<IIQQQIIIHHII", flags, 0x20, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0)
    assert len(header) == 76

    ansi_target = str(target).encode("ascii") + b"\x00"
    volume = struct.pack("<IIII", 0x10, 3, 0, 0x10)  # Size=16, DriveType=FIXED, Serial=0, LabelOffset=16
    # LinkInfo 头 28 字节 + VolumeID + LocalBasePath + CommonPathSuffix
    li_size = 0x1C + len(volume) + len(ansi_target) + 1
    if li_size % 2:
        li_size += 1
    local_base_offset = 0x1C + len(volume)
    common_suffix_offset = local_base_offset + len(ansi_target)
    link_info = struct.pack("<IIIIIII", li_size, 0x1C, 0x01,
                            0x1C, local_base_offset, 0, common_suffix_offset)
    link_info += volume + ansi_target + b"\x00"
    link_info += b"\x00" * (li_size - len(link_info))

    strings = unicode_str(label) + unicode_str(str(workdir)) + unicode_str(str(icon))
    return header + link_info + strings + struct.pack("<I", 0)


def verify_lnk(data: bytes, target: Path) -> bool:
    if len(data) < 84 or struct.unpack_from("<I", data, 0)[0] != 0x4C:
        return False
    if data[4:20] != CLSID:
        return False
    li_size = struct.unpack_from("<I", data, 76)[0]
    if li_size + 76 > len(data):
        return False
    base_off = struct.unpack_from("<I", data, 76 + 16)[0]
    end = data.index(b"\x00", 76 + base_off)
    return Path(data[76 + base_off:end].decode("ascii")) == target


def main():
    lnk = build_lnk(TARGET, BASE, ICON, "CsvDoctor - CSV 数据体检")
    OUT.write_bytes(lnk)
    ok = verify_lnk(OUT.read_bytes(), TARGET)
    print("SHORTCUT:", OUT, "bytes:", len(lnk), "verify:", ok)
    if not ok:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
