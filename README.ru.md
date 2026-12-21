<p align="center">
  <img src="web/static/logo.svg" alt="Nuvio" width="64" height="64">
</p>

<h1 align="center">Nuvio</h1>

<p align="center"><a href="README.md">English</a> · Русский</p>

<p align="center">
  Telegram-бот для скачивания видео, фото-постов и аудио с YouTube, TikTok, Instagram, Rutube, VK Video и X<br>
  с поддержкой кэширования, аналитики и автоматического обновления yt-dlp.
</p>

---

## Возможности

- YouTube (видео + Shorts), TikTok, Instagram (посты, reels, фото-посты, карусели), Rutube, VK Video, X
- Для YouTube бот предпочитает русскую звуковую дорожку, если она доступна и помещается в лимит Telegram; иначе использует оригинальную или доступную. В меню аудио показан язык каждой дорожки
- TikTok и Instagram фото-посты: каждая картинка отправляется отдельным сообщением, звук - отдельно, если он есть
- Извлечение аудио (MP3 192k через FFmpeg для видео и отдельная звуковая дорожка для фото-постов)
- Кэширование file_id -- мгновенная повторная отправка через Telegram CDN
- Файлы до 2 ГБ отправляются через локальный Telegram Bot API
- Загруженные медиа удаляются после отправки; постоянно хранятся только базы и кэш `file_id`
- Защита от спама (4 запроса за 5 секунд = cooldown 10 секунд)
- Админские команды: `/cache_stats`, `/search_cache`, `/cleanup_cache`, `/admin` (управление cookies)
- **CSI (Customer Satisfaction Index)** - автоматические опросы удовлетворенности (шкала 0–10) с текстовой обратной связью для оценок <7; метрики NPS/CSI на дашборде. Частота опроса настраивается на странице `/settings` WebUI (по умолчанию раз в 14 дней) и применяется без перезапуска бота
- Обратная связь через `/feedback` или кнопку под ошибкой; обращения доступны в WebUI
- Блокировка и разблокировка пользователей в карточках WebUI, без перезапуска бота
- WebUI-дашборд аналитики (FastAPI + Jinja2 + Chart.js)
- HTTP API для скачивания видео и аудио по ссылке; ключи выдаются, перевыпускаются, получают срок действия и отзываются в WebUI
- Предложения обновления yt-dlp через scheduled PR с проверкой нового образа
- Готовность к headless/systemd-развертыванию (`init_env.sh` в качестве `ExecStartPre`)
- Поддержка Docker

### X, Rutube и VK Video

- **X (Twitter)** - отправьте ссылку на публичный пост с `x.com` или `twitter.com`, чтобы скачать первое видео. Для выбора конкретного вложения укажите его номер, например `https://x.com/example/status/123456789/video/2`
- **Rutube** - поддерживаются обычные видео, Shorts, embed и плейлисты. Скачивание выполняется через yt-dlp напрямую, без необходимости в cookies
- **VK Video** - поддерживаются видео, клипы, посты со стены и завершенные трансляции по ссылкам `vk.ru/live-...`. Для прямых MP4 бот заранее проверяет размер и выбирает наибольшее качество в пределах лимита Telegram. Например, для длинного архива может быть доступно 480p вместо слишком большого 1080p. Активные эфиры не отправляются как файл. Cookies не требуются для публичных видео
- Для всех трех платформ доступны кнопки "Скачать видео" и "Только аудио (MP3)". Аудио извлекается через FFmpeg в формате MP3 192k

### Фото-посты и карусели

- TikTok-ссылки вида `.../photo/...` скачиваются как набор изображений; если в посте есть звук, бот отправляет его отдельным сообщением после картинок
- Instagram фото-посты и карусели скачиваются как исходные картинки поста без сборки в видео
- Если у фото-поста нет звука, бот просто отправит картинки и не завершится ошибкой

## Быстрый старт

### Требования

