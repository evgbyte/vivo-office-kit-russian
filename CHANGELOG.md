# v0.6.1-alpha.3

- В разделе «Версия» Vivo Office Kit 7.2.1 добавлены автор русификатора и ссылки на Telegram и GitHub.

# v0.6.1-alpha.2

- В панели «Файлы» Vivo Office Kit 7.2.1 название категории и счётчик разделены.

# v0.6.1-alpha.1

- Добавлена загрузка проверенных профилей будущих китайских сборок из `compatibility.json` рядом с установщиком.
- Диагностика неизвестной пары выводит версии Office Kit и VivoControl и SHA-256 обоих архивов. Профили 7.0.6 и 7.2.1 встроены.

# Локальная сборка v0.6.0-alpha.3 для Office Kit 7.2.1 CN

В левом меню настроек «Защита конфиденциальности» помещается целиком.

# Локальная сборка v0.6.0-alpha.2 для Office Kit 7.2.1 CN

В разделах «Синхронизация», «Общие настройки» и BlueLM ширина кнопок «Открыть», «Изменить» и «Очистить» теперь учитывает ширину надписи и боковые отступы.

# Локальная сборка v0.6.0-alpha.1 для Office Kit 7.2.1 CN

Исправлены надписи состояния «Альбомов», ссылки на настройки уведомлений, корзины диктофона, пустого списка звонков, облачной панели и карточки автокопирования фотографий. Обновление узнаёт предшествующую русскую сборку по SHA-256 и сохраняет проверенные английские архивы.

Для двух проверенных путей запуска трансляции из Office Kit добавлен отдельный языковой профиль лишь дочернему vivoScreen. Подписанные файлы Vivo остаются в поставке производителя. При восстановлении английского или китайского возвращаются прежние пути запуска. PCMode и прямой запуск исполняемого файла вне Office Kit используют настройки производителя. [Подробности проверки](VIVOSCREEN-RESEARCH.md)

---

# v0.6.0-alpha

- Добавлен профиль Office Kit 7.2.1 CN с VivoControl 3.0.6. Сохранены входные SHA-256 предыдущих русских версий для 7.0.6.
- Добавлены миграция проверенных резервных копий, восстановление исходного VivoControl при устаревшей .bak и диагностика Win32 с поиском владельца файла.
- Исправлены выбор языка в новых бандлах, переводы диктофона, календаря, Markdown, действия в карточке поиска устройства и вёрстка счётчиков.
- Обнаружен сжатый штатный русский каталог трансляции. Подготовлен локальный редакторский экспорт. Активация каталога на CN остаётся открытой.

---

# v0.5.0-alpha

- Localize verified guest UI controls in Contacts, Browser, Anti-spam, Cloud Drive and Find Device using the existing isolated preload.
- Localize the shared cloud loader, selected BlueLM welcome prompts, home empty states and automatic connection help. Adjust cloud tiles, the album sidebar and the BlueLM toolbar.
- Accept both v0.4.0-alpha archive hashes on upgrade.
- Add a differential audit against the matching English patch, and verify vivoScreen and PCMode catalogs on Qt 5.12.8.

# v0.4.0-alpha

- Localize the render paths for account storage, cloud sync, default album labels, Recorder trash, Tasks and cloud shortcuts. Preserve values consumed by action handlers.
- Format Russian elapsed time and storage units and revise sync help and feedback copy.
- Update navigation, path controls and feedback styles based on the 21-screen acceptance matrix.
- Accept both v0.3.0-alpha archive hashes on upgrade. Build, validate and hash the Windows ZIP in CI.
- Confirm the location of the native vivoScreen strings inside embedded Qt catalogs. These catalogs still require a supported external localization mechanism.

# v0.3.0-alpha

- Localized selected Chinese-build UI fallbacks in the Electron tray, global search, home, Calendar, Albums, Recorder and Settings.
- Adjusted the desktop navigation, backup controls and file-grid labels for longer text. Live DPI checks remain pending.
- Added support for updating both patched archives from v0.2.0-alpha. The installer shows progress by prepared and applied file.
- Added per-component candidate inventory and JavaScript syntax checks, and regression tests for tray actions, stable identifiers, backup button geometry and process restart during installation.
- The native vivoScreen menu and some local and remote UI remain in Chinese. See VALIDATION.md for the screenshot register and manual scenarios.

# v0.2.0-alpha

- Локализованы проверенные подписи карточек, отдельные пункты главной и поиска, пустые состояния, вкладки диктофона и видимая подпись общего раздела альбомов. Идентификаторы разделов, имена пользовательских папок и маршруты сохранены.
- Добавлены русские дни недели, подписи и настройки локали календаря в проверенных JS-модулях. Для TinyMCE выбран ru_RU.
- Добавлены проверка свободного места, проверка запуска Vivo перед каждой заменой, поддержка перехода с v0.1.0-alpha и аудит кандидатов `audit.py --visible`.
- Windows x64, автономный комплект. Релиз предварительный.
