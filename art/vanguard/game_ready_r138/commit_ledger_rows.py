"""Commit only this delivery's generated ledger lines, preserving foreign edits."""
import argparse,json,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2]
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
path=R/'ISSUES.md';head=subprocess.check_output(['git','show','HEAD:ISSUES.md'],cwd=R).decode();work=path.read_text()
rows=[]
for id in ['U-VAN-03','U-VAN-12','U-VAN-14']:
 prefix='| '+id+' -';before=[x for x in head.splitlines() if x.startswith(prefix)];after=[x for x in work.splitlines() if x.startswith(prefix)]
 assert len(before)==len(after)==1
 if before[0]!=after[0]:
  assert work.count(after[0])==1;work=work.replace(after[0],before[0])
  rows.append({'path':'ISSUES.md','text':'','replace':[[before[0],after[0]]]})
path.write_text(work)
a.out.mkdir(parents=True,exist_ok=False)
spec={'whole':['art/vanguard/game_ready_r138/record_checkpoint.py','art/vanguard/game_ready_r138/commit_ledger_rows.py','art/vanguard/game_ready_r138/DELIVERY.md'],'rows':rows}
(a.out/'spec.json').write_text(json.dumps(spec,indent=2)+'\n')
(a.out/'message.txt').write_text('Record bounded Vanguard delivery and owned generated ledger rows\n\nAgent: Sol (ChatGPT Codex)\n')
subprocess.run([sys.executable,'-X','utf8',str(R/'tools/git/rowcommit.py'),str(R),str(a.out/'spec.json'),str(a.out/'message.txt')],cwd=R,check=True)
