import sys,json,math
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import *
from contact_fit import fit
from body import Body
solver,rig,fingers=init();W=rig.matrix_world.copy();pb=rig.pose.bones
level=json.loads((H/'out/level_start.json').read_bytes());base={n:Matrix(M) for n,M in level['basis'].items()}
for n,M in base.items():pb[n].matrix_basis=M
bpy.context.view_layer.update();T0=Matrix(level['tool']);G={s:Matrix(level['G'][s]) for s in 'lr'};guides={s:Vector(level['elbows'][s]) for s in 'lr'};chest=W@pb['spine_01'].matrix
cross=T0.to_3x3().col[0].normalized();pivot=(T0@G['l']).translation
obs=json.loads((A/'dig_dgrip_reset_r43/closed_hand_observations.json').read_bytes());cavity={s:Vector([sum(obs[s]['finger_joints'][f+'_0'+str(j)+'_'+s][p][i] for f in ('index','middle','ring','pinky') for j,p in ((1,'head'),(2,'head'),(3,'head'),(3,'tail')))/16 for i in range(3)]) for s in 'lr'}
body=Body(rig)
rows=[]
# slide,lever,chestlean,LH shift,forward,dx,hipdrop,hippitch,dz
targets=[
(-.08,10,-5,0,0,0,-.01,-2,0),(-.10,5,-5,0,0,0,-.01,-2,0),(-.10,10,-5,0,.02,0,0,0,0),
(.24,15,10,-.08,.06,0,.05,8,0),(.28,15,10,-.08,.08,0,.07,10,0),(.24,10,12,-.08,.06,0,.06,10,0),
(.28,10,12,-.08,.10,0,.08,10,0),(.24,15,12,-.08,.08,-.02,.06,10,0),(.26,15,8,-.08,.06,0,.06,8,0),
(.10,-15,10,-.08,0,.03,.06,5,0),(.06,-20,8,-.08,0,.05,.06,5,0),(.06,-25,6,-.08,.03,.08,.06,5,.03),
(-.08,-30,-5,0,.03,.10,.04,0,.05),(-.08,-35,-5,0,.05,.15,.04,0,.08),(-.06,-40,-5,0,.06,.18,.05,0,.10),
(-.10,-35,-5,0,.02,.12,.04,0,.10),(-.08,-35,0,0,.04,.15,.04,0,.08),(-.06,-40,0,0,.03,.18,.05,0,.10),
(-.08,-30,-5,0,.03,.12,.03,0,.10),(-.04,-35,-5,0,.02,.12,.03,0,.12),
]
for slide,lever,lean,shift,forward,dx,drop,pitch,dz in targets:
 for n,M in base.items():pb[n].matrix_basis=M
 bpy.context.view_layer.update();body.apply(drop,pitch,lean);solver.reset_motion()
 R=Matrix.Rotation(math.radians(lever),4,cross);R.translation=pivot-R.to_3x3()@pivot;T=R@T0;T.translation+=T0.to_3x3().col[2]*slide+Vector((dx,forward,dz))
 row={'slide':slide,'lever':lever,'lean':lean,'shift':shift,'forward':forward,'dx':dx,'drop':drop,'pitch':pitch,'dz':dz,'legs':body.metrics(),'blade_bottom':min((T@v.co).z for v in bpy.data.objects['B3_Shovel'].data.vertices),'ok':True,'arms':{}}
 for s in 'lr':
  try:
   Gs=G[s].copy()
   if s=='l':Gs.translation.z+=shift
   M,E,r=fit(solver,s,T,Gs,cavity[s],guides[s]);row['arms'][s]={'M':mat(M),'E':list(E),'roll':r['contact_roll_deg'],'tilt':r['contact_tilt_deg'],'flex':math.degrees((E-solver._shoulder(s)).angle(M.translation-E))}
  except Exception as e:row['ok']=False;row['arms'][s]=str(e)[:1000]
 rows.append(row);print('CONTACT_WORKSPACE',json.dumps(row),flush=True)
(H/'out/body_workspace.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8')
