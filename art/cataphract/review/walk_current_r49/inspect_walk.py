"""Read-only compatibility check for the registered native horse walk."""
import bpy,json,hashlib,numpy as np
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent
ref=json.loads((R/'art/horse/kenchoo_coats/darker_black_r43/receipt.json').read_text())['actors'][0]
p=R/ref['scene'];assert hashlib.sha256(p.read_bytes()).hexdigest()==ref['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p))
horse=bpy.data.objects['AnimalArmature']
rest={b.name:{'matrix':np.array(b.matrix_local).tolist(),'parent':b.parent.name if b.parent else None} for b in horse.data.bones}
objects={o.name:{'type':o.type,'parent':o.parent.name if o.parent else None,'parent_type':o.parent_type,'parent_bone':o.parent_bone,'modifiers':[(m.name,m.type,getattr(getattr(m,'object',None),'name',None)) for m in o.modifiers]} for o in bpy.context.scene.objects if not o.hide_render}
proof=R/'art/horse/candidates/kenchoo_composite/_work/kenchoo_cc0_geared_PROOF.blend'
bpy.ops.wm.open_mainfile(filepath=str(proof))
horse=bpy.data.objects['AnimalArmature']
assert set(rest)==set(b.name for b in horse.data.bones)
drift={b.name:float(np.abs(np.array(b.matrix_local)-np.array(rest[b.name]['matrix'])).max()) for b in horse.data.bones}
assert max(drift.values())<2e-6,drift
assert all(rest[b.name]['parent']==(b.parent.name if b.parent else None) for b in horse.data.bones)
action=bpy.data.actions['Kenchoo_Proof_Walk_Registered']
out={'proof':str(proof.relative_to(R)),'proof_sha256':hashlib.sha256(proof.read_bytes()).hexdigest(),'action':action.name,'range':list(action.frame_range),'curves':len(action.fcurves),'rest_matrix_max_error':max(drift.values()),'hierarchy_matches':True,'current_visible_objects':objects}
(H/'walk_source_check.json').write_text(json.dumps(out,indent=2))
print('## Native walk compatible',out['action'],out['range'],out['rest_matrix_max_error'],flush=True)
