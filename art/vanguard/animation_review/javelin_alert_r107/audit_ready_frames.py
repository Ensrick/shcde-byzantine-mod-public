"""Inspect the actual held weapon and complete source arm across throw phases."""
import bpy,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
m=json.loads((HERE/'manifest.json').read_text());bpy.ops.wm.open_mainfile(filepath=m['hold_source_scene']);rig=bpy.data.objects[m['rig']];ac.play(rig,bpy.data.actions[m['hold_source_action']]);o=bpy.data.objects['Vanguard_Javelin_Throw'];rows=[]
for f in range(1,122,4):
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update();axis=o.matrix_world.to_3x3().col[2].normalized();p=rig.pose.bones
 rows.append({'frame':f,'axis':list(axis),'hand':list(rig.matrix_world@p['hand_r'].head),'elbow':list(rig.matrix_world@p['lowerarm_r'].head),'shoulder':list(rig.matrix_world@p['upperarm_r'].head),'visible':not o.hide_render,'parent':o.parent_bone})
inventory={'weapon_action':o.animation_data.action.name if o.animation_data and o.animation_data.action else None,'constraints':[c.type for c in o.constraints],'rows':rows}
(HERE/'ready_frames_audit.json').write_text(json.dumps(inventory,indent=2)+'\n');print('## ready source phases',json.dumps(inventory),flush=True)
