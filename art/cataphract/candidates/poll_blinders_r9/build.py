import bpy,sys,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/poll_blinders_r9'
sys.path[:0]=[str(HERE),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/tools')]
import model,common as c,gear_kit as gk
spec=json.loads((HERE/'contract.json').read_text());assert c.sha(R/spec['source'])==spec['source_sha256']
geos={o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'}
states={o.name:c.state(o) for o in bpy.context.scene.objects}
rigs={o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'}
mats={m.name:c.material_hash(m) for m in bpy.data.materials}
f=model.r8.Fitter();face=model.face_guard(f);cap,anatomy=model.poll(f);head=model.join_head(face,cap);new=[head,*model.blinders(f)]
old=bpy.data.objects[model.OLD_HEAD];old.hide_render=True;old.hide_viewport=True;bpy.context.view_layer.update()
report={};blockers=['Kenchoo_Body_CC0_Gaits_PROOF','Kenchoo_Sphere','Kenchoo_Sphere.001',model.NECK]
for ob in new:
 co,tr=gk.world_mesh(ob);tree=gk.world_bvh(ob)
 report[ob.name]={'used_vertices':len(set(tr.flatten())),'triangles':len(tr),
  'contacts':{n:len(tree.overlap(gk.world_bvh(bpy.data.objects[n]))) for n in blockers}}
report['between_new_parts']={a.name+' / '+b.name:len(gk.world_bvh(a).overlap(gk.world_bvh(b))) for i,a in enumerate(new) for b in new[i+1:]}
file=OUT/'_work/cataphract_poll_blinders_r9.blend';file.parent.mkdir(parents=True,exist_ok=True)
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True)
record={'contract':spec,'scene':str(file.relative_to(R)),'sha256':c.sha(file),'geometry':report,'anatomy':anatomy,
 'protected_meshes':geos,'protected_states':states,'protected_rigs':rigs,'protected_materials':mats,
 'hidden':[model.OLD_HEAD],'new_objects':[o.name for o in new],'coverage':spec['coverage'],'author_review':'pending','installed':False}
(OUT/'manifest.json').write_text(json.dumps(record,indent=2,default=lambda x:int(x)));print('## poll/blinders built',json.dumps(report),flush=True)
