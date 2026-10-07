"""Observe original approved left-hand assembly vs rejected equipped rest."""
import bpy,json,hashlib,gc,sys,math
from pathlib import Path
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent;AR=HERE.parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
records={}
for label,rel in [('approved_r85','shield_wrist_r85/manifest.json'),('approved_walk_r101','javelin_walk_r101/manifest.json'),('rejected_r103','javelin_idle_r103/manifest.json')]:
    m=json.loads((AR/rel).read_text());assert hashlib.sha256(Path(m['scene']).read_bytes()).hexdigest()==m['sha256']
    bpy.ops.wm.read_factory_settings(use_empty=True);gc.collect();bpy.ops.wm.open_mainfile(filepath=m['scene']);rig=bpy.data.objects[m['rig']];scene=bpy.context.scene;ac.play(rig,bpy.data.actions[m['action']]);scene.frame_set(1);bpy.context.view_layer.update();ps=rig.pose.bones
    palm=sum([ps[f'{n}_0{i}_l'].head.copy() for n in ('index','middle','ring','pinky') for i in (1,2,3)]+[ps[f'{n}_03_l'].tail.copy() for n in ('index','middle','ring','pinky')],Vector())/16
    world=rig.matrix_world;hand=world@ps['hand_l'].matrix;palm_world=world@palm;elbow=ps['lowerarm_l'].head;wrist=ps['hand_l'].head;knuckle=ps['middle_01_l'].head
    row={'scene':m['scene'],'sha256':m['sha256'],'rig':rig.name,'action':rig.animation_data.action.name,'hand_local_palm':list(ps['hand_l'].matrix.inverted()@palm),'world_palm':list(palm_world),'wrist_knuckle_forearm_angle_deg':math.degrees((knuckle-wrist).angle(wrist-elbow)),'bones':{n:{'q':list(ps[n].rotation_quaternion),'basis':[list(r) for r in ps[n].matrix_basis],'matrix':[list(r) for r in ps[n].matrix]} for n in ('upperarm_l','lowerarm_l','hand_l')},'props':{},'fingers':{p.name:list(p.rotation_quaternion) for p in ps if p.name.startswith(('index','middle','ring','pinky','thumb')) and p.name.endswith('_l')}}
    for name in ('Vanguard_Kite_Shield','Vanguard_Javelin_Left_B','Vanguard_Javelin_Left_C'):
        o=bpy.data.objects[name];axis=o.matrix_world.to_3x3().col[2].normalized();p=palm_world-o.matrix_world.translation
        row['props'][name]={'world':[list(r) for r in o.matrix_world],'hand_relative':[list(r) for r in hand.inverted()@o.matrix_world],'forearm_relative':[list(r) for r in (world@ps['lowerarm_l'].matrix).inverted()@o.matrix_world],'shaft_distance_m':None if name=='Vanguard_Kite_Shield' else (p-axis*p.dot(axis)).length,'parent':o.parent.name if o.parent else None,'parent_bone':o.parent_bone,'rotation_mode':o.rotation_mode,'action':o.animation_data.action.name if o.animation_data and o.animation_data.action else None}
    records[label]=row;print('## R104 measured',label,row['wrist_knuckle_forearm_angle_deg'],{n:v['shaft_distance_m'] for n,v in row['props'].items()},flush=True)
(HERE/'probe.json').write_text(json.dumps(records,indent=2)+'\n')
