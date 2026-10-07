"""Identify source/target rig frames before transporting the ready assembly."""
import bpy,json,sys,gc
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
m=json.loads((HERE/'manifest.json').read_text());rows={}
for label,path,action in [('source',m['hold_source_scene'],m['hold_source_action']),('candidate',m['scene'],m['action'])]:
    bpy.ops.wm.read_factory_settings(use_empty=True);gc.collect();bpy.ops.wm.open_mainfile(filepath=path);rig=bpy.data.objects[m['rig']];ac.play(rig,bpy.data.actions[action]);bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
    names=m['allowed_local_pose_bones']+['spine_01','spine_02','spine_03','pelvis'];names=[n for n in names if n in rig.pose.bones];o=bpy.data.objects['Vanguard_Javelin_Throw']
    rows[label]={'rig_world':[list(r) for r in rig.matrix_world],'javelin_axis_world':list(o.matrix_world.to_3x3().col[2].normalized()),'javelin_hand_relative':[list(r) for r in (rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@o.matrix_world],'bones':{n:{'parent':rig.data.bones[n].parent.name if rig.data.bones[n].parent else None,'rest':[list(r) for r in rig.data.bones[n].matrix_local],'basis':[list(r) for r in rig.pose.bones[n].matrix_basis],'posed':[list(r) for r in rig.pose.bones[n].matrix],'world_head':list(rig.matrix_world@rig.pose.bones[n].head),'world_tail':list(rig.matrix_world@rig.pose.bones[n].tail),'constraints':[c.type for c in rig.pose.bones[n].constraints]} for n in names}}
(HERE/'chain_audit.json').write_text(json.dumps(rows,indent=2)+'\n');print('## R107 source/target physical frames audited',flush=True)
