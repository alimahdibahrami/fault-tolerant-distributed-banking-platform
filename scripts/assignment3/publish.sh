#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
: "${IMAGE_REF:?Set IMAGE_REF to your authorized Docker Hub name plus immutable tag}"
case "$IMAGE_REF" in *:latest|*:w1) echo 'Choose an immutable release tag' >&2; exit 2;; esac
# Use docker login interactively or an existing credential helper; never put token here.
docker build -t "$IMAGE_REF" .
docker push "$IMAGE_REF"
docker inspect --format '{{json .RepoDigests}}' "$IMAGE_REF"
echo 'Use the returned digest to set all four deployment images; retain the local W1 image for rollback.'
