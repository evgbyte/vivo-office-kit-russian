# SPDX-License-Identifier: MIT
"""Build a Russian ASAR locally from the verified vivo 7.0.6 original."""
import hashlib
import json
import re
import shutil
import struct
from pathlib import Path

MAIN = Path("resources/app.asar")
CONTROL = Path("vivoControl/resources/app.asar")
ORIGINAL = {
    MAIN: "35ffb46ab7979ddc5250c66393dd6fb35210739dab4fd125a94462f72a7f96e0",
    CONTROL: "83b5a7073fe4454171191a8bfa64660703744c27f0296e2b3e4ed1f34ef323e0",
}
ENGLISH = {
    MAIN: "c2014b198912233f2c57ba843f28dd62949a2e1b15dd129b0a4fb0c3161affdc",
    CONTROL: "0cf83c0a168bc550be80311d6a036ceb556a22846d22daef4c309b6e2219f56c",
}

# The three locale guards were identified by DrDolomite (MIT).
GUARDS = (
    (rb'(?<![\w$])if\(![\w$]{1,6}\)return"zh_CN";', lambda m: b' ' * len(m[0])),
    (rb'(?<![\w$.])(?!1 *\|\|)([\w$]{1,6})\|\|\((?=[\w$]{1,6}\.default\.setItem\("currentLanguage","zh_CN"\))',
     lambda m: b'1' + b' ' * (len(m[1]) - 1) + b'||('),
    (rb'(?<![\w$])[\w$]{1,6}\?([\w$]{1,6})\(\):"zh_CN"(?=,[\w$]{1,6}=new [\w$]{1,6}\.default\(\{locale:)',
     lambda m: (m[1] + b'()').ljust(len(m[0]))),
)
TARGETS = {
    "dist/electron/main.js": (0, 1, 0),
    "dist/electron/renderer.js": (1, 1, 1),
    "dist/electron/child-window.js": (1, 1, 1),
    "dist/electron/module-share-preview.js": (1, 1, 1),
}
# Replace the UI label property only. Preserve the underlying value and ID.
LABELS = {
    "准时": ("Вовремя", 3),
    "5分钟前": ("За 5 минут", 3),
    "15分钟前": ("За 15 минут", 3),
    "30分钟前": ("За 30 минут", 3),
    "1小时前": ("За 1 час", 3),
    "2小时前": ("За 2 часа", 3),
}

def sha(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()

def checksum(data):
    return hashlib.sha256(data).hexdigest()

def leaves(files, prefix=""):
    for name, entry in files.items():
        path = prefix + name
        if "files" in entry:
            yield from leaves(entry["files"], path + "/")
        else:
            yield path, entry

class Asar:
    def __init__(self, file):
        self.file = file
        tag, size, payload, length = struct.unpack("<4I", file.read(16))
        if tag != 4 or size != payload + 4 or payload != ((length + 3) & ~3) + 4:
            raise ValueError("Неподдерживаемый заголовок ASAR")
        if size > 32 * 1024**2:
            raise ValueError("Заголовок ASAR превышает допустимый размер")
        self.base = 8 + size
        self.header = json.loads(file.read(length))
        self.entries = dict(leaves(self.header["files"]))

    def read(self, name):
        entry = self.entries[name]
        self.file.seek(self.base + int(entry["offset"]))
        data = self.file.read(entry["size"])
        if len(data) != entry["size"]:
            raise ValueError("Неполная запись ASAR")
        return data

def integrity(data, block_size):
    return {
        "algorithm": "SHA256",
        "hash": checksum(data),
        "blockSize": block_size,
        "blocks": [checksum(data[i:i + block_size]) for i in range(0, len(data), block_size)],
    }

def patch_js(name, data):
    counts = []
    for pattern, replacement in GUARDS:
        data, count = re.subn(pattern, replacement, data)
        counts.append(count)
    if tuple(counts) != TARGETS[name]:
        raise ValueError(f"Неожиданное число языковых ограничений в {name}: {counts}")
    if name.endswith("/renderer.js"):
        for source, (target, expected) in LABELS.items():
            old = f'label:"{source}"'.encode()
            new = f'label:"{target}"'.encode()
            if data.count(old) != expected:
                raise ValueError("Не совпало число меток календаря: " + source)
            data = data.replace(old, new)
    return data

def build(source, destination, component=MAIN):
    from localization import changes_for

    if sha(source) != ORIGINAL[component]:
        raise ValueError("SHA‑256 оригинального архива Vivo не совпадает")
    with source.open("rb") as file:
        archive = Asar(file)
        package = json.loads(archive.read("package.json"))
        expected = ("pcsuite", "7.0.6") if component == MAIN else ("vcontrol", "3.0.6")
        if (package["name"], package["version"]) != expected:
            raise ValueError("Версия архива Vivo не поддерживается")
        changes = changes_for(archive, component == CONTROL)
        next_offset = source.stat().st_size - archive.base
        for name, data in changes.items():
            entry = archive.entries[name]
            if "integrity" in entry:
                previous = archive.read(name)
                block_size = entry["integrity"]["blockSize"]
                if integrity(previous, block_size) != entry["integrity"]:
                    raise ValueError("Нарушена целостность " + name)
                entry["integrity"] = integrity(data, block_size)
            entry.update(size=len(data), offset=str(next_offset))
            next_offset += len(data)
        header = json.dumps(archive.header, ensure_ascii=False, separators=(",", ":")).encode()
        pad = (-len(header)) % 4
        with destination.open("xb") as out:
            out.write(struct.pack("<4I", 4, len(header) + pad + 8, len(header) + pad + 4, len(header)))
            out.write(header)
            out.write(bytes(pad))
            file.seek(archive.base)
            shutil.copyfileobj(file, out, length=1024**2)
            for data in changes.values():
                out.write(data)
    with destination.open("rb") as out:
        rebuilt = Asar(out)
        for name, data in changes.items():
            if rebuilt.read(name) != data:
                raise ValueError("Проверка собранного архива не пройдена: " + name)
    return sha(destination)
