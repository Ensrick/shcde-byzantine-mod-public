"""Read native collider settings and actual shoulder contact locations."""
import sys
from pathlib import Path
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent.parent/'combat_ready_slash_r17'))
from common_r17 import fit, frame, dump

source = Path(sys.argv[sys.argv.index('--source')+1])
out = Path(sys.argv[sys.argv.index('--out')+1])
bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
rig = bpy.data.objects['Templar']
mantle = bpy.data.objects['R21 | frozen native mantle']
names = ['Foot R1 | body', 'Helmet', 'R9 board | templar_heater', 'R21 | native mantle', mantle.name]
props = []
for name in names:
    obj = bpy.data.objects[name]
    obj.hide_viewport = False
    obj.hide_set(False)
    props.append(dict(name=name, determinant=obj.matrix_world.determinant(),
        collision={k:getattr(obj.collision,k) for k in ('thickness_outer','thickness_inner','cloth_friction','use_culling','use_normal','damping')},
        constraints=[dict(name=c.name,type=c.type,target=c.target.name if hasattr(c,'target') and c.target else None,subtarget=getattr(c,'subtarget',None)) for c in obj.constraints],
        modifiers=[dict(name=m.name,type=m.type,thickness=getattr(m,'thickness',None),offset=getattr(m,'offset',None),viewport=m.show_viewport) for m in obj.modifiers]))
rows=[]
for f in (121,181,211,241):
    frame(f)
    body = bpy.data.objects['Foot R1 | body']
    points,faces=fit.evaluated(body)
    shell=fit.evaluated(mantle)
    pairs=fit.crossings(*shell,points,faces)
    mids=[sum((points[i] for i in faces[b]),Vector())/3 for _,b in pairs]
    rows.append(dict(frame=f,bones={n:list(fit.world(rig,rig.pose.bones['mixamorig:'+n]).translation) for n in ('Head','Neck','Spine2','RightShoulder','RightArm','RightForeArm','RightHand','LeftShoulder','LeftArm')},
        contact_centres=[list(p) for p in mids]))
dump(out,dict(properties=props,rows=rows,proxies=[dict(name=o.name,vertices=len(o.data.vertices),groups=[g.name for g in o.vertex_groups]) for o in bpy.data.objects if o.type=='MESH' and 'closed skin' in o.name]))
print(props,flush=True)
