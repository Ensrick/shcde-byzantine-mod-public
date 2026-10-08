"""Independent read-only saved ONE initial dig pose; original p14 calibration.

Style preferences are separate from unchanged physical source limits. No scene
save, R31 restoration, intermediate motion, complete action or approval claim.
"""
import argparse,hashlib,importlib.util,json,math,sys
from pathlib import Path
import bpy,bmesh
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent;ACTION=HERE.parent;REPO=ACTION.parents[3]
R31=ACTION.parent/'dig_pose_r31/reference/inspect_static_pair.py'
AUDIT=HERE/'initial_workspace_audit.py'
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
prior=module('r31_source_pose_checks',R31);workspace=module('r33_original_workspace',AUDIT)
SOURCE,KEY,CAL=prior.SOURCE,prior.KEY,prior.CAL
REJECTED=ACTION.parent/'dig_pose_r31/out/start_probe.blend'
FIXED={SOURCE:'98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4',
 KEY:'ed9d8f1e6946272c1230e3b117bb00da70a01df418c56f7c333e7ed8bb34cac6',
 R31:'1dda5cec6edccd1cedc2865e27ad894a8a2ca90a7dc70516653977659e8d2f42',
 REJECTED:'c107797e35e94d50a381d8f0b09d8fdcae14129a38c1ae29f37b37171c0cff4f'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def receipt(p):return {'path':p.relative_to(REPO).as_posix(),'sha256':sha(p)}
def vec(v):return [float(x) for x in v]
def path(p):
    p=Path(p);p=p.resolve() if p.is_absolute() else (REPO/p).resolve()
    if not p.is_relative_to(REPO):raise ValueError('References stay in repository')
    return p

def wooden_triangles(shovel):
    eo=shovel.evaluated_get(bpy.context.evaluated_depsgraph_get());me=eo.to_mesh()
    try:
        if len(me.vertices)!=44:raise ValueError('Original44 shovel vertices required')
        me.calc_loop_triangles();vertices=[eo.matrix_world@v.co for v in me.vertices]
        faces=[tuple(t.vertices) for t in me.loop_triangles if all(i<16 for i in t.vertices)]
        if not faces:raise ValueError('Empty actual wooden shaft triangles')
        return {'verts':vertices,'faces':faces,'tree':BVHTree.FromPolygons(vertices,faces,all_triangles=True),
                'selection':[{'object':'B3_Shovel','original_wood_vertices':16,'selected_triangles':len(faces)}]}
    finally:eo.to_mesh_clear()

def closed_cuirass_hull(surface):
    # Temporary memory-only geometry: no Blender object/data-block is created.
    bm=bmesh.new()
    try:
        vertices=[bm.verts.new(v) for v in surface['verts']]
        result=bmesh.ops.convex_hull(bm,input=vertices,use_existing_faces=False)
        interior=list(set(result.get('geom_unused',[])+result.get('geom_interior',[])))
        if interior:bmesh.ops.delete(bm,geom=interior,context='VERTS')
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        if bm.calc_volume(signed=True)<0:bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
        volume=bm.calc_volume(signed=True)
        if volume<=1e-8 or not bm.faces or any(len(e.link_faces)!=2 for e in bm.edges):raise ValueError('Nonempty closed outward cuirass hull required')
        planes=[(f.calc_center_median().copy(),f.normal.copy()) for f in bm.faces]
        return planes,{'vertices':len(bm.verts),'edges':len(bm.edges),'faces':len(bm.faces),'signed_volume_m3':volume,'closed_two_faces_per_edge':True}
    finally:bm.free()

def shaft_body_geometry(cal):
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];pb=rig.pose.bones;W=rig.matrix_world;sh=bpy.data.objects['B3_Shovel'];T=sh.matrix_world
    P=(W@pb['pelvis'].matrix).translation;U=(W@pb['spine_03'].matrix).translation
    outfit,selection=workspace.outfit_bvh(('Byzantine_Quilted_Cuirass','Male_Peasant_Body'))
    stations={}
    for s in 'lr':stations[s]=((T.inverted()@(W@pb['hand_'+s].matrix))@Matrix(cal[s]['channel_hand_local'])).translation.z
    low,high=stations['r'],stations['l']
    if not 0<=low<high<=1.05:raise ValueError('Nonempty actual between-grasp wood segment required')
    samples=[]
    for i in range(33):
        z=low+(high-low)*i/32;center=T@Vector((0,0,z))
        if not P.z-.10<=center.z<=U.z+.12:continue
        ring=[workspace.nearest(outfit,q) for q in workspace.shaft_surface_samples(sh,T,z)]
        row=min(ring,key=lambda q:q['distance_m'])
        samples.append({'station_m':z,'center_world_m':vec(center),'minimum_exact_octagon_sample_surface_gap_m':row['distance_m'],'nearest_outfit':row})
    if not samples:raise ValueError('Empty torso/hip working shaft sample selection')
    cuirass=prior.checks.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig)
    shaft=wooden_triangles(sh);triangle_test=prior.checks.overlap_report(shaft,cuirass)
    triangle_test['selection']={'shaft':shaft['selection'],'cuirass':cuirass['selection']}
    planes,hull=closed_cuirass_hull(cuirass);signed=[]
    # Whole wooden shaft sampled, so a missed enclosed section outside the local
    # proximity band does not get an automatic pass from unsigned nearest gap.
    for i in range(33):
        z=1.05*i/32;center=T@Vector((0,0,z))
        for label,p in [('center',center),*[(str(j),q) for j,q in enumerate(workspace.shaft_surface_samples(sh,T,z))]]:
            max_plane=max((p-c).dot(n) for c,n in planes)
            signed.append({'station_m':z,'sample':label,'max_outward_hull_plane_m':max_plane,'inside_closed_convex_hull':max_plane<-1e-6})
    inside=[q for q in signed if q['inside_closed_convex_hull']]
    return {'selection':selection,'actual_grasp_stations_m':stations,'working_band_world_z_m':[P.z-.10,U.z+.12],
      'working_segment_samples':samples,'minimum_working_octagon_surface_gap_m':min(q['minimum_exact_octagon_sample_surface_gap_m'] for q in samples),
      'maximum_working_octagon_surface_gap_m':max(q['minimum_exact_octagon_sample_surface_gap_m'] for q in samples),
      'working_axial_sample_span_m':samples[-1]['station_m']-samples[0]['station_m'],
      'shaft_cuirass_actual_triangle_test':triangle_test,'closed_cuirass_hull':hull,
      'closed_hull_whole_wood_sample_count':len(signed),'closed_hull_inside_sample_count':len(inside),'closed_hull_inside_examples':inside[:12],
      'minimum_max_outward_hull_plane_m':min(q['max_outward_hull_plane_m'] for q in signed),
      'nesting_scope':'Conservative closed convex cuirass envelope; an inside sample refuses this nesting guard, but may lie in an actual concavity. It is not a full body/garment containment proof.'}

