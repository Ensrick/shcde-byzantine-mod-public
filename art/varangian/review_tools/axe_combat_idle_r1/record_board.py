"""Validate project delivery then commit only the owned derived U-VAR-02 row."""
import subprocess
from pathlib import Path
from safe_rows import commit
R=Path(__file__).resolve().parents[4]
old=[s for s in subprocess.check_output(['git','-C',str(R),'show','HEAD:ISSUES.md'],text=True,encoding='utf-8').splitlines() if s.startswith('| U-VAR-02 -')];assert len(old)==1
for args in [['--render'],[]]:subprocess.run([__import__('sys').executable,str(R/'tools/project_work_items.py'),*args],check=True)
p=R/'ISSUES.md';data=p.read_bytes();new=[s for s in data.decode('utf-8').splitlines() if s.startswith('| U-VAR-02 -')];assert len(new)==1
if old[0]!=new[0]:
 assert data.count(new[0].encode())==1;p.write_bytes(data.replace(new[0].encode(),old[0].encode(),1))
 commit(R,{'rows':[{'path':'ISSUES.md','text':'','replace':[[old[0],new[0]]]}]},'record: track Varangian one-handed axe idle preview\n\nAgent: Sol (ChatGPT Codex)\n')
else:print('OWN_BOARD_ROW_ALREADY_CURRENT',flush=True)
