"""GUI camera-only revision: 30-degree side turn and lowered camera and requested 105-degree FOV."""
from pathlib import Path
import bpy,math,json,hashlib
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
HERE=Path(__file__).resolve().parent
SOURCE=HERE/'local_blends/medium_gui_r5.blend'
OUT=HERE/'review/gui_r6';OUT.mkdir(parents=True,exist_ok=True)
before=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene=bpy.context.scene;cam=scene.camera;root=bpy.data.objects['Medium_Armour_Carry_Root']
parts=[bpy.data.objects[n] for n in ['Medium_Armour_Nordwar_Chest_Only','Medium_Armour_Shoulder_Left','Medium_Armour_Shoulder_Right']]
protected={o.name:hashlib.sha256(str([(tuple(v.co)) for v in o.data.vertices]).encode()).hexdigest() for o in parts}
scene.cycles.samples=64
cam.data.type='PERSP';cam.data.angle=math.radians(105);cam.data.clip_start=.001
forward=cam.rotation_euler.to_matrix()@Vector((0,0,-1))
old_elevation=math.degrees(math.asin(max(-1,min(1,-forward.z))))
new_elevation=6.0
horizontal=Vector((forward.x,forward.y,0)).normalized()
forward=horizontal*math.cos(math.radians(new_elevation))+Vector((0,0,-math.sin(math.radians(new_elevation))))
cam.rotation_euler=forward.to_track_quat('-Z','Y').to_euler()
print('Camera elevation:',old_elevation,'->',new_elevation,'degrees; FOV 105')
views=[]
for label,angle in [('front',0),('quarter',30)]:
    root.rotation_euler.z=math.radians(angle);bpy.context.view_layer.update()
    vertices=[o.matrix_world@v.co for o in parts for v in o.data.vertices]
    center=sum(vertices,Vector())/len(vertices)
    # Fit the camera by distance only. Preserve full model proportions and canvas.
    low=.005;high=8.
    for _ in range(55):
        distance=(low+high)/2;cam.location=center-forward*distance;bpy.context.view_layer.update()
        cam.data.shift_x=0;cam.data.shift_y=0
        uv=[world_to_camera_view(scene,cam,v) for v in vertices]
        # Frame the projected bounds (not the vertex centroid). Perspective moves their center.
        mx=(min(v.x for v in uv)+max(v.x for v in uv))/2
        my=(min(v.y for v in uv)+max(v.y for v in uv))/2
        cam.data.shift_x=mx-.5;cam.data.shift_y=my-.5
        uv=[world_to_camera_view(scene,cam,v) for v in vertices]
        fits=all(v.z>0 and .105<=v.x<=.895 and .105<=v.y<=.895 for v in uv)
        if fits:high=distance
        else:low=distance
    cam.location=center-forward*high;bpy.context.view_layer.update()
    uv=[world_to_camera_view(scene,cam,v) for v in vertices]
    bounds=[min(v.x for v in uv),min(v.y for v in uv),max(v.x for v in uv),max(v.y for v in uv)]
    scene.render.filepath=str(OUT/f'{label}_raw.png');bpy.ops.render.render(write_still=True)
    views.append({'view':label,'yaw_degrees':angle,'fov_degrees':math.degrees(cam.data.angle),'bounds':bounds,'camera_elevation_degrees':new_elevation})
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'local_blends/medium_gui_r6.blend'))
assert before==hashlib.sha256(SOURCE.read_bytes()).hexdigest()
assert protected=={o.name:hashlib.sha256(str([tuple(v.co) for v in o.data.vertices]).encode()).hexdigest() for o in parts}
(HERE/'gui_r6_render_receipt.json').write_text(json.dumps({'source':str(SOURCE),'source_sha256':before,'scope':'Camera only: FOV 115 to 105 degrees, lower camera to 6 degrees elevation; 30-degree turn preserved','camera_elevation_before':old_elevation,'camera_elevation_after':new_elevation,'protected_geometry':protected,'views':views,'image_crop':False,'author_review':'pending'},indent=2))
