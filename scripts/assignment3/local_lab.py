#!/usr/bin/env python3
"""Real PostgreSQL integration lab, isolated directories and loopback ports.
Not Kubernetes evidence. Needs PG_BIN and PG_SHARE (matching server build).
"""
from __future__ import annotations
import asyncio, concurrent.futures, json, os, socket, subprocess, sys, tempfile, time, signal
from pathlib import Path
from uuid import uuid4
import httpx, psycopg
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from bank_platform.shard.storage import DbConfig,PostgresAccountStore
from bank_platform.shard.twopc import Pg2pcParticipant
from bank_platform.common.validation import BankingError
from bank_platform.coordinator.engine import DecisionJournal,CoordinatorEngine
from bank_platform.common.shard_map import load_shard_map
ROOT=Path(__file__).resolve().parents[2]
import argparse
parser=argparse.ArgumentParser();parser.add_argument('--output');args=parser.parse_args()
OUT=ROOT/(args.output or ('evidence/local-postgres-'+str(uuid4())));OUT.mkdir(parents=True,exist_ok=True)
if (OUT/'results.json').exists():raise SystemExit('Refusing to overwrite results; choose a fresh --output path')
BIN=Path(os.environ['PG_BIN']); SHARE=Path(os.environ['PG_SHARE'])
lab=Path(tempfile.mkdtemp(prefix='banking-a3-'))
servers=[];results=[]
def command(args):
 p=subprocess.run([str(x) for x in args],capture_output=True,text=True)
 with (OUT/'commands.log').open('a') as f:f.write(' '.join(map(str,args))+'\n'+p.stdout+p.stderr+'\n')
 if p.returncode:raise RuntimeError(p.stderr or p.stdout)
 return p.stdout

def port():
 with socket.socket() as s:s.bind(('127.0.0.1',0));return s.getsockname()[1]

def sql(p,query,dbname='bank',params=None):
 with psycopg.connect(host='127.0.0.1',port=p,user='agent',dbname=dbname,autocommit=True,connect_timeout=3) as c:
  with c.cursor() as cur:
   cur.execute(query,params)
   return cur.fetchall() if cur.description else []

def start(directory,p):
 command([BIN/'pg_ctl','-D',directory,'-l',str(directory)+'.log','-o',f"-p {p} -h 127.0.0.1 -k ''",'-w','start']);servers.append(directory)

def check(name,fn):
 t=time.monotonic();evidence=fn();results.append({'test':name,'status':'PASS_LOCAL','seconds':round(time.monotonic()-t,3),'evidence':evidence});print(name,'PASS_LOCAL',flush=True)

def snapshot(stores):
 return {s:{'accounts':sql(v.config.port,'SELECT account_id,balance FROM accounts WHERE account_id IN (\'A0001\',\'A0002\',\'A1001\') ORDER BY account_id'), 'total':sql(v.config.port,'SELECT sum(balance) FROM accounts')[0][0], 'prepared':sql(v.config.port,'SELECT gid FROM pg_prepared_xacts'), 'local_receipts':sql(v.config.port,'SELECT count(*) FROM local_operation_receipts')[0][0]} for s,v in stores.items()}

