#!/usr/bin/env python3
"""Freeze installed Linux/Python runtime dependency closure; no upgrades or network."""
from pathlib import Path
from importlib.metadata import distribution
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
root=Path(__file__).resolve().parents[2]
queue=[Requirement(s.strip()) for s in (root/'requirements.txt').read_text().splitlines() if s.strip() and not s.startswith('#')]
seen={};versions={}
while queue:
 req=queue.pop();name=canonicalize_name(req.name);extras=set(req.extras)|{''}
 if name in seen and extras<=seen[name]:continue
 seen.setdefault(name,set()).update(extras)
 dist=distribution(name);versions[name]=dist.version
 for text in dist.requires or []:
  child=Requirement(text)
  if child.marker is None or any(child.marker.evaluate({'extra':extra}) for extra in seen[name]):queue.append(child)
(root/'constraints-runtime.txt').write_text('# Tested Linux / Python 3.12 runtime closure; regenerate and retest for other targets.\n'+'\n'.join(f'{name}=={versions[name]}' for name in sorted(versions))+'\n')
print(len(versions),'runtime packages pinned to installed tested versions')
