#!/usr/bin/env python3
"""
RPOW2 Single-Wallet Miner v4 — Interactive Menu
- ASCII art menu on startup
- Numbered options: Mine, Balance, Cookie, Settings, Exit
"""
import json, time, sys, os, subprocess, threading, ssl, urllib.request, urllib.error
from pathlib import Path
from datetime import datetime

from rich.console import Console
from rich.table import Table
from rich.text import Text
from rich import box

console = Console()

SESSION_FILE    = Path.home() / ".rpow-bot/sessions/trialiando0_at_gmail.com.json"
API_BASE        = "https://api.rpow2.com"
MINER_JS        = Path(__file__).parent / "miner.js"
NEEDS_COOKIE    = Path("/tmp/rpow-needs-cookie.json")
COOKIE_PROVIDED = Path("/tmp/rpow-cookie-provided.json")

# ── ASCII Art ────────────────────────────────────────────────
# ── Header ────────────────────────────────────────────────
HEADER = """
[bold #4a9eff]╔═══════════════════════════════════════════════════════════╗[/bold #4a9eff]
[bold #4a9eff]║[/bold #4a9eff]   [bold white]EMPEROR JOURNAL[/bold white]  [dim]# RPOW2 Mining Bot v4[/dim]              [bold #4a9eff]║[/bold #4a9eff]
[bold #4a9eff]║[/bold #4a9eff]   [dim]trialiando0@gmail.com[/dim]                                [bold #4a9eff]║[/bold #4a9eff]
[bold #4a9eff]╚═══════════════════════════════════════════════════════════╝[/bold #4a9eff]
"""

MENU_OPTIONS = """
[dim]---------------------------------------------------------------[/dim]
[bold white]What would you like to do?[/bold white]

[green]  1.[/green]  [white]Start Mining[/white]         [yellow]  2.[/yellow]  [white]Check Balance[/white]
[cyan]  3.[/cyan]  [white]Update Cookie[/white]      [magenta]  4.[/magenta]  [white]Settings[/white]
[red]  5.[/red]  [white]Exit[/white]

[dim]---------------------------------------------------------------[/dim]
"""
# ── SSL ──────────────────────────────────────────────────────
def make_ssl_ctx():
    ctx = ssl.create_default_context()
    ctx.verify_mode = ssl.CERT_REQUIRED
    ctx.check_hostname = True
    import certifi
    ctx.load_verify_locations(certifi.where())
    return ctx

# ── API ──────────────────────────────────────────────────────
def api_call(method, path, cookies=None, json_data=None, timeout=30):
    url = f"{API_BASE}{path}"
    cookies = cookies or {}
    cookie_str = "; ".join(f"{k}={v}" for k, v in cookies.items())

    cmd = ["curl", "-s", "--max-time", str(timeout), "-X", method,
           "-H", "User-Agent: Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120",
           "-H", f"Cookie: {cookie_str}"]
    if json_data is not None:
        cmd += ["-H", "Content-Type: application/json", "-d", json.dumps(json_data)]
    cmd.append(url)
    output = subprocess.run(cmd, capture_output=True, text=True)
    if output.returncode != 0:
        err = output.stderr.strip()
        if not err:
            err = f"curl exit code {output.returncode}"
        raise RuntimeError("Connection", err)
    if not output.stdout.strip():
        return {}
    try:
        return json.loads(output.stdout)
    except json.JSONDecodeError as e:
        raise RuntimeError("Parse", f"Invalid JSON from {path}: {output.stdout[:100]}")

def save_session(data):
    SESSION_FILE.write_text(json.dumps(data, indent=2))

def load_session():
    return json.loads(SESSION_FILE.read_text())

