#!/usr/bin/env python3
"""E01-E07 on the dedicated banking-a3 Minikube profile only.
The runner never marks a scenario PASS without DB and Kubernetes assertions.
Outputs contain transaction IDs and balances of test fixtures, never credentials.
"""
from __future__ import annotations
import argparse,concurrent.futures,json,os,shutil,subprocess,sys,time,traceback,threading
from datetime import datetime,timezone
from pathlib import Path
from uuid import uuid4
import httpx
ROOT=Path(__file__).resolve().parents[2]
import importlib.util
_guard_spec=importlib.util.spec_from_file_location('a3_guard',Path(__file__).with_name('guard_scope.py'))
_guard=importlib.util.module_from_spec(_guard_spec);_guard_spec.loader.exec_module(_guard)
K=['kubectl','--context','banking-a3','-n','banking-a3']
def parse_args():
 p=argparse.ArgumentParser()
 p.add_argument('--only',choices=[f'E{i:02}' for i in range(1,8)])
 p.add_argument('--url',default='http://127.0.0.1:18081')
 p.add_argument('--output')
 return p.parse_args()
args=None
OUT=None

EVENTS=[]
def k(*cmd,timeout=360,check=True):
 r=subprocess.run(K+list(cmd),capture_output=True,text=True,timeout=timeout)
 EVENTS.append({'command':K+list(cmd),'returncode':r.returncode,'stdout':r.stdout,'stderr':r.stderr})
 if check and r.returncode:raise RuntimeError(r.stderr or r.stdout)
 return r.stdout

def wait(fn,seconds=180):
 deadline=time.monotonic()+seconds
 while time.monotonic()<deadline:
  try:
   value=fn()
   if value:return value
  except (AssertionError,RuntimeError,httpx.HTTPError,ValueError):pass
  time.sleep(2)
 raise AssertionError('condition did not become true before timeout')

def pods(label):return json.loads(k('get','pods','-l',label,'-o','json'))['items']
def dbpod(s):
 d=json.loads(k('get','cluster','db-'+s,'-o','json'))
 return d['status']['currentPrimary']
def sql(s,statement):
 text=k('exec',dbpod(s),'-c','postgres','--','psql','-X','-A','-t','-d','bank_'+s,'-c',statement)
 return text.strip()

def db_snapshot():
 result={}
 for s in ['a','b']:
  result[s]={'primary':dbpod(s),'accounts':sql(s,"SELECT coalesce(json_object_agg(account_id,balance),'{}') FROM accounts"),
    'total':int(sql(s,'SELECT sum(balance) FROM accounts')),'invalid':int(sql(s,'SELECT count(*) FROM accounts WHERE balance<0')),
    'local_receipts':sql(s,"SELECT coalesce(json_agg(x),'[]') FROM (SELECT transaction_id,payload,result,error_code FROM local_operation_receipts ORDER BY created_at) x"),
    'commits':sql(s,"SELECT coalesce(json_agg(x),'[]') FROM (SELECT transaction_id,account_id,role,amount FROM tpc_participant_commits) x"),
    'prepared':sql(s,"SELECT coalesce(json_agg(gid),'[]') FROM pg_prepared_xacts"),
    'replication':sql(s,"SELECT coalesce(json_agg(x),'[]') FROM (SELECT application_name,state,sync_state FROM pg_stat_replication) x"),
    'synchronous_commit':sql(s,'SHOW synchronous_commit'),'synchronous_standby_names':sql(s,'SHOW synchronous_standby_names')}
 return result

def total(snap):return sum(v['total'] for v in snap.values())
def amounts(snap):return {a:b for v in snap.values() for a,b in json.loads(v['accounts']).items()}

def cross(body):
 return body['action']=='transfer' and (body['from_account']<='A1000')!=(body['to_account']<='A1000')

