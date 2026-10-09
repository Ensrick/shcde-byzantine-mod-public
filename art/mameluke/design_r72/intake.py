"""Read current death and corrected lance kit without running builders."""
from pathlib import Path
import bpy,json,hashlib,numpy as np
H=Path(__file__).resolve().parent
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r72');O.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
ordinary=json.loads((H.parent/'design_r70/scene_receipt.json').read_text())
kit=json.loads((H.parent/'design_r67/medium/bake_receipt.json').read_text())
rows={}
for label,receipt in [('ordinary',ordinary),('lance_kit',kit)]:
 assert sha(receipt['scene'])==receipt['sha256']
 bpy.ops.wm.open_mainfile(filepath=receipt['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
 rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];gear={}
 for o in s.objects:
  if any(term in o.name for term in ['Sabre','Lance','Scabbard','Grip']):
   gear[o.name]={'visible':not o.hide_render,'type':o.type,'parent':o.parent.name if o.parent else None,'bone':o.parent_bone,
    'matrix_world':[list(r) for r in o.matrix_world],
    'hand_relative':[list(r) for r in (rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@o.matrix_world],
    'dimensions':list(o.dimensions),'materials':[[t.link,t.material.name if t.material else None] for t in o.material_slots]}
 lance=bpy.data.objects['Mameluke_Arabic_Lance_R42'];sabre=bpy.data.objects['Mameluke_Sabre_Roll_Corrected_R10']
 np.savez_compressed(O/(label+'_gear.npz'),lance_vertices=np.array([v.co[:] for v in lance.data.vertices]))
 rows[label]={'scene':receipt['scene'],'sha256':receipt['sha256'],'gear':gear,
 'rig_matrix':[list(r) for r in rig.matrix_world],'hand_r':[list(r) for r in rig.pose.bones['hand_r'].matrix],
 'sabre_parent':sabre.parent.name if sabre.parent else None,'sabre_basis':[list(r) for r in sabre.matrix_basis]}
out={'sources':rows,'output':str(O),'allowed_changes':'Lance loadout only: intact corrected lance at calibrated existing palm until release, own native gravity release; saber stowed in original trim-matched sheath. Body/horse/cloth/shield/blood/rig motion and materials preserved.',
 'source_provenance':'Quaternius CC0 horse Death through approved Cataphract R72 and approved Mameluke R70 fitted body. Local mounted fall/prop physics adaptation, not human mocap.',
 'frames':[1,233],'fps':40,'hold_from':193,'installed':False}
(H/'intake.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
print('## intake gear',json.dumps(rows,default=str),flush=True)
