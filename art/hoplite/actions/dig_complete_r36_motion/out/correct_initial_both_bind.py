"""Separate seed: correct only old RIGHT native rest frame, no regripping."""
import bpy,json,math,sys,hashlib,time
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent.parent;ROOT=H.parents[3]
sys.path[:0]=[str(H/'reference'),str(H.parent/'dig_arm_push_r26'),str(H.parent/'dig_reset_r34/reference')]
from native_both_arm_solver import NativeBothArmSolver
import validate_cycle as mesh
import inspect_initial as inspection
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def receipt(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)}
def matrices(M):return [[float(v) for v in rr] for rr in M]
def crossing_faces(a,b):
    return {tuple(a['faces'][i]) for i,j in a['tree'].overlap(b['tree']) if mesh.triangle_pair_kind([a['verts'][k] for k in a['faces'][i]],[b['verts'][k] for k in b['faces'][j]])=='crossing'}
source=H.parent/'dig_r20/out/key/p14.blend';key=ROOT/'art/hoplite/review/dig_motion_r21/protected_baseline_key.json'
seed=H.parent/'dig_elbow_outward_r36/out/initial_elbow_outward.blend';out=H/'out/initial_both_bind_seed.json';dest=H/'out/initial_both_bind_seed.blend'
assert not out.exists() and not dest.exists(),'Fresh evidence only'
paths=[source,key,seed,H/'reference/native_both_arm_solver.py',H/'reference/guard_both_bind_hinge.py',H/'reference/native_left_arm_solver.py']
pins={p:sha(p) for p in paths};bpy.ops.wm.open_mainfile(filepath=str(source));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
solver=NativeBothArmSolver(rig,json.loads(key.read_text(encoding='utf-8')))
casepath=H.parent/'dig_reset_r34/case.json';case=json.loads(casepath.read_text(encoding='utf-8'))
original_forearms=inspection.source_forearm_clearance(case)
coat=mesh.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig)
source_L=crossing_faces(mesh.evaluated_triangles(['Male_Peasant_Arms'],rig,'l',distal=True),coat)
feet={s:(rig.matrix_world@rig.pose.bones['foot_'+s].matrix).copy() for s in 'lr'}
bpy.ops.wm.open_mainfile(filepath=str(seed));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];pb=rig.pose.bones;W=rig.matrix_world.copy();solver.bind(rig)
fixed={n:b.matrix_basis.copy() for n,b in pb.items()};objects={n:bpy.data.objects[n].matrix_world.copy() for n in ('B3_Shovel','B3_Soil_Lump','Byzantine_Left_Forearm_Shield')}
Mh={s:(W@pb['hand_'+s].matrix).copy() for s in 'lr'};S=solver._shoulder('r');Wr=Mh['r'].translation;E0=(W@pb['lowerarm_r'].matrix).translation.copy()
before=solver.guard.audit(rig);trials=[];winner=None
def test(E,phi):
    solver.reset_motion();solver.apply('r',Mh['r'],E);audit=solver.guard.check(rig)
    coat=mesh.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig);back=mesh.evaluated_triangles(['Byzantine_Left_Forearm_Shield'],rig)
    arm=mesh.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_R'],rig,'r',distal=True)
    if not all(x['faces'] for x in (coat,back,arm)):raise ValueError('Empty RH equipped selection')
    equipment={n:mesh.overlap_report(arm,obj)['narrow_phase'] for n,obj in (('cuirass',coat),('shield',back))}
    containment=inspection.candidate_forearm_clearance(case,original_forearms)
    # The existing LEFT source-new faces stay explicitly open; no collision
    # exemption for RIGHT, and no moving/hiding/recolouring of donor geometry.
    passed=not any(r[k] for r in equipment.values() for k in ('crossing','coplanar_overlap','touching','degenerate'))
    unchanged=max(mesh.matrix_error(pb[n].matrix_basis,M)[2] for n,M in fixed.items() if n not in ('upperarm_r','lowerarm_r','hand_r'))
    row={'phi_from_old_reviewed_E_deg':phi,'elbow_world':list(E),'native_guard':audit,'R_equipment':equipment,'R_equipment_passed':passed,
         'forearm_containment':containment,'non_RH_arm_bases_unchanged_max':unchanged,'hands':{s:mesh.matrix_error(W@pb['hand_'+s].matrix,Mh[s]) for s in 'lr'}}
    if unchanged>2e-6:raise ValueError('Other protected pose changed')
    trials.append(row);return passed
