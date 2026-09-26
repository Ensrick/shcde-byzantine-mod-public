"""Render one Fire Siphoner core item from its saved action at carrier timing."""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
import core_common as c
import gear_kit as gk

state = sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'walk'
assert state in ('walk','alert','melee')
scene = c.bpy.context.scene
review = c.HERE/'review'
work = c.HERE/'_work'/state
review.mkdir(exist_ok=True)
work.mkdir(parents=True,exist_ok=True)
scene.render.engine='BLENDER_WORKBENCH'
scene.render.film_transparent=False
scene.display.render_aa='8'
sh=scene.display.shading
sh.light='STUDIO';sh.color_type='TEXTURE'
sh.show_shadows=True;sh.show_cavity=False
sh.show_object_outline=False;sh.show_specular_highlight=True
scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
scene.world.color=(0.25,0.26,0.28)
ground=c.bpy.data.objects.get('Ground')
if ground:ground.hide_render=True


def camera(view,ortho,ppm):
    c.ROOT.rotation_euler.z=math.radians(90 if view=='g1' else 0)
    if view=='3q':
        cam=gk.three_quarter_camera(name='Fire_Core_3Q')
        gk.aim_camera(cam,(0,-0.20,1.10),(2.7,5.0,-0.85),ortho)
    else:
        cam=gk.game_camera(name='Fire_Core_Game')
        e=math.radians(30)
        gk.aim_camera(cam,(0,-0.20,1.10),(0,math.cos(e),-math.sin(e)),ortho)
    size=(2*round(ortho*ppm/2),2*round(2.65*ppm/2))
    scene.camera=cam
    scene.render.resolution_x,scene.render.resolution_y=size
    return cam,size


def movie(paths,counts,size):
    out=review/f'{state}_game_timing_40fps.mp4';c.backup(out)
    seq=c.bpy.data.scenes.new('Fire_'+state+'_Sequence')
    editor=seq.sequence_editor_create();t=1
    for path,n in zip(paths,counts):
        strip=editor.strips.new_image(f's{t}',path,channel=1,frame_start=t)
        strip.frame_final_duration=n;t+=n
    r=seq.render
    r.resolution_x,r.resolution_y,r.resolution_percentage=size[0],size[1],100
    r.fps,r.fps_base=40,1.0
    r.use_sequencer,r.use_compositing=True,False
    r.image_settings.file_format='FFMPEG'
    r.ffmpeg.format,r.ffmpeg.codec='MPEG4','H264'
    r.ffmpeg.constant_rate_factor,r.ffmpeg.ffmpeg_preset='HIGH','GOOD'
    seq.frame_start,seq.frame_end=1,t-1
    r.filepath=str(out)
    c.bpy.ops.render.render(animation=True,scene=seq.name)
    c.bpy.data.scenes.remove(seq)
    clip=c.bpy.data.movieclips.load(str(out))
    assert clip.frame_duration==t-1 and tuple(clip.size)==size
    c.bpy.data.movieclips.remove(clip)
    return str(out),t-1


name={'walk':'Fire_Siphoner_Walk','alert':'Fire_Siphoner_Alert',
      'melee':'Fire_Siphoner_Melee'}[state]
keys=([1,7,13,19,25,31] if state=='walk' else
      [1,4,7,10,13,16] if state=='alert' else [1,3,5,7,12,20,32])
last_frame=16 if state=='alert' else 32
c.ac.play(c.RIG,c.bpy.data.actions[name])
views={'3q':{},'g1':{},'g3':{}}
cam,size=camera('3q',4.1,130.0)
paths=[]
for frame in range(1,last_frame+1):
    scene.frame_set(frame)
    path=work/f'3q_{frame:02d}.png';c.backup(path)
    gk.render_png(cam,path,size);paths.append(str(path))
    if frame in keys:views['3q'][str(frame)]=str(path)
for view in ('g1','g3'):
    cam,game_size=camera(view,4.1,57.37)
    for frame in keys:
        scene.frame_set(frame)
        path=work/f'{view}_{frame:02d}.png';c.backup(path)
        gk.render_png(cam,path,game_size);views[view][str(frame)]=str(path)
if state=='walk':
    counts=[2 if i%2==1 else 1 for i in range(1,33)]
    movie_paths,movie_counts=paths*2,counts*2
    carrier={'updates_primary':2,'updates_x':1,'fps':40,
             'cadence_note':'3 updates per native walk phase inferred offline'}
elif state=='melee':
    movie_paths=paths*2
    movie_counts=[3]*64
    carrier={'melee_updates_per_phase':3,'building_updates_per_phase':4,
             'first_hit_sound_phase':5,'fps':40,
             'note':'Two melee passes; building state uses these same poses at four updates each'}
else:
    # Signed-byte tables at RVA 0x330780 and 0x330698, including their holds
    # and backward steps. Every entry lasts four native updates.
    even=[1,1,1,1,2,3,4,5,6,7,8,9,9,8,8,9,9,8,8,9,9,10,10,10,
          9,9,8,8,9,9,10,10,11,12,13,14,15,16,15,14,13,12,11,10,
          10,9,9,9,8,8,9,9,10,10,9,9,8,8,7,6,5,4,3,2,1,1,1,1,1,1,1,1]
    odd=[1,1,1,1,1,1,1,2,3,4,5,6,7,8,9,9,9,9,9,9,9,9,9,9,
         10,11,12,13,14,15,16]
    assert len(even)==72 and len(odd)==31
    movie_paths=[paths[p-1] for p in even+odd]
    movie_counts=[4]*len(movie_paths)
    carrier={'even_table':even,'odd_table':odd,'updates_per_entry':4,
             'even_updates':288,'odd_updates':124,'fps':40}
mp4,frames=movie(movie_paths,movie_counts,size)
manifest={'state':state,'action':name,'keys':keys,'views':views,
          'carrier':carrier,
          'movie':mp4,'movie_frames':frames}
out=work/'review_manifest.json';c.backup(out)
out.write_text(json.dumps(manifest,indent=2),encoding='utf8')
print('REVIEW',state,mp4,frames,out)
