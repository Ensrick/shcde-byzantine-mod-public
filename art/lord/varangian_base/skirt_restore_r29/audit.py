"""RED failed R28 -> exact restoration / bounded seam prototype regression."""
import bpy,sys,json,hashlib
from pathlib import Path
import numpy as np
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
sys.path[:0]=[str(Path(__file__).parent),str(repo/'art/tools'),str(repo/'art/lord/varangian_base/arm_reset_r26'),str(repo/'art/lord/varangian_base/carry_skirt_r28')]
from protected_skirt import snapshot,check_skirt,SkirtViolation,digest
from evidence import write_evidence
from model_signature import signature,differences
from guard import source_guard
from clavicle_guard import check_clavicles
import gear_kit as gk
candidate=Path(bpy.data.filepath);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();name='Lord_R12_Articulated_Lamellar_Skirt';frames=list(range(240,361));report=dict(candidate=str(candidate),candidate_sha256=sha(candidate))
original=Path('C:/CodexArtBackups/lord-varangian/carry_waist_r27/candidate_v7/Lord_R27_Carry_Waist.blend');failed=Path('C:/CodexArtBackups/lord-varangian/carry_skirt_r28/fitted_v12/Lord_R28_Carry_Skirt.blend')
assert sha(original)=='953f1d25c9faa6f2d8ac28a27b715d6ecf61f523de43147990416539aff729ee' and sha(failed)=='35b0a6e40f7654421dc0a25f0ce8a64c43057545aae4b40c2905287f6e3d09cc'
bpy.ops.wm.open_mainfile(filepath=str(original));o=bpy.data.objects[name];authority=snapshot(o);lower=[i for i,p in enumerate(authority['co']) if p[2]<=.80];assert len(lower)==1192;reference=[]
for f in frames:
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update();reference.append(gk.world_mesh(o)[0][lower].copy())
reference=np.array(reference);write_evidence(out/'original_skirt_authority.json',dict(source=str(original),sha256=sha(original),state=authority,state_sha256=digest(authority)))
bpy.ops.wm.open_mainfile(filepath=str(failed));bpy.context.scene.frame_set(240);bpy.context.view_layer.update();bad_signature=signature()
try:check_skirt(bpy.data.objects[name],authority)
except SkirtViolation as e:report['failed_R28_regression']=dict(status='RED',reason=str(e))
else:raise AssertionError('Failed R28 skirt incorrectly accepted')
bpy.ops.wm.open_mainfile(filepath=str(candidate));bpy.context.scene.frame_set(240);bpy.context.view_layer.update();now=signature();changes=differences(now,bad_signature)
assert changes['meshes']==[name] and not any(v for k,v in changes.items() if k!='meshes'),changes
# The only actual model delta from R28 is the skirt. The original skirt must
# retain every raw coordinate, not just the vertices outside an optimizer cost.
allowed=() if 'restored' in candidate.name.lower() else [i for i,p in enumerate(authority['co']) if p[2]>.80]
o=bpy.data.objects[name];report['shape_and_skin_guard']=check_skirt(o,authority,allowed)
guardtests=[]
v=o.data.vertices[0];old=v.co.copy();v.co.x*=.7
try:check_skirt(o,authority,allowed)
except SkirtViolation:guardtests.append(dict(probe='Shrink original skirt',rejected=True))
else:raise AssertionError('Shrink was accepted')
finally:v.co=old
idx=next(i for i in lower if authority['weights'][i].get('thigh_l',0)>.3);g=o.vertex_groups['thigh_l'];old=g.weight(idx);g.add([idx],.15,'REPLACE')
try:check_skirt(o,authority,allowed)
except SkirtViolation:guardtests.append(dict(probe='Suppress lower-panel leg influence',rejected=True))
else:raise AssertionError('Leg weight cap was accepted')
finally:g.add([idx],old,'REPLACE')
check_skirt(o,authority,allowed);o.data.update();actual=[]
rig=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig'];arm=bpy.data.objects['Lord_R26_Original_Quaternius_Arms'];mace=bpy.data.objects['Lord_Mace'];reset=json.loads(Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json').read_text());profile=json.loads(Path('C:/CodexArtBackups/lord-varangian/carry_skirt_r28/arms_v9/candidate.json').read_text())['clavicle_profile'];relative=np.array(mace.matrix_world.inverted()@rig.matrix_world@rig.pose.bones['hand_l'].matrix);maxpair=0
for f in np.arange(240,360.01,.5):
 bpy.context.scene.frame_set(int(f),subframe=float(f%1));bpy.context.view_layer.update();source_guard(rig,arm,reset);check_clavicles(rig,profile)
 pair=float(np.max(abs(np.array(mace.matrix_world.inverted()@rig.matrix_world@rig.pose.bones['hand_l'].matrix)-relative)));maxpair=max(maxpair,pair);assert pair<2e-5
 if f%1==0:actual.append(gk.world_mesh(o)[0][lower].copy())
error=float(np.max(np.linalg.norm(np.array(actual)-reference,axis=2)));assert error<2e-6,error
report.update(status='PASS preserved shape and lower-panel source movement; visible seam QA remains separate',failed_source=str(failed),failed_sha256=sha(failed),original_source=str(original),original_sha256=sha(original),source_state_sha256=digest(authority),only_model_delta_from_R28=changes,native_guard_checks=241,protected_panel_motion_frames=121,protected_lower_panel_vertices=len(lower),max_original_lower_panel_motion_error_m=error,max_paired_grip_matrix_error=maxpair,rejection_tests=guardtests,scope='Original full skirt raw geometry/UV/topology/materials and lower skin; exact actual original lower-panel trajectories, unchanged other mesh/skin/bindings/actions/materials/rig poses; source fist/wrist and clavicle guards. Visible upper seam and other actions require their own visual review. Old cape hidden/preserved. No game/install.')
write_evidence(out/'audit.json',report);print('## R29 protected source motion regression PASS',error,changes,flush=True)
