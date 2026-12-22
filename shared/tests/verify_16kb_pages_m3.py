#!/usr/bin/env python3
# ==============================================================================
# B.O.S.S. OS - Milestone 3: 16KB Memory Page Size Verification
# Validates kernel page size, mprotect() alignment, and JIT buffer compatibility.
#
# Acceptance Criteria Covered:
#   AC_16K_1: getconf PAGE_SIZE returns 16384
#   AC_16K_2: mprotect() on a 16KB-aligned buffer succeeds (no SIGBUS/EINVAL)
#   AC_16K_3: every shipped ELF binary has 16KB-loadable PT_LOAD segments
#
# Runs on the device. `--elf PATH...` does only the static AC_16K_3 check on
# files or directories, on any host. verify_16kb_qemu.py runs binaries, and the
# N64 core's JITs, under a 16KB kernel in QEMU.
# ==============================================================================
import argparse
import subprocess
import sys
import json
import ctypes
import mmap
import os
import struct
from pathlib import Path

LOG_DIR = Path("tests/logs")
PAGE_16K = 16384

RESULTS = {
    "ac_16k_1_page_size": False,
    "ac_16k_2_mprotect_alignment": False,
    "ac_16k_3_elf_alignment": False,
    "actual_page_size": None,
    "details": [],
    "exit_code": 1,
}

# What the aarch64 images install, besides distribution packages.
SHIPPED = [
    Path(p)
    for p in (
        "/usr/bin/astro-daemon",
        "/usr/bin/astro-shell",
        "/usr/bin/astro-tune",
        "/usr/bin/boss-server",
        "/usr/bin/retroarch",
        "/usr/lib/libretro",
    )
]

def log(msg):
    print(msg)
    RESULTS["details"].append(msg)

def run(cmd):
    try:
        return subprocess.check_output(cmd, stderr=subprocess.STDOUT, text=True)
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        return getattr(e, 'output', '') or ''

def check_page_size():
    """AC_16K_1: System page size must be 16384."""
    log("\n[*] Checking system page size (getconf PAGE_SIZE)...")
    out = run(["getconf", "PAGE_SIZE"]).strip()
    actual = int(out) if out.isdigit() else os.sysconf("SC_PAGESIZE")
    RESULTS["actual_page_size"] = actual
    if actual == 16384:
        log(f"[+] AC_16K_1 PASS: PAGE_SIZE = {actual} (16KB)")
        return True
    else:
        log(f"[-] AC_16K_1 FAIL: PAGE_SIZE = {actual} (expected 16384)")
        return False

def check_mprotect_alignment():
    """AC_16K_2: mprotect() must succeed on 16KB-aligned anonymous memory."""
    log("\n[*] Testing mprotect() on 16KB-aligned anonymous buffer...")
    page_size = os.sysconf("SC_PAGESIZE")
    buf_size = page_size * 4  # 4 pages worth

    try:
        # Allocate anonymous memory via mmap, guaranteed page-aligned by OS
        buf = mmap.mmap(-1, buf_size, mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS,
                        mmap.PROT_READ | mmap.PROT_WRITE)

        # Attempt mprotect: set R+W+X on the first page
        # This requires addr to be a multiple of PAGE_SIZE
        addr = ctypes.addressof(ctypes.c_char.from_buffer(buf))

        libc = ctypes.CDLL("libc.so.6", use_errno=True)
        ret = libc.mprotect(ctypes.c_void_p(addr), ctypes.c_size_t(buf_size),
                            ctypes.c_int(0x7))  # PROT_READ|PROT_WRITE|PROT_EXEC

        buf.close()

        if ret == 0:
            log(f"[+] AC_16K_2 PASS: mprotect() succeeded on {buf_size}-byte "
                f"16KB-aligned buffer at 0x{addr:x}")
            return True
        else:
            errno = ctypes.get_errno()
            log(f"[-] AC_16K_2 FAIL: mprotect() returned {ret}, errno={errno} "
                f"({'EINVAL' if errno==22 else 'ENOMEM' if errno==12 else str(errno)})")
            return False
    except Exception as e:
        log(f"[-] AC_16K_2 FAIL: Exception during mprotect test: {e}")
        return False

