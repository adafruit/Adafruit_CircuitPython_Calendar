# SPDX-FileCopyrightText: 2001-2024 Python Software Foundation. All rights reserved.
# SPDX-FileCopyrightText: 2000 BeOpen.com. All rights reserved.
# SPDX-FileCopyrightText: 1995-2001 Corporation for National Research Initiatives.
#                         All rights reserved.
# SPDX-FileCopyrightText: 1991-1995 Stichting Mathematisch Centrum. All rights reserved.
# SPDX-FileCopyrightText: Copyright (c) 2026 Tim Cocks for Adafruit Industries
#
# SPDX-License-Identifier: Python-2.0
"""
`adafruit_calendar`
================================================================================

Calendar printing functions: a port of the CPython ``calendar`` module (no locale support).
Text calendars, HTML calendars and the integer date math behind them.


* Author(s): Tim Cocks (CircuitPython port);
             the Python Software Foundation (CPython ``Lib/calendar.py``)

By default, these calendars have Monday as the first day of the week, and
Sunday as the last (the European convention). Use :func:`setfirstweekday` to
set the first day of the week (0=Monday, 6=Sunday).

Differences from CPython (everything else has the same names, arguments and results):

* Month and day names are English tuples (``month_name``, ``month_abbr``, ``day_name``,
  ``day_abbr``), not locale-dependent, so a slice of one is a tuple (a list in CPython).
  Assign new tuples to translate them.
* ``Day``/``Month`` (``IntEnum``), ``LocaleTextCalendar``, ``LocaleHTMLCalendar``,
  ``different_locale``, ``format()``, the command-line ``main()`` and the deprecated
  ``January``/``February`` attributes are not included. Weekday and month constants are
  plain ints, and so are the weekdays returned by :func:`weekday` and :func:`monthrange`
  (``Day`` members in CPython).
* :meth:`HTMLCalendar.formatyearpage` supports only the UTF-8 encoding (the default); other
  encodings raise :class:`NotImplementedError`, since CircuitPython's ``str.encode`` always
  produces UTF-8.
* :class:`IllegalMonthError` is a :class:`ValueError` subclass only (CPython's is also an
  :class:`IndexError`): CircuitPython can't make a class with two built-in exception bases.
* The ``*dates*`` methods return ``adafruit_datetime.date`` objects on CircuitPython and
  ``datetime.date`` objects on CPython.
* :func:`timegm` results after January 2004 need a build with long integers.

Implementation Notes
--------------------

**Software and Dependencies:**

* Adafruit CircuitPython firmware for the supported boards:
  https://circuitpython.org/downloads

* Adafruit's datetime library, only for :meth:`Calendar.itermonthdates`,
  :meth:`Calendar.monthdatescalendar` and :meth:`Calendar.yeardatescalendar`:
  https://github.com/adafruit/Adafruit_CircuitPython_datetime
"""

import sys

__version__ = "0.0.0+auto.0"
__repo__ = "https://github.com/adafruit/Adafruit_CircuitPython_Calendar.git"

__all__ = [
    "IllegalMonthError",
    "IllegalWeekdayError",
    "setfirstweekday",
    "firstweekday",
    "isleap",
    "leapdays",
    "weekday",
    "monthrange",
    "monthcalendar",
    "prmonth",
    "month",
    "prcal",
    "calendar",
    "timegm",
    "month_name",
    "month_abbr",
    "day_name",
    "day_abbr",
    "Calendar",
    "TextCalendar",
    "HTMLCalendar",
    "weekheader",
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
    "MONDAY",
    "TUESDAY",
    "WEDNESDAY",
    "THURSDAY",
    "FRIDAY",
    "SATURDAY",
    "SUNDAY",
]

# Exception raised for bad input (with string parameter for details)
error = ValueError


class IllegalMonthError(ValueError):
    """Raised for a month number outside 1-12."""

    def __init__(self, month):
        super().__init__(month)
        self.month = month

    def __str__(self):
        return f"bad month number {self.month!r}; must be 1-12"


class IllegalWeekdayError(ValueError):
    """Raised for a weekday number outside 0-6."""

    def __init__(self, weekday):
        super().__init__(weekday)
        self.weekday = weekday

    def __str__(self):
        return f"bad weekday number {self.weekday!r}; must be 0 (Monday) to 6 (Sunday)"


# Constants for months
JANUARY = 1
FEBRUARY = 2
MARCH = 3
APRIL = 4
MAY = 5
JUNE = 6
JULY = 7
AUGUST = 8
SEPTEMBER = 9
OCTOBER = 10
NOVEMBER = 11
DECEMBER = 12

