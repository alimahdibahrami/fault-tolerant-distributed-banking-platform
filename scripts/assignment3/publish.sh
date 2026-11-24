#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
: "${IMAGE_REF:?Set an authorized Docker Hub owner/repository:immutable-tag}"
: "${VERIFIED_EVIDENCE_DIR:?Set the successful run directory containing run-summary.json, kubernetes/summary.json and security.json}"
case "$IMAGE_REF" in *:latest|*:w1|*:w2|banking-a3:*) echo 'Choose a remote repository and immutable tag' >&2; exit 2;; esac
case "$IMAGE_REF" in */*:*) ;; *) echo 'Expected owner/repository:immutable-tag' >&2; exit 2;; esac
verified_image=$(python3 - "$VERIFIED_EVIDENCE_DIR" <<'PY'
import sys
sys.path.insert(0,'scripts/assignment3')
from release_proof import publication_image
print(publication_image(sys.argv[1]))
PY
)
# Publish the exact tested local image. No rebuild, credential echo or implicit login.
docker image inspect "$verified_image" >/dev/null
docker tag "$verified_image" "$IMAGE_REF"
docker push "$IMAGE_REF"
docker image inspect --format '{{json .RepoDigests}}' "$IMAGE_REF"
echo 'Record the returned registry digest, then render BANK_IMAGE_REF=owner/repository@sha256:... and verify deployment.'
