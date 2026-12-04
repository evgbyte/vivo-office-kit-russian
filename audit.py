# SPDX-License-Identifier: MIT
"""Compare locale dictionaries without running app code or printing their contents."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

from asar import Asar

MODULES = re.compile(r'\{"\./[^{}]+?\.json":\d+(?:,"\./[^{}]+?\.json":\d+)*\}')
LITERAL = re.compile(r"""(?P<id>\d+):function\(\w+\)\{\w+\.exports=JSON\.parse\((?P<q>['"])(?P<body>(?:\\.|(?!(?P=q)).)*)(?P=q)\)""")
ESCAPE = re.compile(r"""\\(?:u[\da-fA-F]{4}|x[\da-fA-F]{2}|.)""")
HANS = re.compile(r"[\u3400-\u9fff]")
TOKEN = re.compile(r"\{[\w.-]+\}|%[sd]")

def unescape(match):
    code = match[0][1:]
    if code.startswith(("u", "x")) and len(code) > 1:
        return chr(int(code[1:], 16))
    return {"n": "\n", "r": "\r", "t": "\t", "b": "\b", "f": "\f"}.get(code, code)

def bundled(text):
    catalog = next(json.loads(m[0]) for m in MODULES.finditer(text) if "./framework.json" in json.loads(m[0]))
    modules = {int(m["id"]): json.loads(ESCAPE.sub(unescape, m["body"])) for m in LITERAL.finditer(text)}
    return {name[2:]: modules[number] for name, number in catalog.items()}

def flat(value, key=()):
    if isinstance(value, dict):
        for name, child in value.items():
            yield from flat(child, key + (name,))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from flat(child, key + (index,))
    else:
        yield key, value

def compare(base, ru):
    a, b = dict(flat(base)), dict(flat(ru))
    common = a.keys() & b.keys()
    return (len(a), len(b), len(common), len(a.keys() - b.keys()),
            sum(isinstance(b[k], str) and not b[k].strip() for k in common),
            sum(isinstance(b[k], str) and bool(HANS.search(b[k])) for k in common),
            sum(isinstance(a[k], str) and isinstance(b[k], str)
                and Counter(TOKEN.findall(a[k])) != Counter(TOKEN.findall(b[k])) for k in common))

def audit(path):
    with path.open("rb") as file:
        archive = Asar(file)
        print(f"entries={len(archive.entries)}, packed={sum('offset' in e for e in archive.entries.values())}")
        print("resource source base ru shared missing empty han placeholder_diff")
        dictionaries = {}
        for tag in ("zh_CN", "en_US", "ru_RU"):
            name = f"dist/electron/locales-{tag}.js"
            if name not in archive.entries:
                continue
            resources = {"bundle/" + k: v for k, v in bundled(archive.read(name).decode()).items()}
            loose = f"dist/electron/locales/{tag}/"
            for entry in archive.entries:
                if entry.startswith(loose) and entry.endswith(".json"):
                    resources["loose/" + entry[len(loose):]] = json.loads(archive.read(entry))
                if re.fullmatch(rf"dist/electron/static/tinymce/\d+/langs/{tag}\.js", entry):
                    text = archive.read(entry).decode()
                    resources["TinyMCE"] = json.loads(text.split(",", 1)[1].rsplit(")", 1)[0])
            dictionaries[tag] = resources
        if not dictionaries:
            prefix = "dist/assets/lang/"
            candidates = [prefix + tag + ".json" for tag in ("vzh_rCN", "vus", "vru")]
            if all(name in archive.entries for name in candidates):
                cn, en, ru = (json.loads(archive.read(name)) for name in candidates)
                print("VivoControl", "vzh_rCN", *compare(cn, ru))
                print("VivoControl", "vus", *compare(en, ru))
            else:
                print("No matching locale bundles")
            return
        for tag in ("zh_CN", "en_US"):
            base = dictionaries[tag]
            ru = dictionaries["ru_RU"]
            for name in sorted(base.keys() | ru.keys()):
                print(name, tag, *compare(base.get(name, {}), ru.get(name, {})))

def visible_candidates(path):
    from localization import VISIBLE, scope, HAN
    with path.open("rb") as file:
        archive = Asar(file)
        control = "dist/assets/lang/vru.json" in archive.entries
        for name, entry in sorted(archive.entries.items()):
            if "offset" not in entry or not scope(name, control):
                continue
            count = sum(bool(HAN.search(match["literal"]))
                        for match in VISIBLE.finditer(archive.read(name).decode()))
            if count:
                print(f"{count:5} {name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--visible", action="store_true")
    args = parser.parse_args()
    (visible_candidates if args.visible else audit)(args.archive)
