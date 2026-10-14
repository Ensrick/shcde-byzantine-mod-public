"""Mirror only this round's exact U-BOR-01 evidence insertion."""
import difflib,json,subprocess
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3];path=R/'ISSUES.md'
head=subprocess.check_output(['git','-C',str(R),'show','HEAD:ISSUES.md']).replace(b'\r\n',b'\n')
raw=path.read_bytes();normal=raw.replace(b'\r\n',b'\n')
old=next(x for x in head.splitlines() if x.startswith(b'| U-BOR-01 -'));new=next(x for x in normal.splitlines() if x.startswith(b'| U-BOR-01 -'))
changes=[op for op in difflib.SequenceMatcher(None,old,new,autojunk=False).get_opcodes() if op[0]!='equal']
assert len(changes)==1 and changes[0][0]=='insert' and b'R158 complete far-right/rear motion previews' in new[changes[0][3]:changes[0][4]]
assert normal.count(new)==1
spec={'whole':[(O/'mirror.py').relative_to(R).as_posix()],'rows':[{'path':'ISSUES.md','text':'','replace':[[old.decode(),new.decode()]]}]}
(O/'mirror_spec.json').write_text(json.dumps(spec,indent=2)+'\n',encoding='utf-8')
(O/'mirror_message.txt').write_text('docs(border-rider): mirror directional motion review limits\n\nOnly U-BOR-01 evidence insertion: rear hard-guard pass, far-right\nFIT-FAILED diagnostic, all source/export/live gates still open.\nOther generated rows and statuses preserved. No installation.\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf-8')
path.write_bytes(normal.replace(new,old).replace(b'\n',b'\r\n' if b'\r\n' in raw else b'\n'))
print('Prepared only U-BOR-01 review evidence insertion.')
