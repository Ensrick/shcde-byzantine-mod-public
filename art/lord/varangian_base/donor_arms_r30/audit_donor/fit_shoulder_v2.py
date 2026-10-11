"""Close only the proximal shoulder joint beneath the donor plates.

The visible support is an exact source-mesh subset, not a replacement cap, new
finger pose, or generated whole sleeve. The guarded hidden authority is intact.
"""
import bpy,bmesh,json,sys,hashlib
from pathlib import Path
from mathutils import Matrix
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=False)
sys.path[:0]=[str(repo/'art/lord/varangian_base/arm_reset_r26'),str(repo/'art/lord/varangian_base/carry_skirt_r28'),str(repo/'art/lord/varangian_base/skirt_restore_r29')]
from guard import source_guard
from clavicle_guard import check_clavicles
from model_signature import signature
from evidence import write_evidence
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
prior=Path(bpy.data.filepath);oldmeta=json.loads((prior.parent/'build.json').read_text());assert sha(prior)==oldmeta['candidate_sha256']
# Pair independent freshly opened original and candidate in this process. Do
# not trust a reference captured at an unrecorded evaluated state in another
# process; every original raw coordinate and shape-key entry still must match.
authority=Path(oldmeta['source']);assert sha(authority)==oldmeta['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(authority));bpy.context.scene.frame_set(240);bpy.context.view_layer.update();original=signature()
original_values={o.name:[(k.name,k.value) for k in o.data.shape_keys.key_blocks] for o in bpy.data.objects if o.type=='MESH' and o.data.shape_keys}
bpy.ops.wm.open_mainfile(filepath=str(prior));s=bpy.context.scene;s.frame_set(240);bpy.context.view_layer.update();baseline=signature()
assert original_values=={o.name:[(k.name,k.value) for k in o.data.shape_keys.key_blocks] for o in bpy.data.objects if o.type=='MESH' and o.data.shape_keys}
for c,rows in original.items():
 for n,v in rows.items():
  if c=='bindings' and n in ('Lord_R26_Original_Quaternius_Arms','Lord_R28_Original_Quaternius_Sleeves'):
   a,b=dict(v),dict(baseline[c][n])
   for k in ('hide_render','hidden'):a.pop(k);b.pop(k)
   assert a==b
  else:assert baseline[c][n]==v,(c,n)
rig=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig'];arm=bpy.data.objects['Lord_R26_Original_Quaternius_Arms'];reset=json.loads(Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json').read_text());profile=json.loads(Path('C:/CodexArtBackups/lord-varangian/carry_skirt_r28/arms_v9/candidate.json').read_text())['clavicle_profile']
source_guard(rig,arm,reset);check_clavicles(rig,profile)
mat=bpy.data.materials.new('Lord_R30_Proximal_Shoulder_Leather');mat.use_nodes=True;bs=mat.node_tree.nodes['Principled BSDF'];bs.inputs['Base Color'].default_value=(.075,.035,.020,1);bs.inputs['Roughness'].default_value=.86
noise=mat.node_tree.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=85;noise.inputs['Detail'].default_value=2
bump=mat.node_tree.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.18;bump.inputs['Distance'].default_value=.002;mat.node_tree.links.new(noise.outputs['Fac'],bump.inputs['Height']);mat.node_tree.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
names={g.index:g.name for g in arm.vertex_groups};added=[];coverage={}
for side in ('l','r'):
 S=rig.data.bones['upperarm_'+side].head_local.copy();E=rig.data.bones['lowerarm_'+side].head_local.copy();axis=(E-S).normalized()
 shares={v.index:sum(g.weight for g in v.groups if names[g.group]=='upperarm_'+side) for v in arm.data.vertices}
 axial={v.index:(v.co-S).dot(axis) for v in arm.data.vertices}
 faces=[p for p in arm.data.polygons if sum(shares[i] for i in p.vertices)/len(p.vertices)>.15 and all(-.075<=axial[i]<=.115 for i in p.vertices)]
 ids={i for p in faces for i in p.vertices};assert 30<len(ids)<700,(side,len(ids))
 o=arm.copy();o.data=arm.data.copy();o.name='Lord_R30_Proximal_Shoulder_Underlay_'+side;s.collection.objects.link(o)
 bm=bmesh.new();bm.from_mesh(o.data);bm.verts.ensure_lookup_table();attr=bm.verts.layers.int.new('R30_original_source_vertex')
 for v in bm.verts:v[attr]=v.index+1
 bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.index not in ids],context='VERTS');bm.to_mesh(o.data);bm.free();o.data.update()
 o.hide_render=False;o.hide_viewport=False;o.hide_set(False);o.data.materials.clear();o.data.materials.append(mat)
 for p in o.data.polygons:p.material_index=0
 o['R30_support_scope']='Only proximal protected original shoulder-surface subset below real donor armor; source co/weights/UV unchanged.';o['R30_source_arm_mesh']='Lord_R26_Original_Quaternius_Arms'
 added.append(o.name);coverage[o.name]=dict(vertices=len(o.data.vertices),faces=len(o.data.polygons),source_vertex_ids=sorted(ids),source_axial_extent_m=[min(axial[i] for i in ids),max(axial[i] for i in ids)],maximum_declared_distal_extent_m=.115,relative_to='Guarded original upperarm head and rest upperarm axis',raw_geometry_weights_uv='Exact source subset; no joint or vertex relocation; original material replaced only on new support clone.',purpose='Close proximal shoulder seam beneath real donor scale-arm and pauldron, not giant Quaternius cap.')
after=signature()
for c,rows in baseline.items():
 for n,v in rows.items():assert after[c][n]==v,(c,n)
source_guard(rig,arm,reset);check_clavicles(rig,profile)
candidate=out/'Lord_R30_Donor_Arms_Prototype.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
meta=dict(oldmeta);meta.update(status='PROPOSED DONOR ARM FIT V2; SAVED AUDIT AND VIEWS PENDING',candidate=str(candidate),candidate_sha256=sha(candidate),previous_candidate=str(prior),previous_candidate_sha256=sha(prior),new_objects=oldmeta['new_objects']+added,proximal_support=coverage,new_connector_material=mat.name,original_arm_guard=source_guard(rig,arm,reset),clavicle_guard=check_clavicles(rig,profile));write_evidence(out/'build.json',meta);write_evidence(out/'baseline_signature.json',original)
print('## Saved real donor arm shoulder fit v2',candidate,coverage,flush=True)
