# SPDX-License-Identifier: MIT
"""Display-only corrections for the local Windows renderer and Electron tray."""
import json
import re

from reviewed import LABELS, POLISH, quoted
from surfaces import STRINGS, patch_surface

TEXT = {
    **LABELS,
    "剪贴板": "Общий буфер обмена",
    "启动办公套件时，首页被设置的内容默认隐藏。":
        "При запуске Vivo Office Kit скрываются выбранные разделы главной страницы.",
    "开关开启后，首页相关的内容将在启动套件时默认隐藏：":
        "Если включить этот параметр, выбранные разделы главной страницы будут скрыты при запуске.",
    "vivo办公套件": "Vivo Office Kit",
    "自动同步录音文件": "Автоматическая синхронизация записей",
    "主页": "Главная", "待办": "Задачи", "年": "Год", "月": "Месяц", "周": "Неделя",
    "笔记": "Заметки", "工具箱": "Инструменты", "连接设备": "Подключить", "主界面": "Главная", "蓝心小V": "BlueLM",
    "搜索办公套件、电脑和已连接设备的文件": "Поиск файлов в Office Kit, на ПК и подключённых устройствах",
    "最近的图片和视频": "Недавние фото и видео", "导入图片视频": "Импорт фото и видео",
    "自动将本设备相册内的图片、视频备份至电脑。": "Автоматически копировать фото и видео с устройства на ПК.",
    "整机备份与恢复": "Резервное копирование и восстановление",
    "自动备份手机照片": "Автоматическое резервное копирование фотографий",
    "图片视频备份": "Резервное копирование фото и видео",
    "查看备份文件": "Открыть резервные копии",
    "备份与恢复手机数据": "Резервное копирование и восстановление данных телефона",
    "同步设置": "Синхронизация", "同步数据缓存至：": "Папка данных синхронизации",
    ". 设置同步数据缓存路径": ". Выберите папку для хранения данных синхронизации",
    ". 打开vivo办公套件的同步开关": ". Включите синхронизацию в Vivo Office Kit",
    ". 打开手机/平板电脑各应用的同步开关，并升级到最新版本":
        ". Включите синхронизацию в приложениях телефона или планшета и обновите их до последней версии",
    "开启后，云端和本地的数据将保持一致。若多个设备同时开启同步，则多设备间也将保持数据一致。":
        "При включённой синхронизации данные в облаке, на ПК и других подключённых устройствах обновляются автоматически.",
    "该路径存储了原子笔记、相册等数据，请勿随意删除，若删除可能会导致应用内容丢失。":
        "В этой папке хранятся заметки, альбомы и другие данные. Удаление папки может привести к потере данных.",
    "已开启": "Включено", "未开启": "Выключено", "未登录": "Вход не выполнен",
    "查看版本要求": "Требования к версиям", "登录账号": "Войти в аккаунт",
    "图片视频备份至：": "Копии фото и видео", "整机数据备份至：": "Копии данных телефона",
    "浏览": "Открыть", "更改": "Изменить", "打开": "Открыть", "修改": "Изменить",
    "该路径已被删除，请更改。": "Папка удалена. Выберите другую.",
    "AI搜索问答": "Поиск и ответы с помощью ИИ", "接收通知提醒": "Получение уведомлений",
    "登录vivo账号，可通过日常交流语言搜索已连接设备的文件，为您匹配相关结果及AI问答。":
        "Войдите в аккаунт Vivo, чтобы искать файлы на подключённых устройствах обычными фразами и получать ответы ИИ.",
    "为确保您能收到通知，请检查并打开电脑系统设置中的“vivo办公套件”通知。":
        "Чтобы получать уведомления, разрешите их для Vivo Office Kit в настройках Windows.",
    "加入": "Участвовать в ", "用户体验改进计划": "программе улучшения продукта",
    "允许在电脑端查看、复制手机接收的短信验证码。":
        "Просматривайте и копируйте на ПК коды подтверждения из SMS на телефоне.",
    "允许在电脑端打开手机的链接。": "Открывайте на ПК ссылки с телефона.",
    "允许在电脑端快速打开手机/平板上浏览的笔记。":
        "Открывайте на ПК заметки, которые просматривали на телефоне или планшете.",
    "场景接力": "Продолжение работы на ПК", "日程与待办管理": "Управление событиями и задачами",
    "可添加邮箱、钉钉等账号并同步账号中的日程": "Добавляйте почту, DingTalk и другие аккаунты для синхронизации событий.",
    "日历视图": "Вид календаря", "一周开始日": "Первый день недели", "其他历法": "Дополнительный календарь",
    "中国农历": "Китайский лунный", "伊斯兰历": "Исламский", "泰国农历": "Тайский лунный",
    "时区优先": "Приоритет часового пояса", "显示周数": "Показывать номера недель",
    "显示天气信息": "Показывать погоду", "在月视图、周视图中显示未来两周的天气信息":
        "Прогноз на две недели в режимах месяца и недели.",
    "周视图显示范围": "Часы в режиме недели", "12小时": "12 часов", "24小时": "24 часа",
    "提醒": "Напоминания", "默认日程提醒时间": "Напоминание о событии по умолчанию",
    "默认待办提醒时间": "Напоминание о задаче по умолчанию", "辅助功能": "Вспомогательные функции",
    "智能解析日程": "Распознавание событий",
    "新建日程时，智能解析日程并提供选择建议。": "При создании события распознаёт детали и предлагает варианты.",
    "智能录音服务": "Умные функции диктофона", "支持通过录音内容查找录音文件。":
        "Позволяет находить записи по их содержанию.",
    "点击标记后，会智能识别并生产契合时间点的标记名称。":
        "При добавлении метки название подбирается по содержанию записи в этот момент.",
    "个性化推荐服务": "Персональные рекомендации", "根据使用习惯，为您推荐相关服务":
        "Рекомендации на основе того, как вы пользуетесь приложением.",
    "清除所有聊天记录": "Очистить историю чатов",
    "清除与蓝心小V对话的所有聊天记录，该操作无法撤销。": "Вся история чатов с BlueLM будет удалена без возможности восстановления.",
    "清除": "Очистить", "取消": "Отмена", "清除成功": "История очищена", "清除失败": "Не удалось очистить историю",
    "正在加载": "Загрузка…", "图片正在加载": "Загрузка изображения…",
    "没有照片和视频": "Нет фото и видео", "无内容": "Нет данных",
    "确定关闭接收通知提醒吗？": "Отключить уведомления?",
    "关闭后，将无法收到笔记待办、日历日程设置的提醒，以及无法使用通知接力功能。":
        "Напоминания о задачах и событиях больше не будут приходить. Передача уведомлений тоже отключится.",
    "确定关闭": "Отключить",
}

