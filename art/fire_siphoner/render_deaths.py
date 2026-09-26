"""One Fire Siphoner death sheet source and one exact-timed MP4 for three blocks."""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
import core_common as c
import gear_kit as gk

scene=c.bpy.context.scene
review=c.HERE/'review';work=c.HERE/'_work'/'deaths'
review.mkdir(exist_ok=True);work.mkdir(parents=True,exist_ok=True)
scene.render.engine='BLENDER_WORKBENCH'
scene.render.film_transparent=False;scene.display.render_aa='8'
sh=scene.display.shading
sh.light='STUDIO';sh.color_type='TEXTURE';sh.show_shadows=True
sh.show_cavity=False;sh.show_object_outline=False;sh.show_specular_highlight=True
scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
scene.world.color=(0.25,0.26,0.28)
ground=c.bpy.data.objects.get('Ground')
if ground:ground.hide_render=True


def camera(view,ortho=4.4,ppm=130.0):
    c.ROOT.rotation_euler.z=math.radians(90 if view=='g1' else 0)
    if view=='3q':
        cam=gk.three_quarter_camera(name='Fire_Death_3Q')
        gk.aim_camera(cam,(0,-0.20,0.82),(2.7,5.0,-0.85),ortho)
    else:
        cam=gk.game_camera(name='Fire_Death_Game')
        e=math.radians(30)
        gk.aim_camera(cam,(0,-0.20,0.82),(0,math.cos(e),-math.sin(e)),ortho)
    size=(2*round(ortho*ppm/2),2*round(3.0*ppm/2))
    scene.camera=cam
    scene.render.resolution_x,scene.render.resolution_y=size
    return cam,size


def movie(paths,counts,size):
    out=review/'deaths_game_timing_40fps.mp4';c.backup(out)
    seq=c.bpy.data.scenes.new('Fire_Deaths_Sequence')
    editor=seq.sequence_editor_create();t=1
    for path,n in zip(paths,counts):
        strip=editor.strips.new_image(f's{t}',path,channel=1,frame_start=t)
        strip.frame_final_duration=n;t+=n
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


def blood_at(frame):
    blood.hide_render=frame<18
    scale=0.45+0.11*max(0,frame-18)
    blood.scale=(scale,scale,scale)


report=json.loads((c.HERE/'deaths_report.json').read_text('utf8'))
prop=c.bpy.data.objects['Fire_Siphoner_Death_Siphon']
arrow=c.bpy.data.objects['Fire_Siphoner_Death_Arrow_Prop']
blood=c.bpy.data.objects['Fire_Siphoner_Death_Blood']
c.SIPHON.hide_render=True
keys=[1,3,5,8,12,16,20,24]
manifest={'state':'deaths','fps':40,'kinds':{}}
movie_paths=[];movie_counts=[]
for kind in ('arrow','back','forward'):
    spec=report['kinds'][kind]
    c.ac.play(c.RIG,c.bpy.data.actions[spec['action']])
    c.ac.play(prop,c.bpy.data.actions[spec['prop_action']])
    prop.hide_render=False;arrow.hide_render=kind!='arrow'
    blood.location=spec['blood_at']
    outdir=work/kind;outdir.mkdir(exist_ok=True)
    views={'3q':{},'g1':{},'g3':{}}
    cam,size=camera('3q')
    paths=[]
    for frame in range(1,25):
        scene.frame_set(frame);blood_at(frame)
        path=outdir/f'3q_{frame:02d}.png';c.backup(path)
        gk.render_png(cam,path,size);paths.append(str(path))
        if frame in keys:views['3q'][str(frame)]=str(path)
    for view in ('g1','g3'):
        cam,game_size=camera(view,ppm=57.37)
        for frame in keys:
            scene.frame_set(frame);blood_at(frame)
            path=outdir/f'{view}_{frame:02d}.png';c.backup(path)
            gk.render_png(cam,path,game_size);views[view][str(frame)]=str(path)
    movie_paths.extend(paths)
    movie_counts.extend([3]*23+[180])
    manifest['kinds'][kind]={'keys':keys,'views':views,'slots':spec['slots'],
                             'movie_frames':249,'release_phase':4,'land_phase':12}
mp4,frames=movie(movie_paths,movie_counts,size)
manifest['movie']=mp4;manifest['movie_frames']=frames
out=work/'review_manifest.json';c.backup(out)
out.write_text(json.dumps(manifest,indent=2),encoding='utf8')
print('REVIEW deaths',mp4,frames,out)
