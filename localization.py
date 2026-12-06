# SPDX-License-Identifier: MIT
"""Apply Russian supplements to the hash-locked, locally supplied UI bundles."""
from collections import Counter
import json
from pathlib import Path
import re

from profiles import V706, V721
from desktop import TEXT, patch_desktop
from cloud_webview import localized_preload
from extra_windows import COPY, CSS_SUFFIX, LOADING_HTML
from reviewed import POLISH, patch_reviewed
from native_mirror import patch_mirror_launch
from surfaces import STRINGS, PRODUCTS, SYNC_TIME, display_map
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
VERSION = "v0.6.1-alpha.3"
AUTHOR_LINKS = (
    ("Telegram", "https://t.me/evgeny9149"),
    ("GitHub", "https://github.com/evgbyte"),
)
SETTINGS_CSS = """
.left-sidebar.win-layout:not(.collapse-layout):not(.ex) .left-sidebar-inner { min-width: 154px; }
.left-sidebar.win-layout:not(.collapse-layout):not(.ex) .section-center { padding-inline: 14px; }
.setup-sidebar[data-v-516547fb] .sidebar-item .text[data-v-516547fb] {
    overflow-wrap: normal; word-break: normal; min-width: 0;
}
.setup-sidebar[data-v-516547fb] .sidebar-item[data-v-516547fb] {
    padding-inline: 8px; min-height: 38px; height: auto;
}
.feedback-container:not(.sm-layout) .feedback-item[data-v-003b6675] {
    display: grid; grid-template-columns: minmax(110px, 26%) minmax(0, 1fr);
    gap: 12px; align-items: start;
}
.feedback-item .lable[data-v-003b6675] { width: auto; overflow-wrap: normal; }
.feedback-item[data-v-003b6675] .input[data-v-003b6675] { min-width: 0; width: 100%; }
.feedback-item .upload-btn[data-v-003b6675] { min-width: 130px; white-space: nowrap; }

.left-sidebar:not(.ex) .menu-item .name {
    white-space: nowrap; overflow-wrap: normal; word-break: normal; text-overflow: ellipsis;
}
.file-item[data-v-313d7751] .flex[data-v-313d7751],
.file-item[data-v-30a51525] .flex[data-v-30a51525] {
    min-width: 0; max-width: 100%; gap: 6px; flex-wrap: wrap;
}
.file-item[data-v-313d7751] input,
.file-item[data-v-30a51525] input.storage-input[data-v-30a51525],
.file-item[data-v-313d7751] input.device-backup-input[data-v-313d7751] {
    box-sizing: border-box; min-width: 0; max-width: 100%; margin-inline-end: 0;
}
.file-item[data-v-313d7751] .device-backup-input-content { min-width: 0; max-width: 100%; }
.fm-page .file-item .file-name {
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis; word-break: normal;
}
.notify-row .expose-left[data-v-313d7751] {
    flex: 1 1 auto !important; min-width: 0; width: auto !important;
}
.pcScreen_screen_2vp1O .list-text-explain { white-space: normal; overflow-wrap: anywhere; }
"""

SETTINGS_LAYOUT_721 = """
.setup-dialog .setup-sidebar[data-v-073b4826]:not(.ex) {
    width: 220px;
}
.setup-dialog .setup-sidebar[data-v-073b4826]:not(.ex) .sidebar-item[data-v-073b4826] {
    margin-inline: 16px 12px;
}
.setup-dialog .setup-sidebar[data-v-073b4826] .sidebar-item .text[data-v-073b4826] {
    overflow-wrap: anywhere;
}
/* These controls have inline widths of 48 or 50px, including the backup path tooltip's button. */
.file-item[data-v-fc27b3a4] .vivo-btn.primary.small,
.file-item[data-v-2d9672d8] .vivo-btn.primary.small,
.v-talk-setup .vivo-btn.primary.small {
    min-width: max-content;
    flex: none;
    white-space: nowrap;
}
.file-item[data-v-fc27b3a4] .vivo-btn.primary.small .btn-text,
.file-item[data-v-2d9672d8] .vivo-btn.primary.small .btn-text,
.v-talk-setup .vivo-btn.primary.small .btn-text {
    width: auto;
    padding-inline: 10px;
}
"""

