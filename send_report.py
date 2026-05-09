import asyncio
from hermes_tools import send_message

report = """📊 *RPOW2 Hourly Report*
⏰ 2026-05-08 17:02:09 UTC

  ⚠️  aminbaik42@gmail.com
     Error: Connection error: <urlopen error [Errno 104] Connection reset by peer>
  ⚠️  puspitadila.gy@gmail.com
     Error: Connection error: The read operation timed out
  ⚠️  trialiando0@gmail.com
     Error: HTTP 500: <html>
<head><title>500 Internal Server Error</title></head>
<body>
<center><h1>500 Internal Serv

💎 Total Balance: 0 RPOW"""

async def main():
    await send_message(report)

asyncio.run(main())