def verify_financial(before,after,commands,outcomes):
 expected=amounts(before)
 assert len(commands)==len(outcomes)
 for b,outcome in zip(commands,outcomes):
  if cross(b):
   assert outcome.get('status') in ('COMMITTED','ABORTED'),outcome
   if outcome['status']=='ABORTED':continue
  if b['action']=='transfer':expected[b['from_account']]-=b['amount'];expected[b['to_account']]+=b['amount']
  else:expected[b['account']]+=b['amount']*(1 if b['action']=='deposit' else -1)
 assert amounts(after)==expected,'Per-account DB oracle differs'
 assert all(not json.loads(v['prepared']) and not v['invalid'] for v in after.values())
 # Every prior receipt must survive byte-for-byte, not just its UUID.
 for shard in before:
  for table in ('local_receipts','commits'):
   old={x['transaction_id']:x for x in json.loads(before[shard][table])}
   new={x['transaction_id']:x for x in json.loads(after[shard][table])}
   assert all(new.get(tx)==row for tx,row in old.items()),f'Lost/changed {shard} {table}'
 for b,outcome in zip(commands,outcomes):
  tx=b['transaction_id']
  if cross(b):
   for account,role in [(b['from_account'],'debit'),(b['to_account'],'credit')]:
    shard='a' if account<='A1000' else 'b'
    matches=[x for x in json.loads(after[shard]['commits']) if x['transaction_id']==tx]
    if outcome['status']=='COMMITTED':
     assert len(matches)==1 and matches[0]['account_id']==account and matches[0]['role']==role and matches[0]['amount']==b['amount']
    else:assert not matches,'ABORTED transaction has committed leg'
  else:
   account=b.get('account',b.get('from_account'));shard='a' if account<='A1000' else 'b'
   matches=[x for x in json.loads(after[shard]['local_receipts']) if x['transaction_id']==tx]
   assert len(matches)==1 and matches[0]['error_code'] is None,'Missing/duplicate local receipt'
   assert json.loads(matches[0]['payload'])=={k:v for k,v in b.items() if k!='transaction_id'},'Receipt payload differs'
 return expected

def status(tx):
 r=httpx.get(args.url+'/api/v1/transactions/'+tx,timeout=10,trust_env=False);r.raise_for_status();return r.json()
def operation(body):
 deadline=time.monotonic()+480
 attempts=[]
 while time.monotonic()<deadline:
  started=time.monotonic()
  try:
   r=httpx.post(args.url+'/api/v1/operations',json=body,timeout=25,trust_env=False)
   attempts.append({'http':r.status_code,'seconds':time.monotonic()-started})
   if r.status_code==200:
    result=r.json()
    if cross(body):assert result.get('status')=='COMMITTED',result
    return {**result,'_attempts':attempts}
   if r.status_code==409 and cross(body):
    result=status(body['transaction_id'])
    if result.get('status')=='ABORTED':return {**result,'_attempts':attempts}
   if r.status_code in (400,404,409):raise AssertionError((r.status_code,r.text))
  except httpx.TransportError as exc:
   attempts.append({'http':'uncertain','error':type(exc).__name__,'seconds':time.monotonic()-started})
  time.sleep(1)
 raise AssertionError('operation never resolved '+body['transaction_id'])

def transfer(i=0):return {'action':'transfer','from_account':'A0001','to_account':'A1001','amount':1,'transaction_id':str(uuid4())}
def load(count=40,workers=8,mixed=False):
 commands=[]
 for i in range(count):
  b=transfer(i)
  if mixed and i%4==0:b={'action':'deposit','account':'A0002','amount':2,'transaction_id':str(uuid4())}
  if mixed and i%4==1:b={'action':'withdraw','account':'A0002','amount':1,'transaction_id':str(uuid4())}
  if mixed and i%4==2:b={'action':'transfer','from_account':'A0002','to_account':'A0003','amount':1,'transaction_id':str(uuid4())}
  commands.append(b)
 before=db_snapshot();t=time.monotonic()
 with concurrent.futures.ThreadPoolExecutor(workers) as ex:outcomes=list(ex.map(operation,commands))
 after=db_snapshot();verify_financial(before,after,commands,outcomes)
 for b,outcome in zip(commands,outcomes):
  if cross(b):assert status(b['transaction_id'])['status']==outcome['status']
 return {'commands':commands,'outcomes':outcomes,'before':before,'after':after,'seconds':time.monotonic()-t}

