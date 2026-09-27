"""Render the shared Archer idle block under alert and rest playback tables."""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
import core_common as c
import gear_kit as gk

scene=c.bpy.context.scene
review=c.HERE/'review';work=c.HERE/'_work'/'idle'
review.mkdir(exist_ok=True);work.mkdir(parents=True,exist_ok=True)
scene.render.engine='BLENDER_WORKBENCH';scene.render.film_transparent=False
scene.display.render_aa='8'
sh=scene.display.shading
sh.light='STUDIO';sh.color_type='TEXTURE';sh.show_shadows=True
sh.show_cavity=False;sh.show_object_outline=False;sh.show_specular_highlight=True
scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
scene.world.color=(.25,.26,.28)
ground=c.bpy.data.objects.get('Ground')
if ground:ground.hide_render=True
c.gear_core();c.ac.play(c.RIG,c.bpy.data.actions['Sentinel_Idle_Shared'])
sys.path.insert(0,str(c.HERE/'gear'))
import sentinel_gear as sg  # the author's bow, arrows, axe and the helmet's steel (gear/NOTES.md); render-time only
sg.dress()


def camera(view,ortho,ppm):
    c.ROOT.rotation_euler.z=math.radians(90 if view=='g1' else 0)
    if view=='3q':
        cam=gk.three_quarter_camera(name='Sentinel_Idle_3Q')
        gk.aim_camera(cam,(0,-.20,1.10),(2.7,5,-.85),ortho)
    else:
        cam=gk.game_camera(name='Sentinel_Idle_Game')
        e=math.radians(30)
        gk.aim_camera(cam,(0,-.20,1.10),(0,math.cos(e),-math.sin(e)),ortho)
    size=(2*round(ortho*ppm/2),2*round(2.65*ppm/2))
    scene.camera=cam;scene.render.resolution_x,scene.render.resolution_y=size
    return cam,size


keys=[1,4,8,12,16];views={'3q':{},'g1':{},'g3':{}}
cam,size=camera('3q',4.1,130.0)
allpaths={}
for phase in range(1,17):
    scene.frame_set(phase)
    path=work/f'3q_{phase:02d}.png';c.backup(path)
    gk.render_png(cam,path,size);allpaths[phase]=str(path)
    if phase in keys:views['3q'][str(phase)]=str(path)
for view in ('g1','g3'):
    cam,game_size=camera(view,4.1,57.37)
    for phase in keys:
        scene.frame_set(phase)
        path=work/f'{view}_{phase:02d}.png';c.backup(path)
        gk.render_png(cam,path,game_size);views[view][str(phase)]=str(path)

# Both states request the same front-facing art block. The rest table below
# represents its 110-entry long phase-1 hold, while preserving the measured
# delay and 1..16..1 gesture. The exact table variant is unresolved offline.
alert=list(range(1,17))+list(range(16,0,-1))+[1,1]
rest=[1]*79+list(range(1,17))+list(range(15,0,-1))
assert len(alert)==34 and len(rest)==110
out=review/'idle_game_timing_40fps.mp4';c.backup(out)
seq=c.bpy.data.scenes.new('Sentinel_Idle_Sequence');ed=seq.sequence_editor_create();t=1
for table,hold in ((alert,6),(rest,5)):
    for phase in table:
        strip=ed.strips.new_image(f's{t}',allpaths[phase],channel=1,frame_start=t)
        strip.frame_final_duration=hold;t+=hold
r=seq.render
r.resolution_x,r.resolution_y,r.resolution_percentage=size[0],size[1],100
r.fps,r.fps_base=40,1.0;r.use_sequencer,r.use_compositing=True,False
r.image_settings.file_format='FFMPEG'
r.ffmpeg.format,r.ffmpeg.codec='MPEG4','H264'
r.ffmpeg.constant_rate_factor,r.ffmpeg.ffmpeg_preset='HIGH','GOOD'
seq.frame_start,seq.frame_end=1,t-1;r.filepath=str(out)
c.bpy.ops.render.render(animation=True,scene=seq.name)
c.bpy.data.scenes.remove(seq)
clip=c.bpy.data.movieclips.load(str(out))
assert clip.frame_duration==t-1 and tuple(clip.size)==size
c.bpy.data.movieclips.remove(clip)
manifest={'state':'idle','keys':keys,'views':views,'movie':str(out),'movie_frames':t-1,
          'fps':40,'alert_even_order':alert,'alert_updates_per_entry':6,
          'rest_representative_order':rest,'rest_updates_per_entry':5}
mpath=work/'review_manifest.json';c.backup(mpath);mpath.write_text(json.dumps(manifest,indent=2),encoding='utf8')
print('REVIEW idle',out,t-1,mpath)
