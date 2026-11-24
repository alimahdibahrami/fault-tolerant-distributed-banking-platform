#!/usr/bin/env python3
"""Execute final available offline checks with command/exit-code evidence."""
import json,subprocess,sys,time,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--output',default='evidence/pre_server/release_checks');args=p.parse_args()
out=ROOT/args.output
out.mkdir(parents=True,exist_ok=False)
commands=[('pytest.log',[sys.executable,'-m','pytest','tests','-q']),('cnpg.json',[sys.executable,'scripts/assignment3/validate_manifests.py']),('vendor.log',['sha256sum','-c','k8s/vendor/SHA256SUMS']),('compile.log',[sys.executable,'-m','compileall','-q','bank_platform','client','scripts/assignment3']),('pip-check.log',[sys.executable,'-m','pip','check'])]
commands +=[(p.stem+'-syntax.log',['bash','-n',str(p)]) for p in sorted(Path('scripts/assignment3').glob('*.sh'))]
results=[]
for name,cmd in commands:
 started=time.monotonic()
 with (out/name).open('w') as f:r=subprocess.run(cmd,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
 results.append({'command':cmd,'returncode':r.returncode,'seconds':time.monotonic()-started,'evidence':name})
(out/'commands.json').write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2))
raise SystemExit(1 if any(x['returncode'] for x in results) else 0)
