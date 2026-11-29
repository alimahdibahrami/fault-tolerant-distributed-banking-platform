#!/usr/bin/env python3
"""Deterministic manifests; no live credentials. Run from repository root."""
import json
import os
from pathlib import Path
import yaml
N='banking-a3'
objects=[]
def add(kind,name,spec=None,api='v1',**extra):
 d={'apiVersion':api,'kind':kind,'metadata':{'name':name,'namespace':N}}
 if spec is not None:d['spec']=spec
 d.update(extra);objects.append(d);return d
add('Namespace',N)['metadata']={'name':N,'labels':{'assignment':'a3','isolated-lab':'true'}}
mapping={'version':1,'shards':[{'id':s,'first':first,'last':last,'replicas':[f'http://shard-{s.lower()}:8000']} for s,first,last in [('A','A0001','A1000'),('B','A1001','A2000')]]}
add('ConfigMap','bank-config',data={'shard_map.json':json.dumps(mapping,indent=2)})
add('ConfigMap','bank-schema',data={s+'.sql':Path('database/shard_'+s+'.sql').read_text() for s in ['a','b']})
for s in ['a','b']:
 add('Cluster','db-'+s,{'instances':2,'imageName':'ghcr.io/cloudnative-pg/postgresql:17.6',
  'enableSuperuserAccess':False,'primaryUpdateStrategy':'supervised',
  'managed':{'roles':[{'name':'bank','login':True,'inRoles':['pg_read_all_stats']}]},
  'affinity':{'enablePodAntiAffinity':False},
  'storage':{'size':'2Gi'},'resources':{'requests':{'cpu':'100m','memory':'256Mi'},'limits':{'cpu':'1000m','memory':'512Mi'}},
  'postgresql':{'parameters':{'max_prepared_transactions':'100','synchronous_commit':'remote_apply','wal_level':'replica','max_connections':'100'},'synchronous':{'method':'any','number':1,'dataDurability':'required'}},
  'bootstrap':{'initdb':{'database':'bank_'+s,'owner':'bank','secret':{'name':'db-'+s+'-app'}}}},api='postgresql.cnpg.io/v1')['metadata']['annotations']={'alpha.cnpg.io/failoverQuorum':'true'}

def env(name,value):return {'name':name,'value':value}
def secret(name,key):return {'name':name,'valueFrom':{'secretKeyRef':{'name':key,'key':'password'}}}
def pod(name,module,extraenv=None,state=False):
 labels={'app':name,'assignment':'a3'}
 container={'name':'app','image':os.getenv('BANK_IMAGE_REF','banking-a3:w2-e02gate'),'imagePullPolicy':'IfNotPresent',
 'command':['python','-m','uvicorn',f'bank_platform.{module}.app:app','--host','0.0.0.0','--port','8000','--timeout-graceful-shutdown','35'],
 'ports':[{'containerPort':8000,'name':'http'}],
 'env':[env('BANK_SERVICE_DISCOVERY','1'),env('SHARD_MAP_FILE','/app/config/shard_map.json')]+(extraenv or []),
 'resources':{'requests':{'cpu':'100m','memory':'96Mi'},'limits':{'cpu':'1000m','memory':'256Mi'}},
 'securityContext':{'allowPrivilegeEscalation':False,'readOnlyRootFilesystem':True,'capabilities':{'drop':['ALL']}},
 'startupProbe':{'httpGet':{'path':'/health','port':8000},'periodSeconds':3,'failureThreshold':40},
 'livenessProbe':{'httpGet':{'path':'/health','port':8000},'periodSeconds':10,'timeoutSeconds':3,'failureThreshold':6},
 'readinessProbe':{'httpGet':{'path':'/ready','port':8000},'periodSeconds':5,'timeoutSeconds':4,'failureThreshold':2},
 'lifecycle':{'preStop':{'exec':{'command':['python','-c','import time; time.sleep(5)']}}},
 'volumeMounts':[{'name':'config','mountPath':'/app/config','readOnly':True},{'name':'tmp','mountPath':'/tmp'}]}
 volumes=[{'name':'config','configMap':{'name':'bank-config'}},{'name':'tmp','emptyDir':{}}]
 if state:
  container['volumeMounts'].append({'name':'journal','mountPath':'/app/state'})
  volumes.append({'name':'journal','persistentVolumeClaim':{'claimName':'coordinator-journal'}})
 spec={'replicas':1 if state else 2,'selector':{'matchLabels':{'app':name}},
 'strategy':{'type':'Recreate'} if state else {'type':'RollingUpdate','rollingUpdate':{'maxUnavailable':0,'maxSurge':1}},
 'template':{'metadata':{'labels':labels,'annotations':{'prometheus.io/scrape':'true','prometheus.io/port':'8000'}},
 'spec':{'automountServiceAccountToken':False,'terminationGracePeriodSeconds':50,
 'securityContext':{'runAsNonRoot':True,'runAsUser':10001,'runAsGroup':10001,'fsGroup':10001,'seccompProfile':{'type':'RuntimeDefault'}},'containers':[container],'volumes':volumes}}}
 add('Deployment',name,spec,api='apps/v1')
 add('Service',name,{'selector':{'app':name},'ports':[{'port':8000,'targetPort':8000}]})
 if not state:
  add('PodDisruptionBudget',name,{'minAvailable':1,'selector':{'matchLabels':{'app':name}}},api='policy/v1')
  add('HorizontalPodAutoscaler',name,{'scaleTargetRef':{'apiVersion':'apps/v1','kind':'Deployment','name':name},'minReplicas':2,'maxReplicas':6,'metrics':[{'type':'Resource','resource':{'name':'cpu','target':{'type':'Utilization','averageUtilization':60}}}], 'behavior':{'scaleDown':{'stabilizationWindowSeconds':60}}},api='autoscaling/v2')
