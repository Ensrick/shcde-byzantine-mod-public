import importlib.util,json
from pathlib import Path
import bpy
from mathutils import Matrix
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r20_geometry',HERE.parent/'posture_r19/validate.py');v=importlib.util.module_from_spec(sp);sp.loader.exec_module(v)
sp=importlib.util.spec_from_file_location('r20_adapter',HERE/'adapt.py');a=importlib.util.module_from_spec(sp);sp.loader.exec_module(a)
sen=a.setup();sel=v.c.regions(sen);perm=v.seam_permissions(sen)
d=json.loads((HERE/'failed_fit.json').read_text());r=d['best'][2]
p=a.br.Pose(sen.rig).fk({n:Matrix(m) for n,m in r['basis'].items()});sen.apply(p)
core=v.c.core_trees(sen);name='Byzantine_Quilted_Cuirass';tree,receipt=v.closed_volume(core[name][1],core[name][2])
rows=[]
for obj in v.c.ARM_OBJECTS:
    co,tr,w=v.c.evaluated(sen,obj)
    for i in sel[obj]['sides']['r']['ids']:
        src=perm['_rest'][obj][i];distance=(src-perm['_shoulders']['r']).length
        if v.inside(tree,co[i]) and distance>perm['_radii']['r'][obj].get(name,0):
            near=core[name][0].find_nearest(co[i]);rows.append({'object':obj,'index':i,'rest_distance_to_shoulder_m':distance,
                'posed_distance_to_shoulder_m':(co[i]-p.head('upperarm_r')).length,'nearest_actual_armor_surface_m':near[3],
                'point':co[i],'rest_point':src,'weights':w[i]})
a.write('inside_diagnosis.json',{'volume':receipt,'points':rows})
f=a.frames(sen)[0];f['pose']=p;f['arrow']=None;f['nock']=f['bow']@a.Vector((0,-sen.brace,0));a.shot.OUT=a.OUT
a.shot.render(sen,f,'failure',45)
print('## Contained points',len(rows),rows,flush=True)
