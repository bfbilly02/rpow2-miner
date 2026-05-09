# RPOW2 Single-Wallet Miner

Auto-mining bot for [RPOW2](https://rich.live) using headless browser (Puppeteer/Selenium).

## Requirements

- Node.js >= 18
- Python 3.8+
- Chrome/Chromium browser (headless)

## Quick Setup

```bash
# 1. Clone
git clone https://github.com/bfbilly02/rpow2-miner.git
cd rpow2-miner

# 2. Install Node deps
npm install

# 3. Install Python deps
pip install -r requirements.txt

# 4. Run - paste your session cookie when prompted
node miner.js
# OR Python single-wallet version:
python rpow_bot_single.py
```

## Getting Your Session Cookie

1. Open [rich.live](https://rich.live) in Chrome/Chromium
2. Login with your wallet
3. Press F12 → Application → Cookies → rich.live
4. Copy the `session` or `authorization_token` value

## Project Structure

| File | Description |
|------|-------------|
| `miner.js` | Node.js mining entry point |
| `worker.js` | Browser-side mining worker |
| `workers/` | Worker pool for parallel mining |
| `hash.wasm` | WASM mining binary |
| `rpow_bot_single.py` | Python single-wallet miner (TTY-free) |

## Security

⚠️ **Never commit session files.** All session data stays local in `~/.rpow-bot/sessions/`.

---

*bot by billy (ethjup)*
