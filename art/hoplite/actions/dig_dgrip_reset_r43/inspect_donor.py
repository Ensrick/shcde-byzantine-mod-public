"""Inventory the actual supplied FBX without editing its source."""
import hashlib,json,sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
H=Path(__file__).resolve().parent
source=H/'source/model/shovel/Shovel.fbx'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(source))
bpy.context.view_layer.update()
rows=[]
for o in bpy.data.objects:
    row={'name':o.name,'type':o.type,'matrix':[list(v) for v in o.matrix_world],'dimensions':list(o.dimensions)}
    if o.type=='MESH':
        verts=[o.matrix_world@v.co for v in o.data.vertices]
        row.update(vertices=len(verts),faces=len(o.data.polygons),materials=[m.name if m else None for m in o.data.materials],bbox={'min':[min(v[i] for v in verts) for i in range(3)],'max':[max(v[i] for v in verts) for i in range(3)]})
    rows.append(row)
print(json.dumps(rows,indent=2),flush=True)
(H/'donor_inventory.json').write_text(json.dumps({'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'objects':rows},indent=2)+'\n',encoding='utf-8')
for o in bpy.data.objects:
    if o.type!='MESH':continue
    for m in o.data.materials:
        if not m or not m.use_nodes:continue
        for n in m.node_tree.nodes:
            if n.type=='TEX_IMAGE' and n.image:
                name=Path(n.image.filepath.replace('\\','/')).name
                p=H/'source/model/shovel/textures'/name
                if p.exists():n.image.filepath=str(p);n.image.reload()
meshes=[o for o in bpy.data.objects if o.type=='MESH']
verts=[o.matrix_world@v.co for o in meshes for v in o.data.vertices]
xyz=np.array([list(v) for v in verts]);eig,axes=np.linalg.eigh(np.cov(xyz.T));long=Vector(axes[:,-1]);wide=Vector(axes[:,-2]);normal=Vector(axes[:,0]);print('PCA_AXES',list(long),list(wide),list(normal),flush=True)
center=Vector(tuple((min(v[i] for v in verts)+max(v[i] for v in verts))/2 for i in range(3)))
extent=max(max(v[i] for v in verts)-min(v[i] for v in verts) for i in range(3))
bpy.ops.object.camera_add(location=center+normal*extent*2)
cam=bpy.context.object;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=extent*1.15
scene=bpy.context.scene;scene.camera=cam;scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.render.resolution_x=600;scene.render.resolution_y=600;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.filepath=str(H/'donor_front.png');bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(H/'donor_inspection.blend'))
