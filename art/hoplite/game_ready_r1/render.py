"""Final appearance export through the established Cycles carrier renderer."""
from pathlib import Path
import argparse,sys,json,importlib.util,hashlib,os,shutil
import bpy
from mathutils import Quaternion,Matrix,Vector
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;HOP=HERE.parent;REPO=HOP.parents[1]
sys.path[:0]=[str(HOP/'actions'),str(HOP/'sprites'),str(HOP/'gear'),str(REPO/'runtime/preview/tools')]
import b1_common as b1,b2_common as b2,b3_common,render_sprites as rs,carrier,helmet_metal,beard_variant
from render_hoplite_b3 import patch_renderer
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
ap=argparse.ArgumentParser();ap.add_argument('--pattern',required=True);ap.add_argument('--beard',choices=('clean','black'),required=True);args,extra=ap.parse_known_args(sys.argv[sys.argv.index('--')+1:])
frozen=read(HERE/'inputs.json');spec=frozen['patterns'][args.pattern];source=Path(spec['scene']);source=source if source.is_absolute() else REPO/source;assert sha(source)==spec['sha256']
for p,h in frozen['inputs'].items():assert sha(REPO/p)==h,p
cfg=read(HERE/'sprite_config.json');cfg['notes']+=['Appearance '+args.pattern+' / '+args.beard]
if args.pattern=='plain':cfg['team_colour']['regions'][0]['material']='team_colour'
if args.pattern!='plain':
    material='Hoplite_Shield_Downloaded_Gold_Chi_Rho' if args.pattern=='chi_rho' else 'Hoplite_Shield_Reference_Pattern'
    cfg['team_colour']['regions'][0]['material']=material
    cfg['team_colour']['neutral_albedo_by_material'][material]=cfg['team_colour']['neutral_albedo_by_material']['team_colour']
out=HERE/'out'/args.pattern/args.beard;out.mkdir(parents=True,exist_ok=True);config=out/'config.json';config.write_bytes((json.dumps(cfg,indent=2)+'\n').encode('utf-8'))
patch_renderer(rs,b1,b2)
# Earlier author correction: the shovel and carried soil were too bright.
# Set colors from the constructor's source values; never compound a prior gain.
original_dig=rs.DigExtras
def dig(ctx,meta,poses):
    result=original_dig(ctx,meta,poses)
    for name in ('B2_Shovel_Wood','B2_Shovel_Iron','B2_Soil'):
        mat=bpy.data.materials[name];color=list(mat.diffuse_color);gain=.42 if name.endswith('Iron') else .55
        mat.use_nodes=True;bsdf=mat.node_tree.nodes['Principled BSDF']
        bsdf.inputs['Base Color'].default_value=tuple(v*gain for v in color[:3])+(color[3],)
        bsdf.inputs['Roughness'].default_value=.9;bsdf.inputs['Metallic'].default_value=0.
    return result
rs.DigExtras=dig
# Shader variants have identical geometry. Reuse the canonical geometry/shadow
# preflight for this same beard, pose, camera and prop state, never beauty/masks.
original_geometry=rs.Geometry
class Geometry(original_geometry):
    def frame(self,key,out_dir):
        canonical=HERE/'out/scalloped_star'/args.beard/'raw'/out_dir.name
        doc=canonical/'geometry.json'
        if doc.exists():
            if not hasattr(self,'geometry_cache'):self.geometry_cache={}
            if str(doc) not in self.geometry_cache:self.geometry_cache[str(doc)]={r['key']:r for r in read(doc)['records']}
            record=self.geometry_cache[str(doc)].get(key)
            if record and (not out_dir.name.startswith('melee_') or record['source'].get('reach_recipe')=='B3-with-B4-phase4-only'):
                import numpy as np
                shadow=canonical/f'{key}.shadow.npz'
                with np.load(shadow) as d:topology=str(d['topology'])
                if canonical.resolve()!=out_dir.resolve():
                    shutil.copy2(shadow,out_dir/shadow.name);shutil.copy2(canonical/topology,out_dir/topology)
                excluded={'key','block','phase','facing','slot','turntable_deg','source'}
                return {k:v for k,v in record.items() if k not in excluded}
        return super().frame(key,out_dir)
