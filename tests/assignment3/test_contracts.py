import asyncio,json
from pathlib import Path
import httpx,pytest,yaml
from fastapi.testclient import TestClient
from bank_platform.common.shard_map import load_shard_map,ShardMap,Shard
from bank_platform.gateway.routing import ReplicaRouter
from bank_platform.gateway.app import create_app
from bank_platform.coordinator.app import create_app as coordinator_app
from bank_platform.coordinator.engine import DecisionJournal
from bank_platform.common.validation import validate_local_operation,BankingError


def test_service_dns_has_no_fixed_replica_identity(monkeypatch,tmp_path):
 monkeypatch.setenv('BANK_SERVICE_DISCOVERY','1')
 mapping={'version':1,'shards':[{'id':'A','first':'A0001','last':'A1000','replicas':['http://shard-a:8000']},{'id':'B','first':'A1001','last':'A2000','replicas':['http://shard-b:8000']}]}
 p=tmp_path/'map.json';p.write_text(json.dumps(mapping));m=load_shard_map(p)
 counter=iter(['pod-old','pod-new','pod-scaled'])
 def handle(r):
  if r.url.path=='/ready':return httpx.Response(200,json={'status':'ready','storage_ready':True,'shard':'A','replica':next(counter)})
  return httpx.Response(200,json={'account':'A0001','balance':1000,'shard':'A','replica':next(counter)})
 async def run():
  async with httpx.AsyncClient(transport=httpx.MockTransport(handle),base_url='http://gateway') as c:
   router=ReplicaRouter(m,c);assert await router._probe(router.replicas['A'][0])
   router.set_health(router.replicas['A'][0],True)
   assert (await router.read_balance('A0001',m.shards[0]))['replica']=='pod-new'
   assert (await router.read_balance('A0001',m.shards[0]))['replica']=='pod-scaled'
 asyncio.run(run())


def test_dns_mode_still_rejects_wrong_shard(monkeypatch):
 monkeypatch.setenv('BANK_SERVICE_DISCOVERY','1')
 m=ShardMap(1,(Shard('A',1,1000,('http://shard-a',)),Shard('B',1001,2000,('http://shard-b',))))
 async def run():
  async with httpx.AsyncClient(transport=httpx.MockTransport(lambda r:httpx.Response(200,json={'status':'ready','storage_ready':True,'shard':'B','replica':'b-pod'}))) as c:
   router=ReplicaRouter(m,c);assert not await router._probe(router.replicas['A'][0])
 asyncio.run(run())


def test_kubernetes_contract_requires_stable_uuid(monkeypatch):
 monkeypatch.setenv('BANK_REQUIRE_TRANSACTION_ID','1')
 with TestClient(create_app(transport=httpx.MockTransport(lambda r:httpx.Response(503)))) as c:
  assert c.get('/health').status_code==200
  assert c.get('/ready').status_code==503
  r=c.post('/api/v1/operations',json={'action':'deposit','account':'A0001','amount':1})
  assert r.status_code==400 and r.json()['error']['code']=='TRANSACTION_ID_REQUIRED'
  assert 'bank_http_requests_total' in c.get('/metrics').text


def test_local_bad_uuid_rejected_before_storage():
 with pytest.raises(BankingError):validate_local_operation({'action':'deposit','account':'A0001','amount':1,'transaction_id':'bad'})


def test_coordinator_refuses_second_writer(tmp_path):
 journal=DecisionJournal(str(tmp_path/'journal.sqlite3'))
 transport=httpx.MockTransport(lambda r:httpx.Response(503))
 with TestClient(coordinator_app(journal=journal,transport=transport)) as c:
  assert c.get('/ready').status_code==200
  with pytest.raises(RuntimeError,match='Another coordinator'):
   with TestClient(coordinator_app(journal=journal,transport=transport)):pass
 # Lock released with the first process lifespan.
 with TestClient(coordinator_app(journal=journal,transport=transport)) as c:assert c.get('/ready').status_code==200


def test_manifests_durability_and_rollout_safety():
 docs=list(yaml.safe_load_all(Path('k8s/banking.yaml').read_text()))
 deployments={d['metadata']['name']:d for d in docs if d['kind']=='Deployment'}
 coord=deployments['coordinator']['spec']
 assert coord['replicas']==1 and coord['strategy']['type']=='Recreate'
 assert not any(d['kind']=='HorizontalPodAutoscaler' and d['spec']['scaleTargetRef']['name']=='coordinator' for d in docs)
 for d in docs:
  if d['kind']=='Cluster':
   assert d['spec']['instances']>=2
   assert d['spec']['postgresql']['synchronous']['dataDurability']=='required'
   assert d['spec']['postgresql']['parameters']['max_prepared_transactions']=='100'
 for name,d in deployments.items():
  c=d['spec']['template']['spec']['containers'][0]
  assert c['livenessProbe']['httpGet']['path']=='/health'
  assert c['readinessProbe']['httpGet']['path']=='/ready'
  assert c['resources']['requests']['cpu']
  if name!='coordinator':assert d['spec']['strategy']['rollingUpdate']['maxUnavailable']==0


def test_cli_preserves_supplied_retry_key(monkeypatch,capsys):
 import sys
 from client.main import main
 from uuid import uuid4
 txid=str(uuid4());seen=[];original=httpx.Client
 def handler(req):
  seen.append(json.loads(req.content))
  return httpx.Response(200,json={'balance':1001})
 monkeypatch.setattr(httpx,'Client',lambda **kwargs:original(**kwargs,transport=httpx.MockTransport(handler)))
 monkeypatch.setattr(sys,'argv',['bank','--server','http://gateway','deposit','A0001','1','--transaction-id',txid])
 main();assert seen[0]['transaction_id']==txid
 assert txid in capsys.readouterr().out
