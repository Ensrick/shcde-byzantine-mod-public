"""Export isolated rigid gear from reviewed scenes, without embedding actor rigs."""
import bpy,sys,json,argparse
from pathlib import Path
from mathutils import Matrix
R=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'art/cataphract/candidates/rear_trim_r7'))
import common as c
args=argparse.ArgumentParser();args.add_argument('--keys',nargs='+');args=args.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
selected=set(args.keys) if args.keys else None
prior=json.loads((HERE/'catalog.json').read_text()) if selected else None
entries=[v for v in prior['entries'] if v['key'] not in selected] if prior else []
untouched={v['library']:v['library_sha256'] for v in entries}
cross_review=next((name for name in ['shield_cross_border_r23','shield_cross_center_r22'] if (R/'art/cataphract/review'/name/'manifest.json').exists()),None)
reviews=[('long_kite','shield_broad_r18'),('long_kite','shield_no_boss_r20'),('almond_kite','shield_almond_r21')]
if cross_review:reviews.append((None,cross_review))
disc_review=next((name for name in ['shield_four_discs_r25','shield_four_discs_r24'] if (R/'art/cataphract/review'/name/'manifest.json').exists()),None)
if disc_review:reviews.append((None,disc_review))
designs=['chevrons_white','chevrons_gold','diagonal_white','diagonal_gold','chi_rho_gold','cross_bs_gold']+(['four_discs_gold'] if disc_review else [])
for source_shape,review in reviews:
 path=R/'art/cataphract/review'/review/'manifest.json';rec=json.loads(path.read_text())
 checks=json.loads((path.parent/'saved_checks.json').read_text());assert len(checks['variants'])==len(rec['variants'])
 for v in rec['variants']:
  shape=v.get('shape',source_shape);pattern=v['pattern'];color=v.get('color','gold');key=f'{shape}/{pattern}_{color}'
  if cross_review and pattern=='cross_bs' and review!=cross_review:continue
  if selected and key not in selected:continue
  scene=R/v['scene'];assert c.sha(scene)==v['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(scene))
  board=bpy.data.objects[v.get('board_object','Cataphract_Shield')];paint=bpy.data.objects[v['paint_object']]
  root=bpy.data.objects.new('Cataphract_Shield_Anchor',None);bpy.context.scene.collection.objects.link(root)
  root['local_frame']='Existing Cataphract shield frame: +Z up, face -Y, original forearm pad unchanged.'
  root['source_scene_sha256']=v['scene_sha256'];root['shield_variant_key']=key
  copies=[];mats={}
  for src,name in [(board,'Cataphract_Variant_Board'),(paint,'Cataphract_Variant_Paint')]:
   ob=src.copy();ob.data=src.data.copy();ob.name=name;bpy.context.scene.collection.objects.link(ob)
   ob.parent=root;ob.matrix_parent_inverse=Matrix.Identity(4);ob.matrix_basis=Matrix.Identity(4);ob.hide_render=False;ob.hide_viewport=False
   if ob.animation_data:ob.animation_data_clear()
   assert all(m.type=='MASK' for m in ob.modifiers),[(m.name,m.type) for m in ob.modifiers]
   source_materials=[slot.material for slot in ob.material_slots]
   for i,srcmat in enumerate(source_materials):
    if srcmat.name not in mats:
     mat=srcmat.copy();mat.name='CatShield_'+srcmat.name
     if pattern=='chi_rho' and src==paint:mat['team_mask_preserve_alpha']=True
     if mat.use_nodes:
      for node in mat.node_tree.nodes:
       if node.type=='TEX_COORD' and node.object is not None:
        assert node.object.name=='Cataphract_Shield';node.object=root
     mats[srcmat.name]=mat
    # Native team-mask discovery reads mesh material slots. Assign the cloned
    # material to mesh DATA too: leaving original data materials would both
    # mislabel paint and pull original scene objects through coordinate nodes.
    # Replace the dormant OBJECT override as well. Switching to DATA alone
    # retains that old pointer, which can drag the source actor into a library.
    ob.material_slots[i].link='OBJECT';ob.material_slots[i].material=mats[srcmat.name]
    ob.data.materials[i]=mats[srcmat.name];ob.material_slots[i].link='DATA'
   copies.append(ob)
  root['board_object']=copies[0].name;root['paint_object']=copies[1].name
  # Original vertex coordinates, UVs, weights and mask selection remain exact.
  assert c.mesh_hash(copies[0])==c.mesh_hash(board) and c.mesh_hash(copies[1])==c.mesh_hash(paint)
  dest=HERE/'_work'/shape/f'{pattern}_{color}.blend';dest.parent.mkdir(parents=True,exist_ok=True)
  bpy.data.libraries.write(str(dest),{root,*copies},fake_user=True,compress=True)
  assert c.sha(scene)==v['scene_sha256']
  verdict='R25 smaller discs and narrower cross accepted (2026-10-03)' if review=='shield_four_discs_r25' else 'R24 four-disc cross pending review' if review=='shield_four_discs_r24' else 'R23 B cross accepted' if review=='shield_cross_border_r23' else 'R22 raised cross and square glyph layout pending review' if review=='shield_cross_center_r22' else 'static shape and paint accepted'
  entries.append({'key':key,'shape':shape,'pattern':pattern,'paint_color':color,'boss_removed':pattern in ['chi_rho','cross_bs','four_discs'],'source_scene':str(scene.relative_to(R)),'source_scene_sha256':v['scene_sha256'],'geometry_checks':str((path.parent/'saved_checks.json').relative_to(R)),'library':str(dest.relative_to(R)),'library_sha256':c.sha(dest),'objects':{'anchor':root.name,'board':copies[0].name,'paint':copies[1].name},'meshes':{o.name:c.mesh_hash(o) for o in copies},'materials':{m.name:c.material_hash(m) for m in mats.values()},'author_review':verdict,'atlas_exported':False,'installed':False})
  print('## shield package',key,flush=True)
assert len(entries)==2*len(designs) and len(set(v['key'] for v in entries))==len(entries)
assert all(c.sha(R/path)==sha for path,sha in untouched.items()),'Unselected library changed'
if selected:assert selected <= {v['key'] for v in entries} and sum(v['key'] in selected for v in entries)==len(selected)
entries.sort(key=lambda v:(['long_kite','almond_kite'].index(v['shape']),designs.index(v['key'].split('/')[1])))
(HERE/'catalog.json').write_text(json.dumps({'schema':1,'unit_key':'byzantine:cataphract','appearance_only':True,'shield_designs':designs,'shape_candidates':['long_kite','almond_kite'],'entries':entries,'game_integration':{'status':'pending full-action review, atlas export and runtime selection','selection_policy':'Separate saved shuffle bags per appearance axis: first draw random, consume remaining choices once before reshuffle. Keep coat, mace/lance and 1-in-7 gold lamellar cycles intact.','stats_changes':False}},indent=2))
