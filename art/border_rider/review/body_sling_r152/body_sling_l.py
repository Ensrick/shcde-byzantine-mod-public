"""R152L: surface-following subdivisions through the shoulder edge/recovery."""
from pathlib import Path
exec(compile((Path(__file__).resolve().parent/'body_sling_k.py').read_text(),str(Path(__file__).resolve().parent/'body_sling_k.py'),'exec'))
_original_hull=body_hull
def body_hull(objects,world,rot,off):
 p,t=_original_hull(objects,world,rot,off);source=objects['Warrior_Outfit'];part=objects['Warrior_Part_Upper'];ids=np.array([int(v.value) for v in part.data.attributes['display_index'].data]);names={g.index:g.name for g in source.vertex_groups};upper,_=world(objects['BR_R89_Display_Warrior_Part_Upper']);upper=(upper-off)@rot;extra=[]
 for j,index in enumerate(ids):
  if upper[j,2]>2.145:continue
  weights=[(names[g.group],g.weight) for g in source.data.vertices[int(index)].groups if g.group in names and names[g.group]!='Warrior_Skirt'];total=sum(w for n,w in weights)
  if total and sum(w for n,w in weights if n in ('Head','neck_01'))/total>.6:extra.append(upper[j])
 bm=bmesh.new()
 for point in np.concatenate([p,np.array(extra).reshape(-1,3)]):bm.verts.new(point)
 bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False);bm.verts.ensure_lookup_table();bm.verts.index_update();points=np.array([tuple(v.co) for v in bm.verts]);faces=np.array([(f.verts[0].index,f.verts[i].index,f.verts[i+1].index) for f in bm.faces for i in range(1,len(f.verts)-1)]);bm.free();return points,faces
_rough_fit=fit
def fit(bottom,axis,rot,off,objects,world,shapes):
 p,f,rp,rf,info=_rough_fit(bottom,axis,rot,off,objects,world,shapes);rows=p.reshape(-1,6,3);out=[];faces=[];hull=_last_envelope['top']
 for i in range((len(rows)-1)*4+1):
  index=min(len(rows)-2,i//4);q=i/4-index;row=rows[index]*(1-q)+rows[index+1]*q
  for point in row:
   point=point.copy()
   if i not in (0,(len(rows)-1)*4):
    local=rot.T@(point-off);near,n,k,d=hull.find_nearest(Vector(local));near=np.array(near);n=np.array(n)
    if n@(near-np.array([0,-.20,1.85]))<0:n=-n
    if (local-near)@n<.020:point=rot@(near+n*.024)+off
   out.append(point)
 count=len(out)//6
 for i in range(count-1):
  for j in range(6):faces.append((i*6+j,(i+1)*6+j,(i+1)*6+(j+1)%6,i*6+(j+1)%6))
 faces.extend((tuple(reversed(range(6))),tuple((count-1)*6+j for j in range(6))))
 info.update({'cross_section_vertices':6,'body_section_start':32,'body_section_end':613,'surface_substeps':4});return np.array(out),faces,rp,rf,info
