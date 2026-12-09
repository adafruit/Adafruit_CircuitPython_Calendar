#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 foamyguy for Adafruit Industries
#
# SPDX-License-Identifier: MIT
"""Drive ONE CircuitPython board over its USB serial REPL, named by its USB serial number.

    # 1. stop code.py and leave the board at the >>> prompt (file writes there don't auto-reload)
    python3 tools/cp_serial_run.py <SERIAL> --repl
    # 2. copy files onto that board's CIRCUITPY (check the mount with lsblk -o NAME,SERIAL,MOUNTPOINT)
    # 3. exec a file that is already on the board, optionally with pre-set globals
    python3 tools/cp_serial_run.py <SERIAL> --run /calendar_test/board_smoke.py \
        --pre 'DIR="/calendar_test"' --timeout 120 --out log.txt

<SERIAL> is the board's USB serial number, as in its /dev/serial/by-id/ name. Needs pyserial.
The port is /dev/serial/by-id/*<SERIAL>*-if00 and must match exactly one device; nothing else
is opened. Output is collected until --marker (PROBE_DONE) or --timeout.
Modules loaded from files are dropped from sys.modules before each run, so edits are picked up.
--reload sends Ctrl-D at the end (soft reboot back to code.py); default is to stay at the REPL.
"""

import argparse
import glob
import sys
import time

import serial

ap = argparse.ArgumentParser()
ap.add_argument("serial_number")
ap.add_argument("--repl", action="store_true", help="only get to the >>> prompt")
ap.add_argument("--run", help="path ON the board of the script to exec")
ap.add_argument("--pre", action="append", default=[], help="NAME=python-literal global")
ap.add_argument("--timeout", type=float, default=60)
ap.add_argument("--marker", default="PROBE_DONE")
ap.add_argument("--out")
ap.add_argument("--reload", action="store_true")
args = ap.parse_args()

ports = glob.glob("/dev/serial/by-id/*%s*-if00" % args.serial_number)
if len(ports) != 1:
    sys.exit("need exactly one serial port for %s, found %r" % (args.serial_number, ports))
print("[cp_serial_run] port", ports[0])
s = serial.Serial(ports[0], 115200, timeout=0.2)


def rd(t, until=None):
    end = time.time() + t
    o = b""
    while time.time() < end:
        c = s.read(4096)
        if c:
            o += c
            sys.stdout.write(c.decode("utf-8", "replace"))
            sys.stdout.flush()
            if until and until in o:
                break
    return o


def to_repl():
    for _ in range(5):
        s.write(b"\x03")
        time.sleep(0.3)
        s.write(b"\r\n")
        if b">>> " in rd(3, b">>> "):
            return True
    return False


if not to_repl():
    sys.exit("[cp_serial_run] no REPL prompt")
print("\n[cp_serial_run] at REPL")
if args.repl:
    sys.exit(0)

pre = {}
for p in args.pre:
    k, _, v = p.partition("=")
    pre[k] = v
# The REPL keeps imported modules between runs: drop every module loaded from the filesystem
# (they have __file__) so files just copied onto the board are imported fresh.
line = (
    "import sys; _ = [sys.modules.pop(k) for k in list(sys.modules) "
    "if hasattr(sys.modules[k], '__file__')]; "
    "g={%s}; exec(open(%r).read(), g)"
) % (", ".join("%r: %s" % (k, v) for k, v in pre.items()), args.run)
s.write(line.encode() + b"\r\n")
out = rd(args.timeout, args.marker.encode())
if args.out:
    with open(args.out, "wb") as f:
        f.write(out)
if args.marker.encode() not in out:
    print("\n[cp_serial_run] TIMEOUT without marker")
if args.reload:
    rd(2, b">>> ")
    s.write(b"\x04")
    rd(2)
s.close()
