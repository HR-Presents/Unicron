#!/usr/bin/env bash

set -euo pipefail
umask 077

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
MANIFESTS="$ROOT/release/manifests"

cd "$ROOT"

fail() {
    echo "[ERROR] $*" >&2
    exit 1
}

BACKEND_INDEX="${UNICRON_BACKEND_INDEX:-https://pypi.org/simple}"
INFERENCE_INDEX="${UNICRON_INFERENCE_INDEX:-https://pypi.org/simple}"

BACKEND_EXTRA="${UNICRON_BACKEND_EXTRA_INDEX:-}"
INFERENCE_EXTRA="${UNICRON_INFERENCE_EXTRA_INDEX:-}"
FLASHINFER_INDEX="${UNICRON_FLASHINFER_INDEX:-}"

install_environment() {
    local label="$1"
    local target="$2"
    local interpreter="$3"
    local requirements="$4"
    local index="$5"
    local extra="$6"
    local flash="$7"

    echo "===== $label ====="

    if [[ -d "$target" &&
          ! -f "$target/.unicron-installing" ]]; then

        test -x "$target/bin/python" ||
            fail "Existing environment is incomplete: $target"

        "$target/bin/python" -m pip check

        echo "[PASS] Existing environment preserved"
        return
    fi

    if [[ ! -d "$target" ]]; then
        uv venv --seed \
            --python "$interpreter" "$target"

        touch "$target/.unicron-installing"
    fi

    local args=(
        --python "$target/bin/python"
        --index-url "$index"
    )

    if [[ -n "$extra" ]]; then
        args+=(--extra-index-url "$extra")
    fi

    if [[ -n "$flash" ]]; then
        args+=(--extra-index-url "$flash")
    fi

    uv pip install \
        "${args[@]}" \
        --requirement "$requirements"

    "$target/bin/python" -m pip check

    rm -f "$target/.unicron-installing"

    echo "[PASS] $label installed"
}

install_environment \
    "Backend environment" \
    "$ROOT/.venv" \
    python3.14 \
    "$MANIFESTS/backend-requirements.txt" \
    "$BACKEND_INDEX" \
    "$BACKEND_EXTRA" \
    ""

install_environment \
    "Inference environment" \
    "$ROOT/.venv312" \
    python3.12 \
    "$MANIFESTS/inference-requirements.txt" \
    "$INFERENCE_INDEX" \
    "$INFERENCE_EXTRA" \
    "$FLASHINFER_INDEX"

echo "[PASS] Dependency provisioning completed"
