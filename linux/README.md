# Mirage Linux 移植（已实测跑通）

测试环境：Ubuntu 24.04.5、Swift 6.3、GTK 4.14.5、QEMU 11.1.2（qemu-miwear `dp-1700-exp`）。

## 实测结果

| 项目 | 结果 |
|---|---|
| `qemu-system-arm` 编译 | 通过，9 个设备 profile：p67 / q66 / n66 / o66 / n67 / p65 / q65 / q63 / r62 |
| Mirage GTK GUI | 在 Xvfb 中启动，设备列表、Inspector、模拟屏幕正常渲染 |
| `miragectl` | `qemu` / `profiles` / `firmware import` / `create` / `boot` / `list` / `screenshot` / `shutdown` 全部可用 |
| 真实固件启动 | 导入 `miwear.watch.q66u_v4.100.179`（Xiaomi Smart Band 11，HyperOS 4.100.179），创建 `band11` 并启动，屏幕进入语言选择界面 |
| NSH | `boot` 后 shell task 启动；设备停在首次开机语言选择界面时 NSH 提示符不可用，属于设备状态而非移植问题 |

验证截图：`verification-gui.png`（GUI + 运行中的设备 + Inspector）、`device-raw.png`（早期黑屏帧）。

## 构建

```bash
bash build.sh            # 默认构建脚本所在仓库
bash build.sh /path/to/Mirage   # 也可指定上游源码目录
```

脚本按 7 步执行：装依赖 → 拉源码与 qemu-miwear → 打补丁 → 编 QEMU → Swift 依赖解析 → 打 Swift 补丁 → 编译 GUI/CLI。

如果 GitHub 直连不稳定（502 / 超时），先配置 git URL 重写：

```bash
git config --global url."https://ghfast.top/https://github.com/".insteadOf "https://github.com/"
```

## 三个必要补丁

| 补丁 | 文件 | 原因 |
|---|---|---|
| `patch_build_qemu.py` | `Scripts/build-qemu.sh` | 原脚本用 macOS 的 `sysctl -n hw.ncpu`，Linux 上改用 `nproc` |
| `patch_scui.py` | `.build/checkouts/swift-cross-ui/Package.swift` | swift-cross-ui 无条件依赖 swift-winui，SwiftPM 在 Linux 上会编译 `CWinRT` / `WindowsFoundation`，报 `wtypesbase.h not found`。补丁删除 Windows 依赖与 target，保留 `WinUIBackend` product 占位以满足 Mirage 的条件依赖 |
| `patch_foundation_wait.py` | MirageKit 中 3 个 Swift 文件 | Swift 6.3 / Linux 上 `Process.waitUntilExit()` 在读到 stdout EOF 后永久阻塞（已用最小复现确认）；Linux 下跳过等待，QEMU 进程实际已退出 |

补丁都是幂等的，可重复运行。

## 运行

```bash
ROOT=/path/to/Mirage   # 改为实际仓库根目录
export MIRAGE_NO_COMPANION=1
export MIRAGE_QEMU=$ROOT/.build/qemu-linux/qemu-system-arm

# 无头环境
xvfb-run -a -s "-screen 0 1600x1000x24" \
  env GDK_BACKEND=x11 XDG_RUNTIME_DIR=/tmp/runtime-root \
  $ROOT/.build/debug/Mirage

# CLI
C=$ROOT/.build/x86_64-unknown-linux-gnu/debug/miragectl
$C qemu
$C firmware import <product>_v<version>_full_<hash>.bin   # 文件名格式必须匹配
$C create myband --firmware <firmware-id> --profile q66 --unbound
$C boot myband
$C screenshot myband /tmp/screen.png
$C shutdown myband
```

固件来源：[MiWearFirmwareArchives](https://github.com/AstralSightStudios/MiWearFirmwareArchives)。导入时 Spring 包文件名必须严格是 `<product>_v<version>_full_<hash>.bin`，否则无法识别产品。

## 已知限制

- **无蓝牙伴侣桥**：`MIRAGE_NO_COMPANION=1` 下不编译 Rust companion core，Inspector 仍显示蓝牙地址和 TCP 桥接端口，但没有真实设备侧后端。
- **GUI 是 SwiftCrossUI 精简版**：与 macOS SwiftUI 版是两套代码，布局更紧凑（左侧工具栏文字有挤压），功能覆盖率约 60–70%。
- **跳过 `waitUntilExit()` 的副作用**：短命 CLI 无影响；GUI 长期运行时每次查询 QEMU 版本/board 会留下一个僵尸进程，且 `terminationStatus` 不可靠。
- **GTK4 需要 X11 或 Wayland**：无头环境必须 `GDK_BACKEND=x11` + Xvfb；libEGL 的 DRI3 警告可忽略。
- **固件启动后首次进入语言选择界面**，需先完成初始化才能用 NSH 交互。
