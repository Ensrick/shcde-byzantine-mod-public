"""Measure actual grip-section centre lines, not shifted prop object origins."""
import bpy,json,sys,gc,hashlib
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;AR=HERE.parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
rows={}
def shaft_local(o):
    ids={i for p in o.data.polygons if p.material_index==2 for i in p.vertices}
    assert len(ids)>8
    vv=[o.data.vertices[i].co.copy() for i in ids]
    assert o.data.materials[2].name=='Vanguard_Shield_Leather'
    # Leather grip section shares the shaft axis; origin is offset inside the mesh.
    center=sum(vv,Vector())/len(vv)
    return Vector((center.x,center.y,0)),len(ids),min(v.z for v in vv),max(v.z for v in vv)
for label,rel in [('r85','shield_wrist_r85/manifest.json'),('r101','javelin_walk_r101/manifest.json'),('r102','javelin_sprint_r102/manifest.json'),('r104','javelin_grip_r104/manifest.json')]:
    m=json.loads((AR/rel).read_text());assert hashlib.sha256(Path(m['scene']).read_bytes()).hexdigest()==m['sha256']
    bpy.ops.wm.read_factory_settings(use_empty=True);gc.collect();bpy.ops.wm.open_mainfile(filepath=m['scene'])
    rig=bpy.data.objects[m['rig']];ac.play(rig,bpy.data.actions[m['action']]);bpy.context.scene.frame_set(1);bpy.context.view_layer.update();ps=rig.pose.bones
    hand=rig.matrix_world@ps['hand_l'].matrix;inv=hand.inverted()
    palm=sum([ps[f'{n}_0{i}_l'].head.copy() for n in ('index','middle','ring','pinky') for i in (1,2,3)]+[ps[f'{n}_03_l'].tail.copy() for n in ('index','middle','ring','pinky')],Vector())/16
    palm=inv@(rig.matrix_world@palm)
    row={'sha256':m['sha256'],'frame':1,'palm_proxy_hand_local':list(palm),'bones':{},'shafts':{}}
    for n in ('hand','thumb_01','thumb_02','thumb_03','index_01','index_02','index_03','middle_01','middle_02','middle_03','ring_01','ring_02','ring_03','pinky_01','pinky_02','pinky_03'):
        p=ps[n+'_l'];row['bones'][n]={'head':list(inv@(rig.matrix_world@p.head)),'tail':list(inv@(rig.matrix_world@p.tail))}
    for n in ('Vanguard_Javelin_Left_B','Vanguard_Javelin_Left_C'):
        o=bpy.data.objects[n];local,count,lo,hi=shaft_local(o);mat=inv@o.matrix_world;point=mat@local;axis=mat.to_3x3().col[2].normalized();closest=point+axis*(palm-point).dot(axis)
        origin=mat.translation;orig_near=origin+axis*(palm-origin).dot(axis)
        row['shafts'][n]={'grip_section_vertex_count':count,'grip_section_material':o.data.materials[2].name,'mesh_axis_point':list(local),'grip_section_z_range':[lo,hi],'axis_in_hand':list(axis),'shaft_point_in_hand':list(point),'closest_to_palm_proxy':list(closest),'actual_axis_distance_to_palm_proxy_m':(closest-palm).length,'object_origin_distance_to_palm_proxy_m':(orig_near-palm).length,'hand_relative':[list(r) for r in mat]}
    rows[label]=row;print('## R105 actual shaft audit',label,{n:round(v['actual_axis_distance_to_palm_proxy_m'],5) for n,v in row['shafts'].items()},flush=True)
(HERE/'audit.json').write_text(json.dumps({'rows':rows,'coverage':'Original cylindrical leather grip-section vertex centre lines in posed hand frame at frame 1. Finger-bone average is only a palm proxy; visual grasp still required.'},indent=2)+'\n')
