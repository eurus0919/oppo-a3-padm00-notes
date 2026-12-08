# OPPO A3 (2018 CN / PADM00) 硬件基线与 USB 启动模式实测笔记

中文 | [English](README_EN.md)

> **作者 / Authors**：Rowen & 苏念 (Sunian)  
> **日期 / Date**：2026-12-08  
> **相关笔记**：[OPPO A5 (PBAM00 / Snapdragon 450) 硬件基线与恢复通道实测笔记](https://github.com/eurus0919/oppo-a5-pbam00-notes)  
> **说明**：本文仅记录个人自有设备上的只读基线调查、物理按键与 USB 枚举实测结果及防卡死避坑笔记。已剔除设备唯一序列号、本机路径等隐私信息，**不包含**任何固件二进制文件、漏洞利用代码或安全校验绕过步骤。

---

## 仓库目录

| 路径 | 说明 |
| :--- | :--- |
| [README.md](README.md) | 中文硬件基线、USB 枚举与避坑实测笔记 |
| [README_EN.md](README_EN.md) | English version of this baseline & USB-enumeration report |
| [tools/usb_trace.py](tools/usb_trace.py) | Windows 下纯只读、非侵入式 80 ms 级 USB VID:PID 出现/消失时间线追踪脚本（MIT） |
| [tools/diag_com.py](tools/diag_com.py) | Windows 下纯只读 USB 与 COM 口驱动绑定观察脚本（MIT） |

---

## 1. 目标设备基线（实测）

| 项目 | 实测结果 |
| :--- | :--- |
| 机型 / 代号 | OPPO A3 (2018 国行版) / `PADM00` |
| SoC / 硬件平台 | MediaTek Helio P60 (`MT6771`, `ro.boot.hardware=mt6771`) |
| 系统与固件版本 | ColorOS 7 (Android 10, `QP1A.190711.020`) / `PADM00_11_F.26`（`incremental=2021050100`，编译于 2021-04-26） |
| 安全补丁级别 (SPL) | `2021-04-05` |
| Vendor Fingerprint | `OPPO/PADM00/PADM00:10/QP1A.190711.020/2021050100:user/release-keys` |
| 启动校验与安全状态 | `verifiedbootstate=green` · `ro.boot.flash.locked=1` · `ro.boot.veritymode=enforcing` · `ro.secure=1` · `ro.debuggable=0` · `sys.oem_unlock_allowed=0` |

---

## 2. 物理按键与重启入口实测

在国行 `PADM00_11_F.26`（Android 10）上逐项实测了关机按键组合与 ADB 重启命令：

| 入口方式 | 实测行为 | USB 表现 |
| :--- | :--- | :--- |
| 关机状态按住 `音量上` + 插线/开机 | 进入官方 Recovery | 无 MTK Preloader/BROM 端口 |
| 关机状态按住 `音量下` + 插线/开机 | 进入官方 Recovery | 无 MTK Preloader/BROM 端口 |
| 关机状态按住 `音量上 + 音量下` + 插线 | 进入工厂 **META 模式**（黑屏） | `22d9:0006`（Windows `usbser.sys` 绑定为 COM 口） |
| 关机后直接插 USB（不按任何键） | 进入充电（`charging`）界面 | 仅枚举 `0e8d:20ff`（HID），无 `0e8d:2000` |
| 正常开机执行 `adb reboot bootloader` | 命令返回 0 但设备未重启（`uptime` 不变） | 无变化 |
| 正常开机执行 `adb shell reboot bootloader` | 重启进入官方 Recovery（未进 Fastboot） | `18d1:d001`（Recovery `adbd`，`fastboot devices` 为空） |

---

## 3. 三个常见 USB VID:PID 误判实证

在排查国行 MediaTek OPPO 机型时，下面三个 USB 设备号最容易被社区文档或工具列表误判，本次均通过实测澄清：

1. **`22d9:0006` 是工厂 META 模式，不是标准 Preloader**  
   - 部分开源工具的 USB ID 列表将其标注为 `OPPO Preloader`，但在国行 `PADM00_11_F.26` 上，Windows 以 `usbser.sys` 绑定为 COM 口后，在 `115200` 波特率下被动读取即持续输出 ASCII 字符串 `READY`（`52 45 41 44 59 ...`），确认为工厂 **META 诊断模式**。
   - 窗口驻留时间不稳定（实测从约 2.6 秒到约 18 秒不等），随后常转为 `0e8d:20ff`。
2. **`0e8d:20ff` 是充电态 HID 设备，不是 Preloader / BROM**  
   - 实测其 USB 接口描述符为 `class=03 (HID)`、`interrupt` 端点（`maxpkt=4`），在关机插线进入 charging 时立即出现并常驻。
   - 使用 [tools/usb_trace.py](tools/usb_trace.py) 以 80 ms 间隔全程轮询证实：在正常冷插线充电及热重启（约 17.7 秒空窗）路径上，**全程未暴露标准 MediaTek Preloader（`0e8d:2000`）或 BROM（`0e8d:0003`）**。
3. **`18d1:d001` 是官方 Recovery 的 `adbd`，不是 Fastboot**  
   - 执行 `adb shell reboot bootloader` 后虽然会枚举 `18d1:d001`，但 `fastboot devices` 为空，且 `adb devices` 显示为 `unauthorized`（Recovery 环境无授权弹窗，仅用于官方恢复/升级通道）。

---

## 4. 防卡死与排查避坑笔记

1. **META 模式黑屏脱困法（已实测）**  
   进入 `22d9:0006` META 模式后屏幕会保持全黑、短按电源键无响应，容易误以为变砖。实测恢复方法：**先拔掉 USB 数据线 → 长按电源键约 15 秒强制关机 → 松手后仅按电源键开机（切勿碰到音量键）**。
2. **官方 Recovery 下如何正确关机/重启**  
   - 在官方 Recovery 界面中，**长按电源键无法直接关机**；应**短按电源键**呼出菜单，再选择「关机」或「重启」。
   - 若点完「重启」后又回到 Recovery，通常是手掌误触了音量键（本机音量上/下均直接触发 Recovery）。
3. **Recovery 里 ADB 显示 `unauthorized` 的原因**  
   在 Android 系统中点过的“允许 USB 调试”授权不会自动沿用到官方 Recovery 的 `adbd`，而 Recovery 界面无法弹出授权确认框；排查只读系统属性前务必先正常开机进入系统。
4. **Windows 下排查 USB 枚举的工程建议**  
   - 使用 [tools/usb_trace.py](tools/usb_trace.py) 做毫秒级非侵入追踪（仅枚举 VID/PID，不打开或抢占设备句柄），可先确认目标端口究竟有没有在启动瞬间出现，避免盲目重试；
   - Windows 控制台默认 GBK 代码页，Python 诊断脚本建议统一输出 ASCII 或将详细日志写入 UTF-8 文件。
5. **关于 Android 10（ColorOS 7）官方降级说明**  
   `PADM00_11_F.26` 的官方 Recovery 虽保留「本地升级」入口，但 ColorOS 7 升级校验通常拦截低版本包回退；本次保持设备原厂状态（`verifiedbootstate=green`、`ro.boot.flash.locked=1`，正常开机），未做任何分区写入。

---

## 5. License

- 文档笔记以 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 共享；
- [tools/usb_trace.py](tools/usb_trace.py) 与 [tools/diag_com.py](tools/diag_com.py) 以 MIT License 共享。
