"""Fresh saved-scene source safety, native sleeve coverage, and model views."""
import bpy,json,sys,hashlib,math
from pathlib import Path
from mathutils import Vector
import numpy as np
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=False)
sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base'),str(repo/'art/lord/varangian_base/arm_reset_r26'),str(repo/'art/lord/varangian_base/carry_skirt_r28'),str(repo/'art/lord/varangian_base/skirt_restore_r29')]
import gear_kit as gk,render_sprites as rs,game_team_tint
from guard import source_guard
from clavicle_guard import check_clavicles
from model_signature import signature
from evidence import write_evidence
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=Path(bpy.data.filepath);meta=json.loads((source.parent/'build.json').read_text());assert sha(source)==meta['candidate_sha256']
# Pair independent freshly opened native files at the same phase. Preserve all
# original raw co, every shape-key array/value, and the original guard envelope.
# No cape, hidden object, or raw coordinate is excluded from this exact gate.
def shape_values():return {o.name:[(k.name,k.value) for k in o.data.shape_keys.key_blocks] for o in bpy.data.objects if o.type=='MESH' and o.data.shape_keys}
def shape_metadata():
 data={}
 for o in bpy.data.objects:
  if o.type=='MESH' and o.data.shape_keys:
   key=o.data.shape_keys
   data[o.name]=dict(use_relative=key.use_relative,eval_time=key.eval_time,reference_key=key.reference_key.name if key.reference_key else None,blocks=[dict(name=k.name,relative_key=k.relative_key.name if k.relative_key else None,**{n:getattr(k,n,None) for n in ('value','mute','vertex_group','interpolation','slider_min','slider_max','frame','lock_shape')}) for k in key.key_blocks])
 return data
