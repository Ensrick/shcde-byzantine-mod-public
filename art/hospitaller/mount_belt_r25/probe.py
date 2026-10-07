"""Identify actual body regions crossed by a trial's sheathed sword."""
import argparse
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'mounted_posture_r14'))
import fit

p=argparse.ArgumentParser()
p.add_argument('--scene',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.open_mainfile(filepath=str(a.scene))
for o in bpy.context.scene.objects:
    o.hide_viewport=False;o.hide_set(False)
sheath=bpy.data.objects['R21 | sheathed longsword carrier']
props=[sheath,*list(sheath.children)]
body=bpy.data.objects['R21 | transfer body and dependent drape']
rows=[]
for f in (1,48,108,120,144):
    bpy.context.scene.frame_set(f)
    bp,bf=fit.evaluated(body)
    for obj in props:
        pp,pf=fit.evaluated(obj)
        hits=fit.crossings(pp,pf,bp,bf)
        bounds=dict(min=[min(p[i] for p in pp) for i in range(3)],max=[max(p[i] for p in pp) for i in range(3)])
        weights={}
        ids=set(k for _,j in hits for k in bf[j])
        for k in ids:
            for group in body.data.vertices[k].groups:
                name=body.vertex_groups[group.group].name
                weights[name]=weights.get(name,0)+group.weight
        row=dict(frame=f,object=obj.name,bounds=bounds,crossing_pairs=len(hits),
            body_regions=sorted(weights.items(),key=lambda pair:-pair[1])[:8])
        rows.append(row)
        print(json.dumps(row),flush=True)
a.out.write_text(json.dumps(rows,indent=2))
