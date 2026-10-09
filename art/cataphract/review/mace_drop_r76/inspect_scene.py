"""Read the actual death-scene mace, grip and frozen tracks before any edit."""
from pathlib import Path
import bpy,json,hashlib,numpy as np,sys
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
receipt=json.loads((R/'art/cataphract/review/shared_shield_drop_r72/scene_receipt.json').read_text(encoding='utf-8'))
source=Path(receipt['scene']);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(source)==receipt['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));s=bpy.context.scene
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];out={}
for name in ['Cataphract_Mace','Cataphract_Lance','Cataphract_Shield']:
 o=bpy.data.objects[name];v=np.array([v.co[:] for v in o.data.vertices]) if o.type=='MESH' else None
 out[name]={'type':o.type,'parent':o.parent.name if o.parent else None,'parent_bone':o.parent_bone,'hide_render':o.hide_render,'constraints':[c.type for c in o.constraints],'animation':o.animation_data.action.name if o.animation_data and o.animation_data.action else None,'bounds_local': [v.min(0).tolist(),v.max(0).tolist()] if v is not None else None,'matrix_basis':np.array(o.matrix_basis).tolist(),'materials':[m.name for m in o.data.materials] if o.type=='MESH' else [],'modifiers':[(m.name,m.type,m.show_viewport,m.show_render) for m in o.modifiers]}
out['rig_bones']=[b.name for b in rig.pose.bones if any(v in b.name.lower() for v in ['hand','palm','wrist','right','grip'])]
out['frames']=[]
for f in [1,10,13,14,15,16,20,49,73,153,193]:
 s.frame_set(f);bpy.context.view_layer.update()
 out['frames'].append({'frame':f,'world':{n:np.array(bpy.data.objects[n].matrix_world).tolist() for n in ['Cataphract_Mace','Cataphract_Lance']},'hands':{b.name:np.array(rig.matrix_world@b.matrix).tolist() for b in rig.pose.bones if 'hand' in b.name.lower()}})
(W/'inspection.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
print('## source mace/grip inspection saved',flush=True)