if test(E0,0):winner=trials[-1]
else:
    C,r,u=solver._circle('r',S,Wr);v=(E0-C).normalized();w=u.cross(v);options=[]
    for i in range(720):
        phi=i*.5-180;E=C+r*(v*math.cos(math.radians(phi))+w*math.sin(math.radians(phi)))
        solver.reset_motion();reasons,m=solver._physical('r',S,E,Mh['r'],solver._predict('r',S,E,Mh['r']))
        if not reasons:options.append((phi,E,m))
    options.sort(key=lambda p:((p[1]-E0).length,p[1].z))
    for phi,E,m in options[:10]:
        if test(E,phi):winner=trials[-1];break
saved=None
if winner:
    T=objects['B3_Shovel'];coat=mesh.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig)
    combined=mesh.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_L'],rig,'l',distal=True)
    donor=mesh.evaluated_triangles(['Male_Peasant_Arms'],rig,'l',distal=True)
    winner['inherited_LH_geometry_OPEN']={'new_donor_arm_cuirass_faces':[list(f) for f in sorted(crossing_faces(donor,coat)-source_L)],'combined_cuirass':mesh.overlap_report(combined,coat)['narrow_phase']}
    solver.reset_motion();capture={s:solver.capture(s,Mh[s],(W@pb['lowerarm_'+s].matrix).translation,t=0) for s in 'lr'}
    winner['new_seed_capture']=capture
    winner['source_feet_errors']={s:mesh.matrix_error(W@pb['foot_'+s].matrix,feet[s]) for s in 'lr'}
    winner['fixed_scene_object_errors']={n:mesh.matrix_error(bpy.data.objects[n].matrix_world,M) for n,M in objects.items()}
    winner['fixed_complete_grasps']={s:matrices(T.inverted()@W@pb['hand_'+s].matrix) for s in 'lr'}
    winner['full_basis']={n:matrices(b.matrix_basis) for n,b in pb.items()}
    bpy.context.scene['hoplite_status']='SOURCE_BOTH_BIND_CORRECTED_STATIC_SEED_NOT_COLLISION_FREE_OR_AUTHOR_APPROVED'
    bpy.context.scene['original_R36_seed_sha256']=pins[seed]
    bpy.context.scene['native_both_solver_sha256']=pins[H/'reference/native_both_arm_solver.py']
    bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True);saved=receipt(dest)
for p,d in pins.items():assert sha(p)==d,'Consumed evidence changed'
report={'schema':'r36_both_bind_corrected_initial_seed/1','scope':'ONE separate static starting seed. Old RIGHT true-rest reconstruction corrected at same S/E/full hand if equipment passes. LEFT/tool/body/head/feet/shield/fingers unchanged. Original R34 physical cap values, original source rest/key/hand axes immutable. Existing LEFT garment RED preserved and reported; no full-mesh, trajectory, pixels or author approval. No alteration of old R36 seed.',
        'script':receipt(Path(__file__)),'inputs':[receipt(p) for p in paths],'source_policy':solver.guard.policy_receipt(),'old_seed_guard_refused':before,'trials':trials,'winner':winner,'saved_scene':saved}
out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
print('BOTH_BIND_NEW_SEED',json.dumps({'report':receipt(out),'scene':saved,'trials':len(trials),'guard_and_R_equipment_passed':bool(winner)}),flush=True)
