"""Change only the owned dig child status across HEAD/index/working copies."""
import json, os, re, subprocess, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
OUT=Path('C:/Users/danjo/source/repos/_codex_review_outputs/sentinel_dig_belt_axe_r81')
def git(*args, data=None, env=None):
    r=subprocess.run(['git','-C',str(ROOT),*args],input=data,capture_output=True,env=env,check=True)
    return r.stdout
head=git('rev-parse','HEAD').decode().strip()
env=dict(os.environ,GIT_INDEX_FILE=str(OUT/'reopen.index'))
git('read-tree',head,env=env)
p='PROJECT_WORK_ITEMS.json'; pattern=rb'("id"\s*:\s*"U-SEN-03"[\s\S]*?"status"\s*:\s*)"QA"'
updates=[]
for ref in (head+':'+p,':'+p,None):
    b=git('show',ref) if ref else (ROOT/p).read_bytes()
    matches=list(re.finditer(pattern,b)); assert len(matches)==1
    m=matches[0]; new=b[:m.start()]+m.group(1)+b'"open"'+b[m.end():]
    updates.append(new)
def blob(b):return git('hash-object','-w','--stdin',data=b).decode().strip()
git('update-index','--cacheinfo','100644,'+blob(updates[0])+','+p,env=env)
tree=git('write-tree',env=env).decode().strip()
commit=git('commit-tree',tree,'-p',head,'-m','Reopen U-SEN-03 after installed belt axe detachment report').decode().strip()
git('update-ref','-m','R81 owned child status','HEAD',commit,head)
git('update-index','--cacheinfo','100644,'+blob(updates[1])+','+p)
(ROOT/p).write_bytes(updates[2])
print('R81_REOPEN',commit)
