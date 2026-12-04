# SPDX-License-Identifier: MIT
"""Translate the observed display paths while preserving the original data."""
import re

from reviewed import quoted

PRODUCTS = {"原子笔记": "Заметки", "笔记": "Заметки", "日历": "Календарь",
            "相册": "Альбомы", "录音机": "Диктофон", "云服务": "Облачные сервисы"}
CLOUD = {"联系人": "Контакты", "浏览器": "Браузер", "骚扰拦截": "Антиспам",
         "云盘": "Облачный диск", "查找设备": "Найти устройство"}
CALENDAR_LABELS = {
    "休": "Вых.", "班": "Раб.",
    "大雪": "Большие снега", "冬至": "Зимнее солнцестояние",
    "国家公祭日": "День памяти жертв Нанкинской резни",
    "平安夜": "Сочельник", "圣诞节": "Рождество", "元旦": "Новый год",
}
ALBUMS = {"全部项目": "Все элементы", "导入项目": "Импорт", "最近删除": "Недавно удалённые"}
STRINGS = {
    "История обратных связей": "История обращений",
    "Тип обратной связи": "Категория обращения",
    "Тип обратной связи": "Категория обращения",
    "Контактные данные": "Контакты",
    "Загрузите вложение": "Прикрепить файл",
    "反馈类型": "Категория обращения",
    "联系方式": "Контакты",
    "上传附件": "Прикрепить файл",
    "反馈记录": "История обращений",
    "云空间已满": "Облачное хранилище заполнено",
    "云空间不足": "Мало места в облачном хранилище",
    "升级云空间": "Увеличить объём хранилища",
    "没有图片和视频": "Нет фото и видео",
    "无图片和视频": "Нет фото и видео",
    "暂无图片和视频": "Нет фото и видео",
    "从这台电脑导入音频": "Импорт аудио",
    "一、笔记数据同步": "1. Включите синхронизацию заметок",
    "在手机/平板中打开原子笔记应用，进入“我的”页，开启“自动同步原子笔记”开关。":
        "Откройте «Заметки» на телефоне или планшете. На вкладке «Я» включите автоматическую синхронизацию заметок.",
    "注：若原子笔记应用的“我的”页中，“使用数据网络同步”开关为关，则仅支持WLAN下同步原子笔记数据。":
        "Если на вкладке «Я» отключена синхронизация через мобильную сеть, заметки синхронизируются только по Wi-Fi.",
    "二、选择文档数据的同步范围": "2. Выберите документы для синхронизации",
    "1.全部文档同步：": "Синхронизация всех документов",
    "开启“自动同步原子笔记”后，点击“自动同步的文档范围”设置项，选择“全部文档”，而后所有文档将自动同步至云端。":
        "Включите автоматическую синхронизацию заметок. В настройках синхронизации документов выберите «Все документы».",
    "2.仅部分文档同步：": "Синхронизация отдельных документов",
    "开启“自动同步原子笔记”后，点击“自动同步的文档范围”设置项，选择“部分文档”后，在“文档”分页中长按勾选文档，之后点击“同步到云端”，即可将对应文档同步至云端。":
        "В настройках синхронизации документов выберите «Отдельные документы». На вкладке «Документы» нажмите и удерживайте нужные документы, чтобы выделить их, затем нажмите «Синхронизировать с облаком».",
    "电脑的原子笔记数据未同步到手机/平板？": "Заметки с ПК не появились на телефоне или планшете?",
    "1. 完全退出手机/平板的原子笔记应用，并重新进入。": "1. Закройте «Заметки» на телефоне или планшете и откройте их снова.",
    "2. 进入手机/平板的“原子笔记”>“笔记”，下拉页面，尝试手动同步。":
        "2. На вкладке «Заметки» потяните список вниз, чтобы запустить синхронизацию вручную.",
    "3. 若仍未查看到笔记，请检查设备的网络状态是否满足“云同步时网络状态”设置项的要求。":
        "3. Если заметки не появились, проверьте подключение и настройки сети для облачной синхронизации.",
    "注：手机“便签”应用数据不支持同步到办公套件，请前往vivo云服务 (":
        "Данные из отдельного приложения для коротких заметок доступны в облаке Vivo (",
    ") 查看便签数据。": ").",
    "反馈历史": "История обращений",
    "Память Телефона": "Память телефона",
    "Свернуть на панель задач": "Свернуть в область уведомлений",
    "Импорт аудио с этого ПК": "Импорт аудио",
    "Никаких фотографий и видео": "Нет фото и видео",
    "Облачное хранилище полное": "Облачное хранилище заполнено",
    "Обновление облачного хранилища": "Увеличить объём хранилища",
    "Нажмите на пустую область, чтобы добавить к делу": "Нажмите на свободную область, чтобы добавить задачу",
    "点击空白处添加待办": "Нажмите на свободную область, чтобы добавить задачу",
}

