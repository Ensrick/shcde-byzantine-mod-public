"""Commit only the derived U-VAR-02 board row; preserve other work."""
import subprocess,sys
from common import R
sys.path.insert(0,str(R/'art/varangian/review_tools/axe_overhead_r1'))
from safe_rows import commit
def owned(text):
    rows=[s for s in text.splitlines() if s.startswith('| U-VAR-02 -')];assert len(rows)==1;return rows[0]
old=owned(subprocess.check_output(['git','-C',str(R),'show','HEAD:ISSUES.md'],text=True,encoding='utf-8'))
for args in [['--render'],[]]:subprocess.run([sys.executable,str(R/'tools/project_work_items.py'),*args],check=True)
p=R/'ISSUES.md';data=p.read_bytes();new=owned(data.decode('utf-8'))
if old!=new:
    assert data.count(new.encode())==1;p.write_bytes(data.replace(new.encode(),old.encode(),1))
    commit(R,{'rows':[{'path':'ISSUES.md','text':'','replace':[[old,new]]}]},'record(varangian): track axe ladder climb preview\n\nAgent: Sol (ChatGPT Codex)\n')
