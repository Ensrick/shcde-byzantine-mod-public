"""Protect all non-authored controls at the explicit source clock and native bounds."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'icon_thrust_r32/audit_preservation.py'
code=source.read_text()
before="    changed={P+'Right'+n for n in ('Arm','ForeArm','Hand')}"
after=before+"\n    changed.update(n if n.startswith(P) else P+n for n in build.get('body_changes',[]))"
assert code.count(before)==1
code=code.replace(before,after)
exec(compile(code,str(source),'exec'),dict(__file__=str(source),__name__='__main__'))
