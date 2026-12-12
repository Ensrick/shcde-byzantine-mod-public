"""GUI torso and complete shoulders; use existing chest-only geometry, no crop."""
from pathlib import Path
import bpy,math,json,hashlib,struct
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE=Path(__file__).resolve().parent
SOURCE=HERE/'local_blends/medium_gui_r1.blend'
OUT=HERE/'review/gui_r2';OUT.mkdir(parents=True,exist_ok=True)
source_hash=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene=bpy.context.scene;root=bpy.data.objects['Medium_Armour_Carry_Root'];cam=scene.camera
names=['Medium_Armour_Nordwar_Chest_Only','Medium_Armour_Shoulder_Left','Medium_Armour_Shoulder_Right']
parts=[bpy.data.objects[n] for n in names]
def digest(obj):
    h=hashlib.sha256()
    for v in obj.data.vertices:h.update(struct.pack('<3f',*v.co))
    for face in obj.data.polygons:h.update(struct.pack('<'+'I'*len(face.vertices),*face.vertices))
    for layer in obj.data.uv_layers:
        for uv in layer.data:h.update(struct.pack('<2f',*uv.uv))
    return h.hexdigest()
before={o.name:digest(o) for o in parts}
for o in scene.objects:
    if o.type=='MESH':o.hide_render=o.name not in names;o.hide_viewport=o.hide_render
assert sum(len(o.data.vertices) for o in parts)==994
scene.render.resolution_x=scene.render.resolution_y=400
cam.data.ortho_scale=.8;views=[]
for label,angle in [('front',0),('quarter',18)]:
    root.rotation_euler=(0,0,math.radians(angle));bpy.context.view_layer.update()
    # Fit the complete evaluated model in camera space, preserving projection.
    # Retain 10% raw-render margin on all sides; never remove model pixels.
    deps=bpy.context.evaluated_depsgraph_get();world=[]
    for o in parts:
        evaluated=o.evaluated_get(deps);mesh=evaluated.to_mesh()
        world.extend(evaluated.matrix_world@v.co for v in mesh.vertices);evaluated.to_mesh_clear()
    right=cam.rotation_euler.to_matrix()@Vector((1,0,0));up=cam.rotation_euler.to_matrix()@Vector((0,1,0))
    xs=[v.dot(right) for v in world];ys=[v.dot(up) for v in world]
    xmid=(min(xs)+max(xs))/2;ymid=(min(ys)+max(ys))/2
    cam.location+=right*(xmid-cam.location.dot(right))+up*(ymid-cam.location.dot(up))
    cam.data.ortho_scale=max(max(xs)-min(xs),max(ys)-min(ys))/.80
    bpy.context.view_layer.update()
    projected=[world_to_camera_view(scene,cam,v) for v in world]
    bounds=[min(v.x for v in projected),min(v.y for v in projected),max(v.x for v in projected),max(v.y for v in projected)]
    assert all(.09999<=v<=.90001 for v in bounds),bounds
    scene.render.filepath=str(OUT/f'{label}_raw.png');bpy.ops.render.render(write_still=True)
    views.append({'view':label,'evaluated_vertices':len(world),'projected_model_bounds':bounds,'ortho_scale':cam.data.ortho_scale})
assert before=={o.name:digest(o) for o in parts}
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'local_blends/medium_gui_r2.blend'))
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==source_hash
(HERE/'gui_r2_render_receipt.json').write_text(json.dumps({'status':'GUI R2 torso/shoulder correction; pending author review',
    'source':str(SOURCE),'source_sha256_unchanged':source_hash,'selected_parts':names,'vertices':994,
    'geometry_uv_hashes_unchanged':before,'operation':'Show original approved chest-only piece and complete shoulders; hide rack skirt parts; recenter/frame camera',
    'protected':'GUI R1 lights/materials, accepted UI layout, approved carry/rack/world assets',
    'views':views,'image_crop':False,'installed':False},indent=2))
print('GUI R2 complete torso and shoulders rendered with 10% camera padding.')
