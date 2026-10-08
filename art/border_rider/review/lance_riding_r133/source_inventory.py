"""Read-only native source inventory; filename avoids stdlib inspect collision."""
import bpy,json,sys
from pathlib import Path
R=Path(__file__).resolve().parents[4]
O=Path(__file__).resolve().parent
sources={
 'gallop':R/'art/border_rider/review/cape_gallop_r109/_work/segmented/riding_loop_fit.blend',
 'lance_native':R/'art/border_rider/review/head_target_r130/_work/Border_Rider_Medium_Gaze_Native_R130.blend',
 'lance_equipped':R/'art/border_rider/review/head_target_r130/_work/Border_Rider_Medium_Target_Gaze_R130.blend'}
rows={}
for role,p in sources.items():
 bpy.ops.wm.open_mainfile(filepath=str(p));sc=bpy.context.scene;sc.frame_set(sc.frame_start)
 rows[role]={'frames':[sc.frame_start,sc.frame_end],'fps':sc.render.fps,'objects':[{'name':o.name,'type':o.type,'visible':not o.hide_render,'parent':o.parent.name if o.parent else None,'action':o.animation_data.action.name if o.animation_data and o.animation_data.action else None,'shape_keys':len(o.data.shape_keys.key_blocks) if o.type=='MESH' and o.data.shape_keys else 0,'modifiers':[(m.name,m.type) for m in o.modifiers]} for o in sc.objects if o.type in ('MESH','ARMATURE','EMPTY')]}
 if role=='lance_native':rows[role]['bones']=[{'name':b.name,'parent':b.parent.name if b.parent else None,'loc':list(b.location),'scale':list(b.scale)} for b in bpy.data.objects['Shared_Humanoid_CC0_Rig'].pose.bones]
(O/'inventory.json').write_text(json.dumps(rows,indent=2)+'\n')
print('R133 inventory saved')
