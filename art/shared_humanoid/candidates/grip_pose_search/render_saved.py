"""Render three grip close-ups directly from the reopened derived candidate."""

from pathlib import Path

import bpy
from mathutils import Vector


HERE=Path(__file__).resolve().parent
EXPECTED=HERE/'Byzantine_Spear_AlignedKnuckles_CANDIDATE.blend'
assert Path(bpy.data.filepath).resolve()==EXPECTED.resolve()
REVIEW=HERE/'review'
REVIEW.mkdir(exist_ok=True)
scene=bpy.context.scene
scene.frame_set(16)
spear=bpy.data.objects['Byzantine_Right_Hand_Spear']
shield=bpy.data.objects['Byzantine_Left_Forearm_Shield']
shield_children=[o for o in bpy.data.objects if o.parent==shield]
camera=scene.camera
camera.data.type='ORTHO'
camera.data.ortho_scale=.38
scene.render.engine='BLENDER_EEVEE_NEXT'
scene.render.resolution_x=640
scene.render.resolution_y=640
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
target=spear.matrix_world @ Vector((0,0,spear['grip_height_from_butt_m']))
for label,offset,hide_shield in (
    ('grip_front',(0,-2,.20),False),
    ('grip_finger_side',(2,0,.16),True),
    ('grip_wrist_side',(-2,0,.16),False),
):
    shield.hide_render=hide_shield
    for child in shield_children:
        child.hide_render=hide_shield
    camera.location=target+Vector(offset)
    camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(REVIEW/f'{label}.png')
    bpy.ops.render.render(write_still=True)
    print('RENDER',scene.render.filepath)
