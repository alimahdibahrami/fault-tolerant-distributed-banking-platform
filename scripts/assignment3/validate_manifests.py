#!/usr/bin/env python3
"""Offline CNPG CRD structural validation, plus manifest safety invariants.
Does not substitute for kubectl server dry-run or a running cluster.
"""
from pathlib import Path
import json,yaml,jsonschema
root=Path(__file__).resolve().parents[2]
vendor=list(yaml.safe_load_all((root/'k8s/vendor/cnpg-1.27.4.yaml').read_text()))
crd=next(d for d in vendor if d and d.get('kind')=='CustomResourceDefinition' and d['metadata']['name']=='clusters.postgresql.cnpg.io')
schema=next(v['schema']['openAPIV3Schema'] for v in crd['spec']['versions'] if v['name']=='v1')
resources=list(yaml.safe_load_all((root/'k8s/banking.yaml').read_text()))
results=[]
for d in resources:
 if d['kind']=='Cluster':
  jsonschema.validate(d,schema);results.append({'kind':d['kind'],'name':d['metadata']['name'],'schema':'CNPG 1.27.4 CRD','status':'PASS_STATIC'})
assert len({(d['kind'],d['metadata']['name']) for d in resources})==len(resources)
print(json.dumps({'scope':'offline structural validation only','resource_count':len(resources),'results':results},indent=2))
