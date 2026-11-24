"""Fail-closed evidence checks, shared by runner, matrix and publication."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def application_fingerprint(root=ROOT):
 paths=[root/'Dockerfile',root/'requirements.txt',root/'constraints-runtime.txt',*sorted((root/'bank_platform').rglob('*.py')),*sorted((root/'config').glob('*.json'))]
 h=hashlib.sha256()
 for p in paths:h.update(str(p.relative_to(root)).encode()+b'\0'+p.read_bytes()+b'\0')
 return h.hexdigest()
def live_results(directory):
 p=Path(directory);summary=json.loads((p/'kubernetes/summary.json').read_text())
 expected={f'E{i:02}' for i in range(1,8)}
 assert len(summary)==7 and {r['id'] for r in summary}==expected,'Exactly E01-E07 required'
 for row in summary:
  assert row['status']=='PASS_LIVE','Live gate not passed'
  record=json.loads((p/'kubernetes'/(row['id']+'.json')).read_text())
  assert record['id']==row['id'] and record['status']=='PASS_LIVE' and 'observed' in record,'Missing detailed live record'
 sec=json.loads((p/'security.json').read_text())
 assert sec['status']=='PASS_LIVE' and sec['allowed']['connected'] is True and sec['denied'].get('timeout') is True and sec['denied']['connected'] is False,'Security positive/negative evidence required'
 metrics=json.loads((p/'metrics.json').read_text())
 assert metrics['status']=='PASS_LIVE' and set(metrics['scrapes'])=={'gateway','shard-a','shard-b','coordinator'},'All service metric scrapes required'
 return True

def verify_images(pods,image_ref,image_id):
 apps={'gateway','shard-a','shard-b','coordinator'};seen=set();records=[]
 for pod in pods['items']:
  app=pod['metadata'].get('labels',{}).get('app')
  if app not in apps or pod['metadata'].get('deletionTimestamp'):continue
  containers=pod['spec']['containers'];states=pod.get('status',{}).get('containerStatuses',[])
  actual=next((c for c in states if c['name']=='app'),{})
  digest=actual.get('imageID','').removeprefix('docker://').removeprefix('containerd://')
  assert next(c for c in containers if c['name']=='app')['image']==image_ref,'Wrong application image reference'
  assert digest==image_id,'Image ID cannot be bound to built image; inspect CRI config digest, do not bypass'
  assert actual.get('ready') is True,'Application container not ready'
  seen.add(app);records.append({'pod':pod['metadata']['name'],'app':app,'image_id':digest})
 assert seen==apps,'Missing application deployment evidence'
 return {'verified':True,'image_ref':image_ref,'image_id':image_id,'pods':records}

def publication_image(directory,root=ROOT):
 p=Path(directory);r=json.loads((p/'run-summary.json').read_text())
 assert r['status']=='PASS_LIVE' and r.get('publish_source_image_id'),'No verified locally built image ID'
 live_results(p)
 proof=json.loads((p/'image-verification.json').read_text())
 assert proof['verified'] and proof['image_id']==r['publish_source_image_id'],'Image proof mismatch'
 assert r['application_fingerprint']==application_fingerprint(root),'Application changed since live tests'
 return r['publish_source_image_id']
