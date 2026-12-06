#!/usr/bin/env python3
"""Linux 移植补丁：从 swift-cross-ui manifest 中彻底移除 Windows 模块。

上游 swift-cross-ui 把 swift-winui 声明为无条件依赖，SwiftPM 在 Linux 上
会编译 CWinRT / WindowsFoundation 等 Windows-only target，报
'wtypesbase.h file not found'。本补丁直接删除这些条目（只在 Linux 构建
中使用），并保留一个 WinUIBackend product 占位以满足 Mirage 的条件依赖。

用法: python3 patch_scui.py <path-to-swift-cross-ui/Package.swift>
"""
import pathlib
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: patch_scui.py <swift-cross-ui/Package.swift>")

path = pathlib.Path(sys.argv[1])
src = path.read_text()
if "MIRAGE_LINUX_PATCHED" in src:
    print("already patched:", path)
    raise SystemExit(0)


def replace_once(old: str, new: str) -> None:
    global src
    if old not in src:
        raise SystemExit("pattern not found:\n" + old)
    src = src.replace(old, new, 1)


# 1) WinUIBackend product 占位，指向 Linux 上可编译的空 target
replace_once(
    '        .library(name: "WinUIBackend", type: libraryType, targets: ["WinUIBackend"]),',
    '''        // MIRAGE_LINUX_PATCHED: placeholder for Mirage's conditional product dependency
        .library(name: "WinUIBackend", type: libraryType, targets: ["DummyBackend"]),''',
)

# 2) 删除 swift-winui 包依赖
replace_once(
    '''        .package(
            url: "https://github.com/moreSwift/swift-winui",
            .upToNextMinor(from: "0.2.2")
        ),
''',
    "        // MIRAGE_LINUX_PATCHED: swift-winui dependency removed\n",
)

# 3) defaultBackendDependencies 去掉 WinUIBackend
replace_once(
    "            .target(name: \"WinUIBackend\", condition: .when(platforms: [.windows])),\n",
    "            // MIRAGE_LINUX_PATCHED: WinUIBackend target removed\n",
)

# 4) 删除 WinUIBackend / WinUIInterop target 定义
replace_once(
    '''        .target(
            name: "WinUIBackend",
            dependencies: [
                "SwiftCrossUI",
                "WinUIInterop",
                .product(name: "WinUI", package: "swift-winui"),
                .product(name: "UWP", package: "swift-winui"),
                .product(name: "CWinRT", package: "swift-winui"),
                .product(name: "WinAppSDK", package: "swift-winui"),
                .product(name: "WindowsFoundation", package: "swift-winui"),
                .product(name: "Mutex", package: "swift-mutex"),
            ]
        ),
        .target(
            name: "WinUIInterop",
            dependencies: []
        ),
''',
    "        // MIRAGE_LINUX_PATCHED: Windows-only targets removed\n",
)

path.write_text(src)
print("patched:", path)