rs.Geometry=Geometry
original_base=b2.BASE;b2.BASE=source
original_load=rs.load_block;fingers={};kinds={}
def load(cfg,block):
    base=b2.BASE;b2.BASE=original_base
    try:
        poses,bmeta,meta=original_load(cfg,block)
        if block.startswith('melee_'):
            reach_cfg=dict(cfg,blocks=dict(cfg['blocks']))
            reach_spec=dict(cfg['blocks'][block]);reach_spec['source']=reach_spec['source'].replace('\\','/').replace('b3/','b4_melee/');reach_spec['action']=reach_spec['action'].replace('Hoplite_B3_','Hoplite_B4_')
            reach_cfg['blocks'][block]=reach_spec
            reach,reach_meta,_=original_load(reach_cfg,block)
            poses[4]=reach[4]
            bmeta=dict(bmeta,reach_recipe='B3-with-B4-phase4-only',reach_source=reach_meta,reach_phase=4)
    finally:b2.BASE=base
    digits=meta.get('left_digit_pose_wxyz_per_phase');order=sorted(poses)
    if block in ('dig','dig_private'):bmeta=dict(bmeta,dig_colour_recipe='r1-dimmer-shovel-and-soil')
    for p in order:fingers[id(poses[p])]={n:Quaternion(rows[order.index(p)]) for n,rows in (digits or {}).items()};kinds[id(poses[p])]=block
    return poses,bmeta,meta
rs.load_block=load
original_apply=b1.apply_pose
def apply(ctx,pose):
    if not hasattr(ctx,'final_base_fingers'):ctx.final_base_fingers={n:q.copy() for n,q in ctx.finger_pose.items() if n.endswith('_l')}
    for n,q in ctx.final_base_fingers.items():ctx.finger_pose[n]=fingers.get(id(pose),{}).get(n,q).copy()
    original_apply(ctx,pose)
b1.apply_pose=apply
original_setup=rs.setup_render
def setup(cfg,samples):
    bpy.data.objects[beard_variant.OBJECT].hide_render=args.beard=='clean'
    os.environ['HOPLITE_HELMET']='metal';helmet_metal.apply_from_env()
    original_setup(cfg,samples)
    p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='OPTIX';p.get_devices()
    for d in p.devices:d.use=d.type=='OPTIX'
    assert any(d.use for d in p.devices),'OptiX unavailable'
    bpy.context.scene.cycles.device='GPU'
rs.setup_render=setup
if args.pattern!='plain':
    # Reuse exact accepted projection/key nodes and neutralize only the field.
    folder=HOP/'shield_icon_candidate'/('round2' if args.pattern=='chi_rho' else 'patterns_round1')
    ds=importlib.util.spec_from_file_location('final_decal',folder/'decal.py');decal=importlib.util.module_from_spec(ds);ds.loader.exec_module(decal)
    old_neutral=rs.neutralize_team
    def neutral(mat,albedo):
        if mat.name!=material:return old_neutral(mat,albedo)
        nt=mat.node_tree;bsdf=nt.nodes['Principled BSDF'];nt.links.new(nt.nodes['team_colour_texture'].outputs['Color'],bsdf.inputs['Base Color']);result=old_neutral(mat,albedo)
        mix=nt.nodes['Downloaded_Gold_Paint' if args.pattern=='chi_rho' else 'Reference_Pattern_Paint']
        field=bsdf.inputs['Base Color'].links[0].from_socket
        if args.pattern=='scalloped_star':shade=nt.nodes['Field_Band_Shade'];nt.links.new(field,shade.inputs[1]);field=shade.outputs[0]
        nt.links.new(field,mix.inputs[1]);nt.links.new(mix.outputs[0],bsdf.inputs['Base Color']);return result
    rs.neutralize_team=neutral
    old_mask=rs.mask_material
    def mask():
        mat=old_mask();nt=mat.node_tree;comb=next(n for n in nt.nodes if n.type=='COMBINE_COLOR');team=comb.inputs['Red'].links[0].from_socket
        image=bpy.data.images['Hoplite_Downloaded_Chi_Rho_Source' if args.pattern=='chi_rho' else 'Hoplite_Shield_Reference_Artwork'];color,alpha=decal.nodes(nt,image)
        attr=nt.nodes.new('ShaderNodeAttribute');attr.attribute_type='OBJECT';attr.attribute_name='hoplite_chi_rho' if args.pattern=='chi_rho' else 'hoplite_reference_pattern'
        flag=nt.nodes.new('ShaderNodeMath');flag.operation='MULTIPLY';nt.links.new(alpha,flag.inputs[0]);nt.links.new(attr.outputs['Fac'],flag.inputs[1])
        inv=nt.nodes.new('ShaderNodeMath');inv.operation='SUBTRACT';inv.inputs[0].default_value=1;nt.links.new(flag.outputs[0],inv.inputs[1]);field=nt.nodes.new('ShaderNodeMath');field.operation='MULTIPLY';nt.links.new(team,field.inputs[0]);nt.links.new(inv.outputs[0],field.inputs[1]);nt.links.new(field.outputs[0],comb.inputs['Red']);return mat
    rs.mask_material=mask