def background(action,mixed=False,quiet_traffic=None):
 stop=threading.Event();commands=[];responses=[];spans=[]
 before=db_snapshot()
 def traffic():
  i=0
  while not (stop.is_set() or (quiet_traffic is not None and quiet_traffic.is_set())) or i<20:
   # Exercise both shards and real 2PC, alternating direction to preserve funds.
   source,target=[('A0010','A0011'),('A1010','A1011'),('A0012','A1012'),('A1012','A0012')][i%4]
   b={'action':'transfer','from_account':source,'to_account':target,'amount':1,'transaction_id':str(uuid4())}
   commands.append(b);started=time.monotonic();responses.append(operation(b))
   spans.append({'transaction_id':b['transaction_id'],'start':started,'end':time.monotonic(),'status':responses[-1].get('status','LOCAL_COMMITTED')})
   time.sleep(.1);i+=1
 with concurrent.futures.ThreadPoolExecutor(1) as ex:
  future=ex.submit(traffic);time.sleep(1)
  assert not future.done(),'financial workload ended before injection'
  injection_start=time.monotonic()
  try:injection=action()
  finally:injection_end=time.monotonic();stop.set()
  future.result()
 after=db_snapshot()
 if isinstance(injection,dict) and 'transaction' in injection:
  commands.append(injection['transaction']);responses.append(injection['outcome'])
 verify_financial(before,after,commands,responses)
 return {'injection':injection,'injection_window':[injection_start,injection_end],
   'workload':{'commands':commands,'responses':responses,'spans':spans,'before':before,'after':after}}

def e01():
 def kill():
  old=pods('app=shard-a');assert len(old)>=2
  victim=old[0]['metadata']['name'];k('delete','pod',victim,'--wait=false')
  reads=[]
  def healthy_read():
   try:
    r=httpx.get(args.url+'/api/v1/accounts/A0010/balance',timeout=2,trust_env=False)
    reads.append({'time':time.monotonic(),'http':r.status_code})
    return r.json() if r.status_code==200 else None
   except httpx.HTTPError as e:
    reads.append({'time':time.monotonic(),'error':type(e).__name__});return None
  reply=wait(healthy_read,10)
  assert reply['shard']=='A' and reply['account']=='A0010'

  endpoints=k('get','endpointslices','-l','kubernetes.io/service-name=shard-a','-o','json')
  k('rollout','status','deployment/shard-a','--timeout=180s')
  assert victim not in [p['metadata']['name'] for p in pods('app=shard-a') if p['metadata'].get('deletionTimestamp') is None]
  return {'deleted':victim,'healthy_read':reply,'read_attempts':reads,'endpoints_during_recovery':json.loads(endpoints),'pods_after':k('get','pods','-l','app=shard-a','-o','wide')}
 return background(kill)

def role_sample(shard):
 records=[]
 for pod in pods('cnpg.io/cluster=db-'+shard):
  name=pod['metadata']['name']
  raw=k('exec',name,'-c','postgres','--','psql','-X','-At','-d','postgres','-c',
    "SELECT json_build_object('recovery',pg_is_in_recovery(),'lsn',CASE WHEN pg_is_in_recovery() THEN pg_last_wal_replay_lsn() ELSE pg_current_wal_lsn() END)",timeout=8,check=False)
  try:state=json.loads(raw)
  except ValueError:state={'unreachable':True}
  records.append({'pod':name,'uid':pod['metadata']['uid'],**state})
 assert sum(x.get('recovery') is False for x in records)<=1,'Multiple observed writable DBs'
 return {'time':time.monotonic(),'roles':records}

