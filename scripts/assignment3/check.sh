#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
python3 -m pytest tests -q
python3 scripts/assignment3/validate_manifests.py
bash -n scripts/assignment3/cluster.sh scripts/assignment3/publish.sh
python3 -m compileall -q bank_platform scripts/assignment3
