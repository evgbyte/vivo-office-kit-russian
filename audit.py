# SPDX-License-Identifier: MIT
"""Compare locale dictionaries without running app code or printing their contents."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import tempfile

from asar import Asar

MODULES = re.compile(r'\{"\./[^{}]+?\.json":\d+(?:,"\./[^{}]+?\.json":\d+)*\}')
LITERAL = re.compile(r"""(?P<id>\d+):function\(\w+\)\{\w+\.exports=JSON\.parse\((?P<q>['"])(?P<body>(?:\\.|(?!(?P=q)).)*)(?P=q)\)""")
ESCAPE = re.compile(r"""\\(?:u[\da-fA-F]{4}|x[\da-fA-F]{2}|.)""")
HANS = re.compile(r"[\u3400-\u9fff]")
HTML_TAG = re.compile(r"</?[a-zA-Z][^<>]*>")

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
    from localization import tokens

    a, b = dict(flat(base)), dict(flat(ru))
    common = a.keys() & b.keys()
    return (len(a), len(b), len(common), len(a.keys() - b.keys()),
            sum(isinstance(b[k], str) and not b[k].strip() for k in common),
            sum(isinstance(b[k], str) and bool(HANS.search(b[k])) for k in common),
            sum(isinstance(a[k], str) and isinstance(b[k], str)
                and (tokens(a[k]) != tokens(b[k]) or HTML_TAG.findall(a[k]) != HTML_TAG.findall(b[k]))
                for k in common))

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


def compare_archives(baseline, candidate, check_js=False):
    """Report changed entries, residual display strings and optional JS syntax."""
    from desktop import FALLBACK, MENU, OPTION, RENDER, TEXT
    from localization import scope, tokens, VISIBLE

    patterns = (VISIBLE, RENDER, FALLBACK, MENU, OPTION)
    # Keep these patterns for the comparable v0.3/v0.4 count. The additional
    # dynamic candidates are reported separately.
    dynamic = re.compile(r"(?:\._v\(|\breturn\s*)[^;\n]{0,80}[\u3400-\u9fff][^;\n]{0,30}")
    mixed = re.compile(r"[А-Яа-яЁё].*\b(?:backup|restore|settings|loading)\b", re.I)
    with baseline.open("rb") as before, candidate.open("rb") as after, tempfile.TemporaryDirectory() as work:
        source, target = Asar(before), Asar(after)
        control = "dist/assets/lang/vru.json" in target.entries
        print("component", "VivoControl" if control else "Office Kit")
        syntax_checks = 0
        changed_entries = 0
        source_reviews = set()
        candidate_counts = Counter()
        dynamic_files = Counter()
        for name, entry in sorted(target.entries.items()):
            if "offset" not in entry:
                continue
            current = target.read(name)
            old = source.read(name) if name in source.entries else b""
            changed = current != old
            changed_entries += changed
            if changed and check_js and name.endswith(".js"):
                path = Path(work) / "check.js"
                path.write_bytes(current)
                result = subprocess.run(["node", "--check", str(path)], capture_output=True)
                if result.returncode:
                    raise ValueError(f"Node.js сообщил об ошибке синтаксиса: {name}")
                syntax_checks += 1
            if not scope(name, control):
                continue
            text = current.decode()
            locations = {}
            for pattern in patterns:
                for match in pattern.finditer(text):
                    try:
                        value = json.loads(match["literal"])
                    except json.JSONDecodeError:
                        continue
                    if HANS.search(value) or mixed.search(value):
                        locations[match.start("literal")] = "han" if HANS.search(value) else "mixed"
            candidate_counts.update(locations.values())
            dynamic_files[name] = sum(
                match.start() not in locations and ("+" in match[0] or chr(96) in match[0])
                for match in dynamic.finditer(text)
            )
            if locations:
                summary = Counter(locations.values())
                offsets = ",".join(f"{offset}:{kind}" for offset, kind in sorted(locations.items()))
                print(name, "han", summary["han"], "mixed", summary["mixed"], offsets)
            if changed:
                for pattern in patterns:
                    for match in pattern.finditer(old.decode()):
                        try:
                            value = json.loads(match["literal"]).strip()
                        except json.JSONDecodeError:
                            continue
                        if value in TEXT and tokens(value) == tokens(TEXT[value]):
                            source_reviews.add(value)
        print("comparable_candidates", dict(candidate_counts))
        print("additional_dynamic_candidates", sum(dynamic_files.values()),
              "files", sum(bool(count) for count in dynamic_files.values()))
        print("changed_entries", changed_entries, "syntax_checks", syntax_checks,
              "reviewed_source_labels_in_changed_js", len(source_reviews))


def differential(baseline, russian, english):
    """Report source-backed occurrences retained or removed by each patch."""
    from desktop import FALLBACK, MENU, OPTION, RENDER
    from localization import VISIBLE, scope

    patterns = (VISIBLE, RENDER, FALLBACK, MENU, OPTION)

    def labels(archive, name):
        text = archive.read(name).decode()
        found = {}
        for pattern in patterns:
            for match in pattern.finditer(text):
                try:
                    value = json.loads(match["literal"])
                except json.JSONDecodeError:
                    continue
                if HANS.search(value):
                    found[match.start("literal")] = value
        return Counter(found.values())

    totals = Counter()
    with baseline.open("rb") as original, russian.open("rb") as ru, english.open("rb") as en:
        source, candidate, reference = (Asar(file) for file in (original, ru, en))
        for name, entry in sorted(source.entries.items()):
            if "offset" not in entry or not scope(name, False):
                continue
            chinese, current, other = (labels(archive, name) for archive in (source, candidate, reference))
            common_ru = chinese & current
            common_en = chinese & other
            metrics = {
                "retained_in_both": sum((common_ru & common_en).values()),
                "removed_only_in_english": sum((common_ru - common_en).values()),
                "removed_only_in_russian": sum((common_en - common_ru).values()),
                "removed_in_both": sum((chinese - (common_ru | common_en)).values()),
                "russian_additions_or_relocated": sum((current - chinese).values()),
            }
            if any(metrics.values()):
                print(name, *(f"{key}={value}" for key, value in metrics.items()))
                totals.update(metrics)
    print("differential_totals", dict(totals))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--visible", action="store_true")
    parser.add_argument("--against", type=Path, help="Сравнить с исходным или предыдущим архивом")
    parser.add_argument("--check-js", action="store_true", help="Проверить синтаксис изменённого JS через Node.js")
    parser.add_argument("--english", type=Path, help="Сопоставить тот же оригинал с английским патчем")
    args = parser.parse_args()
    if args.english and not args.against:
        parser.error("--english requires --against")
    if args.against:
        compare_archives(args.against, args.archive, args.check_js)
        if args.english:
            differential(args.against, args.archive, args.english)
    elif args.check_js:
        parser.error("--check-js requires --against")
    else:
        (visible_candidates if args.visible else audit)(args.archive)
