"""Measure actual iron islands, attachment seats and packed emblem coverage."""
import json
import sys
from pathlib import Path
import bpy
import numpy as np

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'mounted_barding_r8'))
from tack import parts

source,report=map(Path,sys.argv[sys.argv.index('--')+1:][:2])
bpy.ops.wm.open_mainfile(filepath=str(source))
for o in bpy.context.scene.objects:
    if not o.hide_render:
        o.hide_viewport=False
        o.hide_set(False)
bpy.context.view_layer.update()
tack=bpy.data.objects['Crusader R8 | bridle reins girth and stirrups only']
chosen=[p for p in parts(tack) if p['id'] in (3226,3412,3598,3798)]
for p in chosen:
    points=np.array([list(tack.matrix_world@tack.data.vertices[i].co) for i in p['indices']])
    p['upper_seat']=points[points[:,2]>=points[:,2].max()-.008].mean(0).tolist()
    weights={}
    for i in p['indices']:
        for g in tack.data.vertices[i].groups:
            name=tack.vertex_groups[g.group].name
            weights[name]=weights.get(name,0)+g.weight
    p['weights']=weights
result={'tack_parts':chosen,'cloth':[]}
for name in ('Crusader R6 | saddle-tucked forepart and clasped neck','Crusader R7 | wrapped tail-parted rear cloth'):
    obj=bpy.data.objects[name]
    images=[]
    for mat in obj.data.materials:
        for node in mat.node_tree.nodes:
            if node.type=='TEX_IMAGE' and node.image:
                image=node.image
                pixels=np.array(image.pixels[:],dtype=np.float32).reshape(image.size[1],image.size[0],4)
                y,x=np.where(pixels[:,:,:3].max(2)>.5)
                images.append({'name':image.name,'size':list(image.size),'extension':node.extension,
                               'mask_bbox_uv':None if not len(x) else [float(x.min()/image.size[0]),float(y.min()/image.size[1]),float((x.max()+1)/image.size[0]),float((y.max()+1)/image.size[1])],
                               'white_fraction':len(x)/(image.size[0]*image.size[1])})
    points=np.array([list(obj.matrix_world@v.co) for v in obj.data.vertices])
    result['cloth'].append({'name':name,'points':len(points),'faces':len(obj.data.polygons),
                            'groups':[(g.name,len([v for v in obj.data.vertices if any(w.group==g.index and w.weight>0 for w in v.groups)])) for g in obj.vertex_groups],
                            'uv_layers':list(obj.data.uv_layers.keys()),'images':images,
                            'minimum':points.min(0).tolist(),'maximum':points.max(0).tolist()})
report.parent.mkdir(parents=True,exist_ok=True)
assert not report.exists()
report.write_text(json.dumps(result,indent=2))
for p in result['tack_parts']:
    print('PART',p['id'],p['vertices'],p['minimum'],p['maximum'],'SEAT',p['upper_seat'],'WEIGHTS',p['weights'],flush=True)
for p in result['cloth']:
    print('CLOTH',p,flush=True)
