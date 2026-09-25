"""Render the f29-2 seam transition at 3/4 and side, V1 versus V2."""

from math import cos,radians,sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[3]/"tools"))
import anim_cookbook as ac  # noqa: E402

BLEND=HERE/"Playbook_Walk_Contact_V2_CANDIDATE.blend"
REVIEW=HERE/"review"
FRAMES=(29,30,31,0,1,2)

def camera_at(yaw):
    cam=bpy.context.scene.camera
    theta=radians(yaw)
    target=Vector((0,0,0.88))
    cam.location=target+Vector((sin(theta)*4.5,-cos(theta)*4.5,2.6))
    cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.type="ORTHO"
    cam.data.ortho_scale=2.13

assert Path(bpy.data.filepath).resolve()==BLEND.resolve()
scene=bpy.context.scene
scene.render.engine="BLENDER_EEVEE_NEXT"
scene.render.resolution_x,scene.render.resolution_y=240,300
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
REVIEW.mkdir(exist_ok=True)
rig=bpy.data.objects["Shared_Humanoid_CC0_Rig"]
for version,action_name in (("v1","PILOT_Walk_Baked_Review"),
                            ("v2","PILOT_Walk_Contact_SeamV2_Baked")):
    ac.play(rig,bpy.data.actions[action_name])
    paths=[]
    for view,yaw in (("three_quarter",30),("side",90)):
        camera_at(yaw)
        for frame in FRAMES:
            scene.frame_set(frame)
            path=REVIEW/f"{version}_{view}_f{frame:02d}.png"
            scene.render.filepath=str(path)
            bpy.ops.render.render(write_still=True)
            paths.append(str(path))
    sheet=REVIEW/f"{version}_contact_transition_f29_to_f02.png"
    ac.contact_sheet(paths,6,str(sheet))
    print("CONTACT_SHEET",sheet)
