"""Only actual spine/pelvis/clavicle-weighted outfit vertices; no cloak or arms."""
import numpy as np,bmesh
_selection=None
def hull(objects,world,rot,off):
 global _selection
 if _selection is None:
  src=objects['Warrior_Outfit'];part=objects['Warrior_Part_Upper'];ids=[int(v.value) for v in part.data.attributes['display_index'].data];names={g.index:g.name for g in src.vertex_groups};allowed={'pelvis','spine_01','spine_02','spine_03','clavicle_l','clavicle_r'};chosen=[]
  for index in ids:
   w=[(names[g.group],g.weight) for g in src.data.vertices[index].groups if g.group in names and names[g.group]!='Warrior_Skirt'];total=sum(v for n,v in w);chosen.append(total>0 and sum(v for n,v in w if n in allowed)/total>.65)
  _selection=np.array(chosen);assert _selection.sum()>80,('Empty actual anatomical torso',_selection.sum());print('## R157 ACTUAL TORSO VERTICES',int(_selection.sum()),flush=True)
 p,_=world(objects['BR_R89_Display_Warrior_Part_Upper']);p=(p[_selection]-off)@rot;bm=bmesh.new()
 for point in p:bm.verts.new(point)
 bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False);bm.verts.ensure_lookup_table();bm.verts.index_update();p=np.array([tuple(v.co) for v in bm.verts]);t=np.array([(f.verts[0].index,f.verts[i].index,f.verts[i+1].index) for f in bm.faces for i in range(1,len(f.verts)-1)]);bm.free();return p,t
