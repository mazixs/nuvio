<p align="center"><img src="web/static/logo.svg" width="56" height="56" alt=""></p>
<h1 align="center">Nuvio</h1>
<p align="center">English · <a href="README.ru.md">Русский</a></p>

Send a link to the Telegram bot and choose a video, a photo album or MP3 audio. Nuvio works with **YouTube, TikTok, Instagram, Rutube, VK Video and X**.

<p align="center">
  <a href="docs/guides/images/prism-desktop-en.png"><img src="docs/guides/images/prism-desktop-en.png" width="72.5%" alt="Nuvio on desktop, deliveries by platform over 30 days"></a>
  <a href="docs/guides/images/prism-mobile-en.png"><img src="docs/guides/images/prism-mobile-en.png" width="25.3%" alt="Nuvio on mobile, the same 30 days"></a>
</p>
<p align="center"><em>WebUI on desktop and mobile · Sample data</em></p>

Select a layer in **Overview** to see requests, unique users and confirmed Telegram deliveries for one platform. **Compare** shows all six over 24 hours, 7 days or 30 days.

## Quick start

Use Git and Docker Compose to run the bot, WebUI and local Telegram Bot API. This setup supports files up to **2 GB**.

```bash
git clone \
  https://github.com/mazixs/nuvio
cd nuvio
mkdir -p .secrets
cp .env.example .secrets/.env
```

For a new installation, set these values in `.secrets/.env`.

- `TELEGRAM_TOKEN` — bot token from @BotFather.
- `ADMIN_IDS` — comma-separated Telegram IDs of administrators.
- `TELEGRAM_API_ID` and `TELEGRAM_API_HASH` — app credentials from [my.telegram.org](https://my.telegram.org).
- `WEB_PASSWORD` — password for WebUI sign-in.

Build Nuvio from source.

```bash
docker compose \
  --env-file .secrets/.env \
  -f compose.yaml \
  -f compose.dev.yaml \
  up -d --build
```

Send `/start` to the bot. Open `http://localhost:8080` and sign in as `admin` with your password.

<details>
<summary>Published image or local Python setup</summary>

To use the published Nuvio image, run `docker compose --env-file .secrets/.env up -d` instead of building from source. The UI depends on the release.

For a direct Linux run, install Python 3.14+, FFmpeg and Deno 2.3+ for full YouTube format support. Keep the token and administrator IDs. The cloud Bot API limits files to **50 MB**.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install \
  -r requirements.txt
python main.py
```

Start the WebUI in another terminal with `.venv/bin/python -m web`.

</details>

## Using Nuvio

- **Video and audio.** Send a URL or use `/download <URL>`. Choose a quality or extract MP3 at 192 kbps. On YouTube the bot prefers a Russian audio track when it fits the size limit.
- **Albums.** TikTok photo posts and Instagram carousels arrive as images. The bot sends audio separately when available.
- **Help and feedback.** Use `/help` for instructions, `/feedback` to report a problem and `/cancel` to stop writing a report.

<details>
<summary>Platform options and cache settings</summary>

- On X, append `/video/2` to a public post URL to select the second video. Rutube supports playlists. VK Video supports clips and completed live streams.
- Telegram file IDs have no expiration by default. Set an idle period in WebUI settings. `/cleanup_cache` applies that policy, `/cache_stats` shows usage and `/search_cache` searches saved IDs. Administrators manage cookies with `/admin`.
- Changing `TIKTOK_FAST_PATH` selects a different cache recipe. `INSTAGRAM_FAST_PATH` uses a direct media URL at the same quality.

</details>

## Documentation

- [Deployment](docs/guides/deployment.md) · [Configuration](docs/guides/configuration.md) · [Troubleshooting](docs/runbooks/common-issues.md)
- [Feedback and moderation](docs/guides/feedback-and-moderation.md) · [Media cache](docs/guides/cache-and-delivery.md) · [HTTP API](docs/guides/api.md)
- [Architecture](docs/reference/architecture.md) · [Contributing](docs/guides/contributing.md) · [All guides](docs/index.md)

[Pinned yt-dlp version](requirements.in) · [Apache 2.0 license](LICENSE)