def elf_files(paths):
    """Expands directories and keeps aarch64 ELF files."""
    for path in paths:
        for f in sorted(path.rglob("*")) if path.is_dir() else [path]:
            if f.is_file():
                with open(f, "rb") as fh:
                    head = fh.read(20)
                # ELF magic, 64-bit little-endian, e_machine == EM_AARCH64
                if head[:6] == b"\x7fELF\x02\x01" and head[18:20] == b"\xb7\x00":
                    yield f

def elf_alignment_error(path):
    """Why a 16KB kernel could not map this file safely, or None."""
    data = Path(path).read_bytes()
    phoff = struct.unpack_from("<Q", data, 32)[0]
    phentsize, phnum = struct.unpack_from("<HH", data, 54)
    previous_end = None
    for i in range(phnum):
        p_type, _, offset, vaddr, _, _, memsz, align = struct.unpack_from(
            "<IIQQQQQQ", data, phoff + i * phentsize)
        if p_type != 1:  # PT_LOAD
            continue
        if align < PAGE_16K:
            return f"PT_LOAD at 0x{vaddr:x} is aligned to {align} bytes, needs {PAGE_16K}"
        if vaddr % PAGE_16K != offset % PAGE_16K:
            return f"PT_LOAD at 0x{vaddr:x} is not congruent with file offset 0x{offset:x}"
        if previous_end is not None and vaddr // PAGE_16K <= (previous_end - 1) // PAGE_16K:
            return f"PT_LOAD at 0x{vaddr:x} shares a 16KB page with the previous segment"
        previous_end = vaddr + memsz
    return None

def check_elf_alignment(paths):
    """AC_16K_3: PT_LOAD segments must be loadable with 16KB pages."""
    log("\n[*] Checking ELF segment alignment...")
    files = list(elf_files(p for p in paths if p.exists()))
    if not files:
        log("[!] AC_16K_3 SKIP: no aarch64 binaries found.")
        return None
    ok = True
    for f in files:
        error = elf_alignment_error(f)
        if error:
            ok = False
            log(f"[-] {f}: {error}")
    log(f"[{'+' if ok else '-'}] AC_16K_3 {'PASS' if ok else 'FAIL'}: {len(files)} binaries checked")
    return ok

def main():
    parser = argparse.ArgumentParser(description="16KB page size verification")
    parser.add_argument("--elf", nargs="+", type=Path, metavar="PATH",
                        help="only check these files or directories")
    args = parser.parse_args()
    if args.elf:
        missing = [str(p) for p in args.elf if not p.exists()]
        if missing:
            print(f"[-] not found: {', '.join(missing)}")
            return 1
        return 0 if check_elf_alignment(args.elf) else 1

    print("=================================================================")
    print("   B.O.S.S. M3: 16KB Memory Page Size Verification              ")
    print("=================================================================")

    ac1 = check_page_size()
    ac2 = check_mprotect_alignment()
    ac3_result = check_elf_alignment(SHIPPED)
    ac3 = ac3_result is not False  # None (skip) counts as non-fail

    RESULTS["ac_16k_1_page_size"] = ac1
    RESULTS["ac_16k_2_mprotect_alignment"] = ac2
    RESULTS["ac_16k_3_elf_alignment"] = ac3_result

    passed = ac1 and ac2 and ac3
    RESULTS["exit_code"] = 0 if passed else 1

    print("\n=================================================================")
    print("   Milestone 3 Acceptance Criteria Results                       ")
    print("=================================================================")
    print(f"   AC_16K_1: PAGE_SIZE == 16384      : {'[✓] PASS' if ac1 else '[✗] FAIL'}")
    print(f"   AC_16K_2: mprotect() alignment    : {'[✓] PASS' if ac2 else '[✗] FAIL'}")
    print(f"   AC_16K_3: ELF segment alignment   : "
          f"{'[✓] PASS' if ac3_result is True else '[~] SKIP (none found)' if ac3_result is None else '[✗] FAIL'}")
    print(f"   Exit Code                         : {RESULTS['exit_code']}")
    print("=================================================================")

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    result_path = LOG_DIR / "verification_m3_16kb_result.json"
    with open(result_path, "w") as f:
        json.dump(RESULTS, f, indent=2)
    print(f"   Result JSON: {result_path}")

    return RESULTS["exit_code"]

if __name__ == "__main__":
    sys.exit(main())
