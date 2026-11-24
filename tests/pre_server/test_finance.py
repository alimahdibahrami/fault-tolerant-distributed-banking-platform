import asyncio,json
from uuid import uuid4
import httpx,pytest
from bank_platform.gateway.app import create_app
from tests.test_phase5_2pc import body

@pytest.mark.parametrize('mutation',['wrong_id','wrong_decision','missing_ack','wrong_ack_type'])
def test_gateway_rejects_false_commit_receipt(mutation):
 tx=str(uuid4())
 def upstream(req):
  if req.url.path=='/ready':
   replica=req.url.host.replace('bank_','').upper()
   return httpx.Response(200,json={'status':'ready','shard':replica[0],'replica':replica,'storage_ready':True})
  data={'transaction_id':tx,'status':'COMMITTED','decision':'COMMIT','acknowledged_shards':['A','B']}
  if mutation=='wrong_id':data['transaction_id']=str(uuid4())
  if mutation=='wrong_decision':data['decision']='ABORT'
  if mutation=='missing_ack':data['acknowledged_shards']=['A']
  if mutation=='wrong_ack_type':data['acknowledged_shards']=['A',1]
  return httpx.Response(200,json=data)
 async def run():
  app=create_app(transport=httpx.MockTransport(upstream))
  async with app.router.lifespan_context(app):
   async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://gateway') as c:
    r=await c.post('/api/v1/operations',json=body(txid=tx))
    assert r.status_code>=500 and r.json()['status']=='UNKNOWN_OUTCOME'
 asyncio.run(run())

def test_gateway_status_cannot_substitute_another_transaction():
 tx=str(uuid4())
 async def run():
  app=create_app(transport=httpx.MockTransport(lambda r:httpx.Response(200,json={'transaction_id':str(uuid4()),'status':'COMMITTED','decision':'COMMIT'})))
  async with app.router.lifespan_context(app):
   async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://gateway') as c:
    assert (await c.get('/api/v1/transactions/'+tx)).status_code==503
 asyncio.run(run())


def test_another_transactions_abort_is_not_a_definite_failure():
 tx=str(uuid4())
 def upstream(req):
  if req.url.path=='/ready':
   replica=req.url.host.replace('bank_','').upper()
   return httpx.Response(200,json={'status':'ready','shard':replica[0],'replica':replica,'storage_ready':True})
  return httpx.Response(409,json={'transaction_id':str(uuid4()),'status':'ABORTED','decision':'ABORT'})
 async def run():
  app=create_app(transport=httpx.MockTransport(upstream))
  async with app.router.lifespan_context(app):
   async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://gateway') as c:
    r=await c.post('/api/v1/operations',json=body(txid=tx))
    assert r.status_code==503 and r.json()['status']=='UNKNOWN_OUTCOME'
 asyncio.run(run())
