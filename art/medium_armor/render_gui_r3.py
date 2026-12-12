"""Mirror the tidy shoulder for the GUI only; preserve matched icon cameras."""
from pathlib import Path
import bpy,math,json,hashlib,struct
from mathutils import Vector,Matrix
from bpy_extras.object_utils import world_to_camera_view

HERE=Path(__file__).resolve().parent
SOURCE=HERE/'local_blends/medium_gui_r2.blend'
OUT=HERE/'review/gui_r3';OUT.mkdir(parents=True,exist_ok=True)
source_hash=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene=bpy.context.scene;cam=scene.camera;root=bpy.data.objects['Medium_Armour_Carry_Root']
chest=bpy.data.objects['Medium_Armour_Nordwar_Chest_Only']
left=bpy.data.objects['Medium_Armour_Shoulder_Left'];right=bpy.data.objects['Medium_Armour_Shoulder_Right']
parts=[chest,left,right]

def digest(obj):
    h=hashlib.sha256()
    for v in obj.data.vertices:h.update(struct.pack('<3f',*v.co))
    for p in obj.data.polygons:h.update(struct.pack('<'+'I'*len(p.vertices),*p.vertices))
    for layer in obj.data.uv_layers:
        for uv in layer.data:h.update(struct.pack('<2f',*uv.uv))
    return h.hexdigest()

protected={o.name:digest(o) for o in scene.objects if o.type=='MESH' and o!=left}

def world_vertices():
    bpy.context.view_layer.update()
    return [o.matrix_world@v.co for o in parts for v in o.data.vertices]

def fit_camera():
    world=world_vertices()
    rightvec=cam.rotation_euler.to_matrix()@Vector((1,0,0));up=cam.rotation_euler.to_matrix()@Vector((0,1,0))
    xs=[v.dot(rightvec) for v in world];ys=[v.dot(up) for v in world]
    cam.location+=rightvec*((min(xs)+max(xs))/2-cam.location.dot(rightvec))+up*((min(ys)+max(ys))/2-cam.location.dot(up))
    cam.data.ortho_scale=max(max(xs)-min(xs),max(ys)-min(ys))/.8
    bpy.context.view_layer.update()

# Before changing geometry, recover the exact R2 front and quarter framing.
cameras={}
for label,angle in [('front',0),('quarter',18)]:
    root.rotation_euler.z=math.radians(angle);fit_camera()
    cameras[label]=(cam.location.copy(),cam.data.ortho_scale)

assert len(left.data.vertices)==186 and len(right.data.vertices)==181
assert left.matrix_local==right.matrix_local and left.parent==right.parent
left_before=digest(left)
left.data=right.data.copy();left.data.name='GUI_R3_Left_Mirrored_Right_Shoulder'
mirror=Matrix.Diagonal((-1,1,1,1))
left.data.transform(mirror);left.data.flip_normals();left.data.update()
max_symmetry_error=max((a.co-mirror.to_3x3()@b.co).length for a,b in zip(left.data.vertices,right.data.vertices))
assert max_symmetry_error<1e-7
assert len(left.data.polygons)==len(right.data.polygons)==323
# Compare UVs by vertex id so winding reversal cannot masquerade as UV loss.
def uv_corners(o):
    return sorted((loop.vertex_index,round(o.data.uv_layers.active.data[loop.index].uv.x,7),round(o.data.uv_layers.active.data[loop.index].uv.y,7)) for loop in o.data.loops)
assert uv_corners(left)==uv_corners(right)
assert list(left.data.materials)==list(right.data.materials)
assert protected=={o.name:digest(o) for o in scene.objects if o.type=='MESH' and o!=left}

views=[]
for label,angle in [('front',0),('quarter',18),('side',90),('back',180)]:
    root.rotation_euler.z=math.radians(angle)
    if label in cameras:cam.location=cameras[label][0];cam.data.ortho_scale=cameras[label][1]
    else:fit_camera()
    projected=[world_to_camera_view(scene,cam,v) for v in world_vertices()]
    bounds=[min(v.x for v in projected),min(v.y for v in projected),max(v.x for v in projected),max(v.y for v in projected)]
    assert all(.0999<=v<=.9001 for v in bounds),bounds
    scene.render.filepath=str(OUT/f'{label}_raw.png');bpy.ops.render.render(write_still=True)
    views.append({'view':label,'projected_bounds':bounds,'matched_R2_camera':label in cameras})

root.rotation_euler.z=math.radians(18);cam.location=cameras['quarter'][0];cam.data.ortho_scale=cameras['quarter'][1]
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'local_blends/medium_gui_r3.blend'))
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==source_hash
(HERE/'gui_r3_render_receipt.json').write_text(json.dumps({'status':'GUI R3 symmetry correction; pending author review',
    'source':str(SOURCE),'source_sha256_unchanged':source_hash,'changed_part':left.name,'vertices_before':186,'vertices_after':181,
    'operation':'Replace image-right shoulder with X-mirrored image-left shoulder in garment-local space; reverse winding, retain mapped UVs/materials',
    'symmetry_error':max_symmetry_error,'shoulder_faces_each':323,'total_visible_vertices':sum(len(o.data.vertices) for o in parts),
    'left_geometry_hash_before':left_before,'left_geometry_hash_after':digest(left),'protected_mesh_uv_hashes':protected,
    'protected':'Chest, image-left shoulder, lights, materials, matched front/quarter cameras, approved world assets',
    'views':views,'image_crop':False,'installed':False},indent=2))
print('R3 mirrored shoulders ready; symmetry error',max_symmetry_error)
