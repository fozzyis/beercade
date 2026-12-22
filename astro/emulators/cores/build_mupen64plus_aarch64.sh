#!/usr/bin/env bash
# Builds the Mupen64Plus-Next libretro core for aarch64 cabinets (one binary for
# Pi 4, Pi 5 and RK3588, 4 KiB and 16 KiB kernels).
#   build_mupen64plus_aarch64.sh <destdir>
# Native on aarch64; elsewhere it cross-compiles with aarch64-linux-gnu-*.
# Needs git, make and the arm64 GLES3/EGL development files.
# Env: CACHE (clone directory), JOBS.
#
# The CPU dynarec has aligned its cache to the host page size since the
# 2026-09-18 core merge, so the old ALIGN(16384) patch is not needed; keep
# CORE_REV at or after it. patches/ fixes the same problem in ParaLLEl-RSP.
set -euo pipefail
DEST="${1:?usage: $0 <destdir>}"
CORE_URL=https://github.com/libretro/mupen64plus-libretro-nx.git
CORE_REV=8623e490a8773fcb6c10f424cebbdb0ac44e88ea
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CACHE="${CACHE:-/cache}/mupen64plus-next"

CROSS=
[[ "$(uname -m)" == aarch64 ]] || CROSS=aarch64-linux-gnu-

if [[ "$(git -C "$CACHE" rev-parse HEAD 2>/dev/null || true)" != "$CORE_REV" ]]; then
  rm -rf "$CACHE"
  git init -q "$CACHE"
  git -C "$CACHE" fetch -q --depth 1 "$CORE_URL" "$CORE_REV"
  git -C "$CACHE" -c core.autocrlf=false checkout -q FETCH_HEAD
fi
BUILD="$(mktemp -d)"
trap 'rm -rf "$BUILD"' EXIT
cp -a "$CACHE/." "$BUILD/"
cd "$BUILD"
for p in "$HERE"/patches/mupen64plus-next/*.patch; do
  echo "  patch $(basename "$p")"
  # Upstream mixes CRLF and LF files.
  git apply --ignore-whitespace "$p"
done

# rpi4_64 = Cortex-A72, the fleet's CPU floor. No LTO: it drops symbols that
# only the dynarec's .S files reference.
make -j"${JOBS:-$(nproc)}" platform=rpi4_64-mesa ARCH=aarch64 \
  CC="${CROSS}gcc" CXX="${CROSS}g++" AR="${CROSS}ar" \
  HAVE_PARALLEL_RSP=1 HAVE_THR_AL=1 LLE=1 >/dev/null
"${CROSS}strip" --strip-unneeded mupen64plus_next_libretro.so
install -Dm0644 mupen64plus_next_libretro.so "$DEST/usr/lib/libretro/mupen64plus_next_libretro.so"
ls -l "$DEST/usr/lib/libretro/mupen64plus_next_libretro.so"
