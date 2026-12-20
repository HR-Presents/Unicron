#!/usr/bin/env python3

import argparse
import hashlib
import json
from pathlib import Path

from huggingface_hub import hf_hub_download
from huggingface_hub.constants import HF_HUB_CACHE

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "release/manifests/models.json"


def verify_file(path, entry):
    if not path.is_file():
        return False

    if path.stat().st_size != entry["size_bytes"]:
        return False

    with path.open("rb") as stream:
        digest = hashlib.file_digest(
            stream, "sha256"
        ).hexdigest()

    return digest == entry["sha256"]


def provision(verify_only):
    manifest = json.loads(MANIFEST.read_text())

    if manifest["schema_version"] != 1:
        raise RuntimeError("Unsupported model manifest")

    passed = 0
    failed = 0

    for model in manifest["models"]:
        repo = model["repository"]
        revision = model["revision"]

        print(f"\nMODEL: {repo}")
        print(f"REVISION: {revision}")

        snapshot = (
            Path(HF_HUB_CACHE)
            / ("models--" + repo.replace("/", "--"))
            / "snapshots"
            / revision
        )

        for entry in model["files"]:
            relative = Path(entry["path"])

            if relative.is_absolute() or ".." in relative.parts:
                raise RuntimeError("Invalid manifest path")

            path = snapshot / relative

            if verify_file(path, entry):
                print("[PASS]", relative)
                passed += 1
                continue

            if verify_only:
                print("[FAIL]", relative)
                failed += 1
                continue

            try:
                downloaded = Path(hf_hub_download(
                    repo_id=repo,
                    filename=entry["path"],
                    revision=revision,
                    force_download=path.exists()
                ))

                if not verify_file(downloaded, entry):
                    raise RuntimeError("Integrity mismatch")

                print("[DOWNLOADED]", relative)
                passed += 1

            except Exception as exc:
                print("[FAIL]", relative, type(exc).__name__)
                failed += 1

    for model in manifest["models"]:
        repo = model["repository"]
        revision = model["revision"]

        if repo == "cyankiwi/Qwen3.5-4B-AWQ-4bit":
            continue

        ref = (
            Path(HF_HUB_CACHE)
            / ("models--" + repo.replace("/", "--"))
            / "refs/main"
        )

        actual = (
            ref.read_text().strip()
            if ref.is_file()
            else None
        )

        if actual is None and not verify_only and failed == 0:
            ref.parent.mkdir(parents=True, exist_ok=True)

            try:
                with ref.open("x") as stream:
                    stream.write(revision)
            except FileExistsError:
                pass

            actual = ref.read_text().strip()

        if actual != revision:
            print("[FAIL] Model reference mismatch:", repo)
            print("Expected:", revision)
            print("Actual:", actual)
            failed += 1
        else:
            print("[PASS] Pinned reference:", repo)

    print("\nMODEL PROVISIONING RESULTS")
    print("Passed:", passed)
    print("Failed:", failed)

    if failed:
        raise SystemExit(1)

    print("[PASS] All model files verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--verify-only",
        action="store_true"
    )
    args = parser.parse_args()

    provision(args.verify_only)