SYNC_TIME = (
    '(timestamp,now)=>{'
    'const time=new Date(timestamp);'
    'if(!timestamp||!Number.isFinite(time.getTime()))return "";'
    'const delta=now-time,day=86400000;'
    'const relative=new Intl.RelativeTimeFormat("ru-RU",{numeric:"always"});'
    'if(delta>=0&&delta<60000)return "Только что";'
    'if(delta>=60000&&delta<3600000)return relative.format(-Math.floor(delta/60000),"minute");'
    'if(delta>=3600000&&delta<day)return relative.format(-Math.floor(delta/3600000),"hour");'
    'if(delta>=day&&delta<=30*day)return relative.format(-Math.floor(delta/day),"day");'
    'return new Intl.DateTimeFormat("ru-RU",{dateStyle:"short",timeStyle:"short"}).format(time);'
    '}'
)

SPACE_SIZE = (
    'value=>{'
    r'const parts=String(value??"").match(/^\s*(\d+(?:[.,]\d+)?)\s*(B|KB|MB|GB|TB)\s*$/i);'
    'if(!parts)return value??"";'
    'const units={B:"Б",KB:"КБ",MB:"МБ",GB:"ГБ",TB:"ТБ"};'
    'return new Intl.NumberFormat("ru-RU",{maximumFractionDigits:2}).format(Number(parts[1].replace(",",".")))'
    '+" "+units[parts[2].toUpperCase()];}'
)

def display_map(argument, catalog):
    """Emit a display-only lookup with a fallback to the original value."""
    choices = ",".join(f"{quoted(source)}:{quoted(target)}" for source, target in catalog.items())
    # A null prototype keeps arbitrary labels such as "constructor" as text.
    return f'((name)=>({{__proto__:null,{choices}}})[name]??name)({argument})'


def album_label(item):
    lookup = display_map(f"{item}.folderName", ALBUMS)
    return f'(!{item}.changeable&&[1,5,6].includes(Number({item}.navType))?{lookup}:{item}.folderName)'


