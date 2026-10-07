"""Compact read-only saved R23/R22 movement, contacts, fingers, blade receipt."""
import bpy,json,math,hashlib
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
REPO=Path(__file__).resolve().parents[5];HERE=Path(__file__).resolve().parent
SOURCE=REPO/'art/hoplite/actions/dig_r20/out/key/p14.blend'
KEY=REPO/'art/hoplite/actions/dig_r20/out/key/p14_key.json'
R22=REPO/'art/hoplite/actions/dig_arm_drive_r22/out/hoplite_arm_drive_r22.blend'
R23=REPO/'art/hoplite/actions/dig_deep_drive_r23/out/hoplite_deep_drive_r23.blend'
K=json.loads(KEY.read_text());G={s:Matrix(K['hand_rel'][s]) for s in 'lr'}
FINGERS=[n for n in K['basis'] if n.startswith(('thumb','index','middle','ring','pinky'))]
HEAD_NAMES=['CC0_Eyebrows','CC0_Eyes','CC0_Head_Only','Hoplite_CC0_Black_Beard']
def v(x):return [float(a) for a in x]
def m(x):return [[float(a) for a in r] for r in x]
def angle(a,b):
    q=a.to_quaternion().rotation_difference(b.to_quaternion()).normalized()
    return math.degrees(2*math.atan2(Vector((q.x,q.y,q.z)).length,abs(q.w)))
def head_distance(point):
    dg=bpy.context.evaluated_depsgraph_get();V=[];F=[];eyes=[]
    for name in HEAD_NAMES:
        o=bpy.data.objects[name];eo=o.evaluated_get(dg);me=eo.to_mesh();gid=o.vertex_groups['Head'].index
        try:
            me.calc_loop_triangles();world=[eo.matrix_world @ z.co for z in me.vertices];base=len(V);V+=world
            if name=='CC0_Eyes':eyes=world
            keep={z.index for z in me.vertices if sum(g.weight for g in z.groups if g.group==gid)>.8}
            F += [[base+i for i in t.vertices] for t in me.loop_triangles if all(i in keep for i in t.vertices)]
        finally:eo.to_mesh_clear()
    nearest=BVHTree.FromPolygons(V,F,all_triangles=True).find_nearest(point)
    center=sum(eyes,Vector())/len(eyes)
    return {'nearest_head_surface_m':nearest[3],'to_eye_vertex_centroid_m':(point-center).length}
def blade_bounds():
    o=bpy.data.objects['B3_Shovel'];eo=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=eo.to_mesh()
    try:
        iron={i for i,mat in enumerate(o.data.materials) if mat and 'iron' in mat.name.lower()}
        ids=sorted({i for p in me.polygons if p.material_index in iron for i in p.vertices})
        local=[me.vertices[i].co.copy() for i in ids];world=[eo.matrix_world @ z for z in local]
        return {'material_selection':[o.data.materials[i].name for i in sorted(iron)],'selected_vertex_count':len(ids),
            'local_z_range_m':[min(z.z for z in local),max(z.z for z in local)],
            'evaluated_world_minimum_xyz_m':[min(z[i] for z in world) for i in range(3)],
            'evaluated_world_maximum_xyz_m':[max(z[i] for z in world) for i in range(3)],
            'depth_below_world_z0_m':max(0,-min(z.z for z in world)),
            'vertices_below_world_z0_count':sum(z.z<0 for z in world)}
    finally:eo.to_mesh_clear()
def snapshot(t,include_head=False):
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];W=rig.matrix_world;pb=rig.pose.bones;TM=W @ pb['spine_02'].matrix
    T=bpy.data.objects['B3_Shovel'].matrix_world;row={'t':t,'pelvis':v((W @ pb['pelvis'].matrix).translation),'torso_matrix':m(TM),'tip_center':v(T @ Vector((0,0,1.3))),'arms':{}}
    for s in 'lr':
        S,E,H=[(W @ pb[n+'_'+s].matrix).translation.copy() for n in ('upperarm','lowerarm','hand')]
        row['arms'][s]={'shoulder':v(S),'elbow':v(E),'wrist':v(H),'elbow_flexion_deg':180-math.degrees((S-E).angle(H-E)),
            'shoulder_wrist_distance_m':(H-S).length}
    if include_head:row['right_wrist_head_distance']=head_distance(Vector(row['arms']['r']['wrist']))
    return row
