"""Read the exact rejected carry and standing garment attachment regions."""
import argparse
import json
import sys
from pathlib import Path
import bpy
from mathutils import Vector, Quaternion

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import fit,frame,dump,sha

p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
rig=bpy.data.objects['Templar']
blade=bpy.data.objects['Foot R6 | Blade_low']
xs=[v.co.x for v in blade.data.vertices]
tip=[v.co for v in blade.data.vertices if v.co.x<min(xs)+.02]
root=[v.co for v in blade.data.vertices if v.co.x>max(xs)-.02]
root=sum(root,Vector())/len(root)
tip=sum(tip,Vector())/len(tip)
rows=[]
for f in (121,128.5,136,143.5,151,181,241):
    frame(f)
    hand=fit.world(rig,rig.pose.bones['mixamorig:RightHand']).translation
    direction=(blade.matrix_world@tip-blade.matrix_world@root).normalized()
    rows.append(dict(frame=f,hand=list(hand),root=list(blade.matrix_world@root),tip=list(blade.matrix_world@tip),direction=list(direction)))
frame(121)
upper=rig.pose.bones['mixamorig:RightArm']
original=upper.rotation_quaternion.copy()
q=fit.world(rig,upper).to_quaternion()
trials=[]
for yaw in (-60,-40,-20,20,40,60):
    upper.rotation_quaternion=original
    fit.update()
    fit.set_rotation(rig,upper,Quaternion(Vector((0,0,1)),__import__('math').radians(yaw))@q)
    trials.append(dict(yaw=yaw,direction=list((blade.matrix_world@tip-blade.matrix_world@root).normalized()),hand=list(fit.world(rig,rig.pose.bones['mixamorig:RightHand']).translation)))
upper.rotation_quaternion=original
fit.update()
regions=[]
for name in ('R9 | posed static mantle','R6 | fitted static cloak'):
    obj=bpy.data.objects[name]
    points=[obj.matrix_world@v.co for v in obj.data.vertices]
    top=max(v.z for v in points)
    bands=[]
    for z in (.15,.25,.35,.45,.6):
        selected=[v for v in points if v.z>top-z]
        bands.append(dict(depth=z,count=len(selected),bounds=[[min(v[i] for v in selected),max(v[i] for v in selected)] for i in range(3)]))
    regions.append(dict(name=name,top=top,bands=bands,front_points=[dict(id=i,p=list(v)) for i,v in enumerate(points) if v.y<.12 and v.z>top-.4 and abs(v.x)<.35]))
dump(a.out,dict(source=str(a.source),source_sha256=sha(a.source),rows=rows,trials=trials,regions=regions))
print(json.dumps(dict(rows=rows,trials=trials,regions=[dict(name=r['name'],top=r['top'],bands=r['bands'],front_points=r['front_points'][:12],front_count=len(r['front_points'])) for r in regions]),indent=2),flush=True)
