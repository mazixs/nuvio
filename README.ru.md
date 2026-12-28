<p align="center"><img src="web/static/logo.svg" width="56" height="56" alt=""></p>
<h1 align="center">Nuvio</h1>
<p align="center"><a href="README.md">English</a> · Русский</p>

Отправьте боту в Telegram ссылку и выберите видео, фотоальбом или MP3. Nuvio поддерживает **YouTube, TikTok, Instagram, Rutube, VK Видео и X**.

<p align="center">
  <a href="docs/guides/images/prism-desktop-ru.png"><img src="docs/guides/images/prism-desktop-ru.png" width="72.5%" alt="Nuvio на ПК, доставки по платформам за 30 дней"></a>
  <a href="docs/guides/images/prism-mobile-ru.png"><img src="docs/guides/images/prism-mobile-ru.png" width="25.3%" alt="Nuvio на телефоне за те же 30 дней"></a>
</p>
<p align="center"><em>WebUI на ПК и телефоне · Демоданные</em></p>

Нажмите на слой в разделе **Обзор**, чтобы увидеть число запросов, уникальных пользователей и подтверждённых доставок в Telegram для одной платформы. В разделе **Сравнение** можно сопоставить все шесть платформ за 24 часа, 7 или 30 дней.

## Быстрый старт

Для запуска нужны Git и Docker Compose. Вместе с ботом и панелью запустится локальный Telegram Bot API для отправки файлов до **2 ГБ**.

```bash
git clone \
  https://github.com/mazixs/nuvio
cd nuvio
mkdir -p .secrets
cp .env.example .secrets/.env
```

Заполните `.secrets/.env` для новой установки.

- `TELEGRAM_TOKEN` — токен бота от @BotFather.
- `ADMIN_IDS` — Telegram ID администраторов через запятую.
- `TELEGRAM_API_ID` и `TELEGRAM_API_HASH` — данные приложения с [my.telegram.org](https://my.telegram.org).
- `WEB_PASSWORD` — пароль для входа в панель.

Соберите Nuvio из исходников.

```bash
docker compose \
  --env-file .secrets/.env \
  -f compose.yaml \
  -f compose.dev.yaml \
  up -d --build
```

Отправьте боту `/start`. Откройте `http://localhost:8080` и войдите под логином `admin` с заданным паролем. Для русского интерфейса выберите **RU**.

<details>
<summary>Готовый образ или запуск через Python</summary>

Для готового образа Nuvio замените команду сборки на `docker compose --env-file .secrets/.env up -d`. Интерфейс зависит от версии релиза.

Для запуска в Linux без Docker нужны Python 3.14+, FFmpeg и Deno 2.3+ для полного набора форматов YouTube. Для бота достаточно токена и ID администраторов. Облачный Bot API ограничивает размер файла до **50 МБ**.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install \
  -r requirements.txt
python main.py
```

В другом терминале запустите панель командой `.venv/bin/python -m web`.

</details>

## Как пользоваться

- **Видео и аудио.** Отправьте ссылку или введите `/download <URL>`. Выберите качество видео или MP3 с битрейтом 192 кбит/с. Для YouTube бот предпочитает русскую дорожку, если она укладывается в лимит размера.
- **Альбомы.** Фотопосты TikTok и карусели Instagram приходят набором изображений. Если есть звук, бот отправит его отдельно.
- **Помощь и обратная связь.** Команда `/help` открывает справку, `/feedback` позволяет сообщить о проблеме, а `/cancel` отменяет ввод обращения.

<details>
<summary>Особенности платформ и настройки кеша</summary>

- В X добавьте `/video/2` к ссылке на публичный пост, чтобы выбрать второе видео. Rutube поддерживает плейлисты, VK Видео — клипы и завершённые трансляции.
- По умолчанию у идентификаторов файлов Telegram нет срока действия. В настройках панели можно задать срок хранения без обращений. Команда `/cleanup_cache` применяет это правило, `/cache_stats` показывает статистику, `/search_cache` ищет записи. Для управления cookies у администраторов есть `/admin`.
- Изменение `TIKTOK_FAST_PATH` переключает вариант кеширования. `INSTAGRAM_FAST_PATH` использует прямую ссылку на медиа с тем же качеством.

</details>

## Документация

- [Установка и обновление](docs/guides/deployment.md) · [Конфигурация](docs/guides/configuration.md) · [Решение проблем](docs/runbooks/common-issues.md)
- [Обращения и модерация](docs/guides/feedback-and-moderation.md) · [Кеш медиа](docs/guides/cache-and-delivery.md) · [HTTP API](docs/guides/api.md)
- [Архитектура](docs/reference/architecture.md) · [Разработка](docs/guides/contributing.md) · [Все материалы](docs/index.md)

[yt-dlp `2026.12.22.232701.dev0`](requirements.in) · [Лицензия Apache 2.0](LICENSE)
