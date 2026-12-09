# SPDX-FileCopyrightText: 2026 Tim Cocks for Adafruit Industries
#
# SPDX-License-Identifier: MIT
"""Test setup: run on CPython against both date backends.

* A ``micropython`` stub is injected so ``adafruit_datetime`` imports without Blinka.
* ``adafruit_datetime`` comes from a local clone: ``$ADAFRUIT_DATETIME_PATH``, else
  ``../Adafruit_CircuitPython_datetime`` next to this repo.
* The ``date_backend`` fixture runs a test once with ``datetime.date`` and once with
  ``adafruit_datetime.date``.
"""

import os
import sys
import types

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, REPO)

if "micropython" not in sys.modules:
    _stub = types.ModuleType("micropython")
    _stub.const = lambda x: x
    sys.modules["micropython"] = _stub

DATETIME_PATH = os.environ.get(
    "ADAFRUIT_DATETIME_PATH",
    os.path.join(REPO, "..", "Adafruit_CircuitPython_datetime"),
)
if os.path.isdir(DATETIME_PATH):
    sys.path.insert(1, os.path.abspath(DATETIME_PATH))


@pytest.fixture(params=["stdlib", "adafruit"])
def date_backend(request):
    """The ``date`` class that ``adafruit_calendar`` should hand out, set for one test."""
    import adafruit_calendar  # noqa: PLC0415 - after the sys.path setup above

    if request.param == "stdlib":
        from datetime import date  # noqa: PLC0415
    else:
        adt = pytest.importorskip("adafruit_datetime")
        date = adt.date
    saved = adafruit_calendar._date_class
    adafruit_calendar._date_class = date
    yield date
    adafruit_calendar._date_class = saved
