# Security Policy

Vaulta stores nothing itself: every user runs their own server. Even so, security matters because a server holds access to a Telegram account.

## Reporting a vulnerability

Please **do not open a public issue** for security problems.
Use GitHub's private reporting: **Security > Report a vulnerability** on this repository. Include the steps to reproduce and the impact. You will get a reply as soon as possible.

## Please never share

- your `SESSION_STRING`
- your `APP_PASSWORD`
- your `API_HASH`

If any of them leaked, change `APP_PASSWORD`, terminate the session in Telegram (**Settings > Devices**), and generate a new `SESSION_STRING`.
