# Mirage（Linux 移植版）

> **Fork 声明**
> 本仓库是 [AstralSightStudios/Mirage](https://github.com/AstralSightStudios/Mirage) 的 **Linux 移植分支**，由 `hrk666666` 维护。
> 原项目版权归 AstralSight Studios 所有，采用 **AGPL-3.0** 许可证；本分支继承同一许可证，完整许可证文本见 [LICENSE](LICENSE)。
> 相对上游的全部改动逐项列在 [修改清单](#修改清单相对上游)。上游原始说明保留在 [上游说明](#上游说明)。

**Mirage** 是专为 **qemu-miwear** 设计的模拟器管理器与调试工作台。参考 Xcode **Devices & Simulators** 的交互范式，把固件导入、镜像构建、模拟运行、外设交互、应用安装与 NSH 调试汇聚到单一界面。本分支在 Ubuntu 24.04 / Swift 6.3 / GTK 4 上完成了实测跑通。

---

## Linux 实测结果

测试环境：Ubuntu 24.04.5、Swift 6.3、GTK 4.14.5、QEMU 11.1.2（qemu-miwear `dp-1700-exp`）。

| 项目 | 结果 |
|---|---|
| `qemu-system-arm` 编译 | 通过，识别 9 个 profile：p67 / q66 / n66 / o66 / n67 / p65 / q65 / q63 / r62 |
| Mirage GTK GUI | Xvfb 中启动，设备列表、Inspector、模拟屏幕正常渲染 |
| `miragectl` | `qemu` / `profiles` / `firmware import` / `create` / `boot` / `list` / `screenshot` / `shutdown` 全部可用 |
| 真实固件启动 | 导入 `miwear.watch.q66u_v4.100.179`（Xiaomi Smart Band 11），创建 `band11` 并启动，屏幕进入首次开机的语言选择界面 |
| NSH | `boot` 后 shell task 启动；停在语言选择界面时提示符不可用，属于设备状态而非移植问题 |

验证截图：[GUI + Inspector](linux/verification-gui.png)、[设备原始画面](linux/device-raw.png)。

## Linux 构建

一键脚本：

```bash
bash linux/build.sh
```

脚本按 7 步执行：安装依赖 → 拉取源码与 qemu-miwear → 应用补丁 → 编译 QEMU → Swift 依赖解析 → 应用 Swift 补丁 → 编译 GUI/CLI。三个补丁均幂等。

若 GitHub 直连出现 502 或超时，可配置 URL 重写：

```bash
git config --global url."https://ghfast.top/https://github.com/".insteadOf "https://github.com/"
```

手动构建、运行命令与排错细节见 [linux/README.md](linux/README.md)。

## 修改清单（相对上游）

| 文件 | 修改内容 | 日期 / 作者 |
|---|---|---|
| `Scripts/build-qemu.sh` | 用 `nproc` 替代 macOS 的 `sysctl -n hw.ncpu` | 2026-12-06 / hrk666666 |
| `Packages/MirageKit/Sources/MirageKit/Runtime/LaunchPlan.swift` | Linux 下跳过 `Process.waitUntilExit()` | 2026-12-06 / hrk666666 |
| `Packages/MirageKit/Sources/MirageKit/Runtime/DeviceSession.swift` | 同上 | 2026-12-06 / hrk666666 |
| `Packages/MirageKit/Sources/MirageKit/Library/FirmwareImporter.swift` | 同上 | 2026-12-06 / hrk666666 |
| `linux/patch_build_qemu.py` | 新增：自动应用上述构建脚本改动 | 2026-12-06 / hrk666666 |
| `linux/patch_foundation_wait.py` | 新增：自动应用上述 Swift 改动 | 2026-12-06 / hrk666666 |
| `linux/patch_scui.py` | 新增：从依赖 `swift-cross-ui` 的 manifest 中移除 Windows-only 模块 | 2026-12-06 / hrk666666 |
| `linux/build.sh` | 新增：Linux 一键构建脚本 | 2026-12-06 / hrk666666 |
| `README.md` | 新增 Fork 声明、Linux 章节、本清单 | 2026-12-06 / hrk666666 |

上述被修改的源码文件均在文件头带有 `MIRAGE_LINUX_PATCHED` 标注。`Package.resolved`、`LICENSE`、`.gitmodules` 及其他上游文件保持原样。

`linux/patch_scui.py` 修改的是 SwiftPM 依赖缓存中的 `swift-cross-ui/Package.swift`，不随本仓库分发；每次构建时由脚本应用。原因是该依赖无条件引用 `swift-winui`，SwiftPM 在 Linux 上会编译 `CWinRT` / `WindowsFoundation` 并报 `wtypesbase.h not found`。

## 已知限制

- 蓝牙伴侣桥未编译（`MIRAGE_NO_COMPANION=1`），Inspector 显示端口但无真实设备后端。
- GTK4 版是 SwiftCrossUI 精简 UI，与 macOS SwiftUI 版是两套代码，功能覆盖率约 60–70%。
- 跳过 `waitUntilExit()` 会让 GUI 长期运行时每次查 QEMU 信息留下一个僵尸进程，`terminationStatus` 不可靠。
- 无头环境需要 `GDK_BACKEND=x11` + Xvfb；libEGL 的 DRI3 警告可忽略。

---

## 上游说明

### 设备 Profile

- 内置预设：Xiaomi Watch S5、Smart Band 9 / 10 / 11、Smart Band 9 Pro / 10 Pro
- 支持自定义 Profile：屏幕分辨率、圆角、芯片架构、按键映射与闪存分区布局

### macOS 构建（上游原始流程）

环境：macOS 14.0+（推荐 15+）、Xcode 16+、Rust 1.80+，以及 `brew install xcodegen glib pixman meson ninja pkgconf`。

```bash
git submodule update --init --recursive
make qemu
xcodegen generate
xcodebuild -project Mirage.xcodeproj -scheme Mirage -configuration Debug build
open .build-xcode/Build/Products/Debug/Mirage.app
swift run --package-path Packages/MirageKit miragectl --help
```

### Windows 构建（上游原始流程）

需要 Swift 6.3、MSVC Build Tools、Windows SDK 和 Rust。在 VS Developer PowerShell 中构建：

```powershell
.\Scripts\build-companion-core.ps1
.\Scripts\build-windows.ps1 -c release
```

companion core 使用同级 `AstroBox-NG` 的组件源码，路径见 `AstroBoxBridge/Cargo.toml`。Windows 构建脚本自动应用 `Scripts/Patches/` 中的 WinUI 补丁；运行需安装 Windows App Runtime 1.5，Win10 实机验证仍待完成。

---

## 许可证

Mirage 项目遵循 **AGPL-3.0** 许可证。引用的 QEMU 与 LittleFS 遵循各自的开源许可证（**GPL-2.0** / **BSD-3-Clause**）。本分支的新增文件同样以 AGPL-3.0 授权。

QEMU 源码不随本仓库分发，通过 `.gitmodules` 引用上游 [qemu-miwear](https://github.com/AstralSightStudios/qemu-miwear) 仓库；构建脚本会自动拉取。若将本分支的代码用于网络服务，AGPL-3.0 第 13 条要求向服务使用者提供对应源代码。
