# SPDX-License-Identifier: MIT
"""Read embedded Qt catalogs without extracting or changing the Vivo program."""
import argparse
from pathlib import Path
import re

QM_MAGIC = bytes.fromhex("3cb86418caef9c95cd211cbf60a1bddd")
SECTIONS = {0x2F, 0x42, 0x69, 0x88, 0x96, 0xA7}
MARKERS = {
    "loading": "正在加载",
    "unlock_title": "解锁手机",
    "unlock_description": "请先解锁你的手机，解锁后将自动开始投屏。",
    "phone_screenshot": "手机截屏",
    "orientation": "屏幕方向",
    "settings": "更多设置",
}

def inspect_catalogs(data):
    for match in re.finditer(re.escape(QM_MAGIC), data):
        offset = match.end()
        markers = []
        message_bytes = 0
        while offset + 5 <= len(data) and data[offset] in SECTIONS:
            tag = data[offset]
            count = int.from_bytes(data[offset + 1:offset + 5], "big")
            offset += 5
            if count == 0 or count > len(data) - offset:
                break
            if tag == 0x69:
                messages = data[offset:offset + count]
                message_bytes = count
                markers = [key for key, value in MARKERS.items() if value.encode("utf-16be") in messages]
            offset += count
        if message_bytes:
            yield match.start(), message_bytes, markers

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", nargs="+", type=Path)
    for path in parser.parse_args().binary:
        print(path.name)
        for offset, size, markers in inspect_catalogs(path.read_bytes()):
            print(f"QM offset=0x{offset:x} message_bytes={size} markers={','.join(markers) or '-'}")

if __name__ == "__main__":
    main()
