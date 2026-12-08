# OPPO A3 (2018 CN / PADM00) Hardware Baseline & USB Boot-Mode Notes

[中文](README.md) | English

> **Authors**: Rowen & 苏念 (Sunian)  
> **Date**: 2026-12-08  
> **Related**: [OPPO A5 (PBAM00 / Snapdragon 450) Hardware Baseline & Recovery-Path Notes](https://github.com/eurus0919/oppo-a5-pbam00-notes)  
> **Scope**: Read-only hardware/firmware baseline measurements, physical key-combo and USB enumeration findings, and troubleshooting notes recorded on a personally owned device. Device-unique serials and local paths have been redacted. This repository contains **no** firmware binaries, exploit code, or security-bypass instructions.

---

## Repository Contents

| Path | Description |
| :--- | :--- |
| [README.md](README.md) | Chinese baseline report, USB enumeration & troubleshooting notes |
| [README_EN.md](README_EN.md) | English baseline report, USB enumeration & troubleshooting notes |
| [tools/usb_trace.py](tools/usb_trace.py) | Non-invasive 80 ms timestamped USB VID:PID presence tracer for Windows (MIT) |
| [tools/diag_com.py](tools/diag_com.py) | Read-only USB & Windows COM port binding observer (MIT) |

---

## 1. Verified Device Baseline

| Item | Verified Value |
| :--- | :--- |
| Model / Code | OPPO A3 (2018 CN) / `PADM00` |
| SoC / Hardware | MediaTek Helio P60 (`MT6771`, `ro.boot.hardware=mt6771`) |
| OS / Firmware | ColorOS 7 (Android 10, `QP1A.190711.020`) / `PADM00_11_F.26` (`incremental=2021050100`, built 2021-04-26) |
| Security Patch Level (SPL) | `2021-04-05` |
| Vendor Fingerprint | `OPPO/PADM00/PADM00:10/QP1A.190711.020/2021050100:user/release-keys` |
| Verified Boot & Security | `verifiedbootstate=green` · `ro.boot.flash.locked=1` · `ro.boot.veritymode=enforcing` · `ro.secure=1` · `ro.debuggable=0` · `sys.oem_unlock_allowed=0` |

---

## 2. Verified Key Combos & Reboot Paths

Tested on stock CN `PADM00_11_F.26` (Android 10):

| Trigger | Observed Result | USB Enumeration |
| :--- | :--- | :--- |
| Powered-off `Volume Up` + USB / Power | Boots into stock Recovery | No MTK Preloader/BROM port |
| Powered-off `Volume Down` + USB / Power | Boots into stock Recovery | No MTK Preloader/BROM port |
| Powered-off `Volume Up + Volume Down` + USB | Enters factory **META mode** (black screen) | `22d9:0006` (bound as COM port via Windows `usbser.sys`) |
| Powered-off + USB (no keys pressed) | Enters `charging` screen | `0e8d:20ff` (HID) only; no `0e8d:2000` |
| Running Android `adb reboot bootloader` | Exits with code 0 without rebooting (`uptime` unchanged) | Unchanged |
| Running Android `adb shell reboot bootloader` | Reboots into stock Recovery (no Fastboot) | `18d1:d001` (Recovery `adbd`; `fastboot devices` is empty) |

---

## 3. Clarifying Three Commonly Misidentified USB VID:PIDs

During read-only USB observation on CN `PADM00_11_F.26`, three USB IDs frequently misidentified in community notes were verified:

1. **`22d9:0006` Is Factory META Mode, Not Standard Preloader**  
   - Some open-source USB ID tables label `22d9:0006` as an OPPO Preloader port. On CN `PADM00_11_F.26`, opening the Windows `usbser.sys` COM port at `115200` baud passively yields a continuous ASCII `READY` stream (`52 45 41 44 59 ...`), confirming factory **META diagnostic mode**.
   - Its enumeration window varies widely (~2.6 s to ~18 s observed) before transitioning to `0e8d:20ff`.
2. **`0e8d:20ff` Is a Charging-State HID Device, Not Preloader / BROM**  
   - Its USB descriptor reports `class=03 (HID)` with an `interrupt` endpoint (`maxpkt=4`), appearing immediately and remaining present during powered-off USB charging.
   - Continuous 80 ms polling via [tools/usb_trace.py](tools/usb_trace.py) confirmed that neither powered-off USB insertion nor warm reboot (~17.7 s gap) exposes standard MediaTek Preloader (`0e8d:2000`) or BROM (`0e8d:0003`).
3. **`18d1:d001` Is Stock Recovery `adbd`, Not Fastboot**  
   - After `adb shell reboot bootloader`, the device enumerates `18d1:d001`, but `fastboot devices` remains empty and `adb devices` reports `unauthorized` (stock Recovery does not display a USB debugging authorization prompt).

---

## 4. Troubleshooting & Brick-Prevention Notes

1. **Exiting a Black-Screen META State (Verified)**  
   In `22d9:0006` META mode, the screen stays completely black and short Power presses do nothing. Verified recovery sequence: **unplug USB -> hold Power for ~15 seconds -> release, then press Power alone to boot (avoid touching Volume keys)**.
2. **Powering Off / Rebooting from Stock Recovery**  
   - Holding Power does not power off from stock Recovery; use a **short Power press** to open the menu and select Power Off / Reboot.
   - If selecting Reboot loops back into Recovery, check that neither Volume key was brushed (both Volume Up and Volume Down act as Recovery shortcuts on this firmware).
3. **Why ADB Shows `unauthorized` in Recovery**  
   ADB authorization granted inside Android OS does not automatically carry over to stock Recovery's `adbd`, and Recovery has no UI prompt to approve keys. Boot into normal Android first before collecting read-only `adb` properties.
4. **Windows USB Tracing Tips**  
   - Use [tools/usb_trace.py](tools/usb_trace.py) for non-invasive millisecond-level VID:PID timeline logging (never opens or claims a handle) to verify whether a target USB mode actually appears during boot;
   - Keep Windows console stdout strictly ASCII (or write UTF-8 log files) to avoid legacy code-page (`GBK`) encoding crashes in Python.
5. **Final State**  
   The device remains in unmodified stock state (`verifiedbootstate=green`, `ro.boot.flash.locked=1`, booting normally), with zero partition writes performed.

---

## 5. License

- Documentation is shared under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- [tools/usb_trace.py](tools/usb_trace.py) and [tools/diag_com.py](tools/diag_com.py) are licensed under the MIT License.
