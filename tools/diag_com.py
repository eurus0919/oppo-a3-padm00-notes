# -*- coding: utf-8 -*-
"""Read-only USB & Windows COM port binding observer.

MIT License

Logs newly observed OPPO (0x22D9) and MediaTek (0x0E8D) USB VID:PIDs alongside
any corresponding Windows COM port enumerations.
"""
import sys
import time

try:
    sys.stdout.reconfigure(encoding="ascii", errors="backslashreplace")
except Exception:
    pass

import libusb_package
import usb.core
from serial.tools import list_ports

VENDORS = (0x22D9, 0x0E8D)


def main(duration_sec=300):
    be = libusb_package.get_libusb1_backend()
    t0 = time.monotonic()
    seen_usb = set()
    seen_com = set()
    print("diag start (%ds)" % duration_sec, flush=True)

    while time.monotonic() - t0 < duration_sec:
        try:
            for d in usb.core.find(find_all=True, backend=be):
                if d.idVendor in VENDORS:
                    k = (d.idVendor, d.idProduct)
                    if k not in seen_usb:
                        seen_usb.add(k)
                        print("[%6.1fs] USB  %04x:%04x" % (time.monotonic() - t0, k[0], k[1]), flush=True)
        except Exception:
            pass
        try:
            for p in list_ports.comports():
                k = (p.device, p.vid, p.pid)
                if k not in seen_com and p.vid in VENDORS:
                    seen_com.add(k)
                    print(
                        "[%6.1fs] COM  %s vid=%s pid=%s  %s"
                        % (
                            time.monotonic() - t0,
                            p.device,
                            ("%04x" % p.vid) if p.vid else "-",
                            ("%04x" % p.pid) if p.pid else "-",
                            p.description,
                        ),
                        flush=True,
                    )
        except Exception:
            pass
        time.sleep(0.12)

    print("--- diag summary ---")
    print("usb seen:", sorted(seen_usb))
    print("com seen:", sorted(seen_com))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
