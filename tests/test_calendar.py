# SPDX-FileCopyrightText: 2026 Tim Cocks for Adafruit Industries
#
# SPDX-License-Identifier: MIT
"""Differential tests: adafruit_calendar against CPython's calendar module."""

import calendar as cpy
import random

import pytest

import adafruit_calendar as cal

YEARS_DENSE = range(1900, 2101)
_rng = random.Random(20261208)
YEARS_SAMPLED = sorted(
    set(
        [1, 2, 3, 4, 99, 100, 101, 400, 1582, 1583, 9998, 9999]
        + [_rng.randint(1, 9999) for _ in range(150)]
    )
)
FIRSTWEEKDAYS = range(7)


# --- names and constants ----------------------------------------------------------------------


def test_constants():
    for name in ("MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY", "SUNDAY"):
        assert getattr(cal, name) == getattr(cpy, name)
    for name in (
        "JANUARY",
        "FEBRUARY",
        "MARCH",
        "APRIL",
        "MAY",
        "JUNE",
        "JULY",
        "AUGUST",
        "SEPTEMBER",
        "OCTOBER",
        "NOVEMBER",
        "DECEMBER",
    ):
        assert getattr(cal, name) == getattr(cpy, name)
    assert cal.mdays == cpy.mdays
    assert cal.EPOCH == cpy.EPOCH
    assert cal._EPOCH_ORD == cpy._EPOCH_ORD
    assert cal.error is cpy.error


def test_names():
    # CPython's are locale-dependent; the test runs in the C/English locale.
    assert list(cal.day_name) == list(cpy.day_name)
    assert list(cal.day_abbr) == list(cpy.day_abbr)
    assert list(cal.month_name) == list(cpy.month_name)
    assert list(cal.month_abbr) == list(cpy.month_abbr)
    assert len(cal.month_name) == 13 and not cal.month_name[0]


def test_all_names_exist():
    for name in cal.__all__:
        assert hasattr(cal, name), name
        assert hasattr(cpy, name), name


# --- helpers ------------------------------------------------------------------------------------


def test_center_matches_str_center():
    for n in range(0, 14):
        text = "x" * n
        for width in range(0, 40):
            assert cal._center(text, width) == text.center(width), (n, width)


# --- integer functions --------------------------------------------------------------------------


def test_isleap_leapdays():
    for y in range(-800, 10400):
        assert cal.isleap(y) == cpy.isleap(y), y
    for y1 in range(-10, 2500, 37):
        for y2 in range(y1, 2600, 101):
            assert cal.leapdays(y1, y2) == cpy.leapdays(y1, y2), (y1, y2)


def test_weekday_every_day_dense():
    for y in YEARS_DENSE:
        for m in range(1, 13):
            for d in range(1, cpy.monthrange(y, m)[1] + 1):
                assert cal.weekday(y, m, d) == cpy.weekday(y, m, d)


def test_weekday_sampled_and_out_of_range_years():
    for y in YEARS_SAMPLED + [0, -1, -399, -400, 10000, 12345, 2**40]:
        for m in range(1, 13):
            for d in (1, 15, 28):
                assert cal.weekday(y, m, d) == cpy.weekday(y, m, d), (y, m, d)


@pytest.mark.parametrize(
    "args", [(2027, 2, 29), (2026, 13, 1), (2026, 0, 1), (2026, 4, 31), (2026, 1, 0)]
)
def test_weekday_invalid(args):
    with pytest.raises(ValueError):
        cpy.weekday(*args)
    with pytest.raises(ValueError):
        cal.weekday(*args)


@pytest.mark.parametrize(
    "call",
    [
        lambda m: m.weekday(2026, 1, 1.5),
        lambda m: m.weekday(2026.0, 1, 1),
        lambda m: m.weekday(12345.0, 1, 1),
        lambda m: m.monthrange(2026.0, 2),
        lambda m: m.monthrange(2026, 2.0),
        lambda m: m.timegm((2026.0, 1, 1, 0, 0, 0)),
        lambda m: m.timegm((2026, 1.0, 1, 0, 0, 0)),
        lambda m: m.HTMLCalendar().formatyear(2026, 2.0),
        lambda m: m.HTMLCalendar().formatyearpage("2026"),
    ],
)
def test_non_int_raises_type_error(call):
    with pytest.raises(TypeError):
        call(cpy)
    with pytest.raises(TypeError):
        call(cal)


