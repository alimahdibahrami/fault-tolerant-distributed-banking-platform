#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
PROFILE=banking-a3
IMAGE_REF="${BANK_IMAGE_REF:-banking-a3:w2-e02gate}"
export KUBECONFIG="${KUBECONFIG:-$HOME/.kube/config}"
k() { kubectl --context "$PROFILE" "$@"; }
case "${1:-status}" in
 start)
  command -v minikube >/dev/null
  minikube start -p "$PROFILE" --driver=docker --kubernetes-version=v1.33.1 --cni=calico --cpus=4 --memory=8192 --disk-size=30g
  python3 scripts/assignment3/guard_scope.py --allow-missing-namespace
  minikube -p "$PROFILE" addons enable metrics-server
  k apply --server-side -f k8s/vendor/cnpg-1.27.4.yaml
  k -n cnpg-system rollout status deployment/cnpg-controller-manager --timeout=240s
  ;;
 build)
  python3 scripts/assignment3/guard_scope.py --allow-missing-namespace
  docker build -t "$IMAGE_REF" .
  docker image inspect --format '{{.Id}}' "$IMAGE_REF"
  minikube -p "$PROFILE" image load "$IMAGE_REF"
  ;;
 secrets)
  python3 scripts/assignment3/guard_scope.py --allow-missing-namespace
  if k -n banking-a3 get secret db-a-app >/dev/null 2>&1 || k -n banking-a3 get secret db-b-app >/dev/null 2>&1; then
   echo 'Credentials already exist; refusing implicit rotation. Repair missing Secret explicitly.' >&2; exit 2
  fi
  # Secrets only exist on API server and stdin. Never write passwords to disk/log.
  if k get namespace banking-a3 >/dev/null 2>&1; then
   LABEL=$(k get namespace banking-a3 -o jsonpath='{.metadata.labels.isolated-lab}')
   if [[ "$LABEL" != true ]]; then echo 'Existing namespace is not marked isolated-lab=true' >&2; exit 2; fi
  else
   python3 - <<'PY_NS' | kubectl --context banking-a3 create -f -
import json
print(json.dumps({'apiVersion':'v1','kind':'Namespace','metadata':{'name':'banking-a3','labels':{'assignment':'a3','isolated-lab':'true'}}}))
PY_NS
  fi
  python3 - <<'PY' | kubectl --context banking-a3 apply -f -
import base64,json,secrets
items=[]
for s in ['a','b']:
 items.append({'apiVersion':'v1','kind':'Secret','metadata':{'name':'db-'+s+'-app','namespace':'banking-a3'},'type':'kubernetes.io/basic-auth','data':{'username':base64.b64encode(b'bank').decode(),'password':base64.b64encode(secrets.token_urlsafe(32).encode()).decode()}})
print(json.dumps({'apiVersion':'v1','kind':'List','items':items}))
PY
  ;;
 ensure-secrets)
  python3 scripts/assignment3/guard_scope.py --allow-missing-namespace
  namespace=$(k get namespace banking-a3 --ignore-not-found -o name)
  if [[ -z "$namespace" ]]; then "$0" secrets; exit 0; fi
  names=$(k -n banking-a3 get secret db-a-app db-b-app --ignore-not-found -o name)
  case "$names" in
   "") "$0" secrets ;;
   *db-a-app*db-b-app*|*db-b-app*db-a-app*) : ;;
   *) echo 'Partial Secret state; restore the missing original Secret, do not rotate credentials' >&2; exit 2 ;;
  esac
  ;;
 deploy)
  python3 scripts/assignment3/guard_scope.py
  # Refuse to apply into an unmarked pre-existing namespace.
  LABEL=$(k get namespace banking-a3 -o jsonpath='{.metadata.labels.isolated-lab}')
  if [[ "$LABEL" != true ]]; then echo 'Namespace lacks isolated-lab=true; refusing deploy' >&2; exit 2; fi
  # Refuse to rotate existing credentials. Run secrets once, before first deploy.
  for s in a b; do k -n banking-a3 get secret "db-$s-app" >/dev/null; done
  python3 scripts/assignment3/render.py
  k apply --dry-run=server -f k8s/banking.yaml
  k apply -f k8s/banking.yaml
  for s in a b; do
   k -n banking-a3 wait --for=condition=Ready "cluster/db-$s" --timeout=600s
   k -n banking-a3 wait --for=condition=complete "job/migrate-$s" --timeout=300s
  done
  for d in shard-a shard-b coordinator gateway; do k -n banking-a3 rollout status "deployment/$d" --timeout=300s; done
  ;;
 up) "$0" start; "$0" build; "$0" ensure-secrets; "$0" deploy ;;
 status) k -n banking-a3 get pods,svc,deploy,hpa,pvc,clusters,jobs; k -n banking-a3 get endpointslices ;;
 access) k -n banking-a3 port-forward --address 127.0.0.1 svc/gateway-external 18081:8000 ;;
 down) minikube stop -p "$PROFILE" ;; # Retains cluster/PVC; no delete or down -v.
 *) echo 'usage: cluster.sh up|start|build|secrets|deploy|status|access|down' >&2; exit 2 ;;
esac
