import bpy,sys,json,numpy as np,math
from pathlib import Path
from mathutils import Vector
from mathutils.kdtree import KDTree
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/tail_closure_r13'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c
rec=json.loads((OUT/'manifest.json').read_text());spec=rec['contract'];old=rec['dependent_trim'];assert c.sha(R/spec['source'])==spec['source_sha256'] and c.sha(R/rec['scene'])==rec['sha256']
def trim_hash(ob,n):
 return c.digest({'co':[list(v.co) for v in ob.data.vertices],'edges':[list(e.vertices) for e in ob.data.edges],'faces':[list(p.vertices) for p in ob.data.polygons],'uv':{l.name:[list(x.uv) for x in l.data] for l in ob.data.uv_layers},'groups':[g.name for g in list(ob.vertex_groups)[:n]],'weights':[[[g.group,g.weight] for g in v.groups if g.group<n] for v in ob.data.vertices],'materials':[p.material_index for p in ob.data.polygons]})
bpy.ops.wm.open_mainfile(filepath=str(R/spec['source']));before={o.name:gk.world_mesh(o)[0] for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and o.name!=old};trim=bpy.data.objects[old];ng=len(trim.vertex_groups);oldhash=trim_hash(trim,ng);original_trim,_=gk.world_mesh(trim);gap,_=c.gap(gk,c.HIND)
bpy.ops.wm.open_mainfile(filepath=str(R/rec['scene']))
for n,h in rec['protected_meshes'].items():
 if n!=old:assert c.mesh_hash(bpy.data.objects[n])==h,n
for n,s in rec['protected_states'].items():
 state=c.state(bpy.data.objects[n])
 if n==old:state['modifiers']=[m for m in state['modifiers'] if m[0]!='R13_Upper_Binding_Replaced_By_Arch']
 assert c.digest(state)==c.digest(s),n
assert all(c.rig_hash(bpy.data.objects[n])==h for n,h in rec['protected_rigs'].items());assert all(c.material_hash(bpy.data.materials[n])==h for n,h in rec['protected_materials'].items())
assert trim_hash(bpy.data.objects[old],ng)==oldhash
drift={n:float(np.linalg.norm(gk.world_mesh(bpy.data.objects[n])[0]-p,axis=1).max()) for n,p in before.items()};assert max(drift.values())==0
aftergap,_=c.gap(gk,c.HIND);assert aftergap==gap
co,tr=gk.world_mesh(bpy.data.objects[old]);low=co[np.unique(tr)];low=low[low[:,2]<1.18];assert len(low)>500
kd=KDTree(len(original_trim))
for i,p in enumerate(original_trim):kd.insert(Vector(p),i)
kd.balance();lower_drift=max(kd.find(Vector(p))[2] for p in low);assert lower_drift<.000002,lower_drift
checks={};rig=bpy.data.objects['AnimalArmature'];base={}
for n in rec['new_objects']:
 ob=bpy.data.objects[n];co,tr=gk.world_mesh(ob);arm=next(m for m in ob.modifiers if m.type=='ARMATURE');assert arm.object==rig and not arm.use_deform_preserve_volume
 contacts={x:len(gk.world_bvh(ob).overlap(gk.world_bvh(bpy.data.objects[x]))) for x in ['Kenchoo_Body_CC0_Gaits_PROOF','Cataphract_Varangian_Torso_R1','Cataphract_Varangian_Bracers_Greaves_Boots_R2','Cataphract_Native_Cloth_Cloak_R1',c.HIND,old]}
 assert max(contacts[x] for x in ['Kenchoo_Body_CC0_Gaits_PROOF','Cataphract_Varangian_Torso_R1','Cataphract_Varangian_Bracers_Greaves_Boots_R2','Cataphract_Native_Cloth_Cloak_R1',c.HIND])==0,(n,contacts)
 checks[n]={'used_vertices':len(np.unique(tr)),'triangles':len(tr),'contacts':contacts}
 inv=rig.matrix_world.inverted();base[n]=np.array([list(inv@Vector(p)) for p in co])
panel=gk.world_bvh(bpy.data.objects[rec['new_objects'][0]]);proof=[]
for z in [1.27,1.30,1.34,1.38]:
 hit,n,f,d=panel.ray_cast(Vector((0,2,z)),Vector((0,-1,0)),3);assert hit is not None and hit.y>.06,(z,hit);proof.append({'z':z,'hit':list(hit)})
for z in [1.19,1.21,1.225]:assert panel.ray_cast(Vector((0,2,z)),Vector((0,-1,0)),3)[0] is None,z
facings=[]
for f in range(8):
 bpy.data.objects['Review_Turntable'].rotation_euler.z=math.radians((3-f)*45);bpy.context.view_layer.update();inv=rig.matrix_world.inverted();d={}
 for n,p in base.items():
  co,tr=gk.world_mesh(bpy.data.objects[n]);q=np.array([list(inv@Vector(v)) for v in co]);d[n]=float(np.linalg.norm(q-p,axis=1).max());assert d[n]<.000025,(f,n,d[n])
 facings.append({'facing':f,'local_evaluated_drift_m':d})
result={'source_sha256':spec['source_sha256'],'scene_sha256':rec['sha256'],'preserved':{'exact_unmodified_meshes':len(rec['protected_meshes'])-1,'exact_original_rigs':len(rec['protected_rigs']),'exact_original_materials':len(rec['protected_materials']),'exact_visible_meshes':len(before),'maximum_visible_drift_m':max(drift.values()),'saddle_gap_m':gap,'old_trim_coordinates_uvs_original_weights':'exact','remaining_lower_binding_maximum_drift_m':lower_drift},'new_geometry':checks,'closed_center_rays':proof,'tail_open_center_rays':[1.19,1.21,1.225],'facings':facings,'coverage':'Saved rest; original lower trim preservation, center closure rays, native bindings and eight rigid facings. No gait/attack/cloth certification.','author_review':'pending','installed':False}
(OUT/'saved_checks.json').write_text(json.dumps(result,indent=2));print('## closure checks',json.dumps(result),flush=True)
