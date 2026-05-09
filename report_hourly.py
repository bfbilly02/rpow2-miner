#!/usr/bin/env python3
"""
Hourly RPOW2 report — reads session cookies, fetches live balance from API.
Delivers to Telegram (Billy) via send_message.
"""
import json, sys, urllib.request, urllib.error, ssl, time
from pathlib import Path

SESSION_DIR = Path.home() / ".rpow-bot/sessions"
TELEGRAM_CHAT_ID = "Billy"   # resolved by Hermes send_message

API_BASE = "https://api.rpow2.com"

def make_ssl_ctx():
    ctx = ssl.create_default_context()
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    return ctx

def api_call(method, path, cookies=None, json_data=None):
    url = f"{API_BASE}{path}"
    headers = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120"}
    if cookies:
        headers["Cookie"] = "; ".join(f"{k}={v}" for k, v in cookies.items())
    if json_data:
        headers["Content-Type"] = "application/json"

    data = json.dumps(json_data).encode() if json_data else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    ctx = make_ssl_ctx()
    try:
        with urllib.request.urlopen(req, timeout=30, context=ctx) as resp:
            body = resp.read().decode()
            return json.loads(body) if body else {}
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        try:
            err = json.loads(body)
            raise RuntimeError(f"HTTP {e.code}: {err.get('message', err.get('error', body[:100]))}")
        except:
            raise RuntimeError(f"HTTP {e.code}: {body[:100]}")
    except Exception as e:
        raise RuntimeError(f"Connection error: {e}")

def load_sessions():
    sessions = {}
    for p in SESSION_DIR.glob("*.json"):
        data = json.loads(p.read_text())
        email = data.get("email", p.stem.replace("_at_", "@"))
        sessions[email] = data
    return sessions

def main():
    sessions = load_sessions()
    if not sessions:
        print("No sessions found.")
        return

    lines = []
    total_balance = 0

    for email, data in sessions.items():
        cookies = data.get("cookies", {})
        try:
            me = api_call("GET", "/me", cookies=cookies)
            bal = me.get("balance", 0)
            total_balance += bal
            lines.append(f"  💰 {email}")
            lines.append(f"     Balance: {bal} RPOW")
            # mined count is in-memory on the running bot, not persisted;
            # show last known from session file if tracked, else unknown
            last_mined = data.get("last_mined", "?")
            lines.append(f"     Total mined (approx): {last_mined}")
        except Exception as e:
            lines.append(f"  ⚠️  {email}")
            lines.append(f"     Error: {e}")

    msg = (
        f"📊 *RPOW2 Hourly Report*\n"
        f"⏰ {time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}\n\n"
        + "\n".join(lines) +
        f"\n\n💎 Total Balance: {total_balance} RPOW"
    )

    # Print for cron log
    print(msg)

    # Send to Telegram
    try:
        from hermes_tools import send_message as hm_send
        result = hm_send(action="send", message=msg, target="origin")
        print(f"[SENT] {result}")
    except Exception as e:
        print(f"[TELEGRAM ERROR] {e}")

if __name__ == "__main__":
    main()