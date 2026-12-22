#!/usr/bin/env bash
# Runs the workspace's own aarch64 tests under a 16 KiB-page kernel (QEMU).
#   run_16kb_suite.sh <astro_rt build dir> [extra verify_16kb_qemu.py args...]
# Env: CARGO_TARGET (e.g. aarch64-unknown-linux-gnu) when cross-compiling.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
RT_BUILD="${1:?usage: $0 <astro_rt build dir> [args...]}"
shift

# Page size is irrelevant to these, and they cannot pass in the guest: all but
# the last read repository files, and the last has a 150 ms limit that emulation
# misses. The normal `cargo test` step covers them.
SKIP=(
  generated_ts_matches_checked_in_proto_exactly
  test_r3_network_config_no_static_ip
  test_compute_sha256
  test_resolve_rom_path_finds_astro_roms
  test_file_delivery_streams_when_in_session_and_supports_range
  test_udp_node_announce_discovery_fast
)
skip_args="$(printf -- ',--skip,%s' "${SKIP[@]}")"

list="$(mktemp)"
trap 'rm -f "$list"' EXIT
cargo test --no-run --locked ${CARGO_TARGET:+--target "$CARGO_TARGET"} --message-format=json \
  -p beercade-shared -p beercade-hal -p astro-tune -p astro-daemon -p boss-server |
  python3 -c '
import json, sys
for line in sys.stdin:
    m = json.loads(line)
    if m.get("executable") and m["profile"]["test"]:
        print(m["executable"])' >"$list"
[[ -s "$list" ]] || { echo "no Rust test binaries found" >&2; exit 1; }

args=()
while read -r bin; do args+=(--run "$bin$skip_args"); done <"$list"
for bin in "$RT_BUILD"/astro_rt_*_test; do args+=(--run "$bin"); done
python3 -B shared/tests/verify_16kb_qemu.py "${args[@]}" "$@"
