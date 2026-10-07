"""Stage only this round's row in the shared ledger, preserving unrelated edits."""
import subprocess
from pathlib import Path
REPO=Path(__file__).resolve().parents[4];path=REPO/'WORK_LOG.md'
marker='| 2026-10-07 | Sol (Codex, Vanguard chat) | Record R102 sprint approval and prepare equipped relaxed idle R103 |'
working=path.read_text(encoding='utf-8');rows=[r for r in working.splitlines() if r.startswith(marker)];assert len(rows)==1
new='| 2026-10-07 | Sol (Codex, Vanguard chat) | ~~Record R102 sprint approval and prepare equipped relaxed idle R103~~ | art/vanguard/animation_review/javelin_sprint_r102/approval.json, javelin_idle_r103/, APPROVALS.md, CURRENT_REVIEW.json, GAME_STATE_CHECKLIST.md | R102 three-javelin sprint 3D-APPROVED adb63100; R103 equipped relaxed idle PROPOSED, R37 full action preserved except four-degree left shoulder carry swing; original hands unchanged; 313 saved samples and 312 material poses / four complete views checked; 2/1 copies prepared, author review pending; no export/install |'
path.write_text(working.replace(rows[0],new,1),encoding='utf-8',newline='\n')
head=subprocess.run(['git','show','HEAD:WORK_LOG.md'],cwd=REPO,check=True,capture_output=True,text=True,encoding='utf-8').stdout
matches=[r for r in head.splitlines() if r.startswith(marker)];assert len(matches)<=1
staged=head.replace(matches[0],new,1) if matches else head.rstrip()+'\n'+new+'\n'
blob=subprocess.run(['git','hash-object','-w','--stdin'],cwd=REPO,input=staged.encode('utf-8'),check=True,capture_output=True).stdout.decode().strip()
subprocess.run(['git','update-index','--cacheinfo',f'100644,{blob},WORK_LOG.md'],cwd=REPO,check=True)
print('Staged only the completed R103 ledger row.')
