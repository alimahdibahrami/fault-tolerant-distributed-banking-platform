"""Regression of concrete W2 audit findings; none is live Kubernetes evidence."""
import asyncio,copy,importlib.util,json
from pathlib import Path
from uuid import uuid4
import httpx,pytest
from fastapi.testclient import TestClient
from bank_platform.coordinator.app import create_app
from bank_platform.coordinator.engine import DecisionJournal,CoordinatorEngine

def load_script(name):
 p=Path('scripts/assignment3')/(name+'.py')
 spec=importlib.util.spec_from_file_location(name,p);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

def fixture():
 tx=str(uuid4());body={'action':'deposit','account':'A0001','amount':1,'transaction_id':tx}
 before={'a':{'accounts':json.dumps({'A0001':100,'A0002':100}),'invalid':0,'prepared':'[]','local_receipts':'[]','commits':'[]'}}
 after=copy.deepcopy(before);after['a']['accounts']=json.dumps({'A0001':101,'A0002':100})
 after['a']['local_receipts']=json.dumps([{'transaction_id':tx,'error_code':None,'payload':json.dumps({k:v for k,v in body.items() if k!='transaction_id'}),'result':[101]}])
 return before,after,body

def test_oracle_accepts_exact_accounts_and_receipts():
 m=load_script('experiments');b,a,body=fixture();m.verify_financial(b,a,[body],[{}])

@pytest.mark.parametrize('mutation',['missing_receipt','wrong_account','prepared_left','negative'])
def test_oracle_rejects_false_positive(mutation):
 m=load_script('experiments');b,a,body=fixture()
 if mutation=='missing_receipt':a['a']['local_receipts']='[]'
 if mutation=='wrong_account':a['a']['accounts']=json.dumps({'A0001':100,'A0002':101})
 if mutation=='prepared_left':a['a']['prepared']='["orphan"]'
 if mutation=='negative':a['a']['invalid']=1
 with pytest.raises(AssertionError):m.verify_financial(b,a,[body],[{}])

def test_oracle_preserves_receipt_payload_not_only_id():
 m=load_script('experiments');b,a,body=fixture();old={'transaction_id':str(uuid4()),'result':[99],'payload':'old','error_code':None}
 b['a']['local_receipts']=json.dumps([old]);rows=json.loads(a['a']['local_receipts']);rows.append({**old,'result':[999]});a['a']['local_receipts']=json.dumps(rows)
 with pytest.raises(AssertionError,match='Lost/changed'):m.verify_financial(b,a,[body],[{}])

def test_oracle_rejects_committed_leg_for_aborted_transfer():
 m=load_script('experiments');b,a,_=fixture();b['b']=copy.deepcopy(b['a']);b['b']['accounts']='{"A1001":100}'
 a=copy.deepcopy(b);tx=str(uuid4());body={'action':'transfer','from_account':'A0001','to_account':'A1001','amount':1,'transaction_id':tx}
 a['a']['commits']=json.dumps([{'transaction_id':tx,'account_id':'A0001','role':'debit','amount':1}])
 with pytest.raises(AssertionError,match='ABORTED'):m.verify_financial(b,a,[body],[{'status':'ABORTED'}])

def test_liveness_survives_slow_initial_recovery(tmp_path,monkeypatch):
 async def run():
  gate=asyncio.Event()
  async def slow(self,**kwargs):await gate.wait()
  monkeypatch.setattr(CoordinatorEngine,'recover_once',slow)
  app=create_app(journal=DecisionJournal(str(tmp_path/'journal.sqlite3')))
  async with app.router.lifespan_context(app):
   async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://coordinator') as c:
    r=await c.get('/health');assert r.status_code==200 and r.json()['transactions_ready'] is False
    assert (await c.get('/ready')).status_code==503
    assert (await c.post('/internal/transactions',json={})).status_code==503
    gate.set();await asyncio.sleep(0)
 asyncio.run(run())

def test_journal_lock_released_after_startup_error(tmp_path,monkeypatch):
 journal=DecisionJournal(str(tmp_path/'journal.sqlite3'))
 monkeypatch.setenv('SHARD_MAP_FILE',str(tmp_path/'missing.json'))
 with pytest.raises(FileNotFoundError):
  with TestClient(create_app(journal=journal)):pass
 monkeypatch.delenv('SHARD_MAP_FILE')
 with TestClient(create_app(journal=journal)) as c:assert c.get('/ready').status_code==200

def test_duration_availability_and_error_metrics():
 from fastapi import FastAPI
 from bank_platform.common.observability import instrument
 app=FastAPI()
 @app.get('/ready')
 def ready():return {'ready':True}
 @app.get('/broken')
 def broken():raise RuntimeError('synthetic')
 instrument(app)
 with TestClient(app,raise_server_exceptions=False) as c:
  c.get('/ready');assert c.get('/broken').status_code==500
  text=c.get('/metrics').text
  assert 'bank_banking_ready 1' in text
  assert 'bank_http_request_duration_seconds_count{route="/ready",status="200"} 1' in text
  assert 'bank_http_requests_total{route="/broken",status="500"} 1' in text
  assert 'le="+Inf"} 1' in text

