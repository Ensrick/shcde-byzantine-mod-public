"""Actual saved-native scope and orientation regression; not animation acceptance."""
from pathlib import Path
import bpy,json,sys,numpy as np
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text(encoding='utf-8'))
sys.path.insert(0,str(H.parent/'design_r74'));import idle as old
D=json.loads((H/'donor_inventory.json').read_text(encoding='utf-8'))
boots=next(x for x in D['objects'] if x['name']=='boots')
from mathutils import Matrix
W=Matrix(boots['matrix']);bpy.ops.wm.open_mainfile(filepath=D['scene']);raw={v.index:W@v.co for v in bpy.data.objects['boots'].data.vertices}
# Original boot toe extension lies forward of the ankle on +Y. The original
# helmet guard independently lies on +Y (component33 in the frozen inventory).
toe=[k for k,p in raw.items() if p.z<-.009 and p.y>.0006]
assert len(toe)>20
helmet=next(x for x in D['objects'] if x['name']=='Helm');assert helmet['parts'][33]['bounds'][0][1]>.001
rows=[]
for label,receipt in [('rejected',H.parent/'design_r86/final_scene_receipt.json'),('candidate',H/'scene_receipt.json')]:
 S=json.loads(receipt.read_text(encoding='utf-8'));assert old.sha(S['scene'])==S['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=S['scene']);sc=bpy.context.scene;sc.frame_set(1);bpy.context.view_layer.update()
 stem='Mameluke_R86_Full_Scale_' if label=='rejected' else 'Mameluke_R87_Complete_Nordwar_'
 t=bpy.data.objects[stem+'Coat_Sleeves_Trousers'];b=bpy.data.objects[stem+'Gauntlets_Greaves_Boots'];ev=t.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();count=len(me.vertices);ev.to_mesh_clear()
 y=float(np.mean([b.data.vertices[k].co.y for k in toe]));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];relative_y=float(np.mean([b.data.vertices[k].co.y-rig.data.bones['foot_'+('l' if b.data.vertices[k].co.x>=0 else 'r')].head_local.y for k in toe]));neck=bpy.data.objects.get('Mameluke_R87_Original_Neck_Continuation')
 neckfaces=0
 if neck:
  ev=neck.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();neckfaces=len(me.polygons);ev.to_mesh_clear()
 row=dict(stage=label,scene_sha256=S['scene_sha256'],visible_torso_vertices=count,source_torso_vertices=len(t.data.vertices),source_boot_toe_mean_bind_y=y,source_boot_toe_relative_ankle_y=relative_y,original_neck_continuation_faces=neckfaces,original_head_preserved_in_scene=S['reopened_checks']['original_meshes_exact'])
 rows.append(row);print('## anchored native scope',row,flush=True)
assert rows[0]['visible_torso_vertices']<rows[0]['source_torso_vertices'] and rows[0]['source_boot_toe_relative_ankle_y']>0 and rows[0]['original_neck_continuation_faces']==0
assert rows[1]['visible_torso_vertices']==rows[1]['source_torso_vertices']==5994 and rows[1]['source_boot_toe_relative_ankle_y']<0 and rows[1]['original_neck_continuation_faces']>0
(H/'regression.json').write_text(json.dumps(dict(rows=rows,rejected_RED=True,candidate_GREEN=True,coverage='Actual saved native full Torso visibility, original toe orientation and nonempty original body neckline restoration. Head/hands/rig/actions preservation covered separately by build reopen checks. Not all-animation fit or final visual acceptance.'),indent=2),encoding='utf-8')
print('## R87 actual whole-outfit/neck/toe RED GREEN',rows,flush=True)
