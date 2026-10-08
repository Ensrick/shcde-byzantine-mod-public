"""Read actual native scenes before selecting a mounted animation adapter."""
from pathlib import Path
import bpy,json,hashlib,numpy as np
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
O=Path('D:/CodexArt/shcde-mameluke-design/design_r63');O.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
ref=json.loads((R/'art/horse/kenchoo_coats/darker_black_r43/receipt.json').read_text())['actors'][0]
paths={'donor':R/ref['scene'],'current':O.parent/'design_r62/Mameluke_R62_Diagonal_Lance_Under_Shield.blend','native_mameluke':O.parent/'design_r42/Mameluke_Ruddy_gold_Lance_Clear_Sheathed_Hilt_R42.blend'}
rows={}
for name,path in paths.items():
    bpy.ops.wm.open_mainfile(filepath=str(path));bpy.context.view_layer.update()
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
    rows[name]=dict(scene=str(path),sha256=sha(path),rig_world=list(map(list,rig.matrix_world)),bones={b.name:dict(parent=b.parent.name if b.parent else None,deform=b.use_deform,rest=list(map(list,b.matrix_local)),pose=list(map(list,rig.pose.bones[b.name].matrix)),basis=list(map(list,rig.pose.bones[b.name].matrix_basis)),constraints=[c.name for c in rig.pose.bones[b.name].constraints]) for b in rig.data.bones},guard_properties={k:rig[k] for k in rig.keys() if 'guard' in k},equipment={o.name:dict(parent=o.parent.name if o.parent else None,bone=o.parent_bone,world=list(map(list,o.matrix_world)),armatures=[m.object.name if m.object else None for m in o.modifiers if m.type=='ARMATURE'],hidden=o.hide_render) for o in bpy.context.scene.objects if any(s in o.name for s in ('Mameluke','Cataphract_Mace','CC0_Gaits','Quarter_Armor','BR_Bow','Bow_','Bow.','Hand','Socket','Cloak'))})
(H/'source_inventory.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
for name,q in rows.items():print('## R63 inventory',name,len(q['bones']),'bones; guard',list(q['guard_properties']),flush=True)
