"""Bounded physical reach test, not motion approval or new guard calibration."""
import sys,json,math
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import *
solver,rig,fingers=init();W=rig.matrix_world.copy();pb=rig.pose.bones
level=json.loads((H/'out/level_start.json').read_bytes());base={n:Matrix(M) for n,M in level['basis'].items()}
for n,M in base.items():pb[n].matrix_basis=M
bpy.context.view_layer.update();T0=Matrix(level['tool']);G={s:Matrix(level['G'][s]) for s in 'lr'};guides={s:Vector(level['elbows'][s]) for s in 'lr'};chest=W@pb['spine_01'].matrix
cross=T0.to_3x3().col[0].normalized();rows=[]
for lean in (0,3,6,9):
 for slide in (-.16,-.12,-.08,-.04,0,.04,.08,.12,.16):
  for lever in (-25,-15,-8,0,8,15,25):
   for n,M in base.items():pb[n].matrix_basis=M
   bpy.context.view_layer.update();D=Matrix.Rotation(math.radians(lean),4,'X');D.translation=chest.translation-D.to_3x3()@chest.translation
   assign(rig,'spine_01',D@chest);solver.reset_motion()
   # Slide is along the shaft toward the blade, lever about lower hand.
   pivot=(T0@G['l']).translation
   R=Matrix.Rotation(math.radians(lever),4,cross);R.translation=pivot-R.to_3x3()@pivot
   T=R@T0;T.translation+=T0.to_3x3().col[2]*slide
   results={};ok=True
   for s in 'lr':
    M=T@G[s]
    try:
     variants=orbit(solver,s,M,guides[s],range(-90,91,3));valid=[r for r in variants if not r[0]]
     if not valid:ok=False;results[s]='physical_refused';continue
     _,E,metrics,theta=min(valid,key=lambda r:(r[1]-guides[s]).length)
     results[s]={'E':list(E),'W':list(M.translation),'orbit':theta,'wrist':metrics,'flex_deg':math.degrees((E-solver._shoulder(s)).angle(M.translation-E))}
    except Exception as e:ok=False;results[s]=str(e)[:200]
   rows.append({'lean':lean,'slide':slide,'lever':lever,'ok':ok,'arms':results,'blade_bottom':min((T@v.co).z for v in bpy.data.objects['B3_Shovel'].data.vertices)})
(H/'out/workspace.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8')
print('WORKSPACE',json.dumps([{k:r[k] for k in ('lean','slide','lever','blade_bottom')} for r in rows if r['ok']]),flush=True)