FILE_SIDEBAR_721 = """
.file-manager-container .fm-side-bar:not(.sm-layout) {
    flex: 0 0 220px;
    width: 220px;
}
.file-manager-container .fm-side-bar:not(.sm-layout) + .fm-main {
    flex: 1 1 0;
    min-width: 0;
}
.fm-side-bar .leftbar-menu-item:not(.only-icon) .left .name[data-v-6a8b707c] {
    white-space: normal;
    overflow-wrap: anywhere;
}
"""

AUTHOR_CSS_721 = """
.vivo-russian-kit-version-footer {
    margin-block-start: 52px;
}
.vivo-russian-kit-author {
    margin: 0 12px 12px;
    color: var(--text-1);
    text-align: center;
    font-size: 13px;
    line-height: 1.4;
}
.vivo-russian-kit-author-links {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 4px 14px;
}
.vivo-russian-kit-author-links a {
    color: var(--main_blue);
    text-decoration: underline;
}
"""

RECORD_CSS_706 = """
.sidebar .sidebar-content .menu-list .menu-item[data-v-18ae09ec] {
    display: grid; grid-template-columns: auto minmax(0, 1fr) max-content;
    align-items: center; column-gap: 6px; min-height: 38px; height: auto;
}
.sidebar .sidebar-content .menu-list .menu-item .label[data-v-18ae09ec] {
    white-space: normal; word-break: normal; overflow-wrap: normal; margin-inline: 0;
}
.sidebar .sidebar-content .menu-list .menu-item .value[data-v-18ae09ec] {
    position: static; white-space: nowrap; justify-self: end; margin-inline: 0;
}
"""
RECORD_CSS_721 = """
.sidebar .sidebar-content .leftbar-menu .leftbar-menu-item:not(.only-icon) {
    display: grid; grid-template-columns: minmax(0, 1fr) max-content; gap: 6px;
    min-height: 40px; height: auto; align-items: center;
}
.sidebar .sidebar-content .leftbar-menu-item .left .name[data-v-6a8b707c] {
    white-space: normal; word-break: normal; overflow-wrap: normal; line-height: 1.2;
}
.sidebar .sidebar-content .leftbar-menu-item .right[data-v-6a8b707c] {
    position: static; margin-inline: 0; white-space: nowrap;
}
"""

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
    if isinstance(base, str) and base in COPY and tokens(base) == tokens(COPY[base]):
        return COPY[base]
    if isinstance(base, str) and base in TEXT and tokens(base) == tokens(TEXT[base]):
        return TEXT[base]
    if needs_translation(base, russian):
        translated = translate(base)
        if translated is not None and tokens(base) == tokens(translated):
            return translated
    if isinstance(russian, str):
        polished = COPY.get(russian) or STRINGS.get(russian) or POLISH.get(russian, russian)
        return polished if tokens(russian) == tokens(polished) else russian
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
    body = text.split(",", 1)[1].rsplit(")", 1)[0]
    return json.loads(re.sub(r",\s*}\s*$", "}", body))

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

def split_catalog(archive, tag):
    """7.2.1 ships its module map separately from the dictionary definitions."""
    index = archive.read(ELECTRON + "locales-" + tag + ".js").decode()
    from audit import bundled
    owner = archive.read(ELECTRON + "child-window.js").decode()
    return bundled(index, owner)


def standalone_russian(index, chinese, russian, translate):
    # The locale chunk is shared by the renderer and both child runtimes.
    # Give its map private IDs so loading it cannot change another locale.
    match = next(m for m in MODULES.finditer(index) if "./framework.json" in m[0])
    names = dict.fromkeys([*russian, *chinese])
    ids = {"./" + name: 190001 + i for i, name in enumerate(names)}
    modules = []
    for name in names:
        updated = supplement(chinese[name], russian.get(name, {}), translate) if name in chinese else russian[name]
        modules.append(str(ids["./" + name]) + ":function(e){e.exports=JSON.parse(" + compact(compact(updated)) + ")}")
    index = splice_once(index, match[0], compact(ids))
    return splice_once(index, "],{", "],{" + ",".join(modules) + ",")


