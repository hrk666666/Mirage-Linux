#!/usr/bin/env bash
# Mirage Linux 一键构建脚本（Ubuntu 24.04 / Swift 6.3 实测通过）
# 用法: bash build.sh [MIRAGE_ROOT]
set -euo pipefail

ROOT=${1:-$(cd "$(dirname "$0")/.." && pwd)}
PATCH_DIR=$(cd "$(dirname "$0")" && pwd)

if ! command -v swift >/dev/null 2>&1; then
    if [ -x /opt/swift/usr/bin/swift ]; then
        export PATH="/opt/swift/usr/bin:$PATH"
    else
        echo "Swift 工具链未找到，请先安装 Swift 6.3" >&2
        exit 1
    fi
fi

echo "[1/7] 安装系统依赖"
if command -v apt-get >/dev/null 2>&1; then
    apt-get update -qq
    DEBIAN_FRONTEND=noninteractive apt-get install -y -qq \
        git make ninja-build meson pkg-config \
        libglib2.0-dev libpixman-1-dev libgtk-4-dev \
        xvfb xdotool imagemagick
fi

echo "[2/7] 获取源码"
if [ ! -f "$ROOT/README.md" ]; then
    git clone --depth 1 https://github.com/AstralSightStudios/Mirage.git "$ROOT"
fi
if [ ! -f "$ROOT/External/qemu-miwear/configure" ]; then
    # 上游 .gitmodules 指向 dp-1700-exp 分支
    git clone --depth 1 -b dp-1700-exp \
        https://github.com/AstralSightStudios/qemu-miwear.git \
        "$ROOT/External/qemu-miwear"
fi

echo "[3/7] 应用 Linux 补丁"
python3 "$PATCH_DIR/patch_build_qemu.py" "$ROOT/Scripts/build-qemu.sh"
export MIRAGE_NO_COMPANION=1

echo "[4/7] 编译 qemu-system-arm（arm-softmmu + TCG + VNC）"
QEMU_BUILD_DIR="$ROOT/.build/qemu-linux" bash "$ROOT/Scripts/build-qemu.sh"
mkdir -p "$ROOT/.build/qemu-linux/pc-bios"
cp -r "$ROOT/External/qemu-miwear/pc-bios/keymaps" \
      "$ROOT/.build/qemu-linux/pc-bios/keymaps"

echo "[5/7] 解析 Swift 依赖"
swift package --package-path "$ROOT" resolve

echo "[6/7] 裁剪 swift-cross-ui 的 Windows 模块 + 规避 waitUntilExit"
python3 "$PATCH_DIR/patch_scui.py" "$ROOT/.build/checkouts/swift-cross-ui/Package.swift"
python3 "$PATCH_DIR/patch_foundation_wait.py" "$ROOT"

echo "[7/7] 编译 Mirage GUI 与 miragectl"
swift build --package-path "$ROOT" -c debug
swift build --package-path "$ROOT" --product miragectl -c debug

echo "构建完成："
echo "  GUI:       $ROOT/.build/debug/Mirage"
echo "  CLI:       $ROOT/.build/x86_64-unknown-linux-gnu/debug/miragectl"
echo "  QEMU:      $ROOT/.build/qemu-linux/qemu-system-arm"
