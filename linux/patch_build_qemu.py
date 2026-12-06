#!/usr/bin/env python3
"""Linux 补丁：build-qemu.sh 使用 nproc 而非 macOS 的 sysctl hw.ncpu。

用法: python3 patch_build_qemu.py <Scripts/build-qemu.sh>
"""
import pathlib
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: patch_build_qemu.py <build-qemu.sh>")

path = pathlib.Path(sys.argv[1])
src = path.read_text()
if "MIRAGE_LINUX_PATCHED" in src:
    print("already patched:", path)
    raise SystemExit(0)

old = 'make -j"$(sysctl -n hw.ncpu)" qemu-system-arm'
new = '''# MIRAGE_LINUX_PATCHED: Linux uses nproc, macOS keeps sysctl
JOBS=${JOBS:-}
if [ -z "$JOBS" ]; then
    if command -v nproc >/dev/null 2>&1; then
        JOBS=$(nproc)
    else
        JOBS=$(sysctl -n hw.ncpu)
    fi
fi
make -j"$JOBS" qemu-system-arm'''
if old not in src:
    raise SystemExit("pattern not found; script may already be patched")
path.write_text(src.replace(old, new, 1))
print("patched:", path)
