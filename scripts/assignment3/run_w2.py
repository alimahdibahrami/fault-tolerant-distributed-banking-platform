#!/usr/bin/env python3
"""One-command live handoff. Owns its port-forward only; preserves DB/PVCs."""
import argparse,json,os,socket,subprocess,sys,time
from datetime import datetime,timezone
from pathlib import Path
import httpx
from collect_evidence import collect
ROOT=Path(__file__).resolve().parents[2]

def main():
 p=argparse.ArgumentParser();p.add_argument('--existing',action='store_true',help='Use an already deployed isolated banking-a3 cluster')
 p.add_argument('--keep-running',action='store_true');p.add_argument('--output');a=p.parse_args()
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
 out=ROOT/(a.output or ('evidence/w2/runs/'+stamp))
 out.mkdir(parents=True,exist_ok=False)
 steps=[];forward=None;started_cluster=False;image_id=None;result='BLOCKED_ENV'
 def run(name,cmd):
  with (out/(name+'.log')).open('w') as f:
   code=subprocess.run(cmd,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT).returncode
  steps.append({'step':name,'command':cmd,'returncode':code})
  if code:raise RuntimeError(name+' exited '+str(code))
 try:
  run('preflight',[sys.executable,'scripts/assignment3/preflight.py','--output',str(out/'preflight.json')])
  # Check the actual daemon too: installed clients are insufficient.
  run('docker-info',['docker','version','--format','{{json .Server}}'])
  server=json.loads((out/'docker-info.log').read_text())
  if not isinstance(server,dict) or not server.get('Version'):raise RuntimeError('Docker server version unavailable')
  result='FAIL'
  run('regression',[sys.executable,'-m','pytest','tests','-q'])
  run('manifests',[sys.executable,'scripts/assignment3/validate_manifests.py'])
  if not a.existing:
   run('deploy',['bash','scripts/assignment3/cluster.sh','up']);started_cluster=True
   image_ref=os.getenv('BANK_IMAGE_REF','banking-a3:w2')
   image_id=subprocess.check_output(['docker','image','inspect','--format','{{.Id}}',image_ref],text=True).strip()
  # Safety scope is checked by both the runner and security probe before mutations.
  with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
  f=(out/'port-forward.log').open('w')
  forward=subprocess.Popen(['kubectl','--context','banking-a3','-n','banking-a3','port-forward','--address','127.0.0.1','svc/gateway-external',f'{port}:8000'],stdout=f,stderr=subprocess.STDOUT)
  url=f'http://127.0.0.1:{port}';deadline=time.monotonic()+90
  while True:
   if forward.poll() is not None:raise RuntimeError('Port-forward exited')
   try:
    if httpx.get(url+'/ready',timeout=3,trust_env=False).status_code==200:break
   except httpx.HTTPError:pass
   if time.monotonic()>deadline:raise RuntimeError('Gateway readiness timeout')
   time.sleep(1)
  run('experiments',[sys.executable,'scripts/assignment3/experiments.py','--url',url,'--output',str(out/'kubernetes')])
  run('security',[sys.executable,'scripts/assignment3/security.py','--output',str(out/'security.json')])
  result='PASS_LIVE'
 except Exception as e:steps.append({'error':str(e)})
 finally:
  if forward:
   forward.terminate()
   try:forward.wait(timeout=10)
   except subprocess.TimeoutExpired:forward.kill();forward.wait()
  (out/'run-summary.json').write_text(json.dumps({'status':result,'started_at':stamp,'steps':steps,'publish_source_image_id':image_id,'note':'PASS_LIVE here means E01-E07 and security succeeded; publication and video are separate.'},indent=2))
  archive=collect(out)
  if started_cluster and not a.keep_running:
   # Stop only the dedicated profile, after evidence capture. Never delete it.
   subprocess.run(['minikube','stop','-p','banking-a3'],cwd=ROOT)
  print(json.dumps({'status':result,'evidence':archive},indent=2))
 return 0 if result=='PASS_LIVE' else 2
if __name__=='__main__':sys.exit(main())
