# SPDX-FileCopyrightText: 2026 foamyguy for Adafruit Industries
#
# SPDX-License-Identifier: MIT
"""Write tests/board_golden.json: expected results from CPython's own ``calendar`` module,
checked on a board by tests/board_smoke.py.

    ~/agent_venv/bin/python tools/make_golden.py

The reference is the standard library, not adafruit_calendar, so the board is compared with
CPython directly. Kept small (~60 KB) so it fits on boards with little flash.
"""

import calendar
import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "tests", "board_golden.json")

rng = random.Random(20261208)
years = [1, 2, 4, 100, 400, 1582, 1900, 1999, 2000, 2024, 2026, 2027, 2028, 2100, 9999]
years += [rng.randint(1, 9999) for _ in range(10)]

g = {}
g["names"] = [
    list(calendar.day_name),
    list(calendar.day_abbr),
    list(calendar.month_name),
    list(calendar.month_abbr),
]
g["isleap"] = [[y, calendar.isleap(y)] for y in years + [0, -4, 10000]]
g["leapdays"] = [
    [a, b, calendar.leapdays(a, b)] for a, b in ((1, 2026), (1900, 2100), (2000, 2001), (-10, 10))
]
g["monthrange"] = [
    [y, m] + list(calendar.monthrange(y, m)) for y in years + [0, 10000] for m in range(1, 13)
]
g["weekday"] = []
for _ in range(300):
    y, m = rng.randint(1, 9999), rng.randint(1, 12)
    d = rng.randint(1, calendar.monthrange(y, m)[1])
    g["weekday"].append([y, m, d, calendar.weekday(y, m, d)])
g["timegm"] = []
for t in (
    (1970, 1, 1, 0, 0, 0),
    (2003, 12, 31, 23, 59, 59),
    (2004, 1, 10, 13, 37, 4),
    (2026, 12, 8, 10, 0, 0),
    (2038, 1, 19, 3, 14, 8),
    (1, 1, 1, 0, 0, 0),
    (9999, 12, 31, 23, 59, 59),
):
    g["timegm"].append([list(t), calendar.timegm(t)])

g["formatmonth"] = []
for y, m in ((2026, 12), (2027, 2), (2028, 2), (1, 1), (9999, 12), (2000, 10), (1900, 9)):
    for fwd in (0, 6, 3):
        for w, l in ((0, 0), (2, 1), (3, 2), (4, 1)):
            g["formatmonth"].append(
                [y, m, fwd, w, l, calendar.TextCalendar(fwd).formatmonth(y, m, w, l)]
            )
g["formatyear"] = []
for y, fwd, args in (
    (2026, 0, (2, 1, 6, 3)),
    (2027, 6, (2, 1, 6, 3)),
    (2026, 6, (3, 1, 2, 4)),
    (2028, 0, (2, 1, 3, 2)),
):
    g["formatyear"].append([y, fwd, list(args), calendar.TextCalendar(fwd).formatyear(y, *args)])

g["html_month"] = [
    [y, m, fwd, withyear, calendar.HTMLCalendar(fwd).formatmonth(y, m, withyear)]
    for y, m, fwd, withyear in (
        (2026, 12, 0, True),
        (2026, 12, 6, False),
        (2027, 2, 6, True),
        (2027, 3, 3, True),
        (1, 1, 0, True),
        (9999, 12, 6, False),
    )
]


def checksum(text):
    """Small-int checksum, computed the same way by tests/board_smoke.py."""
    h = 0
    for ch in text:
        h = (h * 31 + ord(ch)) & 0xFFFFFF
    return [len(text), h]


# One whole year as text; the other years and widths as (length, checksum) to keep the file small
html = calendar.HTMLCalendar(6)
g["html_year_full"] = [2027, 6, 3, html.formatyear(2027, 3)]
g["html_year"] = [
    [y, fwd, width, checksum(calendar.HTMLCalendar(fwd).formatyear(y, width))]
    for y, fwd, width in ((2026, 0, 4), (2028, 6, 1), (2027, 6, 0), (1, 0, 12), (9999, 6, 5))
]
# A page is head + formatyear() + tail
g["html_page"] = []
for y, width, css in ((2027, 3, "calendar.css"), (2026, 4, None)):
    page = html.formatyearpage(y, width, css).decode("utf-8")
    head, tail = page.split(html.formatyear(y, width))
    g["html_page"].append([y, width, css, head, tail])

g["iter"] = []
for y, m, fwd in ((2026, 12, 6), (2027, 2, 0), (2026, 3, 2), (1, 1, 6), (9999, 12, 0)):
    c = calendar.Calendar(fwd)
    g["iter"].append(
        {
            "args": [y, m, fwd],
            "weekdays": list(c.iterweekdays()),
            "days": list(c.itermonthdays(y, m)),
            "days2": [list(t) for t in c.itermonthdays2(y, m)],
            "days3": [list(t) for t in c.itermonthdays3(y, m)],
            "days4": [list(t) for t in c.itermonthdays4(y, m)],
            "cal": c.monthdayscalendar(y, m),
        }
    )
g["dates"] = []
for y, m, fwd in ((2026, 12, 6), (2027, 2, 0), (2028, 2, 3), (2000, 1, 6)):
    g["dates"].append(
        [y, m, fwd, [d.toordinal() for d in calendar.Calendar(fwd).itermonthdates(y, m)]]
    )
g["errors"] = {
    "month13": str(calendar.IllegalMonthError(13)),
    "weekday7": str(calendar.IllegalWeekdayError(7)),
}

with open(OUT, "w") as f:
    json.dump(g, f, separators=(",", ":"))
print("wrote %s (%d bytes)" % (os.path.normpath(OUT), os.path.getsize(OUT)))
