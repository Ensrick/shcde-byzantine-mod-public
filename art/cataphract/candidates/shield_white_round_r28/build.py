"""Cataphract-only white floral/diamond ink; original Sentinel assets untouched."""
import bpy,sys,json,argparse
from pathlib import Path
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_white_round_r28';OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(R/'art/cataphract/candidates/rear_trim_r7'));import common as c
args=argparse.ArgumentParser();args.add_argument('--patterns',nargs='+');args=args.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
source=json.loads((R/'art/cataphract/review/shield_sentinel_round_r26/manifest.json').read_text());variants=[];checks=[]
if args.patterns:
 variants=[v for v in json.loads((OUT/'manifest.json').read_text())['variants'] if v['pattern'] not in args.patterns]
 checks=[v for v in json.loads((OUT/'saved_checks.json').read_text())['variants'] if v['pattern'] not in args.patterns]
for v in source['variants']:
 if v['pattern'] not in ['flower_border','diamond_ring']:continue
 if args.patterns and v['pattern'] not in args.patterns:continue
 path=R/v['scene'];assert c.sha(path)==v['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(path));bpy.context.preferences.filepaths.save_version=0
 meshes={o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'};states={o.name:c.state(o) for o in bpy.context.scene.objects};rigs={o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'};materials={m.name:c.material_hash(m) for m in bpy.data.materials}
 board=bpy.data.objects[v['objects']['board']];mat=next(m for m in board.data.materials if m and m.get('sentinel_pattern')==v['pattern']);nt=mat.node_tree;mix=nt.nodes['Fixed_pattern_over_team_field'];ink=mix.inputs[2].links[0].from_socket
 assert ink.node.type=='TEX_IMAGE';mask=next(n for n in nt.nodes if n.name.startswith('Sprite_Team_Mask_'))
 mask_links=[(l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in nt.links if l.to_node==mask or l.to_node.name=='Pattern_team_eligibility'];alpha=mix.inputs[0].links[0].from_socket;field=mix.inputs[1].links[0].from_socket
 gray=nt.nodes.new('ShaderNodeRGBToBW');gray.name='Cat_R28_White_Ink_Luminance';nt.links.new(ink,gray.inputs[0])
 white_gain=1.65 if v['pattern']=='flower_border' else 1.45
 gain=nt.nodes.new('ShaderNodeMath');gain.name='Cat_R28_White_Ink';gain.operation='MULTIPLY';gain.use_clamp=True;gain.inputs[1].default_value=white_gain;nt.links.new(gray.outputs[0],gain.inputs[0]);nt.links.new(gain.outputs[0],mix.inputs[2])
 mat['cataphract_fixed_art_color']='white; original dark contour shading retained';assert mix.inputs[0].links[0].from_socket==alpha and mix.inputs[1].links[0].from_socket==field
 assert [(l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in nt.links if l.to_node==mask or l.to_node.name=='Pattern_team_eligibility']==mask_links
 for n,h in meshes.items():assert c.mesh_hash(bpy.data.objects[n])==h,n
 for n,h in rigs.items():assert c.rig_hash(bpy.data.objects[n])==h,n
 for n,s in states.items():assert c.state(bpy.data.objects[n])==s,n
 for n,h in materials.items():
  if n!=mat.name:assert c.material_hash(bpy.data.materials[n])==h,n
 dest=OUT/'_work'/f"cataphract_{v['pattern']}_white_r28.blend";dest.parent.mkdir(exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
 new=dict(v);new.update(scene=str(dest.relative_to(R)),scene_sha256=c.sha(dest),source_scene=v['scene'],source_scene_sha256=v['scene_sha256'],fixed_art_color='white',modified_material=mat.name);variants.append(new)
 checks.append({'pattern':v['pattern'],'all_geometry_uv_pose_rigs_transforms_unchanged':True,'other_materials_unchanged':True,'original_artwork_images_unchanged':True,'fixed_alpha_team_field_and_pixel_mask_links_unchanged':True,'white_ink_gain':white_gain,'black_contours_preserved_by_luminance_conversion':True})
 assert c.sha(path)==v['scene_sha256'];assert c.sha(R/v['source_scene'])==v['source_scene_sha256'];print('## white round saved',v['pattern'],flush=True)
variants.sort(key=lambda v:['flower_border','diamond_ring'].index(v['pattern']))
(OUT/'manifest.json').write_text(json.dumps({'variants':variants,'scope':'White fixed ink for Cataphract diamond and flower/border patterns only; Sentinel originals untouched','author_review':'pending white ink review','installed':False},indent=2))
(OUT/'saved_checks.json').write_text(json.dumps({'variants':checks,'coverage':'Static art/material preservation and unchanged mask graph; not native pixel export or animation clearance.'},indent=2))