- Python 3.14+
- FFmpeg
- Deno 2.3+ для полного набора форматов YouTube (в Docker-образ включен)
- Токен Telegram-бота ([@BotFather](https://t.me/BotFather))
- `API_ID` и `API_HASH` приложения с [my.telegram.org](https://my.telegram.org)

### Установка

```bash
git clone https://github.com/mazixs/nuvio.git
cd nuvio
pip install -r requirements.txt
```

Скопируйте `.env.example` в `.secrets/.env`. Для Docker заполните
`TELEGRAM_TOKEN`, `ADMIN_IDS`, `TELEGRAM_API_ID` и `TELEGRAM_API_HASH`:

```bash
mkdir -p .secrets
cp .env.example .secrets/.env
# отредактируйте .secrets/.env
```

Запуск бота и, отдельным процессом, WebUI-дашборда:

```bash
python main.py     # бот
python -m web      # дашборд на http://localhost:8080
python -m api      # HTTP API на http://localhost:8090 (необязательно)
```

Прямой запуск `python main.py` использует облачный Bot API с лимитом 50 МБ.
Для больших файлов используйте полный Docker-стек ниже.

### Docker

```bash
mkdir -p .secrets
cp .env.example .secrets/.env
# Заполните обязательные значения и задайте WEB_PASSWORD

# Локальная сборка
docker compose --env-file .secrets/.env -f compose.yaml -f compose.dev.yaml up -d --build

# Готовый образ Nuvio из GHCR
docker compose --env-file .secrets/.env up -d
```

Дашборд будет доступен на `http://localhost:<WEB_PORT>` (по умолчанию 8080).
Порт локального Bot API наружу не публикуется. HTTP API запускается только с
`--profile api`, подробности в [руководстве по API](docs/guides/api.md).

Подробная настройка Docker (порты, пароли, volumes, cookies) - в [`docs/guides/deployment.md`](docs/guides/deployment.md).

---

## CI/CD

- **CI** - полный набор тестов, покрытие не ниже 70%, линтинг и Docker
  smoke-проверки и Trivy-сканирование исправимых HIGH/CRITICAL уязвимостей
  на каждый push/PR в `main` и `develop`, а также вручную или из задачи
  обновления yt-dlp через `workflow_dispatch`
- **Релиз** - при пуше тега `v*` автоматически:
  - Прогоняются тесты
  - Собирается canonical digest с SBOM и provenance
  - Опубликованный digest проходит smoke-проверку
  - Проверенному digest назначаются теги версий в GHCR
  - Генерируется changelog из коммитов
  - Создается GitHub Release только после успешной публикации образа

Создание нового релиза:

```bash
git tag v1.0.0
git push origin v1.0.0
```

---

## Конфигурация

| Переменная | Обязательная | По умолчанию | Описание |
|---|---|---|---|
| `TELEGRAM_TOKEN` | да | -- | Токен бота от @BotFather |
| `ADMIN_IDS` | да | -- | Список ID администраторов через запятую |
| `TELEGRAM_API_ID` | да для Docker | -- | ID приложения с my.telegram.org |
| `TELEGRAM_API_HASH` | да для Docker | -- | Hash приложения с my.telegram.org |
| `WEB_USERNAME` | нет | `admin` | Логин для WebUI-дашборда |
| `WEB_PASSWORD` | нет | -- | Пароль для WebUI-дашборда. Пока он не задан, вход закрыт |
| `WEB_SECRET_KEY` | нет | авто | Ключ подписи сессий, от 32 символов (см. ниже) |
| `WEB_PORT` | нет | `8080` | Порт WebUI-дашборда |
| `FAIL2BAN_RETRIES` | нет | `5` | Неудачных попыток логина до блокировки IP |
| `FAIL2BAN_TIME` | нет | `10m` | Время блокировки IP (`10m`, `1h`, `300`) |
| `API_PORT` | нет | `8090` | Порт HTTP API |
| `API_DOWNLOAD_WORKERS` | нет | `4` | Одновременных загрузок HTTP API на все ключи |
| `API_MAX_ACTIVE_JOBS` | нет | `2` | Задач в очереди и в работе на один ключ |
| `API_RATE_LIMIT_PER_MINUTE` | нет | `120` | Запросов в минуту на один ключ |
| `API_RESULT_TTL_MINUTES` | нет | `60` | Сколько минут готовый файл доступен для скачивания |
| `API_MAX_FILE_SIZE_MB` | нет | `2000` | Наибольший файл для HTTP API, не зависит от режима Telegram |
| `API_STORAGE_LIMIT_MB` | нет | `10000` | Место под готовые файлы HTTP API всех ключей вместе |
| `LOG_LEVEL` | нет | `INFO` | Уровень логирования |
| `DOWNLOAD_WORKERS` | нет | `8` | Количество потоков в ThreadPoolExecutor |
| `DOWNLOAD_QUEUE_SIZE` | нет | `128` | Число ожидающих операций Telegram без учета работающих. Отмена проходит вне очереди. |
| `BLOCKING_TASK_TIMEOUT` | нет | `600` | Таймаут блокирующих задач (секунды) |
| `TIKTOK_FAST_PATH` | нет | `true` | Быстрый путь TikTok: прямая H.264-ссылка вместо yt-dlp (576×1024, без перекодирования). Флаг входит в рецепт кеша, поэтому его смена выбирает другой результат - см. ниже |
| `INSTAGRAM_FAST_PATH` | нет | `true` | Быстрый путь Instagram: прямая ссылка из GraphQL вместо yt-dlp (~1.9 с против 7.5 с, качество то же - H.264 + AAC) |
| `YTDLP_CLI_FALLBACK` | нет | `true` | Использовать CLI-режим yt-dlp как запасной путь |
| `YTDLP_CLI_TIMEOUT` | нет | `900` | Таймаут CLI-вызова yt-dlp (секунды) |
| `CANARY_ENABLED` | нет | `false` | Канареечная проверка YouTube по расписанию: бот сам качает эталонный ролик и зовет админов, если сломалось |
| `CANARY_INTERVAL_HOURS` | нет | `12` | Часы между проверками (допустимо 1–168) |
| `CANARY_VIDEO_ID` | нет | `6WFj-CKldv4` | Id эталонного ролика. Нужен длиннее пары минут - на коротком клипе поломка не проявляется |
| `DATA_DIR` | нет | корень репозитория | Каталог баз данных (`analytics.db`, `telegram_cache.db`). В Docker задает compose: `/app/data` |
| `TEMP_DIR` | нет | `./temp` | Каталог временных медиа. В Docker задает compose: `/app/media` (общий том с Bot API) |
| `TELEGRAM_LOCAL_MODE` | нет | `false` | Локальный Bot API вместо облачного. В Docker задает compose: `true` |
| `TELEGRAM_BOT_API_BASE_URL` | нет | -- | URL локального Bot API. Задает compose, вручную не нужен |
| `TELEGRAM_BOT_API_FILE_URL` | нет | -- | URL файлового эндпоинта локального Bot API. Задает compose |
| `TELEGRAM_MAX_FILE_SIZE_MB` | нет | `2000` локально, `50` в облачном режиме | Желаемый лимит отправки. Может только снизить лимит режима доставки |

`TELEGRAM_LOCAL_MODE` и адреса Bot API задает `compose.yaml`; в `.env.example` их нет
намеренно - при прямом запуске они не нужны, а в Docker их не надо трогать.

### Кеш медиа и очистка

Пригодные `file_id` и ссылки на источники хранятся без срока по умолчанию.
Кеш поддерживает видео, фото, полные альбомы, смешанные публикации и аудио.
В настройках WebUI можно включить очистку и выбрать число дней после последнего
успешного использования. Переменные окружения и перезапуск для этого не нужны.
`/cleanup_cache` использует ту же политику и ничего не удаляет, если очистка
выключена. Временные скачанные файлы очищаются независимо.

Кеш разделяет ботов, рецепты обработки и фактические типы файлов Telegram.
Изменение `TIKTOK_FAST_PATH` создает другой рецепт и не возвращает прежнее
качество из кеша. Старые записи без подтвержденных бота, типа и рецепта сохраняются
для просмотра, но автоматически не используются. Подробнее:
[хранение кеша и миграция](docs/guides/cache-and-delivery.md).

### WEB_SECRET_KEY

Ключ подписи сессионных cookie. Если не задан - генерируется случайный при каждом старте, и после рестарта контейнера все сессии сбрасываются (нужно залогиниться заново). Ключ короче 32 символов не используется: вместо него тоже генерируется случайный.

Генерация:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Результат (64 hex-символа) вставить в `.secrets/.env`:

```env
WEB_SECRET_KEY=<результат команды выше>
```

---

## Безопасность

- **SQL-инъекции** - все запросы к БД используют параметризацию (`?`), данные никогда не подставляются в SQL напрямую
- **Логин** - сравнение с env-переменными, без обращений к БД. Timing-safe сравнение (`hmac.compare_digest`) защищает от timing-атак
- **Brute-force** - fail2ban: `FAIL2BAN_RETRIES` попыток (по умолчанию 5) → блокировка IP на `FAIL2BAN_TIME` (по умолчанию 10 минут). Формат времени: `15m`, `1h`, `300`
- **Длина ввода** - логин и пароль ограничены 128 символами, обрезаются на входе
- **Сессии** - подписаны HMAC через `SessionMiddleware`, подделка без `WEB_SECRET_KEY` невозможна
- **Swagger/ReDoc и схема OpenAPI** - отключены (`docs_url=None, redoc_url=None, openapi_url=None`), `/openapi.json` отвечает 404
- **Jinja2** - автоэкранирование HTML по умолчанию, защита от XSS
- **Ошибки** - не раскрывают внутреннюю структуру БД или стектрейсы пользователю
- **Ключи HTTP API** хранятся только как SHA-256 и показываются один раз; каждый ключ видит только свои загрузки, а ключ в строке запроса не принимается

---

## Команды бота

| Команда | Описание | Доступ |
|---|---|---|
| `/start` | Приветственное сообщение и краткая справка | Все пользователи |
| `/help` | Подробная справка по использованию бота | Все пользователи |
| `/download <URL>` | Скачать видео, фото-пост или звук по ссылке (необязательна -- достаточно отправить ссылку) | Все пользователи |
| `/admin` | Панель администратора (управление cookies) | Администраторы |
| `/cache_stats` | Статистика кэша file_id | Администраторы |
| `/cleanup_cache` | Очистка устаревших записей кэша | Администраторы |
| `/search_cache` | Поиск по кэшу file_id | Администраторы |

---

## Структура проекта

```
nuvio/
├── main.py
├── config.py
├── messages.py
├── utils/
│   ├── telegram_utils.py        # хэндлеры, антиспам, отправка файлов
│   ├── callback_fsm.py          # разбор callback-данных и хранилище сессий
│   ├── cancellation.py          # отмена длительных задач по session_id
│   ├── platform_actions.py      # связь действий пользователя с платформой
│   ├── public_errors.py         # безопасная классификация ошибок
│   ├── youtube_utils.py
│   ├── tiktok_instagram_utils.py
│   ├── rutube_vk_utils.py
│   ├── ytdlp_common.py          # общие сетевые опции yt-dlp и backoff
│   ├── fast_path.py             # общие примитивы быстрых путей
│   ├── tiktok_fast_path.py
│   ├── instagram_fast_path.py
│   ├── url_delivery.py          # отдать ссылку вместо файла
│   ├── file_delivery.py         # выбор метода отправки по расширению
│   ├── tg_video_choice.py       # выбор формата под лимит доставки
│   ├── subtitles.py
│   ├── media_processor.py
│   ├── video_cache.py
│   ├── analytics_db.py
│   ├── ytdlp_runtime.py
│   ├── cookie_manager.py
│   ├── cookie_health.py
│   ├── cookie_workfile.py       # рабочая копия cookies для yt-dlp
│   ├── logger.py
│   ├── cache_commands.py
│   └── temp_file_manager.py
├── web/
│   ├── app.py
│   ├── __main__.py          # точка входа: `python -m web`
│   ├── templates/
│   └── static/
├── tests/
├── docs/
├── scripts/                 # генерация release notes
├── .secrets/
├── CLAUDE.md                # инструкции для Claude Code
├── AGENTS.md                # расширенный справочник по проекту
├── LICENSE
├── init_env.sh              # подготовка окружения для headless/systemd
├── pyproject.toml           # конфигурация ruff (per-file-ignores и т.д.)
├── pytest.ini               # маркеры и настройки pytest
├── .github/workflows/       # CI/CD (тесты, линтинг, релиз, GHCR)
├── Dockerfile
├── Dockerfile.telegram-bot-api
├── compose.yaml             # основной стек с локальным Bot API
├── compose.dev.yaml         # сборка Nuvio из исходников
├── requirements.in          # прямые runtime-зависимости
├── requirements.txt         # runtime lock-файл с хешами
├── requirements-dev.in      # прямые инструменты разработки
└── requirements-dev.txt     # полный dev/CI lock-файл с хешами
```

| Модуль | Назначение |
|---|---|
| `main.py` | Точка входа: async event-loop, graceful shutdown, scheduled tasks |
| `config.py` | Парсинг переменных окружения с типизацией, пути к секретам |
| `messages.py` | Все пользовательские тексты и сообщения бота |
| `telegram_utils.py` | Хэндлеры бота: команды, callback-кнопки, обработка URL, отправка файлов |
| `youtube_utils.py` | Загрузка YouTube/Shorts через yt-dlp с cookie-поддержкой и smart retry |
| `tiktok_instagram_utils.py` | TikTok и Instagram: видео, фото-посты, карусели, запасные пути для картинок и отдельного звука |
| `rutube_vk_utils.py` | Rutube, VK Video и X - видео и аудио через yt-dlp |
| `media_processor.py` | FFmpeg: извлечение аудио, конвертация WebM в MP4, мерж аудио/видео |
| `video_cache.py` | SQLite-кеш file_id и полных альбомов (WAL, очистка по настройке WebUI) |
| `analytics_db.py` | SQLite-аналитика: таблицы `users`, `events`, `csi_responses`, `settings` (WAL mode) |
| `ytdlp_runtime.py` | Версия yt-dlp и CLI fallback |
| `cookie_manager.py` | Админский интерфейс загрузки cookies |
| `cookie_health.py` | Валидация и проверка здоровья cookies |
| `logger.py` | Настройка логирования (rotating file handler, 10MB, 5 backups) |
| `cache_commands.py` | Обработчики админских команд для управления кэшем |
| `temp_file_manager.py` | Управление временными файлами при скачивании |
| `callback_fsm.py` | Разбор `callback_data` и хранилище сессий (LRU, до 5 на пользователя) |
| `cancellation.py` | Отмена длительных задач по `session_id` через `progress_hooks` |
| `platform_actions.py` | Чистые решения: действие пользователя → платформа и ключ кэша |
| `public_errors.py` | Классификация ошибок в безопасный текст без внутренних деталей |
| `ytdlp_common.py` | Общие сетевые опции yt-dlp, exponential backoff, проверка лимита размера |
| `fast_path.py` | Общие примитивы быстрых путей: allowlist домена и отказ от пути |
| `tiktok_fast_path.py` | Прямая H.264-ссылка TikTok вместо yt-dlp (флаг `TIKTOK_FAST_PATH`) |
| `instagram_fast_path.py` | Прямая ссылка Instagram из GraphQL (флаг `INSTAGRAM_FAST_PATH`) |
| `url_delivery.py` | Решение отдать медиа ссылкой вместо файла (до 20 МБ, фото до 5 МБ) |
| `file_delivery.py` | Выбор метода отправки Telegram по расширению файла |
| `tg_video_choice.py` | Выбор формата YouTube под лимит доставки (каскад по разрешению) |
| `subtitles.py` | Языки субтитров и сборка TXT из SRT |
| `cookie_workfile.py` | Рабочая копия cookie-файла: yt-dlp перезаписывает переданный файл |
| `web/app.py` | FastAPI-приложение: логин, дашборд, список и детали пользователей, страница настроек |
| `web/__main__.py` | Точка входа WebUI: `python -m web` |

---

## Тестирование

```bash
python -m pip install --requirement requirements-dev.txt
pytest                              # все тесты
pytest tests/test_youtube_smoke.py -v  # один файл с подробным выводом
pytest -k "test_name"               # запуск конкретного теста
coverage run --branch -m pytest tests/
coverage report --fail-under=70     # та же граница, что в CI
```

`requirements.in` и `requirements-dev.in` содержат прямые зависимости.
Lock-файлы с хешами пересобираются командами:

```bash
uv pip compile --python-version 3.14 --generate-hashes --output-file requirements.txt requirements.in
uv pip compile --python-version 3.14 --generate-hashes --output-file requirements-dev.txt requirements-dev.in
```

Для yt-dlp используйте одну команду с точной версией:

```bash
python scripts/update_ytdlp.py 2026.12.18.232715.dev0
```

Она обновляет pin и оба lock-файла, затем проверяет код. Еженедельная задача
GitHub предлагает свежую nightly отдельным PR. Работающий бот получает версию
только после выпуска и загрузки нового образа. Состояние текущего образа,
Deno и последней проверки YouTube видно в `/admin`.

Маркеры: `syntax`, `unit`, `integration`. Тесты не обращаются к платформам по
сети: внешние границы yt-dlp, FFmpeg и Telegram подменяются.

---

## Документация

Подробная документация (на английском) находится в директории [`docs/`](docs/); начните с [оглавления](docs/index.md):

- [Архитектура проекта](docs/reference/architecture.md) и [FSM-анализ](docs/reference/fsm-architecture.md)
- [Руководство по развертыванию](docs/guides/deployment.md)
- [Справочник по конфигурации](docs/guides/configuration.md)
- [HTTP API](docs/guides/api.md)
- [Устранение неполадок](docs/runbooks/common-issues.md)
- [Коды ошибок](docs/reference/error-codes.md)

---

## Лицензия

Условия лицензирования указаны в файле [LICENSE](LICENSE).
