"""R152I: one closed convex torso/cape surface bridges folds and open neckline."""
from pathlib import Path
exec(compile((Path(__file__).resolve().parent/'body_sling_h.py').read_text(),str(Path(__file__).resolve().parent/'body_sling_h.py'),'exec'))
import bmesh
def body_hull(objects,world,rot,off):
 points=[]
 for name in BODY_NAMES:
  p,t=world(objects[name]);p=(p-off)@rot
  if name.endswith('Upper'):
   # Top shoulder fitting must not select the hood/head or arm geometry.
   source=objects['Warrior_Outfit'];part=objects['Warrior_Part_Upper'];ids=np.array([int(v.value) for v in part.data.attributes['display_index'].data]);names={g.index:g.name for g in source.vertex_groups};allowed={'pelvis','spine_01','spine_02','spine_03','clavicle_l','clavicle_r'};selected=[]
   for index in ids:
    w=[(names[g.group],g.weight) for g in source.data.vertices[int(index)].groups if g.group in names and names[g.group]!='Warrior_Skirt'];total=sum(v for n,v in w);selected.append(total>0 and sum(v for n,v in w if n in allowed)/total>.6)
   p=p[np.array(selected)]
  points.extend(p)
 assert len(points)>2000,'Empty torso/cape hull'
 bm=bmesh.new()
 for point in points:bm.verts.new(point)
 bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False);bm.verts.ensure_lookup_table();bm.verts.index_update();p=np.array([tuple(v.co) for v in bm.verts]);t=np.array([(f.verts[0].index,f.verts[i].index,f.verts[i+1].index) for f in bm.faces for i in range(1,len(f.verts)-1)]);bm.free();assert len(t)>50
 return p,t
def torso_trees(objects,world,rot,off):
 p,t=body_hull(objects,world,rot,off);triangles=p[t];a=triangles.reshape(-1,3);b=triangles[:,[1,2,0]].reshape(-1,3);den=b[:,2]-a[:,2];profiles=[];levels=np.arange(1.50,2.151,.01)
 for z in levels:
  q=np.divide(z-a[:,2],den,out=np.full(len(a),2.),where=abs(den)>1e-9);mask=(q>=0)&(q<=1);points=a[mask,:2]+(b-a)[mask,:2]*q[mask,None];profiles.append(hull2(points) if len(points)>3 else np.empty((0,2)))
 return {'profiles':profiles,'levels':levels,'top':BVHTree.FromPolygons(p,t,all_triangles=True)}
_last_envelope=None
_base_torso=torso_trees
def torso_trees(objects,world,rot,off):
 global _last_envelope
 _last_envelope=_base_torso(objects,world,rot,off);return _last_envelope
def top_tree(objects,world,rot,off):return _last_envelope['top']
