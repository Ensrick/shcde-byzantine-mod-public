"""Export exact packed pixel arrays and image roles for deterministic local repair."""
import hashlib
import json
from pathlib import Path
import sys
import bpy
import numpy as np
sys.dont_write_bytecode=True
source,out=map(Path,sys.argv[sys.argv.index('--')+1:][:2])
out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(source))
bank=json.loads(bpy.context.scene['r12_bank'])
objects={bank['copies'][key] for key in ('Hospitaller R11 | rider body','Hospitaller R11 | shoulder mantle','Hospitaller R11 | back cape')}
roles={};images={}
for slots in bank['patterns'].values():
    for obj,materials in slots.items():
        if obj not in objects:
            continue
        for name in materials.values():
            mat=bpy.data.materials[name]
            for node in mat.node_tree.nodes:
                if node.type=='TEX_IMAGE' and node.image:
                    role='diffuse' if node.name=='Image Texture' else 'normal' if node.name=='Image Texture.001' else 'cloth' if 'cloth UV mask candidate' in node.image.name else None
                    if role:
                        roles.setdefault(role,set()).add(node.image.name);images[node.image.name]=node.image
roles['donor']={'Templar_Base_color.png'};images['Templar_Base_color.png']=bpy.data.images['Templar_Base_color.png']
records=[]
for index,(name,image) in enumerate(images.items()):
    pixels=np.empty(image.size[0]*image.size[1]*4,dtype=np.float32);image.pixels.foreach_get(pixels)
    pixels=pixels.reshape(image.size[1],image.size[0],4)
    path=out/f'image_{index:02}.npy';np.save(path,pixels)
    records.append(dict(name=name,file=path.name,size=list(image.size),colorspace=image.colorspace_settings.name,
                        pixel_sha256=hashlib.sha256(pixels.tobytes()).hexdigest()))
report=dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),roles={k:sorted(v) for k,v in roles.items()},images=records)
(out/'images.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
