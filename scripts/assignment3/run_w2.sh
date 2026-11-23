#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
export PATH="$PWD/.tools/bin:$PATH"
# Docker engine/Desktop must already be enabled by the host owner.
# Missing Kubernetes clients can be installed without sudo.
if command -v docker >/dev/null && { ! command -v kubectl >/dev/null || ! command -v minikube >/dev/null; }; then
 bash scripts/assignment3/install_client_tools.sh
fi
# Install only Python dependencies in a private project environment.
python3 -m venv .w2-venv
.w2-venv/bin/python -m pip install -r requirements-assignment3.txt
exec .w2-venv/bin/python scripts/assignment3/run_w2.py "$@"
