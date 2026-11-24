#!/usr/bin/env python3
"""Read-only host checks. No installation, sudo, service changes or credential exports."""
import argparse,json,os,platform,shutil,socket,subprocess,time
from datetime import datetime,timezone
from pathlib import Path

def inspect_host(network=False):
 checks=[]
 if platform.system()!='Linux':return {'status':'UNSUPPORTED','read_only':True,'checks':[{'check':'os','status':'UNSUPPORTED','owner_action':'Use the Ubuntu/WSL2 Linux environment'}]}
 def add(name,status,observed,action=''):checks.append({'check':name,'status':status,'observed':observed,'owner_action':action})
 def command(args):
  try:
   p=subprocess.run(args,capture_output=True,text=True,timeout=12);return p.returncode,p.stdout,p.stderr
  except (OSError,subprocess.TimeoutExpired) as e:return -1,'',type(e).__name__
 add('operator_user','ACTION_REQUIRED' if os.geteuid()==0 else 'READY',{'root':os.geteuid()==0},'Use a dedicated non-root lab user; do not force Minikube to run as root')
 add('python_version','READY' if platform.python_version_tuple()[:2]==('3','12') else 'ACTION_REQUIRED',platform.python_version(),'Use Python 3.12 for the tested runtime lock')
 arch=platform.machine();add('architecture','READY' if arch in ('x86_64','aarch64','arm64') else 'UNSUPPORTED',arch)
 release=Path('/etc/os-release').read_text() if Path('/etc/os-release').exists() else platform.system()
 add('os','READY' if 'Ubuntu' in release else 'ACTION_REQUIRED',release.splitlines()[:4],'Reference target is Ubuntu 22.04/24.04; validate other distributions before deployment')
 cpu=os.cpu_count() or 0;add('cpu','READY' if cpu>=4 else 'ACTION_REQUIRED',cpu,'Provide at least 4 CPUs')
 memtext=Path('/proc/meminfo').read_text() if Path('/proc/meminfo').exists() else ''
 mem={k:int(v.split()[0]) for k,v in (s.split(':',1) for s in memtext.splitlines()) if k in ('MemTotal','MemAvailable')}
 add('memory','READY' if mem.get('MemAvailable',0)>=9*1024*1024 else 'ACTION_REQUIRED',mem,'Allow 8 GiB for Minikube plus host headroom')
 disk=shutil.disk_usage('.');add('disk','READY' if disk.free>=35*1024**3 else 'ACTION_REQUIRED',{'free_bytes':disk.free},'Provide at least 35 GiB free, including host headroom')
 fs=os.statvfs('.');add('free_inodes','READY' if fs.f_favail>=100000 else 'ACTION_REQUIRED',fs.f_favail,'Inspect inode usage; do not prune existing volumes')
 add('cgroup','READY' if Path('/sys/fs/cgroup').exists() else 'UNSUPPORTED',Path('/sys/fs/cgroup').exists(),'Use a host exposing cgroups; restricted VPS containers may not support Docker/Minikube')
 add('systemd','READY' if Path('/run/systemd/system').exists() else 'ACTION_REQUIRED',Path('/run/systemd/system').exists(),'On WSL enable systemd or use Docker Desktop integration; do not run systemctl blindly')
 add('iptables','READY' if shutil.which('iptables') else 'ACTION_REQUIRED',bool(shutil.which('iptables')),'Docker/CNI needs host networking support; inspect firewall rules, do not flush them')
 add('kernel','READY',platform.release())
 if shutil.which('docker'):
  rc,out,err=command(['docker','version','--format','{{json .Server}}'])
  try:server=json.loads(out);ok=rc==0 and isinstance(server,dict) and bool(server.get('Version'))
  except ValueError:ok=False;server=None
  add('docker_server','READY' if ok else 'ACTION_REQUIRED',{'reachable':ok,'version':server.get('Version') if isinstance(server,dict) else None,'returncode':rc},'Enable Docker and authorized user access; never chmod the socket to 666')
  rc,out,err=command(['docker','context','inspect','--format','{{json .Endpoints.docker.Host}}'])
  try:endpoint=json.loads(out)
  except ValueError:endpoint=''
  local=isinstance(endpoint,str) and endpoint.startswith(('unix://','npipe://')) and not os.getenv('DOCKER_HOST','').startswith(('tcp://','ssh://'))
  add('docker_endpoint','READY' if local else 'ACTION_REQUIRED',{'local_socket_context':local},'Choose an authorized local lab Docker context; do not mutate a production daemon')
 else:add('docker_server','ACTION_REQUIRED','client missing','Install official Docker Engine or enable Desktop WSL integration using the runbook')
 for tool in ['python3','curl','git','minikube','kubectl']:
  add(tool,'READY' if shutil.which(tool) else 'ACTION_REQUIRED',bool(shutil.which(tool)),'Install the pinned clients through the explicit setup step' if tool in ('minikube','kubectl') else 'Install the required package')
 if network:
  for host in ['ghcr.io','registry-1.docker.io','dl.k8s.io','github.com']:
   try:socket.getaddrinfo(host,443);state='READY'
   except OSError:state='ACTION_REQUIRED'
   add('dns:'+host,state,state=='READY','Check DNS/proxy; no credentials should appear in shell history')
 unsupported=any(c['status']=='UNSUPPORTED' for c in checks)
 status='UNSUPPORTED' if unsupported else ('ACTION_REQUIRED' if any(c['status']=='ACTION_REQUIRED' for c in checks) else 'READY')
 return {'time':datetime.now(timezone.utc).isoformat(),'status':status,'read_only':True,'checks':checks,'network_checks_requested':network,'note':'READY is host readiness only, never CORE_VERIFIED; registry reachability is tested by verify_dependencies.py.'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--network',action='store_true');a=p.parse_args()
 r=inspect_host(a.network);print(json.dumps(r,indent=2));raise SystemExit(0 if r['status']=='READY' else 2)
