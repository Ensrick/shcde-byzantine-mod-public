import bpy,sys,json,math,numpy as np
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/center_seams_r12'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c
rec=json.loads((OUT/'manifest.json').read_text());spec=rec['contract'];assert c.sha(R/spec['source'])==spec['source_sha256'] and c.sha(R/rec['scene'])==rec['sha256']
bpy.ops.wm.open_mainfile(filepath=str(R/spec['source']));visible={o.name:gk.world_mesh(o)[0] for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render};source_gap,_=c.gap(gk,c.HIND)
bpy.ops.wm.open_mainfile(filepath=str(R/rec['scene']));assert all(c.mesh_hash(bpy.data.objects[n])==h for n,h in rec['protected_meshes'].items());assert all(c.digest(c.state(bpy.data.objects[n]))==c.digest(h) for n,h in rec['protected_states'].items());assert all(c.rig_hash(bpy.data.objects[n])==h for n,h in rec['protected_rigs'].items());assert all(c.material_hash(bpy.data.materials[n])==h for n,h in rec['protected_materials'].items())
drift={n:float(np.linalg.norm(gk.world_mesh(bpy.data.objects[n])[0]-p,axis=1).max()) for n,p in visible.items()};assert max(drift.values())==0
gap,_=c.gap(gk,c.HIND);assert gap==source_gap
checks={}
for n in rec['new_objects']:
 ob=bpy.data.objects[n];co,tr=gk.world_mesh(ob);assert len(tr)>2000 and len(co)>1000
 if 'Tail' in n:
  binding=next(m for m in ob.modifiers if m.type=='ARMATURE');assert binding.object.name=='AnimalArmature' and not binding.use_deform_preserve_volume
  target=binding.object.name
 else:
  binding=next(m for m in ob.modifiers if m.type=='SURFACE_DEFORM');assert binding.is_bound and binding.target.name==c.FRONT
  target=binding.target.name
 contacts={bn:len(gk.world_bvh(ob).overlap(gk.world_bvh(bpy.data.objects[bn]))) for bn in ['Kenchoo_Body_CC0_Gaits_PROOF',c.FRONT,c.HIND,'Cataphract_R8_Fitted_Throat_Neck_Armor','Cataphract_Varangian_Torso_R1','Cataphract_Varangian_Bracers_Greaves_Boots_R2','Cataphract_Native_Cloth_Cloak_R1']};assert max(contacts.values())==0,contacts
 checks[n]={'triangles':len(tr),'native_binding':binding.type,'native_bound_target':target,'contacts':contacts}
 if 'Tail' in n:
  N=len(ob.data.vertices);rows=N//14;assert rows==45
  L=np.array([j*7 for j in range(rows)]);RR=L+rows*7
  # Inner solid shell edges, not just the control mesh.
  left=np.maximum(co[L,0],co[L+N,0]);right=np.minimum(co[RR,0],co[RR+N,0]);widths=right-left
  z=(co[L,2]+co[RR,2])*.5;lower=widths[z<1.20]
  checks[n]['clear_width_m']={'minimum_below_tail_root':float(lower.min()),'maximum_below_tail_root':float(lower.max()),'row_widths':widths.tolist()}
  pairs=gk.world_bvh(ob).overlap(gk.world_bvh(bpy.data.objects['Cataphract_R10_Hind_Leather_Hem']));ids=sorted(set(a for a,b in pairs));pts=co[np.unique(tr[ids])] if ids else np.empty((0,3))
  checks[n]['joined_existing_hem_contacts']={'triangle_pairs':len(pairs),'bounds':[pts.min(0).tolist(),pts.max(0).tolist()] if len(pts) else None};assert len(pts)==0 or pts[:,2].max()<.61
  assert .085<float(lower.min())<.13
facings=[]
base={n:gk.world_mesh(bpy.data.objects[n])[0] for n in rec['new_objects']};rig=bpy.data.objects['AnimalArmature'];inv=rig.matrix_world.inverted();base={n:np.array([list(inv@Vector(p)) for p in co]) for n,co in base.items()}
for f in range(8):
 bpy.data.objects['Review_Turntable'].rotation_euler.z=math.radians((3-f)*45);bpy.context.view_layer.update();inv=rig.matrix_world.inverted();d={};facing_contacts={}
 for n,p in base.items():
  co,_=gk.world_mesh(bpy.data.objects[n]);q=np.array([list(inv@Vector(v)) for v in co]);d[n]=float(np.linalg.norm(q-p,axis=1).max());print('## facing fit',f,n,d[n],flush=True);assert d[n]<.000025
  newtree=gk.world_bvh(bpy.data.objects[n]);facing_contacts[n]={bn:len(newtree.overlap(gk.world_bvh(bpy.data.objects[bn]))) for bn in ['Kenchoo_Body_CC0_Gaits_PROOF',c.FRONT,c.HIND]}
  assert max(facing_contacts[n].values())==0,(f,n,facing_contacts[n])
 facings.append({'facing':f,'local_evaluated_drift_m':d,'contacts':facing_contacts})
out={'source_sha256':spec['source_sha256'],'scene_sha256':rec['sha256'],'preserved':{'meshes':len(rec['protected_meshes']),'rigs':len(rec['protected_rigs']),'materials':len(rec['protected_materials']),'unchanged_visible_meshes':len(drift),'maximum_visible_drift_m':max(drift.values()),'saddle_gap_m':gap,'rider_R11_fit':'exact source geometry/pose/materials and evaluated coordinates'},'new_geometry':checks,'facings':facings,'coverage':'Static fitted rest, saved native bindings and eight rigid viewing facings; no gait/attack/cloth dynamics certification','author_review':'pending','installed':False}
(OUT/'saved_checks.json').write_text(json.dumps(out,indent=2));print('## saved center join checks',json.dumps(out),flush=True)
