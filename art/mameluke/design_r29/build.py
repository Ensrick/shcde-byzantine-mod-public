"""Tilt only the existing Seljuk shield's top inward around its grip."""
import bpy,json,sys,hashlib,math
from pathlib import Path
from mathutils import Vector,Matrix
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(R/'art/tools')];import gear_kit as gk
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();base=json.loads((H.parent/'design_r28/manifest.json').read_text());src=Path(base['candidate']);assert sha(src)==base['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.preferences.filepaths.save_version=0;bpy.context.view_layer.update()
shield=bpy.data.objects[base['added_objects'][0]];original=shield.matrix_world.copy();anchor=Vector(base['anchor_world']);out=(-original.to_3x3().col[1]).normalized();axis=Vector((0,0,1)).cross(out).normalized();rotation=Matrix.Rotation(math.radians(-15),4,axis);rotation_delta=Matrix.Translation(anchor)@rotation@Matrix.Translation(-anchor);trees={}
for ob in bpy.context.scene.objects:
 if ob.type=='MESH' and not ob.hide_render and ob!=shield and any(t in ob.name.lower() for t in ('horse','head','armor','lamellar','boot','hand','sash')):
  trees[ob.name]=gk.world_bvh(ob)
auditions=[]
for extra in (0,.002,.004,.008,.012,.016,.020,.024,.028,.032,.040):
 change=Matrix.Translation(out*extra)@rotation_delta;shield.matrix_world=change@original;bpy.context.view_layer.update();tree=gk.world_bvh(shield);contacts={n:len(tree.overlap(t)) for n,t in trees.items()};contacts={n:c for n,c in contacts.items() if c};auditions.append({'extra_outward_m':extra,'contacts':contacts});print('## fit clearance',extra,contacts,flush=True)
 if not contacts:break
assert not contacts,contacts
assert gk.matrix_error(shield.matrix_world,change@original)<1e-6
dest=Path('D:/CodexArt/shcde-mameluke-design/design_r29/Mameluke_Inward_Leaning_Rest_Shield_R29.blend');dest.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
m={'source':str(src),'source_sha256':sha(src),'candidate':str(dest),'candidate_sha256':sha(dest),'changed_object':shield.name,'tilt_degrees':-15,'tilt_axis_world':list(axis),'pivot_world':list(anchor),'extra_outward_clearance_m':extra,'clearance_auditions':auditions,'shield_outward_before':list(out),'shield_outward_after':list((-shield.matrix_world.to_3x3().col[1]).normalized()),'transform_delta':list(map(list,change)),'original_world':list(map(list,original)),'review_directory':'D:/CodexArt/shcde-mameluke-design/design_r29/review','static_contacts':contacts,'scope':'Rigid shield rotation only with smallest auditioned outward seating clearance. Top inward 15deg around original grip, horizontal axis perpendicular to shield face. Same mesh/size/PBR material, parent/hand/arm pose and all R27 cloth unchanged.','author_review':'pending','installed':False}
(H/'manifest.json').write_text(json.dumps(m,indent=2));print('## R29 saved',m['candidate_sha256'],flush=True)
