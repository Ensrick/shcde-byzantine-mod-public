"""Upright storage prop from the author-approved R3 lamellar; review only.

Keeps the shoulder pieces, steel material, and 70% empty-garment depth.
Reorients only the root for the native rack's diagonal crossbars.
"""
from pathlib import Path
import bpy,json,hashlib,math
from bpy_extras.object_utils import world_to_camera_view

HERE=Path(__file__).resolve().parent
SOURCE=HERE/'local_blends/medium_carry_r3.blend'
OUT=HERE/'review/rack_r1';OUT.mkdir(parents=True,exist_ok=True)
source_hash=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene=bpy.context.scene;root=bpy.data.objects['Medium_Armour_Carry_Root']
root.rotation_euler=(0,0,math.radians(45))
scene.render.resolution_percentage=100
scene.camera.data.ortho_scale=64/46
scene.render.resolution_x=scene.render.resolution_y=64
scene.render.filepath=str(OUT/'lamellar_rack_native.png')
bpy.ops.render.render(write_still=True)
scene.camera.data.ortho_scale=.82
scene.render.resolution_x=scene.render.resolution_y=440
scene.render.filepath=str(OUT/'lamellar_rack_detail.png')
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'local_blends/medium_rack_r1.blend'))
# Separate silhouette projected from the existing key-light direction onto
# ground one metre below the prop origin. Used only in the local rack preview.
deps=bpy.context.evaluated_depsgraph_get();vertices=[];faces=[]
for obj in [o for o in scene.objects if o.type=='MESH']:
    evaluated=obj.evaluated_get(deps);mesh=evaluated.to_mesh();start=len(vertices)
    for v in mesh.vertices:
        w=evaluated.matrix_world@v.co;h=w.z+1.0
        vertices.append((w.x+(3.3/5.8)*h,w.y+(2.6/5.8)*h,-1.0))
    faces.extend([tuple(start+i for i in p.vertices) for p in mesh.polygons])
    evaluated.to_mesh_clear();obj.hide_render=True
mesh=bpy.data.meshes.new('Rack lamellar ground silhouette');mesh.from_pydata(vertices,[],faces);mesh.update()
obj=bpy.data.objects.new(mesh.name,mesh);scene.collection.objects.link(obj)
material=bpy.data.materials.new('Rack shadow black');material.use_nodes=True
bsdf=material.node_tree.nodes.get('Principled BSDF');bsdf.inputs['Base Color'].default_value=(0,0,0,1)
bsdf.inputs['Specular IOR Level'].default_value=0;mesh.materials.append(material)
scene.camera.data.ortho_scale=128/46;scene.render.resolution_x=scene.render.resolution_y=128
scene.render.filepath=str(OUT/'lamellar_rack_shadow.png');bpy.ops.render.render(write_still=True)
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==source_hash
receipt={'source':str(SOURCE),'source_sha256':source_hash,'source_approval':'Author: Excellent! Now let us do the in-armory appearance on the rack',
         'operation':'Upright, 45 degrees about world Z; shoulder-width axis follows the rack crossbars',
         'material_and_mesh':'Approved R3 shader, mesh, UVs and flattened depth unchanged',
         'camera_elevation_deg':30,'native_pixels_per_m':46,'rack_scale_vs_worker':46/57.37,
         'lighting':'Inherited native-v7 Cycles scene; 64 samples, no denoising',
         'status':'First storage fitting candidate; no installed assets',
         'native_target':'anim_goods 129 through 144 leather armor rack'}
(HERE/'rack_r1_render_receipt.json').write_text(json.dumps(receipt,indent=2))
print('Rack upright renders ready:',OUT)
