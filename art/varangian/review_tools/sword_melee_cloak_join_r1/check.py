"""Reopened actual shell contact/continuity audit; immutable full reports."""
import bpy,sys,math,json
from pathlib import Path
from collections import Counter
from mathutils.bvhtree import BVHTree
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
r=json.loads((OUT/'manifest.json').read_text());candidate=OUT/r['candidate'];assert sha(candidate)==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False)
sc=bpy.context.scene;bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
o=bpy.data.objects[r['garment']];nc=r['original_wrap_vertices'];n=len(o.data.vertices)
edges=Counter(tuple(sorted((a,b))) for p in o.data.polygons for a,b in zip(p.vertices,list(p.vertices)[1:]+list(p.vertices)[:1]))
assert all(edges[tuple(sorted((a,b)))]==2 for a,b in zip(r['seam'],r['seam'][1:]))
assert all(x<=2 for x in edges.values())
def surface(obj):
 e=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@p.co for p in m.vertices];tri=[tuple(p.vertices) for p in m.loop_triangles];polys=[p.polygon_index for p in m.loop_triangles];e.to_mesh_clear()
 assert v and tri and all(math.isfinite(x) for p in v for x in p),obj.name
 return v,tri,polys,BVHTree.FromPolygons(v,tri,all_triangles=True)
names=['Varangian_Armour_Torso','Varangian_Armour_BG','Male_Peasant_Arms','CC0_Head_Only','Varangian_Helmet_Steel','Varangian_Helmet_Silver','Varangian_Helmet_Gold','Varangian_Helmet_Mail','Varangian_Helmet_Coif','Varangian_Core_sword_shield_Weapon','Varangian_Core_sword_shield_Shield']
rows=[];changed=[];minz=100;floor=[];areas=[];original_faces=1384
cape_width=r.get('cape_seam_count',34)
seam_start=1384+720 if r.get('bridge_faces') else None
seam_rows=[];gap_rows=[];settings=json.loads((OUT/'physics_setup.json').read_text()) if (OUT/'physics_setup.json').exists() else None
for f in range(163):
 sc.frame_set(f);bpy.context.view_layer.update();v,tri,polys,tree=surface(o)
 low=min(p.z for i,p in enumerate(v) if i%n>=nc);minz=min(minz,low)
 if low<-.00001:floor.append({'frame':f,'minimum_cape_shell_z':low})
 # Only topology of new upper six rows is claimed as newly fitted cloth.
 newupper={i for i,t in enumerate(tri) if any(j%n>=nc for j in t) and all(j%n<nc+6*cape_width for j in t)}
 seam_tri={i for i,pi in enumerate(polys) if seam_start is not None and pi%len(o.data.polygons)>=seam_start}
 if settings:
  pts=[Vector(p.co) for p in o.data.shape_keys.key_blocks[f'Joined fitted cloth {f:03}'].data]
  gap_rows.append({'frame':f,'maximum_spring_edge_length_m':max((pts[a]-pts[b]).length for a,b in settings['sewing_edges'])})
 for name in names:
  a,b,c,t=surface(bpy.data.objects[name]);pairs=tree.overlap(t)
  if pairs:
   count=sum(i in newupper for i,j in pairs);seam_count=sum(i in seam_tri for i,j in pairs);row={'frame':f,'body':name,'all_triangle_pairs':len(pairs),'changed_upper_triangle_pairs':count,'new_seam_triangle_pairs':seam_count};rows.append(row)
   if count:changed.append(row)
   if seam_count:seam_rows.append(row)
 if f%30==0:print('CONTACTS',f,'new_upper_rows',len(changed),'floor',len(floor),flush=True)
record('native_checks.json',{'candidate_sha256':r['candidate_sha256'],'frames':[0,162],'native_samples':163,'seam_shared_edges':33,'seam_edges_all_two_faces':True,'nonmanifold_edges':[],'minimum_cape_shell_z':minz,'all_contact_rows':rows,'changed_upper_contact_rows':changed,'new_seam_contact_rows':seam_rows,'spring_gap_rows':gap_rows,'floor_issues':floor,'passed_new_upper_and_floor':not changed and not floor,'passed_new_seam_and_floor':not seam_rows and not floor,'limits':'Actual displayed Solidify triangles at all integer frames; whole garment contact rows retained. Upper cape six-row and new bridge gates separate from whole garment. No penetration-depth/full-containment/subframe/self-contact certification. Consult candidate manifest for fitted replay vs fresh coupled native physics method.'})
print('CHECK_COMPLETE','new_upper',len(changed),'floor',len(floor),flush=True)
