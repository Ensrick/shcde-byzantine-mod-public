"""Read-only native initial shaft/outfit workspace; no fitted/saved scene."""
import argparse,hashlib,json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent;ACTION=HERE.parent;REPO=ACTION.parents[3]
H=ACTION.parent/'dig_arm_push_r26';sys.path.insert(0,str(H))
from arm_solver import ArmSolver,wrist_decomp
from contact_path import contact_matrix
SOURCE=ACTION.parent/'dig_r20/out/key/p14.blend'
START=ACTION.parent/'dig_pose_r31/out/start_probe.blend'
KEY=REPO/'art/hoplite/review/dig_motion_r21/protected_baseline_key.json'
CAL=ACTION.parent/'dig_grip_r14/surface_calibration.json'
FAILED=ACTION.parent/'dig_pose_r32/out/start_fit_summary.json'
FIXED={SOURCE:'98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4',
 START:'c107797e35e94d50a381d8f0b09d8fdcae14129a38c1ae29f37b37171c0cff4f',
 KEY:'ed9d8f1e6946272c1230e3b117bb00da70a01df418c56f7c333e7ed8bb34cac6'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def receipt(p):return {'path':p.relative_to(REPO).as_posix(),'sha256':sha(p)}
def v(q):return [float(a) for a in q]
def forward():return Vector((-math.sin(math.radians(20)),-math.cos(math.radians(20)),0))
def outfit_bvh(names):
    vertices=[];faces=[];selection=[];dg=bpy.context.evaluated_depsgraph_get()
    for name in names:
        obj=bpy.data.objects.get(name)
        if obj is None or obj.type!='MESH':raise ValueError('Nonempty original outfit required:'+name)
        eo=obj.evaluated_get(dg);me=eo.to_mesh()
        try:
            me.calc_loop_triangles();base=len(vertices)
            vertices.extend(eo.matrix_world@a.co for a in me.vertices)
            faces.extend(tuple(base+i for i in a.vertices) for a in me.loop_triangles)
            selection.append({'object':name,'evaluated_vertices':len(me.vertices),'triangles':len(me.loop_triangles)})
        finally:eo.to_mesh_clear()
    if not vertices or not faces:raise ValueError('Empty outfit surface')
    return BVHTree.FromPolygons(vertices,faces,all_triangles=True),selection
def nearest(row,point):
    q,n,i,d=row.find_nearest(point)
    if q is None:raise ValueError('Missing surface measurement')
    return {'point_world_m':v(q),'normal_world':v(n),'distance_m':d,'triangle_index':i}
def shaft_surface_samples(sh,T,z):
    # Exact radial outline of the original 8-sided wooden shaft, including edge
    # midpoints. Station does not turn the shaft into a guessed smooth cylinder.
    ring=sorted([a.co.copy() for a in sh.data.vertices[:16] if abs(a.co.z)<1e-7],key=lambda a:math.atan2(a.y,a.x))
    if len(ring)!=8:raise ValueError('Original wooden outline changed')
    result=[]
    for i,a in enumerate(ring):
        b=ring[(i+1)%len(ring)]
        for mix in (0.,.5):
            p=a.lerp(b,mix);p.z=z;result.append(T@p)
    return result
def pose_measure(scene,key,cal,offset):
    bpy.ops.wm.open_mainfile(filepath=str(scene));bpy.context.view_layer.update()
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];pb=rig.pose.bones;W=rig.matrix_world;sh=bpy.data.objects['B3_Shovel'];T=sh.matrix_world.copy()
    if len(sh.data.vertices)!=44:raise ValueError('Original shovel changed')
    solver=ArmSolver(rig,key);P=(W@pb['pelvis'].matrix).translation;U=(W@pb['spine_03'].matrix).translation
    bvh,selection=outfit_bvh(('Byzantine_Quilted_Cuirass','Male_Peasant_Body'));cuirass,_=outfit_bvh(('Byzantine_Quilted_Cuirass',))
    grips={};arms={};F=forward();right=F.cross(Vector((0,0,1)))
    for s in 'lr':
        hand=W@pb['hand_'+s].matrix;G=T.inverted()@hand;center=(G@Matrix(cal[s]['channel_hand_local'])).translation
        S,E,Hh=[(W@pb[n+s].matrix).translation for n in ('upperarm_','lowerarm_','hand_')];A,B=solver.lengths[s]
        flex=180-math.degrees((S-E).angle(Hh-E));span=(Hh-S).length
        grips[s]={'actual_wrist_station_m':G.translation.z,'actual_calibrated_grasp_station_m':center.z,'source_relative_axial_offset_m':offset if s=='l' else 0.,'actual_hand_rel_tool':[v(q) for q in G]}
        arms[s]={'S_world_m':v(S),'E_world_m':v(E),'W_world_m':v(Hh),'fixed_lengths_m':[A,B],
          'shoulder_to_wrist_m':span,'reach_fraction_of_full_length':span/(A+B),'elbow_flexion_deg':flex,
          'wrist_rightward_of_own_shoulder_m':(Hh-S).dot(right),'wrist_forward_of_own_shoulder_m':(Hh-S).dot(F),
          'elbow_nearest_cuirass_unsigned':nearest(cuirass,E)}
    low,high=grips['r']['actual_calibrated_grasp_station_m'],grips['l']['actual_calibrated_grasp_station_m']
    stations=sorted(set([low,high]+[low+(high-low)*i/16 for i in range(17)]))
    rings=[]
    for station in stations:
        center=T@Vector((0,0,station));surfaces=[nearest(bvh,q) for q in shaft_surface_samples(sh,T,station)]
        ring=min(surfaces,key=lambda q:q['distance_m'])
        rings.append({'station_m':station,'center_world_m':v(center),'within_pelvis_upper_spine_band':P.z-.10<=center.z<=U.z+.12,
          'minimum_sampled_actual_wood_surface_to_outfit_m':ring['distance_m'],'closest_outfit':ring})
    working=[a for a in rings if a['within_pelvis_upper_spine_band']]
    if not working:raise ValueError('No actual between-grasp torso/hip shaft samples')
    anchors=[]
    for height in (P.z+.03,P.z+.13,P.z+.23):
        center=Vector((P.x,P.y,height))
        for label,direction in [('front',F),('right_front',(F+right).normalized())]:
            q,n,index,distance=bvh.ray_cast(center+direction,-direction,2)
            if q is None:continue
            signed=(q-center).dot(direction)
            # The low frontal garment opening produced a far-side hit. Reject
            # it explicitly rather than calling every ray hit a front surface.
            if signed<=0:continue
            anchors.append({'side':label,'height_m':height,'surface_world_m':v(q),'outward_normal_world':v(n),
              'signed_outside_side_m':signed,'shaft_center_gap3cm_seed_world_m':v(q+n*.047)})
    return {'scene':receipt(scene),'pelvis_world_m':v(P),'upper_spine_world_m':v(U),'outfit_selection':selection,
       'tool_world':[v(q) for q in T],'shaft_unit_bladeward_world':v((T.to_3x3()@Vector((0,0,1))).normalized()),
       'wood_local_station_m':[0.,1.0499999523162842],'wood_vertex_radius_m':max(math.hypot(a.co.x,a.co.y) for a in sh.data.vertices[:16]),
       'grips':grips,'arms':arms,'between_grasp_station_range_m':[low,high],'between_grasp_surface_samples':rings,
       'working_segment_sampled_gap_range_m':[min(a['minimum_sampled_actual_wood_surface_to_outfit_m'] for a in working),max(a['minimum_sampled_actual_wood_surface_to_outfit_m'] for a in working)],
       'near_body_anchor_seeds':anchors,'original_caps':solver.bounds},anchors
