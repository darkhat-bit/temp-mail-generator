# Temp Mail Generator

Instant, disposable temporary email inbox with one-click OTP extraction, sandboxed HTML reader, countdown timer, and warm Light/Dark mode.

## Features
- **Instant Address Generation:** Auto-generates a working temporary email address with automatic fallback.
- **One-Click OTP Extraction:** Detects verification codes in incoming emails for instant one-click copy.
- **Sandboxed Email Reader:** Renders incoming HTML/text emails safely inside an `iframe` sandbox.
- **Timer & Controls:** 10-minute lifetime countdown with Extend, Refresh, New Address, and Delete controls.
- **Responsive Design:** Works on both desktop and mobile browsers with Light and Dark themes.

## Deploy on Vercel
This repository is ready for zero-config deployment on Vercel:
- `index.html` serves the web app at `/`.
- `api/health.js`, `api/mailtm/[...path].js`, and `api/tempmail/[...path].js` provide serverless API proxies so email creation and inbox polling work without browser CORS issues.

## Run Locally
```bash
python server.py 8765
```
Then open `http://127.0.0.1:8765/` in your browser.
