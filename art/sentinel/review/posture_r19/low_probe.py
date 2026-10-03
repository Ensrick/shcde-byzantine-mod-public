"""Locate any residual low-hold point, including real versus derived cap distance."""
import importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r19_validation',HERE/'validate.py')
v=importlib.util.module_from_spec(sp);sp.loader.exec_module(v);c=v.c
sen=c.setup();sel=c.regions(sen);perm=v.seam_permissions(sen)
rest={n:c.evaluated(sen,n)[0] for n in c.ARM_OBJECTS}
fs=c.frames(sen);sen.show(fs[0]);core=c.core_trees(sen)
tree,receipt=v.closed_volume(core['Byzantine_Quilted_Cuirass'][1],core['Byzantine_Quilted_Cuirass'][2])
rows=[]
for n in c.ARM_OBJECTS:
    co,tr,w=c.evaluated(sen,n)
    for i in set(sel[n]['sides']['l']['ids'])-perm['l'][n].get('Byzantine_Quilted_Cuirass',set()):
        if v.inside(tree,co[i]):
            cap=tree.find_nearest(co[i]);real=core['Byzantine_Quilted_Cuirass'][0].find_nearest(co[i])
            rows.append({'object':n,'vertex':i,'rest':rest[n][i],'posed':co[i],'weights':w[i],
                'actual_incident_triangles':[j for j,t in enumerate(tr) if i in t],
                'selected_incident_triangles':[j for j in sel[n]['sides']['l']['triangles'] if i in tr[j]],
                'shoulder_distance_mm':(rest[n][i]-sen.pose0.head('upperarm_l')).length*1000,
                'nearest_real_mm':real[3]*1000,'nearest_closed_mm':cap[3]*1000,
                'nearest_is_derived_cap':cap[2]>=len(core['Byzantine_Quilted_Cuirass'][2])})
c.json_write('low_point_locations.json',rows)
print('## low points',c.shot.plain(rows),flush=True)