def test_non_int_accepted_where_cpython_accepts():
    # CPython's % formatting truncates float days; timegm only checks year and month.
    assert cal.TextCalendar().formatday(1.5, 0, 3) == cpy.TextCalendar().formatday(1.5, 0, 3)
    assert cal.HTMLCalendar().formatday(1.5, 0) == cpy.HTMLCalendar().formatday(1.5, 0)
    t = (2026, 1, 1.5, 0, 0, 0)
    assert cal.timegm(t) == cpy.timegm(t)
    assert cal.weekday(True, True, True) == cpy.weekday(True, True, True)


def test_monthrange():
    for y in list(YEARS_DENSE) + YEARS_SAMPLED + [0, -5, 10000]:
        for m in range(1, 13):
            assert cal.monthrange(y, m) == cpy.monthrange(y, m), (y, m)


@pytest.mark.parametrize("month", [0, 13, -1, 100])
def test_illegal_month(month):
    with pytest.raises(cal.IllegalMonthError) as ours:
        cal.monthrange(2026, month)
    with pytest.raises(cpy.IllegalMonthError) as theirs:
        cpy.monthrange(2026, month)
    assert str(ours.value) == str(theirs.value)
    assert ours.value.month == month
    assert isinstance(ours.value, ValueError)
    with pytest.raises(cal.IllegalMonthError):
        cal.month(2026, month)
    with pytest.raises(cal.IllegalMonthError):
        list(cal.Calendar().itermonthdays(2026, month))


@pytest.mark.parametrize("wd", [-1, 7, 70])
def test_illegal_weekday(wd):
    with pytest.raises(cal.IllegalWeekdayError) as ours:
        cal.setfirstweekday(wd)
    with pytest.raises(cpy.IllegalWeekdayError) as theirs:
        cpy.setfirstweekday(wd)
    assert str(ours.value) == str(theirs.value)
    assert ours.value.weekday == wd
    assert cal.firstweekday() == 0


def test_timegm():
    rng = random.Random(7)
    cases = [
        (1970, 1, 1, 0, 0, 0),
        (2004, 1, 10, 13, 37, 4),
        (2038, 1, 19, 3, 14, 8),
        (1, 1, 1, 0, 0, 0),
        (9999, 12, 31, 23, 59, 59),
        (2026, 12, 8, 1, 2, 3, 0, 0, 0),
        (2026, 3, 40, 25, 61, 61),
        (2026, 3, 1, 0, 0, 1.5),
    ]
    for _ in range(2000):
        cases.append(
            (
                rng.randint(1, 9999),
                rng.randint(1, 12),
                rng.randint(1, 31),
                rng.randint(0, 23),
                rng.randint(0, 59),
                rng.randint(0, 60),
            )
        )
    for t in cases:
        assert cal.timegm(t) == cpy.timegm(t), t
    for bad in ((0, 1, 1, 0, 0, 0), (10000, 1, 1, 0, 0, 0), (2026, 13, 1, 0, 0, 0)):
        with pytest.raises(ValueError):
            cpy.timegm(bad)
        with pytest.raises(ValueError):
            cal.timegm(bad)


# --- Calendar iterators ---------------------------------------------------------------------------


def _pairs(c_ours, c_cpy, method, year, month):
    return list(getattr(c_ours, method)(year, month)), list(getattr(c_cpy, method)(year, month))


@pytest.mark.parametrize("fwd", list(FIRSTWEEKDAYS) + [7, 13, -1])
def test_iterators(fwd):
    ours, theirs = cal.Calendar(fwd), cpy.Calendar(fwd)
    assert ours.firstweekday == theirs.firstweekday
    assert ours.getfirstweekday() == theirs.getfirstweekday()
    assert list(ours.iterweekdays()) == list(theirs.iterweekdays())
    for y in list(YEARS_DENSE) + YEARS_SAMPLED:
        for m in range(1, 13):
            for method in ("itermonthdays", "itermonthdays2", "itermonthdays3", "itermonthdays4"):
                a, b = _pairs(ours, theirs, method, y, m)
                assert a == b, (method, y, m)
            assert ours.monthdayscalendar(y, m) == theirs.monthdayscalendar(y, m)
            assert ours.monthdays2calendar(y, m) == theirs.monthdays2calendar(y, m)


def test_firstweekday_setter():
    c = cal.Calendar()
    c.firstweekday = 6
    assert c.firstweekday == 6 and list(c.iterweekdays())[0] == 6
    c.setfirstweekday(9)
    assert c.getfirstweekday() == 2


