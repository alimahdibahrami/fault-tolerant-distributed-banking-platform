#!/usr/bin/env python3
"""Allowlisted diagnostics and a sanitized evidence ZIP. Never reads Secrets/config credentials."""
import argparse,json,re,shutil,subprocess,zipfile,hashlib
from pathlib import Path
from datetime import datetime,timezone
K=['kubectl','--context','banking-a3','-n','banking-a3']
import importlib.util
_spec=importlib.util.spec_from_file_location('a3_guard',Path(__file__).with_name('guard_scope.py'))
_guard=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(_guard)
ALLOWED={'diagnostics.json','run-summary.json','preflight.json','docker-info.log','regression.log','manifests.log','deploy.log','start.log','build.log','ensure-secrets.log','stop.log','port-forward.log','experiments.log','security.log','security.json','summary.json','summary.md','scope.json','image-verification.json','source-fingerprint.json','metrics.json',*[f'E{i:02}.json' for i in range(1,8)]}
SECRET=re.compile(r'password|token|private.?key|client.key.data|kubeconfig',re.I)
def sanitize(value):
 if isinstance(value,dict):
  out={k:('[REDACTED]' if SECRET.search(k) and not k.endswith('KeyRef') else sanitize(v)) for k,v in value.items() if k not in ('managedFields','kubectl.kubernetes.io/last-applied-configuration')}
  if SECRET.search(str(value.get('name',''))) and 'value' in out:out['value']='[REDACTED]'
  return out
 if isinstance(value,list):return [sanitize(v) for v in value]
 if isinstance(value,str):
  if value.lstrip().startswith(('{','[')):
   try:
    parsed=json.loads(value)
    if isinstance(parsed,(dict,list)):return json.dumps(sanitize(parsed))
   except ValueError:pass
  value=re.sub(r'-----BEGIN [^-]*PRIVATE KEY-----.*?(?:-----END [^-]*PRIVATE KEY-----|$)','[REDACTED PRIVATE KEY]',value,flags=re.S)
  value=re.sub(r'("(?:password|token|secret|authorization)"\s*:\s*)"[^"]*"',r'\1"[REDACTED]"',value,flags=re.I)
  value=re.sub(r'(?i)(bearer\s+)[\w.\-]+',r'\1[REDACTED]',value)
  value=re.sub(r'(?i)((?:password|token)\s*[=:]\s*)[^\s,;]+',r'\1[REDACTED]',value)
  value=re.sub(r'(postgres(?:ql)?://[^:/\s]+:)[^@\s]+@',r'\1[REDACTED]@',value)
 return value

def collect(out,diagnostics=True):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);logs=[]
 def run(cmd):
  try:
   p=subprocess.run(cmd,capture_output=True,text=True,timeout=45)
   r={'command':cmd,'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
  except Exception as e:r={'command':cmd,'error':str(e)}
  logs.append(sanitize(r));return r
 scope_ok=False
 if diagnostics and shutil.which('kubectl'):
  try:_guard.assert_scope();scope_ok=True
  except Exception as e:logs.append({'scope':'UNVERIFIED','reason':str(e)})
 if scope_ok:
  for kind in ['pods','services','deployments','statefulsets','persistentvolumeclaims','clusters.postgresql.cnpg.io','jobs','hpa','networkpolicies','endpointslices','events']:
   run(K+['get',kind,'-o','json'])
  run(K+['top','pods'])
  for selector in ['assignment=a3','cnpg.io/cluster=db-a','cnpg.io/cluster=db-b']:
   r=run(K+['get','pods','-l',selector,'-o','json'])
   try:names=[p['metadata']['name'] for p in json.loads(r.get('stdout',''))['items']]
   except (ValueError,KeyError):names=[]
   for name in names:
    for previous in [False,True]:run(K+['logs',name,'--all-containers=true','--tail=1000']+(['--previous'] if previous else []))
 if diagnostics:(out/'diagnostics.json').write_text(json.dumps({'time':datetime.now(timezone.utc).isoformat(),'collection_only':True,'commands':logs},indent=2))
 # Sanitize all text artifacts generated in this run, preserving the originals in
 # the local run directory and placing only sanitized copies in the export ZIP.
 target=out.parent/(out.name+'_EVIDENCE.zip')
 with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
  for p in sorted(out.rglob('*')):
   if p.is_file() and not p.is_symlink() and p.name in ALLOWED and not any(x.startswith('.') for x in p.relative_to(out).parts):
    raw=p.read_text(errors='replace')
    if p.suffix=='.json':
     try:raw=json.dumps(sanitize(json.loads(raw)),indent=2)
     except ValueError:raw=sanitize(raw)
    else:raw=sanitize(raw)
    z.writestr(str(p.relative_to(out.parent)),raw)
 with zipfile.ZipFile(target) as z:assert z.testzip() is None
 return {'file':str(target),'sha256':hashlib.sha256(target.read_bytes()).hexdigest()}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('directory');a=p.parse_args();print(json.dumps(collect(a.directory),indent=2))
