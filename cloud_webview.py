# SPDX-License-Identifier: MIT
"""Verified display selectors for the public desktop Vue pages and their local preload."""
import json

COMMON = [
    (".logo-title > h2", {"联系人": "Контакты", "浏览器": "Браузер",
                          "骚扰拦截": "Антиспам", "云盘": "Облачный диск"}),
]
RECENT = {"最近删除": "Недавно удалённые"}
CLIP = {"全选": "Выбрать все", "删除": "Удалить", "取消": "Отмена",
        "恢复": "Восстановить", "永久删除": "Удалить навсегда"}
RULES = {
    "contacts": [
        (".itemcontent > .icon-all + p", {"所有联系人": "Все контакты"}),
        (".itemcontent > .icon-trash + p", RECENT),
        (".emptyPrompt > p", {"未选择联系人": "Контакт не выбран"}),
        (".operateBox > span", {"选择": "Выбрать"}),
        (".footer-action button", CLIP),
        (".menubar.cursor", {"导出所有联系人": "Экспортировать все контакты",
                             "导入联系人": "Импортировать контакты"}),
    ],
    "browser": [
        (".record-left-menu .left-menu-item > p", {**RECENT, "网页": "Веб-страницы",
            "资讯": "Новости", "视频": "Видео", "小说": "Романы"}),
        (".no-data > p", {"无内容": "Нет сохранённых материалов"}),
        (".opt-list .button, .blacklist-header .button", CLIP),
    ],
    "antispam": [
        (".record-left-menu .left-menu-item > p", {**RECENT, "号码黑名单": "Чёрный список",
            "号码白名单": "Белый список", "黑名单": "Чёрный список", "白名单": "Белый список"}),
        (".no-data > p", {"无黑名单": "Чёрный список пуст", "无白名单": "Белый список пуст"}),
        (".opt-list .button, .blacklist-header .button", CLIP),
    ],
    "disk": [
        (".leftmenu .left-menu-item", {**RECENT, "全部文件": "Все файлы", "图片": "Изображения",
            "视频": "Видео", "音乐": "Музыка", "文档": "Документы", "微信文件": "Файлы WeChat",
            "QQ文件": "Файлы QQ", "其他文件": "Другие файлы"}),
        (".button-list > .button, .button-list > .button > span", {**CLIP, "上传": "Загрузить",
            "新建文件夹": "Создать папку", "下载": "Скачать", "重命名": "Переименовать",
            "移动到": "Переместить", "详细信息": "Свойства"}),
        (".no-data > p", {"无内容": "Нет файлов"}),
        (".sort-bar .db-label, .sort-bar .db-option",
         {"按名称": "По имени", "按类型": "По типу", "按修改时间": "По дате изменения",
          "按大小": "По размеру", "按大小：从小到大": "Сначала меньшие",
          "按大小：从大到小": "Сначала большие", "按时间：从旧到新": "Сначала старые",
          "按时间：从新到旧": "Сначала новые"}),
    ],
    "find": [
        (".footer-area > .member > p", {"共享成员": "Общий доступ"}),
        (".footer-area > .device > p", {"设备": "Устройства"}),
        (".maptypes > span", {"地图": "Карта", "混合": "Гибрид"}),
        (".widget-box p.status", {"正在更新位置...": "Обновление местоположения…",
              "设备未联网或已关机，无法获取定位": "Устройство выключено или вне сети"}),
    ],
}
PLACEHOLDERS = {"contacts": {"搜索联系人": "Поиск контактов"},
                "disk": {"搜索云盘文件": "Поиск на облачном диске"}}
TITLE = {"contacts": {"联系人": "Контакты"}, "browser": {"浏览器": "Браузер"},
         "antispam": {"骚扰拦截": "Антиспам"},
         "disk": {"云盘": "Облачный диск", "vivo备份文件": "Облачный диск"}}

