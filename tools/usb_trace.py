# -*- coding: utf-8 -*-
"""Timestamped USB presence tracer (read-only, ASCII output).

MIT License

Polls libusb roughly every 80 ms and logs appearance/disappearance of matching
(vid, pid, bus, address) entries with millisecond timestamps. Never opens or
claims any USB device handle, so it will not interfere with other USB tools.
"""
import datetime
import sys
import time

import libusb_package
import usb.core
from usb.backend import libusb1

_BACKEND = libusb_package.get_libusb1_backend()
libusb1.get_backend = lambda *a, **k: _BACKEND

# MediaTek, OPPO, Google/Android, LG, OnePlus
VENDORS = {0x0E8D, 0x22D9, 0x18D1, 0x1004, 0x2A70}
INTERVAL = 0.08


def snapshot():
    try:
        devs = list(usb.core.find(find_all=True))
    except Exception:
        return None
    keys = set()
    for d in devs:
        if d.idVendor in VENDORS:
            keys.add("%04x:%04x@%s:%s" % (d.idVendor, d.idProduct, d.bus, d.address))
    return keys


def stamp():
    return datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]


def main():
    prev = snapshot()
    print(
        "[%s] start baseline=%s" % (stamp(), sorted(prev) if prev is not None else "ERR"),
        flush=True,
    )
    errs = 0
    while True:
        time.sleep(INTERVAL)
        cur = snapshot()
        if cur is None:
            errs += 1
            if errs == 1:
                print("[%s] enum error (transient), holding last state" % stamp(), flush=True)
            continue
        if errs:
            print("[%s] enum recovered after %d errors" % (stamp(), errs), flush=True)
            errs = 0
        if prev is None:
            prev = cur
            continue
        for k in sorted(cur - prev):
            print("[%s] + %s" % (stamp(), k), flush=True)
        for k in sorted(prev - cur):
            print("[%s] - %s" % (stamp(), k), flush=True)
        prev = cur


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
