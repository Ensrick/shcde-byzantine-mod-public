"""Inset only the new shoulder support below the real donor plate; no source edits."""
import bpy,json,sys,hashlib
from pathlib import Path
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=False)
sys.path[:0]=[str(repo/'art/lord/varangian_base/arm_reset_r26'),str(repo/'art/lord/varangian_base/carry_skirt_r28'),str(repo/'art/lord/varangian_base/skirt_restore_r29')]
from guard import source_guard
from clavicle_guard import check_clavicles
from model_signature import signature
from evidence import write_evidence
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
prior=Path(bpy.data.filepath);meta=json.loads((prior.parent/'build.json').read_text());assert sha(prior)==meta['candidate_sha256'];authority=Path(meta['source']);assert sha(authority)==meta['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(authority));bpy.context.scene.frame_set(240);bpy.context.view_layer.update();original=signature();print('## V3 original authority captured',flush=True)
bpy.ops.wm.open_mainfile(filepath=str(prior));s=bpy.context.scene;s.frame_set(240);bpy.context.view_layer.update();baseline=signature()
for c,rows in original.items():
 for n,v in rows.items():
  a,b=v,baseline[c][n]
  if c=='bindings' and n in ('Lord_R26_Original_Quaternius_Arms','Lord_R28_Original_Quaternius_Sleeves'):
   a,b=dict(a),dict(b)
   for k in ('hide_render','hidden'):a.pop(k);b.pop(k)
  assert a==b,(c,n)
print('## V3 paired source preservation held before edit',flush=True)
rig=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig'];arm=bpy.data.objects['Lord_R26_Original_Quaternius_Arms'];reset=json.loads(Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json').read_text());profile=json.loads(Path('C:/CodexArtBackups/lord-varangian/carry_skirt_r28/arms_v9/candidate.json').read_text())['clavicle_profile']
source_guard(rig,arm,reset);check_clavicles(rig,profile)
coverage=meta['proximal_support']
for side in ('l','r'):
 name='Lord_R30_Proximal_Shoulder_Underlay_'+side;o=bpy.data.objects[name];S=rig.data.bones['upperarm_'+side].head_local.copy();E=rig.data.bones['lowerarm_'+side].head_local.copy();axis=(E-S).normalized();idx=[d.value-1 for d in o.data.attributes['R30_original_source_vertex'].data];before_radius=[];after_radius=[];dist=[]
 for j,i in enumerate(idx):
  p=arm.data.vertices[i].co.copy();q=p-S;a=q.dot(axis);r=q-axis*a;t=max(0,min(1,(a+.02)/.135));t=t*t*(3-2*t);factor=.70+.14*t;fitted=S+axis*a+r*factor
  o.data.vertices[j].co=fitted;before_radius.append(r.length);after_radius.append(r.length*factor);dist.append((fitted-p).length)
 o.data.update();o['R30_support_scope']='Declared radial inset of proximal source topology below donor plates; original authority unchanged.'
 coverage[name].update(raw_geometry_weights_uv='Source topology/UV/weights exact. New support coordinates use declared tapered radial fitting around original rest upper-arm axis; hidden original source coordinates untouched.',coordinate_transform=dict(method='proximal radial taper on exact source-ID coordinates',center=list(S),axis=list(axis),axial_unchanged=True,radial_proximal=.70,radial_distal=.84,t_parameter='smoothstep(clamp((axial+0.02)/0.135,0,1))',equation='center + axis*axial + (source-center-axis*axial)*(0.70+0.14*t)'),source_max_radius_m=max(before_radius),fitted_max_radius_m=max(after_radius),maximum_new_clone_vertex_displacement_m=max(dist))
after=signature()
for c,rows in baseline.items():
 for n,v in rows.items():
  if c=='meshes' and n in coverage:
   a,b=dict(v),dict(after[c][n]);a.pop('co');b.pop('co');assert a==b,(c,n,'Unexpected beyond fitted coordinates')
  else:assert after[c][n]==v,(c,n)
source_guard(rig,arm,reset);check_clavicles(rig,profile)
candidate=out/'Lord_R30_Donor_Arms_Prototype.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
meta.update(status='PROPOSED INSET SHOULDER FIT V3; SAVED AUDIT/VIEWS PENDING',candidate=str(candidate),candidate_sha256=sha(candidate),previous_candidate=str(prior),previous_candidate_sha256=sha(prior),proximal_support=coverage,original_arm_guard=source_guard(rig,arm,reset),clavicle_guard=check_clavicles(rig,profile));write_evidence(out/'build.json',meta);write_evidence(out/'baseline_signature.json',original);print('## Saved inset donor shoulder v3',candidate,flush=True)