def test_collector_redacts_json_embedded_in_stdout():
 m=load_script('collect_evidence')
 raw={'stdout':json.dumps({'spec':{'env':[{'name':'DB_PASSWORD','value':'synthetic-password'}]}})}
 result=m.sanitize(raw)
 assert 'synthetic-password' not in json.dumps(result)
 assert '42' in json.dumps(m.sanitize({'amount':42,'transaction_id':'public-fixture-id'}))

def test_rollout_undo_runs_even_if_failed_revision_check_raises(monkeypatch):
 m=load_script('experiments');state={'patched':False};commands=[]
 def fake_k(*cmd,**kwargs):
  commands.append(cmd)
  if cmd[:2]==('get','deployment'):
   gen=2 if any(c[:2]==('set','env') for c in commands) else 1
   return json.dumps({'metadata':{'generation':gen},'spec':{'replicas':2,'template':{'spec':{'containers':[{'readinessProbe':{'httpGet':{'path':'/ready'}}}]}}}})
  if cmd[0]=='patch':state['patched']=True
  if cmd[:2]==('rollout','undo'):state['patched']=False
  return ''
 def fail_wait(*a,**k):raise AssertionError('synthetic bad-revision observation failure')
 monkeypatch.setattr(m,'k',fake_k);monkeypatch.setattr(m,'wait',fail_wait)
 monkeypatch.setattr(m,'background',lambda action,mixed:action())
 with pytest.raises(AssertionError,match='synthetic'):m.e06()
 assert not state['patched']
 assert ('rollout','undo','deployment/shard-a') in commands

def test_security_missing_kubectl_is_blocked_without_mutation(monkeypatch,tmp_path):
 m=load_script('security');import sys
 monkeypatch.setattr(m.shutil,'which',lambda _:None)
 monkeypatch.setattr(m.subprocess,'run',lambda *a,**k:pytest.fail('Must not mutate without kubectl'))
 out=tmp_path/'security.json';monkeypatch.setattr(sys,'argv',['security','--output',str(out)])
 assert m.main()==2
 result=json.loads(out.read_text());assert result['status']=='BLOCKED_ENV' and result['commands']==[]


def test_oracle_rejects_new_receipt_for_different_payload():
 m=load_script('experiments');b,a,body=fixture();rows=json.loads(a['a']['local_receipts']);rows[0]['payload']='{"action":"withdraw"}';a['a']['local_receipts']=json.dumps(rows)
 with pytest.raises(AssertionError,match='payload differs'):m.verify_financial(b,a,[body],[{}])

def test_publish_refuses_blocked_evidence_before_any_docker_action(tmp_path):
 import os,subprocess
 proof=tmp_path/'proof';proof.mkdir();(proof/'run-summary.json').write_text('{"status":"BLOCKED_ENV"}')
 bin_dir=tmp_path/'bin';bin_dir.mkdir();docker=bin_dir/'docker';marker=tmp_path/'docker-called'
 docker.write_text('#!/bin/sh\nprintf called > "$W2_DOCKER_MARKER"\nexit 91\n');docker.chmod(0o755)
 env={**os.environ,'PATH':str(bin_dir)+':'+os.environ['PATH'],'W2_DOCKER_MARKER':str(marker),'IMAGE_REF':'authorized/example:immutable-test','VERIFIED_EVIDENCE_DIR':str(proof)}
 p=subprocess.run(['bash','scripts/assignment3/publish.sh'],env=env,capture_output=True,text=True)
 assert p.returncode!=0 and 'No verified locally built image ID' in p.stderr
 assert not marker.exists()

def test_preflight_does_not_accept_installed_clients_without_daemon(monkeypatch):
 from types import SimpleNamespace
 m=load_script('preflight')
 monkeypatch.setattr(m.shutil,'which',lambda name:'/synthetic/'+name)
 def result(cmd,**kwargs):return SimpleNamespace(returncode=1 if cmd[0]=='docker' else 0,stdout='',stderr='synthetic daemon unavailable' if cmd[0]=='docker' else '')
 monkeypatch.setattr(m.subprocess,'run',result)
 assert m.collect()['status']=='BLOCKED_ENV'

def test_preflight_rejects_zero_exit_with_null_server(monkeypatch):
 from types import SimpleNamespace
 m=load_script('preflight');monkeypatch.setattr(m.shutil,'which',lambda name:'/synthetic/'+name)
 monkeypatch.setattr(m.subprocess,'run',lambda cmd,**kwargs:SimpleNamespace(returncode=0,stdout='null' if cmd[0]=='docker' else '',stderr='synthetic permission denied' if cmd[0]=='docker' else ''))
 assert m.collect()['status']=='BLOCKED_ENV'

def test_initial_recovery_retries_transient_failure(tmp_path,monkeypatch):
 async def run():
  calls=[]
  async def transient(self,**kwargs):
   if kwargs.get('startup'):
    calls.append(1)
    if len(calls)==1:raise RuntimeError('synthetic temporary journal failure')
  monkeypatch.setattr(CoordinatorEngine,'recover_once',transient)
  monkeypatch.setenv('COORDINATOR_STARTUP_RETRY_INTERVAL','.01')
  app=create_app(journal=DecisionJournal(str(tmp_path/'journal.sqlite3')))
  async with app.router.lifespan_context(app):
   for _ in range(50):
    if app.state.recovery_ready:break
    await asyncio.sleep(.01)
   assert app.state.recovery_ready and len(calls)==2
 asyncio.run(run())
