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

Схема файлов **идентична** bundled seed в `Pity/Resources/Games/` — источник
правды один.

## Процесс обновления (каждый патч игр, ~раз в 3 недели)

1. Отредактируй `Pity/Resources/Games/*.json` (новые баннеры/персонажи).
2. `python3 Tools/update_pity_data.py` — провалидирует схему, предупредит об
   истекающих окнах и пересоберёт эту папку.
3. Запушь содержимое папки на хост (репозиторий GitHub Pages / R2 / S3).

Правила: слаги (`id`) не переименовывать — на них ссылаются сохранённые пуллы
пользователей; новым 5★ стандартного пула обязательно ставить `isStandard: true`;
для не-латинских рынков добавлять локализованные `aliases` (zh-Hans/zh-Hant/ja/ko/ru).

## Состояние данных (2026-06-11)

Сид собран по открытым источникам: Genshin 6.6 фаза 2 (Lohen, Mavuika — до 30.06),
HSR 4.3 (Mortenax Blade, Yao Guang до 23.06; Phainon, Cyrene до 14.07),
ZZZ 2.8 фаза 2 (Starlight Billy, Orphie & Magus до 16.06; Velina с 17.06 —
дата окончания оценочная), WuWa 3.4 (Lucy, Cartethyia до 09.07). Даты окончания
будущих окон уточняй по анонсам патчей перед публикацией.
