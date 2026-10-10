"""One genuine3D starting-shape preview; expressly not full death review."""
from pathlib import Path
base=Path(__file__).with_name('render_action.py');code=base.read_text()
for old,new in [('assert end-start+1==325','assert [start,end]==[120,120]'),
                ('(240,320)','(480,640)'),('resolution=[240,320]','resolution=[480,640]'),
                ('Complete death, actual atlas Cycles/material/light/tint path','One fitted initial rest only, actual atlas Cycles/material/light/tint path')]:
    assert code.count(old)==1,old
    code=code.replace(old,new)
exec(compile(code,str(base),'exec'),globals())
