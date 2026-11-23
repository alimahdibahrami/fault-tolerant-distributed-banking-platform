#!/usr/bin/env python3
"""Positive/negative NetworkPolicy test; exception unrelated to timeout is FAIL."""
import json,subprocess,sys
K=['kubectl','--context','banking-a3','-n','banking-a3']
def run(*args):return subprocess.run(K+list(args),text=True,capture_output=True)
results=[]
for allowed in [True,False]:
 name='security-allowed' if allowed else 'security-denied'
 code="""import socket,urllib.request,json
socket.gethostbyname('shard-a')
try:
 r=urllib.request.urlopen('http://shard-a:8000/health',timeout=5)
 print(json.dumps({'connected':r.status==200}))
except Exception as e:
 import urllib.error
 timeout=isinstance(e,TimeoutError) or (isinstance(e,urllib.error.URLError) and isinstance(e.reason,TimeoutError))
 if not timeout: raise
 print(json.dumps({'connected':False,'timeout':True}))
"""
 pod={'apiVersion':'v1','kind':'Pod','metadata':{'name':name,'namespace':'banking-a3','labels':{'app':'gateway' if allowed else 'untrusted'}},'spec':{'restartPolicy':'Never','automountServiceAccountToken':False,'containers':[{'name':'probe','image':'banking-a3:w1','command':['python','-c',code]}]}}
 try:
  p=subprocess.run(K+['apply','-f','-'],input=json.dumps(pod),capture_output=True,text=True);assert p.returncode==0,p.stderr
  p=run('wait','--for=jsonpath={.status.phase}=Succeeded','pod/'+name,'--timeout=90s');assert p.returncode==0,p.stderr
  p=run('logs',name);assert p.returncode==0,p.stderr
  data=json.loads(p.stdout);assert data['connected'] is allowed,data
  results.append({'allowed':allowed,'observed':data})
 finally:run('delete','pod',name,'--ignore-not-found','--wait=false')
print(json.dumps({'status':'PASS','checks':results},indent=2))