@pytest.mark.parametrize("width", [1, 2, 3, 4, 5, 6, 12, 13])
def test_year_calendars(width):
    for fwd in (0, 6):
        ours, theirs = cal.Calendar(fwd), cpy.Calendar(fwd)
        for y in (1, 2024, 2026, 2027, 9999):
            assert ours.yeardayscalendar(y, width) == theirs.yeardayscalendar(y, width)
            assert ours.yeardays2calendar(y, width) == theirs.yeardays2calendar(y, width)


def test_dates_methods(date_backend):
    for fwd in (0, 3, 6):
        ours, theirs = cal.Calendar(fwd), cpy.Calendar(fwd)
        for y, m in ((2026, 12), (2027, 2), (2028, 2), (2000, 1), (1999, 12), (1, 2), (9999, 11)):
            got = list(ours.itermonthdates(y, m))
            want = list(theirs.itermonthdates(y, m))
            assert all(type(d) is date_backend for d in got)
            assert [(d.year, d.month, d.day) for d in got] == [
                (d.year, d.month, d.day) for d in want
            ]
            rows = ours.monthdatescalendar(y, m)
            assert [[d.toordinal() for d in r] for r in rows] == [
                [d.toordinal() for d in r] for r in theirs.monthdatescalendar(y, m)
            ]
        year = ours.yeardatescalendar(2026, 4)
        assert [[[[d.toordinal() for d in w] for w in mo] for mo in row] for row in year] == [
            [[[d.toordinal() for d in w] for w in mo] for mo in row]
            for row in theirs.yeardatescalendar(2026, 4)
        ]


def test_dates_out_of_range(date_backend):
    # January of year 1 starts on a Monday; with Sunday first the week reaches into year 0.
    with pytest.raises((ValueError, OverflowError)):
        list(cal.Calendar(6).itermonthdates(1, 1))
    with pytest.raises((ValueError, OverflowError)):
        list(cal.Calendar(0).itermonthdates(9999, 12))
    # ...while the tuple iterators still work, as in CPython
    assert list(cal.Calendar(6).itermonthdays3(1, 1)) == list(cpy.Calendar(6).itermonthdays3(1, 1))


# --- TextCalendar output ------------------------------------------------------------------------


@pytest.mark.parametrize("fwd", FIRSTWEEKDAYS)
def test_formatmonth_dense(fwd):
    ours, theirs = cal.TextCalendar(fwd), cpy.TextCalendar(fwd)
    for y in YEARS_DENSE:
        for m in range(1, 13):
            for w in (0, 2, 3, 4):
                for l in (0, 1, 2):  # noqa: E741
                    assert ours.formatmonth(y, m, w, l) == theirs.formatmonth(y, m, w, l), (
                        y,
                        m,
                        w,
                        l,
                    )


def test_formatmonth_sampled_and_wide():
    for fwd in (0, 6):
        ours, theirs = cal.TextCalendar(fwd), cpy.TextCalendar(fwd)
        for y in YEARS_SAMPLED:
            for m in range(1, 13):
                assert ours.formatmonth(y, m) == theirs.formatmonth(y, m)
        for w in (5, 8, 9, 10, 15):  # full day names from width 9
            assert ours.formatmonth(2026, 12, w, 1) == theirs.formatmonth(2026, 12, w, 1)


@pytest.mark.parametrize("fwd", [0, 6])
def test_formatyear(fwd):
    ours, theirs = cal.TextCalendar(fwd), cpy.TextCalendar(fwd)
    for y in YEARS_DENSE:
        assert ours.formatyear(y) == theirs.formatyear(y), y
    for y in YEARS_SAMPLED[::5]:
        assert ours.formatyear(y) == theirs.formatyear(y), y
    for w, l, c, m in (
        (2, 1, 6, 3),
        (3, 2, 4, 4),
        (4, 1, 2, 2),
        (2, 1, 1, 1),
        (0, 0, 0, 6),
        (2, 1, 6, 12),
        (2, 1, 3, 5),
        (3, 1, 10, 7),
    ):
        for y in (2026, 2027, 1, 9999):
            assert ours.formatyear(y, w, l, c, m) == theirs.formatyear(y, w, l, c, m), (
                y,
                w,
                l,
                c,
                m,
            )


