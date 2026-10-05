"""Tighten and heighten only R24's wrap; share the actual deeper sash material."""
import bpy,json,hashlib,sys,math
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(R/'art/tools')];import gear_kit as gk
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();base=json.loads((H.parent/'design_r24/manifest.json').read_text());src=Path(base['candidate']);assert sha(src)==base['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.preferences.filepaths.save_version=0;bpy.context.view_layer.update()
wrap=bpy.data.objects[base['added_object']];assert not wrap.hide_render and len(wrap.data.vertices)==base['vertices']==52992;assert len(wrap.data.polygons)==base['faces']==52992
F=Matrix(base['head_frame']);Fi=F.inverted();helmet=bpy.data.objects['Mameluke_Lower_Helmet_R14'];parent=list(range(len(helmet.data.vertices)))
def find(i):
 while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
 return i
for e in helmet.data.edges:
 a,b=(find(i) for i in e.vertices)
 if a!=b:parent[b]=a
shell={i for i in range(len(parent)) if find(i)==find(0)};assert len(shell)==6177;verts=[Fi@helmet.matrix_world@v.co for v in helmet.data.vertices];polys=[list(p.vertices) for p in helmet.data.polygons if set(p.vertices)<=shell];tree=BVHTree.FromPolygons(verts,polys)
zanchor=base['head_local_band_z'][0];zscale=1.25;new_width=.022;clearance=.0025;new=[];fractions=[];miss=[];inverse=wrap.matrix_world.inverted()@F
for v in wrap.data.vertices:
 q=Fi@wrap.matrix_world@v.co;radius=math.hypot(q.x,q.y);direction=Vector((q.x/radius,q.y/radius,0));oldcenter=Vector((0,0,q.z));oldhit=tree.ray_cast(oldcenter+direction*.3,-direction,.3)[0];z=zanchor+(q.z-zanchor)*zscale;center=Vector((0,0,z));hit=tree.ray_cast(center+direction*.3,-direction,.3)[0]
 if oldhit is None or hit is None:miss.append(v.index);continue
 fraction=(radius-(oldhit-oldcenter).dot(direction)-clearance)/base['radial_cloth_width_m'];assert -.0001<=fraction<=1.0001;fraction=max(0,min(1,fraction));nr=(hit-center).dot(direction)+clearance+fraction*new_width;new.append(inverse@Vector((direction.x*nr,direction.y*nr,z)));fractions.append(fraction)
assert not miss and len(new)==52992
for v,p in zip(wrap.data.vertices,new):v.co=p
wrap.data.update();old_material=wrap.material_slots[0].material.name;sash=bpy.data.objects['Mameluke_Fitted_Tapered_Sash_R4'];material=sash.material_slots[0].material;assert material.name=='Mameluke_Deeper_Woven_Sash_Team_R23';assert material.node_tree.nodes.get('SHCDE_Team_Color') and material.node_tree.nodes['Sash team depth R23'];wrap.material_slots[0].link='OBJECT';wrap.material_slots[0].material=material
dest=Path('D:/CodexArt/shcde-mameluke-design/design_r25/Mameluke_Tighter_Taller_Team_Helmet_Wrap_R25.blend');dest.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
record={'source':str(src),'source_sha256':base['candidate_sha256'],'candidate':str(dest),'candidate_sha256':sha(dest),'changed_object':wrap.name,'selected_vertices':52992,'selected_faces':52992,'head_frame':base['head_frame'],'baseline_selection_review':str(H.parent/'design_r24/review/helmet_angles.jpg'),'baseline_review_scene_sha256':base['candidate_sha256'],'old_material':old_material,'changed_material':material.name,'sash_object':sash.name,'team_color_node':'SHCDE_Team_Color','export_team_region':'Entire wrap surface; shares original darker sash material/team RGB; preserve its shader shading when neutralizing for atlas export. No fixed ivory accents on wrap.','z_anchor_m':zanchor,'vertical_extent_scale':zscale,'head_local_band_z':[zanchor,zanchor+(base['head_local_band_z'][1]-zanchor)*zscale],'radial_cloth_width_before_m':base['radial_cloth_width_m'],'radial_cloth_width_after_m':new_width,'sampled_crown_clearance_m':clearance,'seat_ray_misses':len(miss),'donor_archive':base['donor_archive'],'donor_archive_sha256':base['donor_archive_sha256'],'donor_license':base['donor_license'],'scope':'Existing wrap coordinates and material binding only. Lower rim height anchored; folds refitted to helmet at every new height. Same actual cloth/team material as sash. All other geometry/rigs/materials/poses unchanged.','author_review':'pending','installed':False}
(H/'manifest.json').write_text(json.dumps(record,indent=2));print('## R25 saved',record['candidate_sha256'],flush=True)
