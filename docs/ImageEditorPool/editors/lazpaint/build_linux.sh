#!/usr/bin/env bash
# LazPaint Linux 构建脚本（含宿主「完成/取消并返回」补丁）
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SRC="$ROOT/third_party/lazpaint"
UPSTREAM="https://github.com/bgrabitmap/lazpaint.git"
UPSTREAM_COMMIT="403763550f910cd60d13825820808a5731434e0f"

LAZARUS_DIR="${LAZARUS_DIR:-/home/user/lazarus_linux_root/usr/share/lazarus/4.2.0}"
LAZBUILD="${LAZBUILD:-$LAZARUS_DIR/lazbuild}"
FPC="${FPC:-/home/user/fpcinst/bin/fpc}"
export PATH="/home/user/lazbin:/home/user/fpcinst/bin:$PATH"

if [ ! -d "$SRC/.git" ]; then
  git clone --recurse-submodules "$UPSTREAM" "$SRC"
  git -C "$SRC" checkout "$UPSTREAM_COMMIT"
  git -C "$SRC" submodule update --init --recursive
fi

apply_patch_once() {
  local dir="$1" patch="$2"
  if git -C "$dir" apply --reverse --check "$patch" >/dev/null 2>&1; then
    echo "patch already applied: $(basename "$patch")"
  else
    git -C "$dir" apply --ignore-whitespace "$patch"
    echo "applied patch: $(basename "$patch")"
  fi
}

apply_patch_once "$SRC/use/bgracontrols" "$ROOT/patches/bgracontrols-fpc322-compat.patch"
apply_patch_once "$SRC" "$ROOT/patches/lazpaint-host-return.patch"

# 清理旧 PPU，确保 FPC 3.2.2 与 Lazarus 4.2.0 PPU 版本一致
find "$SRC/use/bgrabitmap" -name '*.ppu' -delete 2>/dev/null || true

"$LAZBUILD" --lazarusdir="$LAZARUS_DIR" --compiler="$FPC" \
  --build-mode=Release "$SRC/use/bgrabitmap/bgrabitmap/bgrabitmappack.lpk"
"$LAZBUILD" --lazarusdir="$LAZARUS_DIR" --compiler="$FPC" \
  --build-mode=Release "$SRC/use/bgracontrols/bgracontrols.lpk"
"$LAZBUILD" --lazarusdir="$LAZARUS_DIR" --compiler="$FPC" \
  --build-mode=Release "$SRC/lazpaintcontrols/lazpaintcontrols.lpk"
"$LAZBUILD" --lazarusdir="$LAZARUS_DIR" --compiler="$FPC" \
  --build-mode=Release "$SRC/lazpaint/lazpaint.lpi"

echo "Built: $SRC/lazpaint/release/bin/lazpaint"
