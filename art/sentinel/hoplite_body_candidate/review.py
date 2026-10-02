import argparse,math,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils import Vector
import render_sprites as rs,anim_cookbook as ac
import unit_sentinel as unit
def setup():
    cfg=json.loads((ART/'hoplite/game_ready_r1/sprite_config.json').read_text())
    rs.setup_render(cfg,24);rs.setup_lights(cfg,'hoplite-b')
    p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='OPTIX';p.get_devices()
    for d in p.devices:d.use=d.type=='OPTIX'
    bpy.context.scene.cycles.device='GPU'
    bpy.context.scene.render.resolution_x=360;bpy.context.scene.render.resolution_y=440
    cam=bpy.data.objects.new('Sentinel_Body_Review_Camera',bpy.data.cameras.new('Sentinel_Body_Review_Camera'))
    bpy.context.scene.collection.objects.link(cam);cam.data.type='ORTHO';cam.data.ortho_scale=2.12
    cam.location=(0,-8,3.9);target=Vector((0,0,.95));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();bpy.context.scene.camera=cam
    if 'Ground' in bpy.data.objects:bpy.data.objects['Ground'].hide_render=True
    return cfg,cam
def diagnostic(names):
    mat=bpy.data.materials.new('Selected_body_green');mat.diffuse_color=(.03,.7,.07,1);mat.use_nodes=True
    bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.03,.7,.07,1);bs.inputs['Roughness'].default_value=.8
    proof={}
    for n in names:
        if n not in bpy.data.objects:continue
        o=bpy.data.objects[n];assert len(o.data.polygons)>0
        proof[n]={'vertices':len(o.data.vertices),'faces':len(o.data.polygons),'evaluated_vertices':len(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices)}
        for s in o.material_slots:s.link='OBJECT';s.material=mat
    assert proof
    return proof
def team(cfg,rgb):
    # Use the exact Hoplite garment masks/overrides; the Sentinel shield is preserved separately.
    import sleeve_colour
    sleeve_colour.apply(cfg['sleeve_colour_candidate'])
    cfg['team_colour']['regions']=cfg['team_colour']['regions'][1:]
    touched,_=rs.mark_team_region(None,cfg['team_colour']);rs.remap_render_materials(cfg['render_material_overrides'])
    for n in touched:
        mat=bpy.data.materials[n];rs.neutralize_team(mat,.67)
        nt=mat.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');mix=bs.inputs['Base Color'].links[0].from_node;src=mix.inputs['Color2'].links[0].from_socket
        mul=nt.nodes.new('ShaderNodeMixRGB');mul['team_preview']=True;mul.blend_type='MULTIPLY';mul.inputs[0].default_value=1;mul.inputs[2].default_value=(*rgb,1);nt.links.new(src,mul.inputs[1]);nt.links.new(mul.outputs[0],mix.inputs['Color2'])
def render(name,angle=0):
    bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=math.radians(angle)
    bpy.context.view_layer.update();bpy.context.scene.render.filepath=str(HERE/'out'/f'{name}.png');bpy.ops.render.render(write_still=True)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('mode',choices=['selection','still','motion','shot']);ap.add_argument('which',choices=['donor','before','after']);args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    (HERE/'out').mkdir(exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(DONOR if args.which=='donor' else SOURCE if args.which=='before' else CANDIDATE))
    cfg,cam=setup()
    if args.which=='donor':
        with bpy.data.libraries.load(str(SOURCE),link=False) as (src,dst):dst.actions=['Sentinel_Walk']
        ac.play(bpy.data.objects[RIG],dst.actions[0]);bpy.context.scene.frame_set(1)
        for o in bpy.data.objects:
            if 'Shield' in o.name or 'Spear' in o.name or o.name=='Hoplite_CC0_Black_Beard':o.hide_render=True
    else:
        posing=unit.Posing();posing.pose('walk',0,False)
    if args.mode=='selection':
        proof=diagnostic(BODY+REMOVE if args.which=='before' else BODY)
        (HERE/f'selection_{args.which}.json').write_text(json.dumps(proof,indent=2))
        for label,a in [('front',0),('threequarter',45),('back',180)]:render(f'selection_{args.which}_{label}',a)
    else:
        team(cfg,(.68,.055,.04))
        if args.mode=='still':
            for label,a in [('front',0),('threequarter',45),('side',90),('back',180)]:render(f'{args.which}_{label}',a)
        elif args.mode=='motion':
            for block,phases in [('walk',range(16)),('run',range(16)),('melee',[1,3,5,7,10,11,12]),('celebrate',[1,5,8,10,12])]:
                for phase in phases:posing.pose(block,phase,False);render(f'{args.which}_{block}_{phase:02}',45)
        elif args.mode=='shot':
            # Body-only review preserves the recorded bow grip; there is no reason
            # to re-search every possible grip and all three shooting heights.
            sys.path.insert(0,str(ART/'sentinel/b3'))
            import build_shot as bs
            bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
            sen=bs.Sentinel()
            prm=json.loads((ART/'sentinel/b3/data/shot.json').read_text())['heights']['level']['checks']['grip']
            print('## full draw with recorded Sentinel grip',prm,flush=True)
            frames,_=sen.solve('level',prm)
            sen.show(next(f for f in frames if (f['block'],f['phase'])==('draw',8)))
            posing.show(unit.SHOT_SHOWS)
            for label,a in [('front',0),('threequarter',45),('side',90),('back',180)]:
                sen.tt.rotation_euler.z=math.radians(a);bpy.context.view_layer.update()
                bpy.context.scene.render.filepath=str(HERE/'out'/f'{args.which}_draw_{label}.png');bpy.ops.render.render(write_still=True)
        # additional blue team front for identical materials at another tint
        bpy.context.scene.render.resolution_x=360
        # Tint inputs can be changed without rebuilding neutral shaders.
        for m in bpy.data.materials:
            if m.use_nodes:
                for n in m.node_tree.nodes:
                    if n.get('team_preview'):n.inputs[2].default_value=(.04,.16,.68,1)
        if args.mode=='still':
            render(f'{args.which}_blue',0)
            rs.Camera(cfg);render(f'{args.which}_native_blue',45)
    print('## review completed',args.mode,args.which,flush=True)
if __name__=='__main__':main()
