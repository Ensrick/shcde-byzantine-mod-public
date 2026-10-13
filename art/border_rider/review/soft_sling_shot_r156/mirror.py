"""Commit only the generated U-BOR-01 row, preserving all other owners' rows."""
import subprocess,json
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
p=R/'ISSUES.md';head=subprocess.check_output(['git','-C',str(R),'show','HEAD:ISSUES.md']).replace(b'\r\n',b'\n');b=p.read_bytes();nl=b'\r\n' if b'\r\n' in b else b'\n';normal=b.replace(b'\r\n',b'\n')
old=next(x for x in head.splitlines() if x.startswith(b'| U-BOR-01 -'));new=next(x for x in normal.splitlines() if x.startswith(b'| U-BOR-01 -'));assert old!=new and normal.count(new)==1
p.write_bytes(normal.replace(new,old).replace(b'\n',nl))
spec={'whole':[str(O.relative_to(R)/'mirror.py')],'rows':[{'path':'ISSUES.md','text':'','replace':[[old.decode(),new.decode()]]}]}
(O/'mirror_spec.json').write_text(json.dumps(spec,indent=2,ensure_ascii=False)+'\n',encoding='utf-8');(O/'mirror_message.txt').write_text('docs(border-rider): mirror soft sling shooting source review\n\nU-BOR-01 only; author verdict and remaining bank/live QA open.\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf-8')
print('Only U-BOR-01 mirror row prepared; other generated edits preserved.')