def patch_live_labels(leaf, text):
    """Match the 7.2.1 display expressions observed on the connected Windows client."""
    if leaf == "134.js":
        return splice_once(text, '{3:"无电话录音",4:"无应用通话录音"}[this.currentCategory]',
                           '{3:"Нет записей звонков",4:"Нет записей звонков в приложениях"}[this.currentCategory]')
    if leaf == "app-modules.js":
        text = splice_once(text, 'id:"recycle",label:"最近删除",icon:"leftbar-delete"',
                           'id:"recycle",label:"Недавно удалённые",icon:"leftbar-delete"')
        return splice_once(text, 'let f=`自动备份${d}照片`,m=""',
                           'let f=d==="手机"?"Автокопирование фото с телефона":"Автокопирование фото с планшета",m=""')
    if leaf != "renderer.js":
        return text
    text = splice_once(text, 'e.isLoginType()?a.value?"已开启":"未开启":"未登录"',
                       'e.isLoginType()?a.value?"Включено":"Выключено":"Требуется вход"')
    text = splice_once(text, 'e._v("Пойти"+e._s(e.subTitleBySystem))',
                       'e._v("Открыть настройки Windows")')
    text = splice_once(text, 'staticClass:"module-name"},[e._v(e._s(a.name))]',
                       'staticClass:"module-name"},[e._v(e._s(' + display_map("a.name", PRODUCTS) + '))]')
    start = 'formatSyncTime(e){if(!e)return"";'
    end = 'get hasFailedModules(){'
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError("Не найден формат времени синхронизации 7.2.1")
    left = text.index(start)
    right = text.index(end, left)
    text = text[:left] + 'formatSyncTime(e){return (' + SYNC_TIME + ')(e,Date.now())}' + text[right:]
    for source, target in (('return"正在同步";case h.ModuleSyncStatusEnum.SUCCESS',
                            'return"Синхронизация";case h.ModuleSyncStatusEnum.SUCCESS'),
                           ('this.formatSyncTime(e.time)||"正在同步"', 'this.formatSyncTime(e.time)||"Синхронизация"'),
                           ('case h.ModuleSyncStatusEnum.FAILED:return"同步失败"', 'case h.ModuleSyncStatusEnum.FAILED:return"Сбой синхронизации"'),
                           ('case h.ModuleSyncStatusEnum.ABNORMAL:return"同步异常"', 'case h.ModuleSyncStatusEnum.ABNORMAL:return"Ошибка синхронизации"')):
        text = splice_once(text, source, target)
    return text


def patch_author_credit(text):
    footer = 'l("div",{class:e.$["renew-bottom"]},[l("div",{class:e.$["bottom-content"]},['
    opener = "openBrowser(e,a){var i,n,t,o;"
    links = []
    for label, url in AUTHOR_LINKS:
        destination = json.dumps(url)
        links.append(f'l("a",{{attrs:{{href:{destination}}},'
                     f'on:{{click:function(a){{return e.openRussianKitAuthor(a,{destination})}}}}}},'
                     f'[e._v({json.dumps(label)})])')
    credit = (
        'l("div",{staticClass:"vivo-russian-kit-author"},['
        'l("div",[e._v("Разработчик русификатора — Евгений Иванов")]),'
        'l("div",{staticClass:"vivo-russian-kit-author-links"},[' + ",".join(links) + '])]),'
    )
    updated_footer = footer.replace('class:e.$["renew-bottom"]',
                                    'staticClass:"vivo-russian-kit-version-footer",class:e.$["renew-bottom"]')
    allowed = json.dumps([url for _, url in AUTHOR_LINKS])
    method = (
        'openRussianKitAuthor(e,url){'
        f'if(!process.env.IS_WEB&&{allowed}.includes(url)){{e.preventDefault();l(4).shell.openExternal(url)}}'
        '}'
    )
    return splice_once(splice_once(text, footer, updated_footer + credit), opener, method + opener)


