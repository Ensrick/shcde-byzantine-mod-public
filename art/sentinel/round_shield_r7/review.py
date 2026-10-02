import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import shield_common as c
import bpy
rig,cam,o=c.setup_after()
for name,angle in [('after_front',0),('after_side',90),('after_back',180),('after_threequarter',135)]:c.h.render.render(name,angle)
# Nonzero shield selection is isolated to the replacement, not body/rig.
proof=c.h.render.diagnostic([o.name])
c.h.render.render('selection',180)
import json
(c.HERE/'selection.json').write_text(json.dumps(proof,indent=2))