JS_STRING = r'"(?:\\.|[^"\\])*"'
# These expressions identify rendered fields, not switch values, paths or IPC keys.
RENDER = re.compile(
    rf'(?P<prefix>\._v\(|\b(?:title|explain|desc|defaultHeader|defaultDesc|subTitle|tipTitle|moduleLabel|placeholder|loadText|"load-text"|content):|'
    rf'\.placeholder=|\bget textType3\(\)\{{return)'
    rf'(?P<literal>{JS_STRING})'
)
FALLBACK = re.compile(rf'(?P<prefix>\$t\("[\w.]+"\)\s*\)?:|\blinkTitle:[\w.]+\?"":)(?P<literal>{JS_STRING})')
MENU = re.compile(
    rf'(?P<prefix>\b(?:name:|\$t\("[\w.]+"\):))(?P<literal>{JS_STRING})'
    r'(?=,(?:key:"(?:account|sync|common|note|calendar|album|record|recorder|vTalk|space-optimization|account-index|'
    r'calendar-import|calendar-event-type|contacts|browser|intercept|cloudDisk|findDevice|search)"|showArrow:|isPageYun:|key:"[^"]+",icon:"cloud-))'
)
OPTION = re.compile(
    rf'(?P<prefix>\blabel:)(?P<literal>{JS_STRING})'
    r'(?=,(?:name:"calendarYear"|(?:name:"[^"]+",)?value:"(?:year|month|week|schedule|todo|day)"|'
    r'labelText:"",value:[0-3]\}))'
)

def translate_render_match(match):
    try:
        source = json.loads(match["literal"])
    except json.JSONDecodeError:
        return match[0]
    from extra_windows import COPY
    target = COPY.get(source.strip()) or STRINGS.get(source.strip()) or TEXT.get(source.strip()) or POLISH.get(source.strip())
    if source.strip() == "无" and match.re is OPTION:
        target = "Нет"
    if target is None:
        return match[0]
    start = len(source) - len(source.lstrip())
    end = len(source.rstrip())
    return match["prefix"] + quoted(source[:start] + target + source[end:])