def changes_for(archive, control, profile=V706):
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
        filename = ELECTRON + "locales-ru_RU.js"
        index = archive.read(filename).decode()
        if profile.modern:
            cn = split_catalog(archive, "zh_CN")
            ru = split_catalog(archive, "ru_RU")
            changes[filename] = standalone_russian(index, cn, ru, translate).encode()
        else:
            cn = bundled(archive.read(ELECTRON + "locales-zh_CN.js").decode())
            changes[filename] = patch_bundle(index, cn, translate).encode()
        filename = ELECTRON + "locales/ru_RU/framework.json"
        current = json.loads(archive.read(filename))
        base = json.loads(archive.read(ELECTRON + "locales/zh_CN/framework.json"))
        changes[filename] = compact(supplement(base, current, translate)).encode()
        filename = ELECTRON + f"static/tinymce/{profile.tiny}/langs/" + "ru_RU.js"
        current = tiny_messages(archive.read(filename).decode())
        base = tiny_messages(archive.read(ELECTRON + f"static/tinymce/{profile.tiny}/langs/" + "zh_CN.js").decode())
        updated = supplement(base, current, translate)
        changes[filename] = ("tinymce.addI18n('ru_RU'," + compact(updated) + ");\n").encode()
        for filename in TARGETS:
            changes[filename] = patch_js(filename, archive.read(filename))
        if profile.modern:
            extra = ELECTRON + "camera-preview~notice-prompt.js"
            changes[extra] = patch_js(extra, archive.read(extra), (1, 0, 1))
    for filename, entry in archive.entries.items():
        if "offset" not in entry or not scope(filename, control):
            continue
        data = changes[filename] if filename in changes else archive.read(filename)
        text = data.decode()
        if control:
            patched = patch_visible(text, lambda value: COPY.get(value) or TEXT.get(value) or translate(value))
        else:
            role = filename
            leaf = Path(filename).stem
            if profile.modern and leaf.isdigit():
                role = ELECTRON + str(profile.chunks.get(int(leaf), 9000)) + ".js"
            patched = patch_reviewed(role, patch_desktop(role, text))
            patched = patch_visible(patched, lambda value: COPY.get(value) or TEXT.get(value) or translate(value))
        if not control and profile.modern:
            live_leaf = "134.js" if role == ELECTRON + "125.js" else ("" if leaf.isdigit() else Path(filename).name)
            patched = patch_live_labels(live_leaf, patched)
            if profile == V721:
                patched = patch_mirror_launch(Path(filename).name, patched)
                if leaf == "renderer":
                    patched = patch_author_credit(patched)
        if patched != text:
            changes[filename] = patched.encode()
    if not control:
        def css_file(name):
            return ELECTRON + profile.css.get(name, name)
        def css_rules(rules):
            if profile.modern:
                for old, new in (("516547fb","073b4826"), ("313d7751","2d9672d8"),
                                 ("30a51525","fc27b3a4"), ("003b6675","056a82ea")):
                    rules = rules.replace(old, new)
            if profile.scopes:
                rules = re.sub(r"data-v-([0-9a-f]{8})",
                               lambda match: "data-v-" + profile.scopes.get(match[1], match[1]), rules)
            return rules
        filename = css_file("118.6bfeb833.css")
        css = archive.read(filename).decode()
        changes[filename] = (css + css_rules(SETTINGS_CSS)).encode()
        if profile.modern:
            changes[filename] += css_rules(SETTINGS_LAYOUT_721 + FILE_SIDEBAR_721).encode()
        if profile == V721:
            changes[filename] += AUTHOR_CSS_721.encode()
        record_css = css_file("125.60ea279b.css")
        rules = RECORD_CSS_721 if profile.modern else RECORD_CSS_706
        changes[record_css] = archive.read(record_css) + css_rules(rules).encode()
        filename = ELECTRON + "module-share-preview.html"
        html = archive.read(filename).decode()
        changes[filename] = splice_once(html, ">正在加载...</div>", ">Загрузка…</div>").encode()
        for name, suffix in CSS_SUFFIX.items():
            file = css_file(name)
            changes[file] = changes.get(file, archive.read(file)) + ("\n" + css_rules(suffix)).encode()
        file = ELECTRON + "static/html/load.html"
        html = archive.read(file).decode()
        for source, target in LOADING_HTML.items():
            html = splice_once(html, source, target)
        changes[file] = html.encode()
        file = ELECTRON + "webviewPreload.js"
        changes[file] = localized_preload(archive.read(file))
    return changes
