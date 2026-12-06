# SPDX-License-Identifier: MIT
"""Verified v0.5 renderer changes. User text and handler arguments stay intact."""
from reviewed import quoted
from surfaces import display_map

COPY = {
    "检测到Markdown语法": "Обнаружена разметка Markdown",
    "当前内容包含Markdown语法，是否转换为笔记格式？": "Текст содержит разметку Markdown. Преобразовать его в формат заметки?",
    "为保护您的隐私，请输入vivo账号“{0}”的密码验证身份后，查看加锁内容。": "Чтобы открыть защищённые материалы, введите пароль аккаунта Vivo «{0}».",
    "为保护您的隐私，请输入vivo账号“{0}”的密码验证身份后，查看加锁笔记。": "Чтобы открыть защищённую заметку, введите пароль аккаунта Vivo «{0}».",
    "收藏": "В избранное", "取消收藏": "Убрать из избранного",
    "导出失败，请稍后重试": "Не удалось экспортировать. Попробуйте позже.",
    "导出预览": "Предпросмотр экспорта", "确认导出": "Экспортировать",
    "渲染效果": "Предпросмотр", "Markdown源码": "Исходный текст Markdown",
    "一键复制": "Скопировать", "已复制": "Скопировано", "复制失败": "Не удалось скопировать",
    "导入 MD": "Импортировать Markdown",
    "显示登录相同 vivo 账号的手机或平板，若设备与电脑接入同一 WLAN 网络且解锁亮屏，即可自动连接。":
        "Здесь показаны телефоны и планшеты с тем же аккаунтом Vivo. Для автоподключения нужна общая сеть Wi-Fi, а экран устройства должен быть включён и разблокирован.",
    "显示登录相同 vivo 账号的手机，若设备与电脑接入同一 WLAN 网络且解锁亮屏，即可自动连接。":
        "Здесь показаны телефоны с тем же аккаунтом Vivo. Для автоподключения нужна общая сеть Wi-Fi, а экран телефона должен быть включён и разблокирован.",
    "Введите номер телефона или адрес электронной почты": "Телефон или электронная почта",
    "Память {0}а: занято {1}/{2}": "Память ({0}): занято {1} из {2}",
}

WELCOME = {
    "可以通过文字、语音、上传文件或点击推荐位的方式向我发出指令，快去试试吧～":
        "Отправляйте текстовые или голосовые запросы, прикрепляйте файлы или выбирайте готовые подсказки. Попробуйте!",
}
SUGGESTIONS = {
    "在一段恋爱中，如何保持浪漫": "Как сохранить романтику в отношениях?",
    "如何处理恋爱中的矛盾": "Как решать конфликты в отношениях?",
    "最近掉发严重，如何防止脱发": "Как уменьшить выпадение волос?",
}

HELP = {
    "移动设备如何与电脑自动连接？": "Как автоматически подключить мобильное устройство к ПК?",
    "移动设备与电脑登录相同的 vivo 账号；": "Войдите в один аккаунт Vivo на мобильном устройстве и ПК.",
    "开启移动设备的蓝牙和 WLAN 开关，并保持解锁亮屏；":
        "Включите Bluetooth и Wi-Fi. Оставьте экран мобильного устройства включённым и разблокированным.",
    "设备接入同一 WLAN 网络，并保持网络稳定。": "Подключите устройства к одной стабильной сети Wi-Fi.",
}

LOADING_HTML = {
    '<html lang="en">': '<html lang="ru">',
    '<title>vivo办公套件</title>': '<title>Vivo Office Kit</title>',
    '>正在开启...</span>': '>Открытие…</span>',
}

CSS_SUFFIX = {
    "118.6bfeb833.css": """
.left-sidebar.win-layout:not(.collapse-layout) .section-bottom .menu-item .name {
    min-width: max-content;
}
.feedback-container:not(.sm-layout) .feedback-item[data-v-003b6675] {
    grid-template-columns: minmax(155px, 30%) minmax(0, 1fr);
}
""",
    "128.7af6a0f7.css": """
.list .li .item .name[data-v-6f27c3aa] {
    display: block; min-height: 2.6em; width: 100%; text-align: center;
    white-space: normal; word-break: normal; overflow-wrap: normal;
}
""",
    "137.0b9bdd42.css": """
.album-left-bar-container .album-menu-item .folder-name[data-v-97718154] {
    min-width: 0; white-space: normal; word-break: normal; overflow-wrap: normal;
}
""",
    "135.34f30a61.css": """
.talk-input-area .talk-input .deep-seek[data-v-1eb31e2c] {
    max-width: calc(100% - 166px); min-width: 0;
}
.talk-input-area .talk-input .deep-seek span[data-v-1eb31e2c] {
    min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
""",
}

def patch_local(leaf, text):
    if leaf in ("128.js", "renderer.js", "components-connection.js"):
        for source, target in HELP.items():
            text = text.replace(quoted(source), quoted(target))
        text = text.replace('"Примечание: "+e._s(e.$t("connection.connectionNoteText"))',
                            'e._s(e.$t("connection.connectionNoteText"))')
        # Original renderer prefixes this sentence before dictionary completion.
        text = text.replace('"说明："+e._s(e.$t("connection.connectionNoteText"))',
                            'e._s(e.$t("connection.connectionNoteText"))')
        text = text.replace('"note.noteAbroadTitle":"原子笔记",showArrow:',
                            '"note.noteAbroadTitle":"Заметки",showArrow:')
        text = text.replace('getTextType4(e){if("calendar"===this.type)',
                            'getTextType4(e){if("album"===this.type)return"Нет альбомов";'
                            'if("record"===this.type)return"Нет записей";if("calendar"===this.type)')
    if leaf == "app-components.js":
        text = text.replace('开启以下设备的${t}同步开关，实现多端${a}自动同步：',
                            'Включите синхронизацию раздела «${t}» на следующих устройствах: ')
    if leaf == "163.js":
        text = text.replace('"load-text":"正在加载"', '"load-text":"Загрузка…"')
        text = text.replace('"加载失败"', '"Не удалось загрузить страницу"')
        text = text.replace('lang:this.lang||"zh_CN"', 'lang:this.lang||"ru_RU"')
    if leaf == "135.js":
        old = 't._v(t._s(t.source.data.text))])]),t._v(" "),t.source.recommends'
        new = 't._v(t._s(' + display_map("t.source.data.text", WELCOME) + '))])]),t._v(" "),t.source.recommends'
        text = text.replace(old, new)
        old = 'return t.recommendSend(a,e)}}},[i("span",[t._v(t._s(e.content))])]'
        new = 'return t.recommendSend(a,e)}}},[i("span",[t._v(t._s("welcome"===t.type?' + display_map("e.content", SUGGESTIONS) + ':e.content))])]'
        text = text.replace(old, new)
        text = text.replace('"深度思考 (R1)"','"Анализ (R1)"').replace('"Глубокое мышление (R1)"','"Анализ (R1)"')
        for label in ("深度思考（R1）", "深度思考", "深度思考(R1)"):
            text = text.replace(quoted(label), '"Анализ (R1)"')
        text = text.replace("支持的文件格式：", "Форматы файлов: ").replace("支持的图片格式：", "Форматы изображений: ")
    return text
