# SPDX-License-Identifier: MIT
"""Reviewed labels selected by their role in the 7.0.6 renderer."""
import json
import re

LABELS = {
    "原子笔记": "Заметки", "日历": "Календарь", "相册": "Альбомы",
    "录音机": "Диктофон", "日程": "Расписание", "更多云服务": "Другие облачные сервисы",
    "联系人": "Контакты", "浏览器": "Браузер", "骚扰拦截": "Блокировка спама",
    "云盘": "Облачный диск", "查找设备": "Найти устройство", "云服务": "Облачные сервисы",
    "无日程内容": "Нет событий", "无待办内容": "Нет задач", "无相册": "Нет альбомов",
    "同步中": "Синхронизация", "全部项目": "Все элементы", "导入项目": "Импорт",
    "最近删除": "Недавно удалённые", "无录音": "Нет записей", "录音内容搜索": "Поиск по записям",
    "标记智能命名": "Автоматические названия меток", "剪贴板": "Буфер обмена",
    "验证码接力": "Передача кодов подтверждения", "浏览器链接接力": "Передача ссылок браузера",
    "原子笔记接力": "Продолжение работы с заметками", "图片": "Изображения", "视频": "Видео",
    "默认提醒时间": "Время напоминания по умолчанию", "扬声器": "Динамик",
    "星期日": "Воскресенье", "星期一": "Понедельник", "星期二": "Вторник",
    "星期三": "Среда", "星期四": "Четверг", "星期五": "Пятница", "星期六": "Суббота",
    "数据存储路径": "Папка хранения данных", "日程管理": "Управление расписанием",
}
POLISH = {
    "Главный экран": "Главная",
    "Главный интерфейс": "Главная",
    "Просматривание": "Открыть",
    "Изменения": "Изменить",
    "Нет контента": "Нет данных",
    "Никаких фотографий и видео": "Нет фото и видео",
    "Импорт аудио с этого ПК": "Импорт аудио",
    "Импорт фотографий и видео": "Импорт фото и видео",
    "Подключение с передачей данных": "Передача данных",
    "Перенос вызова": "Звонки на ПК",
    "Дублирование экрана телефона": "Трансляция экрана",
    "Автовключение дублирования экрана телефона": "Автозапуск трансляции",
    "Устройство вывода звука при дублировании": "Вывод звука при трансляции",
    "Память Телефона": "Память телефона",
    "Просмотреть Backup файлы": "Открыть резервные копии",
    "Фото и видео Backup": "Резервное копирование фото и видео",
    "Пойти системные настройки": "Открыть настройки Windows",
    "Дублирование телефона": "Трансляция экрана",
    "Данные синхронных заметок": "Синхронизация заметок",
    "Автоматический запуск при включении": "Запускать вместе с Windows",
}
RECORD = {"total": "Все записи", "record": "Диктофон", "call": "Записи звонков",
          "apps": "Приложения", "recently": "Недавно удалённые"}
EXPECTED_RENDERERS = re.compile(r"dist/electron/(?:\d+|app-modules|app-components|renderer|child-window|module-share-preview|components-connection)\.js")
HAN_LABEL = "(?:" + "|".join(map(re.escape, LABELS)) + ")"
CARD = re.compile(r'(\btitle:)("'+HAN_LABEL+r'")(?=,showArrow:)')
NAV = re.compile(r'(\bname:)("'+HAN_LABEL+r'")(?=,key:"[a-z][a-zA-Z-]+",icon:|,path:"(?:Note|Calendar|Album|Record)View")')
WEEK = re.compile(r'(\blabel:)("(?:星期[日一二三四五六])"),labelText:"[日一二三四五六]",value:([0-6])')
EMPTY = re.compile(r'(if\("(?:calendar|todo)"===this\.type\)return)("无(?:日程|待办)内容")')
REC = re.compile(r'(\bid:"(total|record|call|apps|recently)",label:)"(?:全部|录音机|电话|应用|最近删除)"(?=,icon:)')
REC_CASE = re.compile(r'(case"(total|record|call|apps|recently)":e=)"(?:全部|录音机|电话|应用|最近删除)"(?=;break)')
ALBUM_RENDER = re.compile(r'(clientBucketDisplayName:)("(?:全部项目|导入项目|最近删除)")(?=,icon:)')
DAY_SHORT = ("Вс", "Пн", "Вт", "Ср", "Чт", "Пт", "Сб")

def quoted(value):
    return json.dumps(value, ensure_ascii=False)

def patch_reviewed(filename, text):
    if not EXPECTED_RENDERERS.fullmatch(filename):
        return text
    # Calendar chunk locations cross-checked against Benhur2a (MIT).
    leaf = filename.rsplit("/", 1)[-1]
    if leaf in {"158.js", "147.js"}:
        locale = ('{code:"ru",week:{dow:1,doy:4},buttonText:{today:"Сегодня",month:"Месяц",'
                  'week:"Неделя",day:"День",list:"Список"},weekText:"Нед",allDayText:"Весь день",'
                  'moreLinkText:"ещё",noEventsText:"Нет событий"}')
        text = text.replace('locale:"zh-cn"', "locale:" + locale, 1)
    if leaf in {"128.js", "126.js", "140.js", "171.js", "133.js", "134.js", "app-modules-note.js"}:
        text = text.replace('["日","一","二","三","四","五","六"]',
                            json.dumps(DAY_SHORT, ensure_ascii=False, separators=(",", ":")))
    if leaf == "165.js":
        text = text.replace('t.default=()=>({language:"zh_CN",',
                            't.default=()=>({language:"ru_RU",', 1)
    for pattern in (CARD, NAV, EMPTY, ALBUM_RENDER):
        text = pattern.sub(lambda m: m[1] + quoted(LABELS[json.loads(m[2])]), text)
    text = WEEK.sub(lambda m: m[1]+quoted(LABELS[json.loads(m[2])])
                    +',labelText:'+quoted(DAY_SHORT[int(m[3])])+',value:'+m[3],text)
    if filename.endswith(("app-modules.js", "/125.js")):
        for pattern in (REC, REC_CASE):
            text = pattern.sub(lambda m: m[1] + quoted(RECORD[m[2]]), text)
    return text
