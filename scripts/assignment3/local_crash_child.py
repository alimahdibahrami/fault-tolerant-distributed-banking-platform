"""Child process for actual os._exit(86) at inherited coordinator fault gates."""
import asyncio,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import httpx
from bank_platform.shard.storage import DbConfig,PostgresAccountStore
from bank_platform.shard.twopc import Pg2pcParticipant
from bank_platform.coordinator.engine import DecisionJournal,CoordinatorEngine
from bank_platform.common.shard_map import load_shard_map
from bank_platform.common.validation import BankingError
spec=json.load(sys.stdin)
parts={s:Pg2pcParticipant(PostgresAccountStore(s,DbConfig('127.0.0.1','bank','agent','ephemeral-test',p))) for s,p in spec['ports'].items()}
def handler(req):
 s='A' if req.url.host.startswith('bank_a') else 'B'
 if req.url.path=='/ready':return httpx.Response(200,json={'shard':s,'storage_ready':True})
 b=json.loads(req.content)
 try:state=parts[s].prepare(**b) if req.url.path.endswith('prepare') else parts[s].finalize(b['transaction_id'],b['decision'])
 except BankingError as e:return httpx.Response(e.http_status,json={'error':e.code})
 except Exception:return httpx.Response(503,json={'error':'STORAGE_UNAVAILABLE'})
 return httpx.Response(200,json={'status':state})
async def main():
 async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as c:
  j=DecisionJournal(str(Path(spec['lab'])/'coordinator.sqlite3'));j.initialize()
  e=CoordinatorEngine(j,load_shard_map(Path(__file__).resolve().parents[2]/'config/shard_map.json'),c)
  await e.transfer(spec['body'])
asyncio.run(main())
