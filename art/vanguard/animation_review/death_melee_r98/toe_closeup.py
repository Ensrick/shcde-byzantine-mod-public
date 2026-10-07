"""Close-up boot renders (review only, Workbench) at chosen frames, for the toe-crumple report (author 2026-10-06).
Args after --: output folder, then frames. Also prints the toe pitch (ball vs foot, in the foot's sagittal plane,
relative to rest; positive = toward the top of the foot) per frame."""
import bpy,sys,math
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:];out=Path(args[0]);out.mkdir(parents=True,exist_ok=True);frames=[float(a) for a in args[1:]]
scene=bpy.context.scene;rig=next(o for o in bpy.data.objects if o.type=='ARMATURE' and o.animation_data and o.animation_data.action and 'R98' in o.animation_data.action.name)
def pitch(side):
    fb=rig.pose.bones['foot_'+side];bb=rig.pose.bones['ball_'+side];fr=rig.data.bones['foot_'+side];br=rig.data.bones['ball_'+side]
    # toe direction in the foot's frame, posed vs rest; the sagittal plane is spanned by the rest toe direction and the foot's up
    t_pose=fb.matrix.to_3x3().inverted()@(bb.matrix.to_3x3()@Vector((0,1,0)))
    t_rest=fr.matrix_local.to_3x3().inverted()@(br.matrix_local.to_3x3()@Vector((0,1,0)))
    up_rest=fr.matrix_local.to_3x3().inverted()@Vector((0,0,1))   # armature up at rest, in foot space (sole is down at rest)
    lat=t_rest.cross(up_rest).normalized();up=lat.cross(t_rest).normalized()
    a=math.degrees(math.atan2(t_pose.dot(up),t_pose.dot(t_rest)));off=math.degrees(math.asin(max(-1,min(1,t_pose.dot(lat)))))
    return round(a,1),round(off,1)
scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL'
scene.render.resolution_x=scene.render.resolution_y=420;scene.render.film_transparent=False
cam=bpy.data.objects.new('toe cam',bpy.data.cameras.new('toe cam'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=.75
for f in frames:
    scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
    W=rig.matrix_world
    for s in 'lr':
        foot=W@rig.pose.bones['foot_'+s].head;ball=W@rig.pose.bones['ball_'+s].tail;c=(foot+ball)/2
        lat=(W.to_3x3()@rig.pose.bones['foot_'+s].matrix.to_3x3()@Vector((1,0,0))).normalized()
        if s=='l':lat=-lat
        lat.z=0;lat.normalize();cam.location=c+lat*3+Vector((0,0,.6));cam.rotation_euler=(-(lat*3+Vector((0,0,.6)))).to_track_quat('-Z','Z').to_euler()
        scene.render.filepath=str(out/f'toe_{s}_{f:05.1f}.png');bpy.ops.render.render(write_still=True)
    print('## toe',f,'pitch l/r (deg, off-plane deg)',pitch('l'),pitch('r'),flush=True)
