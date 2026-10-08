"""Read-only actual case/horse inventory for the empty shooting case."""
import bpy,json,sys
from pathlib import Path
R=Path(__file__).resolve().parents[4]
rows=[]
for name,p in [('shoot','art/border_rider/review/standing_cape_r94/_work/segmented/stationary_loop_fit.blend'),('spear','art/border_rider/review/head_target_r130/_work/Border_Rider_Medium_Target_Gaze_R130.blend')]:
 bpy.ops.wm.open_mainfile(filepath=str(R/p));sc=bpy.context.scene;sc.frame_set(sc.frame_start)
 horse=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'];vg=horse.vertex_groups['Torso2'].index
 weights=[g.weight for v in horse.data.vertices for g in v.groups if g.group==vg]
 rows.append(dict(id=name,start=sc.frame_start,end=sc.frame_end,fps=sc.render.fps,torso2_weights=dict(count=len(weights),min=min(weights,default=0),max=max(weights,default=0),over_0999=sum(w>.999 for w in weights)),meshes=[dict(name=o.name,n=len(o.data.vertices),visible=not o.hide_render) for o in sc.objects if o.type=='MESH' and not o.hide_render],case=[dict(name=o.name,parent=o.parent.name if o.parent else None) for o in sc.objects if o.name.startswith('BR_R122_')]))
print('## INVENTORY '+json.dumps(rows),flush=True)
