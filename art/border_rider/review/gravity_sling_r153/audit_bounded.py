"""Same saved-source audit with spatial culling and bounded progress receipts."""
from pathlib import Path
O=Path(__file__).resolve().parent
source=(O/'audit_saved.py').read_text(encoding='utf-8')
old="  tree=BVHTree.FromPolygons(q,u,all_triangles=True)\n  if pole_tree.overlap(tree):hits.append(n)\n  if band_tree.overlap(tree):bhits.append(n)"
new="  lo=q.min(0);hi=q.max(0);pole_possible=not(np.any(p.max(0)<lo) or np.any(p.min(0)>hi));band_possible=not(np.any(sp.max(0)<lo) or np.any(sp.min(0)>hi))\n  if not pole_possible and not band_possible:continue\n  tree=BVHTree.FromPolygons(q,u,all_triangles=True)\n  if pole_possible and pole_tree.overlap(tree):hits.append(n)\n  if band_possible and band_tree.overlap(tree):bhits.append(n)"
assert source.count(old)==1;source=source.replace(old,new)
old=" if count%60==0:print('## AUDIT',ident,count,'pole',len(failures),'band',len(sling_hits),flush=True)"
new=" if count%30==0:\n  (O/(ident+'_audit_progress_D.json')).write_text(json.dumps({'samples':count,'pole_hits':failures,'sling_hits':sling_hits})+'\\n',encoding='utf-8');print('## AUDIT',ident,count,'pole',len(failures),'band',len(sling_hits),flush=True)"
assert source.count(old)==1;source=source.replace(old,new)
exec(compile(source,str(O/'audit_saved.py'),'exec'))
