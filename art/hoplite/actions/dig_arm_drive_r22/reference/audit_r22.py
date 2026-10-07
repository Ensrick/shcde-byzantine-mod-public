"""Read-only reopened R22/R21 world and torso-relative comparison."""
import bpy,json,math,sys,hashlib
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
REPO=Path(__file__).resolve().parents[5]; HERE=Path(__file__).resolve().parent
SOURCE=REPO/'art/hoplite/actions/dig_r20/out/key/p14.blend'
KEY=REPO/'art/hoplite/actions/dig_r20/out/key/p14_key.json'
R21=REPO/'art/hoplite/actions/dig_motion_r21/out/hoplite_dig_r21.blend'
R22=REPO/'art/hoplite/actions/dig_arm_drive_r22/out/hoplite_arm_drive_r22.blend'
K=json.loads(KEY.read_text())

def vec(v):return [float(x) for x in v]
def mat(m):return [[float(x) for x in r] for r in m]
def head_region_names():
    names=[]
    for o in bpy.data.objects:
        if o.type!='MESH':continue
        g=o.vertex_groups.get('Head')
        if g and any(any(z.group==g.index and z.weight>.8 for z in v.groups) for v in o.data.vertices):names.append(o.name)
    return names
HEAD_NAMES=head_region_names()
def head_surface(point):
    dg=bpy.context.evaluated_depsgraph_get();V=[];F=[];selections=[];eyes=[]
    for name in HEAD_NAMES:
        o=bpy.data.objects[name];g=o.vertex_groups.get('Head');eo=o.evaluated_get(dg);me=eo.to_mesh()
        try:
            me.calc_loop_triangles();base=len(V);world=[eo.matrix_world @ v.co for v in me.vertices];V += world
            if name=='CC0_Eyes':eyes=world
            keep={v.index for v in me.vertices if sum(z.weight for z in v.groups if z.group==g.index)>.8}
            faces=[[base+i for i in t.vertices] for t in me.loop_triangles if all(i in keep for i in t.vertices)]
            F+=faces;selections.append({'object':name,'triangles':len(faces),'materials':[m.name if m else None for m in o.data.materials]})
        finally:eo.to_mesh_clear()
    if not F:return None,selections
    hit=BVHTree.FromPolygons(V,F,all_triangles=True).find_nearest(point)
    result={'distance_m':hit[3],'nearest_world_point':vec(hit[0])} if hit else None
    if result is not None and eyes:
        center=sum(eyes,Vector())/len(eyes)
        result['evaluated_eyes_vertex_centroid_world']=vec(center)
        result['wrist_to_evaluated_eyes_vertex_centroid_m']=(point-center).length
    return result,selections

def snapshot(t):
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];pb=rig.pose.bones;W=rig.matrix_world
    TM=W @ pb['spine_02'].matrix;HM=W @ pb['Head'].matrix
    row={'t':t,'pelvis':vec((W @ pb['pelvis'].matrix).translation),'torso_matrix':mat(TM),'head_matrix':mat(HM),'arms':{}}
    for s in 'lr':
        S,E,H=[(W @ pb[n+'_'+s].matrix).translation.copy() for n in ('upperarm','lowerarm','hand')]
        row['arms'][s]={'shoulder':vec(S),'elbow':vec(E),'wrist':vec(H),'elbow_flexion_deg':180-math.degrees((S-E).angle(H-E)),
            'shoulder_wrist_distance_m':(H-S).length,'torso_local_elbow':vec(TM.inverted() @ E),'torso_local_wrist':vec(TM.inverted() @ H)}
    RH=Vector(row['arms']['r']['wrist']);marker=HM @ Vector((0,.09,0))
    surface,selections=head_surface(RH)
    row['right_wrist_head_distances']={'to_head_bone_origin_m':(RH-HM.translation).length,
        'to_head_bone_local_0_09_0_marker_m':(RH-marker).length,'wrist_minus_head_origin_m':vec(RH-HM.translation),
        'to_evaluated_head_weighted_surface':surface,'head_surface_selection':selections}
    T=bpy.data.objects['B3_Shovel'].matrix_world.copy();row['shovel']=mat(T);row['tip']=vec(T @ Vector((0,0,1.3)))
    return row

