"""R152G: torso selection from the human outfit's original skin semantics."""
from pathlib import Path
exec(compile((Path(__file__).resolve().parent/'body_sling_f.py').read_text(),str(Path(__file__).resolve().parent/'body_sling_f.py'),'exec'))
def torso_mask(objects,triangles):
 part=objects['Warrior_Part_Upper'];source=objects['Warrior_Outfit'];ids=np.array([int(v.value) for v in part.data.attributes['display_index'].data]);assert len(ids)==len(objects['BR_R89_Display_Warrior_Part_Upper'].data.vertices);assert ids.min()>=0 and ids.max()<len(source.data.vertices)
 names={g.index:g.name for g in source.vertex_groups};torso={'pelvis','spine_01','spine_02','spine_03','neck_01','Head','clavicle_l','clavicle_r'};selected=[]
 for index in ids:
  weights=[(names[w.group],w.weight) for w in source.data.vertices[int(index)].groups if w.group in names and names[w.group] not in ('Warrior_Skirt',)]
  total=sum(w for name,w in weights);selected.append(total>0 and sum(w for name,w in weights if name in torso)/total>.60)
 selected=np.array(selected);assert sum(selected)>1000,('Empty anatomy mapping',sum(selected));mask=np.all(selected[triangles],axis=1);assert sum(mask)>1000
 return mask
def torso_trees(objects,world,rot,off):
 sections=[]
 for name in BODY_NAMES:
  p,t=world(objects[name]);p=(p-off)@rot
  if name.endswith('Upper'):t=t[torso_mask(objects,t)]
  sections.append(p[t])
 triangles=np.concatenate(sections);a=triangles.reshape(-1,3);b=triangles[:,[1,2,0]].reshape(-1,3);den=b[:,2]-a[:,2];profiles=[];levels=np.arange(1.50,2.101,.01)
 for z in levels:
  q=np.divide(z-a[:,2],den,out=np.full(len(a),2.),where=abs(den)>1e-9);mask=(q>=0)&(q<=1);points=a[mask,:2]+(b-a)[mask,:2]*q[mask,None];profiles.append(hull2(points) if len(points)>3 else np.empty((0,2)))
 return {'profiles':profiles,'levels':levels}
