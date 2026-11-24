"""Subprocess mocks test cleanup only. Their fixtures are NOT live evidence."""
import importlib.util,json,sys
from pathlib import Path
from types import SimpleNamespace
import pytest

@pytest.mark.parametrize('failure',['build','deploy','experiments','collection','interrupt'])
def test_owned_resources_are_cleaned_on_failure(tmp_path,monkeypatch,failure):
 monkeypatch.syspath_prepend(str(Path('scripts/assignment3').resolve()))
 spec=importlib.util.spec_from_file_location('pre_runner',Path('scripts/assignment3/run_w2.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 monkeypatch.setattr(m,'ROOT',tmp_path);monkeypatch.setattr(m,'application_fingerprint',lambda:'test-source')
 monkeypatch.setattr(sys,'argv',['runner','--output','evidence/test-run'])
 calls=[]
 def run(cmd,**kwargs):
  calls.append(cmd)
  if cmd[0]=='docker':kwargs['stdout'].write('{"Version":"test"}')
  stage=cmd[-1] if cmd[0]=='bash' else ('experiments' if any('experiments.py' in str(x) for x in cmd) else '')
  if stage=='experiments' and failure=='interrupt':raise KeyboardInterrupt()
  return SimpleNamespace(returncode=17 if stage==failure or (failure=='collection' and stage=='experiments') else 0)
 monkeypatch.setattr(m.subprocess,'run',run)
 monkeypatch.setattr(m.subprocess,'check_output',lambda cmd,**kw:'sha256:test' if cmd[0]=='docker' else '{"items":[]}')
 monkeypatch.setattr(m,'assert_scope',lambda **kw:{'profile':'banking-a3'})
 monkeypatch.setattr(m,'verify_images',lambda *a:{'verified':True})
 class Forward:
  def poll(self):return None
  def terminate(self):calls.append(['forward','terminate'])
  def wait(self,**kw):return 0
 monkeypatch.setattr(m.subprocess,'Popen',lambda *a,**kw:Forward())
 monkeypatch.setattr(m.httpx,'get',lambda *a,**kw:SimpleNamespace(status_code=200))
 def collect(out,diagnostics=True):
  if failure=='collection' and diagnostics:raise OSError('synthetic collector failure')
  return {'file':'synthetic-unit-export'}
 monkeypatch.setattr(m,'collect',collect)
 # In the collection case, failure of experiments still must not prevent export/stop.
 assert m.main()==2
 assert ['minikube','stop','-p','banking-a3'] in calls
 if failure in ('experiments','collection','interrupt'):assert ['forward','terminate'] in calls
 state=json.loads((tmp_path/'evidence/test-run/run-summary.json').read_text());assert state['status']=='FAIL'

def test_two_runs_in_same_instant_preserve_both_outputs(tmp_path,monkeypatch):
 monkeypatch.syspath_prepend(str(Path('scripts/assignment3').resolve()))
 spec=importlib.util.spec_from_file_location('pre_runner_repeat',Path('scripts/assignment3/run_w2.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 monkeypatch.setattr(m,'ROOT',tmp_path);monkeypatch.setattr(m,'application_fingerprint',lambda:'test-source')
 monkeypatch.setattr(sys,'argv',['runner'])
 monkeypatch.setattr(m,'datetime',SimpleNamespace(now=lambda _:SimpleNamespace(strftime=lambda _: 'same-instant')))
 monkeypatch.setattr(m.subprocess,'run',lambda *a,**k:SimpleNamespace(returncode=2))
 monkeypatch.setattr(m,'collect',lambda *a,**k:{'file':'synthetic-unit-export'})
 assert m.main()==2 and m.main()==2
 assert len(list((tmp_path/'evidence/live/runs').glob('*/run-summary.json')))==2
