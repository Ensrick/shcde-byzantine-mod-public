"""Measure actual paired-action endpoints, including the current moved grip."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent;ART=UNIT.parent
sys.path[:0]=[str(ART/'tools'),str(ART/'hoplite/actions'),str(UNIT/'carry_candidate'),str(UNIT/'aim_candidate')]
import anim_cookbook as ac,b1_common as b1,b2_common as arm,closer_carry_common as cc
cc.GRIPS['l']-=Vector((0,0,.27))
scene=bpy.context.scene;rig=bpy.data.objects[b1.RIG];prop=bpy.data.objects['Sol_Hand_Siphon'];ctx=b1.Ctx()
mount=Matrix(json.loads((UNIT/'carry_candidate/r10/receipt.json').read_text())['prop_after_world'])
specs={'rest':('FS_Relaxed_Idle_Downward_R2',True,1,81),'alert':('FS_Alert_Idle_R1',True,1,81),'walk':('FS_Approved_Carry_Walk_R18',False,1,33),'run':('FS_Reserve_Run_R6',True,1,33),'vertical':('FS_Melee_Vertical_Bash_R1',True,1,57),'diagonal':('FS_Melee_Bash_R1',True,1,49),'cheer':('FS_Victory_Cheer_R1',True,1,81),'inspection':('FS_Weapon_Inspection_Idle_R1',True,1,121)}
rows={}
for label,(name,paired,first,last) in specs.items():
 ac.play(rig,bpy.data.actions[name]);prop.animation_data_clear()
 if paired:ac.play(prop,bpy.data.actions[name+'_Prop'])
 else:
  scene.frame_set(1);prop.matrix_world=mount
 phases=[]
 for f in sorted(set([first,last,(first+last)//2])):
  scene.frame_set(f);bpy.context.view_layer.update()
  phase={'frame':f,'pose':{n:[list(q),list(l)] for n,(q,l) in b1.capture(rig).items()},'prop_world':list(map(list,prop.matrix_world)),'prop_basis':list(map(list,prop.matrix_basis)),'grips':cc.measurements(rig,prop),'feet':{},'palms':{},'poles':{},'arm_matrices':{},'soles':{s:b1.sole_min(ctx,s) for s in 'lr'}}
  for s in 'lr':
   pb=rig.pose.bones;fo=pb['foot_'+s];phase['feet'][s]={'head':list(rig.matrix_world@fo.head),'rotation':list(fo.matrix.to_quaternion())}
   phase['palms'][s]=list(map(list,rig.matrix_world@pb['hand_'+s].matrix@arm.palm_socket(s)))
   sh,el,wr=(pb[n+'_'+s].head for n in ('upperarm','lowerarm','hand'));line=(wr-sh).normalized();pole=el-sh-line*(el-sh).dot(line);assert pole.length>.001
   phase['poles'][s]=list((rig.matrix_world.to_3x3()@pole.normalized()).normalized())
   phase['arm_matrices'][s]={n:list(map(list,pb[n+'_'+s].matrix.to_3x3().normalized())) for n in ('upperarm','lowerarm')}
  phases.append(phase)
 rows[label]={'body':name,'prop':name+'_Prop' if paired else None,'range':[first,last],'phases':phases}
 print('ENDPOINT',label,json.dumps({'grips':[(p['frame'],p['grips']) for p in phases],'feet_start':phases[0]['feet'],'feet_end':phases[-1]['feet']}),flush=True)
(HERE/'endpoints.json').write_text(json.dumps(rows,indent=2))
