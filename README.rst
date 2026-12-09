Introduction
============


.. image:: https://readthedocs.org/projects/adafruit-circuitpython-calendar/badge/?version=latest
    :target: https://docs.circuitpython.org/projects/calendar/en/latest/
    :alt: Documentation Status


.. image:: https://raw.githubusercontent.com/adafruit/Adafruit_CircuitPython_Bundle/main/badges/adafruit_discord.svg
    :target: https://adafru.it/discord
    :alt: Discord


.. image:: https://github.com/adafruit/Adafruit_CircuitPython_Calendar/workflows/Build%20CI/badge.svg
    :target: https://github.com/adafruit/Adafruit_CircuitPython_Calendar/actions
    :alt: Build Status


.. image:: https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json
    :target: https://github.com/astral-sh/ruff
    :alt: Code Style: Ruff

Calendar functions for CircuitPython: a port of the `CPython calendar module
<https://docs.python.org/3/library/calendar.html>`_. Month grids for displays, text calendars
for the REPL or ``terminalio``, HTML calendars for web pages (``adafruit_httpserver``),
weekday and leap-year math, and ``timegm``.

The names, arguments and results are the same as CPython's, so code written for desktop
Python runs unchanged after ``import adafruit_calendar as calendar``. Text and HTML output
are byte-for-byte identical to CPython's.

Differences from CPython
------------------------

* Month and day names are English tuples (``month_name``, ``month_abbr``, ``day_name``,
  ``day_abbr``) instead of the current locale's. Assign your own tuples to translate them;
  ``month_name[0]`` is ``""`` as in CPython. A slice of one is a tuple (a list in CPython).
* Not included: the ``Day``/``Month`` enums (the constants ``MONDAY`` ... ``DECEMBER`` are
  plain ints, and ``weekday()`` and ``monthrange()`` return plain ints where CPython returns
  ``Day`` members), ``LocaleTextCalendar``, ``LocaleHTMLCalendar``, ``different_locale``,
  ``format()``, the command-line interface and the deprecated ``January``/``February``
  attributes.
* ``HTMLCalendar.formatyearpage`` supports only the UTF-8 encoding (the default); other
  encodings raise ``NotImplementedError``, since CircuitPython's ``str.encode`` always
  produces UTF-8.
* ``IllegalMonthError`` is a ``ValueError`` only; CPython's is also an ``IndexError``.
  CircuitPython can't make a class with two built-in exception bases.
* ``itermonthdates``, ``monthdatescalendar`` and ``yeardatescalendar`` return
  ``adafruit_datetime.date`` objects on CircuitPython (that library must be installed for
  those three methods only) and ``datetime.date`` objects on CPython.
* ``timegm`` returns values above 2**30 for dates after January 2004, which need a
  CircuitPython build with long integers (most boards except some SAMD21 ones).

Monday is weekday 0 and Sunday is 6, as in CPython. Use ``setfirstweekday(calendar.SUNDAY)``
or ``Calendar(firstweekday=6)`` for Sunday-first grids.

Related libraries
-----------------

* `adafruit_dateutil <https://github.com/adafruit/Adafruit_CircuitPython_Dateutil>`_: date
  arithmetic (``relativedelta``: "the 4th Thursday of November"), Easter, recurrence rules,
  time zones and ISO-8601 parsing.
* `adafruit_datetime <https://github.com/adafruit/Adafruit_CircuitPython_datetime>`_: the
  ``date`` and ``datetime`` classes that the ``*dates*`` methods return.


Dependencies
=============
This driver depends on:

* `Adafruit CircuitPython <https://github.com/adafruit/circuitpython>`_
* `Adafruit CircuitPython datetime <https://github.com/adafruit/Adafruit_CircuitPython_datetime>`_
  (optional: only for the ``*dates*`` methods)

Please ensure all dependencies are available on the CircuitPython filesystem.
This is easily achieved by downloading
`the Adafruit library and driver bundle <https://circuitpython.org/libraries>`_
or individual libraries can be installed using
`circup <https://github.com/adafruit/circup>`_.


