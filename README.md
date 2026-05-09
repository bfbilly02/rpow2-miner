# RPOW2 Single-Wallet Miner

Auto-mining bot for [RPOW2](https://rich.live) using headless browser (Puppeteer).

## Setup

```bash
# Install deps
npm install

# Install Python deps
pip install requests curl fake-useragent
```

## Usage

1. Get your RPOW2 session cookie from browser (F12 → Application → Cookies → rich.live → `session` or `authorization_token`).
2. Paste cookie when prompted, session saved to `~/.rpow-bot/sessions/`.
3. Run:

```bash
node miner.js
# OR single-wallet version:
python rpow_bot_single.py
```

## Project Structure

- `miner.js` — Node.js mining entry point
- `worker.js` — Browser-side mining worker
- `workers/` — Worker pool for parallel mining
- `hash.wasm` — WASM mining binary
- `rpow_bot_single.py` — Python single-wallet miner (print-based dashboard, no TTY required)

## Security

⚠️ **Never commit session files.** All session data stays local in `~/.rpow-bot/sessions/`.

---

*bot by billy (ethjup)*