def local_seed_circles(source,key,anchors):
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];solver=ArmSolver(rig,key);T=Matrix(source['tool_world']);oldR=T.to_3x3();proposals=[]
    middle=(.05957842990756+.52327429771423)*.5
    for anchor in anchors:
        if anchor['side']!='front' and anchor['height_m']>source['pelvis_world_m'][2]+.04:continue
        target=Vector(anchor['shaft_center_gap3cm_seed_world_m'])
        for yaw_change in (0.,35.,65.):
            rot=Matrix.Rotation(math.radians(yaw_change),3,'Z')@oldR;trial=rot.to_4x4();trial.translation=target-rot@Vector((0,0,middle));arms={}
            for s in 'lr':
                Mh=trial@contact_matrix(Matrix(key['hand_rel'][s]),s,.255);S=Vector(source['arms'][s]['S_world_m']);span=(Mh.translation-S).length
                A,B=solver.lengths[s];C=(A*A+B*B-span*span)/(2*A*B)
                arm={'wrist_world_m':v(Mh.translation),'shoulder_to_wrist_m':span,'reach_fraction':span/(A+B),
                    'geometric_flexion_deg':180-math.degrees(math.acos(C)) if -1<=C<=1 else None,'original_cap_circle_found':False}
                try:
                    E,row=solver.solve(s,Mh,Vector(source['arms'][s]['E_world_m']),previous=None)
                    arm.update(original_cap_circle_found=True,elbow_world_m=v(E),anatomy={n:row[n] for n in ('supination','extension','deviation_radial','elbow_flexion')})
                except Exception as ex:arm['failure']=str(ex)
                arms[s]=arm
            proposals.append({'anchor':anchor,'shaft_anchor_station_m':middle,'rigid_world_yaw_change_deg':yaw_change,
               'tool_world':[v(q) for q in trial],'arms':arms,'both_original_cap_circles_found':all(q['original_cap_circle_found'] for q in arms.values()),
               'source_grips_preserved_with_declared_midpoint_LH_offset_0255':True,'native_applied_saved_or_mesh_certified':False})
    return proposals
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',default=str(ACTION/'out/initial_workspace_audit.json'))
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []);out=Path(args.out);out=out.resolve() if out.is_absolute() else (REPO/out).resolve()
    if out.exists() or not out.is_relative_to(ACTION/'out'):raise ValueError('Fresh owned R33 ignored output only')
    paths=[*FIXED,CAL,FAILED,H/'arm_solver.py',H/'contact_path.py',Path(__file__).resolve()];pinned={p:sha(p) for p in paths}
    for p,digest in FIXED.items():
        if pinned[p]!=digest:raise ValueError('Original protected native/key changed:'+p.name)
    key=json.loads(KEY.read_text(encoding='utf-8'));cal=json.loads(CAL.read_text(encoding='utf-8'))
    initial,anchors=pose_measure(SOURCE,key,cal,0.);seeds=local_seed_circles(initial,key,anchors)
    rejected,_=pose_measure(START,key,cal,.255)
    failed=json.loads(FAILED.read_text(encoding='utf-8'));examples=failed.get('first_mesh_rejections',[])[:2]
    for p,digest in pinned.items():
        if sha(p)!=digest:raise ValueError('Pinned file changed while measuring:'+p.name)
    report={'schema':'hoplite_initial_haft_body_workspace_r33/1','scope':'Native protected initial and rejected R31 start measurements only, plus non-applied local anchor/circle diagnostics. No proposed scene or movement is saved/certified.',
      'source':receipt(SOURCE),'script':receipt(Path(__file__).resolve()),'inputs':[receipt(p) for p in paths if p!=Path(__file__).resolve()],
      'protected_p14_initial':initial,'rejected_R31_start':rejected,'desired_between_grasp_wood_surface_gap_m':[.02,.05],
      'local_native_original_cap_circle_seeds':seeds,'prior_failed_R32_actual_mesh_evidence':{'receipt':receipt(FAILED),'native_mesh_tests':failed.get('native_mesh_tests'),'first_rejections':examples},
      'diagnosis':['Original p14 initial uses the original wide LH station; later midpoint offsets must be reported explicitly, never treated as a new anatomy source.',
      'The rejected R31 start places the LH wrist across the torso toward its right side. Simple inward translation moves this already crossed target still further right while retaining source hand orientation, restricting its admissible elbow circle near the armor.',
      'Original-cap circle existence does not establish equipped geometry: the preserved actual R32 trials show left skin/sleeve crossings at otherwise solved arm targets.',
      'Use actual waist/chest-side surface anchors and coherent rigid shaft orientation across the body to reposition the LH target, then fit body/girdle/arms jointly within original caps. Do not repeat failed R31 translation or widen calibration.'],
      'limitations':['Sampled exact wooden-octagon ring-to-evaluated-outfit distances are unsigned nearest-surface measurements, not full nesting/penetration/visibility certificates.',
      'Proximity uses only the shaft between actual grasp stations and the explicit pelvis-to-upper-spine working band; blade/coif accidental global nearest points are excluded.',
      'Anchor normals come from actual triangles; center offset by radius+gap is a fitting seed, not a verified 2–5cm gap for an arbitrarily rotated haft.',
      'Local seeds preserve original RH G and LH full source orientation/radial/fingers with authorized midpoint .255; none are applied or checked for actual arm/armor triangle clearance.'],
      'scene_saved':False,'author_approved':False,'installed':False}
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
    print('R33_INITIAL_WORKSPACE',json.dumps({'output':receipt(out),'initial_gap_m':initial['working_segment_sampled_gap_range_m'],
       'rejected_start_gap_m':rejected['working_segment_sampled_gap_range_m'],'initial_arms':initial['arms'],'rejected_arms':rejected['arms'],
       'local_circle_both_count':sum(q['both_original_cap_circles_found'] for q in seeds)}),flush=True)
if __name__=='__main__':main()
