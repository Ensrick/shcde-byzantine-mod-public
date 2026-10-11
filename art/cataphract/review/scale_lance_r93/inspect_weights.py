from pathlib import Path
import bpy,json,sys,numpy as np
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';sys.path[:0]=[str(R/'art/tools')];import gear_kit as gk
rec=json.loads((H/'_work/before_sleeve_bind_receipt.json').read_text());p=W/'Cataphract_R93_Before_Sleeve_Bind.blend';import hashlib;assert hashlib.sha256(p.read_bytes()).hexdigest()==rec['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];o=bpy.data.objects['R93_Cataphract_R83_Full_Original_Torso'];setup=json.loads(rig['cataphract_arm_guard_setup']);lower=rig.data.bones['lowerarm_r'];e=lower.head_local.copy();f=(rig.data.bones['hand_r'].head_local-e).normalized();length=(rig.data.bones['hand_r'].head_local-e).length;g=o.vertex_groups.get('lowerarm_r');twist=setup['controls']['Twist'];print('## R93 weight inventory',len(o.data.vertices),g.name if g else None,twist,bool(o.vertex_groups.get(twist)),flush=True)
before={};rows=[]
for frame in [0,29,29.5,75,86,96,99.5,100]:s.frame_set(int(frame),subframe=frame%1);bpy.context.view_layer.update();before[frame]=gk.FrameTrees().overlap(bpy.data.objects['Cataphract_Lance'],o)
assert g is not None and o.vertex_groups.get(twist) is None
selected=[(v.index,next((x.weight for x in v.groups if x.group==g.index),0)) for v in o.data.vertices];selected=[(i,w) for i,w in selected if w>1e-7];target=o.vertex_groups.new(name=twist);to_rig=rig.matrix_world.inverted()@o.matrix_world
for i,w in selected:
 t=((to_rig@o.data.vertices[i].co-e).dot(f))/length;t=min(1,max(0,(t-.25)/.55));t=t*t*(3-2*t);g.add([i],w*(1-t),'REPLACE')
 if t>0:target.add([i],w*t,'REPLACE')
for frame in before:
 s.frame_set(int(frame),subframe=frame%1);bpy.context.view_layer.update();rows.append({'frame':frame,'before_pairs':before[frame],'after_pairs':gk.FrameTrees().overlap(bpy.data.objects['Cataphract_Lance'],o)})
(H/'_work/weight_probe.json').write_text(json.dumps({'selected':len(selected),'rows':rows},indent=2)+'\n');print('## R93 twist skin route',rows,flush=True)