original=Path(meta['source']);assert sha(original)==meta['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(original));bpy.context.scene.frame_set(240);bpy.context.view_layer.update();baseline=signature();original_shape_values=shape_values();original_shape_metadata=shape_metadata()
bpy.ops.wm.open_mainfile(filepath=str(source));s=bpy.context.scene;s.frame_set(240);bpy.context.view_layer.update();rig=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig'];arm=bpy.data.objects['Lord_R26_Original_Quaternius_Arms']
reset=json.loads(Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json').read_text());profile=json.loads(Path('C:/CodexArtBackups/lord-varangian/carry_skirt_r28/arms_v9/candidate.json').read_text())['clavicle_profile']
assert shape_values()==original_shape_values,'An original shape-key value changed'
assert shape_metadata()==original_shape_metadata,'Original shape-key metadata changed'
after=signature();changed={}
for category,old in baseline.items():
 changed[category]=[n for n in old if old[n]!=after[category].get(n)]
 assert changed[category]==meta['protected_source_changes'][category],(category,changed[category])
for name in changed['bindings']:
 a,b=dict(baseline['bindings'][name]),dict(after['bindings'][name])
 for k in ('hide_render','hidden'):a.pop(k);b.pop(k)
 assert a==b,(name,'Unexpected binding change')
# Clone actual original hand raw subsets from persistent source vertex mapping.
hands=bpy.data.objects['Lord_R30_Original_Closed_Hands'];mapping=[d.value-1 for d in hands.data.attributes['R30_original_source_vertex'].data]
assert all(hands.data.vertices[j].co==arm.data.vertices[i].co for j,i in enumerate(mapping))
rawgroups={g.index:g.name for g in arm.vertex_groups};newgroups={g.index:g.name for g in hands.vertex_groups}
assert all({newgroups[g.group]:g.weight for g in hands.data.vertices[j].groups}=={rawgroups[g.group]:g.weight for g in arm.data.vertices[i].groups} for j,i in enumerate(mapping))
originalfaces={tuple(p.vertices):p for p in arm.data.polygons}
for p in hands.data.polygons:
 q=originalfaces[tuple(mapping[i] for i in p.vertices)];assert p.material_index==q.material_index
 for uv,newuv in zip(arm.data.uv_layers,hands.data.uv_layers):
  assert all(newuv.data[j].uv==uv.data[i].uv for j,i in zip(p.loop_indices,q.loop_indices))
for name,coverage in meta.get('proximal_support',{}).items():
 o=bpy.data.objects[name];idx=[d.value-1 for d in o.data.attributes['R30_original_source_vertex'].data]
 assert set(idx)==set(coverage['source_vertex_ids'])
 groups={g.index:g.name for g in o.vertex_groups}
 if coverage.get('coordinate_transform'):
  transform=coverage['coordinate_transform'];center=Vector(transform['center']);axis=Vector(transform['axis'])
  for j,i in enumerate(idx):
   p=arm.data.vertices[i].co.copy();q=p-center;a=q.dot(axis);r=q-axis*a;t=max(0,min(1,(a+.02)/.135));t=t*t*(3-2*t);expected=center+axis*a+r*(transform['radial_proximal']+(transform['radial_distal']-transform['radial_proximal'])*t)
   assert (o.data.vertices[j].co-expected).length<1e-7,(name,j,'Declared new-clone fit mismatch')
 else:assert all(o.data.vertices[j].co==arm.data.vertices[i].co for j,i in enumerate(idx))
 assert all({groups[g.group]:g.weight for g in o.data.vertices[j].groups}=={rawgroups[g.group]:g.weight for g in arm.data.vertices[i].groups} for j,i in enumerate(idx))
 for p in o.data.polygons:
  q=originalfaces[tuple(idx[i] for i in p.vertices)];assert p.material_index==0
  for uv,newuv in zip(arm.data.uv_layers,o.data.uv_layers):
   assert all(newuv.data[j].uv==uv.data[i].uv for j,i in zip(p.loop_indices,q.loop_indices))
for side in ['l','r']:
 for role in ['shoulder','upper','lower']:
  o=bpy.data.objects['Lord_R30_Scale_'+role+'_'+side];allowed={'upperarm_'+side,'lowerarm_'+side}
  assert set(g.name for g in o.vertex_groups)<=allowed
  for v in o.data.vertices:
   assert abs(sum(g.weight for g in v.groups)-1)<1e-6
   assert np.isfinite(v.co).all()
samples=[];targets=['Lord_R14_Lamellar_Torso','Lord_R14_Belt','Lord_R14_Waist_Cushion','Lord_Mace']
first_counts=None;largest_contacts={}
for f in range(240,361):
 s.frame_set(f);bpy.context.view_layer.update();source_guard(rig,arm,reset);check_clavicles(rig,profile)
 counts={};contacts={};trees={n:gk.world_bvh(bpy.data.objects[n]) for n in targets} if f%10==0 else {}
 for n in meta['new_objects']:
  o=bpy.data.objects[n];points,tri=gk.world_mesh(o);assert len(points)>20 and len(tri)>20 and np.isfinite(points).all(),(f,n)
  counts[n]=[len(points),len(tri)]
  if trees:
   tree=gk.world_bvh(o);contacts[n]={t:len(tree.overlap(bt)) for t,bt in trees.items()}
   for t,c in contacts[n].items():largest_contacts[n+' / '+t]=max(c,largest_contacts.get(n+' / '+t,0))
 if first_counts is None:first_counts=counts
 assert counts==first_counts,('Unexpected arm geometry count changed',f,counts)
 samples.append(dict(frame=f,counts=counts,contacts=contacts))
audit=dict(status='PASS DECLARED SOURCE/COVERAGE GUARDS; COLLISION DIAGNOSTICS NOT ACCEPTANCE',source_authority=dict(path=str(original),sha256=sha(original),capture='Independently freshly opened original native, evaluated at frame 240; then independently freshly opened candidate at frame 240. Every original raw mesh and shape-key coordinate, UV, weight, binding, rig, action and material checked. All original shape-key values and metadata exact. No hidden-cape exclusions.'),candidate_sha256=sha(source),checked_native_frames=121,protected_source_delta=changed,all_original_shape_values_exact=True,all_original_shape_metadata_exact=True,source_hand_subset_vertices=len(mapping),source_hand_coordinates_weights_exact=True,proximal_joint_subset_exact=meta.get('proximal_support',{}),normalized_same_limb_skin=True,source_arm_guard=source_guard(rig,arm,reset),clavicle_guard=check_clavicles(rig,profile),surface_counts=first_counts,diagnostic_contact_maxima=largest_contacts,samples=samples,limits='121 actual saved carry-walk source guard and finite constant geometry samples.13 sampled surface-overlap phases identify intersections; no closed-volume clearance or all-action anatomy proof. Complete moving visual review/cape rebake/author acceptance separate. Source hand and proximal joint topology subsets not new poses. Original rig/mace untouched.')
write_evidence(out/'audit.json',audit);print('## R30 saved guard/sleeve coverage',121,first_counts,flush=True)
s.frame_set(240);bpy.context.view_layer.update();cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,4);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s.cycles.use_denoising=True;s.render.threads_mode='FIXED';s.render.threads=2
views={};camera=gk.ensure_camera('R30 donor arm fit');focus=Vector((0,-.04,1.12))
for name,d,scale,target in [('front',(0,-4,.1),1.63,focus),('quarter',(3,-4,.1),1.63,focus),('left_side',(4,0,.1),1.63,focus),('rear',(0,4,.1),1.63,focus),('arm_closeup',(3,-4,.2),.95,Vector((.17,-.1,1.2)))]:
 camera.location=target+Vector(d);camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=scale;p=out/(name+'.png');gk.render_png(camera,p,(760,800));views[name]=dict(path=str(p),sha256=sha(p));print('## R30 model arm view',name,flush=True)
write_evidence(out/'views.json',dict(candidate_sha256=sha(source),native_frame=240,views=views,scope='Actual saved native model; four fixed appearance views and arm close-up. No cosmetic raster edits or exported atlas. Review material tint is applied in memory only.'))
