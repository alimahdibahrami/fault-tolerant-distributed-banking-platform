#!/usr/bin/env python3
"""Fail closed before operating on the dedicated single-node Docker Minikube lab."""
import argparse,json,subprocess
PROFILE='banking-a3';K=['kubectl','--context',PROFILE]
def run(command):
 p=subprocess.run(command,capture_output=True,text=True,timeout=20)
 if p.returncode:raise RuntimeError('Scope check failed: '+p.stderr.strip())
 return json.loads(p.stdout) if p.stdout.strip() else None
def assert_scope(require_namespace=True):
 status=run(['minikube','-p',PROFILE,'status','-o','json'])
 if not all(status.get(k)=='Running' for k in ['Host','Kubelet','APIServer']) or status.get('Kubeconfig')!='Configured':
  raise RuntimeError('Dedicated Minikube profile is not running/configured')
 nodes=run(K+['get','nodes','-o','json'])['items']
 if len(nodes)!=1 or nodes[0]['metadata']['labels'].get('minikube.k8s.io/name')!=PROFILE:
  raise RuntimeError('Expected exactly one node labelled for banking-a3 Minikube')
 ns=run(K+['get','namespace',PROFILE,'-o','json']+([] if require_namespace else ['--ignore-not-found']))
 if ns is None and require_namespace:raise RuntimeError('Isolated namespace missing')
 if ns is not None and ns['metadata'].get('labels',{}).get('isolated-lab')!='true':raise RuntimeError('Namespace is not an isolated lab')
 return {'profile':PROFILE,'node_uid':nodes[0]['metadata']['uid'],'namespace_checked':require_namespace}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--allow-missing-namespace',action='store_true');args=p.parse_args()
 print(json.dumps(assert_scope(not args.allow_missing_namespace)))
