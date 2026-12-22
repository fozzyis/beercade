#!/usr/bin/env python3
"""Runs aarch64 binaries under a real 16 KiB-page kernel in QEMU.

Boots Debian's stock linux-image-arm64-16k (same page size as the Pi 5's
kernel_2712.img) with an initramfs holding page16k/guest_init.c as PID 1, the
given binaries and their shared libraries. Every ELF file is checked for
16 KiB-safe segments first.

  verify_16kb_qemu.py --run <binary>[,arg...] [--run ...] [--core <n64 core .so>]

--core also runs page16k/n64_core_smoke.c, which exercises the core's two JITs.
Needs qemu-system-aarch64 and an aarch64 C compiler. Works on arm64 hosts and,
with aarch64-linux-gnu-gcc, on x86_64. No root needed. The kernel is cached in
--cache; --kernel uses a local image instead.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import lzma
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

from verify_16kb_pages_m3 import elf_alignment_error, elf_files

HERE = Path(__file__).resolve().parent
MIRROR = "https://deb.debian.org/debian"
SUITE = "trixie"
META_PACKAGE = "linux-image-arm64-16k"
LIB_DIRS = [
    Path(p)
    for p in ("/lib/aarch64-linux-gnu", "/usr/lib/aarch64-linux-gnu", "/usr/aarch64-linux-gnu/lib")
]


def fetch(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=120) as r:
        return r.read()


def debian_kernel(cache: Path) -> Path:
    index = lzma.decompress(fetch(f"{MIRROR}/dists/{SUITE}/main/binary-arm64/Packages.xz")).decode()
    packages = {}
    for stanza in index.split("\n\n"):
        fields = dict(re.findall(r"^([A-Za-z0-9-]+): (.*)$", stanza, re.M))
        packages[fields.get("Package")] = fields
    name = packages[META_PACKAGE]["Depends"].split()[0]
    package = packages[name]
    image = cache / f"vmlinuz-{name}"
    if image.exists():
        return image
    print(f"[*] Downloading {name}")
    deb = fetch(f"{MIRROR}/{package['Filename']}")
    if hashlib.sha256(deb).hexdigest() != package["SHA256"]:
        raise SystemExit(f"checksum mismatch for {name}")
    # A .deb is an ar archive: 8-byte magic, then 60-byte headers + data.
    pos = 8
    while pos < len(deb):
        member, size = deb[pos : pos + 16].decode().strip(), int(deb[pos + 48 : pos + 58])
        data = deb[pos + 60 : pos + 60 + size]
        pos += 60 + size + (size & 1)
        if member.startswith("data.tar"):
            with tarfile.open(fileobj=io.BytesIO(data)) as tar:
                kernel = next(m for m in tar if "/boot/vmlinuz-" in m.name)
                cache.mkdir(parents=True, exist_ok=True)
                part = image.with_suffix(".part")
                part.write_bytes(tar.extractfile(kernel).read())
                part.rename(image)
                return image
    raise SystemExit(f"no kernel in {name}")


def needed_libs(elf: Path, readelf: str) -> list[str]:
    out = subprocess.run([readelf, "-dlW", str(elf)], capture_output=True, text=True, check=True).stdout
    return re.findall(r"\(NEEDED\).*\[(.+?)\]", out) + [
        Path(p).name for p in re.findall(r"program interpreter: (.+?)\]", out)
    ]


def cpio(entries: dict[str, tuple[int, bytes]]) -> bytes:
    """newc archive; entries map path -> (mode, data)."""
    out = bytearray()
    for ino, (name, (mode, data)) in enumerate([*entries.items(), ("TRAILER!!!", (0, b""))], 1):
        raw = name.encode() + b"\0"
        fields = (ino, mode, 0, 0, 1, 0, len(data), 0, 0, 0, 0, len(raw), 0)
        out += b"070701" + b"".join(b"%08X" % f for f in fields) + raw
        out += b"\0" * (-len(out) % 4) + data
        out += b"\0" * (-len(out) % 4)
    return bytes(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", action="append", default=[], metavar="BIN[,ARG...]")
    ap.add_argument("--core", type=Path, help="mupen64plus_next_libretro.so to smoke-test")
    ap.add_argument("--kernel", type=Path)
    ap.add_argument("--cache", type=Path, default=Path.home() / ".cache/beercade-16k")
    ap.add_argument("--log", type=Path, default=Path("out/qemu-serial-aarch64-16k.log"))
    ap.add_argument("--timeout", type=int, default=600)
    args = ap.parse_args()

    cross = "" if platform.machine() == "aarch64" else "aarch64-linux-gnu-"
    readelf = shutil.which(f"{cross}readelf") or "readelf"
    files: dict[str, Path] = {}
    tests: list[list[str]] = []

    with tempfile.TemporaryDirectory() as tmp:
        cc = [f"{cross}gcc", "-O2", "-Wall", "-Wextra", "-Werror", "-D_GNU_SOURCE"]
        init = Path(tmp) / "init"
        subprocess.run([*cc, "-static", "-o", init, HERE / "page16k/guest_init.c"], check=True)
        for spec in args.run:
            binary, *rest = spec.split(",")
            name = f"{len(tests):02d}-{Path(binary).name}"
            files[f"bin/{name}"] = Path(binary)
            tests.append([Path(binary).name, f"/bin/{name}", *rest])
        if args.core:
            smoke = Path(tmp) / "n64_core_smoke"
            subprocess.run([*cc, "-o", smoke, HERE / "page16k/n64_core_smoke.c", "-ldl"], check=True)
            files["bin/n64_core_smoke"] = smoke
            files["lib/n64_core.so"] = args.core
            tests.append(["n64_core_smoke", "/bin/n64_core_smoke", "/lib/n64_core.so"])

        queue = list(files.values())
        while queue:
            for lib in needed_libs(queue.pop(), readelf):
                if f"lib/{lib}" in files:
                    continue
                path = next((d / lib for d in LIB_DIRS if (d / lib).exists()), None)
                if path is None:
                    raise SystemExit(f"shared library not found: {lib}")
                files[f"lib/{lib}"] = path
                queue.append(path)

        bad = {p: e for p in elf_files(files.values()) if (e := elf_alignment_error(p))}
        for path, error in bad.items():
            print(f"[-] {path}: {error}")
        if bad:
            return 1
        print(f"[+] {len(files)} ELF files have 16 KiB-safe segments")

        entries = {d: (0o040755, b"") for d in ("bin", "lib", "dev")}
        entries["init"] = (0o100755, init.read_bytes())
        entries["tests.list"] = (0o100644, "".join("\t".join(t) + "\n" for t in tests).encode())
        for name, path in files.items():
            entries[name] = (0o100755, path.read_bytes())
        initrd = Path(tmp) / "initrd"
        initrd.write_bytes(cpio(entries))

        kernel = args.kernel or debian_kernel(args.cache)
        print(f"[*] Booting {kernel.name} with {len(tests)} tests")
        cmd = ["qemu-system-aarch64", "-M", "virt", "-cpu", "cortex-a76", "-accel", "tcg,thread=multi",
               "-smp", str(min(4, os.cpu_count() or 1)), "-m", "2048", "-nographic", "-no-reboot", "-nic", "none",
               "-kernel", kernel, "-initrd", initrd, "-append", "console=ttyAMA0 quiet panic=-1"]
        try:
            proc = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, timeout=args.timeout)
            console, note = proc.stdout, ""
        except subprocess.TimeoutExpired as e:
            console, note = e.stdout or b"", f"timed out after {args.timeout}s"

    text = console.decode(errors="replace").replace("\r", "")
    args.log.parent.mkdir(parents=True, exist_ok=True)
    args.log.write_text(text, encoding="utf-8")
    results = re.findall(r"@@(PASS|FAIL) (\S+) (.*)", text)
    for status, name, detail in results:
        print(f"[{'+' if status == 'PASS' else '-'}] {name}: {detail}")
    done = re.search(r"@@DONE failures=(\d+)", text)
    # Two page checks from guest_init.c, plus one result per test.
    ok = bool(done) and done.group(1) == "0" and len(results) == len(tests) + 2
    if not ok:
        print("\n".join(text.splitlines()[-60:]))
        print(f"[-] FAILED {note}")
    print(f"    console log: {args.log}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
