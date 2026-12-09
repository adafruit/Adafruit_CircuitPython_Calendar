# SPDX-FileCopyrightText: 2026 foamyguy for Adafruit Industries
#
# SPDX-License-Identifier: MIT
"""Run examples/calendar_htmlserver.py on CPython and check the pages it serves.

    ~/agent_venv/bin/python tools/check_htmlserver_example.py [path/to/Adafruit_CircuitPython_HTTPServer]

``wifi`` and ``adafruit_connection_manager`` are stubbed (the pool is CPython's ``socket``
module, as in adafruit_httpserver's own httpserver_cpython.py example), the server runs on
127.0.0.1 in a thread, and each page is compared with CPython's ``calendar.HTMLCalendar``.
adafruit_httpserver comes from a local clone (default: ../Adafruit_CircuitPython_HTTPServer),
so nothing needs installing. Exits non-zero on any failure.
"""

import calendar
import os
import runpy
import socket
import sys
import threading
import time
import types
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
HTTPSERVER = (
    sys.argv[1]
    if len(sys.argv) > 1
    else os.path.join(REPO, "..", "Adafruit_CircuitPython_HTTPServer")
)
sys.path[:0] = [REPO, os.path.abspath(HTTPSERVER)]

with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    PORT = s.getsockname()[1]

wifi = types.ModuleType("wifi")
wifi.radio = types.SimpleNamespace(ipv4_address="127.0.0.1")
sys.modules["wifi"] = wifi
acm = types.ModuleType("adafruit_connection_manager")
acm.get_radio_socketpool = lambda radio: socket
sys.modules["adafruit_connection_manager"] = acm

import adafruit_httpserver  # noqa: E402

_serve_forever = adafruit_httpserver.Server.serve_forever


def serve_in_thread(self, host, port=80):
    threading.Thread(target=_serve_forever, args=(self, host, PORT), daemon=True).start()


adafruit_httpserver.Server.serve_forever = serve_in_thread
runpy.run_path(os.path.join(REPO, "examples", "calendar_htmlserver.py"), run_name="__main__")
time.sleep(0.5)

FAILS = []


def get(path):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}{path}", timeout=10) as r:
            return r.status, r.headers.get("Content-Type"), r.read().decode()
    except urllib.error.HTTPError as ex:
        return ex.code, ex.headers.get("Content-Type"), ex.read().decode()


def expect(name, ok):
    print("ok  " if ok else "FAIL", name)
    if not ok:
        FAILS.append(name)


ref = calendar.HTMLCalendar(calendar.SUNDAY)
now = time.localtime()

status, ctype, body = get("/2027/3")
expect("/2027/3 status 200, text/html", status == 200 and ctype.startswith("text/html"))
expect("/2027/3 holds CPython's March 2027 table", ref.formatmonth(2027, 3) in body)
expect("/2027/3 links", all(f"href='{p}'" in body for p in ("/2027/2", "/2027", "/2027/4")))

status, ctype, body = get("/2027/1")
expect("/2027/1 links back to /2026/12", "href='/2026/12'" in body)

status, ctype, body = get("/2027")
expect("/2027 status 200", status == 200)
expect("/2027 holds CPython's formatyear(2027, 4)", ref.formatyear(2027, 4) in body)

status, ctype, body = get("/")
today_cell = f'today">{now.tm_mday}</td>'
expect("/ status 200", status == 200)
expect("/ marks today once", body.count(today_cell) == 1)
expect(
    "/ is this month apart from the mark",
    body.replace(f' today">{now.tm_mday}<', f'">{now.tm_mday}<').count(
        ref.formatmonth(now.tm_year, now.tm_mon)
    )
    == 1,
)

status, ctype, body = get(f"/{now.tm_year}")
expect("/<this year> marks today once", body.count(today_cell) == 1)

for path in ("/2027/13", "/2027/0", "/2027/x", "/abc", "/favicon.ico"):
    status, ctype, body = get(path)
    expect(f"{path} -> 404", status == 404)

print("RESULT", "FAIL %d" % len(FAILS) if FAILS else "all ok")
sys.exit(1 if FAILS else 0)
