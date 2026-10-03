"""Rest-specific chest enclosure check in addition to native joint constraints.

The closed convex envelope is derived from nonempty, evaluated torso-core
vertices, excluding sleeves by weight. It detects containment as well as surface
proximity. It is conservative, not a physically exact collision model.
"""
import bpy,bmesh,math,json,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def evaluated(ob):
 e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
 try:
  names={g.index:g.name for g in ob.vertex_groups}
  return [(e.matrix_world@v.co, {names[g.group]:g.weight for g in v.groups}) for v in me.vertices]
 finally:e.to_mesh_clear()

def envelope(rig):
 s=rig.matrix_world@rig.pose.bones['upperarm_r'].head
 hip=rig.matrix_world@rig.pose.bones['pelvis'].head
 points=[co for co,w in evaluated(bpy.data.objects['Cataphract_Varangian_Torso_R1'])
         if sum(w.get(n,0) for n in ('pelvis','spine_01','spine_02','spine_03'))>.90
         and hip.z+.08<co.z<s.z-.015]
 if len(points)<100:raise ValueError('Empty/unverified chest core')
 bm=bmesh.new()
 for co in points:bm.verts.new(co)
 bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False)
 bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
 used={v for f in bm.faces for v in f.verts};q=[v.co.copy() for v in used]
 center=sum(q,Vector())/len(q);planes=[]
 for f in bm.faces:
  n=f.normal.copy();c=f.calc_center_median()
  if n.dot(c-center)<0:n=-n
  planes.append((n,n.dot(c)))
 tree=BVHTree.FromBMesh(bm);bm.free()
 return tree,planes,len(points)

def distance(co,tree,planes):
 # Test all hull halfspaces; a completely enclosed arm still fails.
 inside=all(n.dot(co)<=offset+1e-7 for n,offset in planes)
 result=tree.find_nearest(co)
 if result[0] is None:raise ValueError('Invalid chest envelope')
 return -result[3] if inside else result[3]

def inspect(rig):
 bpy.context.view_layer.update();tree,planes,count=envelope(rig)
 pb=rig.pose.bones
 s,e,w=[rig.matrix_world@pb[n].head for n in ('upperarm_r','lowerarm_r','hand_r')]
 # Character right is the negative posed chest lateral axis on this skeleton.
 lateral=(rig.matrix_world.to_3x3()@pb['spine_03'].matrix.to_3x3().col[0]).normalized()
 outward=-(e-s).dot(lateral)
 vertices={}
 forearm_meshes=json.loads(rig.get('cataphract_rest_forearm_meshes','["Male_Peasant_Arms","Cataphract_Varangian_Torso_R1"]'))
 for name in forearm_meshes:
  if bpy.data.objects[name].hide_render:raise ValueError('Guard selected hidden forearm '+name)
  selected=[co for co,weights in evaluated(bpy.data.objects[name])
            if sum(weights.get(n,0) for n in ('lowerarm_r','CAT_R1_ARM_R_Twist'))>.95]
  if len(selected)<20:raise ValueError('Empty/unverified forearm '+name)
  ds=[distance(v,tree,planes) for v in selected]
  vertices[name]={'vertices':len(ds),'inside':sum(d<0 for d in ds),'minimum_m':min(ds)}
 # Radius allows for the real sleeve around the elbow, instead of accepting a
 # centerline one millimetre outside the chest as an entire limb clearance.
 elbow_gap=distance(e,tree,planes)-.055
 centerline=[distance(e.lerp(w,i/20),tree,planes)-.045 for i in range(21)]
 failures=[]
 if outward<.035:failures.append('rest elbow points into chest')
 if s.z-e.z<.10:failures.append('rest elbow too high')
 if elbow_gap<.003:failures.append('elbow sleeve enters chest envelope')
 if min(centerline)<.003:failures.append('forearm capsule enters chest envelope')
 if any(v['inside'] or v['minimum_m']<.002 for v in vertices.values()):failures.append('visible forearm enters chest envelope')
 return {'pass':not failures,'failures':failures,'chest_core_vertices':count,
         'elbow_outward_m':outward,'elbow_below_shoulder_m':s.z-e.z,
         'elbow_sleeve_clearance_m':elbow_gap,'forearm_capsule_clearance_m':min(centerline),
         'visible_forearm':vertices}

def require(rig):
 report=inspect(rig)
 if not report['pass']:raise ValueError('Unsafe mounted rest pose: '+str(report))
 return report