def test_format_pieces():
    ours, theirs = cal.TextCalendar(), cpy.TextCalendar()
    for width in range(0, 13):
        for d in range(7):
            assert ours.formatweekday(d, width) == theirs.formatweekday(d, width)
        assert ours.formatweekheader(width) == theirs.formatweekheader(width)
        for d in (0, 1, 9, 10, 31):
            assert ours.formatday(d, 0, width) == theirs.formatday(d, 0, width)
    for m in range(1, 13):
        for width in (0, 10, 20, 27):
            for withyear in (True, False):
                assert ours.formatmonthname(2026, m, width, withyear) == theirs.formatmonthname(
                    2026, m, width, withyear
                )
    week = ours.monthdays2calendar(2026, 12)[0]
    assert ours.formatweek(week, 3) == theirs.formatweek(week, 3)
    assert cal.formatstring(["a", "bb", "ccc"]) == cpy.formatstring(["a", "bb", "ccc"])
    assert cal.formatstring(["a", "bb"], 5, 1) == cpy.formatstring(["a", "bb"], 5, 1)


def test_print_functions(capsys):
    ours, theirs = cal.TextCalendar(6), cpy.TextCalendar(6)
    for fn, args in (
        ("prmonth", (2026, 12)),
        ("prmonth", (2027, 2, 3, 2)),
        ("pryear", (2026,)),
        ("prweek", ([(0, 0), (1, 1), (2, 2), (3, 3), (4, 4), (5, 5), (6, 6)], 2)),
    ):
        getattr(ours, fn)(*args)
        a = capsys.readouterr().out
        getattr(theirs, fn)(*args)
        b = capsys.readouterr().out
        assert a == b, fn


def test_module_level_functions(capsys):
    try:
        for fwd in (0, 6, 2):
            cal.setfirstweekday(fwd)
            cpy.setfirstweekday(fwd)
            assert cal.firstweekday() == cpy.firstweekday() == fwd
            assert cal.monthcalendar(2026, 12) == cpy.monthcalendar(2026, 12)
            assert cal.weekheader(3) == cpy.weekheader(3)
            assert cal.month(2027, 3) == cpy.month(2027, 3)
            assert cal.month(2027, 3, 3, 2) == cpy.month(2027, 3, 3, 2)
            assert cal.calendar(2027) == cpy.calendar(2027)
            week = cal.monthcalendar(2026, 12)[1]
            pairs = list(zip(week, range(7)))
            assert cal.week(pairs, 2) == cpy.week(pairs, 2)
            for name, args in (("prmonth", (2026, 12)), ("prcal", (2026,)), ("prweek", (pairs, 2))):
                getattr(cal, name)(*args)
                a = capsys.readouterr().out
                getattr(cpy, name)(*args)
                assert a == capsys.readouterr().out, (name, fwd)
    finally:
        cal.setfirstweekday(0)
        cpy.setfirstweekday(0)


def test_subclass_hooks():
    """Subclasses override formatday/formatweekday as in CPython (used by the calendar app)."""

    class Marked(cal.TextCalendar):
        def formatday(self, day, weekday, width):
            s = super().formatday(day, weekday, width)
            return s.replace(" 8", "*8") if day == 8 else s

    assert "*8" in Marked().formatmonth(2026, 12)


# --- HTMLCalendar output ------------------------------------------------------------------------


@pytest.mark.parametrize("fwd", FIRSTWEEKDAYS)
def test_html_formatmonth_dense(fwd):
    ours, theirs = cal.HTMLCalendar(fwd), cpy.HTMLCalendar(fwd)
    for y in YEARS_DENSE:
        for m in range(1, 13):
            for withyear in (True, False):
                assert ours.formatmonth(y, m, withyear) == theirs.formatmonth(y, m, withyear), (
                    y,
                    m,
                    withyear,
                )


@pytest.mark.parametrize("fwd", [0, 6])
def test_html_formatyear(fwd):
    ours, theirs = cal.HTMLCalendar(fwd), cpy.HTMLCalendar(fwd)
    for y in YEARS_DENSE:
        assert ours.formatyear(y) == theirs.formatyear(y), y
    for y in YEARS_SAMPLED:
        assert ours.formatmonth(y, 2) == theirs.formatmonth(y, 2), y
        assert ours.formatyear(y, 4) == theirs.formatyear(y, 4), y
    for width in (-3, 0, 1, 2, 3, 4, 5, 6, 7, 11, 12, 13, 20):
        assert ours.formatyear(2027, width) == theirs.formatyear(2027, width), width
        assert ours.formatyear(width=width, theyear=2026) == theirs.formatyear(
            width=width, theyear=2026
        )


