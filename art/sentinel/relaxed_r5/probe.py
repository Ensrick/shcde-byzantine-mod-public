import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import idle_common as c
import bpy
rig,cam=c.setup('before')
for label,angle in [('front',72.2),('side',162.2),('back',252.2)]:c.h.render.render('before_'+label,angle)
proof=c.h.render.diagnostic(['Male_Peasant_Arms','Byzantine_Quilted_Cuirass','Byzantine_Padded_Sleeve_L','Byzantine_Padded_Sleeve_R'])
c.h.render.render('selection_front',72.2)
(c.HERE/'selection.json').write_text(json.dumps(proof,indent=2))
ctx=c.h.carry.b1.Ctx();fingers={n:list(q) for n,q in ctx.finger_pose.items()}
ref,first,last=ctx.retarget('UAL1','Idle_Loop');raw=[]
for frame in range(first,last+1):
    c.h.carry.b1.ac.play(rig,ref);bpy.context.scene.frame_set(frame)
    raw.append({n:{'q':list(q),'loc':list(loc)} for n,(q,loc) in c.h.carry.b1.capture(rig).items()})
(c.HERE/'reference.json').write_text(json.dumps({'first':first,'last':last,'finger_pose':fingers,'raw':raw},indent=2))
print('## reference frames',first,last,flush=True)
