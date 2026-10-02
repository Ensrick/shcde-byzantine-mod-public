import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'hoplite_body_candidate')]
import common as c,review as r,carry
import bpy,json
r.HERE=HERE
bpy.ops.wm.open_mainfile(filepath=str(c.CANDIDATE));cfg,cam=r.setup();posing=r.unit.Posing();posing.pose('walk',0,False)
ctx=carry.b1.Ctx();pose,rep=carry.correct(ctx)
# The already dressed bone-parented bow follows the corrected hand naturally.
r.team(cfg,(.68,.055,.04))
for label,a in [('front',0),('threequarter',45),('side',90),('back',180)]:r.render('test_'+label,a)
(HERE/'test.json').write_text(json.dumps(rep,indent=2));print('## corrected arms',rep,flush=True)
