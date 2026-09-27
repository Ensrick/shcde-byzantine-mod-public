"""Render all Archer death blocks and the opposite-facing ladder fall."""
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
report=json.loads((c.HERE/'deaths_report.json').read_text('utf8'))
scene.render.engine='BLENDER_WORKBENCH';scene.render.film_transparent=False
scene.display.render_aa='8'
sh=scene.display.shading
sh.light='STUDIO';sh.color_type='TEXTURE';sh.show_shadows=True
sh.show_cavity=False;sh.show_object_outline=False;sh.show_specular_highlight=True
scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
scene.world.color=(.25,.26,.28)
ground=c.bpy.data.objects.get('Ground')
if ground:ground.hide_render=True
bow=c.bpy.data.objects['Sentinel_Death_Bow']
string=c.bpy.data.objects['Sentinel_Death_Bowstring']
arrow=c.bpy.data.objects['Sentinel_Death_Arrow']
blood=c.bpy.data.objects['Sentinel_Death_Blood']
for obj in (c.BOW_ORIGINAL,c.STRING_ORIGINAL,c.BOW,c.STRING,c.HELD,c.AXE,c.ARROW):obj.hide_render=True
c.BACK.hide_render=False;c.QUIVER.hide_render=False
bow.hide_render=string.hide_render=False
sys.path.insert(0,str(c.HERE/'gear'))
import sentinel_gear as sg  # the author's bow, arrows, axe and the helmet's steel (gear/NOTES.md); render-time only
sg.dress()


def camera(view,kind,ortho,ppm):
    turn=90 if view=='g1' else 0
    if view!='3q' and kind=='ladder':turn+=180
    c.ROOT.rotation_euler.z=math.radians(turn)
    if view=='3q':
        cam=gk.three_quarter_camera(name='Sentinel_Death_3Q')
        gk.aim_camera(cam,(0,-.19,1.05),(2.7,5,-.85),ortho)
    else:
        cam=gk.game_camera(name='Sentinel_Death_Game')
        e=math.radians(30)
        gk.aim_camera(cam,(0,-.19,1.05),(0,math.cos(e),-math.sin(e)),ortho)
    size=(2*round(ortho*ppm/2),2*round(2.90*ppm/2))
    scene.camera=cam;scene.render.resolution_x,scene.render.resolution_y=size
    return cam,size


def set_phase(kind,phase,spec):
    scene.frame_set(phase)
    arrow.hide_render=kind!='arrow'
    blood.hide_render=kind=='ladder' or phase<(8 if kind=='ladder' else 22)
    blood.location=spec['blood_at']
    blood.scale=(.55+.225*max(0,phase-22),)*3 if kind!='ladder' else (1,1,1)
    c.bpy.context.view_layer.update()


movie_paths=[];movie_counts=[]
manifest={'state':'deaths','fps':40,'kinds':{}}
for kind in ('arrow','forward','back','ladder'):
    spec=report['kinds'][kind]
    c.ac.play(c.RIG,c.bpy.data.actions[spec['action']])
    c.ac.play(bow,c.bpy.data.actions[spec['bow_action']])
    outdir=work/kind;outdir.mkdir(exist_ok=True)
    keys=[1,4,8,15,24] if kind!='ladder' else [1,2,4,6,8]
    views={'3q':{},'g1':{},'g3':{}}
    cam,size=camera('3q',kind,4.5,130.0)
    allpaths=[]
    for phase in range(1,spec['phases']+1):
        set_phase(kind,phase,spec)
        path=outdir/f'3q_{phase:02d}.png';c.backup(path)
        gk.render_png(cam,path,size);allpaths.append(str(path))
        if phase in keys:views['3q'][str(phase)]=str(path)
    for view in ('g1','g3'):
        cam,game_size=camera(view,kind,4.5,57.37)
        for phase in keys:
            set_phase(kind,phase,spec)
            path=outdir/f'{view}_{phase:02d}.png';c.backup(path)
            gk.render_png(cam,path,game_size);views[view][str(phase)]=str(path)
    if kind=='ladder':
        for path in allpaths:
            movie_paths.append(path);movie_counts.append(2)
        movie_paths.append(allpaths[-1]);movie_counts.append(240)
    else:
        for phase,path in enumerate(allpaths,1):
            movie_paths.append(path);movie_counts.append(12 if phase==24 else 3)
    manifest['kinds'][kind]={'keys':keys,'views':views,'slots':spec['slots'],
                             'release_phase':spec['release_phase'],'land_phase':spec['land_phase']}

out=review/'deaths_game_timing_40fps.mp4';c.backup(out)
seq=c.bpy.data.scenes.new('Sentinel_Deaths_Sequence');ed=seq.sequence_editor_create();t=1
for path,count in zip(movie_paths,movie_counts):
    strip=ed.strips.new_image(f's{t}',path,channel=1,frame_start=t)
    strip.frame_final_duration=count;t+=count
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
manifest['movie']=str(out);manifest['movie_frames']=t-1
mpath=work/'review_manifest.json';c.backup(mpath);mpath.write_text(json.dumps(manifest,indent=2),encoding='utf8')
print('REVIEW deaths',out,t-1,mpath)
