#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
: "${IMAGE_REF:?Set an authorized Docker Hub owner/repository:immutable-tag}"
: "${VERIFIED_EVIDENCE_DIR:?Set the successful run directory containing run-summary.json, kubernetes/summary.json and security.json}"
case "$IMAGE_REF" in *:latest|*:w1|*:w2|banking-a3:*) echo 'Choose a remote repository and immutable tag' >&2; exit 2;; esac
case "$IMAGE_REF" in */*:*) ;; *) echo 'Expected owner/repository:immutable-tag' >&2; exit 2;; esac
verified_image=$(python3 - "$VERIFIED_EVIDENCE_DIR" <<'PY'
import json,sys
from pathlib import Path
p=Path(sys.argv[1]);r=json.loads((p/'run-summary.json').read_text())
assert r['status']=='PASS_LIVE' and r.get('publish_source_image_id'),'No verified locally built image ID'
e=json.loads((p/'kubernetes/summary.json').read_text())
assert {x['id'] for x in e}=={f'E{i:02}' for i in range(1,8)} and all(x['status']=='PASS_LIVE' for x in e)
assert json.loads((p/'security.json').read_text())['status']=='PASS_LIVE'
print(r['publish_source_image_id'])
PY
)
# Publish the exact tested local image. No rebuild, credential echo or implicit login.
docker image inspect "$verified_image" >/dev/null
docker tag "$verified_image" "$IMAGE_REF"
docker push "$IMAGE_REF"
docker image inspect --format '{{json .RepoDigests}}' "$IMAGE_REF"
echo 'Record the returned registry digest, then render BANK_IMAGE_REF=owner/repository@sha256:... and verify deployment.'
