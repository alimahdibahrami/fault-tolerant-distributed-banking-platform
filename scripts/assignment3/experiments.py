#!/usr/bin/env python3
"""E01-E07 on the dedicated banking-a3 Minikube profile only.
The runner never marks a scenario PASS without DB and Kubernetes assertions.
Outputs contain transaction IDs and balances of test fixtures, never credentials.
"""
from __future__ import annotations
import argparse,concurrent.futures,json,os,shutil,subprocess,sys,time,traceback
from pathlib import Path
from uuid import uuid4
import httpx
ROOT=Path(__file__).resolve().parents[2]
K=['kubectl','--context','banking-a3','-n','banking-a3']
p=argparse.ArgumentParser();p.add_argument('--only',choices=[f'E{i:02}' for i in range(1,8)]);p.add_argument('--url',default='http://127.0.0.1:18081');p.add_argument('--output',default='evidence/assignment3');args=p.parse_args()
OUT=ROOT/args.output;OUT.mkdir(parents=True,exist_ok=True)
EVENTS=[]
def k(*cmd,timeout=120,check=True):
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
def status(tx):
 r=httpx.get(args.url+'/api/v1/transactions/'+tx,timeout=10,trust_env=False);r.raise_for_status();return r.json()
def operation(body):
 # Every retry uses the same UUID. Responses alone never determine the DB oracle.
 for _ in range(90):
  try:
   r=httpx.post(args.url+'/api/v1/operations',json=body,timeout=25,trust_env=False)
   if r.status_code==200:return r.json()
   if r.status_code in (400,404,409):raise AssertionError((r.status_code,r.text))
  except (httpx.TimeoutException,httpx.NetworkError):pass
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
 after=db_snapshot();expected=amounts(before)
 for b in commands:
  if b['action']=='transfer':expected[b['from_account']]-=b['amount'];expected[b['to_account']]+=b['amount']
  else:expected[b['account']]+=b['amount']*(1 if b['action']=='deposit' else -1)
 assert amounts(after)==expected,'per-account DB oracle differs'
 for b in commands:
  if b['action']=='transfer' and b['to_account']=='A1001':assert status(b['transaction_id'])['status']=='COMMITTED'
 assert all(not json.loads(v['prepared']) and not v['invalid'] for v in after.values())
 return {'commands':commands,'outcomes':outcomes,'before':before,'after':after,'seconds':time.monotonic()-t}

def background(action,mixed=False):
 import threading
 stop=threading.Event();commands=[];responses=[]
 before=db_snapshot()
 def traffic():
  # Sustained financial writes before, during and after the injected change.
  # Alternating same-shard transfers avoid draining a fixture during long rollout.
  for i in range(600):
   b={'action':'transfer','from_account':'A0010' if i%2==0 else 'A0011',
      'to_account':'A0011' if i%2==0 else 'A0010','amount':1,'transaction_id':str(uuid4())}
   commands.append(b);responses.append(operation(b))
   time.sleep(.1)
   if stop.is_set() and len(commands)>=20:break
 with concurrent.futures.ThreadPoolExecutor(1) as ex:
  future=ex.submit(traffic);time.sleep(1)
  assert not future.done(),'financial workload ended before injection'
  try:injection=action()
  finally:stop.set()
  future.result()
 after=db_snapshot();expected=amounts(before)
 for b in commands:expected[b['from_account']]-=1;expected[b['to_account']]+=1
 assert amounts(after)==expected,'per-account financial oracle failed'
 return {'injection':injection,'workload':{'commands':commands,'responses':responses,'before':before,'after':after}}

def e01():
 def kill():
  old=pods('app=shard-a');assert len(old)>=2
  victim=old[0]['metadata']['name'];k('delete','pod',victim,'--wait=false')
  k('rollout','status','deployment/shard-a','--timeout=180s')
  assert victim not in [p['metadata']['name'] for p in pods('app=shard-a') if p['metadata'].get('deletionTimestamp') is None]
  return {'deleted':victim,'pods_after':k('get','pods','-l','app=shard-a','-o','wide')}
 return background(kill)

