"""Commit this correction, with only this session's shared ledger sections."""
import os,subprocess,tempfile
from pathlib import Path
REPO=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
def git(*args,env=None,input=None):
 r=subprocess.run(['git',*args],cwd=REPO,env=env,input=input,capture_output=True)
 if r.returncode:print(r.stdout.decode(errors='replace'));print(r.stderr.decode(errors='replace'));r.check_returncode()
 return r.stdout
paths=['art/vanguard/animation_review/javelin_attentive_r108','art/vanguard/APPROVALS.md','art/vanguard/animation_review/CURRENT_REVIEW.json','art/vanguard/animation_review/GAME_STATE_CHECKLIST.md']
paths+=['art/vanguard/animation_review/javelin_alert_r107/'+n for n in ('README.md','manifest.json','media_review.json','record_review.py','record_role_verdict.py','role_verdict.json')]
assert (HERE/'media_review.json').is_file()
marker='Lower equipped alert hold R108; retain R107 ranged stance';ledger=REPO/'WORK_LOG.md';working=ledger.read_text(encoding='utf-8');rows=[r for r in working.splitlines() if r.startswith('| 2026-10-07 | Sol (Codex, Vanguard chat) |') and marker in r];assert len(rows)==1
new='| 2026-10-07 | Sol (Codex, Vanguard chat) | ~~Lower equipped alert hold R108; retain R107 ranged stance~~ | art/vanguard/animation_review/javelin_attentive_r108/, javelin_alert_r107/, APPROVALS.md, CURRENT_REVIEW.json, GAME_STATE_CHECKLIST.md; own DESIGN section | R107 retained as author-selected ranged combat stance reference, not alert idle. R108 PROPOSED lower attentive hold: complete original idle/left grip/shield preserved, complete source right carry chain and actual fitted weapon at R85 frame5; 313 saved poses and 312 material phases/four views inspected. Author review pending; no native export/install |'
ledger.write_text(working.replace(rows[0],new,1),encoding='utf-8',newline='\n')
head=git('rev-parse','HEAD').decode().strip();old=git('show','HEAD:WORK_LOG.md');assert marker.encode() not in old
blobs={'WORK_LOG.md':git('hash-object','-w','--stdin',input=old.rstrip()+b'\n'+new.encode()+b'\n').decode().strip()}
section=(HERE/'design_section.txt').read_bytes();design=git('show','HEAD:DESIGN.md');assert section.strip() not in design;blobs['DESIGN.md']=git('hash-object','-w','--stdin',input=design+section).decode().strip()
fd,index=tempfile.mkstemp(prefix='vanguard-r108-',suffix='.index');os.close(fd);os.unlink(index);env=os.environ.copy();env['GIT_INDEX_FILE']=index
try:
 git('read-tree','HEAD',env=env);git('add','--',*paths,env=env)
 for path,blob in blobs.items():git('update-index','--cacheinfo',f'100644,{blob},{path}',env=env)
 names=git('diff','--cached','--name-only',env=env).decode().splitlines();assert names and all(n in blobs or any(n==p or n.startswith(p+'/') for p in paths) for n in names)
 git('diff','--cached','--check',env=env)
 r=subprocess.run(['pwsh','-NoProfile','-File','tools/check_personal_paths.ps1','-Staged'],cwd=REPO,env=env,capture_output=True,text=True);print(r.stdout);print(r.stderr);r.check_returncode()
 assert git('rev-parse','HEAD').decode().strip()==head,'Another chat committed; rerun from current HEAD.'
 message='art(vanguard): lower javelin hold for attentive idle\n\nAuthor: "He doesn\'t need to have his javelin raised that much, but that\'s a good combat stance for ranged attacks. The alert stance is idle, but paying attention". Preserve R107 (af5f1b28) as a ranged-combat stance reference, without alert-idle or full-action approval.\n\nR108 lowers the complete right chain using R85 frame5 and its actual fitted weapon. Preserve the original full slow idle, corrected left grip, shield, fingers and appearance. Independently check 313 saved poses and inspect 312 phases across four complete material views. Proposed for author review; no native export/install.\n\nAgent: Sol (ChatGPT Codex)'
 print(git('commit','-m',message,env=env).decode());git('reset','-q','HEAD','--',*paths)
 for path,blob in blobs.items():git('update-index','--cacheinfo',f'100644,{blob},{path}')
finally:Path(index).unlink(missing_ok=True)
