#!/usr/bin/env bash

set -euo pipefail

PASS=0
FAIL=0

check() {
    local label="$1"
    shift

    if "$@" >/dev/null 2>&1; then
        echo "[PASS] $label"
        PASS=$((PASS + 1))
    else
        echo "[FAIL] $label"
        FAIL=$((FAIL + 1))
    fi
}

echo "UNICRON INSTALLATION PREFLIGHT"
echo "=============================="

check "Linux operating system" \
    test "$(uname -s)" = Linux

check "x86_64 architecture" \
    test "$(uname -m)" = x86_64

check "WSL2 environment" \
    grep -qi microsoft-standard-WSL2 /proc/version

check "Ubuntu 26.04 reference platform" \
    grep -q '^VERSION_ID="26.04"$' /etc/os-release

for tool in git curl uv node npm \
    python3.12 python3.14 ffmpeg espeak-ng \
    nvidia-smi flock setsid ss; do

    check "$tool available" command -v "$tool"
done

check "NVIDIA driver operational" nvidia-smi

check "Minimum GPU memory" bash -c '
    nvidia-smi --query-gpu=memory.total \
    --format=csv,noheader,nounits |
    awk "\$1 >= 8000 {ok=1} END {exit !ok}"
'

check "Minimum free storage: 60 GiB" bash -c '
    df -PB1 "$HOME" |
    awk "NR==2 && \$4 >= 64424509440 {ok=1}
    END {exit !ok}"
'

check "Minimum system memory: 16 GiB" \
    awk '/MemTotal/ {
        exit !($2 >= 16777216)
    }' /proc/meminfo

echo
echo "PREFLIGHT RESULTS"
echo "Passed: $PASS"
echo "Failed: $FAIL"

if (( FAIL > 0 )); then
    exit 1
fi

echo "[PASS] Installation preflight completed"
