# NAOKI-HUILOV

Два отдельных приложения для Windows x64. Для установки через каталог скачайте **Graphite**, распакуйте ZIP в доступную для записи папку и откройте `Graphite.exe`. В разделе **Сборки** выберите **HUILOV → Установить**.

| Приложение | Скачать предварительную версию | Исходный код |
| --- | --- | --- |
| Graphite 0.7.0 · лаунчер | [Graphite-Win64.zip](https://github.com/huilovskimark/NAOKI-HUILOV/releases/download/graphite-0.7.0-1/Graphite-Win64.zip) · [SHA-256](https://github.com/huilovskimark/NAOKI-HUILOV/releases/download/graphite-0.7.0-1/SHA256SUMS.txt) | [graphite](https://github.com/huilovskimark/NAOKI-HUILOV/tree/graphite) |
| HUILOV Core 1.3 · ядро со встроенным лаунчером | [HUILOV-Win64.zip](https://github.com/huilovskimark/NAOKI-HUILOV/releases/download/huilov-core-1-3/HUILOV-Win64.zip) · [SHA-256](https://github.com/huilovskimark/NAOKI-HUILOV/releases/download/huilov-core-1-3/SHA256SUMS.txt) | [huilov-core](https://github.com/huilovskimark/NAOKI-HUILOV/tree/huilov-core) |

Кнопка **Latest** ведёт к предыдущему стабильному выпуску. Для исходников конкретной версии берите приложенный к выпуску архив **Graphite-source.zip** или **HUILOV-source.zip**. В HUILOV Core 1.3 номер базового движка в меню и `--version` остаётся 0.9.2.

В игре **F10** открывает настройки по умолчанию, **Tab** меняет вкладку, **Esc** закрывает меню. **F9** переключает мониторинг. [Вид меню F10 на тестовых данных](https://github.com/huilovskimark/NAOKI-HUILOV/releases/download/huilov-core-1-3/HUILOV-F10.png).

## Первые шаги

- Для Graphite нужен Microsoft Edge WebView2 Runtime. В версиях до 0.6.0 первый переход делается вручную. Начиная с 0.6.0 проверка выполняется при запуске и каждый час. Обновление Graphite вступает в силу при следующем открытии. Изменить это поведение можно в разделе **Сборки**.
- Для подключения распакованной версии выберите найденную копию или **Уже скачана сборка? Указать путь**. Можно указать каталог или EXE. Отвязка оставляет файлы на месте.
- **Настройки → Сохранить** обновляет общий профиль в `%LOCALAPPDATA%\HuilovRust` или выбранной папке экспорта. Перед записью закройте игру и лаунчер сборки. Переносятся только совместимые явно заданные параметры. «Авто» оставляет значение сборки. В отчёте указаны пути и пропущенные ключи.
- Если конфиг ещё не создан, один раз откройте и закройте сборку. Для внешней копии укажите её конфиг в карточке сборки. Там же можно отключить перенос. Для возврата предыдущей версии настроек отключите перенос и восстановите файл из соседней копии `.graphite.bak`.
- HUILOV Core основан на VODKA 0.9.2 и содержит `huilov-core.exe` и `HUILOV-Launcher.exe`. Отдельная установка VODKA не нужна. Игровые файлы не входят в комплект.

Архивы не имеют цифровой подписи. Проверяйте источник, контрольные суммы и предупреждения системы безопасности. При обнаружении угрозы оставьте файл в карантине. Сторонние проекты распространяются их авторами.

[Лицензия Graphite](https://github.com/huilovskimark/NAOKI-HUILOV/blob/graphite/LICENSE) · [Лицензия HUILOV Core](https://github.com/huilovskimark/NAOKI-HUILOV/blob/huilov-core/LICENSE)