def write_cookie_flag(cookie=None):
    NEEDS_COOKIE.write_text(json.dumps({
        "pending": True,
        "cookie": cookie,
        "at": time.time(),
        "msg": (
            "🔑 *RPOW2 Cookie Expired!*\n\n"
            "Session RPOW2 kamu udah expired. Need new cookie buat lanjut mining.\n\n"
            "Steps:\n"
            "1. Open [https://rpow2.com](https://rpow2.com) in Chrome (logged in)\n"
            "2. F12 → Application → Cookies → rpow2.com\n"
            "3. Find *rpow_session* → copy Value column\n"
            "4. Paste cookie value di chat ini\n\n"
            "_Bot auto-resume setelah cookie diupdate._"
        )
    }, indent=2))

def clear_cookie_flag():
    if NEEDS_COOKIE.exists():
        NEEDS_COOKIE.unlink()

def check_incoming_cookie():
    if COOKIE_PROVIDED.exists():
        try:
            data = json.loads(COOKIE_PROVIDED.read_text())
            COOKIE_PROVIDED.unlink()
            return data.get("cookie")
        except:
            COOKIE_PROVIDED.unlink()
    return None

def get_balance(session):
    return api_call("GET", "/me", cookies=session.get("cookies", {}))

def fetch_challenge(session):
    return api_call("POST", "/challenge", cookies=session.get("cookies", {}))

def submit(session, ch_id, nonce):
    return api_call("POST", "/mint", cookies=session.get("cookies", {}), json_data={
        "challenge_id": ch_id,
        "solution_nonce": nonce
    })

