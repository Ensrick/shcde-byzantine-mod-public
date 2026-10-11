"""Commit just the R155 U-BOR-01 mirror row after the board renderer."""
import json,subprocess
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3];P=O.relative_to(R).as_posix()
git=lambda *args:subprocess.check_output(['git','-C',str(R),*args])
def line(data):
 rows=[x for x in data.splitlines() if x.startswith(b'| U-BOR-01 -')];assert len(rows)==1;return rows[0]
path=R/'ISSUES.md';before=path.read_bytes();old=line(git('show','HEAD:ISSUES.md'));new=line(before);assert old!=new and b'R155 static saddle-SIDE' in new;assert git('show',':ISSUES.md').count(old)==1
path.write_bytes(before.replace(new,old))
(O/'mirror_spec.json').write_text(json.dumps({'whole':[P+'/.gitignore',P+'/mirror.py'],'rows':[{'path':'ISSUES.md','text':'','replace':[[old.decode(),new.decode()]]}]},indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
(O/'mirror_message.txt').write_text('record(border-rider): track rejected socket and static side proof\n\nR155 source9d2112e4; exact U-BOR-01 mirror row only. Static placement\nreview remains pending; no animation or installation acceptance.\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf-8')
print('Prepared owned U-BOR-01 mirror row only.')