Installing from PyPI
=====================
.. note:: This library is not available on PyPI yet. Install documentation is included
   as a standard element. Stay tuned for PyPI availability!

On supported GNU/Linux systems like the Raspberry Pi, you can install the driver locally `from
PyPI <https://pypi.org/project/adafruit-circuitpython-calendar/>`_.
To install for current user:

.. code-block:: shell

    pip3 install adafruit-circuitpython-calendar

To install system-wide (this may be required in some cases):

.. code-block:: shell

    sudo pip3 install adafruit-circuitpython-calendar

To install in a virtual environment in your current project:

.. code-block:: shell

    mkdir project-name && cd project-name
    python3 -m venv .venv
    source .venv/bin/activate
    pip3 install adafruit-circuitpython-calendar

Installing to a Connected CircuitPython Device with Circup
==========================================================

Make sure that you have ``circup`` installed in your Python environment.
Install it with the following command if necessary:

.. code-block:: shell

    pip3 install circup

With ``circup`` installed and your CircuitPython device connected use the
following command to install:

.. code-block:: shell

    circup install adafruit_calendar

Or the following command to update an existing version:

.. code-block:: shell

    circup update

Usage Example
=============

.. code-block:: python

    import adafruit_calendar as calendar

    calendar.setfirstweekday(calendar.SUNDAY)
    calendar.prmonth(2027, 3)

    first_weekday, ndays = calendar.monthrange(2027, 3)
    print(calendar.day_name[first_weekday], ndays)   # Monday 31

    for week in calendar.monthcalendar(2027, 3):      # 0 = a day of another month
        print(week)

An HTML table for a web page, with the CSS classes of CPython's ``HTMLCalendar``
(``mon`` ... ``sun``, ``noday``, ``month``, ``year``):

.. code-block:: python

    html = calendar.HTMLCalendar(calendar.SUNDAY).formatmonth(2027, 3)

``examples/calendar_htmlserver.py`` serves month and year pages with ``adafruit_httpserver``
and marks today by overriding ``formatday``.


Testing
=======

``tests/`` runs on CPython with pytest and compares every result with CPython's own
``calendar`` (every month of 1900-2100 and a sample of years 1-9999, all first weekdays and
widths, text and HTML). The ``*dates*`` tests run once with ``datetime.date`` and once with
``adafruit_datetime.date``, taken from ``../Adafruit_CircuitPython_datetime`` or
``$ADAFRUIT_DATETIME_PATH``; Blinka is not needed.

.. code-block:: shell

    python3 -m pytest tests

``tests/board_smoke.py`` checks a board against ``tests/board_golden.json`` (made on CPython by
``tools/make_golden.py``); see the docstring at its top.

``tools/check_htmlserver_example.py`` runs ``examples/calendar_htmlserver.py`` on CPython
(``wifi`` stubbed, served on 127.0.0.1) and checks its pages; it takes
``adafruit_httpserver`` from ``../Adafruit_CircuitPython_HTTPServer`` or the path given.

Documentation
=============
API documentation for this library can be found on `Read the Docs <https://docs.circuitpython.org/projects/calendar/en/latest/>`_.

For information on building library documentation, please check out
`this guide <https://learn.adafruit.com/creating-and-sharing-a-circuitpython-library/sharing-our-docs-on-readthedocs#sphinx-5-1>`_.

Contributing
============

Contributions are welcome! Please read our `Code of Conduct
<https://github.com/adafruit/Adafruit_CircuitPython_Calendar/blob/HEAD/CODE_OF_CONDUCT.md>`_
before contributing to help this project stay welcoming.

License
=======
``adafruit_calendar.py`` is derived from CPython's ``Lib/calendar.py`` and is under the
Python Software Foundation License (``Python-2.0``); the rest of the repository is MIT.
See LICENSES/ for details.

Copyright (c) 2001-2024 Python Software Foundation. All rights reserved.

Copyright (c) 2000 BeOpen.com. All rights reserved.

Copyright (c) 1995-2001 Corporation for National Research Initiatives. All rights reserved.

Copyright (c) 1991-1995 Stichting Mathematisch Centrum. All rights reserved.
