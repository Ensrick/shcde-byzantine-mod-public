"""Resolve local sleeve contacts outward without changing the protected actor."""
from pathlib import Path
exec(compile((Path(__file__).resolve().parent/'body_sling_l.py').read_text(),str(Path(__file__).resolve().parent/'body_sling_l.py'),'exec'))
_surface_fit=fit
def fit(bottom,axis,rot,off,objects,world,shapes):
 p,f,rp,rf,info=_surface_fit(bottom,axis,rot,off,objects,world,shapes)
 initial=p.copy();tri=np.array([(face[0],face[j],face[j+1]) for face in f for j in range(1,len(face)-1)])
 trees=[]
 for name in ('BR_R89_Display_Warrior_Part_Upper','BR_R89_Display_Male_Peasant_Arms','BR_R89_Loop_Fitted_Cloth'):
  a,t=world(objects[name]);trees.append(BVHTree.FromPolygons(a,t,all_triangles=True))
 count=len(p)//6;local=(p-off)@rot;norm=local-np.column_stack([np.zeros(len(p)),np.full(len(p),-.20),local[:,2]])
 high=local[:,2]>1.98;norm[high]=np.array([0,0,1.]);norm/=np.linalg.norm(norm,axis=1)[:,None];norm=norm@rot.T
 left=[]
 for step in range(40):
  ribbon_tree=BVHTree.FromPolygons(p,tri,all_triangles=True);pairs=[pair for tree in trees for pair in ribbon_tree.overlap(tree)]
  if not pairs:break
  sections=sorted({int(v)//6 for a,b in pairs for v in tri[a]});weights=np.zeros(count)
  for section in sections:
   for delta in range(-6,7):
    i=section+delta
    if 0<i<count-1:weights[i]=max(weights[i],float(np.exp(-delta*delta/12.)))
  p+=norm*np.repeat(weights,6)[:,None]*.002
 left=[len(BVHTree.FromPolygons(p,tri,all_triangles=True).overlap(tree)) for tree in trees]
 info.update({'sleeve_resolve_steps':step,'max_equipment_clearance_offset_m':float(np.linalg.norm(p-initial,axis=1).max()),'remaining_fit_contact_pairs':left})
 return p,f,rp,rf,info
