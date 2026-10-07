"""Commit this correction with an isolated index and only this ledger row."""
import os,subprocess,tempfile
from pathlib import Path
REPO=Path(__file__).resolve().parents[4]
def git(*args,env=None,input=None):
    r=subprocess.run(['git',*args],cwd=REPO,env=env,input=input,capture_output=True)
    if r.returncode:print(r.stdout.decode(errors='replace'));print(r.stderr.decode(errors='replace'));r.check_returncode()
    return r.stdout
paths=['art/vanguard/animation_review/javelin_palm_r105','art/vanguard/APPROVALS.md','art/vanguard/animation_review/CURRENT_REVIEW.json','art/vanguard/animation_review/GAME_STATE_CHECKLIST.md']
paths+=['art/vanguard/animation_review/javelin_grip_r104/'+n for n in ('README.md','manifest.json','media_review.json','rejection.json','record_review.py')]
marker='Correct spare shaft placement in original palm R105'
ledger=REPO/'WORK_LOG.md';working=ledger.read_text(encoding='utf-8');rows=[r for r in working.splitlines() if r.startswith('| 2026-10-07 | Sol (Codex, Vanguard chat) |') and marker in r];assert len(rows)==1
new='| 2026-10-07 | Sol (Codex, Vanguard chat) | ~~Correct spare shaft placement in original palm R105~~ | art/vanguard/animation_review/javelin_palm_r105/, javelin_grip_r104/, APPROVALS.md, CURRENT_REVIEW.json, GAME_STATE_CHECKLIST.md | R104 REJECTED; R85/R101/R102/R104 share actual shaft offset defect. R105 PROPOSED: only two spare translations, original body/arm/wrist/fingers/shield/angles unchanged; 313 saved poses and 312 rendered phases / four views plus six same-camera grip images checked; author review pending, no export/install. Walk/sprint grip correction queued after verdict |'
ledger.write_text(working.replace(rows[0],new,1),encoding='utf-8',newline='\n')
head=git('rev-parse','HEAD').decode().strip();old=git('show','HEAD:WORK_LOG.md').decode('utf-8');assert marker not in old
blob=git('hash-object','-w','--stdin',input=(old.rstrip()+'\n'+new+'\n').encode('utf-8')).decode().strip()
fd,index=tempfile.mkstemp(prefix='vanguard-r105-',suffix='.index');os.close(fd);os.unlink(index);env=os.environ.copy();env['GIT_INDEX_FILE']=index
try:
    git('read-tree','HEAD',env=env);git('add','--',*paths,env=env);git('update-index','--cacheinfo',f'100644,{blob},WORK_LOG.md',env=env)
    names=git('diff','--cached','--name-only',env=env).decode().splitlines();assert names and all(n=='WORK_LOG.md' or any(n==p or n.startswith(p+'/') for p in paths) for n in names)
    git('diff','--cached','--check',env=env)
    r=subprocess.run(['pwsh','-NoProfile','-File','tools/check_personal_paths.ps1','-Staged'],cwd=REPO,env=env,capture_output=True,text=True);print(r.stdout);print(r.stderr);r.check_returncode()
    assert git('rev-parse','HEAD').decode().strip()==head,'Another chat committed; rerun from current HEAD.'
    message='art(vanguard): fit actual spare shafts in original palm\n\nR105 follows author rejection of R104 (22270387): one spare is outside the grip. Audit R85, R101, R102 and R104 reveals inherited actual mesh-axis offsets missed by object-origin checks. Translate only the two spares into the unchanged fist; preserve the complete body, fingers, wrist, shield arm and shaft orientations.\n\nVerify 313 saved poses; inspect 312 phases across four full views and six same-camera grip images. Proposed for author review, no native export/install. Walk/sprint mount correction remains queued.\n\nAgent: Sol (ChatGPT Codex)'
    print(git('commit','-m',message,env=env).decode());git('reset','-q','HEAD','--',*paths);git('update-index','--cacheinfo',f'100644,{blob},WORK_LOG.md')
finally:Path(index).unlink(missing_ok=True)