# This code runs in the existing isolated guest preload. It adds no bridge or
# network access. The factory can be exercised independently with synthetic DOM.
CLOUD_ENGINE = r'''
function createCloudTranslator(config) {
    const routes = {
        "/contacts":"contacts", "/browser":"browser", "/messageIntercept":"antispam",
        "/clouddisk/all":"disk", "/clouddisk/trash":"disk", "/findphone/bound":"find",
        "/findphone/share":"find"
    };
    const get = (map, key) => Object.prototype.hasOwnProperty.call(map, key) ? map[key] : undefined;

    function surface(url) {
        try {
            const parsed = new URL(url);
            if (parsed.origin !== "https://yun.vivo.com.cn" || parsed.username || parsed.password) return;
            return get(routes, parsed.pathname.replace(/\/$/, ""));
        } catch { return undefined; }
    }

    function replaceValue(source, dictionary) {
        const input = source.trim();
        const match = input.match(/^(.+?)\s*[（(](\d+)[）)]$/u);
        const target = get(dictionary, match ? match[1] : input);
        if (!target) return source;
        const translated = match ? target + " (" + match[2] + ")" : target;
        return source.replace(input, translated);
    }

    function localDate(source) {
        return source.replace(/^(\s*)(?:(\d{4})年)?(\d{1,2})月(\d{1,2})日[ \u00a0]+(\d{1,2}:\d{2})(\s*)$/u,
            (_, left, year, month, day, time, right) =>
                left + day.padStart(2, "0") + "." + month.padStart(2, "0") +
                (year ? "." + year : "") + " " + time.padStart(5, "0") + right);
    }

    function visit(doc, selector, transform) {
        for (const element of doc.querySelectorAll(selector)) {
            if (element.closest("[contenteditable],textarea,[data-user-content]")) continue;
            for (const child of element.childNodes) {
                if (child.nodeType !== 3) continue;
                const target = transform(child.data);
                if (target !== child.data) child.data = target;
            }
        }
    }

    function apply(doc, url, lang) {
        const key = surface(url);
        if (!key || !["ru","ru_RU","ru-RU"].includes(lang)) return;
        for (const [selector, dictionary] of config.rules[key]) {
            visit(doc, selector, source => replaceValue(source, dictionary));
        }
        const title = get(config.titles[key] || {}, doc.title);
        if (title) doc.title = title;
        const placeholders = config.placeholders[key] || {};
        for (const input of doc.querySelectorAll("input[placeholder]")) {
            const target = get(placeholders, input.getAttribute("placeholder"));
            if (target) input.setAttribute("placeholder", target);
        }
        if (["browser","antispam","disk"].includes(key)) {
            const select = key === "disk" ? ".opt-list .a-center.pointer" : ".select-all-area > .a-center.pointer";
            visit(doc, select, source => source
                .replace(/^(\s*)全选(?:\s+已选(?:择|中)(\d+)项)?(\s*)$/u,
                    (_, left, count, right) => left + "Выбрать все" +
                        (count ? " · Выбрано: " + count : "") + right));
        }
        if (key === "find") {
            visit(doc, ".findphone.bound p.number.ellipsis + p.number.ellipsis", localDate);
        }
    }
    return {apply, surface, replaceValue, localDate};
}
'''

def cloud_script():
    config = {
        "rules": {key: COMMON + rules for key, rules in RULES.items()},
        "titles": TITLE,
        "placeholders": PLACEHOLDERS,
    }
    return CLOUD_ENGINE + "\nconst translation = createCloudTranslator(" + json.dumps(config, ensure_ascii=False) + ");\n"

def localized_preload(data):
    runtime = r'''
let lang;
let observer;
let queued = false;
function update() {
    if (queued) return;
    queued = true;
    setTimeout(() => {
        queued = false;
        translation.apply(document, location.href, lang);
    }, 40);
}
function start() {
    if (!translation.surface(location.href) || !["ru","ru_RU","ru-RU"].includes(lang)) {
        if (observer) observer.disconnect();
        observer = undefined;
        return;
    }
    if (!document.body) return;
    if (!observer) {
        observer = new MutationObserver(update);
        observer.observe(document.body, {subtree:true, childList:true, characterData:true});
    }
    update();
}
if (translation.surface(location.href)) {
    const {ipcRenderer} = require("electron");
    for (const channel of ["common-data-update", "lang-change"]) {
        ipcRenderer.on(channel, (_event, data) => {
            if (data && typeof data.lang === "string") {
                lang = data.lang;
                start();
            }
        });
    }
    window.addEventListener("DOMContentLoaded", start, {once:true});
    window.addEventListener("popstate", start);
    window.addEventListener("pagehide", () => { if (observer) observer.disconnect(); });
}
'''
    return data + ("\n;(()=>{\n" + cloud_script() + runtime + "\n})();\n").encode()
