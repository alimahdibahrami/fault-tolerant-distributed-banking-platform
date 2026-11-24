import importlib.util,json
from pathlib import Path
import pytest,yaml

def script(name):
 p=Path('scripts/assignment3')/(name+'.py');s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
@pytest.mark.parametrize('bad',['different_image','wrong_id','not_ready','missing_app'])
def test_image_proof_is_bound_to_all_tested_workloads(bad):
 m=script('release_proof');pods={'items':[]}
 for app in ['gateway','coordinator','shard-a','shard-b']:
  pods['items'].append({'metadata':{'name':app,'labels':{'app':app}},'spec':{'containers':[{'name':'app','image':'banking:unit'}]},'status':{'containerStatuses':[{'name':'app','imageID':'docker://sha256:unit','ready':True}]}})
 if bad=='different_image':pods['items'][0]['spec']['containers'][0]['image']='banking:other'
 if bad=='wrong_id':pods['items'][0]['status']['containerStatuses'][0]['imageID']='docker://sha256:other'
 if bad=='not_ready':pods['items'][0]['status']['containerStatuses'][0]['ready']=False
 if bad=='missing_app':pods['items'].pop()
 with pytest.raises(AssertionError):m.verify_images(pods,'banking:unit','sha256:unit')

def test_zero_exit_or_summary_alone_is_not_live_proof(tmp_path):
 m=script('release_proof');(tmp_path/'kubernetes').mkdir()
 (tmp_path/'kubernetes/summary.json').write_text(json.dumps([{'id':f'E{i:02}','status':'PASS_LIVE'} for i in range(1,8)]))
 with pytest.raises(FileNotFoundError):m.live_results(tmp_path)

def test_network_policy_allows_gateway_coordinator_only():
 docs=list(yaml.safe_load_all(Path('k8s/banking.yaml').read_text()))
 policies=[d for d in docs if d['kind']=='NetworkPolicy'];assert len(policies)==2
 for p in policies:
  peers=p['spec']['ingress'][0]['from']
  assert {x['podSelector']['matchLabels']['app'] for x in peers}=={'gateway','coordinator'}
  assert 'security-denied' not in str(peers)

def test_generated_manifest_is_deterministic_and_uses_one_image(tmp_path):
 import subprocess,sys,os
 before=Path('k8s/banking.yaml').read_bytes()
 p=subprocess.run([sys.executable,'scripts/assignment3/render.py'],env={k:v for k,v in os.environ.items() if k!='BANK_IMAGE_REF'},capture_output=True,text=True)
 assert p.returncode==0
 assert Path('k8s/banking.yaml').read_bytes()==before
 docs=list(yaml.safe_load_all(before));images={d['spec']['template']['spec']['containers'][0]['image'] for d in docs if d['kind']=='Deployment'}
 assert len(images)==1