def comfort(rig,targets):
    result={};W=rig.matrix_world;pb=rig.pose.bones
    flex_low,flex_high=map(float,targets['preferred_elbow_flexion_deg']);reachmax=float(targets['preferred_hand_reach_fraction_max'])
    if not 0<flex_low<flex_high<180 or not 0<reachmax<1:raise ValueError('Explicit finite arm-comfort preferences required')
    for s in 'lr':
        S,E,H=[(W@pb[n+s].matrix).translation for n in ('upperarm_','lowerarm_','hand_')]
        reach=(H-S).length/((E-S).length+(H-E).length);flex=180-math.degrees((S-E).angle(H-E))
        result[s]={'reach_fraction':reach,'elbow_flexion_deg':flex,'preferred_flexion_met':flex_low<=flex<=flex_high,'preferred_reach_met':reach<=reachmax}
    return {'arms':result,'preferred_flexion_deg':[flex_low,flex_high],'preferred_reach_fraction_max':reachmax,
      'all_arm_comfort_preferences_met':all(q['preferred_flexion_met'] and q['preferred_reach_met'] for q in result.values()),
      'scope':'Authoring/review preferences only, not source physical anatomy caps.'}

def current_style_geometry(cal,targets):
    geometry=shaft_body_geometry(cal);arms=comfort(bpy.data.objects['Shared_Humanoid_CC0_Rig'],targets)
    near=geometry['minimum_working_octagon_surface_gap_m']<=float(targets['shaft_surface_gap_to_working_torso_max_m'])+2e-5
    return {'shaft':geometry,'arm_comfort':arms,'near_body_style_target_met':near,
       'all_measured_style_preferences_met':near and arms['all_arm_comfort_preferences_met']}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ('scene','params','scene-sha','out'):ap.add_argument('--'+n,required=True)
    ap.add_argument('--case',default=str(ACTION/'case.json'));args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    paths={n:path(getattr(args,n.replace('-','_'))) for n in ('scene','params','case','out')}
    if paths['out'].exists() or not paths['out'].is_relative_to(ACTION/'out'):raise ValueError('Fresh ignored R33 output only')
    if any(not paths[n].is_relative_to(ACTION) for n in ('scene','params','case')):raise ValueError('Only owned R33 initial/case')
    helpers=[Path(__file__).resolve(),R31,AUDIT,prior.HELPERS/'arm_solver.py',prior.HELPERS/'validate_cycle.py',prior.HELPERS/'contact_path.py',prior.MOTION/'inspect_motion.py',CAL]
    inputs=[*FIXED,*helpers,*[p for n,p in paths.items() if n!='out']];pinned={p:sha(p) for p in inputs}
    for p,digest in FIXED.items():
        if pinned[p]!=digest:raise ValueError('Protected original/reference changed:'+p.name)
    if pinned[paths['scene']]!=args.scene_sha.lower():raise ValueError('Final native does not match supplied hash')
    case=json.loads(paths['case'].read_text(encoding='utf-8'));targets=case['review_targets']
    required=('shaft_surface_gap_to_working_torso_max_m','preferred_shaft_surface_gap_m','preferred_hand_reach_fraction_max','LH_axial_offset_m','preferred_elbow_flexion_deg')
    if any(n not in targets for n in required):raise ValueError('Explicit near-body/comfort/contact intent required')
    if not math.isfinite(float(targets['shaft_surface_gap_to_working_torso_max_m'])) or not 0<float(targets['shaft_surface_gap_to_working_torso_max_m'])<=.05:raise ValueError('Near-body target must remain within requested5cm')
    if abs(float(targets['LH_axial_offset_m'])-.255)>1e-8:raise ValueError('Protected authorized midpoint offset required')
    key=json.loads(KEY.read_text(encoding='utf-8'));cal=json.loads(CAL.read_text(encoding='utf-8'))
    source=prior.shared.isolated_snapshot(SOURCE,True);base=prior.capture_reference(SOURCE,cal);base['style_measurements']=current_style_geometry(cal,targets)
    rejected=prior.capture_reference(REJECTED,cal);rejected['style_measurements']=current_style_geometry(cal,targets)
    red=not rejected['style_measurements']['near_body_style_target_met'] and not rejected['style_measurements']['arm_comfort']['all_arm_comfort_preferences_met']
    if not red:raise ValueError('Rejected R31 start did not reproduce haftgap/reach style RED')
    raw=json.loads(paths['params'].read_text(encoding='utf-8'));p=raw.get('params',raw)
    if 'slide_l' not in p or abs(float(p['slide_l'])-.255)>1e-8:raise ValueError('Explicit source LH midpoint offset required')
    row=prior.inspect_pose(paths['scene'],paths['params'],source,key,cal,'near_body_initial_ONLY')
    style=current_style_geometry(cal,targets);extra=[];shaft=style['shaft']
    for pair in ('r_cuirass','r_shield','l_shield'):
        for n in ('crossing','coplanar_overlap','touching'):
            if row['actual_mesh_pairs'][pair]['narrow_phase'][n]:extra.append({'check':'strict_other3_combined_skin_sleeve_'+n,'pair':pair,'value':row['actual_mesh_pairs'][pair]['narrow_phase'][n]})
    for n in ('crossing','coplanar_overlap','touching'):
        if shaft['shaft_cuirass_actual_triangle_test']['narrow_phase'][n]:extra.append({'check':'actual_wooden_shaft_cuirass_'+n,'value':shaft['shaft_cuirass_actual_triangle_test']['narrow_phase'][n]})
    if shaft['closed_hull_inside_sample_count']:extra.append({'check':'gross_shaft_nesting_in_closed_convex_cuirass_hull','value':shaft['closed_hull_inside_sample_count']})
    mechanical=not row['failures'] and not extra
    for p,digest in pinned.items():
        if sha(p)!=digest:raise ValueError('Pinned input/helper changed during inspection:'+p.name)
    passed=mechanical and style['near_body_style_target_met']
    report={'schema':'hoplite_one_near_body_initial_r33_checks/1','scope':'ONE saved initial pose only. No destination, pair, animation, interpolation, force, full dig, export/install or author approval.',
      'case':receipt(paths['case']),'source':receipt(SOURCE),'key':receipt(KEY),'script':receipt(Path(__file__).resolve()),'helpers':[receipt(p) for p in helpers[1:]],
      'original_p14_reference':base,'rejected_R31_start_RED':rejected,'haft_gap_and_reach_RED_confirmed':red,'initial':row,
      'review_targets':targets,'style_measurements':style,'additional_geometry_failures':extra,'original_mechanical_and_geometry_checks_passed':mechanical,
      'near_body_initial_checks_passed':passed,'all_style_preferences_met':style['all_measured_style_preferences_met'],
      'limitations':['Original p14 calibration caps, full RH G and LH .255 source orientation/radial/fingers, source assets/rest/limb lengths/scales/feet/backshield and source-forward knees remain protected.',
      'Existing distal selector excludes proximal65percent upperarm/intended garment joins. Original left skin identities are inherited only; new skin identities refuse, and other3 skin+sleeve equipment crossings refuse. Original left cloth joins are reported separately.',
      'Shaft proximity samples actual octagonal wood only between calibrated grasp stations and the explicit torso/hip working band; blade/coif global nearest points are excluded.',
      'Full wooden-shaft actual cuirass triangle crossings and closed convex cuirass envelope samples guard gross nesting; conservative hull may include true concavities and is not a universal body/outfit penetration proof.',
      'Comfort60–110degrees/reach.85 are local review preferences, not expanded or replacement physical anatomy limits. Physical pass and style verdict remain separate.',
      'There are no R31 body, pitch, yaw, roll or tip-height restoration gates; coherent source-body accommodation is allowed.',
      'No measurement is author approval or proof of safe future motion.'],'scene_saved':False,'author_approved':False,'installed':False}
    paths['out'].parent.mkdir(parents=True,exist_ok=True);paths['out'].write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
    print('R33_INITIAL_ONLY',json.dumps({'output':receipt(paths['out']),'passed':passed,'mechanical_pass':mechanical,'failures':row['failures']+extra,
       'shaftgap':shaft['minimum_working_octagon_surface_gap_m'],'comfort':style['arm_comfort'],'all_style_preferences_met':style['all_measured_style_preferences_met']}),flush=True)
    if not passed:raise ValueError('Native onepose source/geometry/near-body checks failed; report retained')

if __name__=='__main__':main()