for s in ['a','b']:
 pod('shard-'+s,'shard',[env('SHARD_ID',s.upper()),env('BANK_REQUIRE_SYNC_STANDBY','1'),{'name':'REPLICA_ID','valueFrom':{'fieldRef':{'fieldPath':'metadata.name'}}},env('BANK_DB_HOST','db-'+s+'-rw'),env('BANK_DB_NAME','bank_'+s),env('BANK_DB_USER','bank'),secret('BANK_DB_PASSWORD','db-'+s+'-app')])
 # Migration runs as application owner via TLS password, after sync standby is available.
 add('Job','migrate-'+s,{'backoffLimit':12,'template':{'metadata':{'labels':{'app':'migrate-'+s}},'spec':{'restartPolicy':'OnFailure','automountServiceAccountToken':False,
 'containers':[{'name':'migrate','image':'postgres:17.6-bookworm','command':['psql','-X','-v','ON_ERROR_STOP=1','-f','/schema/'+s+'.sql'],
 'env':[env('PGHOST','db-'+s+'-rw'),env('PGDATABASE','bank_'+s),env('PGUSER','bank'),env('PGSSLMODE','require'),secret('PGPASSWORD','db-'+s+'-app')],
 'resources':{'requests':{'cpu':'50m','memory':'64Mi'},'limits':{'cpu':'500m','memory':'128Mi'}},
 'volumeMounts':[{'name':'schema','mountPath':'/schema','readOnly':True}]}], 'volumes':[{'name':'schema','configMap':{'name':'bank-schema'}}]}}},api='batch/v1')
add('PersistentVolumeClaim','coordinator-journal',{'accessModes':['ReadWriteOnce'],'resources':{'requests':{'storage':'1Gi'}}})
pod('coordinator','coordinator',[env('COORDINATOR_DB_PATH','/app/state/coordinator.sqlite3'),env('COORDINATOR_RECOVERY_INTERVAL','2')],state=True)
pod('gateway','gateway',[env('COORDINATOR_URL','http://coordinator:8000'),env('GATEWAY_HEALTH_INTERVAL','2'),env('BANK_REQUIRE_TRANSACTION_ID','1')])
add('Service','gateway-external',{'type':'NodePort','selector':{'app':'gateway'},'ports':[{'port':8000,'targetPort':8000,'nodePort':30081}]})
# Narrow ingress to shards is the enforced restriction. DB ingress includes the
# operator and API-server-managed probes; egress unrestricted for CNPG management.
for s in ['a','b']:
 add('NetworkPolicy','shard-'+s+'-ingress',{'podSelector':{'matchLabels':{'app':'shard-'+s}},'policyTypes':['Ingress'], 'ingress':[{'from':[{'podSelector':{'matchLabels':{'app':'gateway'}}},{'podSelector':{'matchLabels':{'app':'coordinator'}}}], 'ports':[{'protocol':'TCP','port':8000}]}]},api='networking.k8s.io/v1')
Path('k8s/banking.yaml').write_text(yaml.safe_dump_all(objects,sort_keys=False))
print(f'rendered {len(objects)} resources')