# Constants for days
MONDAY = 0
TUESDAY = 1
WEDNESDAY = 2
THURSDAY = 3
FRIDAY = 4
SATURDAY = 5
SUNDAY = 6

# Number of days per month (except for February in leap years)
mdays = [0, 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]

# Days before the first of each month in a non-leap year (index 1-12)
_DAYS_BEFORE_MONTH = (0, 0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334)

# Full and abbreviated names of weekdays (0 = Monday)
day_name = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
day_abbr = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")

# Full and abbreviated names of months (1-based: index 0 is "")
month_name = (
    "",
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)
month_abbr = (
    "",
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
)

_MINYEAR = 1
_MAXYEAR = 9999


def _center(text, width):
    """``str.center`` with CPython's padding rule (``str.center`` is missing on small builds)."""
    marg = width - len(text)
    if marg <= 0:
        return text
    left = marg // 2 + (marg & width & 1)
    return " " * left + text + " " * (marg - left)


def isleap(year):
    """Return True for leap years, False for non-leap years."""
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def leapdays(y1, y2):
    """Return number of leap years in range [y1, y2).
    Assume y1 <= y2."""
    y1 -= 1
    y2 -= 1
    return (y2 // 4 - y1 // 4) - (y2 // 100 - y1 // 100) + (y2 // 400 - y1 // 400)


def _monthlen(year, month):
    return mdays[month] + (month == FEBRUARY and isleap(year))


def _toordinal(year, month, day):
    """Proleptic Gregorian ordinal, as ``datetime.date.toordinal()`` (no range checks)."""
    y = year - 1
    return (
        y * 365
        + y // 4
        - y // 100
        + y // 400
        + _DAYS_BEFORE_MONTH[month]
        + (month > 2 and isleap(year))
        + day
    )


def _check_date(year, month, day):
    # Same checks and messages as datetime.date()
    for value in (year, month, day):
        if not isinstance(value, int):
            raise TypeError(f"'{type(value).__name__}' object cannot be interpreted as an integer")
    if not _MINYEAR <= year <= _MAXYEAR:
        raise ValueError(f"year {year} is out of range")
    if not 1 <= month <= 12:
        raise ValueError("month must be in 1..12")
    if not 1 <= day <= _monthlen(year, month):
        raise ValueError("day is out of range for month")


def weekday(year, month, day):
    """Return weekday (0-6 ~ Mon-Sun) for year, month (1-12), day (1-31)."""
    if not _MINYEAR <= year <= _MAXYEAR:
        year = 2000 + year % 400
    _check_date(year, month, day)
    return (_toordinal(year, month, day) + 6) % 7


def _validate_month(month):
    if not 1 <= month <= 12:
        raise IllegalMonthError(month)


def monthrange(year, month):
    """Return weekday of first day of month (0-6 ~ Mon-Sun)
    and number of days (28-31) for year, month."""
    _validate_month(month)
    day1 = weekday(year, month, 1)
    ndays = mdays[month] + (month == FEBRUARY and isleap(year))
    return day1, ndays


def _prevmonth(year, month):
    if month == 1:
        return year - 1, 12
    return year, month - 1


def _nextmonth(year, month):
    if month == 12:
        return year + 1, 1
    return year, month + 1


_date_class = None


def _date():
    """The ``date`` class for the ``*dates*`` methods, imported on first use."""
    global _date_class  # noqa: PLW0603
    if _date_class is None:
        if sys.implementation.name == "circuitpython":
            from adafruit_datetime import date  # noqa: PLC0415 - only for *dates* methods
        else:
            from datetime import date  # noqa: PLC0415
        _date_class = date
    return _date_class


def _rows(items, width):
    return [items[i : i + width] for i in range(0, len(items), width)]


class Calendar:
    """
    Base calendar class. This class doesn't do any formatting. It simply
    provides data to subclasses.
    """

    def __init__(self, firstweekday=0):
        self.firstweekday = firstweekday  # 0 = Monday, 6 = Sunday

    def getfirstweekday(self):
        """The first day of the week (0 = Monday, 6 = Sunday)."""
        return self._firstweekday % 7

    def setfirstweekday(self, firstweekday):
        """Set the first day of the week (0 = Monday, 6 = Sunday)."""
        self._firstweekday = firstweekday

    firstweekday = property(getfirstweekday, setfirstweekday)

    def iterweekdays(self):
        """
        Return an iterator for one week of weekday numbers starting with the
        configured first one.
        """
        first = self.firstweekday
        for i in range(first, first + 7):
            yield i % 7

    def itermonthdates(self, year, month):
        """
        Return an iterator for one month. The iterator will yield date
        values and will always iterate through complete weeks, so it will yield
        dates outside the specified month.
        """
        date = _date()
        for y, m, d in self.itermonthdays3(year, month):
            yield date(y, m, d)

    def itermonthdays(self, year, month):
        """
        Like itermonthdates(), but will yield day numbers. For days outside
        the specified month the day number is 0.
        """
        day1, ndays = monthrange(year, month)
        first = self.firstweekday
        for _ in range((day1 - first) % 7):
            yield 0
        yield from range(1, ndays + 1)
        for _ in range((first - day1 - ndays) % 7):
            yield 0

    def itermonthdays2(self, year, month):
        """
        Like itermonthdates(), but will yield (day number, weekday number)
        tuples. For days outside the specified month the day number is 0.
        """
        i = self.firstweekday
        for d in self.itermonthdays(year, month):
            yield d, i % 7
            i += 1

    def itermonthdays3(self, year, month):
        """
        Like itermonthdates(), but will yield (year, month, day) tuples.  Can be
        used for dates outside of the date range.
        """
        day1, ndays = monthrange(year, month)
        first = self.firstweekday
        days_before = (day1 - first) % 7
        days_after = (first - day1 - ndays) % 7
        y, m = _prevmonth(year, month)
        end = _monthlen(y, m) + 1
        for d in range(end - days_before, end):
            yield y, m, d
        for d in range(1, ndays + 1):
            yield year, month, d
        y, m = _nextmonth(year, month)
        for d in range(1, days_after + 1):
            yield y, m, d

    def itermonthdays4(self, year, month):
        """
        Like itermonthdates(), but will yield (year, month, day, day_of_week) tuples.
        Can be used for dates outside of the date range.
        """
        i = self.firstweekday
        for y, m, d in self.itermonthdays3(year, month):
            yield y, m, d, i % 7
            i += 1

    def monthdatescalendar(self, year, month):
        """
        Return a matrix (list of lists) representing a month's calendar.
        Each row represents a week; week entries are date values.
        """
        return _rows(list(self.itermonthdates(year, month)), 7)

    def monthdays2calendar(self, year, month):
        """
        Return a matrix representing a month's calendar.
        Each row represents a week; week entries are
        (day number, weekday number) tuples. Day numbers outside this month
        are zero.
        """
        return _rows(list(self.itermonthdays2(year, month)), 7)

    def monthdayscalendar(self, year, month):
        """
        Return a matrix representing a month's calendar.
        Each row represents a week; days outside this month are zero.
        """
        return _rows(list(self.itermonthdays(year, month)), 7)

    def yeardatescalendar(self, year, width=3):
        """
        Return the data for the specified year ready for formatting. The return
        value is a list of month rows. Each month row contains up to width months.
        Each month contains between 4 and 6 weeks and each week contains 1-7
        days. Days are date objects.
        """
        return _rows([self.monthdatescalendar(year, m) for m in range(1, 13)], width)

    def yeardays2calendar(self, year, width=3):
        """
        Return the data for the specified year ready for formatting (similar to
        yeardatescalendar()). Entries in the week lists are
        (day number, weekday number) tuples. Day numbers outside this month are
        zero.
        """
        return _rows([self.monthdays2calendar(year, m) for m in range(1, 13)], width)

    def yeardayscalendar(self, year, width=3):
        """
        Return the data for the specified year ready for formatting (similar to
        yeardatescalendar()). Entries in the week lists are day numbers.
        Day numbers outside this month are zero.
        """
        return _rows([self.monthdayscalendar(year, m) for m in range(1, 13)], width)


class TextCalendar(Calendar):
    """
    Subclass of Calendar that outputs a calendar as a simple plain text
    similar to the UNIX program cal.
    """

    def prweek(self, theweek, width):
        """
        Print a single week (no newline).
        """
        print(self.formatweek(theweek, width), end="")

    def formatday(self, day, weekday, width):  # noqa: PLR6301
        """
        Returns a formatted day.
        """
        if day == 0:
            s = ""
        else:
            # right-align single-digit days; % formatting as CPython (floats are truncated)
            s = "%2d" % day  # noqa: UP031
        return _center(s, width)

    def formatweek(self, theweek, width):
        """
        Returns a single week in a string (no newline).
        """
        return " ".join([self.formatday(d, wd, width) for (d, wd) in theweek])

    def formatweekday(self, day, width):  # noqa: PLR6301
        """
        Returns a formatted week day name.
        """
        if width >= 9:
            names = day_name
        else:
            names = day_abbr
        return _center(names[day][:width], width)

    def formatweekheader(self, width):
        """
        Return a header for a week.
        """
        return " ".join([self.formatweekday(i, width) for i in self.iterweekdays()])

    def formatmonthname(self, theyear, themonth, width, withyear=True):  # noqa: PLR6301
        """
        Return a formatted month name.
        """
        _validate_month(themonth)
        s = month_name[themonth]
        if withyear:
            s = f"{s} {theyear!r}"
        return _center(s, width)

    def prmonth(self, theyear, themonth, w=0, l=0):  # noqa: E741
        """
        Print a month's calendar.
        """
        print(self.formatmonth(theyear, themonth, w, l), end="")

    def formatmonth(self, theyear, themonth, w=0, l=0):  # noqa: E741
        """
        Return a month's calendar string (multi-line).
        """
        w = max(2, w)
        l = max(1, l)  # noqa: E741
        s = self.formatmonthname(theyear, themonth, 7 * (w + 1) - 1)
        s = s.rstrip()
        s += "\n" * l
        s += self.formatweekheader(w).rstrip()
        s += "\n" * l
        for week in self.monthdays2calendar(theyear, themonth):
            s += self.formatweek(week, w).rstrip()
            s += "\n" * l
        return s

    def formatyear(self, theyear, w=2, l=1, c=6, m=3):  # noqa: E741
        """
        Returns a year's calendar as a multi-line string.
        """
        w = max(2, w)
        l = max(1, l)  # noqa: E741
        c = max(2, c)
        colwidth = (w + 1) * 7 - 1
        v = []
        a = v.append
        a(_center(repr(theyear), colwidth * m + c * (m - 1)).rstrip())
        a("\n" * l)
        header = self.formatweekheader(w)
        for i, row in enumerate(self.yeardays2calendar(theyear, m)):
            # months in this row
            months = range(m * i + 1, min(m * (i + 1) + 1, 13))
            a("\n" * l)
            names = [self.formatmonthname(theyear, k, colwidth, False) for k in months]
            a(formatstring(names, colwidth, c).rstrip())
            a("\n" * l)
            headers = [header for k in months]
            a(formatstring(headers, colwidth, c).rstrip())
            a("\n" * l)
            # max number of weeks for this row
            height = max(len(cal) for cal in row)
            for j in range(height):
                weeks = []
                for cal in row:
                    if j >= len(cal):
                        weeks.append("")
                    else:
                        weeks.append(self.formatweek(cal[j], w))
                a(formatstring(weeks, colwidth, c).rstrip())
                a("\n" * l)
        return "".join(v)

    def pryear(self, theyear, w=0, l=0, c=6, m=3):  # noqa: E741
        """Print a year's calendar."""
        print(self.formatyear(theyear, w, l, c, m), end="")


class HTMLCalendar(Calendar):
    """
    This calendar returns complete HTML pages.

    The ``css*`` class attributes name the CSS classes used in the tables; change them on
    a subclass or an instance. Override :meth:`formatday` to mark days (today, events).
    """

    #: CSS classes for the day <td>s
    cssclasses = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]

    #: CSS classes for the day <th>s
    cssclasses_weekday_head = cssclasses

    #: CSS class for the days before and after current month
    cssclass_noday = "noday"

    #: CSS class for the month's head
    cssclass_month_head = "month"

    #: CSS class for the month
    cssclass_month = "month"

    #: CSS class for the year's table head
    cssclass_year_head = "year"

    #: CSS class for the whole year table
    cssclass_year = "year"

    def formatday(self, day, weekday):
        """
        Return a day as a table cell.
        """
        if day == 0:
            # day outside month
            return f'<td class="{self.cssclass_noday}">&nbsp;</td>'
        return '<td class="%s">%d</td>' % (self.cssclasses[weekday], day)  # noqa: UP031

    def formatweek(self, theweek):
        """
        Return a complete week as a table row.
        """
        s = "".join([self.formatday(d, wd) for (d, wd) in theweek])
        return f"<tr>{s}</tr>"

    def formatweekday(self, day):
        """
        Return a weekday name as a table header.
        """
        return f'<th class="{self.cssclasses_weekday_head[day]}">{day_abbr[day]}</th>'

    def formatweekheader(self):
        """
        Return a header for a week as a table row.
        """
        s = "".join([self.formatweekday(i) for i in self.iterweekdays()])
        return f"<tr>{s}</tr>"

    def formatmonthname(self, theyear, themonth, withyear=True):
        """
        Return a month name as a table row.
        """
        _validate_month(themonth)
        if withyear:
            s = f"{month_name[themonth]} {theyear}"
        else:
            s = month_name[themonth]
        return f'<tr><th colspan="7" class="{self.cssclass_month_head}">{s}</th></tr>'

    def formatmonth(self, theyear, themonth, withyear=True):
        """
        Return a formatted month as a table.
        """
        v = []
        a = v.append
        a(f'<table border="0" cellpadding="0" cellspacing="0" class="{self.cssclass_month}">')
        a("\n")
        a(self.formatmonthname(theyear, themonth, withyear=withyear))
        a("\n")
        a(self.formatweekheader())
        a("\n")
        for week in self.monthdays2calendar(theyear, themonth):
            a(self.formatweek(week))
            a("\n")
        a("</table>")
        a("\n")
        return "".join(v)

    def formatyear(self, theyear, width=3):
        """
        Return a formatted year as a table of tables.
        """
        v = []
        a = v.append
        width = max(width, 1)
        a(f'<table border="0" cellpadding="0" cellspacing="0" class="{self.cssclass_year}">')
        a("\n")
        a(
            '<tr><th colspan="%d" class="%s">%s</th></tr>'  # noqa: UP031
            % (width, self.cssclass_year_head, theyear)
        )
        for i in range(JANUARY, JANUARY + 12, width):
            # months in this row
            a("<tr>")
            for m in range(i, min(i + width, 13)):
                a("<td>")
                a(self.formatmonth(theyear, m, withyear=False))
                a("</td>")
            a("</tr>")
        a("</table>")
        return "".join(v)

    def formatyearpage(self, theyear, width=3, css="calendar.css", encoding=None):
        """
        Return a formatted year as a complete HTML page, as ``bytes``.

        Only the UTF-8 encoding is supported (CPython's default); any other
        ``encoding`` raises :class:`NotImplementedError`.
        """
        if encoding is None:
            encoding = "utf-8"
        elif encoding.lower().replace("_", "-") not in {"utf-8", "utf8"}:
            raise NotImplementedError("encoding other than utf-8 not supported in this port")
        v = []
        a = v.append
        a(f'<?xml version="1.0" encoding="{encoding}"?>\n')
        a(
            '<!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.0 Strict//EN" '
            '"http://www.w3.org/TR/xhtml1/DTD/xhtml1-strict.dtd">\n'
        )
        a("<html>\n")
        a("<head>\n")
        a(f'<meta http-equiv="Content-Type" content="text/html; charset={encoding}" />\n')
        if css is not None:
            a(f'<link rel="stylesheet" type="text/css" href="{css}" />\n')
        a("<title>Calendar for %d</title>\n" % theyear)  # noqa: UP031
        a("</head>\n")
        a("<body>\n")
        a(self.formatyear(theyear, width))
        a("</body>\n")
        a("</html>\n")
        return "".join(v).encode("utf-8")


