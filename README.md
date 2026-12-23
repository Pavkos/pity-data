# pity-data — публикуемые данные приложения Pity

Это **выходная папка** для статического хоста, который приложение опрашивает на
лету (`RemoteConfig.baseURL`, сейчас `https://pavkos.github.io/pity-data/`).
Опубликованные здесь JSON-ы обновляют живые установки **без релиза в App Store**:
расписание баннеров (карточка countdown, нотификации, Live Activity) и базы
персонажей (OCR-матчинг, определение 50/50).

## Как приложение это потребляет

При запуске и при каждом возврате в foreground (троттлинг 6 ч) `RemoteDataRefresher`
скачивает файлы с ETag-кэшированием, кладёт их в Application Support и
обновляет `BannerSchedule` / `CharacterDatabase` в памяти. Порядок чтения:
скачанный кэш → бандловый seed, так что офлайн ничего не ломается.

## Файлы и схема

| Файл | Что внутри |
|---|---|
| `banner_schedule.json` | Окна баннеров: `id`, `gameRaw` (genshin/star_rail/zzz/wuthering/honkai3), `bannerTypeRaw` (character/weapon/standard/beginner/chronicled), `featured`, `startsAt`/`endsAt` (ISO-8601, UTC) |
| `<game>_characters.json` | Предметы: `id` (слаг — идентичность навсегда), `name` (канон EN), `rarity` (3/4/5), `kind` (character/weapon), `isStandard` (стандартный пул → детект проигрыша 50/50), `aliases` (варианты написания + локализованные имена для OCR) |

Версия 1.0.12 учитывает местное время сервера игры в поле `endsServer`.
Для прежних версий `endsAt` хранит момент завершения на европейском сервере.
Если `endsServer` отсутствует, у всех серверов один момент завершения.

## Как обновлять данные

[GitHub Actions](https://github.com/Pavkos/pity-data/actions/workflows/refresh.yml)
запускает `tools/refresh_banners.py` каждый день в 03:17 UTC. Для Genshin Impact
скрипт загружает расписание и добавляет новые предметы редкости 5★.

Расписания Honkai Star Rail, Zenless Zone Zero и Wuthering Waves
поддерживаются вручную. Если расписания осталось меньше чем на три дня,
проверка завершается с ошибкой. Уведомления зависят от настроек GitHub.

1. Сверьте даты с анонсами игры. Добавьте окна в `banner_schedule.json`.
   Сохраните ссылку на источник в `source` и проверьте время сервера.
2. Добавьте предметы в соответствующий файл `*_characters.json`.
   Сохраните прежние `id` для совместимости с историей игроков.
   У новых стандартных предметов редкости 5★ укажите `isStandard: true`.
   Добавьте локализованные имена в `aliases` для распознавания снимков.
3. Выполните `python3 tools/test_banners.py`, проверьте изменения JSON и
   опубликуйте их в основной ветке. Задание можно повторить вручную
   через вкладку Actions.
