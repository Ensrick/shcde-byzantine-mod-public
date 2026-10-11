"""Commit only the R154 delivery mirror row and Git-lock recovery helper."""
import json,subprocess
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3];P=O.relative_to(R).as_posix()
git=lambda *args:subprocess.check_output(['git','-C',str(R),*args])
path=R/'ISSUES.md';before=path.read_bytes();head=git('show','HEAD:ISSUES.md')
def line(data):
 rows=[v for v in data.splitlines() if v.startswith(b'| U-BOR-01 -')]
 assert len(rows)==1
 return rows[0]
old,new=line(head),line(before);assert old!=new and b'R154 saddle-secure' in new
assert before.count(new)==1
index=git('show',':ISSUES.md');assert index.count(old)==1,'Shared staged mirror changed; inspect before retrying'
# rowcommit expects the old owned row in every version; restore only this row
# locally before applying its exact replacement to HEAD/index/worktree together.
path.write_bytes(before.replace(new,old))
spec={'whole':[P+'/'+n for n in ('.gitignore','recover_commit.py','mirror_commit.py')],'rows':[{'path':'ISSUES.md','text':'','replace':[[old.decode(),new.decode()]]}]}
(O/'mirror_spec.json').write_text(json.dumps(spec,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
(O/'mirror_message.txt').write_text('record(border-rider): synchronize saddle carry review evidence\n\nR154 source art f882debf; update only U-BOR-01 generated mirror.\nRecord safe exact-row recovery after another session held index.lock.\nNo source promotion, runtime, game or installed changes.\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf-8')
print('Prepared exact U-BOR-01 mirror row; unrelated ledger/index bytes retained.')
