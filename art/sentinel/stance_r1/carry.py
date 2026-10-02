import math,sys
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;ART=HERE.parents[1]
sys.path[:0]=[str(ART/'hoplite/actions'),str(ART/'border_rider'),str(ART/'sentinel/gear')]
import b1_common as b1,b2_common as b2,br_common as br,sentinel_gear as sg
ARMS=[f'{n}_{s}' for s in 'lr' for n in ['upperarm','lowerarm','hand']]
old_socket=b2.palm_socket
b2.palm_socket=lambda side:sg.fist_socket() if side=='l' else old_socket(side)
def correct(ctx,swing=0,previous=None,right_params=(.32,.24,.8)):
    rig=ctx.rig;before=b1.capture(rig)
    p=br.Pose(rig).fk({pb.name:pb.matrix_basis.copy() for pb in rig.pose.bones})
    assert max((p.head(n)-rig.pose.bones[n].head).length for n in p.order)<1e-5
    tf=b2.torso_frame(ctx);lat=tf['lat'];front=-tf['dep'];up=tf['axis'];pelvis=tf['base']
    # Torso-relative outward and forward verified using shoulder positions and face.
    assert lat.x>.8 and front.y<-.8,(lat,front)
    signs=br.hinge_signs(br.Pose(rig).fk({}))
    outward,forward,pole_forward=right_params
    direction=lat*(-outward)+front*(forward+swing)-up*.405
    reach=(p.length['upperarm_r']+p.length['lowerarm_r'])*.97
    target=p.head('upperarm_r')+direction.normalized()*reach
    short,bend=br.hinge_limb(p,'upperarm_r','lowerarm_r',target,lat*(-1)+front*pole_forward-up*.1,signs['upperarm_r'])
    rest=b2.arm_rest(rig,'r');rot=p.m['lowerarm_r'].to_3x3()@rest['lo_to_hand'].to_matrix()
    p.set('hand_r',Matrix.Translation(p.head('hand_r'))@rot.to_4x4())
    for n,m in p.basis(ARMS[3:]).items():rig.pose.bones[n].matrix_basis=m
    bpy.context.view_layer.update()
    current=b1.capture(rig)
    grip=pelvis+lat*.32+front*.12+up*.20
    frame=Matrix.Translation(rig.matrix_world@grip)
    frame=frame@(rig.matrix_world.to_3x3()@Matrix((lat,-front,up)).transposed()).to_4x4()
    rolls=np.arange(-135,-115.1,5) if previous is None else np.arange(previous['roll_deg']-5,previous['roll_deg']+5.1,2.5)
    swivels=np.arange(-42,-21.9,5) if previous is None else np.arange(previous['swivel_deg']-5,previous['swivel_deg']+5.1,2.5)
    pose,rep=b2.place_hand_on_shaft(ctx,current,'l',frame,rig.matrix_world.to_3x3()@(lat+front*.1-up*.15),rolls=rolls,swivels=swivels,pole_weight=.7,limit=10)
    assert short<.001
    assert rep['grip_miss_mm']<1 and rep['wrist_bend_deg']<10,rep
    return pose,{'left_grip':rep,'right_bend':bend,'right_short_m':short,'elbows':{s:list(rig.pose.bones['lowerarm_'+s].head) for s in 'lr'},'hands':{s:list(rig.pose.bones['hand_'+s].head) for s in 'lr'}}
