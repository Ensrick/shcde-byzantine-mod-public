"""Audition rigid shield planes around the original grip axis, never move hand."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(R/'art/tools')];import gear_kit as gk
m=json.loads((H/'manifest.json').read_text());bpy.ops.wm.open_mainfile(filepath=m['source']);bpy.context.view_layer.update()
with bpy.data.libraries.load(m['shield_import_probe']['prepared'],link=False) as (a,b):b.objects=[m['shield_import_probe']['objects'][0]['object']]
ob=b.objects[0];bpy.context.scene.collection.objects.link(ob)
rig=bpy.data.objects[m['rig']];hf=rig.matrix_world@rig.pose.bones['hand_l'].matrix;up=(hf.to_3x3()@(-Vector(m['hand_grip_axis_local']))).normalized();out=(hf.to_3x3()@Vector((-.9887530208,0,-.1495576203))).normalized();out=(out-up*out.dot(up)).normalized();anchor=hf@Vector(m['hand_grip_local']);points=[v.co.copy() for v in ob.data.vertices];polys=[list(p.vertices) for p in ob.data.polygons];trees={}
for other in bpy.context.scene.objects:
 if other.type=='MESH' and not other.hide_render and other.name!=ob.name and any(s in other.name.lower() for s in ('horse','head','armor','lamellar','boot','hand','sash')):trees[other.name]=gk.world_bvh(other)
records=[]
for angle in (-10,-15,-20,-25,-30):
 d=Quaternion(up,math.radians(angle))@out;right=up.cross(d).normalized();rotation=Matrix((right,-d,up)).transposed().to_4x4()
 for diameter in (.56,.54,.52):
  for offset in (.044,.05,.06):
   fit=Matrix.Translation(anchor+d*offset)@rotation@Matrix.Scale(diameter/2.7412517070770264,4);tree=BVHTree.FromPolygons([fit@p for p in points],polys);contacts={n:len(tree.overlap(t)) for n,t in trees.items()};contacts={n:c for n,c in contacts.items() if c};rec={'angle_deg':angle,'diameter_m':diameter,'offset_m':offset,'contacts':contacts,'total':sum(contacts.values()),'out':list(d),'fit':list(map(list,fit))};records.append(rec);print('## fit',angle,diameter,offset,rec['total'],flush=True)
valid=[r for r in records if r['total']==0];selected=min(valid,key=lambda r:500*(.56-r['diameter_m'])+abs(r['angle_deg'])+1000*(r['offset_m']-.044)) if valid else None
(H/'fit_probe.json').write_text(json.dumps({'selected':selected,'auditions':records},indent=2));print('## selected',json.dumps(selected),flush=True)
