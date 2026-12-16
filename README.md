<p align="center">
  <img src="logo.png" width="110" alt="Vaulta logo">
</p>

<h1 align="center">Vaulta</h1>

<p align="center">
  Personal cloud storage on top of Telegram.<br>
  A clean web UI, a small Python backend, and your files stored in your own Telegram account.
</p>

<p align="center">
  <a href="https://render.com/deploy?repo=https://github.com/r-c-a-16/vaulta-open"><img src="https://render.com/images/deploy-to-render-button.svg" alt="Deploy to Render"></a>
</p>

> **This repository is code only.** There is no shared server and no keys. Everyone deploys their own copy with their own Telegram account.

## What's new in v2

- Interface in **Arabic, French and English** (auto-detected, switchable, RTL/LTR).
- Bring-your-own-server login: enter your server URL + password. Nothing is shared with anyone.
- Friendly errors (not a Vaulta server / unreachable / CORS), `https://` auto-prefix and a warning on plain `http`.
- Short-lived media tokens: the session token never appears in file URLs.
- API docs (`/docs`, `/redoc`, `/openapi.json`) are disabled.
- Optional `ALLOWED_ORIGINS` env var to restrict which sites can call your server.
- HTML/SVG files are always served as downloads, never rendered from your server.

> Live demo UI (no server included, bring your own): https://vaulta.ricardodz.workers.dev
> Do not run two servers with the same `SESSION_STRING` at the same time.

## Features

- Upload and download files up to 2 GB (4 GB with Telegram Premium)
- Folders, search, sorting, grid and list views, multi-select, move, rename and delete
- Preview for images, video, audio and PDF files
- Drag and drop upload, and whole-folder upload
- Storage card (used and remaining space) and a live server status indicator
- Light theme, flat design, Arabic (RTL) interface in a single HTML file
- No database and no build step: every file is a Telegram message, and its name and folder are kept in the message caption

## How it works

```
Browser (index.html)  ->  Server (main.py: FastAPI + Telethon)  ->  Telegram
```

The server signs in to your Telegram account with a `SESSION_STRING` and stores files in `STORAGE_CHAT` (your Saved Messages or a private channel). The web UI talks to the server and is protected by a password you choose (`APP_PASSWORD`).

## Project files

| File | Purpose |
|---|---|
| `main.py` | FastAPI backend that talks to Telegram through MTProto (Telethon) |
| `index.html` | The whole web UI in one file (HTML, CSS and JavaScript) |
| `gen_session.py` | One-time helper that generates your `SESSION_STRING` |
| `requirements.txt` | Python dependencies |
| `render.yaml` | Render Blueprint for one-click deployment |
| `.env.example` | Template for local environment variables |

## Deploy

### 1. Get your Telegram API credentials

Go to https://my.telegram.org, open **API development tools**, and create an application. You will get an `api_id` and an `api_hash`.

### 2. Generate a session string

Run this once on your own computer (or in Termux on Android):

```bash
pip install telethon
python gen_session.py
```

It asks for your `API_ID`, `API_HASH`, phone number, the login code, and your two-step verification password if you have one. At the end it prints your `SESSION_STRING`.

> **The session string gives full access to your Telegram account.** Treat it like a password. Never publish it and never commit it to Git.

### 3. Deploy the backend on Render

Fork this repository, then in Render choose **New > Blueprint** and select your fork. Render reads `render.yaml` automatically.

Or create a **Web Service** manually:

- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
- Environment variables:

| Variable | Value |
|---|---|
| `API_ID` | From my.telegram.org |
| `API_HASH` | From my.telegram.org |
| `SESSION_STRING` | From `gen_session.py` |
| `APP_PASSWORD` | A strong password of your choice |
| `STORAGE_CHAT` | `me` (Saved Messages) or a channel ID such as `-1001234567890` |

When the deploy finishes, open your Render URL. The server also serves the web UI from the same address.

### 4. Optional: host the UI somewhere else

Upload `index.html` alone to Cloudflare Pages or GitHub Pages. On the login screen, enter your server URL in the **Server URL** field.

## Run locally

```bash
cp .env.example .env          # then fill in the values
pip install -r requirements.txt
set -a; . ./.env; set +a
uvicorn main:app --port 8000
```

Then open http://localhost:8000

## Configuration

Both settings live at the top of the script in `index.html`:

- `QUOTA`: the capacity shown in the storage card (default 1 TB). Telegram has no real limit, so this is for display only.
- `DEFAULT_API`: a server URL to prefill on the login screen (empty by default).

Colors are CSS variables at the top of the stylesheet (`--ac` is the main accent color). The logo is embedded in `index.html` as the `LOGO` constant, so replace it with your own base64-encoded PNG if you like.

## Security notes

Please read these before deploying.

- Use a long, strong `APP_PASSWORD`. Anyone who knows it can access all your files.
- Never commit `.env` or your `SESSION_STRING`. The included `.gitignore` excludes `.env`.
- Image, video and PDF previews pass the session token in the URL. Do not share links of pages you have open.
- CORS is open (`*`) because authentication uses a Bearer token and no cookies. To restrict it to your own domain, edit `allow_origins` in `main.py`.
- This project is meant for personal use. Review Telegram's Terms of Service: heavy usage (terabytes) may get an account limited. Keep backups of anything important.
- This project is not affiliated with or endorsed by Telegram.

## Known limitations

- Render's free plan sleeps after about 15 minutes of inactivity, so the first request can take around a minute. The status indicator in the UI shows when the server is waking up.
- Large files pass through the server's temporary disk before reaching Telegram. Free plans may not have enough temporary space for files close to 2 GB.
- Do not edit the JSON captions by hand in Telegram. They store each file's name and folder.
- The user interface is in Arabic. Translating the strings in `index.html` is a welcome contribution.

## Contributing

Contributions are welcome: fork the repository, make your changes, and open a pull request. Ideas:

- Multi-language UI (English, French, and more)
- Chunked uploads for files larger than 2 GB
- Temporary share links
- Trash and restore
- Dark theme toggle

## License

[MIT](LICENSE)
