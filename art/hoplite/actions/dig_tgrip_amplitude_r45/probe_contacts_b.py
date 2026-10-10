import sys,json,math
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import *
from contact_fit import fit
solver,rig,fingers=init();W=rig.matrix_world.copy();pb=rig.pose.bones
level=json.loads((H/'out/level_start.json').read_bytes());base={n:Matrix(M) for n,M in level['basis'].items()}
for n,M in base.items():pb[n].matrix_basis=M
bpy.context.view_layer.update();T0=Matrix(level['tool']);G={s:Matrix(level['G'][s]) for s in 'lr'};guides={s:Vector(level['elbows'][s]) for s in 'lr'};chest=W@pb['spine_01'].matrix
cross=T0.to_3x3().col[0].normalized();pivot=(T0@G['l']).translation
obs=json.loads((A/'dig_dgrip_reset_r43/closed_hand_observations.json').read_bytes());cavity={s:Vector([sum(obs[s]['finger_joints'][f+'_0'+str(j)+'_'+s][p][i] for f in ('index','middle','ring','pinky') for j,p in ((1,'head'),(2,'head'),(3,'head'),(3,'tail')))/16 for i in range(3)]) for s in 'lr'}
rows=[]
targets=[
(-.12,10,-5,0,.06),(-.16,10,-5,0,.08),(-.12,5,0,0,.06),(-.10,15,-5,0,.04),
(-.12,0,0,0,.08),(-.14,5,-5,0,.10),(-.08,15,-5,0,.06),
(.18,15,10,-.08,.06),(.20,15,10,-.08,.08),(.20,20,10,-.08,.08),
(.00,-25,-5,-.04,.06),(.00,-35,-5,-.04,.12),(.00,-45,-5,-.04,.18),
(-.04,-25,-5,-.03,.06),(-.04,-35,-5,-.03,.12),(-.04,-45,-5,-.03,.18),
(-.08,-25,-5,0,.06),(-.08,-35,-5,0,.12),(-.08,-45,-5,0,.18),
(-.10,-35,-10,0,.16),(-.10,-45,-10,0,.20),(-.14,-25,-5,0,.08),
(.00,-35,0,-.04,.16),(.00,-45,0,-.04,.22)
]
for slide,lever,lean,shift,forward in targets:
 for n,M in base.items():pb[n].matrix_basis=M
 bpy.context.view_layer.update();D=Matrix.Rotation(math.radians(lean),4,'X');D.translation=chest.translation-D.to_3x3()@chest.translation;assign(rig,'spine_01',D@chest);solver.reset_motion()
 R=Matrix.Rotation(math.radians(lever),4,cross);R.translation=pivot-R.to_3x3()@pivot;T=R@T0;T.translation+=T0.to_3x3().col[2]*slide+Vector((0,forward,0))
 row={'slide':slide,'lever':lever,'lean':lean,'shift':shift,'forward':forward,'blade_bottom':min((T@v.co).z for v in bpy.data.objects['B3_Shovel'].data.vertices),'ok':True,'arms':{}}
 for s in 'lr':
  try:
   Gs=G[s].copy()
   if s=='l':Gs.translation.z+=shift
   M,E,r=fit(solver,s,T,Gs,cavity[s],guides[s]);row['arms'][s]={'M':mat(M),'E':list(E),'roll':r['contact_roll_deg'],'tilt':r['contact_tilt_deg'],'flex':math.degrees((E-solver._shoulder(s)).angle(M.translation-E))}
  except Exception as e:row['ok']=False;row['arms'][s]=str(e)[:1000]
 rows.append(row);print('CONTACT_WORKSPACE',json.dumps(row),flush=True)
(H/'out/amplitude_workspace_b.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8')
