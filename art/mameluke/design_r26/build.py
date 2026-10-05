"""Uniform helmet shrink, wrap reseat and scoped hidden mail-liner correction."""
import bpy,json,hashlib,sys,math
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(R/'art/tools')];import gear_kit as gk
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();base=json.loads((H.parent/'design_r25/manifest.json').read_text());src=Path(base['candidate']);assert sha(src)==base['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.preferences.filepaths.save_version=0;bpy.context.view_layer.update();F=Matrix(base['head_frame']);Fi=F.inverted();helmet=bpy.data.objects['Mameluke_Lower_Helmet_R14'];wrap=bpy.data.objects[base['changed_object']];parent=list(range(len(helmet.data.vertices)))
def find(i):
 while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
 return i
for e in helmet.data.edges:
 a,b=(find(i) for i in e.vertices)
 if a!=b:parent[b]=a
shell={i for i in range(len(parent)) if find(i)==find(0)};assert len(shell)==6177;oldverts=[Fi@helmet.matrix_world@v.co for v in helmet.data.vertices];polys=[list(p.vertices) for p in helmet.data.polygons if set(p.vertices)<=shell];oldtree=BVHTree.FromPolygons(oldverts,polys)
helmet.data=helmet.data.copy();helmet.data.name='Mameluke_Uniformly_Smaller_Helmet_R26';pivot=F@Vector((0,0,.14));localpivot=helmet.matrix_world.inverted()@pivot
for v in helmet.data.vertices:v.co=localpivot+(v.co-localpivot)*.9
audition=json.loads((H/'helmet_clearance.json').read_text());forward_shift=audition['chosen_shift_with_1mm_margin_m'];assert forward_shift==.005
delta_world=F.to_3x3()@Vector((0,-forward_shift,0));delta_mesh=helmet.matrix_world.to_3x3().inverted()@delta_world
for v in helmet.data.vertices:v.co+=delta_mesh
helmet.data.update();newverts=[Fi@helmet.matrix_world@v.co for v in helmet.data.vertices];tree=BVHTree.FromPolygons(newverts,polys);inverse=wrap.matrix_world.inverted()@F;new=[];miss=[]
for v in wrap.data.vertices:
 q=Fi@wrap.matrix_world@v.co;r=math.hypot(q.x,q.y);direction=Vector((q.x/r,q.y/r,0));center=Vector((0,0,q.z));oldhit=oldtree.ray_cast(center+direction*.3,-direction,.3)[0];hit=tree.ray_cast(center+direction*.3,-direction,.3)[0]
 if oldhit is None or hit is None:miss.append(v.index);continue
 offset=r-(oldhit-center).dot(direction);assert offset>=.00249;nr=(hit-center).dot(direction)+offset;new.append(inverse@Vector((direction.x*nr,direction.y*nr,q.z)))
assert not miss and len(new)==52992
for v,p in zip(wrap.data.vertices,new):v.co=p
wrap.data.update()
# The red geometry proof identifies the apparent buckle as the upper mail liner.
liner=bpy.data.objects['Byzantine_Mail_Front_Slit_Liner'];proof=json.loads((H/'liner_probe.json').read_text());assert proof['source_sha256']==base['candidate_sha256'];hidden=[i for i,p in enumerate(proof['evaluated_coordinates']) if p[2]>1.51];assert hidden==list(range(15,24));group=liner.vertex_groups.new(name='Keep_visible_lower_mail_R26');group.add([i for i in range(24) if i not in hidden],1,'REPLACE');mask=liner.modifiers.new('Hide_mail_covered_by_waist_sash_R26','MASK');mask.vertex_group=group.name
# Keep the original scalp geometry, but hide only skin covered by the helmet.
scalp=json.loads((H/'scalp_selection.json').read_text());assert scalp['source_sha256']==base['candidate_sha256'];head=bpy.data.objects[scalp['object']];scalpids=set(scalp['vertices']);assert len(scalpids)==158
headco,_=gk.world_mesh(head);assert len(headco)==len(head.data.vertices)
for i in scalpids:
 q=Fi@Vector(headco[i]);assert q.y>.02 and q.z>.06 and abs(q.x)<.115
headkeep=head.vertex_groups.new(name='Keep_exposed_face_ears_neck_R26');headkeep.add([i for i in range(len(head.data.vertices)) if i not in scalpids],1,'REPLACE');headmask=head.modifiers.new('Hide_scalp_covered_by_helmet_R26','MASK');headmask.vertex_group=headkeep.name
# Verify the donor belt remains completely masked; no replacement belt is added.
armor=bpy.data.objects['Mameluke_Dark_Metal_Lamellar_R8'];regions=json.loads((H.parent/'design_r1/_work/regions.json').read_text());beltids={i for part in [20,21,22,23,24,25,28,29,31] for i in regions[part]['vertices']};keep=armor.vertex_groups['Mameluke_Preserve_Armor_Without_Waist_Belt'];assert all(not any(g.group==keep.index and g.weight>0 for g in armor.data.vertices[i].groups) for i in beltids)
dest=Path('D:/CodexArt/shcde-mameluke-design/design_r26/Mameluke_Smaller_Helmet_Team_Wrap_Clear_Sash_R26.blend');dest.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True);reviewbase=json.loads((H.parent/'design_r24/manifest.json').read_text())
record={'source':str(src),'source_sha256':base['candidate_sha256'],'candidate':str(dest),'candidate_sha256':sha(dest),'review_source':reviewbase['candidate'],'review_source_sha256':reviewbase['candidate_sha256'],'helmet_object':helmet.name,'helmet_uniform_scale':.9,'helmet_pivot_world_m':list(pivot),'helmet_pivot_head_local_m':[0,0,.14],'helmet_forward_seat_shift_m':forward_shift,'helmet_mesh_seat_delta_m':list(delta_mesh),'wrap_object':wrap.name,'wrap_height_m':.09,'wrap_radial_cloth_width_m':.022,'wrap_material':wrap.material_slots[0].material.name,'wrap_matches_sash_material':True,'head_frame':base['head_frame'],'seat_ray_misses':len(miss),'liner_object':liner.name,'liner_hidden_vertices':hidden,'liner_keep_group':group.name,'liner_modifier':mask.name,'waist_belt_already_masked_vertices':len(beltids),'artifact_identity':'Upper front mail-slit liner, verified red proof; not an unmasked belt buckle','scope':'Helmet mesh uniformly shrunk 10%, same proportions/materials, seated 5mm forward for nose clearance; existing narrower/taller team wrap refitted to it. Only the mail-liner section concealed by sash is masked; visible lower mail retained. Rig/head/armor/boots/trouser textures unchanged.','author_review':'pending','installed':False}
record.update({'head_object':head.name,'covered_scalp_vertices':sorted(scalpids),'head_keep_group':headkeep.name,'head_modifier':headmask.name,'scalp_scope':'Original rear scalp under helmet hidden only; head coordinates, face/ears/neck and original skin weights preserved'})
(H/'manifest.json').write_text(json.dumps(record,indent=2));print('## R26 saved',record['candidate_sha256'],flush=True)