# Synthetically numbered tracks are private to tagged Hoplites.
original_slot=carrier.slot_name
privates={'alert_private':('alert',30,1),'rest_private':('rest',32,1),'dig_private':('dig',15,1),'run_private':('run',16,0),'ladder_private':('ladder',12,1)}
for name,(label,count,start) in privates.items():carrier.BLOCKS[name]=dict(first=0,last=count*8-1,base=-8*start,phases=range(start,start+count),facings=range(8),alt=False)
def slot(block,phase,facing):
    if block in privates:return f'body_pikeman_{privates[block][0]}-{carrier.slot(block,phase,facing)}'
    return original_slot(block,phase,facing)
carrier.slot_name=slot
old_props=rs.PropExtras
class Ladder:
    def __init__(self,ctx,meta,poses):
        self.ctx=ctx;self.poses=poses;self.shield=ctx.props[b2.SHIELD];o=self.shield
        self.saved=(o.parent,o.parent_type,o.parent_bone,o.matrix_parent_inverse.copy(),o.matrix_basis.copy())
        self.rig_loc=ctx.rig.location.copy();self.first=min(poses)
        self.restore()
    def __call__(self,phase):
        ctx=self.ctx;o=self.shield
        if not hasattr(self,'mount'):
            original_apply(ctx,self.poses[self.first]);socket=ctx.rig.matrix_world @ Matrix.Translation((0,.37,1.52));wanted=socket @ b2.L(b2.STRAP_PROP).inverted();pb=ctx.rig.pose.bones['spine_03'];tail=ctx.rig.matrix_world @ pb.matrix @ Matrix.Translation((0,pb.bone.length,0));self.mount=tail.inverted() @ wanted
            self.first_z=(ctx.rig.matrix_world @ ctx.rig.pose.bones['pelvis'].head).z
            original_apply(ctx,self.poses[phase])
        o.parent=ctx.rig;o.parent_type='BONE';o.parent_bone='spine_03';o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=self.mount
        # Native unit position supplies ascent; sprites must not bake an extra rise.
        ctx.rig.location=self.rig_loc.copy();bpy.context.view_layer.update();rise=(ctx.rig.matrix_world @ ctx.rig.pose.bones['pelvis'].head).z-self.first_z
        ctx.rig.location.z-=rise;bpy.context.view_layer.update()
    def restore(self):
        o=self.shield;o.parent,o.parent_type,o.parent_bone,o.matrix_parent_inverse,o.matrix_basis=self.saved;self.ctx.rig.location=self.rig_loc.copy();bpy.context.view_layer.update()
def props(ctx,meta,poses):
    if meta.get('final_ladder'):return Ladder(ctx,meta,poses)
    return old_props(ctx,meta,poses)
rs.PropExtras=props
old_load=rs.load_block
def final_load(cfg,block):
    poses,bmeta,meta=old_load(cfg,block)
    if block=='ladder_private':meta=dict(meta,final_ladder=True)
    return poses,bmeta,meta
rs.load_block=final_load;cfg['blocks']['ladder_private']['extras']='props';config.write_bytes((json.dumps(cfg,indent=2)+'\n').encode('utf-8'))
sys.argv=[sys.argv[0],'--','--config',str(config),'--out',str(out/'raw'),*extra]
rs.main()
