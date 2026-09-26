"""Render the three Archer carrier beats at native game timing."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
ART=HERE.parent
sys.path[:0]=[str(ART/'tools'),str(ART/'outfits')]
import anim_cookbook as ac
import gear_kit as gk
from outfit_common import backup

REVIEW=HERE/'review';WORK=HERE/'_work'
REVIEW.mkdir(exist_ok=True);WORK.mkdir(exist_ok=True)
scene=bpy.context.scene
root=bpy.data.objects['Shared_Humanoid_Height']
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
bow=bpy.data.objects['Sentinel_Bow']
string=bpy.data.objects['Sentinel_Bowstring']
arrow=bpy.data.objects['Sentinel_Arrow']
back=bpy.data.objects['Sentinel_Shield_Back']
held=bpy.data.objects['Sentinel_Shield_Held']
axe=bpy.data.objects['Sentinel_Hand_Axe']
scene.render.engine='BLENDER_WORKBENCH'
scene.render.film_transparent=False
scene.display.render_aa='8'
sh=scene.display.shading
sh.light='STUDIO';sh.color_type='TEXTURE'
sh.show_shadows=True;sh.show_cavity=False
sh.show_object_outline=False;sh.show_specular_highlight=True
scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
scene.world.color=(.25,.26,.28)
ground=bpy.data.objects.get('Ground')
if ground:ground.hide_render=True

draw=[1]*4+[2]*3+[p for p in range(3,9) for _ in range(2)]
release=[1]+[2]*2+[3]*3+[4]*4+[5]*5+[6,7]+[8]*6
assert len(draw)==19 and len(release)==23
states={
  'shoot':{'action':'Sentinel_Shoot_Level',
           'order':draw+[9]+[9+p for p in release],
           'keys':[1,3,6,8,9,14,15,17],
           'labels':['ready','nock','draw','full draw','aim','hold','release','return'],
           'ortho':3.7,'updates':3},
  'melee_stab':{'action':'Sentinel_Melee',
                'order':[1,2,3,4,5,6,6,6,5,4,3,2],
                'keys':[1,2,3,4,5,6],
                'labels':['guard','wind up','step','drive','contact','follow'],
                'ortho':3.4,'updates':4},
  'melee_swing':{'action':'Sentinel_Melee',
                 'order':[1,10,11,12,11,10],
                 'keys':[1,10,11,12],
                 'labels':['guard','cock','contact','follow'],
                 'ortho':3.4,'updates':4}}


def gear(state,phase):
    ranged=state=='shoot'
    bow.hide_render=string.hide_render=back.hide_render=not ranged
    held.hide_render=axe.hide_render=ranged
    # Release phase 6 is global phase 15. The game's projectile takes over.
    arrow.hide_render=not ranged or phase>=15
    bpy.context.view_layer.update()


def camera(view,ortho,ppm):
    root.rotation_euler.z=math.radians(90 if view=='g1' else 0)
    if view=='3q':
        cam=gk.three_quarter_camera(name='Sentinel_3Q')
        gk.aim_camera(cam,(0,-.18,1.10),(2.7,5.0,-.85),ortho)
    else:
        cam=gk.game_camera(name='Sentinel_Game')
        e=math.radians(30)
        gk.aim_camera(cam,(0,-.18,1.10),(0,math.cos(e),-math.sin(e)),ortho)
    size=(2*round(ortho*ppm/2),2*round(2.65*ppm/2))
    scene.camera=cam
    scene.render.resolution_x,scene.render.resolution_y=size
    return cam,size


def movie(paths,size,name,order,updates):
    out=REVIEW/f'{name}_game_timing_40fps.mp4';backup(out)
    seq=bpy.data.scenes.new('Sentinel_'+name+'_Sequence')
    ed=seq.sequence_editor_create();t=1
    for loop in range(2):
        for phase in order:
            strip=ed.strips.new_image(f's{t}',paths[phase],channel=1,frame_start=t)
            strip.frame_final_duration=updates;t+=updates
    r=seq.render
    r.resolution_x,r.resolution_y,r.resolution_percentage=size[0],size[1],100
    r.fps,r.fps_base=40,1.0
    r.use_sequencer,r.use_compositing=True,False
    r.image_settings.file_format='FFMPEG'
    r.ffmpeg.format,r.ffmpeg.codec='MPEG4','H264'
    r.ffmpeg.constant_rate_factor,r.ffmpeg.ffmpeg_preset='HIGH','GOOD'
    seq.frame_start,seq.frame_end=1,t-1;r.filepath=str(out)
    bpy.ops.render.render(animation=True,scene=seq.name)
    bpy.data.scenes.remove(seq)
    clip=bpy.data.movieclips.load(str(out))
    assert clip.frame_duration==t-1 and tuple(clip.size)==size
    bpy.data.movieclips.remove(clip)
    return str(out),t-1


manifest={}
for name,spec in states.items():
    phases=sorted(set(spec['order']))
    ac.play(rig,bpy.data.actions[spec['action']])
    outdir=WORK/name;outdir.mkdir(exist_ok=True)
    cam,size=camera('3q',spec['ortho'],145.0)
    paths={}
    for phase in phases:
        scene.frame_set(phase);gear(name,phase)
        path=outdir/f'3q_{phase:02d}.png';backup(path)
        gk.render_png(cam,path,size);paths[phase]=str(path)
    views={'3q':{str(p):paths[p] for p in spec['keys']}}
    for view in ('g1','g3'):
        cam,game_size=camera(view,spec['ortho'],57.37)
        views[view]={}
        for phase in spec['keys']:
            scene.frame_set(phase);gear(name,phase)
            path=outdir/f'{view}_{phase:02d}.png';backup(path)
            gk.render_png(cam,path,game_size)
            views[view][str(phase)]=str(path)
    path,frames=movie(paths,size,name,spec['order'],spec['updates'])
    manifest[name]={'keys':spec['keys'],'labels':spec['labels'],'views':views,
                    'movie':path,'movie_frames':frames,'fps':40,
                    'carrier_order':spec['order'],'updates_per_entry':spec['updates']}
    print('REVIEW',name,path,frames)
out=WORK/'review_manifest.json';backup(out)
out.write_text(json.dumps(manifest,indent=2),encoding='utf8')

# One new bow grip, inspected at full draw from both sides.
ac.play(rig,bpy.data.actions['Sentinel_Shoot_Level'])
scene.frame_set(8);gear('shoot',8);root.rotation_euler.z=0
hand_images={}
for side,direction in (('bow',(-2.4,3.0,-.3)),('arrow',(2.4,3.0,-.3))):
    point=rig.matrix_world @ rig.pose.bones['hand_l' if side=='bow' else 'hand_r'].head
    cam=gk.three_quarter_camera(name='Sentinel_Hand_'+side)
    gk.aim_camera(cam,point,direction,.58)
    path=WORK/f'hand_{side}.png';backup(path)
    gk.render_png(cam,path,(420,420));hand_images[side]=str(path)
out=WORK/'hand_views.json';backup(out)
out.write_text(json.dumps(hand_images,indent=2),encoding='utf8')
print('REVIEW_MANIFEST',WORK/'review_manifest.json')
