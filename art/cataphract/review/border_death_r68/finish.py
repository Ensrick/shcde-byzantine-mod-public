"""Assemble the actual native one-shot caches in a standalone review scene."""
from pathlib import Path
import bpy,json,sys,numpy as np,hashlib
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;R=H.parents[3];W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/border_death_r68');sys.path.insert(0,str(H))
from cache_display import freeze
sys.path.insert(0,str(R/'art/cataphract/review/fitted_walk_barding_r59'))
from rigid_partition import closest_on_triangles,triangulate
bpy.ops.wm.open_mainfile(filepath=str(W/'Cataphract_Death_R68_Armor.blend'));scene=bpy.context.scene;scene.render.threads=2
raw=np.load(W/'cloth_processed.npz')
for name in raw.files:freeze(bpy.data.objects[name],raw[name],'R68_Native_One_Shot')
armor=np.load(W/'armor_processed.npz')
for name in armor.files:freeze(bpy.data.objects[name],armor[name],'R68_Processed_Heavy_Armor')
edge_report=[]
for entry in json.loads((H/'cloth_native.json').read_text())['rebound_edges']:
 o=bpy.data.objects[entry['mesh']];reference=np.array([list(v.co) for v in o.data.vertices]);Q=armor[entry['target']]
 target=bpy.data.objects[entry['target']];tris,_=triangulate([tuple(p.vertices) for p in target.data.polygons]);normal=np.cross(Q[0,tris[:,1]]-Q[0,tris[:,0]],Q[0,tris[:,2]]-Q[0,tris[:,0]]);tris=tris[np.linalg.norm(normal,axis=1)>1e-8]
 ti,bw,anchor,distance=closest_on_triangles(reference,Q[0],tris);tri=tris[ti]
 def frame(q):
  u=q[tri[:,1]]-q[tri[:,0]];u/=np.linalg.norm(u,axis=1)[:,None];v=q[tri[:,2]]-q[tri[:,0]];v-=u*np.sum(v*u,axis=1)[:,None];v/=np.linalg.norm(v,axis=1)[:,None];return np.stack([u,v,np.cross(u,v)],axis=2)
 original=frame(Q[0]);offset=np.einsum('nji,nj->ni',original,reference-anchor)
 rows=np.array([np.sum(q[tri]*bw[:,:,None],axis=1)+np.einsum('nij,nj->ni',frame(q),offset) for q in Q]);before=rows.copy();rows[:,:,2]=np.maximum(rows[:,:,2],.016)
 assert np.isfinite(rows).all() and np.max(np.abs(rows[0]-reference))<1e-5
 freeze(o,rows,'R68_Final_Bound_Leather');edge_report.append({'mesh':o.name,'target':target.name,'final_hold_step_m':float(np.linalg.norm(np.diff(rows[-41:],axis=0),axis=2).max()),'floor_projection_max_m':float(np.linalg.norm(rows-before,axis=2).max())})
(H/'finished_edges.json').write_text(json.dumps(edge_report,indent=2),encoding='utf-8')
for o in scene.objects:
 for m in o.modifiers:
  if m.type=='COLLISION':m.show_viewport=m.show_render=False
source=json.loads((H/'source_inventory.json').read_text(encoding='utf-8'))['donor'];path=R/source['path'];assert hashlib.sha256(path.read_bytes()).hexdigest()==source['sha256']
with bpy.data.libraries.load(str(path),link=False) as (src,dst):dst.objects=['BR_R54_Ground_Blood']
pool=dst.objects[0];scene.collection.objects.link(pool);pool.name='R68_Donor_Ground_Blood';pool.animation_data_clear();pool.parent=None;pool.scale=(1,1,1)
scene.frame_set(73);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];pelvis=(rig.matrix_world@rig.pose.bones['pelvis'].matrix).translation
center=sum((pool.matrix_world@v.co for v in pool.data.vertices),Vector())/len(pool.data.vertices)
pool.location+=Vector((pelvis.x,pelvis.y,.006))-center
for frame,value in [(1,0),(49,0),(73,1),(193,1)]:pool.scale=(value,)*3;pool.keyframe_insert('scale',frame=frame)
for fc in pool.animation_data.action.fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
scene.frame_start=1;scene.frame_end=193;scene.render.fps=40;scene.frame_set(1)
# Keep the real Bullet release/roll through153. The raw pole keeps rolling
# during the corpse interval; its final reviewed display is explicitly held,
# alongside the processed garments. This is not natural solver convergence.
lance=bpy.data.objects['Cataphract_Lance'];scene.frame_set(153);bpy.context.view_layer.update()
held_lance=lance.matrix_world.copy()
for f in range(154,194):
 lance.matrix_world=held_lance
 for prop in ['location','rotation_quaternion','scale']:lance.keyframe_insert(prop,frame=f)