def test_html_formatyearpage():
    ours, theirs = cal.HTMLCalendar(6), cpy.HTMLCalendar(6)
    for args, kwargs in (
        ((2027,), {}),
        ((2027, 4), {}),
        ((2026, 3, None), {}),
        ((2026,), {"css": "/static/cal.css"}),
        ((2026,), {"css": ""}),
        ((1,), {"encoding": "utf-8"}),
        ((9999,), {"encoding": "UTF-8", "width": 2}),
        ((2026,), {"encoding": "utf8"}),
        ((2026,), {"encoding": "utf_8"}),
    ):
        a = ours.formatyearpage(*args, **kwargs)
        assert isinstance(a, bytes)
        assert a == theirs.formatyearpage(*args, **kwargs), (args, kwargs)
    for enc in ("ascii", "latin-1", "utf-16"):
        with pytest.raises(NotImplementedError):
            ours.formatyearpage(2026, encoding=enc)


def test_html_pieces():
    ours, theirs = cal.HTMLCalendar(), cpy.HTMLCalendar()
    for d in range(7):
        assert ours.formatweekday(d) == theirs.formatweekday(d)
        for day in (0, 1, 9, 10, 31):
            assert ours.formatday(day, d) == theirs.formatday(day, d)
    for fwd in FIRSTWEEKDAYS:
        ours.firstweekday = theirs.firstweekday = fwd
        assert ours.formatweekheader() == theirs.formatweekheader()
    for m in range(1, 13):
        for withyear in (True, False):
            assert ours.formatmonthname(2026, m, withyear) == theirs.formatmonthname(
                2026, m, withyear
            )
            assert ours.formatmonthname(2026, m, withyear=withyear) == theirs.formatmonthname(
                2026, m, withyear=withyear
            )
    for week in ours.monthdays2calendar(2026, 12):
        assert ours.formatweek(week) == theirs.formatweek(week)


def test_html_css_attributes():
    for name in (
        "cssclasses",
        "cssclasses_weekday_head",
        "cssclass_noday",
        "cssclass_month_head",
        "cssclass_month",
        "cssclass_year_head",
        "cssclass_year",
    ):
        assert getattr(cal.HTMLCalendar, name) == getattr(cpy.HTMLCalendar, name), name
    assert cal.HTMLCalendar.cssclasses_weekday_head is cal.HTMLCalendar.cssclasses

    # Per-instance and per-subclass overrides, as the CPython docs suggest
    def custom(cls):
        class Custom(cls):
            cssclasses = ["mon text-bold", "tue", "wed", "thu", "fri", "sat", "sun red"]
            cssclass_noday = "empty"
            cssclass_month_head = "mhead"
            cssclass_month = "mtable"
            cssclass_year_head = "yhead"
            cssclass_year = "ytable"

        c = Custom(6)
        c.cssclasses_weekday_head = ["M", "T", "W", "T", "F", "S", "S"]
        return c

    ours, theirs = custom(cal.HTMLCalendar), custom(cpy.HTMLCalendar)
    assert ours.formatyear(2027) == theirs.formatyear(2027)
    assert 'class="sun red"' in ours.formatmonth(2027, 3)


@pytest.mark.parametrize("month", [0, 13, -1])
def test_html_illegal_month(month):
    ours, theirs = cal.HTMLCalendar(), cpy.HTMLCalendar()
    with pytest.raises(cal.IllegalMonthError) as ours_err:
        ours.formatmonth(2026, month)
    with pytest.raises(cpy.IllegalMonthError) as theirs_err:
        theirs.formatmonth(2026, month)
    assert str(ours_err.value) == str(theirs_err.value)


def test_html_subclass_hooks():
    """Highlight days by overriding formatday, the usual way to mark events or today."""

    def marked(cls):
        class Marked(cls):
            def formatday(self, day, weekday):
                if day == 25:
                    return f'<td class="{self.cssclasses[weekday]} today">{day}</td>'
                return super().formatday(day, weekday)

        return Marked(6)

    ours, theirs = marked(cal.HTMLCalendar), marked(cpy.HTMLCalendar)
    assert ours.formatmonth(2026, 12) == theirs.formatmonth(2026, 12)
    assert 'class="fri today">25<' in ours.formatmonth(2026, 12)
