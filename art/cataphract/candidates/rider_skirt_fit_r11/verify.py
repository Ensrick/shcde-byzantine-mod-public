import bpy,sys,json,numpy as np,math
from pathlib import Path
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/rider_skirt_fit_r11'
sys.path[:0]=[str(HERE),str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import model,gear_kit as gk,common as c
rec=json.loads((OUT/'manifest.json').read_text());spec=rec['contract'];assert c.sha(R/spec['source'])==spec['source_sha256'] and c.sha(R/rec['scene'])==rec['sha256']
blockers=['Cataphract_Native_Cloth_Cloak_R1','Cataphract_Varangian_Bracers_Greaves_Boots_R2','Cataphract_Varangian_Gloved_Hands_R2','Cataphract_R6_Curved_Saddle_Seat','Cataphract_R6_Team_Saddle_Blanket','Kenchoo_Body_CC0_Gaits_PROOF']
visible={};stats={}
for stage,file in [('before',R/spec['source']),('after',R/rec['scene'])]:
 bpy.ops.wm.open_mainfile(filepath=str(file));bpy.data.objects['Review_Turntable'].rotation_euler.z=0;bpy.context.view_layer.update();ob=bpy.data.objects[model.NAME];raw,adj,parts=model.regions(ob);co,tr=gk.world_mesh(ob);pants=set(parts[2]+parts[3]);skirt=set(parts[0]+parts[1]+parts[9])
 pt=[list(t) for t in tr if all(int(i) in pants for i in t)];st=[list(t) for t in tr if all(int(i) in skirt for i in t)]
 p_tree=BVHTree.FromPolygons(co.tolist(),pt,all_triangles=True);s_tree=BVHTree.FromPolygons(co.tolist(),st,all_triangles=True);pairs=p_tree.overlap(s_tree)
 lower=[(i,j) for i,j in pairs if max(raw[st[j],2])<.92]
 # Local outfit region, excluding torso/arms and inherited knee overlaps.
 allowed=set(rec['fit']['skirt_selection'])|pants;localtris=[list(t) for t in tr if all(int(i) in allowed for i in t) and min(raw[list(t),2])>.59 and max(raw[list(t),2])<.955];localtree=BVHTree.FromPolygons(co.tolist(),localtris,all_triangles=True)
 stats[stage]={'pants_skirt_contacts':len(pairs),'contacts_below_belt':len(lower),'local_upper_thigh_skirt_triangles':len(localtris),'local_blocker_contacts':{n:len(localtree.overlap(gk.world_bvh(bpy.data.objects[n]))) for n in blockers}}
 if stage=='before':
  source_raw=raw.copy();source_world=co.copy()
  for o in bpy.context.scene.objects:
   if o.type=='MESH' and not o.hide_render and o.name!=model.NAME:visible[o.name]=gk.world_mesh(o)[0]
 else:
  assert len(rec['fit']['skirt_selection'])>100 and len(pants)>500
  assert lower==[],stats
  assert all(c.digest(c.state(bpy.data.objects[n]))==c.digest(s) for n,s in rec['source_states'].items()),'Object state drift'
  assert all(c.rig_hash(bpy.data.objects[n])==h for n,h in rec['source_rigs'].items()),'Joint drift'
  assert all(c.material_hash(bpy.data.materials[n])==h for n,h in rec['source_materials'].items()),'Material drift'
  assert all(c.mesh_hash(bpy.data.objects[n])==h for n,h in rec['source_meshes'].items() if n!=model.NAME),'Unrelated mesh drift'
  # Restore coordinates in a temporary copy to prove topology, UVs, weights,
  # groups, material assignments and all other target data match the source.
  edited=ob.data;ob.data=edited.copy()
  for v,p in zip(ob.data.vertices,source_raw):v.co=p
  assert c.mesh_hash(ob)==rec['source_meshes'][model.NAME],'Non-coordinate target data changed'
  temporary=ob.data;ob.data=edited;bpy.data.meshes.remove(temporary)
  protected=rec['fit']['protected_vertices'];assert np.max(np.linalg.norm(raw[protected]-source_raw[protected],axis=1))==0
  waist=np.where(source_raw[:,2]>=.995)[0];assert np.max(np.linalg.norm(raw[waist]-source_raw[waist],axis=1))==0
  knees=np.where(source_raw[:,2]<=.59)[0];assert np.max(np.linalg.norm(raw[knees]-source_raw[knees],axis=1))==0
  stats['protected']={'unrelated_meshes':len(rec['source_meshes'])-1,'rigs':len(rec['source_rigs']),'materials':len(rec['source_materials']),
   'target_topology_uvs_weights_materials':'exact source match','protected_target_vertices':len(protected),'waist_fixed_vertices':len(waist),'knee_and_lower_fixed_vertices':len(knees),
   'raw_max_drift_m':float(np.linalg.norm(raw-source_raw,axis=1).max()),'evaluated_changed_max_drift_m':float(np.linalg.norm(co-source_world,axis=1).max()),
   'unrelated_visible_mesh_max_drift_m':max(float(np.linalg.norm(gk.world_mesh(bpy.data.objects[n])[0]-p,axis=1).max()) for n,p in visible.items())}
  stats['facings']=[];local=ob.matrix_world.inverted();base=np.array([list(local@__import__('mathutils').Vector(p)) for p in co])
  for facing in range(8):
   bpy.data.objects['Review_Turntable'].rotation_euler.z=math.radians((3-facing)*45);bpy.context.view_layer.update();pts,_=gk.world_mesh(ob);inv=ob.matrix_world.inverted();pts=np.array([list(inv@__import__('mathutils').Vector(p)) for p in pts]);drift=float(np.linalg.norm(pts-base,axis=1).max());assert drift<2e-6
   stats['facings'].append({'facing':facing,'local_eval_drift_m':drift})
stats['scope']='Static mounted rest, actual evaluated geometry, eight rigid viewing facings; gait/attack deformation and author review pending.'
stats['source_sha256']=spec['source_sha256'];stats['scene_sha256']=rec['sha256'];stats['author_review']='pending';stats['installed']=False
(OUT/'saved_checks.json').write_text(json.dumps(stats,indent=2));print('## saved fit checks',json.dumps(stats),flush=True)
