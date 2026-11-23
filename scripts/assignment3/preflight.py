#!/usr/bin/env python3
"""Read-only runtime diagnostics. Never reads kubeconfig, credentials or env values."""
import argparse,json,os,shutil,socket,subprocess,tempfile,platform
from datetime import datetime,timezone
from pathlib import Path

def collect():
 r={'time':datetime.now(timezone.utc).isoformat(),'platform':platform.platform(),'python':platform.python_version(),'cpu_count':os.cpu_count(),'tools':{},'commands':[]}
 for tool in ['docker','dockerd','minikube','kubectl','podman','containerd','rootlesskit']:
  r['tools'][tool]=shutil.which(tool)
 def run(cmd):
  try:
   p=subprocess.run(cmd,text=True,capture_output=True,timeout=20)
   r['commands'].append({'command':cmd,'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr})
  except Exception as e:r['commands'].append({'command':cmd,'error':str(e)})
 if r['tools']['docker']:run(['docker','version','--format','{{json .Server}}'])
 if r['tools']['minikube']:run(['minikube','version'])
 if r['tools']['kubectl']:
  run(['kubectl','version','--client','-o','json'])
  run(['kubectl','config','get-contexts','-o','name'])
  run(['kubectl','--context','banking-a3','get','nodes','-o','wide'])
 try:
  with socket.socket(socket.AF_UNIX) as s:
   with tempfile.TemporaryDirectory() as d:s.bind(d+'/probe')
  r['unix_socket']='available'
 except OSError as e:r['unix_socket']={'errno':e.errno,'error':str(e)}
 r['paths']={p:Path(p).exists() for p in ['/sys/fs/cgroup','/dev/kvm','/dev/fuse','/var/run/docker.sock']}
 r['disk_free_bytes']=shutil.disk_usage('.').free
 daemon_ok=False
 for probe in r['commands']:
  if probe.get('command',[None])[0]=='docker' and probe.get('returncode')==0:
   try:
    server=json.loads(probe['stdout'])
    daemon_ok=isinstance(server,dict) and bool(server.get('Version'))
   except ValueError:pass

 r['status']='PASS_LOCAL' if all(r['tools'][t] for t in ['docker','minikube','kubectl']) and daemon_ok else 'BLOCKED_ENV'
 # PASS_LOCAL means prerequisites and daemon contact only, not cluster acceptance.
 return r

def main():
 p=argparse.ArgumentParser();p.add_argument('--output',default='evidence/w2/preflight.json');args=p.parse_args()
 data=collect();out=Path(args.output);out.parent.mkdir(parents=True,exist_ok=True)
 if out.exists():raise SystemExit('Choose a fresh output path; existing evidence preserved')
 out.write_text(json.dumps(data,indent=2));print(json.dumps(data,indent=2))
 return 0 if data['status']=='PASS_LOCAL' else 2
if __name__=='__main__':raise SystemExit(main())
