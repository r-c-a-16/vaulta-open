<p align="center">
  <img src="assets/banner.png" alt="Vaulta: your personal cloud storage, powered by Telegram" width="100%">
</p>

<p align="center">
  <a href="https://vaulta-c1k.pages.dev"><img src="https://img.shields.io/badge/live%20demo-open-3b7cf4?style=for-the-badge" alt="Live demo"></a>
  <a href="https://render.com/deploy?repo=https://github.com/r-c-a-16/vaulta-open"><img src="https://img.shields.io/badge/deploy%20to-Render-14202e?style=for-the-badge" alt="Deploy to Render"></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-3b7cf4" alt="MIT">
  <img src="https://img.shields.io/badge/python-3.10%2B-3b7cf4" alt="Python">
  <img src="https://img.shields.io/badge/FastAPI-Telethon-3b7cf4" alt="FastAPI and Telethon">
  <img src="https://img.shields.io/badge/UI-AR%20%C2%B7%20FR%20%C2%B7%20EN-3b7cf4" alt="Languages">
  <img src="https://img.shields.io/badge/no%20database-no%20build%20step-1f9d55" alt="No database, no build step">
</p>

<p align="center">
  <b>Vaulta</b> turns your own Telegram account into a clean, private cloud drive.<br>
  A small Python server, one HTML file, and no shared backend: <b>you own the server, the password and the data.</b>
</p>

<p align="center">
  <img src="assets/screenshot-desktop.png" alt="Vaulta web interface" width="92%">
</p>

> 🔒 **This repository is code only.** There is no shared server and there are no keys. Everyone deploys their own copy with their own Telegram account.
>
> The live demo above is just the web interface. It stores nothing and connects only to the server address **you** type in.

---

## ✨ Features

| | |
|---|---|
| 📁 **File manager** | Folders, search, sorting, grid and list views, multi-select, move, rename, delete |
| ⬆️ **Uploads** | Drag and drop, whole-folder upload, progress queue, files up to 2 GB (4 GB with Telegram Premium) |
| 👁️ **Preview** | Images, video (with seeking), audio and PDF, right in the browser |
| 📊 **Storage card** | Used and remaining space, plus a live server status indicator with ping |
| 🌍 **3 languages** | العربية (RTL), Français and English, auto-detected and switchable |
| 🔐 **Private by design** | Your password goes only to your own server; short-lived media tokens; rate-limited login |
| 🪶 **Tiny stack** | No database, no build step. Every file is a Telegram message, its name and folder live in the caption |

<p align="center">
  <img src="assets/languages.png" alt="Arabic, English and French interface" width="92%">
</p>

## 🧭 How it works

```mermaid
flowchart LR
    A["🖥️ Browser<br/>index.html"] -- "HTTPS + Bearer token" --> B["⚙️ Your server<br/>FastAPI + Telethon"]
    B -- "MTProto" --> C["✈️ Telegram<br/>Saved Messages or a private channel"]
```

The server signs in to your Telegram account with a `SESSION_STRING` and stores each file as a message in `STORAGE_CHAT`. The web interface talks to your server and is protected by the password you choose (`APP_PASSWORD`).

<p align="center">
  <img src="assets/mobile.png" alt="Mobile interface: sign in, grid view, list view" width="92%">
</p>

## 🚀 Quick start

