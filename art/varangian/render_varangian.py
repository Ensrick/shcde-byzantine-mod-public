"""Carrier-timed Varangian loadout contact views and MP4s."""
import json
import math
import sys
from pathlib import Path

import bpy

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
danish=bpy.data.objects['Varangian_Danish_Axe']
sword=bpy.data.objects['Varangian_Sword']
hand_axe=bpy.data.objects['Varangian_One_Hand_Axe']
back=bpy.data.objects['Varangian_Shield_Back']
held=bpy.data.objects['Varangian_Shield_Held']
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

order0=[1,2,3,4,4,5,6,7,8,9,9,9,10,11,12]
order1=[1,2,3,4,5,6,7,7,7,8,9,10,11,12]
states={
 'danish_axe':{'action':'Varangian_Danish_Axe_Chop','ortho':4.45,
               'labels':['guard','step','raise','contact','follow','guard']},
 'sword_shield':{'action':'Varangian_Sword_Shield_Thrust','ortho':3.65,
                 'labels':['guard','draw','aim','contact','follow','guard']},
 'one_hand_axe':{'action':'Varangian_One_Hand_Axe_Swing','ortho':3.65,
                 'labels':['guard','wind up','arc','contact','follow','guard']}}
keys=[1,3,5,7,9,12]


def gear(state):
    danish.hide_render=state!='danish_axe'
    sword.hide_render=state!='sword_shield'
    hand_axe.hide_render=state!='one_hand_axe'
    back.hide_render=state!='danish_axe'
    held.hide_render=state=='danish_axe'
    bpy.context.view_layer.update()


def camera(view,ortho,ppm):
    root.rotation_euler.z=math.radians(90 if view=='g1' else 0)
    if view=='3q':
        cam=gk.three_quarter_camera(name='Varangian_3Q')
        gk.aim_camera(cam,(0,-.20,1.19),(2.7,5.0,-.85),ortho)
    else:
        cam=gk.game_camera(name='Varangian_Game')
        e=math.radians(30)
        gk.aim_camera(cam,(0,-.20,1.19),(0,math.cos(e),-math.sin(e)),ortho)
    size=(2*round(ortho*ppm/2),2*round(2.75*ppm/2))
    scene.camera=cam
    scene.render.resolution_x,scene.render.resolution_y=size
    return cam,size


def movie(paths,size,name):
    out=REVIEW/f'{name}_game_timing_40fps.mp4';backup(out)
    seq=bpy.data.scenes.new('Varangian_'+name+'_Sequence')
    editor=seq.sequence_editor_create();t=1
    for loop in range(2):
        for phase in order0+order1:
            strip=editor.strips.new_image(f's{t}',paths[phase],channel=1,frame_start=t)
            strip.frame_final_duration=3;t+=3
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
    ac.play(rig,bpy.data.actions[spec['action']]);gear(name)
    work=WORK/name;work.mkdir(exist_ok=True)
    cam,size=camera('3q',spec['ortho'],145.0)
    paths={}
    for phase in range(1,13):
        scene.frame_set(phase)
        path=work/f'3q_{phase:02d}.png';backup(path)
        gk.render_png(cam,path,size);paths[phase]=str(path)
    views={'3q':{str(p):paths[p] for p in keys}}
    for view in ('g1','g3'):
        cam,game_size=camera(view,spec['ortho'],57.37)
        views[view]={}
        for phase in keys:
            scene.frame_set(phase)
            path=work/f'{view}_{phase:02d}.png';backup(path)
            gk.render_png(cam,path,game_size)
            views[view][str(phase)]=str(path)
    path,frames=movie(paths,size,name)
    manifest[name]={'keys':keys,'labels':spec['labels'],'views':views,
                    'movie':path,'movie_frames':frames,'fps':40,
                    'carrier_variant0_order':order0,
                    'carrier_variant1_order':order1,'updates_per_entry':3}
    print('REVIEW',name,path,frames)
out=WORK/'review_manifest.json';backup(out)
out.write_text(json.dumps(manifest,indent=2),encoding='utf8')

ac.play(rig,bpy.data.actions['Varangian_Danish_Axe_Chop'])
scene.frame_set(7);gear('danish_axe');root.rotation_euler.z=0
hands={}
for side,direction in (('right',(2.4,3.0,-.3)),('left',(-2.4,3.0,-.3))):
    point=rig.matrix_world @ rig.pose.bones['hand_'+('r' if side=='right' else 'l')].head
    cam=gk.three_quarter_camera(name='Varangian_Hand_'+side)
    gk.aim_camera(cam,point,direction,.63)
    path=WORK/f'hand_{side}.png';backup(path)
    gk.render_png(cam,path,(420,420));hands[side]=str(path)
out=WORK/'hand_views.json';backup(out)
out.write_text(json.dumps(hands,indent=2),encoding='utf8')
print('REVIEW_MANIFEST',WORK/'review_manifest.json')
