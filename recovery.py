# SPDX-License-Identifier: MIT
"""Recover the verified original VivoControl from a known append-only EN build."""
import json
import struct
from asar import Asar, CONTROL, integrity, sha
from profiles import V721

# Offsets and sizes inside the untouched original payload (not vendor bytes).
ORIGINAL_RECORDS = {
    "dist/4.js": (197257, 19511),
    "dist/main.js": (226420, 746379),
    "dist/preload-allownInBackground.js": (972799, 868279),
    "dist/preload-macAuth.js": (1842032, 869056),
    "dist/preload-monitor.js": (2711088, 4108),
    "dist/renderer.js": (2719773, 3288302),
}

def recover_control(source, target):
    if sha(source) != V721.english[CONTROL]:
        raise ValueError("Для восстановления требуется проверенный английский VivoControl 7.2.1")
    with source.open("rb") as stream:
        archive = Asar(stream)
        for name,(offset,size) in ORIGINAL_RECORDS.items():
            entry = archive.entries[name]
            entry.update(offset=str(offset), size=size)
            if "integrity" in entry:
                entry["integrity"] = integrity(archive.read(name), entry["integrity"]["blockSize"])
        header = json.dumps(archive.header,ensure_ascii=False,separators=(",",":")).encode()
        pad = -len(header) % 4
        with target.open("xb") as out:
            out.write(struct.pack("<4I",4,len(header)+pad+8,len(header)+pad+4,len(header)))
            out.write(header + bytes(pad))
            stream.seek(archive.base)
            remaining = 48384209
            while remaining:
                chunk = stream.read(min(1024**2, remaining))
                if not chunk:
                    raise ValueError("Оборван архив VivoControl")
                out.write(chunk)
                remaining -= len(chunk)
    if sha(target) != V721.original[CONTROL]:
        raise ValueError("Контрольная сумма восстановленного VivoControl не совпадает")