try:
 stores={};pairs={}
 for shard in ['A','B']:
  primary=lab/(shard+'-primary');standby=lab/(shard+'-standby');p,q=port(),port()
  command([BIN/'initdb','-D',primary,'-L',SHARE,'-A','trust','--no-locale','--encoding=UTF8','-U','agent'])
  with (primary/'postgresql.conf').open('a') as f:f.write("\nmax_prepared_transactions=100\nwal_level=replica\nmax_wal_senders=8\nmax_replication_slots=8\nfsync=on\n")
  start(primary,p)
  sql(p,'CREATE DATABASE bank',dbname='postgres')
  sql(p,(ROOT/f'database/shard_{shard.lower()}.sql').read_text())
  command([BIN/'pg_basebackup','-h','127.0.0.1','-p',p,'-U','agent','-D',standby,'-R','-X','stream','-c','fast'])
  with (standby/'postgresql.auto.conf').open('a') as f:f.write(f"\nprimary_conninfo='host=127.0.0.1 port={p} user=agent application_name=standby'\n")
  start(standby,q)
  sql(p,"ALTER SYSTEM SET synchronous_standby_names='FIRST 1 (standby)'")
  sql(p,"ALTER SYSTEM SET synchronous_commit='remote_apply'")
  sql(p,'SELECT pg_reload_conf()')
  for _ in range(100):
   if sql(p,"SELECT count(*) FROM pg_stat_replication WHERE sync_state='sync'")[0][0]==1:break
   time.sleep(.1)
  else:raise AssertionError('sync standby not ready')
  stores[shard]=PostgresAccountStore(shard,DbConfig('127.0.0.1','bank','agent','ephemeral-test',p))
  pairs[shard]=(primary,standby,p,q)
 os.environ['BANK_REQUIRE_SYNC_STANDBY']='1'
 def seed_check():
  store=stores['B'];before=store.read_account('A1001')
  store.mutate('deposit','A1001',3)
  sql(store.config.port,(ROOT/'database/shard_b.sql').read_text())
  preserved=store.read_account('A1001');assert preserved==before+3,'Schema reset an existing balance'
  store.mutate('withdraw','A1001',3)
  assert store.read_account('A1001')==before
  return {'before':before,'after_deposit_and_reseed':preserved,'snapshot':snapshot(stores)}
 check('schema_seed_idempotence',seed_check)
 def replay_wait():
  store=stores['A'];standby=pairs['A'][3];tx=str(uuid4());part=Pg2pcParticipant(store)
  part.prepare(transaction_id=tx,account='A0001',role='debit',amount=1)
  sql(standby,'SELECT pg_wal_replay_pause()')
  observed={}
  with concurrent.futures.ThreadPoolExecutor(2) as ex:
   try:
    original=ex.submit(part.finalize,tx,'COMMIT');time.sleep(.3)
    duplicate=ex.submit(part.finalize,tx,'COMMIT');time.sleep(.3)
    observed['original_blocked']=not original.done()
    assert not original.done(),'Original acknowledged before remote_apply'
    if duplicate.done():
     try:
      duplicate.result();raise AssertionError('Duplicate reported success before remote_apply')
     except AssertionError:raise
     except Exception as e:observed['duplicate_uncertain']=type(e).__name__
    else:observed['duplicate_blocked']=True
   finally:sql(standby,'SELECT pg_wal_replay_resume()')
   assert original.result(timeout=20)=='COMMITTED'
   try:duplicate.result(timeout=20)
   except Exception:pass
  assert part.finalize(tx,'COMMIT')=='COMMITTED'
  return {'transaction_id':tx,**observed,'retry_after_replay':'COMMITTED','snapshot':snapshot(stores)}
 check('no_early_commit_ack_while_standby_replay_paused',replay_wait)

 def repeat():
  s=stores['A'];before=s.read_account('A0001');body={'action':'deposit','account':'A0001','amount':7,'transaction_id':str(uuid4())}
  with concurrent.futures.ThreadPoolExecutor(12) as ex:values=list(ex.map(lambda _:s.idempotent_operation(body),range(40)))
  assert set(values)=={before+7};assert s.read_account('A0001')==before+7
  try:s.idempotent_operation({**body,'amount':8})
  except BankingError as e:assert e.code=='TRANSACTION_ID_CONFLICT'
  else:raise AssertionError('conflicting UUID accepted')
  rejected={'action':'withdraw','account':'A0001','amount':999999,'transaction_id':str(uuid4())}
  for _ in range(2):
   try:s.idempotent_operation(rejected)
   except BankingError as e:assert e.code=='INSUFFICIENT_FUNDS'
   else:raise AssertionError('invalid withdrawal accepted')
  for action in ['withdraw','transfer']:
   b={'action':action,'amount':3,'transaction_id':str(uuid4())}
   b.update({'from_account':'A0001','to_account':'A0002'} if action=='transfer' else {'account':'A0001'})
   before2=s.read_account('A0001');[s.idempotent_operation(b) for _ in range(6)];assert s.read_account('A0001')==before2-3
  return snapshot(stores)
 check('concurrent_retries_all_local_mutations',repeat)
 def concurrent_case():
  s=stores['A'];before=sql(s.config.port,'SELECT sum(balance) FROM accounts')[0][0]
  def op(i):
   if i%3==0:b={'action':'deposit','account':'A0001','amount':2}
   elif i%3==1:b={'action':'withdraw','account':'A0001','amount':1}
   else:b={'action':'transfer','from_account':'A0001','to_account':'A0002','amount':1}
   s.idempotent_operation({**b,'transaction_id':str(uuid4())})
  with concurrent.futures.ThreadPoolExecutor(12) as ex:list(ex.map(op,range(90)))
  assert sql(s.config.port,'SELECT sum(balance) FROM accounts')[0][0]==before+30
  return snapshot(stores)
 check('concurrent_mixed_money_equation',concurrent_case)
 async def cross_tests():
  participants={s:Pg2pcParticipant(store) for s,store in stores.items()}
  def handler(req):
   s='A' if req.url.host.startswith('bank_a') else 'B';part=participants[s]
   if req.url.path=='/ready':return httpx.Response(200,json={'shard':s,'storage_ready':True})
   b=json.loads(req.content)
   try:
    state=part.prepare(**b) if req.url.path.endswith('prepare') else part.finalize(b['transaction_id'],b['decision'])
    return httpx.Response(200,json={'status':state})
   except BankingError as e:return httpx.Response(e.http_status,json={'error':e.code})
  j=DecisionJournal(str(lab/'coordinator.sqlite3'));j.initialize()
  async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
   engine=CoordinatorEngine(j,load_shard_map(ROOT/'config/shard_map.json'),client)
   before=stores['A'].read_account('A0001');beforeb=stores['B'].read_account('A1001')
   tx=str(uuid4());b={'action':'transfer','from_account':'A0001','to_account':'A1001','amount':9,'transaction_id':tx}
   outcomes=await asyncio.gather(*[engine.transfer(b) for _ in range(20)])
   assert all(c==200 and d['status']=='COMMITTED' for c,d in outcomes)
   assert stores['A'].read_account('A0001')==before-9 and stores['B'].read_account('A1001')==beforeb+9
   records=[]
   # Use real subprocess termination from the inherited fault gates. Restart
   # recovery uses the same durable journal and PostgreSQL prepared state.
   for gate,expected in [('after-first-prepare','ABORTED'),('after-durable-commit','COMMITTED'),('after-first-ack','COMMITTED')]:
    tx=str(uuid4());body={**b,'transaction_id':tx};beforea=stores['A'].read_account('A0001');beforeb=stores['B'].read_account('A1001')
    marker=lab/'faults'/f'{tx}.{gate}';marker.parent.mkdir(exist_ok=True);marker.touch()
    spec={'lab':str(lab),'ports':{s:v.config.port for s,v in stores.items()},'body':body}
    p=subprocess.run([sys.executable,str(ROOT/'scripts/assignment3/local_crash_child.py')],input=json.dumps(spec),text=True,capture_output=True)
    assert p.returncode==86,(gate,p.stdout,p.stderr)
    prepared={s:sql(v.config.port,'SELECT gid FROM pg_prepared_xacts') for s,v in stores.items()}
    restarted=CoordinatorEngine(DecisionJournal(str(lab/'coordinator.sqlite3')),load_shard_map(ROOT/'config/shard_map.json'),client)
    await restarted.recover_once(startup=True)
    state=restarted.public_state(j.get(tx));assert state['status']==expected
    delta=9 if expected=='COMMITTED' else 0
    assert stores['A'].read_account('A0001')==beforea-delta
    assert stores['B'].read_account('A1001')==beforeb+delta
    assert not any(sql(v.config.port,'SELECT gid FROM pg_prepared_xacts') for v in stores.values())
    records.append({'gate':gate,'exit':p.returncode,'prepared_before_recovery':prepared,'transaction':state,'snapshot':snapshot(stores)})
   return records
 check('real_coordinator_process_crash_three_gates',lambda:asyncio.run(cross_tests()))
 def sync_block():
  primary,standby,p,q=pairs['A'];store=stores['A'];before=store.read_account('A0001')
  assert store.ready()
  command([BIN/'pg_ctl','-D',standby,'-m','immediate','-w','stop'])
  for _ in range(20):
   try:store.ready()
   except Exception as exc:
    assert 'Synchronous standby unavailable' in str(exc),str(exc)
    break
   time.sleep(.1)
  else:raise AssertionError('Readiness stayed healthy without synchronous standby')
  body={'action':'deposit','account':'A0001','amount':1,'transaction_id':str(uuid4())}
  with concurrent.futures.ThreadPoolExecutor(1) as ex:
   pending=ex.submit(store.idempotent_operation,body)
   time.sleep(1);assert not pending.done(),'Write acknowledged without synchronous standby'
   start(standby,q);result=pending.result(timeout=20)
  assert result==before+1
  assert store.idempotent_operation(body)==before+1
  return {'blocked_for_at_least_seconds':1,'after_restore':snapshot(stores)}
 check('strict_sync_blocks_ack_without_standby',sync_block)
 async def http_contract():
  from bank_platform.shard.app import create_app as shard_app
  from bank_platform.coordinator.app import create_app as coord_app
  from bank_platform.gateway.app import create_app as gateway_app
  apps={}
  class Dispatch(httpx.AsyncBaseTransport):
   async def handle_async_request(self,req):
    return await httpx.ASGITransport(app=apps[req.url.host]).handle_async_request(req)
  transport=Dispatch()
  for shard in ['A','B']:
   for n in [1,2]:apps[f'bank_{shard.lower()}{n}']=shard_app(shard,shard+str(n),stores[shard])
  apps['coordinator']=coord_app(journal=DecisionJournal(str(lab/'http-journal.sqlite3')),transport=transport)
  gateway=gateway_app(transport=transport,poll_interval=3600)
  before=snapshot(stores)
  async with apps['coordinator'].router.lifespan_context(apps['coordinator']):
   async with gateway.router.lifespan_context(gateway):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=gateway),base_url='http://gateway') as c:
     assert (await c.get('/ready')).status_code==200
     for body in [
      {'action':'deposit','account':'A0001','amount':4},
      {'action':'withdraw','account':'A0001','amount':2},
      {'action':'transfer','from_account':'A0001','to_account':'A0002','amount':3},
      {'action':'transfer','from_account':'A0001','to_account':'A1001','amount':5}]:
      body['transaction_id']=str(uuid4())
      for _ in range(3):
       r=await c.post('/api/v1/operations',json=body);assert r.status_code==200,(r.status_code,r.text)
     for account in ['A0001','A0002','A1001']:
      r=await c.get('/api/v1/accounts/'+account+'/balance');assert r.status_code==200
      owner='A' if account<'A1001' else 'B';assert r.json()['balance']==stores[owner].read_account(account)
     assert (await c.get('/api/v1/transactions/'+body['transaction_id'])).json()['status']=='COMMITTED'
     assert 'bank_http_requests_total' in (await c.get('/metrics')).text
  after=snapshot(stores)
  assert after['A']['total']+after['B']['total']==before['A']['total']+before['B']['total']+2
  return {'transport':'ASGI in-process; real PostgreSQL','before':before,'after':after}
 check('gateway_shards_coordinator_real_db_http_contract',lambda:asyncio.run(http_contract()))
 async def namespace_contract():
  # Characterization, not a claim that global UUID uniqueness has been fixed.
  tx=str(uuid4());before=snapshot(stores)
  for shard,account in [('A','A0020'),('B','A1020')]:
   body={'action':'deposit','account':account,'amount':1,'transaction_id':tx}
   a=stores[shard].idempotent_operation(body)
   assert stores[shard].idempotent_operation(body)==a
  parts={s:Pg2pcParticipant(v) for s,v in stores.items()}
  def handler(req):
   shard='A' if req.url.host.startswith('bank_a') else 'B'
   if req.url.path=='/ready':return httpx.Response(200,json={'shard':shard,'storage_ready':True})
   body=json.loads(req.content)
   state=parts[shard].prepare(**body) if req.url.path.endswith('prepare') else parts[shard].finalize(body['transaction_id'],body['decision'])
   return httpx.Response(200,json={'status':state})
  async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
   j=DecisionJournal(str(lab/'coordinator.sqlite3'));j.initialize()
   engine=CoordinatorEngine(j,load_shard_map(ROOT/'config/shard_map.json'),client)
   body={'action':'transfer','from_account':'A0020','to_account':'A1020','amount':1,'transaction_id':tx}
   code,state=await engine.transfer(body);assert code==200 and state['status']=='COMMITTED'
   again=await engine.transfer(body);assert again[0]==200
  after=snapshot(stores)
  assert sum(v['total'] for v in after.values())==sum(v['total'] for v in before.values())+2
  return {'global_uniqueness_enforced':False,'same_uuid_accepted_in_distinct_domains':['local-A','local-B','coordinator'],
    'retry_in_each_domain_exactly_once':True,'transaction_id':tx,'before':before,'after':after}
 check('uuid_domain_collision_characterization',lambda:asyncio.run(namespace_contract()))
 def failover():
  primary,standby,p,q=pairs['A'];beforea=stores['A'].read_account('A0001');beforeb=stores['B'].read_account('A1001')
  tx=str(uuid4());body={'action':'transfer','from_account':'A0001','to_account':'A1001','amount':4,'transaction_id':tx}
  marker=lab/'faults'/f'{tx}.after-durable-commit.pause';marker.parent.mkdir(exist_ok=True);marker.touch()
  spec={'lab':str(lab),'ports':{s:v.config.port for s,v in stores.items()},'body':body}
  with (OUT/'paused-coordinator.log').open('w') as log:
   child=subprocess.Popen([sys.executable,str(ROOT/'scripts/assignment3/local_crash_child.py')],stdin=subprocess.PIPE,stdout=log,stderr=log,text=True)
   try:
    child.stdin.write(json.dumps(spec));child.stdin.close()
    deadline=time.monotonic()+15;stopped=False
    while time.monotonic()<deadline:
     pid,seen=os.waitpid(child.pid,os.WUNTRACED|os.WNOHANG)
     if pid:
      assert os.WIFSTOPPED(seen),'Coordinator exited before pause';stopped=True;break
     time.sleep(.02)
    assert stopped,'Real SIGSTOP was not observed'
    j=DecisionJournal(str(lab/'coordinator.sqlite3'));assert j.get(tx)['state']=='COMMIT'
    pre={s:sql(v.config.port,'SELECT gid FROM pg_prepared_xacts') for s,v in stores.items()}
    assert all(pre.values()),'Both participants must be prepared'
    replication=sql(p,'SELECT application_name,state,sync_state FROM pg_stat_replication')
    acknowledged=sql(p,'SELECT transaction_id::text,payload,result,error_code FROM local_operation_receipts ORDER BY transaction_id')
    command([BIN/'pg_ctl','-D',primary,'-m','immediate','-w','stop'])
    command([BIN/'pg_ctl','-D',standby,'-w','promote'])
    command([BIN/'pg_basebackup','-h','127.0.0.1','-p',q,'-U','agent','-D',lab/'A-rebuilt','-R','-X','stream','-c','fast'])
    rebuilt=lab/'A-rebuilt';r=port()
    with (rebuilt/'postgresql.auto.conf').open('a') as f:f.write(f"\nprimary_conninfo='host=127.0.0.1 port={q} user=agent application_name=standby'\n")
    start(rebuilt,r)
    stores['A']=PostgresAccountStore('A',DbConfig('127.0.0.1','bank','agent','ephemeral-test',q))
    assert sql(q,'SELECT pg_is_in_recovery()')==[(False,)]
    assert sql(q,'SELECT transaction_id::text,payload,result,error_code FROM local_operation_receipts ORDER BY transaction_id')==acknowledged
    assert sql(q,'SELECT gid FROM pg_prepared_xacts')==pre['A']
   finally:
    if child.poll() is None:os.kill(child.pid,signal.SIGCONT)
   child.wait(timeout=20);assert child.returncode==0
  async def recover():
   parts={s:Pg2pcParticipant(v) for s,v in stores.items()}
   def handler(req):
    shard='A' if req.url.host.startswith('bank_a') else 'B'
    if req.url.path=='/ready':return httpx.Response(200,json={'shard':shard,'storage_ready':True})
    request=json.loads(req.content);state=parts[shard].finalize(request['transaction_id'],request['decision'])
    return httpx.Response(200,json={'status':state})
   async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
    engine=CoordinatorEngine(j,load_shard_map(ROOT/'config/shard_map.json'),client)
    await engine.recover_once(startup=True);await engine.recover_once(startup=True)
    state=engine.public_state(j.get(tx));assert state['status']=='COMMITTED'
    return state
  state=asyncio.run(recover())
  assert stores['A'].read_account('A0001')==beforea-4 and stores['B'].read_account('A1001')==beforeb+4
  assert not any(sql(v.config.port,'SELECT gid FROM pg_prepared_xacts') for v in stores.values())
  return {'coordinator_really_stopped':stopped,'durable_decision_before_failure':'COMMIT','transaction':state,
    'replication_before':replication,'prepared_preserved':pre,'old_primary_stopped':not (primary/'postmaster.pid').exists(),
    'acknowledged_receipts':len(acknowledged),'snapshot':snapshot(stores)}
 check('sync_replication_fenced_promotion_prepared_recovery',failover)
except (Exception, KeyboardInterrupt) as e:
 import traceback
 results.append({'test':'lab','status':'FAIL','error':str(e),'traceback':traceback.format_exc()});print(traceback.format_exc());sys.exitcode=1
finally:
 for d in reversed(servers):
  if (d/'postmaster.pid').exists():
   try:command([BIN/'pg_ctl','-D',d,'-m','immediate','-w','stop'])
   except Exception:pass
 for log in lab.glob('*.log'):(OUT/log.name).write_text(log.read_text(errors='replace'))
 (OUT/'results.json').write_text(json.dumps({'scope':'local PostgreSQL; NOT Kubernetes E01-E07','results':results},indent=2,default=str))
 print('Evidence:',OUT)
sys.exit(getattr(sys,'exitcode',0))
