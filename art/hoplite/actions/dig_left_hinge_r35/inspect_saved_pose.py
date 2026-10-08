"""Read-only independent reopening of one R35 static pose.

Source calibration is initialized only on untouched p14. Checks the saved
native scene, original meshes/rest/fingers, head/neck locals, planted feet,
signed source knee planes, actual equipped arm surfaces and forearm enclosure.
None of these numerical checks grants author approval or proves animation.
"""
import argparse, json, math, sys
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

H=Path(__file__).resolve().parent
R34=H.parent/'dig_reset_r34'
sys.path[:0]=[str(R34/'reference'),str(H.parent/'dig_arm_push_r26')]
import guard_upper_body as g
import validate_cycle as c
import inspect_initial as inspection

def crossed(a,b):
    return {tuple(a['faces'][i]) for i,j in a['tree'].overlap(b['tree'])
            if c.triangle_pair_kind([a['verts'][k] for k in a['faces'][i]],
                                    [b['verts'][k] for k in b['faces'][j]])=='crossing'}

def main():
    args=argparse.ArgumentParser()
    args.add_argument('--candidate',type=Path,required=True)
    args.add_argument('--out',type=Path,required=True)
    a=args.parse_args(sys.argv[sys.argv.index('--')+1:])
    candidate=a.candidate.resolve()
    assert not a.out.exists(), 'Preserve previous inspection'
    seed=R34/'out/initial_pose_v4.blend'
    assert g._sha(seed)=='0bcf7641edf896d322979ee51e22fd09832b3d34effb694ab7e87169c8acff8e'
    sha_before=g._sha(candidate)
    bpy.ops.wm.open_mainfile(filepath=str(g.SOURCE))
    rig=bpy.data.objects[g.RIG_NAME];W=rig.matrix_world.copy();pb=rig.pose.bones
    K=json.loads(g.KEY.read_bytes());guard=g.NativeGuard(rig,K)
    case=json.loads((R34/'case.json').read_bytes())
    containment_source=inspection.source_forearm_clearance(case)
    skin_source={s:crossed(c.evaluated_triangles(['Male_Peasant_Arms'],rig,s,distal=True),
                         c.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig)) for s in 'lr'}
    feet={s:(W@pb['foot_'+s].matrix).copy() for s in 'lr'}
    knees={}
    for s in 'lr':
        hip,knee,ankle=[(W@pb[n+'_'+s].matrix).translation for n in ('thigh','calf','foot')]
        knees[s]=(knee-hip).cross(ankle-knee).normalized()
    bpy.ops.wm.open_mainfile(filepath=str(seed))
    rig=bpy.data.objects[g.RIG_NAME];pb=rig.pose.bones;W=rig.matrix_world.copy()
    seed_assets=c.capture_assets();head={n:pb[n].matrix_basis.copy() for n in ('neck_01','Head')}
    old_elbow=(W@pb['lowerarm_l'].matrix).translation.copy()
    mount=(W@pb['spine_02'].matrix).inverted()@bpy.data.objects['Byzantine_Left_Forearm_Shield'].matrix_world
    seed_tool=bpy.data.objects['B3_Shovel'].matrix_world.copy()
    contacts={s:seed_tool.inverted()@(W@pb['hand_'+s].matrix) for s in 'lr'}
    bpy.ops.wm.open_mainfile(filepath=str(candidate))
    rig=bpy.data.objects[g.RIG_NAME];pb=rig.pose.bones;W=rig.matrix_world.copy()
    scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
    audit=guard.audit(rig);assets=c.capture_assets();errors=[]
    if assets!=seed_assets:errors.append('Original mesh/UV/weights/rest selection changed')
    if not audit['passed']:errors.append('Frozen native upper body refusal')
    head_errors={n:c.matrix_error(pb[n].matrix_basis,M) for n,M in head.items()}
    if any(row[2]>2e-5 for row in head_errors.values()):errors.append('Head or neck local changed')
    foot_errors={s:c.matrix_error(W@pb['foot_'+s].matrix,feet[s]) for s in 'lr'}
    if any(row[2]>2e-5 for row in foot_errors.values()):errors.append('Planted foot changed')
    knee_rows={}
    for s in 'lr':
        hip,knee,ankle=[(W@pb[n+'_'+s].matrix).translation for n in ('thigh','calf','foot')]
        bend=math.degrees((knee-hip).angle(ankle-knee))
        alignment=knees[s].dot((knee-hip).cross(ankle-knee).normalized())
        knee_rows[s]={'flexion_deg':bend,'source_forward_plane_alignment':alignment}
        if not 4<bend<135 or alignment<=0:errors.append('Knee direction/range '+s)
    mount_error=c.matrix_error(bpy.data.objects['Byzantine_Left_Forearm_Shield'].matrix_world,W@pb['spine_02'].matrix@mount)
    if mount_error[2]>2e-5:errors.append('Shield mounting changed')
    tool=bpy.data.objects['B3_Shovel'].matrix_world.copy()
    axis=tool.to_3x3().col[2].normalized()
    if axis.z>=0:errors.append('Shovel blade direction is not down')
    current_contacts={s:tool.inverted()@(W@pb['hand_'+s].matrix) for s in 'lr'}
    right_contact_error=c.matrix_error(current_contacts['r'],contacts['r'])
    if right_contact_error[2]>2e-5:errors.append('Right whole tool-relative grasp changed')
    left_contact_tests=[]
    for turn in (0,-45,-90,-135):
        reference=Matrix.Rotation(math.radians(turn),4,'Z')@contacts['l']
        axial=current_contacts['l'].translation.z-reference.translation.z
        reference.translation.z+=axial
        left_contact_tests.append({'octant_deg':turn,'axial_return_to_blade_m':axial,
                                   'matrix_error':c.matrix_error(current_contacts['l'],reference)})
    grasp=min(left_contact_tests,key=lambda row:row['matrix_error'][2])
    if grasp['matrix_error'][2]>2e-5 or abs(grasp['axial_return_to_blade_m'])>.18002:errors.append('Left intact source-wood contact changed')
    if audit['arms']['l']['wrist']['palm_up']<=0 or audit['arms']['r']['wrist']['palm_up']>=0:errors.append('Underhand/overhand role reversed')
    containment=inspection.candidate_forearm_clearance(case,containment_source)
    geometry={};coat=c.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig)
    shield=c.evaluated_triangles(['Byzantine_Left_Forearm_Shield'],rig)
    for s in 'lr':
        skin=c.evaluated_triangles(['Male_Peasant_Arms'],rig,s,distal=True)
        arm=c.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+s.upper()],rig,s,distal=True)
        if not all(p['faces'] for p in (skin,arm,coat,shield)):errors.append('Empty actual mesh selection '+s)
        new=crossed(skin,coat)-skin_source[s]
        geometry[s]={'new_skin_faces':[list(f) for f in sorted(new)],
                     'coat':c.overlap_report(arm,coat)['narrow_phase'],
                     'shield':c.overlap_report(arm,shield)['narrow_phase'],
                     'skin_selection':skin['selection'],'equipped_selection':arm['selection']}
        if new:errors.append('New actual skin/cuirass crossing '+s)
        if any(geometry[s]['shield'][kind] for kind in ('crossing','coplanar_overlap','touching','degenerate')):errors.append('Actual arm/shield contact '+s)
    if not containment['passed']:errors.append('New forearm enclosure')
    new_elbow=(W@pb['lowerarm_l'].matrix).translation
    elbow_down=old_elbow.z-new_elbow.z
    if elbow_down<.05:errors.append('Requested left elbow direction not lowered')
    if scene.frame_start!=1 or scene.frame_end!=1:errors.append('Not one static pose')
    if g._sha(candidate)!=sha_before:raise ValueError('Native file changed during read-only inspection')
    result={'status':'PROPOSED_AUTHOR_PENDING' if not errors else 'DIAGNOSTIC_REFUSED',
            'passed':not errors,'errors':errors,'scope':'ONE saved static pose only; source signed knees, original assets/fists/head locals, physical upper-body caps, scoped actual arm equipment and forearm hulls. Proximal shoulder/garment joins and natural appearance require actual pixel review. No animation or game install.',
            'inputs':[g._receipt(p) for p in (g.SOURCE,g.KEY,seed,H/'case.json')],
            'candidate':g._receipt(candidate),'script':g._receipt(Path(__file__)),
            'guard':audit,'original_assets_equal':assets==seed_assets,'assets':assets,
            'head_neck_local_errors':head_errors,'feet_errors':foot_errors,'knees':knee_rows,
            'shield_mount_error':mount_error,'right_grasp_error':right_contact_error,
            'left_contact':grasp,'shaft_down_axis':list(axis),
            'left_elbow_lowered_m':elbow_down,'left_elbow_world':list(new_elbow),
            'containment':containment,'geometry':geometry,'author_approved':False,'installed':False}
    a.out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print('R35_REOPENED',json.dumps({'passed':result['passed'],'errors':errors,'receipt':g._receipt(a.out)}),flush=True)

if __name__=='__main__':main()
