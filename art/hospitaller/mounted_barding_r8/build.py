"""Remove only identified rear harness faces on a private derived tack copy."""
import hashlib
import json
import sys
from pathlib import Path
import bpy
import bmesh

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from tack import selection

cfg=json.loads((here/'settings.json').read_text())
source,out=map(Path,sys.argv[sys.argv.index('--')+1:][:2])
style=sys.argv[sys.argv.index('--')+3]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
expected={'templar':'0305e60450501c318fa2f744aeabcf182eb0862977cba9edc7cd644c8f58a0b5',
          'jerusalem':'148138d545f3ffcfd2e5724b8b100f3feb0b2f5f1d4fc0cf0493712f526add15'}
assert sha(source)==expected[style]
out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(source))
old=bpy.data.objects[cfg['tack_object']]
indices,chosen=selection(old,cfg)
new=old.copy()
new.data=old.data.copy()
new.name=cfg['derived_object']
bpy.context.scene.collection.objects.link(new)
new.hide_render=new.hide_viewport=False
new.hide_set(False)
old.hide_render=old.hide_viewport=True
faces=[p.index for p in new.data.polygons if any(i in indices for i in p.vertices)]
assert faces and all(set(new.data.polygons[i].vertices)<=indices for i in faces)
bm=bmesh.new()
bm.from_mesh(new.data)
bm.faces.ensure_lookup_table()
bmesh.ops.delete(bm,geom=[bm.faces[i] for i in faces],context='FACES_ONLY')
bm.to_mesh(new.data)
bm.free()
new.data.update()
assert len(new.data.vertices)==len(old.data.vertices)
new['removed_region']=cfg['removed_region']
new['preserved_region']='Native bridle, reins, girth, stirrup straps and stirrups; no movement or reweighting'
new['review_state']='PROPOSED static appearance; no gait bake/export/install'
bpy.context.view_layer.update()
path=out/(style+'_clean_harness_r8.blend')
bpy.ops.wm.save_as_mainfile(filepath=str(path))
receipt={'state':'PROPOSED','style':style,'source_sha256':sha(source),'candidate_sha256':sha(path),
         'source_object':old.name,'derived_object':new.name,'source_vertices':len(old.data.vertices),
         'source_faces':len(old.data.polygons),'removed_vertices_selected':len(indices),
         'removed_faces':len(faces),'retained_faces':len(new.data.polygons),
         'selected_parts':chosen,'removed_source_face_indices':faces,
         'coverage':'Stable face-only removal; original scene retained, no geometry/weights/UV movement'}
(out/'build_receipt.json').write_text(json.dumps(receipt,indent=2))
assert sha(source)==expected[style]
print('R8 BUILT',style,len(chosen),len(indices),len(faces),flush=True)
