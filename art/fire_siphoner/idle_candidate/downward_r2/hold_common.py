"""Calibrate a relaxed hold from the approved R10 carry, never the firing stance."""
import bpy,sys,json,math,inspect,textwrap
import numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent.parent;ART=UNIT.parent
sys.path[:0]=[str(UNIT/'aim_candidate'),str(UNIT/'carry_candidate'),str(ART/'tools'),str(ART/'hoplite/actions')]
import aim_common_hip_r23 as c,elbow_coverage_r24 as ec
from types import SimpleNamespace
solve_source=textwrap.dedent(inspect.getsource(c.Aim.solve))
solve_source=solve_source.replace("-.14)","-.10)")
solve_source=solve_source.replace("c,.12,20,", "c,.12,8,")
solve_source=solve_source.replace("c['wrist_deg']>20", "c['wrist_deg']>8")
solve_source=solve_source.replace("np.arange(-180,180.1,2.)", "np.arange(-60,60.1,.5)")
solve_source=solve_source.replace("rolls=np.tile(rawrolls,5);tilts=np.repeat([-16.,-8.,0.,8.,16.],len(rawrolls))", "rawrolls=np.array(self.hand_rolls[s]);rolls=np.tile(rawrolls,len(self.hand_cants[s]));tilts=np.repeat(self.hand_cants[s],len(rawrolls))")
ns=dict(c.__dict__);exec(solve_source,ns);c.Aim.solve=ns['solve']
o=c.Aim.__new__(c.Aim);o.rig=bpy.data.objects[c.b1.RIG];o.prop=bpy.data.objects['Sol_Hand_Siphon'];o.scene=bpy.context.scene
c.ac.play(o.rig,bpy.data.actions['FS_Closer_Chest_Carry_R10']);o.prop.animation_data_clear();o.scene.frame_set(1)
r10=json.loads((UNIT/'carry_candidate/r10/receipt.json').read_text(encoding='utf-8'))
o.prop.matrix_world=Matrix(r10['prop_after_world']);bpy.context.view_layer.update()
c.cc.GRIPS['l']-=Vector((0,0,.27))
o.world=o.prop.matrix_world.copy();o.mount=o.prop.matrix_basis.copy();o.ctx=c.b1.Ctx();o.base=c.b1.capture(o.rig);o.ctx.detach()
o.axis=o.world.to_3x3().col[2].normalized();o.pitch0=math.degrees(math.asin(o.axis.z));o.side=o.axis.cross(Vector((0,0,1))).normalized();o.pivot=o.world@c.cc.GRIPS['r']
o.palms={s:(o.rig.matrix_world@o.rig.pose.bones['hand_'+s].matrix@c.arm.palm_socket(s)).to_3x3().normalized() for s in 'lr'};o.poles={};o.references={};o.rest={}
for s in 'lr':
 pb=o.rig.pose.bones;sh=pb['upperarm_'+s].head;el=pb['lowerarm_'+s].head;wr=pb['hand_'+s].head;line=(wr-sh).normalized();v=el-sh-line*(el-sh).dot(line);assert v.length>.001
 o.poles[s]=(o.rig.matrix_world.to_3x3()@v).normalized();o.references[s]={n:np.array(pb[n+'_'+s].matrix.to_3x3().normalized()) for n in ('upperarm','lowerarm')}
 data=c.arm.arm_rest(o.rig,s);axis=(pb['hand_'+s].matrix.inverted()@((pb['index_01_'+s].head+pb['pinky_01_'+s].head)*.5)).normalized();C=data['lo_to_hand'].to_matrix();C=(C@axis).rotation_difference(Vector((0,1,0))).to_matrix()@C;data['C']=np.array(C);data['lo_to_hand']=C.to_quaternion();o.rest[s]=data
original=c.cc.contacts;c.cc.contacts=lambda prop:ec.contacts(SimpleNamespace(contacts=original),prop)
c.b1.apply_pose(o.ctx,o.base);chest0=(o.rig.matrix_world@o.rig.pose.bones['spine_03'].matrix).copy()
world0=o.world.copy();palms0={s:m.copy() for s,m in o.palms.items()};poles0={s:v.copy() for s,v in o.poles.items()};refs0={s:{n:m.copy() for n,m in d.items()} for s,d in o.references.items()}
def follow_body(body):
 c.b1.apply_pose(o.ctx,body);chest=o.rig.matrix_world@o.rig.pose.bones['spine_03'].matrix;delta=chest@chest0.inverted();rot=delta.to_3x3().normalized()
 o.world=delta@world0;o.axis=o.world.to_3x3().col[2].normalized();o.pitch0=math.degrees(math.asin(o.axis.z));o.side=o.axis.cross(Vector((0,0,1))).normalized();o.pivot=o.world@c.cc.GRIPS['r']
 o.palms={s:rot@m for s,m in palms0.items()};o.poles={s:rot@v for s,v in poles0.items()};rr=np.array(o.rig.matrix_world.inverted().to_3x3()@rot@o.rig.matrix_world.to_3x3());o.references={s:{n:rr@m for n,m in d.items()} for s,d in refs0.items()}
o.hand_rolls={'l':list(np.arange(-72.,72.1,4.)),'r':[0.]};o.hand_cants={'l':[-24.,-16.,-8.,0.,8.,16.,24.],'r':[0.]}