for n,b in K['basis'].items():bpy.data.objects['Shared_Humanoid_CC0_Rig'].pose.bones[n].matrix_basis=Matrix(b)
bpy.data.objects['B3_Shovel'].matrix_world=Matrix(K['shovel']);bpy.context.view_layer.update();base=snapshot(0,True);TM0=Matrix(base['torso_matrix'])
def add_relative(row):
    TM=Matrix(row['torso_matrix']);row['pelvis_displacement_m']=v(Vector(row['pelvis'])-Vector(base['pelvis']))
    row['torso_rotation_change_deg']=angle(TM,TM0)
    for s in 'lr':
        a=row['arms'][s];H=Vector(a['wrist']);H0=Vector(base['arms'][s]['wrist']);C=TM @ TM0.inverted() @ H0
        a['wrist_world_displacement_m']=v(H-H0);a['wrist_world_displacement_length_m']=(H-H0).length
        a['torso_carried_displacement_m']=v(C-H0);a['torso_carried_displacement_length_m']=(C-H0).length
        a['arm_residual_world_m']=v(H-C);a['arm_residual_length_m']=(H-C).length
        a['elbow_extension_from_p14_deg']=base['arms'][s]['elbow_flexion_deg']-a['elbow_flexion_deg']
    return row
def audit(path,event_times):
    bpy.ops.wm.open_mainfile(filepath=str(path));scene=bpy.context.scene;fps=scene.render.fps/scene.render.fps_base;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];W=rig.matrix_world;pb=rig.pose.bones
    maxcontact={s:{'position_m':0,'angle_deg':0,'matrix_element':0} for s in 'lr'};maxfinger=0;native=[]
    for frame in range(scene.frame_start,scene.frame_end+1):
        scene.frame_set(frame);bpy.context.view_layer.update();T=bpy.data.objects['B3_Shovel'].matrix_world
        for s in 'lr':
            H=T.inverted() @ W @ pb['hand_'+s].matrix
            for name,val in [('position_m',(H.translation-G[s].translation).length),('angle_deg',angle(H,G[s])),('matrix_element',max(abs(H[i][j]-G[s][i][j]) for i in range(4) for j in range(4)))]:maxcontact[s][name]=max(maxcontact[s][name],val)
        for n in FINGERS:
            B=pb[n].matrix_basis;target=K['basis'][n];maxfinger=max(maxfinger,max(abs(B[i][j]-target[i][j]) for i in range(4) for j in range(4)))
        r=add_relative(snapshot((frame-scene.frame_start)/fps));r['frame']=frame
        native.append({'frame':frame,'t':r['t'],'Rflex':r['arms']['r']['elbow_flexion_deg'],'Lflex':r['arms']['l']['elbow_flexion_deg'],'Rresidual':r['arms']['r']['arm_residual_length_m'],'Lresidual':r['arms']['l']['arm_residual_length_m'],'tip':r['tip_center']})
    events=[]
    for label,t in event_times:
        frame=scene.frame_start+t*fps;scene.frame_set(int(frame),subframe=frame-int(frame));bpy.context.view_layer.update();r=add_relative(snapshot(t,True));r['event']=label;r['blade']=blade_bounds();events.append(r)
    return {'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'native_frames_checked':len(native),'fps':fps,
        'maximum_complete_hand_relative_errors':maxcontact,'finger_basis_count':len(FINGERS),'maximum_finger_basis_element_error':maxfinger,
        'minimum_right_flexion_native':min(native,key=lambda r:r['Rflex']),'maximum_right_arm_residual_native':max(native,key=lambda r:r['Rresidual']),
        'events':events,'native_progression':native}
r22=audit(R22,[('prep',.3),('approach',.94),('press',1.2)])
r23=audit(R23,[('prep',.24),('contact',.82),('deep',1.15),('empty lift',1.95),('end',2.7)])
def progression(cycle,a,b):
    ea=next(x for x in cycle['events'] if x['event']==a);eb=next(x for x in cycle['events'] if x['event']==b)
    return {'from':a,'to':b,'right_elbow_extension_deg':ea['arms']['r']['elbow_flexion_deg']-eb['arms']['r']['elbow_flexion_deg'],
        'right_wrist_translation_m':v(Vector(eb['arms']['r']['wrist'])-Vector(ea['arms']['r']['wrist'])),
        'blade_tip_translation_m':v(Vector(eb['tip_center'])-Vector(ea['tip_center']))}
out={'scope':'Compact read-only reopened saved candidates. Native contacts compare complete hand-to-tool matrices and every p14 finger basis. Torso residual is source wrist minus spine_02-carried source point. Blade iron material vertex selection is identified; head-region distance is diagnostic. Native integer audit supplements root independent325sample reopened checks, not author visual approval.',
    'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'baseline':base,'head_surface_objects':HEAD_NAMES,'r22':r22,'r23':r23,
    'r22_approach_to_press':progression(r22,'approach','press'),'r23_contact_to_deep':progression(r23,'contact','deep')}
(HERE/'r23_saved_motion_audit.json').write_text(json.dumps(out,indent=2))
print('PROGRESSION',json.dumps({k:out[k] for k in ('r22_approach_to_press','r23_contact_to_deep')}),flush=True)
for r in r23['events']:print('R23_EVENT',json.dumps(r),flush=True)
print('CONTACTS',json.dumps({'r22':r22['maximum_complete_hand_relative_errors'],'r23':r23['maximum_complete_hand_relative_errors'],'r23_fingers':r23['maximum_finger_basis_element_error']}),flush=True)
