import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import source_common as c
import bpy
from mathutils import Matrix,Vector
bpy.ops.wm.open_mainfile(filepath=str(c.CLEAN));rig=bpy.data.objects[c.h.base.RIG];c.h.carry.b1.ac.play(rig,bpy.data.actions[c.prior.old.ACTION]);bpy.context.scene.frame_set(1)
ctx=c.h.carry.b1.Ctx();fingers={n:list(q) for n,q in ctx.finger_pose.items()};ctx.detach()
for pb in rig.pose.bones:pb.matrix_basis=Matrix.Identity(4)
neutral,nfirst,nlast=ctx.retarget('UAL1','A_TPose');c.h.carry.b1.ac.play(rig,neutral);bpy.context.scene.frame_set(nfirst)
neutral_pose={n:{'q':list(q),'loc':list(loc)} for n,(q,loc) in c.h.carry.b1.capture(rig).items()}
ref,first,last=ctx.retarget('UAL1','Idle_Loop');c.h.carry.b1.ac.play(rig,ref);bpy.context.scene.frame_set(first)
raw=[]
for f in range(first,last+1):
    bpy.context.scene.frame_set(f);raw.append({n:{'q':list(q),'loc':list(loc)} for n,(q,loc) in c.h.carry.b1.capture(rig).items()})
data={'first':first,'last':last,'fingers':fingers,'raw':raw,'neutral':neutral_pose,'donor':ctx.donors['UAL1'].name}
(c.HERE/'reference.json').write_text(json.dumps(data,indent=2))
cfg,cam=c.setup_render();c.h.render.team(cfg,(.68,.055,.04))
for o in bpy.data.objects:
    if o.type=='MESH' and o.name.startswith('Sentinel_'):o.hide_render=True
for label,angle in [('front',0),('side',90)]:bpy.context.scene.frame_set(first);c.h.render.render('raw_'+label,angle)
proof=c.h.render.diagnostic(['Male_Peasant_Arms','Male_Peasant_Legs','Male_Peasant_Feet','Byzantine_Quilted_Cuirass']);c.h.render.render('selection',0)
(c.HERE/'selection.json').write_text(json.dumps(proof,indent=2))
# Isolate the unmodified donor character, placed at the same review origin.
donor=ctx.donors['UAL1'];c.h.carry.b1.ac.play(donor,bpy.data.actions['Idle_Loop']);bpy.context.scene.frame_set(first)
for o in bpy.data.objects:
    if o.type=='MESH':
        parent=o.parent;is_donor=False
        while parent:
            if parent==donor:is_donor=True;break
            parent=parent.parent
        o.hide_render=not is_donor
source_world=donor.matrix_world.copy()
for label,angle in [('front',0),('side',90)]:
    donor.matrix_world=Matrix.Rotation(__import__('math').radians(angle),4,'Z')@source_world;bpy.context.view_layer.update();c.h.render.render('human_'+label,0)
c.h.carry.b1.ac.play(donor,bpy.data.actions['A_TPose']);bpy.context.scene.frame_set(nfirst)
for label,angle in [('front',0),('side',90)]:
    donor.matrix_world=Matrix.Rotation(__import__('math').radians(angle),4,'Z')@source_world;bpy.context.view_layer.update();c.h.render.render('neutral_human_'+label,0)
print('## original idle source and raw retarget ready',first,last,flush=True)
