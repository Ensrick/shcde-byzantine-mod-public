"""One Sentinel core-state review at Archer carrier timing."""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
import core_common as c
import gear_kit as gk

state=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'walk'
assert state in ('walk','run')
scene=c.bpy.context.scene
review=c.HERE/'review'; work=c.HERE/'_work'/state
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
c.gear_core(low=True)
sys.path.insert(0,str(c.HERE/'gear'))
import sentinel_gear as sg  # the author's bow, arrows, axe and the helmet's steel (gear/NOTES.md); render-time only
sg.dress()
c.ac.play(c.RIG,c.bpy.data.actions['Sentinel_'+state.capitalize()])


def camera(view,ortho,ppm):
    c.ROOT.rotation_euler.z=math.radians(90 if view=='g1' else 0)
    if view=='3q':
        cam=gk.three_quarter_camera(name='Sentinel_Core_3Q')
        gk.aim_camera(cam,(0,-.20,1.10),(-2.7,5,-.85),ortho)
    else:
        cam=gk.game_camera(name='Sentinel_Core_Game')
        e=math.radians(30)
        gk.aim_camera(cam,(0,-.20,1.10),(0,math.cos(e),-math.sin(e)),ortho)
    size=(2*round(ortho*ppm/2),2*round(2.65*ppm/2))
    scene.camera=cam;scene.render.resolution_x,scene.render.resolution_y=size
    return cam,size


def movie(paths,size):
    out=review/f'{state}_game_timing_40fps.mp4';c.backup(out)
    seq=c.bpy.data.scenes.new('Sentinel_'+state+'_Sequence')
    ed=seq.sequence_editor_create();t=1
    holds=(1,1) if state=='walk' else (2,1)
    for loop in range(2):
        for frame,path in enumerate(paths,1):
            strip=ed.strips.new_image(f's{t}',path,channel=1,frame_start=t)
            strip.frame_final_duration=holds[(frame-1)%2];t+=strip.frame_final_duration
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
    return str(out),t-1


keys=[1,7,13,19,25,31]
views={'3q':{},'g1':{},'g3':{}}
cam,size=camera('3q',4.1,130.0)
allpaths=[]
for frame in range(1,33):
    scene.frame_set(frame)
    path=work/f'3q_{frame:02d}.png';c.backup(path)
    gk.render_png(cam,path,size);allpaths.append(str(path))
    if frame in keys:views['3q'][str(frame)]=str(path)
for view in ('g1','g3'):
    cam,game_size=camera(view,4.1,57.37)
    for frame in keys:
        scene.frame_set(frame)
        path=work/f'{view}_{frame:02d}.png';c.backup(path)
        gk.render_png(cam,path,game_size);views[view][str(frame)]=str(path)
movie_path,frames=movie(allpaths,size)
manifest={'state':state,'keys':keys,'views':views,'fps':40,'movie':movie_path,
          'movie_frames':frames,'updates_primary_x':[1,1] if state=='walk' else [2,1]}
out=work/'review_manifest.json';c.backup(out);out.write_text(json.dumps(manifest,indent=2),encoding='utf8')
print('REVIEW',state,movie_path,frames,out)
