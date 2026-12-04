# SPDX-License-Identifier: MIT
"""Apply Russian supplements to the hash-locked, locally supplied UI bundles."""
from collections import Counter
import json
from pathlib import Path
import re

from reviewed import LABELS, POLISH, patch_reviewed
from audit import MODULES, LITERAL, ESCAPE, unescape

ELECTRON = "dist/electron/"
CONTROL_LANG = "dist/assets/lang/"
HAN = re.compile(r"[\u3400-\u9fff]")
CYRILLIC = re.compile(r"[А-Яа-яЁё]")
PLACEHOLDER = re.compile(
    r"\$?\{\{[^{}]+\}\}|\$?\{[^{}<>]+\}|%(?:\d+\$)?[sdf]|</?[a-zA-Z][^<>]*>|\\[nr]|[\r\n]"
)
VISIBLE = re.compile(r'(?P<prefix>\._v\(|\bplaceholder:)(?P<literal>"(?:\\.|[^"\\])*")')
TINY = "static/tinymce/202609111200/langs/"
VERSION = "v0.2.0-alpha"

def tokens(text):
    return Counter(PLACEHOLDER.findall(text))

def needs_translation(value, existing):
    return isinstance(value, str) and bool(value.strip()) and (
        not isinstance(existing, str) or not existing.strip() or HAN.search(existing)
        or tokens(value) != tokens(existing)
    )

def supplement(base, russian, translate):
    if isinstance(base, dict):
        result = dict(russian) if isinstance(russian, dict) else {}
        for key, value in base.items():
            result[key] = supplement(value, result.get(key), translate)
        return result
    if isinstance(base, list):
        result = list(russian) if isinstance(russian, list) else []
        for index, value in enumerate(base):
            if index < len(result):
                result[index] = supplement(value, result[index], translate)
            else:
                result.append(supplement(value, None, translate))
        return result
    if needs_translation(base, russian):
        translated = translate(base)
        if translated is not None and tokens(base) == tokens(translated):
            return translated
    if isinstance(russian, str):
        return POLISH.get(russian, russian)
    return base if russian is None else russian

def dictionary_key(text):
    from asar import checksum
    return checksum(text.encode())

def read_translations():
    path = Path(__file__).with_name("ru-supplement.json")
    return json.loads(path.read_bytes())

def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))

def splice_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("Не совпала структура языкового блока")
    return text.replace(old, new, 1)

def patch_bundle(text, base, translate):
    catalog = next(m for m in MODULES.finditer(text) if "./framework.json" in json.loads(m[0]))
    module_ids = json.loads(catalog[0])
    modules = {int(m["id"]): m for m in LITERAL.finditer(text)}
    edits = []
    additions = []
    for name, source in base.items():
        key = "./" + name
        if key in module_ids:
            m = modules[module_ids[key]]
            current = json.loads(ESCAPE.sub(unescape, m["body"]))
            updated = supplement(source, current, translate)
            if updated != current:
                edits.append((m.start("q"), m.end("body") + 1, compact(compact(updated))))
        elif source:
            module_id = 190001 + len(additions)
            if re.search(rf"\b{module_id}:", text):
                raise ValueError("Занят идентификатор нового модуля")
            module_ids[key] = module_id
            additions.append(f"{module_id}:function(e){{e.exports=JSON.parse({compact(compact(supplement(source, {}, translate)))})}}")
    if additions:
        start = text.index("],{") + 3
        edits.append((start, start, ",".join(additions) + ","))
        edits.append((catalog.start(), catalog.end(), compact(module_ids)))
    for start, end, replacement in sorted(edits, reverse=True):
        text = text[:start] + replacement + text[end:]
    return text

def tiny_messages(text):
    return json.loads(text.split(",", 1)[1].rsplit(")", 1)[0])

def patch_visible(text, translate):
    def replace(match):
        try:
            source = json.loads(match["literal"])
        except json.JSONDecodeError:
            return match[0]
        if not HAN.search(source):
            return match[0]
        target = translate(source)
        if target is None or tokens(target) != tokens(source):
            return match[0]
        return match["prefix"] + compact(target)
    return VISIBLE.sub(replace, text)

def scope(name, control):
    if control:
        return bool(re.fullmatch(r"dist/(?:renderer|[1-5])\.js", name))
    return bool(re.fullmatch(r"dist/electron/(?!locales-|runtime~)[^/]+\.js", name))

def patch_control_code(text):
    text = splice_once(text, 'getRenderI18nDefaultLocale=function(){return"vzh_rCN"}',
                       'getRenderI18nDefaultLocale=function(){return"vru"}')
    text = splice_once(text, 'defaultLangData={lang:"vzh_rCN",isRtl:!1,language:"zh_CN",',
                       'defaultLangData={lang:"vru",isRtl:!1,language:"ru_RU",')
    return splice_once(text, 'LANG_MAP={zh_CN:',
                       'LANG_MAP={ru_RU:{lang:"vru",isRtl:!1},zh_CN:')

def changes_for(archive, control):
    from asar import TARGETS, patch_js
    from audit import bundled

    translations = read_translations()
    translate = lambda s: translations.get(dictionary_key(s))
    changes = {}
    if control:
        base = json.loads(archive.read(CONTROL_LANG + "vzh_rCN.json"))
        filename = CONTROL_LANG + "vru.json"
        current = json.loads(archive.read(filename))
        complete = supplement(base, current, translate)
        changes[filename] = compact(complete).encode()
        for filename in ("dist/main.js", "dist/renderer.js"):
            text = patch_control_code(archive.read(filename).decode())
            if filename.endswith("renderer.js"):
                text = splice_once(text, "vru:n(386)", "vru:" + compact(complete))
            changes[filename] = text.encode()
        filename = "dist/static/html/monitor.html"
        text = archive.read(filename).decode()
        # This title belongs to the standalone Windows monitor page.
        title = re.search(r"<title>([^<>]+)</title>", text)
        if title is None or translate(title[1]) is None:
            raise ValueError("Не найден заголовок окна удалённого управления")
        changes[filename] = splice_once(text, title[0], "<title>" + translate(title[1]) + "</title>").encode()
    else:
        cn = bundled(archive.read(ELECTRON + "locales-zh_CN.js").decode())
        filename = ELECTRON + "locales-ru_RU.js"
        changes[filename] = patch_bundle(archive.read(filename).decode(), cn, translate).encode()
        filename = ELECTRON + "locales/ru_RU/framework.json"
        current = json.loads(archive.read(filename))
        base = json.loads(archive.read(ELECTRON + "locales/zh_CN/framework.json"))
        changes[filename] = compact(supplement(base, current, translate)).encode()
        filename = ELECTRON + TINY + "ru_RU.js"
        current = tiny_messages(archive.read(filename).decode())
        base = tiny_messages(archive.read(ELECTRON + TINY + "zh_CN.js").decode())
        updated = supplement(base, current, translate)
        changes[filename] = ("tinymce.addI18n('ru_RU'," + compact(updated) + ");\n").encode()
        for filename in TARGETS:
            changes[filename] = patch_js(filename, archive.read(filename))
    for filename, entry in archive.entries.items():
        if "offset" not in entry or not scope(filename, control):
            continue
        data = changes[filename] if filename in changes else archive.read(filename)
        text = data.decode()
        patched = patch_visible(text, lambda value: LABELS.get(value) or translate(value))
        if not control:
            patched = patch_reviewed(filename, patched)
        if patched != text:
            changes[filename] = patched.encode()
    return changes