# Support for old module level interface
c = TextCalendar()

firstweekday = c.getfirstweekday


def setfirstweekday(firstweekday):
    """Set the first day of the week for the module-level functions (0 = Monday)."""
    if not MONDAY <= firstweekday <= SUNDAY:
        raise IllegalWeekdayError(firstweekday)
    c.firstweekday = firstweekday


monthcalendar = c.monthdayscalendar
prweek = c.prweek
week = c.formatweek
weekheader = c.formatweekheader
prmonth = c.prmonth
month = c.formatmonth
calendar = c.formatyear
prcal = c.pryear


# Spacing of month columns for multi-column year calendar
_colwidth = 7 * 3 - 1  # Amount printed by prweek()
_spacing = 6  # Number of spaces between columns


def formatstring(cols, colwidth=_colwidth, spacing=_spacing):
    """Returns a string formatted from n strings, centered within n columns."""
    spacing *= " "
    return spacing.join([_center(col, colwidth) for col in cols])


EPOCH = 1970
_EPOCH_ORD = 719163  # date(1970, 1, 1).toordinal()


def timegm(tuple):  # noqa: A002 - same argument name as CPython
    """Unrelated but handy function to calculate Unix timestamp from GMT.

    Needs a CircuitPython build with long integers for dates after January 2004."""
    year, month, day, hour, minute, second = tuple[:6]
    _check_date(year, month, 1)
    days = _toordinal(year, month, 1) - _EPOCH_ORD + day - 1
    hours = days * 24 + hour
    minutes = hours * 60 + minute
    seconds = minutes * 60 + second
    return seconds
