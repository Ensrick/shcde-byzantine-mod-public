"""Identify residual shoulder-cover crossings by real source triangle and role."""
import importlib.util
from pathlib import Path
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r19_validation',HERE/'validate.py')
v=importlib.util.module_from_spec(sp);sp.loader.exec_module(v);c=v.c
sen=c.setup();sel=c.regions(sen);perm=v.seam_permissions(sen)
rest={n:c.evaluated(sen,n)[0] for n in c.ARM_OBJECTS};rows=[]
for f in [c.frames(sen)[i] for i in (3,4)]:
    sen.show(f);co,tr,w=c.evaluated(sen,'Hoplite_Shoulder_Cover_R');tree=BVHTree.FromPolygons(co,tr,all_triangles=True)
    for n in c.ARM_OBJECTS:
        co,tr,w=c.evaluated(sen,n);reg=sel[n]['sides']['r'];faces=[tr[i] for i in reg['triangles']]
        pairs=BVHTree.FromPolygons(co,faces,all_triangles=True).overlap(tree)
        allowed=perm['r'][n].get('Hoplite_Shoulder_Cover_R',set())
        pairs=[(a,b) for a,b in pairs if not all(i in allowed for i in faces[a])]
        if pairs:
            ids={i for a,b in pairs for i in faces[a]};sh=sen.pose0.head('upperarm_r')
            rows.append({'phase':f['phase'],'object':n,'pairs':len(pairs),'vertices':[
                {'id':i,'source_mm':(rest[n][i]-sh).length*1000,'weights':w[i],'original':rest[n][i],'posed':co[i]} for i in sorted(ids)]})
c.json_write('residual_cover_contacts.json',rows)
print('## residual cover',c.shot.plain(rows),flush=True)
