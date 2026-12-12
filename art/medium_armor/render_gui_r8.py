"""Chest-only GUI preview: hide shoulders, shrink projected chest 5%, center it."""
from pathlib import Path
import bpy,math,json,hashlib,struct
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE=Path(__file__).resolve().parent
SOURCE=HERE/'local_blends/medium_gui_r7.blend'
OUT=HERE/'review/gui_r8';OUT.mkdir(parents=True,exist_ok=True)
source_hash=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene=bpy.context.scene;cam=scene.camera;root=bpy.data.objects['Medium_Armour_Carry_Root']
chest=bpy.data.objects['Medium_Armour_Nordwar_Chest_Only']
shoulders=[bpy.data.objects['Medium_Armour_Shoulder_'+side] for side in ['Left','Right']]

def digest(obj):
    h=hashlib.sha256()
    for v in obj.data.vertices:h.update(struct.pack('<3f',*v.co))
    for face in obj.data.polygons:h.update(struct.pack('<'+'I'*len(face.vertices),*face.vertices))
    for layer in obj.data.uv_layers:
        for uv in layer.data:h.update(struct.pack('<2f',*uv.uv))
    return h.hexdigest()

protected={o.name:digest(o) for o in [chest,*shoulders]}
assert len(chest.data.vertices)>0 and all(len(o.data.vertices)>0 for o in shoulders)
selected=[{'name':o.name,'vertices':len(o.data.vertices),'faces':len(o.data.polygons)} for o in shoulders]
print('GUI-only shoulder removal:',selected)
for o in shoulders:o.hide_render=True;o.hide_viewport=True
assert set(o.name for o in scene.objects if o.type=='MESH' and not o.hide_render)=={chest.name}
base_location=cam.location.copy();base_shift=(cam.data.shift_x,cam.data.shift_y)
forward=cam.rotation_euler.to_matrix()@Vector((0,0,-1))
assert abs(math.degrees(cam.data.angle)-90)<.001
elevation=math.degrees(math.asin(max(-1,min(1,-forward.z))))
assert abs(elevation-6)<.001
scene.cycles.samples=64
views=[]

def bounds(vertices):
    projected=[world_to_camera_view(scene,cam,v) for v in vertices]
    assert all(v.z>0 for v in projected)
    return [min(v.x for v in projected),min(v.y for v in projected),max(v.x for v in projected),max(v.y for v in projected)]

for label,angle in [('front',0),('quarter',30)]:
    root.rotation_euler.z=math.radians(angle)
    cam.location=base_location;cam.data.shift_x,cam.data.shift_y=base_shift
    bpy.context.view_layer.update()
    vertices=[chest.matrix_world@v.co for v in chest.data.vertices]
    initial=bounds(vertices)
    baseline=max(initial[2]-initial[0],initial[3]-initial[1]);target=baseline*.95
    # Pull the unchanged camera straight back until the chest's projected extent is 95%.
    # Recenter with lens shift, so removing the shoulders cannot enlarge the torso.
    low=0.;high=2.
    for _ in range(55):
        distance=(low+high)/2;cam.location=base_location-forward*distance
        bpy.context.view_layer.update();b=bounds(vertices)
        extent=max(b[2]-b[0],b[3]-b[1])
        if extent>target:low=distance
        else:high=distance
    cam.location=base_location-forward*high;cam.data.shift_x=0;cam.data.shift_y=0
    bpy.context.view_layer.update();b=bounds(vertices)
    cam.data.shift_x=(b[0]+b[2])/2-.5;cam.data.shift_y=(b[1]+b[3])/2-.5
    bpy.context.view_layer.update();final=bounds(vertices)
    ratio=max(final[2]-final[0],final[3]-final[1])/baseline
    assert abs(ratio-.95)<1e-5
    assert abs((final[0]+final[2])/2-.5)<1e-5 and abs((final[1]+final[3])/2-.5)<1e-5
    assert all(.10<v<.90 for v in final)
    scene.render.filepath=str(OUT/f'{label}_raw.png');bpy.ops.render.render(write_still=True)
    views.append({'view':label,'yaw_degrees':angle,'fov_degrees':math.degrees(cam.data.angle),'camera_elevation_degrees':elevation,
                  'chest_bounds_before':initial,'bounds':final,'projected_extent_ratio':ratio,
                  'projected_width_ratio':(final[2]-final[0])/(initial[2]-initial[0]),
                  'projected_height_ratio':(final[3]-final[1])/(initial[3]-initial[1])})
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'local_blends/medium_gui_r8.blend'))
assert source_hash==hashlib.sha256(SOURCE.read_bytes()).hexdigest()
assert protected=={o.name:digest(o) for o in [chest,*shoulders]}
(HERE/'gui_r8_render_receipt.json').write_text(json.dumps({'source':str(SOURCE),'source_sha256':source_hash,
    'scope':'GUI preview only: shoulders hidden, chest projected extent reduced 5%, centered; 90-degree FOV, 6-degree elevation, 30-degree turn retained',
    'hidden_shoulders':selected,'visible_chest_vertices':len(chest.data.vertices),'protected_geometry_uv_hashes':protected,
    'views':views,'image_crop':False,'installed':False,'author_review':'pending'},indent=2))
print('R8 chest-only preview rendered, 95% projected extent and centered bounds verified.')
