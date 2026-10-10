"""Read-only inspection of the previous approved-motion receiver trial."""
import bpy, json, sys, hashlib
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2];out=H/'out';out.mkdir(exist_ok=True)
p=R/'art/hoplite/actions/dig_equipped_shared_r48/out/vanguard_dig_trial2.blend'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='fd7c9299e8f17e94c202525007806dca8e744da3fef97d05273d37f82b204cab'
bpy.ops.wm.open_mainfile(filepath=str(p));rig=bpy.data.objects['Vanguard_R73_Original_Motion_Review_Rig'];rows=[]
for f in (1,145,289,385):
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();meshes=[]
 for o in bpy.context.scene.objects:
  if o.type!='MESH' or o.hide_render or not o.visible_get():continue
  ev=o.evaluated_get(dg);m=ev.to_mesh();pts=[ev.matrix_world@v.co for v in m.vertices]
  if pts:
   meshes.append({'name':o.name,'lo':[min(v[i] for v in pts) for i in range(3)],'hi':[max(v[i] for v in pts) for i in range(3)],'materials':[s.material.name if s.material else None for s in o.material_slots], 'vertices':len(pts)})
  ev.to_mesh_clear()
 rows.append({'frame':f,'spine':[list(r) for r in rig.matrix_world@rig.pose.bones['spine_02'].matrix],'bones':{n:list(rig.matrix_world@rig.pose.bones[n].head) for n in ('pelvis','spine_02','neck_01','head') if n in rig.pose.bones},'meshes':meshes})
(out/'inventory.json').write_text(json.dumps(rows,indent=2)+'\n');print('INSPECTED',len(rows),'poses',len(rows[0]['meshes']),'visible meshes')
