import bpy,sys,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/center_seams_r12'
sys.path[:0]=[str(HERE),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/tools')]
import model,common as c,gear_kit as gk
spec=json.loads((HERE/'contract.json').read_text());assert c.sha(R/spec['source'])==spec['source_sha256']
geo={o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'};states={o.name:c.state(o) for o in bpy.context.scene.objects};rigs={o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'};mats={m.name:c.material_hash(m) for m in bpy.data.materials}
new,fit=model.build();report={}
for ob in new:
 co,tr=gk.world_mesh(ob);tree=gk.world_bvh(ob);report[ob.name]={'vertices':len(co),'triangles':len(tr),'contacts':{n:len(tree.overlap(gk.world_bvh(bpy.data.objects[n]))) for n in ['Kenchoo_Body_CC0_Gaits_PROOF',model.FRONT,model.HIND,'Cataphract_R8_Fitted_Throat_Neck_Armor','Cataphract_R10_Front_Leather_Hem','Cataphract_R10_Hind_Leather_Hem']}}
file=OUT/'_work/cataphract_center_seams_r12.blend';file.parent.mkdir(parents=True,exist_ok=True);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True)
record={'contract':spec,'scene':str(file.relative_to(R)),'sha256':c.sha(file),'fit':fit,'geometry':report,'protected_meshes':geo,'protected_states':states,'protected_rigs':rigs,'protected_materials':mats,'new_objects':[o.name for o in new],'author_review':'pending','installed':False}
(OUT/'manifest.json').write_text(json.dumps(record,indent=2));print('## center joins built',json.dumps({'fit':fit,'geometry':report}),flush=True)
