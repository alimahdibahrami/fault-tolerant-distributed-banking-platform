#!/usr/bin/env python3
"""Produce traceability without promoting local results to Kubernetes PASS."""
from pathlib import Path
import json,csv
R=Path(__file__).resolve().parents[2]
rows=[]
def add(requirement,path,command,result,evidence,status,limitations=''):
 rows.append(dict(requirement=requirement,implemented_path=path,test_command=command,actual_result=result,evidence_path=evidence,status=status,limitations=limitations))
for title,path in [('C01 Deployment / DNS / NodePort / storage','k8s/banking.yaml; common/shard_map.py; gateway/routing.py'),('C02 real standby / failover / persistent DB','k8s/banking.yaml Cluster db-a/db-b'),('C03 self-healing / process vs DB readiness','bank_platform/*/app.py; k8s/banking.yaml'),('C04 automatic scaling','k8s/banking.yaml HPA; experiments.py e05'),('C05 rolling update / rollback / inflight safety','k8s/banking.yaml; experiments.py e06'),('C06 ConfigMap / Secret / enforced policy / metrics','cluster.sh secrets; security.py; observability.py'),('C07 transaction correctness during failures','shard/storage.py; shard/twopc.py; coordinator/engine.py')]:
 add(title,path,'bash scripts/assignment3/cluster.sh up; python scripts/assignment3/experiments.py','Implementation prepared; live Kubernetes unavailable','evidence/w1/environment.json; evidence/assignment3/summary.json','BLOCKED_ENV','Local SQL and unit results are separate evidence, not cluster verification')
for e in json.loads((R/'evidence/assignment3/summary.json').read_text()):
 add(e['id'],'scripts/assignment3/experiments.py',f"python scripts/assignment3/experiments.py --only {e['id']}",e['reason'],f"evidence/assignment3/{e['id']}.json",e['status'])
for r in json.loads((R/'evidence/w1/local-postgres/results.json').read_text())['results']:
 add('LOCAL '+r['test'],'scripts/assignment3/local_lab.py','PG_BIN=... PG_SHARE=... python scripts/assignment3/local_lab.py',r.get('error','Assertions and real SQL state verified'),'evidence/w1/local-postgres/results.json',r['status'],'PostgreSQL 17.12 locally; Kubernetes operator not exercised')
add('Regression A2 + new tests','tests/','python -m pytest tests -q','270 passed; 1 third-party deprecation warning','evidence/w1/final-pytest.log','PASS')
add('CNPG structural schema','k8s/vendor/cnpg-1.27.4.yaml','python scripts/assignment3/validate_manifests.py','2 Cluster resources validated; 25 resources parsed','evidence/w1/manifest-validation.json','PASS','Offline, not admission webhook/runtime validation')
add('Docker image build','Dockerfile','bash scripts/assignment3/cluster.sh build','Docker binary/daemon unavailable','evidence/w1/environment.json','BLOCKED_ENV')
add('Docker Hub publication','scripts/assignment3/publish.sh','IMAGE_REF=authorized/name:immutable-tag bash scripts/assignment3/publish.sh','Not published; authorized registry session not provided','evidence/w1/environment.json','BLOCKED_EXTERNAL','No real remote image digest to report')
add('GitHub publication','local git branch + history bundle','git push <authorized-remote> feat/assignment3-kubernetes','No connected remote; local commits and bundle provided','evidence/w1/git-provenance.txt','BLOCKED_EXTERNAL')
add('Enforced NetworkPolicy','scripts/assignment3/security.py','python scripts/assignment3/security.py','NOT executed on cluster','evidence/w1/environment.json','BLOCKED_ENV')
add('Demo video','docs/assignment3/DEMO_FA.md','Follow timed script','Script delivered; no video recorded','docs/assignment3/DEMO_FA.md','NOT_RUN')
out=R/'docs/assignment3'
(out/'ACCEPTANCE_MATRIX.json').write_text(json.dumps(rows,indent=2))
with (out/'ACCEPTANCE_MATRIX.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
(out/'ACCEPTANCE_MATRIX.md').write_text('# W1 acceptance matrix\n\n| '+' | '.join(rows[0])+' |\n|'+ '|'.join(['---']*len(rows[0]))+'|\n'+'\n'.join('| '+' | '.join(str(v).replace('|','/').replace('\n',' ') for v in r.values())+' |' for r in rows)+'\n')