def e02():
 nodes=json.loads(k('get','nodes','-o','json'))['items'];assert len(nodes)==1
 assert any(c['type']=='Ready' and c['status']=='True' for c in nodes[0]['status']['conditions'])
 records=[]
 for shard in ['a','b']:
  old=dbpod(shard);old_uid=next(p['metadata']['uid'] for p in pods('cnpg.io/cluster=db-'+shard) if p['metadata']['name']==old)
  timeline=[role_sample(shard)];stopping=threading.Event()
  def monitor():
   while not stopping.wait(.5):timeline.append(role_sample(shard))
  def kill():
   # Quiesce at a durable COMMIT via the inherited operator-only fault marker.
   # Liveness may restart the paused process; the journal still owns the decision.
   body=transfer();tx=body['transaction_id']
   marker='/app/state/faults/'+tx+'.after-durable-commit.hold'
   k('exec','deployment/coordinator','--','python','-c',f"from pathlib import Path; p=Path('{marker}');p.parent.mkdir(exist_ok=True);p.touch()")
   with concurrent.futures.ThreadPoolExecutor(2) as ex:
    pending=ex.submit(operation,body);sample=None
    try:
     # Both participants must really be prepared before injecting DB failure.
     gid='bank_'+tx.replace('-','')+'_'+shard
     wait(lambda:gid in json.loads(sql(shard,"SELECT coalesce(json_agg(gid),'[]') FROM pg_prepared_xacts")),90)
     prepared={s:sql(s,"SELECT coalesce(json_agg(gid),'[]') FROM pg_prepared_xacts") for s in ['a','b']}
     for s in ['a','b']:assert 'bank_'+tx.replace('-','')+'_'+s in json.loads(prepared[s])
     # Verify the exact target GIDs persist before injecting the fault.
     for _ in range(3):
      time.sleep(1)
      for s in ['a','b']:
       target='bank_'+tx.replace('-','')+'_'+s
       current=json.loads(sql(s,"SELECT coalesce(json_agg(gid),'[]') FROM pg_prepared_xacts"))
       assert target in current, 'Target PREPARED transaction disappeared'
     logs=k('logs','deployment/coordinator','--since=15m')
     assert f'coordinator.fault_held txid={tx}' in logs, 'Operator hold not observed'
     journal=k('exec','deployment/coordinator','--','python','-c',
       f"import sqlite3; c=sqlite3.connect('file:/app/state/coordinator.sqlite3?mode=ro',uri=True); print(c.execute('SELECT state FROM transactions WHERE transaction_id=?',('{tx}',)).fetchone()[0])")
     assert journal.strip()=='COMMIT','DB failure must follow a durable 2PC COMMIT'

     sample=ex.submit(monitor)
     k('delete','pod',old,'--grace-period=1','--wait=false')
     new=wait(lambda:(x if (x:=dbpod(shard))!=old else None),300)
     k('wait','--for=condition=Ready','cluster/db-'+shard,'--timeout=300s')
    finally:
     k('exec','deployment/coordinator','--','python','-c',f"from pathlib import Path; Path(\'{marker}\').unlink(missing_ok=True)",check=False)
     stopping.set()
    if sample is not None:sample.result()
    outcome=pending.result()
   assert outcome['status']=='COMMITTED';assert status(tx)['status']=='COMMITTED'
   current=role_sample(shard);timeline.append(current)
   assert [x['pod'] for x in current['roles'] if x.get('recovery') is False]==[new]
   assert all(not x.get('unreachable') for x in current['roles']),'Role of recovered instances unknown'
   assert int(sql(shard,"SELECT count(*) FROM pg_stat_replication WHERE state='streaming' AND sync_state IN ('sync','quorum')"))>=1
   assert old_uid not in [p['metadata']['uid'] for p in pods('cnpg.io/cluster=db-'+shard)]
   return {'old_primary':old,'old_uid':old_uid,'new_primary':new,'prepared_at_injection':prepared,
     'transaction':body,'outcome':outcome,'role_samples':timeline}
  records.append(background(kill))
 return records

def e03():return load(80,12,True)

def e04():
 records=[]
 for gate,expected in [('after-first-prepare','ABORTED'),('after-durable-commit','COMMITTED'),('after-first-ack','COMMITTED')]:
  before=db_snapshot();b=transfer();tx=b['transaction_id']
  marker='/app/state/faults/'+tx+'.'+gate
  k('exec','deployment/coordinator','--','python','-c',f"from pathlib import Path; p=Path('{marker}'); p.parent.mkdir(exist_ok=True); p.touch()")
  try:httpx.post(args.url+'/api/v1/operations',json=b,timeout=25,trust_env=False)
  except httpx.HTTPError:pass
  state=wait(lambda: (x if (x:=status(tx))['status']==expected else None),240)
  k('rollout','status','deployment/coordinator','--timeout=180s')
  after=db_snapshot();expected_bal=amounts(before)
  if expected=='COMMITTED':expected_bal['A0001']-=1;expected_bal['A1001']+=1
  assert amounts(after)==expected_bal
  assert all(not json.loads(v['prepared']) for v in after.values())
  logs=k('logs','deployment/coordinator','--previous',check=False)
  assert 'fault_injected' in logs and gate in logs,logs
  old=pods('app=coordinator')[0]['metadata']['name']
  k('delete','pod',old,'--wait=false')
  wait(lambda: status(tx)['status']==expected,240)
  k('rollout','status','deployment/coordinator','--timeout=180s')
  assert old not in [p['metadata']['name'] for p in pods('app=coordinator') if not p['metadata'].get('deletionTimestamp')]
  # A short NodePort refusal during coordinator replacement is transient.
  # Retry only the read; the required terminal state remains unchanged.
  recovered=wait(lambda: (x if (x:=status(tx))['status']==expected else None),120)
  assert recovered['status']==expected
  records.append({'gate':gate,'state':state,'before':before,'after':after,'previous_log':logs})
 return records

