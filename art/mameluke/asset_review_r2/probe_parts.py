"""Internal mesh identification; Workbench images are diagnostic only."""
import bpy,json,sys
from collections import Counter
from pathlib import Path
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent
OUT=HERE/'_work';OUT.mkdir(exist_ok=True)
R1=HERE.parent/'asset_review_r1'
mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'H4'
rows=json.loads((R1/'inventory.json').read_text())+json.loads((HERE/'inventory.json').read_text())
record=next(r for r in rows if r['id']==mode)
for o in list(bpy.data.objects):bpy.data.objects.remove(o,do_unlink=True)
model=Path(record['models'][0])
if mode=='H4':bpy.ops.import_scene.gltf(filepath=str(model))
elif model.suffix.lower()=='.fbx':bpy.ops.import_scene.fbx(filepath=str(model))
elif model.suffix.lower()=='.dae':bpy.ops.wm.collada_import(filepath=str(model))
elif model.suffix.lower()=='.obj':bpy.ops.wm.obj_import(filepath=str(model))
else:
    with bpy.data.libraries.load(str(model),link=False) as (src,dst):dst.objects=list(src.objects)
    for o in dst.objects:
        if o is not None:bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
meshes=[o for o in bpy.data.objects if o.type=='MESH']
report=[]
for o in meshes:
    pts=[o.matrix_world@Vector(c) for c in o.bound_box]
    groups=[]
    for index,count in Counter(f.material_index for f in o.data.polygons).items():
        vset={i for f in o.data.polygons if f.material_index==index for i in f.vertices};points=[o.matrix_world@o.data.vertices[i].co for i in vset]
        groups.append({'slot':index,'faces':count,'bounds':[[min(p[k] for p in points) for k in range(3)],[max(p[k] for p in points) for k in range(3)]]})
    shading=[]
    for slot in o.material_slots:
        m=slot.material;bs=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None) if m and m.use_nodes else None
        shading.append({'name':m.name,'alpha':bs.inputs['Alpha'].default_value if bs else None,'alpha_linked':bs.inputs['Alpha'].is_linked if bs else None,'diffuse':list(m.diffuse_color),'nodes':[(n.name,n.type) for n in m.node_tree.nodes] if m.use_nodes else []})
    report.append({'name':o.name,'vertices':len(o.data.vertices),'bounds':[[min(p[k] for p in pts) for k in range(3)],[max(p[k] for p in pts) for k in range(3)]],'materials':[s.material.name if s.material else None for s in o.material_slots],'face_groups':groups,'shading':shading,'hide_render':o.hide_render,'animation':bool(o.animation_data)})
(OUT/f'{mode}_parts.json').write_text(json.dumps(report,indent=2))
print('## parts',mode,json.dumps(report),flush=True)
if mode!='H4':sys.exit(0)
pts=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box];lo=Vector([min(p[k] for p in pts) for k in range(3)]);hi=Vector([max(p[k] for p in pts) for k in range(3)])
center=(lo+hi)/2;span=max(hi-lo)
D=Matrix.Diagonal((1/span,1/span,1/span,1))@Matrix.Translation(-center)
for o in list(bpy.data.objects):
    if not o.parent:o.matrix_world=D@o.matrix_world
sc=bpy.context.scene;sc.render.engine='BLENDER_WORKBENCH';sc.render.resolution_x=sc.render.resolution_y=400;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG';sc.render.film_transparent=True
sc.display.shading.light='STUDIO';sc.display.shading.color_type='MATERIAL';sc.display.shading.show_shadows=True
cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'));sc.collection.objects.link(cam);sc.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=1.3
cam.location=(-4,-1,.3);cam.rotation_euler=(-cam.location).to_track_quat('-Z','Y').to_euler()
for i,obj in enumerate(meshes):
    for o in meshes:o.hide_render=o!=obj
    sc.render.filepath=str(OUT/f'H4_part_{i}.png');bpy.ops.render.render(write_still=True)
print('## H4 diagnostic rendered',flush=True)