def patch_desktop(filename, text):
    leaf = filename.rsplit("/", 1)[-1]
    if leaf == "main.js":
        for key, source, target in (
            ("winRightMenuTitle1", "打开主窗口", "Открыть главное окно"),
            ("winRightMenuTitle2", "退出应用", "Выйти из приложения"),
            ("winRightMenuTitle3", "vivo办公套件", "Vivo Office Kit"),
        ):
            anchor = key + ":" + quoted(source)
            if text.count(anchor) != 1:
                raise ValueError(f"Не найдено ожидаемое меню трея: {key}")
            text = text.replace(anchor, key + ":" + quoted(target), 1)
        return text
    from extra_windows import patch_local
    text = patch_local(leaf, patch_surface(leaf, text))
    for pattern in (RENDER, FALLBACK, MENU, OPTION):
        text = pattern.sub(translate_render_match, text)
    # Settings descriptions whose Chinese branch is a literal of a nested conditional.
    for source in ("为确保您能收到通知，请检查并打开电脑系统设置中的“vivo办公套件”通知。",
                   "允许在电脑端快速打开手机/平板上浏览的笔记。", "笔记"):
        old = ":" + quoted(source)
        if source == "笔记":
            old = '$t("note.noteAbroadTitle")' + old
            new = '$t("note.noteAbroadTitle"):' + quoted(TEXT[source])
        else:
            new = ":" + quoted(TEXT[source])
            old = "?" + quoted(source) if source.startswith("为确保") else old
            new = "?" + quoted(TEXT[source]) if source.startswith("为确保") else new
        text = text.replace(old, new)
    text = text.replace(
        'slot:"button"},[l._v("前往"+l._s(l.subTitleBySystem))]',
        'slot:"button"},[l._v("Открыть настройки Windows")]',
    )
    text = re.sub(
        r'(a\("VButton",\{staticStyle:\{)width:"48px"(?:,"margin-inline-end":"5px")?'
        r'(\},attrs:\{primary:"",plain:"",small:""\},on:\{click:function\(e\)\{return l\.(?:toFileFn\(l\.backupDir\)|inputchange\("photo"\)))',
        r'\1minWidth:"68px",paddingInline:"8px"\2',
        text,
    )
    if leaf == "renderer.js":
        text = text.replace(
            'isExpand:l.isExpand,tipDisable:l.isExpand||e.showAutoPopover,isNeedOverflowTip:!l.isExport,',
            'isExpand:l.isExpand,tipDisable:e.showAutoPopover,isNeedOverflowTip:!0,',
        )
        for source, target in (
            ('renderSimple("清除所有聊天记录","清除与蓝心小V对话的所有聊天记录，该操作无法撤销。"',
             'renderSimple("Очистить историю чатов?","Вся история чатов с BlueLM будет удалена без возможности восстановления."'),
            ('text:"清除",type:"danger",click:()=>{window._log.info("vtalk clear start")',
             'text:"Очистить",type:"danger",click:()=>{window._log.info("vtalk clear start")'),
            ('text:"取消",click:()=>{i.taskReportConfirmClick("clear",0)}',
             'text:"Отмена",click:()=>{i.taskReportConfirmClick("clear",0)}'),
            ('$message.success("清除成功")', '$message.success("История очищена")'),
            ('$message.error("清除失败")', '$message.error("Не удалось очистить историю")'),
        ):
            text = text.replace(source, target)
        text = text.replace(
            'width:"48px"},attrs:{primary:"",plain:"",small:""},on:{click:l.clearTalkHistoryConfirm}',
            'minWidth:"72px",paddingInline:"8px"},attrs:{primary:"",plain:"",small:""},on:{click:l.clearTalkHistoryConfirm}',
        )
    if leaf in ("127.js", "renderer.js", "components-connection.js"):
        state = "e.deviceBackupRestoreState.txt"
        text = text.replace(
            f"e._s({state}+e.deviceBackupRestoreState.progress)",
            f'e._s(({state}==="备份与恢复手机数据"?"Резервное копирование и восстановление данных телефона":{state})+e.deviceBackupRestoreState.progress)',
        )
    if leaf == "app-modules.js":
        text = text.replace(
            'let m=`自动备份${d}照片`',
            'let m=`Автоматическое копирование фото (${d==="手机"?"телефон":"планшет"})`',
        )
        text = text.replace(
            'CAT_TYPE.IMAGE:a=t?"相册集":"图片";break;',
            'CAT_TYPE.IMAGE:a=t?"Альбомы":"Изображения";break;',
        )
    for prefix, source, target in (
        (':', '无录音', 'Нет записей'),
        ('clientBucketDisplayName=', '导入项目', 'Импорт'),
        ('clientBucketDisplayName:', '全部项目', 'Все элементы'),
        ('clientBucketDisplayName:', '最近删除', 'Недавно удалённые'),
    ):
        if prefix == ':' and leaf != '125.js':
            continue
        text = text.replace(prefix + quoted(source), prefix + quoted(target))
    return text
