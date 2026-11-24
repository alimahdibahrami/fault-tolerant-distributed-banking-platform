#!/usr/bin/env python3
"""Create PRE-SERVER traceability, optionally consume complete live evidence; no status overrides."""
import argparse,csv,json,re
from pathlib import Path
from release_proof import application_fingerprint,live_results
ROOT=Path(__file__).resolve().parents[2]
CORE=['Deployment/Discovery/PVC','Primary/Standby/Failover','Self-healing/Probes','HPA','Rolling update/Rollback','Security/Config/Metrics','Financial correctness']
EXPERIMENTS=['Application pod failure','Primary database failure','Concurrent transactions','Coordinator interruption','Autoscaling under load','Rolling update under load','Repeated requests']

def build(live=None):
 status='BLOCKED_ENV';binding='LIVE_PENDING';live_dir=None
 if live:
  live_dir=Path(live);summary=json.loads((live_dir/'run-summary.json').read_text())
  assert summary['status']=='PASS_LIVE';live_results(live_dir)
  assert summary['application_fingerprint']==application_fingerprint(),'Source fingerprint differs'
  proof=json.loads((live_dir/'image-verification.json').read_text())
  assert proof['verified'] and proof['image_id']==summary['publish_source_image_id'],'Source/image binding missing'
  status='PASS_LIVE';binding='LIVE_VERIFIED'
 rows=[]
 for i,title in enumerate(CORE,1):
  rows.append({'id':f'C{i:02}','requirement':title,'implemented':True,'offline_verification':'See tests, SQL lab and static evidence; never a live substitute','live_phase':binding,'status':status,'command':'bash scripts/assignment3/run_w2.sh --keep-running','expected_evidence':'scope, deployment logs, image proof, E01-E07, security, metrics','db_oracle':'exact account values, immutable receipts, 2PC leg/state and no orphan prepared','evidence':str(live_dir) if live_dir else 'evidence/pre_server'})
 for i,title in enumerate(EXPERIMENTS,1):
  rows.append({'id':f'E{i:02}','requirement':title,'implemented':True,'offline_verification':'Runner contract/unit checks only','live_phase':binding,'status':status,'command':f'python scripts/assignment3/experiments.py --only E{i:02}','expected_evidence':f'E{i:02}.json with injection/observed/kubectl and before/after DB','db_oracle':'verify_financial plus scenario-specific state checks','evidence':str(live_dir/'kubernetes'/f'E{i:02}.json') if live_dir else 'LIVE_PENDING'})
 for id,name,state in [('SEC','NetworkPolicy and live metrics',status),('IMAGE','Built/tested application image',status),('GITHUB','Authorized remote push','BLOCKED_EXTERNAL'),('HUB','Authorized Docker Hub publication','BLOCKED_EXTERNAL'),('DOC','PRE-SERVER report/runbook','PASS_STATIC'),('VIDEO','Real <=20 min video','NOT_RUN')]:
  rows.append({'id':id,'requirement':name,'implemented':id!='VIDEO','offline_verification':'documentation or guards only','live_phase':binding if id in ('SEC','IMAGE') else 'separate deliverable','status':state,'command':'See SERVER_FIRST_RUN_FA.md and RELEASE_GUIDE_FA.md','expected_evidence':'Real observed output or destination/digest','db_oracle':'No manual repair; preserve journal/PVC','evidence':str(live_dir) if live_dir else 'LIVE_PENDING'})
 return rows
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--live-run');p.add_argument('--output',default='docs/assignment3/pre_server/ACCEPTANCE_MATRIX');a=p.parse_args()
 rows=build(a.live_run);out=ROOT/a.output;out.parent.mkdir(parents=True,exist_ok=True)
 Path(str(out)+'.json').write_text(json.dumps(rows,indent=2))
 with Path(str(out)+'.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
 Path(str(out)+'.md').write_text('# PRE-SERVER acceptance matrix\n\n| '+' | '.join(rows[0])+' |\n|'+'|'.join(['---']*len(rows[0]))+'|\n'+'\n'.join('| '+' | '.join(str(v).replace('|','/').replace('\n',' ') for v in r.values())+' |' for r in rows)+'\n')
 print('Generated',len(rows),'rows; live gates require complete evidence and image/source binding')
