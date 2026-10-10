"""Saved nominal-goal/rest gate for the resolution-only elastic variant."""
from pathlib import Path
base=Path(__file__).with_name('audit_soft_native_setup_v1.py')
code=base.read_text()
marker="exec(compile(code,str(base),'exec'),globals())"
assert code.count(marker)==1
code=code.replace(marker,"code=code.replace('cl.settings.quality==24','cl.settings.quality==48')\n"+marker)
exec(compile(code,str(base),'exec'),globals())
