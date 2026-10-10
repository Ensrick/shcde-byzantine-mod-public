"""Use the established full appearance renderer with approved paints and sleeve join."""
from pathlib import Path
import math
HERE=Path(__file__).resolve().parent
source=HERE.parent/'game_ready_r1/render.py';code=source.read_text(encoding='utf-8')
def swap(old,new):
 global code
 assert old in code,old
 code=code.replace(old,new)
swap("out=HERE/'out'/args.pattern/args.beard", "out=Path(frozen['external_out'])/'render'/args.pattern/args.beard")
swap("canonical=HERE/'out/scalloped_star'/args.beard/'raw'/out_dir.name", "canonical=Path(frozen['external_out'])/'render/scalloped_star'/args.beard/'raw'/out_dir.name")
swap("folder=HOP/'shield_icon_candidate'/('round2' if args.pattern=='chi_rho' else 'patterns_round1')", "folder=HOP/'shield_icon_candidate'/('round2' if args.pattern=='chi_rho' else 'patterns_round4')")
swap('original_setup=rs.setup_render', "sys.path.insert(0,str(HOP/'sleeve_join_r1'))\nimport sleeve_colour_r2\nrs.sleeve_colour.apply=sleeve_colour_r2.apply\noriginal_setup=rs.setup_render")
# Apply only the already documented sleeve model repair on the render copy.
swap('def setup(cfg,samples):', '''def setup(cfg,samples):
    join_path=HOP/'sleeve_join_r1/apply_sleeve_join.py'
    jm=type(sys)('_r50_sleeve_join');jm.__file__=str(join_path)
    exec(compile(join_path.read_text().rsplit('\\nmain()',1)[0],str(join_path),'exec'),jm.__dict__)
    rig=bpy.data.objects[jm.RIG];saved=rig.data.pose_position;rig.data.pose_position='REST';bpy.context.view_layer.update()
    tunic=bpy.data.objects['Male_Peasant_Body'];tb,tv=jm.raw_bvh(tunic,rig,'Linen');sb,_=jm.raw_bvh(bpy.data.objects['Male_Peasant_Arms'],rig)
    before={o.name:jm.mesh_hash(o) for o in bpy.data.objects if o.type=='MESH'};report={}
    for side in 'LR':jm.extend_side(rig,side,tb,tv,tunic,sb,report)
    rig.data.pose_position=saved;bpy.context.view_layer.update()
    changed=[o.name for o in bpy.data.objects if o.type=='MESH' and jm.mesh_hash(o)!=before[o.name]]
    assert sorted(changed)==['Byzantine_Padded_Sleeve_L','Byzantine_Padded_Sleeve_R'],changed
    report['changed_meshes']=changed;(out/'sleeve_model_repair.json').write_text(json.dumps(report,indent=1)+'\\n')
''')
# Keep the approved ladder lean wrapper. Its measured export offsets are packed
# with the existing native compensation; climbing remains shadow-free.
ladder_source=HERE.parent/'game_ready_ladder_r3/render.py';lcode=ladder_source.read_text()
begin=lcode.index("replacement='''")+len("replacement='''");end=lcode.index("'''",begin);replacement=lcode[begin:end]
begin=code.index('class Ladder:');end=code.index('\ndef props(',begin);code=code[:begin]+replacement+code[end:];LADDER_EXPORT=[]
insertion='''
original_attack_attach=b2.attach_spear_to_palm
def attack_attach(ctx,height=None):
    if not hasattr(ctx,'approved_attack_fingers'):ctx.approved_attack_fingers={n:q.copy() for n,q in ctx.finger_pose.items()}
    result=original_attack_attach(ctx,height);ctx.finger_pose={n:q.copy() for n,q in ctx.approved_attack_fingers.items()}
    for n,q in ctx.finger_pose.items():ctx.rig.pose.bones[n].rotation_quaternion=q
    bpy.context.view_layer.update();return result
b2.attach_spear_to_palm=attack_attach
attack_blocks={f'attack_{kind}_{pitch}':ki*3+pi for ki,kind in enumerate(('low','high','overhand')) for pi,pitch in enumerate(('up','level','down'))}
building_blocks={'building_'+name:index for name,index in attack_blocks.items()}
for name,index in {**attack_blocks,**building_blocks}.items():carrier.BLOCKS[name]=dict(first=index*256,last=(index+1)*256-1,base=index*256,phases=range(32),facings=range(8),alt=False)
'''
swap('def slot(block,phase,facing):',insertion+'\ndef slot(block,phase,facing):\n    if block in attack_blocks:return f"body_pikeman_combat-{carrier.slot(block,phase,facing)}"\n    if block in building_blocks:return f"body_pikeman_attack-{carrier.slot(block,phase,facing)}"')
exec(compile(code,str(source),'exec'),globals())
raw=out/'raw/ladder_private/frames.json'
if raw.exists() and LADDER_EXPORT:
 doc=read(raw)
 for r in doc['frames']:
  r['ladder_r3']={**LADDER_EXPORT[0].records[(r['phase'],r['facing'])],'native_rung_delta_px':[[4,30],[6,30],[4,30],[0,30],[-4,30],[-6,30],[-4,30],[0,30]][r['facing']]}
 doc['ladder_recipe']='approved rigid30degree tilt; native screen-step compensation; shadow-free R5'
 raw.write_text(json.dumps(doc,indent=1)+'\n')
(out/'body_export_complete.json').write_text(json.dumps({'pattern':args.pattern,'beard':args.beard,'source_sha256':spec['sha256'],'renderer_sha256':sha(Path(__file__)),'ladder_metadata_finalized':True})+'\n')