def e02():
 # Require node healthy and one-node profile. Never force deletion or promote manually.
 nodes=json.loads(k('get','nodes','-o','json'))['items'];assert len(nodes)==1
 assert any(c['type']=='Ready' and c['status']=='True' for c in nodes[0]['status']['conditions'])
 before=db_snapshot();old=dbpod('a');timeline=[]
 def kill():
  # Delete the actual primary on a confirmed healthy single-node lab; no force deletion.
  k('delete','pod',old,'--grace-period=1','--wait=false')
  new=wait(lambda: (x if (x:=dbpod('a'))!=old else None),300)
  k('wait','--for=condition=Ready','cluster/db-a','--timeout=300s')
  writers=[]
  for pod in pods('cnpg.io/cluster=db-a'):
   name=pod['metadata']['name']
   response=k('exec',name,'-c','postgres','--','psql','-X','-At','-d','postgres','-c','SELECT pg_is_in_recovery()',check=False)
   if response.strip()=='f':writers.append(name)
  assert writers==[new],writers
  # Check at least one synchronized standby is restored.
  assert int(sql('a',"SELECT count(*) FROM pg_stat_replication WHERE sync_state IN ('sync','quorum')"))>=1
  return {'old_primary':old,'new_primary':new,'writable_instances':writers}
 out=background(kill)
 after=db_snapshot()
 # The background oracle checks all pre-failure receipts through exact account values.
 for s in ['a','b']:
  prior={x['transaction_id'] for x in json.loads(before[s]['local_receipts'])}
  assert prior <= {x['transaction_id'] for x in json.loads(after[s]['local_receipts'])}
 return {'snapshot_before':before,**out,'snapshot_after':after}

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
  assert status(tx)['status']==expected
  records.append({'gate':gate,'state':state,'before':before,'after':after,'previous_log':logs})
 return records

def e05():
 before=db_snapshot();baseline=len(pods('app=shard-a'));samples=[]
 # Run real bank operations while extra read traffic drives CPU utilization.
 stop=time.monotonic()+240
 def hammer():
  count=0
  with httpx.Client(timeout=5,trust_env=False) as c:
   while time.monotonic()<stop:
    try:c.get(args.url+'/api/v1/accounts/A0001/balance');count+=1
    except httpx.HTTPError:pass
  return count
 with concurrent.futures.ThreadPoolExecutor(33) as ex:
  jobs=[ex.submit(hammer) for _ in range(32)];bank=ex.submit(load,80,8,True)
  observed=False
  for _ in range(110):
   hpa=json.loads(k('get','hpa','shard-a','-o','json'));samples.append(hpa)
   if hpa.get('status',{}).get('currentReplicas',0)>baseline:observed=True;break
   time.sleep(2)
  stop=time.monotonic();counts=[j.result() for j in jobs];financial=bank.result()
 assert observed,'HPA never increased shard-a replicas under real load'
 wait(lambda:len(pods('app=shard-a'))==2,360)
 after=db_snapshot();assert amounts(after)==amounts(financial['after'])
 return {'baseline':baseline,'samples':samples,'read_requests':sum(counts),'financial':financial,'after_scale_down':after}

def e06():
 def update():
  # Change pod template to deploy a new application revision under load.
  k('set','env','deployment/shard-a','BANK_RELEASE=w1-rollout')
  k('rollout','status','deployment/shard-a','--timeout=180s')
  good=json.loads(k('get','deployment','shard-a','-o','json'))
  image=good['spec']['template']['spec']['containers'][0]['image']
  # Failed version is executable, but fails readiness: simulate broken /ready path.
  patch={'spec':{'template':{'spec':{'containers':[{'name':'app','readinessProbe':{'httpGet':{'path':'/nonexistent','port':8000}}}]}}}}
  k('patch','deployment','shard-a','--type=strategic','-p',json.dumps(patch))
  time.sleep(15)
  assert any(not all(c.get('ready',False) for c in p.get('status',{}).get('containerStatuses',[])) for p in pods('app=shard-a')), 'Broken revision never observed'
  bad=k('get','deployment','shard-a','-o','json')
  k('rollout','undo','deployment/shard-a')
  k('rollout','status','deployment/shard-a','--timeout=180s')
  assert json.loads(k('get','deployment','shard-a','-o','json'))['spec']['template']['spec']['containers'][0]['readinessProbe']['httpGet']['path']=='/ready'
  return {'updated':good,'failed_revision':json.loads(bad),'rollback':k('get','deployment','shard-a','-o','json')}
 return background(update,True)

