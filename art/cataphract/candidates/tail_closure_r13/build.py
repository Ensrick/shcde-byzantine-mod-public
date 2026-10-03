import bpy,sys,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/tail_closure_r13'
sys.path[:0]=[str(HERE),str(R/'art/cataphract/candidates/rear_trim_r7')]
import model,common as c
spec=json.loads((HERE/'contract.json').read_text());assert c.sha(R/spec['source'])==spec['source_sha256']
geo={o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'};states={o.name:c.state(o) for o in bpy.context.scene.objects};rigs={o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'};mats={m.name:c.material_hash(m) for m in bpy.data.materials}
new,fit=model.build();file=OUT/'_work/cataphract_tail_closure_r13.blend';file.parent.mkdir(parents=True,exist_ok=True);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True)
rec={'contract':spec,'scene':str(file.relative_to(R)),'sha256':c.sha(file),'fit':fit,'protected_meshes':geo,'protected_states':states,'protected_rigs':rigs,'protected_materials':mats,'dependent_trim':model.OLD,'new_objects':[o.name for o in new],'author_review':'pending','installed':False}
(OUT/'manifest.json').write_text(json.dumps(rec,indent=2));print('## tail closure saved',json.dumps({k:v for k,v in fit.items() if k!='lower_trim_kept_controls'}),flush=True)
