import sys,json
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import shield_common as c
rig,cam,objects=c.setup_after()
for label,angle in [('front',0),('back',180),('side',90),('threequarter',135)]:c.h.render.render('after_'+label,angle)
selection=c.h.render.diagnostic([o.name for o in objects]);c.h.render.render('selection',180)
(c.HERE/'selection.json').write_text(json.dumps(selection,indent=2))
