"""Commit only this review work and its row, preserving other chats' changes."""
import os,subprocess,tempfile
from pathlib import Path
REPO=Path(__file__).resolve().parents[4]
def git(*args,env=None,input=None):
 r=subprocess.run(['git',*args],cwd=REPO,env=env,input=input,capture_output=True)
 if r.returncode:print(r.stdout.decode(errors='replace'));print(r.stderr.decode(errors='replace'));r.check_returncode()
 return r.stdout
paths=['art/vanguard/animation_review/javelin_palm_r105','art/vanguard/animation_review/javelin_carry_r106','art/vanguard/animation_review/javelin_alert_r107','art/vanguard/APPROVALS.md','art/vanguard/animation_review/CURRENT_REVIEW.json','art/vanguard/animation_review/GAME_STATE_CHECKLIST.md']
assert (REPO/paths[2]/'media_review.json').is_file()
marker='Record R105 approval and prepare equipped carry follow-ups R106/R107'
ledger=REPO/'WORK_LOG.md';working=ledger.read_text(encoding='utf-8');rows=[r for r in working.splitlines() if r.startswith('| 2026-10-07 | Sol (Codex, Vanguard chat) |') and marker in r];assert len(rows)==1
new='| 2026-10-07 | Sol (Codex, Vanguard chat) | ~~Record R105 approval and prepare equipped carry follow-ups R106/R107~~ | art/vanguard/animation_review/javelin_palm_r105/, javelin_carry_r106/, javelin_alert_r107/, APPROVALS.md, CURRENT_REVIEW.json, GAME_STATE_CHECKLIST.md | R105 author-approved. R106 spare-only walk/sprint corrections rechecked: 161/81 saved poses, 160/80 material images over four views, original gait/60fps timing preserved. R107 PROPOSED alert idle with fitted complete prethrow right chain and weapon, approved left grip/full idle preserved: 313 saved poses, 312 material images/four views inspected; author review pending. No native export/install |'
ledger.write_text(working.replace(rows[0],new,1),encoding='utf-8',newline='\n')
head=git('rev-parse','HEAD').decode().strip();old=git('show','HEAD:WORK_LOG.md').decode('utf-8');assert marker not in old
blob=git('hash-object','-w','--stdin',input=(old.rstrip()+'\n'+new+'\n').encode()).decode().strip()
fd,index=tempfile.mkstemp(prefix='vanguard-r107-',suffix='.index');os.close(fd);os.unlink(index);env=os.environ.copy();env['GIT_INDEX_FILE']=index
try:
 git('read-tree','HEAD',env=env);git('add','--',*paths,env=env);git('update-index','--cacheinfo',f'100644,{blob},WORK_LOG.md',env=env)
 names=git('diff','--cached','--name-only',env=env).decode().splitlines();assert names and all(n=='WORK_LOG.md' or any(n==p or n.startswith(p+'/') for p in paths) for n in names)
 git('diff','--cached','--check',env=env)
 r=subprocess.run(['pwsh','-NoProfile','-File','tools/check_personal_paths.ps1','-Staged'],cwd=REPO,env=env,capture_output=True,text=True);print(r.stdout);print(r.stderr);r.check_returncode()
 assert git('rev-parse','HEAD').decode().strip()==head,'Another chat committed; rerun from current HEAD.'
 message='art(vanguard): retain grip fix and prepare equipped alert idle\n\nRecord the author acceptance of R105 corrected spare grip and relaxed idle. Apply only those spare translations to original equipped walk/sprint, preserving complete source motion and review cadence. Independently recheck saved poses and all four material views.\n\nPrepare R107 alert idle from the complete approved idle with the R85 early prethrow right chain and actual held weapon frame. Preserve original fingers, appearance and corrected left shield/spare grip. Reject the lowered frame-1 trial. Verify 313 saved poses and inspect 312 material phases across four views. R107 remains proposed for author review; no native export/install.\n\nAgent: Sol (ChatGPT Codex)'
 print(git('commit','-m',message,env=env).decode());git('reset','-q','HEAD','--',*paths);git('update-index','--cacheinfo',f'100644,{blob},WORK_LOG.md')
finally:Path(index).unlink(missing_ok=True)