def e07():
 before=db_snapshot();commands=[{'action':'deposit','account':'A0002','amount':3,'transaction_id':str(uuid4())}, {'action':'withdraw','account':'A0002','amount':2,'transaction_id':str(uuid4())}, {'action':'transfer','from_account':'A0002','to_account':'A0003','amount':1,'transaction_id':str(uuid4())},transfer()]
 for b in commands:
  # Real caller deadline expires while the first HTTP operation remains in flight.
  with concurrent.futures.ThreadPoolExecutor(12) as ex:
   first=ex.submit(operation,b)
   try:first.result(timeout=.00001)
   except concurrent.futures.TimeoutError:pass
   else:raise AssertionError('Caller timeout was not observed')
   futures=[first]+[ex.submit(operation,b) for _ in range(20)]
   for f in futures:f.result()
 after=db_snapshot();expected=amounts(before)
 for b in commands:
  if b['action']=='transfer':expected[b['from_account']]-=b['amount'];expected[b['to_account']]+=b['amount']
  else:expected[b['account']]+=b['amount']*(1 if b['action']=='deposit' else -1)
 assert amounts(after)==expected
 for b in commands[:3]:
  receipts=json.loads(after['a']['local_receipts']);assert sum(r['transaction_id']==b['transaction_id'] for r in receipts)==1
 assert status(commands[3]['transaction_id'])['status']=='COMMITTED'
 return {'before':before,'commands':commands,'after':after}

def main():
 summary=[]
 ids=[args.only] if args.only else [f'E{i:02}' for i in range(1,8)]
 missing=[tool for tool in ['kubectl','minikube'] if not shutil.which(tool)]
 if not missing:
  try:
   lab=json.loads(k('get','namespace','banking-a3','-o','json'))
   assert lab['metadata']['labels'].get('isolated-lab')=='true','Missing isolated-lab label'
   r=httpx.get(args.url+'/ready',timeout=10,trust_env=False);r.raise_for_status()
  except Exception as e:missing=[str(e)]
 for name in ids:
  EVENTS.clear();started=time.monotonic()
  record={'id':name,'status':'BLOCKED_ENV' if missing else 'NOT_RUN','command':f'python scripts/assignment3/experiments.py --only {name}','reason':'; '.join(missing)}
  if not missing:
   try:
    record['setup']=db_snapshot();record['observed']=globals()[name.lower()]();record['status']='PASS'
   except Exception as e:record.update(status='FAIL',reason=str(e),traceback=traceback.format_exc())
   finally:record['kubernetes_commands']=EVENTS.copy()
  record['seconds']=time.monotonic()-started
  (OUT/(name+'.json')).write_text(json.dumps(record,indent=2))
  summary.append({k:record[k] for k in ['id','status','reason','seconds']});print(name,record['status'],record['reason'],flush=True)
  if record['status']=='FAIL':
   missing=['Earlier experiment failed; inspect state and recover before continuing']
 (OUT/'summary.json').write_text(json.dumps(summary,indent=2))
 (OUT/'summary.md').write_text('| Experiment | Status | Reason |\n|---|---|---|\n'+'\n'.join(f"| {r['id']} | {r['status']} | {r['reason']} |" for r in summary)+'\n')
 return 0 if all(r['status']=='PASS' for r in summary) else 2
if __name__=='__main__':sys.exit(main())
