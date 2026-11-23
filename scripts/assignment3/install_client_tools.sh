#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
case "$(uname -m)" in x86_64) arch=amd64;; aarch64|arm64) arch=arm64;; *) echo 'Unsupported architecture' >&2; exit 2;; esac
mkdir -p .tools/bin
tool_stage=$(mktemp -d)
trap 'rm -rf "$tool_stage"' EXIT
fetch() {
 local url="$1" name="$2"
 curl -fsSL --retry 2 "$url" -o "$tool_stage/$name"
 curl -fsSL --retry 2 "$url.sha256" -o "$tool_stage/$name.sha256"
 local digest
 digest=$(awk '{print $1}' "$tool_stage/$name.sha256")
 echo "$digest  $tool_stage/$name" | sha256sum -c -
 install -m 0755 "$tool_stage/$name" ".tools/bin/$name"
}
# Reproducible lab versions matching W1, not a production upgrade recommendation.
fetch "https://dl.k8s.io/release/v1.33.1/bin/linux/$arch/kubectl" kubectl
fetch "https://github.com/kubernetes/minikube/releases/download/v1.36.0/minikube-linux-$arch" minikube
.tools/bin/kubectl version --client -o json
.tools/bin/minikube version
