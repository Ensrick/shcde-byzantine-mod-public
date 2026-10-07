"""Commit this correction through an isolated index; preserve other chats' staging."""
import os, subprocess, tempfile
from pathlib import Path

REPO=Path(__file__).resolve().parents[4]
def git(*args,env=None,input=None):
    result=subprocess.run(['git',*args],cwd=REPO,env=env,input=input,capture_output=True)
    if result.returncode:
        print(result.stdout.decode('utf-8',errors='replace'));print(result.stderr.decode('utf-8',errors='replace'))
        result.check_returncode()
    return result.stdout

paths=['art/vanguard/animation_review/javelin_grip_r104',
       'art/vanguard/APPROVALS.md','art/vanguard/animation_review/CURRENT_REVIEW.json',
       'art/vanguard/animation_review/GAME_STATE_CHECKLIST.md']
paths += ['art/vanguard/animation_review/javelin_idle_r103/'+name for name in
          ['README.md','manifest.json','manifest_javelin1.json','manifest_javelin2.json',
           'manifest_javelin3.json','media_review.json','rejection.json']]
marker='| 2026-10-07 | Sol (Codex, Vanguard chat) | Correct rejected R103 shield arm and restore approved javelin grip R104 |'
ledger=REPO/'WORK_LOG.md'
working=ledger.read_text(encoding='utf-8')
rows=[r for r in working.splitlines() if r.startswith('| 2026-10-07 | Sol (Codex, Vanguard chat) |') and 'Correct rejected R103 shield arm and restore approved javelin grip R104' in r]
assert len(rows)==1
new='| 2026-10-07 | Sol (Codex, Vanguard chat) | ~~Correct rejected R103 shield arm and restore approved javelin grip R104~~ | art/vanguard/animation_review/javelin_grip_r104/, javelin_idle_r103/, APPROVALS.md, CURRENT_REVIEW.json, GAME_STATE_CHECKLIST.md | R103 REJECTED by author; R104 PROPOSED restores approved R85 arm/forearm shield/spare angles on R37 idle with R102 appearance; original hands preserved; second spare slides 0.07196 m along shaft for floor clearance; 313 saved samples and 312 rendered phases / four full views checked; author review pending, no export/install |'
ledger.write_text(working.replace(rows[0],new,1),encoding='utf-8',newline='\n')
head=git('rev-parse','HEAD').decode().strip()
headledger=git('show','HEAD:WORK_LOG.md').decode('utf-8')
assert marker not in headledger
blob=git('hash-object','-w','--stdin',input=(headledger.rstrip()+'\n'+new+'\n').encode('utf-8')).decode().strip()
fd,index=tempfile.mkstemp(prefix='vanguard-r104-',suffix='.index');os.close(fd);os.unlink(index)
env=os.environ.copy();env['GIT_INDEX_FILE']=index
try:
    git('read-tree','HEAD',env=env)
    git('add','--',*paths,env=env)
    git('update-index','--cacheinfo',f'100644,{blob},WORK_LOG.md',env=env)
    names=git('diff','--cached','--name-only',env=env).decode().splitlines()
    assert names and all(n=='WORK_LOG.md' or any(n==p or n.startswith(p+'/') for p in paths) for n in names)
    git('diff','--cached','--check',env=env)
    check=subprocess.run(['pwsh','-NoProfile','-File','tools/check_personal_paths.ps1','-Staged'],cwd=REPO,env=env,capture_output=True,text=True)
    print(check.stdout.strip());print(check.stderr.strip());check.check_returncode()
    assert git('rev-parse','HEAD').decode().strip()==head, 'Another chat committed; rerun from new HEAD.'
    message='art(vanguard): restore approved javelin carry in relaxed idle\n\nRecord author rejection of R103 and restore the R85 left arm, forearm-mounted shield and original spare angles on the R37 relaxed body with current R102 appearance. Preserve original hands; raise one spare 0.07196 m only along its shaft for floor clearance.\n\nCheck 313 saved poses and inspect 312 rendered phases across four complete views. Correction is proposed for author review; no native export or install.\n\nAgent: Sol (ChatGPT Codex)'
    print(git('commit','-m',message,env=env).decode())
    # Bring only our paths in the shared index to the new HEAD. Others stay staged.
    git('reset','-q','HEAD','--',*paths)
    git('update-index','--cacheinfo',f'100644,{blob},WORK_LOG.md')
finally:
    Path(index).unlink(missing_ok=True)