def patch_renderer(text):
    text = re.sub(
        r'formatSyncTime\(l\)\{if\(!l\)return"";.*?(?=get hasFailedModules\(\))',
        lambda _: f'formatSyncTime(l){{return ({SYNC_TIME})(l,Date.now())}}',
        text,
    )
    text = text.replace('staticClass:"module-name"},[l._v(l._s(e.name))]',
                        'staticClass:"module-name"},[l._v(l._s(' + display_map("e.name", PRODUCTS) + '))]')
    for original, localized in (
        ('case"calendar":return"日历";case"album":return"相册";case"vivoControl":',
         'case"calendar":return"Календарь";case"album":return"Альбомы";case"vivoControl":'),
        ('case"cloudService":return"云服务";case"record":return"录音机";case"vClaw":return window.vclawName',
         'case"cloudService":return"Облачные сервисы";case"record":return"Диктофон";case"vClaw":return window.vclawName==="小V Claw"?"Xiao V Claw":window.vclawName'),
        ('?"note.noteAbroadTitle":"笔记",key:"note"', '?"note.noteAbroadTitle":"Заметки",key:"note"'),
        ('"connection.chao-ji-jian-tie-ban"):"剪贴板"', '"connection.chao-ji-jian-tie-ban"):"Общий буфер обмена"'),
        ('+". 打开vivo办公套件的同步开关"', '+". Включите синхронизацию в Vivo Office Kit"'),
        ('+". 打开手机/平板电脑各应用的同步开关，并升级到最新版本"',
         '+". Включите синхронизацию в приложениях телефона или планшета и обновите их до последней версии"'),
        ('l.isLoginType()?e.value?"已开启":"未开启":"未登录"',
         'l.isLoginType()?e.value?"Включено":"Выключено":"Вход не выполнен"'),
        ('l._v("已使用"+l._s(l.useSize+" / "+l.totalSize))',
         f'l._v("Занято "+({SPACE_SIZE})(l.useSize)+" из "+({SPACE_SIZE})(l.totalSize))'),
        ('l._v("已使用")', 'l._v("Занято")'),
        ('l._s(l.useSize+" / "+l.totalSize)', f'({SPACE_SIZE})(l.useSize)+" из "+({SPACE_SIZE})(l.totalSize)'),
        ('l._s(e.label)+":"+l._s(e.size)',
         display_map("e.label", {"其他": "Другое"}) + '+": "+(' + SPACE_SIZE + ')(e.size)'),
        ('staticClass:"title-label"},[l._v(l._s(e.label))]',
         'staticClass:"title-label"},[l._v(l._s(' + display_map("e.label", {"其他": "Другое"}) + '))]'),
        ('width:"50px"},attrs:{primary:"",plain:"",small:""},on:{click:function(e){return l.inputchange("file")',
         'minWidth:"82px",paddingInline:"8px"},attrs:{primary:"",plain:"",small:""},on:{click:function(e){return l.inputchange("file")'),
        ('{with:"92px"}','{minWidth:"132px",paddingInline:"10px"}'),
        ('a("DeviceBackupPathChangeBtn")','a("DeviceBackupPathChangeBtn",{attrs:{width:"82"}})'),
    ):
        text = text.replace(original, localized)
    for value, label in (("note", "原子笔记"), ("calendar", "日历"), ("album", "相册"),
                         ("record", "录音机"), ("recorder", "录音机")):
        translated = quoted(PRODUCTS[label])
        text = text.replace(f'value:"{value}",label:"{label}"', f'value:"{value}",label:{translated}')
        text = text.replace(f'label:"{label}",value:"{value}"', f'label:{translated},value:"{value}"')
    return text


def patch_surface(leaf, text):
    if leaf in ("renderer.js", "child-window.js", "module-share-preview.js"):
        text = patch_renderer(text)
    if leaf in ("128.js", "renderer.js"):
        for source, target in CLOUD.items():
            text = re.sub(rf'(name:){quoted(source)}(?=,path:"cloud/)',
                          lambda m: m[1] + quoted(target), text)
    if leaf in ("136.js", "137.js"):
        text = text.replace('._s(t.folderName))', '._s(' + album_label("t") + '))')
        expression = 't.folderName.length>17?t.folderName.substring(0,17)+"...":t.folderName'
        text = text.replace('._s(' + expression + ')', '._s(' + album_label("t") + ')')
    if leaf == "125.js":
        text = text.replace('get folderName(){return"最近删除"}',
                            'get folderName(){return"Недавно удалённые"}')
        text = text.replace('staticClass:"label"},[e._v(e._s(t.label))]',
                            'staticClass:"label"},[e._v(e._s(t.id==="recycle"?"Недавно удалённые":t.label))]')
    if leaf in ("147.js", "158.js"):
        text = text.replace('e._s(t.isWorkOrFreeDays)', 'e._s(' + display_map("t.isWorkOrFreeDays", CALENDAR_LABELS) + ')')
        text = text.replace('e._s(t.nlTitle)', 'e._s(' + display_map("t.nlTitle", CALENDAR_LABELS) + ')')
        for anchor, argument in (('class="filDay"> ', "n"), ('class="filDay line-color"> ', "n"),
                                 ('class="workFreeColor workCircle $' + '{r}">', "s"),
                                 ('class="workFreeColor $' + '{r}">', "s")):
            before = anchor + '$' + '{' + argument + '}'
            after = anchor + '$' + '{' + display_map(argument, CALENDAR_LABELS) + '}'
            text = text.replace(before, after)
    if leaf in ("133.js", "renderer.js"):
        text = text.replace('?"无已完成待办":"无未完成待办"', '?"Нет выполненных задач":"Нет незавершённых задач"')
    return text