def mine_once(prefix_b64: str, bits: int, on_progress=None):
    proc = subprocess.Popen(
        ["node", str(MINER_JS), prefix_b64, str(bits)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1
    )
    mining_started = time.time()

    for line in proc.stderr:
        if line.startswith("PROGRESS:") and on_progress:
            parts = dict(p.split("=", 1) for p in line.rstrip()[9:].split("&"))
            on_progress(
                int(float(parts.get("hashes", 0))),
                float(parts.get("rate", 0)),
                time.time() - mining_started
            )
    proc.wait()
    stdout = proc.stdout.read().strip()
    if not stdout:
        return None
    result = json.loads(stdout)
    result["elapsed_ms"] = int((time.time() - mining_started) * 1000)
    return result

# ── Dashboard ────────────────────────────────────────────────
class Dashboard:
    def __init__(self):
        self.start_time = time.time()
        self.mined = 0
        self.rate_mhs = 0.0
        self.last_tok = "—"
        self.balance = 0
        self.bits = 0
        self.challenge = "—"
        self.status = "idle"
        self.miner_status = "—"
        self.hash_count = 0
        self.solved_in = 0
        self._reporter_stop = False

    def update(self, **kw):
        for k, v in kw.items():
            setattr(self, k, v)

    def render_text(self) -> str:
        elapsed = time.time() - self.start_time
        h, m, s = int(elapsed//3600), int((elapsed%3600)//60), int(elapsed%60)
        rate_avg = (self.mined / elapsed * 3600) if elapsed > 60 else 0

        lines = []
        lines.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        lines.append(f"⛏ *RPOW2 Status*  `{time.strftime('%H:%M:%S')}`")
        lines.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        lines.append(f"  ⛏ mined  : `#{self.mined}`")
        lines.append(f"  💰 balance: `{self.balance} RPOW`")
        lines.append(f"  ⚡ rate   : `{self.rate_mhs:.2f} MH/s`")
        lines.append(f"  📊 avg/hr : `{rate_avg:.2f}`")
        lines.append(f"  🎯 diff   : `{self.bits or '?'} bits`")
        tok = self.last_tok[:16] + "..." if self.last_tok and self.last_tok != "—" else "—"
        lines.append(f"  🔖 last   : `{tok}`")
        lines.append(f"  ⏱ uptime : `{h}h {m}m {s}s`")
        lines.append(f"  🔄 status : {self.status}")
        lines.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        return "\n".join(lines)

def reporter(dash: Dashboard):
    """Print status every 30s."""
    while not dash._reporter_stop:
        time.sleep(30)
        print(dash.render_text(), flush=True)

def live_dashboard(dash, stop):
    # Replaced by reporter() below — kept for compatibility
    pass

# ── Menu ─────────────────────────────────────────────────────
def show_menu():
    console.print(HEADER)
    console.print(MENU_OPTIONS)
    console.print()

    while True:
        try:
            choice = console.input("[bold #4a9eff]▶ Enter choice (1-5):[/bold #4a9eff]  ").strip()
            if choice in ("1","2","3","4","5"):
                return choice
            console.print("[red]Invalid choice. Try 1-5.[/red]")
        except (KeyboardInterrupt, EOFError):
            console.print("\n[yellow]Exiting...[/yellow]")
            sys.exit(0)

# ── Actions ──────────────────────────────────────────────────
def action_mining():
    """Full mining loop with dashboard."""
    dash = Dashboard()

    if not SESSION_FILE.exists():
        console.print("[bold red]❌ No session file found.[/bold red]")
        console.print("[yellow]→ Use option 3 to set cookie first.[/yellow]")
        return

    session = load_session()
    cookies = session.get("cookies", {})

    # Auth with retry
    auth_success = False
    retry_delay = 10
    max_retry_delay = 120
    while not auth_success:
        try:
            me = api_call("GET", "/me", cookies=cookies, timeout=30)
            # Handle both 'balance' (legacy) and 'balance_base_units' (current API)
            balance = me.get("balance") if me.get("balance") is not None else me.get("balance_base_units")
            if me is None or balance is None:
                console.print(f"[red]❌ Session invalid/expired[/red]")
                console.print("[yellow]→ Use option 3 to update cookie.[/yellow]")
                return
            # API returns base_units as string — convert to int for comparison
            if isinstance(balance, str):
                balance = int(balance)
            # Convert base units to RPOW if needed (divide by 1e9)
            if balance > 1e10:
                balance = balance / 1e9
            dash.balance = balance
            console.print(f"[green]✅ Session valid[/green]  |  Balance: [yellow]{dash.balance} RPOW[/yellow]")
            auth_success = True
        except RuntimeError as e:
            code, msg = e.args
            console.print(f"[yellow]⚠ Server unreachable ({msg}) — retrying in {retry_delay}s...[/yellow]")
            console.input("[dim]Press Enter to retry now, or Ctrl+C to return to menu...[/dim]")
            retry_delay = min(retry_delay * 1.5, max_retry_delay)

    console.print()

    threading.Thread(target=reporter, args=(dash,), daemon=True).start()
    console.print("[bold green]🚀 Mining started! Press Ctrl+C to stop and return to menu.[/bold green]\n")

    try:
        while True:
            c = check_incoming_cookie()
            if c:
                if c.startswith("{"):
                    try:
                        parsed = json.loads(c)
                        cookies = parsed if isinstance(parsed, dict) else {"session": c}
                    except:
                        cookies = {"session": c}
                else:
                    cookies = {"rpow_session": c}
                session = {"email": "trialiando0@gmail.com", "cookies": cookies,
                           "authenticated_at": time.time(), "mode": "cookie"}
                save_session(session)
                clear_cookie_flag()
                console.print("[green]🔑 Cookie updated, resuming...[/green]\n")

            try:
                dash.status = "[cyan]📡 Fetching challenge...[/cyan]"
                ch = fetch_challenge(session)
                bits   = ch["difficulty_bits"]
                prefix = ch["nonce_prefix"]
                ch_id  = ch["challenge_id"]
                dash.bits = bits
                dash.challenge = prefix
                dash.status = f"[cyan]⛏ Mining @ {bits} bits[/cyan]"
                dash.miner_status = "—"

                console.print(f"[dim]▶ {bits} bits | {prefix[:24]}...[/dim]")

                def on_progress(hashes, rate, elapsed):
                    dash.hash_count = hashes
                    dash.rate_mhs = rate
                    dash.miner_status = f"[cyan]{hashes:,}[/cyan] | [green]{rate:.2f}[/green] MH/s | [yellow]{int(elapsed)}s[/yellow]"

                result = mine_once(prefix, bits, on_progress=on_progress)
                if not result:
                    dash.miner_status = "[red]Empty — retry[/red]"
                    time.sleep(2)
                    continue

                nonce = result["nonce"]
                rate  = float(result.get("rate_mhs", 0))
                elapsed_s = result["elapsed_ms"] / 1000
                dash.rate_mhs = rate
                dash.solved_in = elapsed_s

                console.print(f"\n[bold green]🎯 FOUND![/bold green]  {nonce[:16]}... | {rate:.2f} MH/s | {elapsed_s:.1f}s")
                dash.status = "[yellow]📤 Submitting...[/yellow]"

                submit_result = submit(session, ch_id, nonce)
                tok = submit_result.get("token", {})
                tok_id = tok.get("id", "")
                dash.last_tok = tok_id
                dash.mined += 1

                try:
                    me = get_balance(session)
                    dash.balance = me.get("balance", dash.balance)
                except:
                    pass

                console.print(f"[bold green]✅ Minted #{dash.mined}[/bold green]  |  [dim]{tok_id[:24]}...[/dim]  |  [yellow]{dash.balance} RPOW[/yellow]\n")
                dash.status = "[green]⛏ Mining...[/green]"
                time.sleep(1)

            except RuntimeError as e:
                code, msg = e.args
                err_str = f"{code} {msg}".lower()
                if any(x in err_str for x in ["solution", "challenge", "nonce", "expired", "reused", "invalid", "401", "403", "404"]):
                    console.print(f"[yellow]⚠ Challenge expired — refreshing session...[/yellow]")
                    try:
                        me = api_call("GET", "/me", cookies=session.get("cookies", {}))
                        if me.get("balance") is None:
                            raise RuntimeError("invalid")
                    except:
                        console.print("[yellow]Cookie expired! → Use option 3 to update.[/yellow]")
                        dash.status = "⛔ Need cookie"
                        return
                    continue
                console.print(f"[red]❌ Error:[/red] {code} {msg}")
                time.sleep(5)
            except Exception as e:
                console.print(f"[red]❌ {e}[/red]")
                time.sleep(5)

    except KeyboardInterrupt:
        dash._reporter_stop = True
        console.print("\n[yellow]⏹ Mining stopped. Returning to menu...[/yellow]")
        time.sleep(1)

def action_balance():
    """Quick balance check."""
    if not SESSION_FILE.exists():
        console.print("[bold red]❌ No session file.[/bold red]")
        console.print("[yellow]→ Set cookie first (option 3).[/yellow]")
        console.input("\n[dim]Press Enter to continue...[/dim]")
        return

    session = load_session()
    cookies = session.get("cookies", {})
    console.print("[cyan]Checking balance...[/cyan]")
    try:
        me = api_call("GET", "/me", cookies=cookies, timeout=15)
        balance = me.get("balance", "N/A")
        email = session.get("email", "?")
        console.print(f"\n[bold green]✅ Balance:[/bold green] [yellow]{balance} RPOW[/yellow]")
        console.print(f"[dim]Account: {email}[/dim]")
    except RuntimeError as e:
        code, msg = e.args
        console.print(f"[red]❌ Connection error:[/red] {msg}")
        console.print("[yellow]Server might be down. Try again later.[/yellow]")
    console.input("\n[dim]Press Enter to continue...[/dim]")

def action_update_cookie():
    """Update session cookie interactively."""
    console.print("\n[bold cyan]🔑 Update Cookie[/bold cyan]")
    console.print("[dim]Paste your rpow_session cookie value below.[/dim]")
    console.print("[dim]Get it from: rpow2.com → DevTools → Application → Cookies → rpow2.com → rpow_session[/dim]")
    console.print()

    try:
        cookie_val = console.input("[bold #4a9eff]▶ Cookie value:[/bold #4a9eff]  ").strip()
    except (KeyboardInterrupt, EOFError):
        console.print("\n[yellow]Cancelled.[/yellow]")
        return

    if not cookie_val:
        console.print("[red]Empty cookie. Cancelled.[/red]")
        time.sleep(1)
        return

    # Try to validate it
    test_cookies = {"rpow_session": cookie_val}
    try:
        me = api_call("GET", "/me", cookies=test_cookies, timeout=15)
        # Accept if we get a valid user response
        if me is None:
            raise RuntimeError("empty response")
        # Handle both 'balance' (legacy) and 'balance_base_units' (current API)
        has_balance = me.get("balance") is not None or me.get("balance_base_units") is not None
        if me.get("error") == "UNAUTHORIZED" or not has_balance:
            # Cookie format valid but session expired — still save it
            console.print("[yellow]⚠ Cookie saved (session expired, will refresh on next mining).[/yellow]")
            session = {
                "email": "trialiando0@gmail.com",
                "cookies": test_cookies,
                "authenticated_at": time.time(),
                "mode": "cookie"
            }
            save_session(session)
            console.input("\n[dim]Press Enter to continue...[/dim]")
            return
        balance = me.get("balance") or me.get("balance_base_units", 0)
        # API may return base_units as string — convert to int for comparison
        if isinstance(balance, str):
            balance = int(balance)
        # Convert base units to RPOW if needed (divide by 1e9)
        if balance > 1e10:  # likely in base_units
            balance = balance / 1e9
        session = {
            "email": "trialiando0@gmail.com",
            "cookies": test_cookies,
            "authenticated_at": time.time(),
            "mode": "cookie"
        }
        save_session(session)
        clear_cookie_flag()
        console.print(f"\n[bold green]✅ Cookie saved & validated![/bold green]  Balance: [yellow]{balance} RPOW[/yellow]")
    except Exception as e:
        console.print(f"[red]❌ Cookie invalid or server error:[/red] {e}")
        console.print("[yellow]Make sure you pasted the correct value.[/yellow]")

    console.input("\n[dim]Press Enter to continue...[/dim]")

def action_settings():
    """Settings submenu."""
    while True:
        console.print("[bold #4a9eff]⚙ Emperor Journal Settings[/bold #4a9eff]")
        console.print("[white]1.[/white]  Show session info")
        console.print("[white]2.[/white]  Clear session & cookie flag")
        console.print("[white]3.[/white]  Return to main menu")
        console.print()
        try:
            choice = console.input("[bold #4a9eff]▶ Choice (1-3):[/bold #4a9eff]  ").strip()
        except (KeyboardInterrupt, EOFError):
            console.print("\n[yellow]Returning to main menu...[/yellow]")
            break

        if choice == "1":
            if SESSION_FILE.exists():
                s = load_session()
                console.print(f"\n[dim]Email:[/dim]   {s.get('email','?')}")
                console.print(f"[dim]Mode:[/dim]    {s.get('mode','?')}")
                cookies = s.get("cookies", {})
                console.print(f"[dim]Cookies:[/dim] {len(cookies)} key(s) — {list(cookies.keys())}")
                console.print(f"[dim]Auth at:[/dim] {datetime.fromtimestamp(s.get('authenticated_at',0))}")
            else:
                console.print("[yellow]No session file.[/yellow]")
        elif choice == "2":
            if SESSION_FILE.exists():
                SESSION_FILE.unlink()
                console.print("[green]Session cleared.[/green]")
            clear_cookie_flag()
            console.print("[green]Cookie flag cleared.[/green]")
        elif choice == "3":
            break
        else:
            console.print("[red]Invalid.[/red]")

# ── Main ─────────────────────────────────────────────────────
def main():
    console.print()

    while True:
        choice = show_menu()

        if choice == "1":
            action_mining()
        elif choice == "2":
            action_balance()
        elif choice == "3":
            action_update_cookie()
        elif choice == "4":
            action_settings()
        elif choice == "5":
            console.print("\n[bold green]👋 Bye![/bold green]\n")
            sys.exit(0)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]⏹ Interrupted. Press 5 to exit.[/yellow]")
        main()