You need: a Telegram account, a free [Render](https://render.com) account, and about 10 minutes.

**1. Get your Telegram API credentials**
Open https://my.telegram.org, choose **API development tools**, and create an app. Copy the `api_id` and `api_hash`.

**2. Generate a session string** (once, on your computer or in Termux)

```bash
pip install telethon
python gen_session.py
```

It asks for `API_ID`, `API_HASH`, your phone number, the login code and your two-step password if you have one, then prints your `SESSION_STRING`.

> ⚠️ **The session string gives full access to your Telegram account.** Treat it like a password. Never publish it and never commit it to Git.

**3. Deploy the server on Render**
Fork this repo, then in Render choose **New > Blueprint** and pick your fork (it reads `render.yaml`). Or create a **Web Service** by hand:

- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`

| Variable | Value |
|---|---|
| `API_ID` | From my.telegram.org |
| `API_HASH` | From my.telegram.org |
| `SESSION_STRING` | From `gen_session.py` |
| `APP_PASSWORD` | A long, strong password of your choice (8+ characters) |
| `STORAGE_CHAT` | `me` (Saved Messages) or a channel ID such as `-1001234567890` |
| `ALLOWED_ORIGINS` | *Optional.* Comma-separated list of sites allowed to call your server |

**4. Open the interface**
Use the [live demo](https://vaulta-c1k.pages.dev), or your own Render address (the server also serves the interface). Enter your server URL and your password. That's it. ✅

> 💤 On Render's free plan the server sleeps after about 15 minutes. The first request can take a minute, and the login screen tells you it is waking up.

<details>
<summary><b>💻 Run locally</b></summary>

```bash
cp .env.example .env          # then fill in the values
pip install -r requirements.txt
set -a; . ./.env; set +a
uvicorn main:app --port 8000
```

Open http://localhost:8000
</details>

<details>
<summary><b>🌐 Host the interface yourself</b></summary>

`index.html` is a single static file. Upload it alone to Cloudflare Pages/Workers or GitHub Pages, then type your server URL on the login screen. Set `ALLOWED_ORIGINS` on your server to that site's address to lock things down.
</details>

## 🛡️ Security

- Use a long, unique `APP_PASSWORD`. Anyone who has it can open all your files.
- Never commit `.env` or your `SESSION_STRING` (`.gitignore` already excludes `.env`).
- Login is rate limited (8 failures per 10 minutes per IP).
- File previews use **short-lived media tokens** (2 hours). Your session token never appears in a URL.
- HTML, SVG and XML files are always sent as downloads, never rendered from your server.
- API docs (`/docs`, `/redoc`, `/openapi.json`) are disabled.
- Use `ALLOWED_ORIGINS` to accept requests only from your own interface.
- Use HTTPS. The interface warns you before sending a password over plain `http`.
- Do not run two servers with the same `SESSION_STRING` at the same time.

Found a vulnerability? Please read [SECURITY.md](SECURITY.md).

## 🧩 Project files

| File | Purpose |
|---|---|
| `main.py` | FastAPI backend that talks to Telegram through MTProto (Telethon) |
| `index.html` | The whole interface in one file (HTML, CSS, JavaScript, 3 languages) |
| `gen_session.py` | One-time helper that generates your `SESSION_STRING` |
| `render.yaml` | Render Blueprint for one-click deployment |
| `requirements.txt` | Python dependencies |
| `.env.example` | Template for local environment variables |
| `assets/` | Images used in this README |

## ⚙️ Customize

Two constants at the top of the script in `index.html`:

- `QUOTA`: the capacity shown in the storage card (default 1 TB). Telegram has no real limit, so this is display only.
- `DEFAULT_API`: a server URL to prefill on the login screen (empty by default).

Colors are CSS variables at the top of the stylesheet (`--ac` is the main accent). To add a language, copy one block of the `T` object in the script and translate it.

## ⚠️ Known limitations

- Large files pass through the server's temporary disk before reaching Telegram. Free plans may not have room for files near 2 GB.
- Do not edit the JSON captions by hand in Telegram. They store each file's name and folder.
- Heavy usage (terabytes) may get a Telegram account limited. **Keep a second copy of anything important.**
- This project is for personal use and is not affiliated with or endorsed by Telegram. Please review Telegram's Terms of Service.

## 🗺️ Roadmap

- [ ] Chunked uploads for files larger than 2 GB
- [ ] Temporary share links
- [ ] Trash and restore
- [ ] Dark theme
- [ ] More languages

## 🤝 Contributing

Contributions are welcome. Fork the repo, make your change, and open a pull request. See [CONTRIBUTING.md](CONTRIBUTING.md) for the short guide.

## 📄 License

[MIT](LICENSE) © 2026 Ricardo

<p align="center"><sub>Built with ☁️ by <a href="https://github.com/r-c-a-16">Ricardo</a> · Star ⭐ the repo if Vaulta is useful to you</sub></p>
