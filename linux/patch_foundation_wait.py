#!/usr/bin/env python3
"""Linux 补丁：规避 Foundation.Process.waitUntilExit() 在 Linux 上永久阻塞。

现象（Swift 6.3 / Ubuntu 24.04）：子进程（qemu-system-arm --version 等）
已写出全部 stdout 并关闭管道，readDataToEndOfFile() 正常返回，但随后
waitUntilExit() 永不返回。Linux 上跳过该等待即可，进程实际已经退出。

用法: python3 patch_foundation_wait.py <Mirage 源码根目录>
"""
import pathlib
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: patch_foundation_wait.py <Mirage root>")

root = pathlib.Path(sys.argv[1])
files = [
    "Packages/MirageKit/Sources/MirageKit/Runtime/LaunchPlan.swift",
    "Packages/MirageKit/Sources/MirageKit/Runtime/DeviceSession.swift",
    "Packages/MirageKit/Sources/MirageKit/Library/FirmwareImporter.swift",
]

for rel in files:
    path = root / rel
    lines = path.read_text().splitlines(keepends=True)
    out = []
    changed = 0
    for line in lines:
        stripped = line.strip()
        if stripped == "p.waitUntilExit()":
            indent = line[: len(line) - len(line.lstrip())]
            out.extend([
                f"{indent}#if os(Linux)\n",
                f"{indent}// MIRAGE_LINUX_PATCHED: waitUntilExit() hangs after EOF on Linux\n",
                f"{indent}#else\n",
                line,
                f"{indent}#endif\n",
            ])
            changed += 1
        else:
            out.append(line)
    if changed:
        path.write_text("".join(out))
        print(f"patched {rel}: {changed} site(s)")
    else:
        print(f"skip {rel}: no matching call (already patched?)")
