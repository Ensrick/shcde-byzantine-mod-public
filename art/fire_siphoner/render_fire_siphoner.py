"""Carrier-timed rest and aim reviews at game facings and three-quarter."""
import json
import math
import sys
from pathlib import Path

import bpy

HERE=Path(__file__).resolve().parent
ART=HERE.parent
sys.path.insert(0,str(ART/'tools'))
sys.path.insert(0,str(ART/'outfits'))
import anim_cookbook as ac
import gear_kit as gk
from outfit_common import backup

REVIEW=HERE/'review';WORK=HERE/'_work'
REVIEW.mkdir(exist_ok=True);WORK.mkdir(exist_ok=True)
scene=bpy.context.scene
root=bpy.data.objects['Shared_Humanoid_Height']
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
scene.render.engine='BLENDER_WORKBENCH'
scene.render.film_transparent=False
scene.display.render_aa='8'
sh=scene.display.shading
sh.light='STUDIO';sh.color_type='TEXTURE'
sh.show_shadows=True;sh.show_cavity=False
sh.show_object_outline=False;sh.show_specular_highlight=True
scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
scene.world.color=(0.25,0.26,0.28)
ground=bpy.data.objects.get('Ground')
if ground:ground.hide_render=True

states={
 'rest':{'action':'Fire_Siphoner_Rest','phases':list(range(16,41)),
         'keys':[16,20,24,28,34,40],
         'labels':['rest','settle','weight shift','hold','relax','loop'],
         'durations':[4]*25,'ortho':3.7},
 'aim':{'action':'Fire_Siphoner_Aim','phases':list(range(1,33)),
        'keys':[1,2,8,17,19,25,32],
        'labels':['carry','prepare','raise','sight','release beat','recover','carry'],
        'durations':[7]*2+[2]*15+[3]*14+[57],
        'ortho':4.2},
}
if '--aim-only' in sys.argv:
    states={'aim':states['aim']}


def camera(view,ortho,ppm):
    root.rotation_euler.z=math.radians(90 if view=='g1' else 0)
    if view=='3q':
        cam=gk.three_quarter_camera(name='Fire_3Q')
        gk.aim_camera(cam,(0,-0.20,1.10),(2.7,5.0,-0.85),ortho)
    else:
        cam=gk.game_camera(name='Fire_Game')
        a=math.radians(30)
        gk.aim_camera(cam,(0,-0.20,1.10),(0,math.cos(a),-math.sin(a)),ortho)
    size=(2*round(ortho*ppm/2),2*round(2.65*ppm/2))
    scene.camera=cam
    scene.render.resolution_x,scene.render.resolution_y=size
    return cam,size


def movie(paths,durations,size,name):
    out=REVIEW/f'{name}_game_timing_40fps.mp4';backup(out)
    seq=bpy.data.scenes.new('Fire_'+name+'_Sequence')
    editor=seq.sequence_editor_create();t=1
    for loop in range(2):
        for path,duration in zip(paths,durations):
            strip=editor.strips.new_image(f's{t}',path,channel=1,frame_start=t)
            strip.frame_final_duration=duration
            t+=duration
    r=seq.render
    r.resolution_x,r.resolution_y,r.resolution_percentage=size[0],size[1],100
    r.fps,r.fps_base=40,1.0
    r.use_sequencer,r.use_compositing=True,False
    r.image_settings.file_format='FFMPEG'
    r.ffmpeg.format,r.ffmpeg.codec='MPEG4','H264'
    r.ffmpeg.constant_rate_factor,r.ffmpeg.ffmpeg_preset='HIGH','GOOD'
    seq.frame_start,seq.frame_end=1,t-1
    r.filepath=str(out)
    bpy.ops.render.render(animation=True,scene=seq.name)
    bpy.data.scenes.remove(seq)
    clip=bpy.data.movieclips.load(str(out))
    assert clip.frame_duration==t-1 and tuple(clip.size)==size
    bpy.data.movieclips.remove(clip)
    return str(out),t-1


manifest={}
for name,spec in states.items():
    phases=spec['phases']
    assert len(phases)==len(spec['durations'])
    ac.play(rig,bpy.data.actions[spec['action']])
    outdir=WORK/name;outdir.mkdir(exist_ok=True)
    cam,size=camera('3q',spec['ortho'],145.0)
    paths=[]
    for phase in phases:
        scene.frame_set(phase)
        path=outdir/f'3q_{phase:02d}.png';backup(path)
        gk.render_png(cam,path,size)
        paths.append(str(path))
    views={'3q':{str(p):str(outdir/f'3q_{p:02d}.png') for p in spec['keys']}}
    for view in ('g1','g3'):
        cam,game_size=camera(view,spec['ortho'],57.37)
        views[view]={}
        for phase in spec['keys']:
            scene.frame_set(phase)
            path=outdir/f'{view}_{phase:02d}.png';backup(path)
            gk.render_png(cam,path,game_size)
            views[view][str(phase)]=str(path)
    movie_path,frames=movie(paths,spec['durations'],size,name)
    manifest[name]={'keys':spec['keys'],'labels':spec['labels'],'views':views,
                    'movie':movie_path,'movie_frames':frames,'fps':40,
                    'carrier_durations':spec['durations']}
    print('REVIEW',name,movie_path,frames)

path=WORK/'review_manifest.json';backup(path)
path.write_text(json.dumps(manifest,indent=2),encoding='utf8')
print('REVIEW_MANIFEST',path)

# This is a new two-hand grip: keep one tight check of both gloves at rest
# and at the release beat, rather than another general review page.
hand_work=WORK/'hands';hand_work.mkdir(exist_ok=True)
root.rotation_euler.z=0
hand_views={}
for name,phase in (('rest',16),('aim',19)):
    action='Fire_Siphoner_Rest' if name=='rest' else 'Fire_Siphoner_Aim'
    ac.play(rig,bpy.data.actions[action])
    scene.frame_set(phase)
    hand_views[name]={}
    for side,direction in (('r',(2.5,3.0,-0.4)),('l',(2.5,-3.0,-0.4))):
        pivot=rig.matrix_world @ rig.pose.bones['hand_'+side].head
        cam=gk.three_quarter_camera(name='Fire_Hand_'+side)
        gk.aim_camera(cam,pivot,direction,0.54)
        image=hand_work/f'{name}_{side}.png';backup(image)
        gk.render_png(cam,image,(420,420))
        hand_views[name][side]=str(image)
hands_path=WORK/'hand_views.json';backup(hands_path)
hands_path.write_text(json.dumps(hand_views,indent=2),encoding='utf8')
print('REVIEW_HANDS',hands_path)
