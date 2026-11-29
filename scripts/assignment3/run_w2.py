#!/usr/bin/env python3
"""Scoped orchestration; mock tests cover lifecycle, never substitute for live gates."""
import argparse,json,os,socket,subprocess,sys,time
from datetime import datetime,timezone
from pathlib import Path
from uuid import uuid4
import httpx
from collect_evidence import collect
from guard_scope import assert_scope
from release_proof import application_fingerprint,verify_images,live_results
ROOT=Path(__file__).resolve().parents[2]

def main():
 p=argparse.ArgumentParser();p.add_argument('--existing',action='store_true');p.add_argument('--keep-running',action='store_true');p.add_argument('--output');a=p.parse_args()
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')+'-'+uuid4().hex[:8]
 out=(ROOT/(a.output or ('evidence/live/runs/'+stamp))).resolve()
 if not out.is_relative_to((ROOT/'evidence').resolve()):raise SystemExit('Output must be under this repository evidence directory')
 out.mkdir(parents=True,exist_ok=False)
 steps=[];forward=None;forward_log=None;owned_profile=False;image_id=None;result='BLOCKED_ENV';archive=None
 fingerprint=application_fingerprint()
 env=dict(os.environ)
 env.setdefault('BANK_IMAGE_REF','banking-a3:pre-'+fingerprint[:12]+'-'+uuid4().hex[:8])
 def run(name,cmd):
  step_env=env.copy()
  if name=='regression':step_env.pop('A3_DIRECT_GATEWAY_URL',None)
  with (out/(name+'.log')).open('w') as f:code=subprocess.run(cmd,cwd=ROOT,env=step_env,stdout=f,stderr=subprocess.STDOUT).returncode
  steps.append({'step':name,'command':cmd,'returncode':code})
  if code:raise RuntimeError(name+' exited '+str(code))
 def image_proof():
  pods=json.loads(subprocess.check_output(['kubectl','--context','banking-a3','-n','banking-a3','get','pods','-l','assignment=a3','-o','json'],text=True))
  proof=verify_images(pods,env['BANK_IMAGE_REF'],image_id)
  (out/'image-verification.json').write_text(json.dumps(proof,indent=2))
 try:
  run('preflight',[sys.executable,'scripts/assignment3/preflight.py','--output',str(out/'preflight.json')])
  run('docker-info',['docker','version','--format','{{json .Server}}'])
  server=json.loads((out/'docker-info.log').read_text())
  if not isinstance(server,dict) or not server.get('Version'):raise RuntimeError('Docker server version unavailable')
  result='FAIL'
  run('regression',[sys.executable,'-m','pytest','tests','-q'])
  run('manifests',[sys.executable,'scripts/assignment3/validate_manifests.py'])
  if not a.existing:
   owned_profile=True
   run('start',['bash','scripts/assignment3/cluster.sh','start'])
   run('build',['bash','scripts/assignment3/cluster.sh','build'])
   run('ensure-secrets',['bash','scripts/assignment3/cluster.sh','ensure-secrets'])
   run('deploy',['bash','scripts/assignment3/cluster.sh','deploy'])
   image_id=subprocess.check_output(['docker','image','inspect','--format','{{.Id}}',env['BANK_IMAGE_REF']],text=True).strip()
  scope=assert_scope();(out/'scope.json').write_text(json.dumps(scope,indent=2))
  if image_id:image_proof()
  direct_url=env.get('A3_DIRECT_GATEWAY_URL')
  if direct_url:
   url=direct_url.rstrip('/')
   print('GATEWAY_TRANSPORT=DIRECT_NODEPORT',flush=True)
  else:
   with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
   forward_log=(out/'port-forward.log').open('w')
   forward=subprocess.Popen(['kubectl','--context','banking-a3','-n','banking-a3','port-forward','--address','127.0.0.1','svc/gateway-external',f'{port}:8000'],stdout=forward_log,stderr=subprocess.STDOUT)
   url=f'http://127.0.0.1:{port}'
  deadline=time.monotonic()+90
  while True:
   if forward is not None and forward.poll() is not None:raise RuntimeError('Port-forward exited')
   try:
    response=httpx.get(url+'/ready',timeout=3,trust_env=False)
    if response.status_code==200 and (not direct_url or response.json().get('banking_ready') is True):break
   except (httpx.HTTPError,ValueError):pass
   if time.monotonic()>deadline:raise RuntimeError('Gateway readiness timeout')
   time.sleep(1)
  run('experiments',[sys.executable,'scripts/assignment3/experiments.py','--url',url,'--output',str(out/'kubernetes')])
  run('security',[sys.executable,'scripts/assignment3/security.py','--output',str(out/'security.json')])
  metrics={'gateway':httpx.get(url+'/metrics',timeout=10,trust_env=False).text}
  code="import json,urllib.request; print(json.dumps({name:urllib.request.urlopen('http://'+name+':8000/metrics',timeout=10).read().decode() for name in ['shard-a','shard-b','coordinator']}))"
  metrics.update(json.loads(subprocess.check_output(['kubectl','--context','banking-a3','-n','banking-a3','exec','deployment/gateway','--','python','-c',code],text=True)))
  for name,text in metrics.items():
   assert all(marker in text for marker in ['bank_http_requests_total','bank_http_request_duration_seconds','bank_banking_ready']), 'Missing live metrics: '+name
  assert 'bank_coordinator_transactions' in metrics['coordinator']
  (out/'metrics.json').write_text(json.dumps({'status':'PASS_LIVE','scrapes':metrics},indent=2))
  live_results(out)
  if image_id:image_proof()
  result='PASS_LIVE'
 except (Exception,KeyboardInterrupt) as e:steps.append({'error':str(e) or 'Interrupted'})
 finally:
  if forward:
   try:
    if forward.poll() is None:
     forward.terminate()
     try:forward.wait(timeout=10)
     except subprocess.TimeoutExpired:forward.kill();forward.wait()
   except OSError as e:steps.append({'forward_cleanup_error':str(e)});result='FAIL'
  if forward_log:forward_log.close()
  def summary():
   (out/'run-summary.json').write_text(json.dumps({'status':result,'started_at':stamp,'steps':steps,'publish_source_image_id':image_id,'application_fingerprint':fingerprint,'existing_cluster':a.existing},indent=2))
  summary()
  try:collect(out)
  except Exception as e:steps.append({'collection_error':str(e)});result='FAIL'
  # Diagnostic failure must not prevent cleanup of a profile started by this run.
  if owned_profile and not a.keep_running:
   try:assert_scope(require_namespace=False);run('stop',['minikube','stop','-p','banking-a3'])
   except Exception as e:steps.append({'profile_cleanup_error':str(e)});result='FAIL'
  summary()
  try:archive=collect(out,diagnostics=False)
  except Exception as e:steps.append({'export_error':str(e)});result='FAIL';summary()
  print(json.dumps({'status':result,'evidence':archive,'run_directory':str(out)},indent=2))
 return 0 if result=='PASS_LIVE' else 2
if __name__=='__main__':sys.exit(main())
