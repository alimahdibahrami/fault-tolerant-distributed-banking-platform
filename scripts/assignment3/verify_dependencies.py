#!/usr/bin/env python3
"""Official public registry/tag availability and vendor hash; no token is logged or saved."""
import argparse,hashlib,json,re,urllib.request,urllib.parse
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[2]
def fetch(url,headers=None,method='GET'):
 return urllib.request.urlopen(urllib.request.Request(url,headers=headers or {},method=method),timeout=20)
def image(registry,repository,tag):
 url=f'https://{registry}/v2/{repository}/manifests/{tag}'
 headers={'Accept':'application/vnd.oci.image.index.v1+json, application/vnd.docker.distribution.manifest.list.v2+json, application/vnd.oci.image.manifest.v1+json, application/vnd.docker.distribution.manifest.v2+json'}
 try:r=fetch(url,headers)
 except urllib.error.HTTPError as e:
  if e.code!=401:raise
  challenge=e.headers['WWW-Authenticate'];values=dict(re.findall(r'(\w+)="([^"]*)"',challenge))
  # Only HTTPS authentication realms advertised by the official public registry.
  realm=values['realm'];assert realm.startswith('https://')
  with fetch(realm+'?'+urllib.parse.urlencode({k:values[k] for k in ['service','scope'] if k in values})) as a:auth=json.load(a)
  headers['Authorization']='Bearer '+(auth.get('token') or auth['access_token'])
  r=fetch(url,headers)
 with r:
  digest=r.headers.get('Docker-Content-Digest');body=r.read()
  actual='sha256:'+hashlib.sha256(body).hexdigest();assert not digest or digest==actual
  doc=json.loads(body)
  return {'registry':registry,'repository':repository,'tag':tag,'digest':digest or actual,'media_type':doc.get('mediaType'),'platforms':[x.get('platform') for x in doc.get('manifests',[])],'status':'PASS_STATIC','note':'Registry availability only; no image build or execution'}
def main():
 p=argparse.ArgumentParser();p.add_argument('--output',default='evidence/pre_server/dependencies/official-check.json');a=p.parse_args()
 out=ROOT/a.output
 if out.exists():raise SystemExit('Use a fresh evidence path')
 results=[]
 for registry,repo,tag in [('ghcr.io','cloudnative-pg/postgresql','17.6'),('registry-1.docker.io','library/postgres','17.6-bookworm'),('registry-1.docker.io','library/python','3.12-slim-bookworm')]:
  try:results.append(image(registry,repo,tag))
  except Exception as e:results.append({'registry':registry,'repository':repo,'tag':tag,'status':'NOT_RUN','reason':str(e)})
 url='https://raw.githubusercontent.com/cloudnative-pg/cloudnative-pg/release-1.27/releases/cnpg-1.27.4.yaml'
 try:
  with fetch(url) as r:data=r.read()
  local=(ROOT/'k8s/vendor/cnpg-1.27.4.yaml').read_bytes()
  results.append({'resource':'CNPG 1.27.4 vendor','url':url,'sha256':hashlib.sha256(local).hexdigest(),'matches_official':data==local,'status':'PASS_STATIC' if data==local else 'FAIL'})
 except Exception as e:results.append({'resource':'CNPG remote comparison','status':'NOT_RUN','reason':str(e)})
 out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps({'time':datetime.now(timezone.utc).isoformat(),'results':results},indent=2));print(out)
 return 1 if any(x['status']=='FAIL' for x in results) else 0
if __name__=='__main__':raise SystemExit(main())
