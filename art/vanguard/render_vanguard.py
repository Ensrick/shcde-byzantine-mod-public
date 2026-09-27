"""Three carrier-timed attack reviews with game facings 1/3 and 3/4 views."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
ART=HERE.parent
sys.path.insert(0,str(ART/'tools'))
sys.path.insert(0,str(ART/'outfits'))
import anim_cookbook as ac
import gear_kit as gk
from outfit_common import backup

REVIEW=HERE/'review'
WORK=HERE/'_work'
REVIEW.mkdir(exist_ok=True)
WORK.mkdir(exist_ok=True)
scene=bpy.context.scene
root=bpy.data.objects['Shared_Humanoid_Height']
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
shield=bpy.data.objects['Vanguard_Kite_Shield']
sword=bpy.data.objects['Vanguard_Sword']
throw_jav=bpy.data.objects['Vanguard_Javelin_Throw']
left_a=bpy.data.objects['Vanguard_Javelin_Left_A']
left_b=bpy.data.objects['Vanguard_Javelin_Left_B']
left_c=bpy.data.objects['Vanguard_Javelin_Left_C']

scene.render.engine='BLENDER_WORKBENCH'
scene.render.film_transparent=False
scene.display.render_aa='8'
sh=scene.display.shading
sh.light='STUDIO';sh.color_type='TEXTURE'
sh.show_shadows=True;sh.show_cavity=False
sh.show_object_outline=False;sh.show_specular_highlight=True
scene.view_settings.view_transform='Standard'
scene.view_settings.look='None'
scene.world.color=(0.25,0.26,0.28)
ground=bpy.data.objects.get('Ground')
if ground:ground.hide_render=True

STATES={
 'throw':{'action':'Vanguard_Throw','phases':range(1,33),'keys':[1,6,12,19,20,23,32],
          'updates':3,'ortho':4.7,'labels':['ready','transfer','cock','draw','release','follow','recover']},
 'sword_thrust':{'action':'Vanguard_Sword_Thrust','phases':range(1,17),
                 'keys':[1,5,9,12,14,16],'updates':4,'ortho':3.1,
                 'labels':['guard','wind-up','drive','hit','recover','guard']},
 'sword_swing':{'action':'Vanguard_Sword_Swing','phases':range(17,33),
                'keys':[17,21,25,28,30,32],'updates':4,'ortho':3.1,
                'labels':['guard','wind-up','arc','hit','recover','guard']},
}
# `-- throw` renders only the named states (render_melee_b3.py renders the rebuilt sword attacks).
only=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if only:
    STATES={k:v for k,v in STATES.items() if k in only}
# With art/vanguard/gear/use_gear.py run first (the author's models), the throw is rendered in each
# javelin-count kit (gear/kits.py: all N javelins in the shield hand at phase 1, the thrown one in slot A).
vg=sys.modules.get('vanguard_gear')
if vg:
    import kits
THROW_KITS=[k for k,n in kits.KITS.items() if n] if vg else [None]
if vg and 'throw' in STATES:
    # the throw from and back to the idle's ready hold, the javelin in hand throughout (gear/kits.py)
    STATES['throw']['labels']=['ready','wind-up','cock','draw','release','follow','ready']


def gear(state,phase,kit=None):
    shield.hide_render=False
    left_b.hide_render=left_c.hide_render=False
    melee=state!='throw'
    sword.hide_render=not melee
    left_a.hide_render=not melee
    throw_jav.hide_render=melee or phase>=25
    if kit:
        kits.spares(kits.KITS[kit])
    bpy.context.view_layer.update()


def camera(view,ortho,ppm):
    root.rotation_euler.z=math.radians(90 if view=='g1' else 0)
    if view=='3q':
        cam=gk.three_quarter_camera(name='Vanguard_3Q')
        gk.aim_camera(cam,(0,-0.20,1.12),(2.7,5.0,-0.85),ortho)
    else:
        cam=gk.game_camera(name='Vanguard_Game')
        e=math.radians(30)
        gk.aim_camera(cam,(0,-0.20,1.12),(0,math.cos(e),-math.sin(e)),ortho)
    width=2*round(ortho*ppm/2)
    height=2*round(2.65*ppm/2)
    scene.camera=cam
    scene.render.resolution_x=width
    scene.render.resolution_y=height
    return cam,(width,height)


def movie(paths,size,name,updates):
    out=REVIEW/f'{name}_game_timing_40fps.mp4'
    backup(out)
    seq=bpy.data.scenes.new('Vanguard_'+name+'_Sequence')
    editor=seq.sequence_editor_create()
    t=1
    for loop in range(2):
        for path in paths:
            strip=editor.strips.new_image(f's{t}',path,channel=1,frame_start=t)
            strip.frame_final_duration=updates
            t+=updates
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
for name,spec in STATES.items():
    phases=list(spec['phases'])
    movie_paths=[]
    groups={}
    for kit in (THROW_KITS if name=='throw' else [None]):
        ac.play(rig,bpy.data.actions[spec['action']])
        if name=='throw':
            # the file keeps the idle's path on the javelin; the throw has its own
            ac.play(throw_jav,bpy.data.actions['Vanguard_Throw_Javelin_Path'])
        group=f'{name}_{kit}' if kit else name
        outdir=WORK/group
        outdir.mkdir(exist_ok=True)
        cam,size=camera('3q',spec['ortho'],145.0)
        for phase in phases:
            scene.frame_set(phase)
            gear(name,phase,kit)
            path=outdir/f'3q_{phase:02d}.png'
            backup(path)
            gk.render_png(cam,path,size)
            movie_paths.append(str(path))
        views={'3q':{str(p):str(outdir/f'3q_{p:02d}.png') for p in spec['keys']}}
        for view in ('g1','g3'):
            cam,_size=camera(view,spec['ortho'],57.37)
            views[view]={}
            for phase in spec['keys']:
                scene.frame_set(phase)
                gear(name,phase,kit)
                path=outdir/f'{view}_{phase:02d}.png'
                backup(path)
                gk.render_png(cam,path,_size)
                views[view][str(phase)]=str(path)
        groups[group]={'keys':spec['keys'],'labels':spec['labels'],'views':views,'kit':kit}
    movie_path,updates_total=movie(movie_paths,size,name,spec['updates'])
    for group,entry in groups.items():
        manifest[group]={**entry,'movie':movie_path,'movie_frames':updates_total,'fps':40,
                         'updates_per_phase':spec['updates']}
    print('REVIEW',name,movie_path,updates_total)

out=WORK/'review_manifest.json'
backup(out)
out.write_text(json.dumps(manifest,indent=2),encoding='utf8')
print('REVIEW_MANIFEST',out)
