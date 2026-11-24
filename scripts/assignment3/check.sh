#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
python3 -m pytest tests -q
python3 scripts/assignment3/validate_manifests.py
for script_path in scripts/assignment3/*.sh; do bash -n "$script_path"; done
python3 -m compileall -q bank_platform scripts/assignment3