scene.frame_set(1)
(H/'lance_hold.json').write_text(json.dumps({'raw_cache':'dropped_lance.npz','hold_from':153,'hold_to':193,'treatment':'Explicit frozen Bullet pose153 after real release/roll; not a naturally settled simulation','raw_last40_max_matrix_step':float(np.abs(np.diff(np.load(W/'dropped_lance.npz')['world'][-41:],axis=0)).max())},indent=2),encoding='utf-8')
# Matrix decomposition chooses either quaternion sign. Adjacent opposite
# covers caused the half-frame shield/pole floor failure, despite identical
# integer poses. Canonicalize the complete keyed trajectory before saving.
compat=[]
for o in scene.objects:
 if not o.animation_data or not o.animation_data.action:continue
 action=o.animation_data.action;paths={fc.data_path for fc in action.fcurves if fc.data_path.endswith('rotation_quaternion')}
 for path in paths:
  fc={x.array_index:x for x in action.fcurves if x.data_path==path};assert set(fc)==set(range(4))
  times=sorted({float(k.co.x) for x in fc.values() for k in x.keyframe_points});previous=None;flipped=[]
  for f in times:
   value=np.array([fc[i].evaluate(f) for i in range(4)])
   if previous is not None and np.dot(value,previous)<0:
    value=-value;flipped.append(f)
    for i in range(4):
     keys=[k for k in fc[i].keyframe_points if abs(k.co.x-f)<1e-5];assert len(keys)==1
     key=keys[0];key.co.y=-key.co.y;key.handle_left.y=-key.handle_left.y;key.handle_right.y=-key.handle_right.y
   previous=value
  if flipped:compat.append({'object':o.name,'path':path,'flipped_key_frames':flipped})
(H/'quaternion_compatibility.json').write_text(json.dumps(compat,indent=2),encoding='utf-8')
scene['R68_status']='PROPOSED ordinary mounted death; source approval is not recipient approval; no export/install'
scene['R68_action']='Approved Border Rider R56/R114 ordinary fall; native bounded endpoint arm adaptation; fresh Bullet lance and native armor/cape/plume fall physics'
scene['R68_physics']='Native one-shot raw caches preserved; explicit moving-anchor jitter filter and mean final hold blend; sewn roots retained; live cloth disabled to avoid double simulation'
path=W/'Cataphract_Ordinary_Death_R68_Preview.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(path))
receipt={'scene':'Cataphract_Ordinary_Death_R68_Preview.blend','sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'status':'PROPOSED / author review pending','fps':40,'frames':[1,193],'fall_end':73,'physics':'fresh native one-shot armor/cape/plume plus explicit display filtering and frozen mean corpse hold; Bullet lance','donor':{'path':source['path'],'sha256':source['sha256'],'author_approved_cloth_review':'art/border_rider/review/cape_death_r114/README.md'},'cache_sha256':{n:hashlib.sha256((W/n).read_bytes()).hexdigest() for n in ['armor_native_raw.npz','cloth_native_raw.npz','armor_processed.npz','cloth_processed.npz','dropped_lance.npz']},'installation':False}
(H/'scene_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print('## final candidate',receipt,flush=True)
