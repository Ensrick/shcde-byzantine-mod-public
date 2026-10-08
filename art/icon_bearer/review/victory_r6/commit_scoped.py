"""Commit only the victory package/owned rows; preserve the shared index."""
import os
import re
import subprocess
import uuid
import json
from pathlib import Path
from record_review import ROOT,HERE,LEDGERS,transformed

def git(args,data=None,env=None,check=True):
    return subprocess.run(['git',*args],input=data,cwd=ROOT,env=env,check=check,capture_output=True)
current=json.loads((HERE/'CURRENT.json').read_text(encoding='utf-8'))
assert current['state']=='PROPOSED_3D' and not current['installed']
paths=[p.relative_to(ROOT).as_posix() for p in HERE.rglob('*') if p.is_file() and '__pycache__' not in p.parts]
assert len(paths)<35,paths
before={n:(ROOT/n).read_bytes() for n in paths}
blobs={n:git(['hash-object','-w','--path='+n,'--stdin'],data=b).stdout.decode().strip() for n,b in before.items()}
subject='art(icon-bearer): synchronize vigorous sword and banner cheer'
body='Author asks for sharper motion and both hands acting together. Retains complete CC0 two-pump cheer, current geometry/palms/fingers, planted feet and approved appearance. Nonuniform source retiming and one world-space accent pulse coordinate the sword, stronger torso and standard motion; fresh weighted native cloak/banner simulation. R5 and initial R6 saved-action timing regressions fail; R7 passes. Complete four-view production media and saved-scene audits retained. Author review, all-facing/mask export, exact-unit private developer route and install remain open. No game/desktop interaction.'
scratch=ROOT/'runtime/icon-bearer/out/victory-vigor-20261007';scratch.mkdir(parents=True,exist_ok=True)
for attempt in range(10):
    base=git(['rev-parse','HEAD']).stdout.decode().strip()
    shared=transformed({n:git(['show',base+':'+n]).stdout for n in LEDGERS},current)
    env=dict(os.environ,GIT_INDEX_FILE=str(scratch/('scoped-index-'+uuid.uuid4().hex)))
    git(['read-tree',base],env=env);owned=dict(blobs)
    for n,b in shared.items():owned[n]=git(['hash-object','-w','--path='+n,'--stdin'],data=b).stdout.decode().strip()
    for n,b in owned.items():git(['update-index','--add','--cacheinfo','100644,'+b+','+n],env=env)
    changed=set(git(['diff','--cached','--name-only',base],env=env).stdout.decode().splitlines())
    assert changed<=set(paths+list(LEDGERS)),changed
    diff=git(['diff','--cached','-U0',base],env=env).stdout.decode('utf-8')
    bad=[l for l in diff.splitlines() if l.startswith('+') and re.search(r'Users[\\/]+[A-Za-z]+[\\/]|claude[.]ai/code/session',l)]
    assert not bad,'Personal path privacy guard: '+repr(bad)
    git(['diff','--cached','--check',base],env=env)
    assert all((ROOT/n).read_bytes()==b for n,b in before.items()),'Concurrent own package modification'
    tree=git(['write-tree'],env=env).stdout.decode().strip()
    new=git(['commit-tree',tree,'-p',base,'-m',subject,'-m',body,'-m','Agent: Sol (ChatGPT Codex)']).stdout.decode().strip()
    result=git(['update-ref','-m',subject,'HEAD',new,base],check=False)
    if result.returncode==0:print('SCOPED_COMMIT='+new);break
else:raise RuntimeError('Concurrent HEAD prevented scoped commit')
old_index={n:git(['show',':'+n]).stdout for n in LEDGERS}
normal=transformed(dict(old_index),current)
for n,b in normal.items():
    assert git(['show',':'+n]).stdout==old_index[n],'Concurrent index write: '+n
    blob=git(['hash-object','-w','--path='+n,'--stdin'],data=b).stdout.decode().strip()
    git(['update-index','--add','--cacheinfo','100644,'+blob+','+n])
for n,b in blobs.items():git(['update-index','--add','--cacheinfo','100644,'+b+','+n])
print('Only owned paths/rows committed; other staged/worktree edits preserved.')