def e05():
 if os.environ.get('A3_E05_WAIT_BASELINE')=='1':
  def baseline_ready():
   active=[p for p in pods('app=shard-a') if not p['metadata'].get('deletionTimestamp')]
   deploy=json.loads(k('get','deployment','shard-a','-o','json'))
   return len(active)==2 and deploy.get('spec',{}).get('replicas')==2 and deploy.get('status',{}).get('availableReplicas')==2
  wait(baseline_ready,900)
 baseline=len(pods('app=shard-a'));samples=[]
 stop=threading.Event();counts=[];quiet_traffic=threading.Event()
 def hammer():
  from collections import Counter
  counter=Counter();started=time.monotonic()
  with httpx.Client(timeout=5,trust_env=False) as c:
   while not stop.is_set():
    try:counter[str(c.get(args.url+'/api/v1/accounts/A0001/balance').status_code)]+=1
    except httpx.HTTPError:counter['network_error']+=1
  return {'statuses':dict(counter),'seconds':time.monotonic()-started}
 def scale():
  with concurrent.futures.ThreadPoolExecutor(32) as ex:
   jobs=[ex.submit(hammer) for _ in range(32)]
   try:
    def scaled():
     hpa=json.loads(k('get','hpa','shard-a','-o','json'))
     deployment=json.loads(k('get','deployment','shard-a','-o','json'))
     samples.append({'time':time.monotonic(),'hpa':hpa,'deployment_status':deployment.get('status')})
     return (hpa.get('status',{}).get('currentReplicas',0)>baseline and deployment.get('status',{}).get('availableReplicas',0)>baseline)
    wait(scaled,240)
    metrics=k('top','pods',check=False)
   finally:
    stop.set();quiet_traffic.set();counts.extend(j.result() for j in jobs)
  wait(lambda:len([p for p in pods('app=shard-a') if not p['metadata'].get('deletionTimestamp')])==2,360)
  return {'baseline':baseline,'scale_samples':samples,'read_load':counts,'top_pods':metrics,'scale_down':json.loads(k('get','hpa','shard-a','-o','json'))}
 return background(scale,True,quiet_traffic)

def e06():
 def update():
  original=json.loads(k('get','deployment','shard-a','-o','json'))
  release='w2-'+uuid4().hex[:12]
  k('set','env','deployment/shard-a','BANK_RELEASE='+release)
  k('rollout','status','deployment/shard-a','--timeout=180s')
  good=json.loads(k('get','deployment','shard-a','-o','json'))
  assert good['metadata']['generation']>original['metadata']['generation']
  patch={'spec':{'template':{'spec':{'containers':[{'name':'app','readinessProbe':{'httpGet':{'path':'/nonexistent','port':8000}}}]}}}}
  patched=False
  try:
   k('patch','deployment','shard-a','--type=strategic','-p',json.dumps(patch));patched=True
   def broken():
    d=json.loads(k('get','deployment','shard-a','-o','json'))
    return d if 0<d.get('status',{}).get('updatedReplicas',0)<d['spec']['replicas'] and d.get('status',{}).get('availableReplicas',0)>=d['spec']['replicas'] else None
   bad=wait(broken,90)
   def readiness_failed():
    for pod in pods('app=shard-a'):
     spec=pod['spec']['containers'][0]
     if spec.get('readinessProbe',{}).get('httpGet',{}).get('path')!='/nonexistent':continue
     events=json.loads(k('get','events','--field-selector','involvedObject.name='+pod['metadata']['name'],'-o','json'))
     if any(e.get('reason')=='Unhealthy' and '404' in e.get('message','') for e in events['items']):
      return {'pod':pod['metadata']['name'],'events':events}
    return None
   bad['readiness_failure_evidence']=wait(readiness_failed,90)
  finally:
   if patched:
    k('rollout','undo','deployment/shard-a')
    k('rollout','status','deployment/shard-a','--timeout=180s')
  rollback=json.loads(k('get','deployment','shard-a','-o','json'))
  assert rollback['spec']['template']['spec']['containers'][0]['readinessProbe']['httpGet']['path']=='/ready'
  return {'release':release,'original_generation':original['metadata']['generation'],'updated':good,'failed_revision':bad,'rollback':rollback}
 return background(update,True)

