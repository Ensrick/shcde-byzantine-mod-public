"""Close-up boot renders with the review renderer (author 2026-10-06: the feet "look like melted plastic" from frame one).
Args after --: output folder, rig name, then frames. Two views per frame: his left side and front quarter, framed on
both feet. Also prints the toe bend (ball vs foot, sagittal deg relative to rest; and off-plane sideways deg)."""
import bpy,sys,math,json
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/hoplite/sprites'));import render_sprites as rs
args=sys.argv[sys.argv.index('--')+1:];out=Path(args[0]);out.mkdir(parents=True,exist_ok=True);rig=bpy.data.objects[args[1]];frames=[float(a) for a in args[2:]]
scene=bpy.context.scene;cfg=json.loads((REPO/'art/hoplite/game_ready_r1/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset']);scene.cycles.device='CPU';scene.render.threads=2;scene.render.resolution_x=scene.render.resolution_y=420
floor=bpy.data.objects.get('Ground')
if floor:floor.hide_render=False
cam=bpy.data.objects.new('feet cam',bpy.data.cameras.new('feet cam'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=.75
def bend(side):
    fb=rig.pose.bones['foot_'+side];bb=rig.pose.bones['ball_'+side];fr=rig.data.bones['foot_'+side];br=rig.data.bones['ball_'+side]
    tp=fb.matrix.to_3x3().inverted()@(bb.matrix.to_3x3()@Vector((0,1,0)));tr=fr.matrix_local.to_3x3().inverted()@(br.matrix_local.to_3x3()@Vector((0,1,0)))
    up=fr.matrix_local.to_3x3().inverted()@Vector((0,0,1));lt=tr.cross(up).normalized();up=lt.cross(tr).normalized()
    return round(math.degrees(math.atan2(tp.dot(up),tp.dot(tr))),1),round(math.degrees(math.asin(max(-1,min(1,tp.dot(lt))))),1)
W=rig.matrix_world
for f in frames:
    scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
    c=sum((W@rig.pose.bones[b].head for b in ('foot_l','foot_r','ball_l','ball_r')),Vector())/4
    fwd=sum((W@rig.pose.bones[b].head for b in ('ball_l','ball_r')),Vector())/2-sum((W@rig.pose.bones[b].head for b in ('foot_l','foot_r')),Vector())/2;fwd.z=0
    if fwd.length<1e-3:fwd=Vector((0,-1,0))
    fwd.normalize();left=Vector((0,0,1)).cross(fwd).normalized()
    for name,d in (('side',left),('front',(fwd*.8+left*.6).normalized())):
        off=d*3+Vector((0,0,1.1));cam.location=c+off;cam.rotation_euler=(-off).to_track_quat('-Z','Y').to_euler()
        scene.render.filepath=str(out/f'{name}_{f:05.1f}.png');bpy.ops.render.render(write_still=True)
    print('## feet',f,'toe bend l/r (sagittal, sideways)',bend('l'),bend('r'),flush=True)
