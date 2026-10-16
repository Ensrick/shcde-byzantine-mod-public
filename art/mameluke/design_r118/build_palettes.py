"""One packed material-only library, image-deduplicated; no review media."""
from pathlib import Path
import json,hashlib,bpy
H=Path(__file__).parent;O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r118');O.mkdir(exist_ok=True);rows=json.loads((H/'palette_slots_with_coords.json').read_text());out=[];known_images={};all_materials=set();inventory=json.loads((H/'inventory.json').read_text());fixed={'CC0_Head_Only','CC0_Eyes','CC0_Eyebrows','Mameluke_CC0_Black_Beard_R11','Kenchoo_Body_CC0_Gaits_PROOF','Kenchoo_Sphere','Kenchoo_Sphere.001'}
def canonical(name):return name.removeprefix('Mameluke_R102_Lamellar_')
targets={style:{canonical(o['name']) for o in data['objects'] if canonical(o['name']) not in fixed} for style,data in inventory.items()}
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def coords(tree,seen=None):
 seen=seen or set()
 if tree in seen:return []
 seen.add(tree);result=[]
 for node in tree.nodes:
  if node.type=='TEX_COORD' and node.object:
   result.append({'tree':tree.name,'node':node.name,'object':node.object.name});node.object=None
  if node.type=='GROUP' and node.node_tree:result+=coords(node.node_tree,seen)
 return result
for row in rows:
 selected=[b for b in row['bindings'] if b['object'] in targets[row['style']]];required={'Mameluke_Lower_Helmet_R14','Mameluke_Seljuk_Eagle_Shield_R28','Mameluke_Sabre_Roll_Corrected_R10','Mameluke_R38_Matching_Sabre_Scabbard','Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor','Cataphract_R8_Fitted_Throat_Neck_Armor','Cataphract_R9_Joined_Poll_Face_Armor'};assert required<={b['object'] for b in selected},(row['id'],required-{b['object'] for b in selected})
 names=tuple(dict.fromkeys(b['material'] for b in selected));assert sha(row['source']['scene'])==row['source']['scene_sha256'];images_before=set(bpy.data.images)
 with bpy.data.libraries.load(row['source']['scene'],link=False) as (_,dst):dst.materials=list(names)
 mats={name:m for name,m in zip(names,dst.materials)};assert all(mats.values());mapping={};coord_records={}
 for name,m in mats.items():
  key=hashlib.sha256((row['id']+'|'+name).encode()).hexdigest()[:14];m.name='R118_'+key+'_'+name[-35:];coord_records[m.name]=row['coordinate_frames'].get(name,[]);coords(m.node_tree) if m.use_nodes else None;mapping[name]=m.name;all_materials.add(m)
 for image in set(bpy.data.images)-images_before:
  if not image.packed_file:continue
  digest=hashlib.sha256(bytes(image.packed_file.data)).hexdigest()+'|'+image.colorspace_settings.name+'|'+image.alpha_mode
  if digest in known_images:image.user_remap(known_images[digest]);bpy.data.images.remove(image)
  else:known_images[digest]=image
 out.append({k:row[k] for k in ['id','style','finish','trim','source']}|{'bindings':[dict(b,material=mapping[b['material']]) for b in selected],'coordinate_frames':coord_records});print('## packed palette',row['id'],len(all_materials),len(known_images),flush=True)
dest=O/'Mameluke_R118_Approved_Material_Library.blend';assert not dest.exists();bpy.data.libraries.write(str(dest),all_materials,fake_user=True,compress=True);record={'library':str(dest),'sha256':sha(dest),'materials':len(all_materials),'unique_packed_images':len(known_images),'palettes':out,'scope':'Material-only transfer library from20 approved native appearances; original geometry/rigs/actions not imported into a review. Explicit coordinate-frame references restored by current-object role on application.'};(H/'palettes.json').write_text(json.dumps(record,indent=2)+'\n');print('## palette-only native library ready',flush=True)