def e07():
 before=db_snapshot();commands=[{'action':'deposit','account':'A0002','amount':3,'transaction_id':str(uuid4())}, {'action':'withdraw','account':'A0002','amount':2,'transaction_id':str(uuid4())}, {'action':'transfer','from_account':'A0002','to_account':'A0003','amount':1,'transaction_id':str(uuid4())},transfer()]
 outcomes=[];timeouts=[];conflicts=[]
 for body in commands:
  with concurrent.futures.ThreadPoolExecutor(12) as ex:
   first=ex.submit(operation,body)
   try:first.result(timeout=.00001)
   except concurrent.futures.TimeoutError:timeouts.append(body['transaction_id'])
   else:raise AssertionError('Caller timeout was not observed')
   duplicates=[first]+[ex.submit(operation,body) for _ in range(20)]
   results=[f.result() for f in duplicates]
  if cross(body):assert all(r['status']=='COMMITTED' for r in results)
  outcomes.append(results[0])
  r=httpx.post(args.url+'/api/v1/operations',json={**body,'amount':body['amount']+1},timeout=25,trust_env=False)
  assert r.status_code==409,'Same-owner payload collision accepted'
  conflicts.append({'transaction_id':body['transaction_id'],'http':r.status_code,'body':r.json()})
 after=db_snapshot();verify_financial(before,after,commands,outcomes)
 return {'before':before,'commands':commands,'outcomes':outcomes,'caller_timeouts':timeouts,'conflicts':conflicts,'after':after}

def main():
 global args,OUT
 args=parse_args();OUT=ROOT/(args.output or ('evidence/w2/runs/'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid4().hex[:8]+'/kubernetes'))
 OUT.mkdir(parents=True,exist_ok=True)
 if (OUT/'summary.json').exists():raise SystemExit('Refusing to overwrite evidence; choose a fresh --output directory')
 summary=[]
 ids=[args.only] if args.only else [f'E{i:02}' for i in range(1,8)]
 missing=[tool for tool in ['kubectl','minikube'] if not shutil.which(tool)]
 if not missing:
  try:
   _guard.assert_scope()
   lab=json.loads(k('get','namespace','banking-a3','-o','json'))
   assert lab['metadata']['labels'].get('isolated-lab')=='true','Missing isolated-lab label'
   r=httpx.get(args.url+'/ready',timeout=10,trust_env=False);r.raise_for_status()
  except Exception as e:missing=[str(e)]
 for name in ids:
  EVENTS.clear();started=time.monotonic()
  record={'started_at':datetime.now(timezone.utc).isoformat(),'scope':'real Kubernetes only','id':name,'status':('NOT_RUN' if missing and missing[0].startswith('Previous experiment') else 'BLOCKED_ENV') if missing else 'NOT_RUN','command':f'python scripts/assignment3/experiments.py --only {name}','reason':'; '.join(missing)}
  if not missing:
   try:
    record['setup']=db_snapshot();record['observed']=globals()[name.lower()]();record['status']='PASS_LIVE'
   except Exception as e:record.update(status='FAIL',reason=str(e),traceback=traceback.format_exc())
   finally:record['kubernetes_commands']=EVENTS.copy()
  record['seconds']=time.monotonic()-started
  (OUT/(name+'.json')).write_text(json.dumps(record,indent=2))
  summary.append({k:record[k] for k in ['id','status','reason','seconds']});print(name,record['status'],record['reason'],flush=True)
  if record['status']=='FAIL':
   missing=['Previous experiment failed; dependent scenarios NOT_RUN until state reviewed']
 (OUT/'summary.json').write_text(json.dumps(summary,indent=2))
 (OUT/'summary.md').write_text('| Experiment | Status | Reason |\n|---|---|---|\n'+'\n'.join(f"| {r['id']} | {r['status']} | {r['reason']} |" for r in summary)+'\n')
 return 0 if all(r['status']=='PASS_LIVE' for r in summary) else 2
if __name__=='__main__':sys.exit(main())