for n,m in K['basis'].items():bpy.data.objects['Shared_Humanoid_CC0_Rig'].pose.bones[n].matrix_basis=Matrix(m)
bpy.data.objects['B3_Shovel'].matrix_world=Matrix(K['shovel']);bpy.context.view_layer.update()
base=snapshot(0);TM0=Matrix(base['torso_matrix'])
def relative(row):
    TM=Matrix(row['torso_matrix']);row['torso_rotation_change_deg']=math.degrees(TM.to_quaternion().rotation_difference(TM0.to_quaternion()).angle)
    row['pelvis_displacement_m']=vec(Vector(row['pelvis'])-Vector(base['pelvis']))
    for s in 'lr':
        b,a=base['arms'][s],row['arms'][s];Hw=Vector(a['wrist']);H0=Vector(b['wrist']);carried=TM @ TM0.inverted() @ H0
        a['wrist_world_displacement_m']=vec(Hw-H0);a['wrist_world_displacement_length_m']=(Hw-H0).length
        a['wrist_torso_carried_displacement_m']=vec(carried-H0);a['wrist_torso_carried_displacement_length_m']=(carried-H0).length
        a['wrist_arm_residual_world_m']=vec(Hw-carried);a['wrist_arm_residual_length_m']=(Hw-carried).length
        a['wrist_torso_local_displacement_m']=vec(Vector(a['torso_local_wrist'])-Vector(b['torso_local_wrist']))
        a['elbow_torso_local_displacement_m']=vec(Vector(a['torso_local_elbow'])-Vector(b['torso_local_elbow']))
        a['elbow_flexion_delta_deg']=a['elbow_flexion_deg']-b['elbow_flexion_deg']
    return row

def sample_scene(path,events):
    bpy.ops.wm.open_mainfile(filepath=str(path));rows=[]
    scene=bpy.context.scene;fps=scene.render.fps
    for frame in range(scene.frame_start,scene.frame_end+1):
        scene.frame_set(frame);bpy.context.view_layer.update();r=relative(snapshot((frame-scene.frame_start)/fps));r['frame']=frame;rows.append(r)
    eventrows=[]
    for name,t in events:
        frame=scene.frame_start+t*fps;scene.frame_set(int(frame),subframe=frame-int(frame));bpy.context.view_layer.update()
        r=relative(snapshot(t));r['event']=name;r['frame']=frame;eventrows.append(r)
    return {'fps':fps,'native_rows':rows,'events':eventrows}
r21=sample_scene(R21,[('primed',0),('prepare',.34),('contact',.86),('insert',1.16),('pry',1.4)])
r22=sample_scene(R22,[('primed',0),('ready arms',.3),('approach',.94),('press',1.2),('empty lift',1.95),('primed end',2.7)])
out={'scope':'Read-only reopened saved animation. Torso-carried wrist is p14 wrist mapped by spine_02 transform; residual is the difference. Head marker is an explicitly identified bone-space point, not a registered facial landmark. Actual head-region surface uses evaluated triangles whose vertices have >0.8 Head weight; selection is included and is a distance diagnostic, not collision certification.',
    'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'r21_sha256':hashlib.sha256(R21.read_bytes()).hexdigest(),'r22_sha256':hashlib.sha256(R22.read_bytes()).hexdigest(),
    'baseline':base,'r21':r21,'r22':r22}
(HERE/'r22_world_relative_audit.json').write_text(json.dumps(out,indent=2))
print('HEAD_SURFACE_SELECTION',json.dumps(base['right_wrist_head_distances']['head_surface_selection']),flush=True)
for label,cycle in [('R21',r21),('R22',r22)]:
    for r in cycle['events']:
        print('EVENT',json.dumps({'cycle':label,'t':r['t'],'event':r['event'],'pelvis_displacement_m':r['pelvis_displacement_m'],'torso_rotation_change_deg':r['torso_rotation_change_deg'],
            'right':r['arms']['r'],'left_flex':r['arms']['l']['elbow_flexion_deg'],'right_wrist_head_distances':r['right_wrist_head_distances']}),flush=True)
for r in r22['native_rows']:
    if .3-1e-8<=r['t']<=1.2+1e-8 and r['frame']%6==1:
        print('R22_PROGRESSION',json.dumps({'t':r['t'],'Rflex':r['arms']['r']['elbow_flexion_deg'],'Rresidual':r['arms']['r']['wrist_arm_residual_length_m'],'Rwrist':r['arms']['r']['wrist'],'tip':r['tip']}),flush=True)
