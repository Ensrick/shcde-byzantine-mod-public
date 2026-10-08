"""Bounded stronger forward elbow clearance with original LEFT bind hinge.

Wrist flexion stays within the same25/12 ellipse. No source/cap/asset changes.
Targets are the original whole wood contacts with a6cm lower-hand return.
"""
from pathlib import Path
import sys
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H))
src=(H/'out/neutral_workspace.py').read_text(encoding='utf-8')
src=src.replace("H=Path(__file__).resolve().parent.parent;", "H=Path(__file__).resolve().parent;")
src=src.replace('from arm_solver import ArmSolver,wrist_decomp','from arm_solver import ArmSolver,wrist_decomp\nfrom guard_left_bind_hinge import LeftBindHingeGuard')
src=src.replace('guard=g.NativeGuard(rig,K)','guard=LeftBindHingeGuard(rig,K)')
src=src.replace('>38','>90').replace('<32','<85')
src=src.replace("deltas=[C+rho*(v*math.cos(i*math.tau/24)+w*math.sin(i*math.tau/24)) for i in range(24)]", "deltas=[C+rho*(v*math.cos(math.radians(deg))+w*math.sin(math.radians(deg))) for deg in (167,165,169,163,171,161,173)]")
# Source-only actual rest frame is acquired before the failed scene is loaded.
point=src.index("bpy.ops.wm.open_mainfile(filepath=str(scene));")
src=src[:point]+'''\nRrest={n:(rig.matrix_world@rig.data.bones[n].matrix_local).copy() for n in ('upperarm_l','lowerarm_l','hand_l')}
Sr,Er,Pr=[Rrest[n].translation for n in Rrest]
ur,ar=(Er-Sr).normalized(),(Pr-Er).normalized()
hr=(Sr-Er).cross(Pr-Er).normalized();Fr=Matrix((ur,hr,ur.cross(hr))).transposed()
def actual_left(Mh):
 U,L,G=[W@pb[n].matrix for n in Rrest];S,E,P=[M.translation for M in (U,L,G)]
 u,a=(E-S).normalized(),(P-E).normalized();hp=(S-E).cross(P-E).normalized()
 D=Matrix((u,hp,u.cross(hp))).transposed()@Fr.inverted()
 delta=math.atan2(hp.dot((D@ar).cross(a)),(D@ar).dot(a))
 B=Matrix.Rotation(delta,3,hp)
 upper=D@Rrest['upperarm_l'].to_3x3()
 lower0=B@D@Rrest['lowerarm_l'].to_3x3()
 hand0=B@D@Rrest['hand_l'].to_3x3()
 q=(Mh.to_3x3()@hand0.inverted()).to_quaternion()
 twist=2*math.atan2(Vector((q.x,q.y,q.z)).dot(a),q.w)
 twist=(twist+math.pi)%(2*math.pi)-math.pi
 lower=Matrix.Rotation(twist*.5,3,a)@lower0
 for n,R,T in (('upperarm_l',upper,S),('lowerarm_l',lower,E)):
  M=R.to_4x4();M.translation=T;pb[n].matrix=W.inverted()@M;bpy.context.view_layer.update()
 pb['hand_l'].matrix=W.inverted()@Mh;bpy.context.view_layer.update()
''' + src[point:]
src=src.replace('audit=guard.audit(rig);row[\'guard\']=audit',"actual_left(Mh['l'])\n  audit=guard.audit(rig);row['guard']=audit")
begin=src.index("family(f0['l'],f0['r'],'both_exact_neutral_forearm')")
end=src.index('for p,digest in pins.items():',begin)
src=src[:begin]+'''
Mh['l'].translation+=tool.to_3x3().col[2]*.06
fl=(Mh['l'].to_3x3()@solver.axes['l'][0]).normalized()
radial=(Mh['l'].to_3x3()@solver.axes['l'][1]).normalized()
for deg in (15,20,24,12,18,22):
 family(Matrix.Rotation(math.radians(deg),3,radial)@fl,f0['r'],'LH_forward_swing_'+str(deg)+'_true_bind_hinge')
 if wins or time.monotonic()-t0>90:break
'''+src[end:]
src=src.replace("out=H/'out/neutral_workspace.json'","out=H/'out/true_rest_clearance.json'")
src=src.replace("saved=H/'out/neutral_workspace.blend'","saved=H/'out/left_elbow_corrected.blend'")
exec(compile(src,str(Path(__file__)),'exec'))
