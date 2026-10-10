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
(-.12,10,-10,0,0),(-.16,5,-10,0,0),(-.12,15,-12,0,.03),
(.16,10,8,-.08,0),(.20,10,10,-.08,0),(.18,5,10,-.08,0),(.16,15,10,-.08,.04),
(.04,-25,4,-.08,-.06),(.00,-30,0,-.08,-.08),(-.04,-30,-8,-.04,-.10),
(-.06,-40,-12,-.04,-.10),(-.10,-35,-10,-.03,-.12),(-.12,-25,-10,-.03,-.10),
(-.04,-35,-10,-.06,-.06),(.00,-40,-10,-.08,-.08),(-.04,-45,-15,-.06,-.08)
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
(H/'out/amplitude_workspace.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8')
