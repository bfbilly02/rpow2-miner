# RPOW2 Single-Wallet Miner

Auto-mining bot for [RPOW2](https://rpow2.com) using headless browser (Puppeteer/Selenium).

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

1. Open [rpow2.com](https://rpow2.com) in Chrome (logged in)
2. Press **F12** → **Application** → **Cookies** → **rpow2.com**
3. Find **`rpow_session`** → copy the Value column
4. Paste when prompted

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
