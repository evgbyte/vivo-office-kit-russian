# Русификатор Vivo Office Kit · Vivo Russian Kit v0.6.1-alpha.3

[English README](README.en.md)

Предварительная русская локализация **китайских сборок Vivo Office Kit 7.2.1 и 7.0.6** с **VivoControl 3.0.6** для Windows x64. Установщик сверяет контрольные суммы файлов Vivo перед заменой. [Официальный сайт Vivo Office Kit](https://pc.vivo.com/#/)

[Скачать установщик для Windows x64](https://github.com/evgbyte/vivo-office-kit-russian/releases/download/v0.6.1-alpha.3/Vivo-Russian-Kit-v0.6.1-alpha.3-Windows-x64.zip) · [Страница релиза и SHA-256](https://github.com/evgbyte/vivo-office-kit-russian/releases/tag/v0.6.1-alpha.3)

## Установка и возврат языка

1. Распакуйте весь ZIP. Папка `_internal` должна лежать рядом с `Vivo Russian Kit.exe`. Python и Tcl/Tk уже в комплекте.
2. Если Vivo Office Kit ещё ни разу не запускался, откройте его под своей учётной записью Windows. Затем полностью закройте Office Kit, VivoControl и окно трансляции. Для выхода из Office Kit используйте значок в области уведомлений.
3. Запустите `Vivo Russian Kit.exe` от имени администратора под той же учётной записью. Выберите **«Проверить совместимость»**, затем **«Установить русский»**. После сообщения об успехе снова откройте Office Kit.
4. Для отката закройте Vivo и выберите **«Вернуть китайский»** или **«Вернуть английский»**. Английский доступен при наличии сохранённой проверенной пары английских архивов.

Установка и откат работают офлайн. Резервные копии хранятся в `.vivo-russian-kit` внутри папки установки Vivo. Если установка прервалась, запустите установщик снова для проверки состояния. После официального обновления Office Kit повторите проверку совместимости. Если официальный установщик заменил ресурсы, русификацию может потребоваться применить заново. [Устранение неполадок](https://github.com/evgbyte/vivo-office-kit-russian/blob/v0.6.1-alpha.3/TROUBLESHOOTING.md)

## Что нового в v0.6.1-alpha.3

- В разделе «Настройки → Версия» Vivo Office Kit 7.2.1 указаны разработчик русификатора Евгений Иванов и ссылки на его профили. [Telegram](https://t.me/evgeny9149) · [GitHub](https://github.com/evgbyte)
- В панели «Файлы» Vivo Office Kit 7.2.1 пространства хватает для названий категорий и счётчиков. Длинные названия переносятся при необходимости.
- Для будущих китайских сборок с совместимой структурой ресурсов установщик принимает проверенный профиль из файла `compatibility.json` рядом с EXE. Для каждой новой версии нужен профиль. [Формат профиля и процедура проверки](https://github.com/evgbyte/vivo-office-kit-russian/blob/v0.6.1-alpha.3/VERSION-ADAPTERS.md)

## Другие возможности в 7.2.1

- Надпись «Защита конфиденциальности» помещается целиком в левом меню, а «Открыть», «Изменить» и «Очистить» помещаются на кнопках.
- Исправлены китайские подписи в диктофоне, облачной панели, настройках и карточке автокопирования фотографий.
- **Окно трансляции vivoScreen открывается на русском** при запуске из Vivo Office Kit 7.2.1 CN на проверенной конфигурации. Меню окна и подсказки при заблокированном телефоне тоже на русском.

Панель «Файлы» проверена в Office Kit 7.2.1 с подключённым Vivo X200 Pro. Обновление с v0.6.0-alpha.3 и возврат на английский проверены на копии. Загрузка профиля и возврат китайских ресурсов протестированы на имитации новой версии. Русские ресурсы для 7.0.6 совпадают с предыдущим выпуском. Чистая Windows x64 и PCMode ещё требуют практической проверки. Серверные окна, часть иллюстраций и данные телефона могут содержать китайский. [Совместимость](https://github.com/evgbyte/vivo-office-kit-russian/blob/v0.6.1-alpha.3/COMPATIBILITY.md) · [Трансляция экрана](https://github.com/evgbyte/vivo-office-kit-russian/blob/v0.6.1-alpha.3/VIVOSCREEN-RESEARCH.md)

## Исходники и авторство

Исходники этой сборки и инструкция по сборке находятся в теге v0.6.1-alpha.3. Сообщая об ошибке, укажите версию Vivo, раздел и шаги для воспроизведения. Перед отправкой скриншотов скройте данные аккаунта, устройства и личных файлов. [Исходники релиза](https://github.com/evgbyte/vivo-office-kit-russian/tree/v0.6.1-alpha.3) · [Сборка](https://github.com/evgbyte/vivo-office-kit-russian/blob/v0.6.1-alpha.3/BUILD.md) · [Сообщить об ошибке](https://github.com/evgbyte/vivo-office-kit-russian/issues/new?template=bug-report.yml) · [Проблемы и предложения](https://github.com/evgbyte/vivo-office-kit-russian/issues)

Шаблоны переключения языка адаптированы из MIT-проекта DrDolomite. При исследовании календаря использованы материалы Benhur2a. Часть ранних переводов подготовлена локально с помощью Argos Translate. Архивы Vivo и данные пользователя в релиз не входят. [DrDolomite](https://github.com/dr-dolomite/vivo-office-kit-english) · [Benhur2a](https://github.com/Benhur2a/vivo-office-kit-translator) · [Лицензия](LICENSE) · [Уведомление Benhur2a](https://github.com/evgbyte/vivo-office-kit-russian/blob/v0.6.1-alpha.3/LICENSE-BENHUR2A.txt)
