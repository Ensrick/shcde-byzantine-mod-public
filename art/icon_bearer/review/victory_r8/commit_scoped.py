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
paths.append('art/icon_bearer/review/victory_r6/CURRENT.json')
assert len(paths)<60 and all(Path(n).suffix in {'.py','.md','.json','.jpg','.gif','.mp4'} for n in paths),paths
before={n:(ROOT/n).read_bytes() for n in paths}
blobs={n:git(['hash-object','-w','--path='+n,'--stdin'],data=b).stdout.decode().strip() for n,b in before.items()}
subject='art(icon-bearer): correct banner physics and add cheer effort'
body='Author requests more natural banner movement and a little more effort. Actual R7 hanging geometry passes; duplicate legacy eagle print fails display. R11 preserves stable original native cloth material/constraints/forces and hides the stale binding master, drawing only the new native-conforming print. Same synchronous two raises, more chest/head and standard effort, original model/grips/fingers/feet protected. Reject and preserve R8/R9/R10 solver experiments, including failed zero-wind probe. Actual display RED/GREEN, stable-settings checks, equipped audit and full four-view/close-banner review retained. Author verdict/export/private Cheer/install remain open. No game/desktop interaction.'
scratch=ROOT/'runtime/icon-bearer/out/victory-natural-20261008';scratch.mkdir(parents=True,exist_ok=True)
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
