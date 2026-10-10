from pathlib import Path
import json
H=Path(__file__).resolve().parent
p=H.parent/'dig_tgrip_amplitude_r45/build_motion.py'
s=p.read_text(encoding='utf-8').replace('R45','R46').replace('r45','r46')
s=s.replace('from contact_fit import fit','from body import Body')
s=s.replace("shield=bpy.data.objects", "body=Body(rig)\nshield=bpy.data.objects",1)
s=s.replace("scene=bpy.context.scene;", "tool.data.transform(Matrix.Rotation(math.pi,4,'Z'));tool.data.update()\nscene=bpy.context.scene;",1)
s=s.replace('slide,lever,lean,shift,forward,lr,lt,rr,rt,dx=params(t)','slide,lever,lean,shift,forward,lr,lt,rr,rt,dx,drop,pitch,dz=params(t)')
s=s.replace("D=Matrix.Rotation(math.radians(lean),4,'X');D.translation=chest.translation-D.to_3x3()@chest.translation\n assign(rig,'spine_01',D@chest)","body.apply(drop,pitch,lean)")
s=s.replace('Vector((dx,forward,0))','Vector((dx,forward,dz))')
s=s.replace("'crossbar_tilt_deg':", "'hip_drop':drop,'hip_pitch':pitch,'legs':body.metrics(),'cup_up_dot':T.to_3x3().col[1].z,'crossbar_tilt_deg':")
s=s.replace('R46_FIXED_GRIPS_ORIGINAL_CAPS_EMPTY_STROKE','R46_NATIVE_KNEES_BODY_ARMS_CORRECTED_CUP_EMPTY_STROKE')
s=s.replace('R46_Level_T_Larger_Arm_Shove_Lever_Recover','R46_Level_T_Knees_Hinge_Arm_Shove_Lever_Recover')
s=s.replace('upper-body accommodation (hips and planted legs stay unchanged).','chest accommodation, then hip drop/pitch and tool Z offset; planted feet.')
s=s.replace("H/'knots.json'", "H/'out/knots_a.json'").replace("H/'out/motion_refusal.json'", "H/'out/reproduced_fixed_refusal.json'").replace("H/'out/hoplite_tgrip_motion.blend'", "H/'out/reproduced_fixed_motion.blend'").replace("H/'out/motion_native.json'", "H/'out/reproduced_fixed_native.json'").replace("H/'cycle.json'", "H/'reproduced_fixed_cycle.json'")
(H/'build_fixed_angles_trial.py').write_text(s,encoding='utf-8')
knots=[
 [0,0,0,0,0,0,0,0,0,0,0,0,0,0],
 [.8,-.08,10,-5,0,0,10,-10,-15,20,0,-.01,-2,0],
 [1.6,.28,15,10,-.08,-.06,20,-30,-35,-5,0,.07,8,0],
 [2.4,.06,-25,6,-.08,.03,10,-20,25,15,.08,.06,5,.03],
 [3.2,-.06,-40,-5,0,.06,15,-20,35,15,.18,.05,0,.10],
 [4,-.04,-5,-4,0,-.03,-5,-15,15,-15,0,0,0,0],
 [4.8,0,0,0,0,0,0,0,0,0,0,0,0,0]
]
p=H/'out/knots_a.json'
if p.exists():assert json.loads(p.read_bytes())==knots
else:p.write_text(json.dumps(knots,indent=2)+'\n',encoding='utf-8')
