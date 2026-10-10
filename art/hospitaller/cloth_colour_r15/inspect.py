"""Read actual visible garment slots and native shading before colour edits."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np


def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
    objects=[]
    mats={}
    for obj in bpy.context.scene.objects:
        if obj.type!='MESH' or obj.hide_render:
            continue
        names=[m.name for m in obj.data.materials if m]
        objects.append(dict(name=obj.name,vertices=len(obj.data.vertices),materials=names))
        for mat in obj.data.materials:
            if not mat or mat.name in mats:
                continue
            nodes=[]
            for n in mat.node_tree.nodes:
                entry=dict(name=n.name,type=n.type)
                inputs={}
                for s in n.inputs:
                    if hasattr(s,'default_value'):
                        v=s.default_value
                        try: v=list(v)
                        except TypeError: pass
                        if isinstance(v,(float,int,bool,str,list)):
                            inputs[s.name]=v
                entry['inputs']=inputs
                if hasattr(n,'image') and n.image:
                    im=n.image
                    pix=np.empty(len(im.pixels),dtype=np.float32)
                    im.pixels.foreach_get(pix)
                    entry['image']=dict(name=im.name,size=list(im.size),colour_space=im.colorspace_settings.name,
                        pixels_sha256=hashlib.sha256(pix.tobytes()).hexdigest(),
                        quantiles=np.quantile(pix.reshape(-1,4)[:,:3],[.05,.5,.95],axis=0).tolist())
                nodes.append(entry)
            mats[mat.name]=dict(properties=dict(mat.items()),nodes=nodes,
                links=[dict(source=[l.from_node.name,l.from_socket.name],target=[l.to_node.name,l.to_socket.name])
                    for l in mat.node_tree.links])
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(dict(source=str(a.source),sha256=sha(a.source),objects=objects,materials=mats),indent=2)+'\n')
    print('READ ONLY MATERIAL INVENTORY',a.out,len(objects),len(mats),flush=True)


if __name__=='__main__':
    main()
