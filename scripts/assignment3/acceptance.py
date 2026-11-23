#!/usr/bin/env python3
"""W2 traceability. Live acceptance is never inferred from unit/local SQL results."""
import csv,json,re
from pathlib import Path
R=Path(__file__).resolve().parents[2];E=R/'evidence/w2';D=R/'docs/assignment3'
count=int(re.search(r'(\d+) passed',(E/'final-pytest.log').read_text()).group(1))
rows=[]
def add(id,requirement,path,command,status,evidence,notes=''):
 rows.append(dict(id=id,requirement=requirement,implemented_path=path,test_command=command,status=status,evidence_path=evidence,limitations=notes))
requirements=[('C01','Deployment / DNS / NodePort / Storage','k8s/banking.yaml; scripts/assignment3/cluster.sh'),('C02','Persistent primary / standby / safe failover','k8s/banking.yaml; experiments.py e02'),('C03','Self-healing / process and banking readiness','bank_platform/*/app.py'),('C04','Automatic HPA scaling under financial load','experiments.py e05; k8s/banking.yaml'),('C05','Rolling update / broken readiness / rollback','experiments.py e06'),('C06','Config / Secret / enforced policy / duration and state metrics','security.py; common/observability.py'),('C07','Correct financial effects through failures','shard/storage.py; shard/twopc.py; coordinator/engine.py')]
for id,name,path in requirements:
 add(id,name,path,'bash scripts/assignment3/run_w2.sh','BLOCKED_ENV','evidence/w2/runtime-after-install.json; evidence/w2/docker-daemon-attempt.json','No running Kubernetes cluster. Local checks do not satisfy this gate.')
for x in json.loads((E/'kubernetes-final/summary.json').read_text()):
 add(x['id'],x['id']+' Kubernetes mandatory experiment','scripts/assignment3/experiments.py',f"python scripts/assignment3/experiments.py --only {x['id']}",x['status'],f"evidence/w2/kubernetes-final/{x['id']}.json",x['reason'])
sec=json.loads((E/'security-verified-blocker.json').read_text())
add('SEC','Enforced NetworkPolicy','scripts/assignment3/security.py','python scripts/assignment3/security.py',sec['status'],'evidence/w2/security-verified-blocker.json',sec.get('reason',''))
add('G0','Fresh automated regression','tests/','python -m pytest tests -q','PASS_LOCAL','evidence/w2/final-pytest.log',str(count)+' passed; not Kubernetes validation')
for x in json.loads((E/'postgres-release/results.json').read_text())['results']:
 add('PG:'+x['test'],x['test'],'scripts/assignment3/local_lab.py','PG_BIN=... PG_SHARE=... python scripts/assignment3/local_lab.py',x['status'],'evidence/w2/postgres-release/results.json','Real PostgreSQL 17.12; ASGI/MockTransport dispatch. UUID characterization explicitly does not enforce global uniqueness.')
add('A1','Reference A1 fresh regression','reference A1 source','NO_PROXY=127.0.0.1,localhost python -m pytest -q','PASS_LOCAL','evidence/w2/a1-regression.log','38 passed in W2; dependencies are the A2 environment, not exact A1 locks')
add('CRD','CloudNativePG offline schema','k8s/vendor/cnpg-1.27.4.yaml','python scripts/assignment3/validate_manifests.py','PASS_LOCAL','evidence/w2/manifests.json','No admission server; server dry-run blocked')
add('BUILD','Container image build','Dockerfile','docker build -t banking-a3:w2 .','BLOCKED_ENV','evidence/w2/runtime-after-install.json','Unix socket creation denied (EPERM)')
add('HUB','Docker Hub publish','scripts/assignment3/publish.sh','IMAGE_REF=authorized/repo:immutable VERIFIED_EVIDENCE_DIR=... bash scripts/assignment3/publish.sh','BLOCKED_EXTERNAL','docs/assignment3/W2_FINDINGS_FA.md','No authorized destination/session; requires exact live-verified image ID first')
add('GITHUB','Remote publish','Git bundle / fix/assignment3-w2','git push <authorized-remote> fix/assignment3-w2','BLOCKED_EXTERNAL','evidence/w2/git-provenance.txt','Only a local input bundle origin; no push authorization/destination')
add('DOC','Technical report / runbook / demo script','docs/assignment3/','Inspect rendered report','PASS_LOCAL','docs/assignment3/TECHNICAL_REPORT_FA.pdf','Documents describe blocked live gates; not final core acceptance')
add('VIDEO','Recorded demo','docs/assignment3/DEMO_FA.md','Follow timed script on a live cluster','NOT_RUN','docs/assignment3/DEMO_FA.md','No live cluster or recorded video')
D.mkdir(exist_ok=True)
(D/'ACCEPTANCE_MATRIX.json').write_text(json.dumps(rows,indent=2))
with (D/'ACCEPTANCE_MATRIX.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
(D/'ACCEPTANCE_MATRIX.md').write_text('# W2 acceptance matrix\n\n| '+' | '.join(rows[0])+' |\n|'+'|'.join(['---']*len(rows[0]))+'|\n'+'\n'.join('| '+' | '.join(str(v).replace('|','/').replace('\n',' ') for v in row.values())+' |' for row in rows)+'\n')
print(json.dumps({'tests':count,'gates':len(rows),'status':'VERIFICATION_BLOCKED'}))
