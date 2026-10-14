"""Actual evaluated mixed elbow skin against disjoint chest triangles.

The initial audit's self-overlap pairs included shared triangles; never treat
those as penetration. These partitions are disjoint by frozen skin weights.
Bone-space outward/skin-nearest evidence is separate from surface crossings.
"""
import bpy
from mathutils.bvhtree import BVHTree
def surface(n):
 o=bpy.data.objects[n];e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@p.co for p in m.vertices];t=[tuple(p.vertices) for p in m.loop_triangles];w=[{o.vertex_groups[g.group].name:g.weight for g in p.groups} for p in m.vertices];e.to_mesh_clear();return v,t,w
def armweight(w,side):return sum(v for n,v in w.items() if n.endswith('_'+side) and n.startswith(('upperarm','lowerarm','clavicle','hand')))
def deform_armweight(w,side):return sum(v for n,v in w.items() if n.endswith('_'+side) and n.startswith(('upperarm','lowerarm','hand')))

def elbow_report(rig):
 e=rig.matrix_world@rig.pose.bones['lowerarm_r'].head;tv,tt,tw=surface('Varangian_Armour_Torso');body=[t for t in tt if max(deform_armweight(tw[i],'r')+deform_armweight(tw[i],'l') for i in t)<=.01];assert len(body)>100;tree=BVHTree.FromPolygons(tv,body,all_triangles=True);out={'chest_triangles':len(body),'elbow_nearest_chest_m':tree.find_nearest(e)[3],'parts':{}}
 for n in ['Male_Peasant_Arms','Varangian_Armour_BG','Varangian_Armour_Torso']:
  v,t,w=surface(n);ids={i for i,a in enumerate(w) if a.get('upperarm_r',0)+a.get('lowerarm_r',0)>.02 and (v[i]-e).length<.15};armtris=[a for a in t if all(armweight(w[i],'r')>.02 for i in a) and any(i in ids for i in a)];pairs=BVHTree.FromPolygons(v,armtris,all_triangles=True).overlap(tree) if armtris else []
  out['parts'][n]={'elbow_vertices':len(ids),'mixed_elbow_vertices':sum(w[i].get('lowerarm_r',0)<=.75 for i in ids),'elbow_triangles':len(armtris),'disjoint_chest_pairs':len(pairs),'nearest_elbow_skin_chest_m':min(tree.find_nearest(v[i])[3] for i in ids) if ids else None}
 assert out['parts']['Varangian_Armour_Torso']['mixed_elbow_vertices']>50 and out['parts']['Varangian_Armour_Torso']['elbow_triangles']>100
 return out
