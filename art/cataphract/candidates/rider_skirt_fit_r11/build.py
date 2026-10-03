import bpy,sys,json,numpy as np
from pathlib import Path
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/rider_skirt_fit_r11'
sys.path[:0]=[str(HERE),str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import model,gear_kit as gk,common as c
spec=json.loads((HERE/'contract.json').read_text());assert c.sha(R/spec['source'])==spec['source_sha256']
geo={o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'};states={o.name:c.state(o) for o in bpy.context.scene.objects};rigs={o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'};mats={m.name:c.material_hash(m) for m in bpy.data.materials}
fit,raw,co,pt,st=model.build(gk);file=OUT/'_work/cataphract_rider_skirt_fit_r11.blend';file.parent.mkdir(parents=True,exist_ok=True);bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True)
np.savez(OUT/'_work/source_geometry.npz',raw=raw)
(OUT/'manifest.json').write_text(json.dumps({'contract':spec,'scene':str(file.relative_to(R)),'sha256':c.sha(file),'fit':fit,'source_meshes':geo,'source_states':states,'source_rigs':rigs,'source_materials':mats,'author_review':'pending','installed':False},indent=2))
print('## fitted skirt',json.dumps({k:v for k,v in fit.items() if not isinstance(v,list)}),flush=True)
