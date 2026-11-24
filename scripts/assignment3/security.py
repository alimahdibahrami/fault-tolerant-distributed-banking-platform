#!/usr/bin/env python3
"""Live positive/negative NetworkPolicy probe with a guarded, unique test Pod."""
import argparse,json,shutil,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
from uuid import uuid4
import importlib.util
_guard_spec=importlib.util.spec_from_file_location('a3_guard',Path(__file__).with_name('guard_scope.py'))
_guard=importlib.util.module_from_spec(_guard_spec);_guard_spec.loader.exec_module(_guard)
K=['kubectl','--context','banking-a3','-n','banking-a3']
CODE="""import socket,urllib.request,json
socket.gethostbyname('shard-a')
try:
 r=urllib.request.urlopen('http://shard-a:8000/health',timeout=5)
 print(json.dumps({'connected':r.status==200}))
except Exception as e:
 import urllib.error
 timeout=isinstance(e,TimeoutError) or (isinstance(e,urllib.error.URLError) and isinstance(e.reason,TimeoutError))
 if not timeout:raise
 print(json.dumps({'connected':False,'timeout':True}))
"""
def main():
 p=argparse.ArgumentParser();p.add_argument('--output');args=p.parse_args()
 out=Path(args.output or ('evidence/w2/runs/security-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid4().hex[:8]+'.json'))
 if out.exists():raise SystemExit('Refusing to overwrite evidence')
 out.parent.mkdir(parents=True,exist_ok=True)
 result={'status':'NOT_RUN','started_at':datetime.now(timezone.utc).isoformat(),'commands':[]}
 def run(*args,check=True):
  r=subprocess.run(K+list(args),capture_output=True,text=True,timeout=120)
  result['commands'].append({'command':K+list(args),'stdout':r.stdout,'stderr':r.stderr,'returncode':r.returncode})
  if check and r.returncode:raise RuntimeError(r.stderr)
  return r.stdout
 name='security-denied-'+uuid4().hex[:8];created=False
 try:
  if not shutil.which('kubectl'):
   result.update(status='BLOCKED_ENV',reason='kubectl unavailable');return 2
  # A missing context/API is an environment blocker, before any test mutation.
  try:
   _guard.assert_scope()
   lab=json.loads(run('get','namespace','banking-a3','-o','json'))
  except (RuntimeError,ValueError,OSError,subprocess.SubprocessError) as e:
   result.update(status='BLOCKED_ENV',reason=str(e));return 2
  assert lab['metadata']['labels'].get('isolated-lab')=='true'
  # Existing gateway is the positive source, avoiding a probe with app=gateway
  # accidentally joining the external Gateway Service's selector.
  allowed=json.loads(run('exec','deployment/gateway','--','python','-c',CODE))
  assert allowed['connected'] is True
  image=json.loads(run('get','deployment','gateway','-o','json'))['spec']['template']['spec']['containers'][0]['image']
  pod={'apiVersion':'v1','kind':'Pod','metadata':{'name':name,'namespace':'banking-a3','labels':{'app':'security-denied'}},'spec':{'restartPolicy':'Never','automountServiceAccountToken':False,'containers':[{'name':'probe','image':image,'imagePullPolicy':'IfNotPresent','command':['python','-c',CODE]}]}}
  r=subprocess.run(K+['create','-f','-'],input=json.dumps(pod),capture_output=True,text=True)
  result['commands'].append({'command':K+['create','-f','-'],'returncode':r.returncode,'stdout':r.stdout,'stderr':r.stderr})
  assert r.returncode==0,r.stderr;created=True
  run('wait','--for=jsonpath={.status.phase}=Succeeded','pod/'+name,'--timeout=90s')
  denied=json.loads(run('logs',name));assert denied.get('connected') is False and denied.get('timeout') is True
  result.update(status='PASS_LIVE',allowed=allowed,denied=denied)
  return 0
 except Exception as e:
  result.update(status='FAIL',reason=str(e));return 1
 finally:
  if created:run('delete','pod',name,'--ignore-not-found','--wait=false',check=False)
  out.write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':sys.exit(main())
