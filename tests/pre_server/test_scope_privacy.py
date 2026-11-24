import importlib.util,json
from pathlib import Path
import pytest

def script(name):
 p=Path('scripts/assignment3')/(name+'.py');s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
@pytest.mark.parametrize('require_namespace',[True,False])
@pytest.mark.parametrize('case',['wrong_profile','wrong_node','wrong_namespace'])
def test_scope_guard_rejects_production_lookalikes(monkeypatch,case,require_namespace):
 m=script('guard_scope')
 def call(cmd):
  if cmd[0]=='minikube':return {'Host':'Running','Kubelet':'Running','APIServer':'Running','Kubeconfig':'Misconfigured' if case=='wrong_profile' else 'Configured'}
  if 'nodes' in cmd:return {'items':[{'metadata':{'uid':'test','labels':{'minikube.k8s.io/name':'production' if case=='wrong_node' else 'banking-a3'}}}]}
  return {'metadata':{'labels':{'isolated-lab':'false' if case=='wrong_namespace' else 'true'}}}
 monkeypatch.setattr(m,'run',call)
 with pytest.raises(RuntimeError):m.assert_scope(require_namespace)

def test_collector_excludes_credentials_and_symlinks(tmp_path,monkeypatch):
 import zipfile
 m=script('collect_evidence');monkeypatch.setattr(m.shutil,'which',lambda _:None)
 (tmp_path/'kubeconfig.json').write_text('sensitive')
 (tmp_path/'security.json').write_text('{"password":"private-value","amount":5}')
 (tmp_path/'deploy.log').symlink_to(tmp_path/'kubeconfig.json')
 result=m.collect(tmp_path)
 with zipfile.ZipFile(result['file']) as z:
  assert not any('kubeconfig' in n or n.endswith('deploy.log') for n in z.namelist())
  assert 'private-value' not in ''.join(z.read(n).decode() for n in z.namelist())

def test_prefixed_log_json_and_private_keys_are_redacted():
 m=script('collect_evidence')
 assert 'private-value' not in m.sanitize('INFO {"password":"private-value","amount":2}')
 secret='-----BEGIN '+'PRIVATE KEY-----\nprivate-value\n-----END '+'PRIVATE KEY-----'
 assert 'private-value' not in m.sanitize(secret)


def test_missing_docker_has_action_without_installing(monkeypatch):
 m=script('host_preflight');monkeypatch.setattr(m.shutil,'which',lambda _:None)
 monkeypatch.setattr(m.subprocess,'run',lambda *a,**k:pytest.fail('No installation/runtime attempt is allowed'))
 r=m.inspect_host();check=next(c for c in r['checks'] if c['check']=='docker_server')
 assert check['status']=='ACTION_REQUIRED' and r['read_only'] is True
