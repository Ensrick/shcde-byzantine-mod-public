"""Native cloth with pose-invariant collar and paired front fastening patches."""
import sys
from pathlib import Path
import bpy
from mathutils import Vector

standing_seeds={}

def secure_front(obj,cloth,role):
    if role!='mantle':
        return
    points=[Vector(p) for p in standing_seeds[obj.name]]
    top=max(p.z for p in points)
    collar=[i for i,p in enumerate(points) if abs(p.x)<.48 and p.z>top-.20]
    front=[i for i,p in enumerate(points) if abs(p.x)<.38 and p.y<.14 and p.z>top-.50]
    sides={s:[i for i in front if points[i].x*sign>0] for s,sign in (('right',-1),('left',1))}
    assert all(len(ids)>3 for ids in sides.values()),sides
    pins=sorted(set(collar+front))
    assert 4<len(pins)<len(points)*.15
    group=obj.vertex_groups.new(name='R21 | sewn collar and both front ends')
    pinset=set(pins)
    from build_idle import smooth
    weights=[]
    for i,p in enumerate(points):
        distance=min((p-points[j]).length for j in pins)
        weight=1. if i in pinset else .55*(1-smooth(distance/.35))
        if weight>1e-6:
            group.add([i],weight,'REPLACE')
        weights.append(weight)
    cloth.settings.vertex_group_mass=group.name
    obj['r21_front_anchors']=__import__('json').dumps(sides)
    obj['r21_collar_anchors']=__import__('json').dumps(collar)
    obj['r21_free_vertices']=sum(w<1e-6 for w in weights)
    print('R21 SECURED FRONT',sides,'collar',len(collar),'free',obj['r21_free_vertices'],flush=True)
    return weights,max((obj.matrix_world@v.co).z for v in obj.data.vertices)

source=Path(__file__).resolve().parent.parent/'foot_run_alert_r20/cloth.py'
code=source.read_text().replace('R20','R21').replace('r20_','r21_')
before='    global seed_delta'
assert code.count(before)==1
code=code.replace(before,before+"\n    standing_seeds[obj.name]=[list(obj.matrix_world@v.co) for v in obj.data.vertices]")
before="saved={b.name:b.matrix_basis.copy() for b in rig.pose.bones}"
assert code.count(before)==1
code=code.replace(before,"saved={b.name:(tuple(b.rotation_quaternion),tuple(b.location),tuple(b.scale)) for b in rig.pose.bones}")
before="            rig.pose.bones[name].matrix_basis=value"
assert code.count(before)==1
code=code.replace(before,"            bone=rig.pose.bones[name]\n            bone.rotation_quaternion,bone.location,bone.scale=value")
before='        fit_helmet_seed(obj)'
assert code.count(before)==1
code=code.replace(before,before+'\n        result=secure_front(obj,cloth,role) or result')
before="code=source.read_text().replace('R19','R21').replace('r19_','r21_')"
assert code.count(before)==1
code=code.replace(before,before+"\ncode=code.replace(\"seed_fit_max=obj['r21_seed_fit_max'],\",\"attachment=dict(front=__import__('json').loads(obj.get('r21_front_anchors','{}')),collar=__import__('json').loads(obj.get('r21_collar_anchors','[]'))), seed_fit_max=obj['r21_seed_fit_max'],\")")
before=',native_failure=native_failure)'
assert code.count(before)==2
code=code.replace(before,',native_failure=native_failure,secure_front=secure_front)')
exec(compile(code,str(source),'exec'),dict(__file__=str(source),__name__='r21_native_cloth',
    standing_seeds=standing_seeds,secure_front=secure_front))
