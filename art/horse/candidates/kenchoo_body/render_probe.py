"""Native-size eight-facing gait sheet of the isolated horse-body proof."""
import bpy
import math
from pathlib import Path
from mathutils import Vector

HERE=Path(__file__).resolve().parent
OUT=HERE/'_work'/'renders'
OUT.mkdir(parents=True,exist_ok=True)
rig=bpy.data.objects['AnimalArmature']
body=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']
body.hide_render=False
bpy.data.objects['Horse'].hide_render=True
bpy.data.objects['Horse-rig'].hide_render=True
bpy.data.objects['Icosphere'].hide_render=True
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=12
scene.cycles.use_denoising=True
scene.render.threads_mode='FIXED'
scene.render.threads=2
scene.render.film_transparent=True
scene.render.resolution_x=170
scene.render.resolution_y=170
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.view_settings.view_transform='Standard'
scene.view_settings.look='Medium High Contrast'
scene.view_settings.exposure=0
scene.view_settings.gamma=1
world=bpy.data.worlds.new('Proof_World')
world.use_nodes=True
world.node_tree.nodes['Background'].inputs['Color'].default_value=(0.64,0.67,0.72,1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value=0.65
scene.world=world
def area(name,location,power,size):
    dat=bpy.data.lights.new(name,'AREA')
    dat.energy=power
    dat.shape='DISK'
    dat.size=size
    ob=bpy.data.objects.new(name,dat)
    scene.collection.objects.link(ob)
    ob.location=location
    ob.rotation_euler=(Vector((0,0,1.0))-ob.location).to_track_quat('-Z','Y').to_euler()
area('Proof_Key',(3,-4,7),650,5)
area('Proof_Fill',(-4,2,5),230,6)
cam_data=bpy.data.cameras.new('Proof_Camera')
cam=bpy.data.objects.new('Proof_Camera',cam_data)
scene.collection.objects.link(cam)
scene.camera=cam
cam_data.type='ORTHO'
cam_data.ortho_scale=170/57.37
at=Vector((0,-.25,1.0))
for label,action,frame in [('idle','Horse_Idle',1),
                           ('walk','Kenchoo_Proof_Walk_Registered',8),
                           ('canter','Kenchoo_Proof_Canter_Registered',16),
                           ('gallop','Kenchoo_Proof_Gallop_Registered',16)]:
    rig.animation_data_create().action=bpy.data.actions[action]
    scene.frame_set(frame)
    for facing in range(8):
        theta=math.radians((3-facing)*45)
        dist=12
        cam.location=at+Vector((math.sin(theta)*math.cos(math.radians(30))*dist,
                                math.cos(theta)*math.cos(math.radians(30))*dist,
                                math.sin(math.radians(30))*dist))
        cam.rotation_euler=(at-cam.location).to_track_quat('-Z','Y').to_euler()
        scene.render.filepath=str(OUT/f'{label}_{facing}.png')
        bpy.ops.render.render(write_still=True)
        print('PROOF_RENDER',label,facing,flush=True)
