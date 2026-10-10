"""Two-phase diagnostic identifying actual new-seam contact targets."""
from pathlib import Path
code=Path(__file__).with_name('check.py').read_text();marker='rows=[];changed=[];minz=100;floor=[];areas=[];original_faces=1384'
assert code.count(marker)==1
exec(compile(code.split(marker)[0],str(Path(__file__).with_name('check.py')),'exec'))
report=[]
for f in (0,54):
 sc.frame_set(f);bpy.context.view_layer.update();v,tri,polys,tree=surface(o)
 upper={i for i,t in enumerate(tri) if any(j%n>=nc for j in t) and all(j%n<nc+6*34 for j in t)}
 for name in names:
  a,b,c,t=surface(bpy.data.objects[name]);pairs=[(i,j) for i,j in tree.overlap(t) if i in upper]
  if pairs:
   ids=sorted({k%n for i,j in pairs for k in tri[i]});report.append({'frame':f,'body':name,'pairs':len(pairs),'base_cloth_ids':ids,'base_coordinates':[[i,*o.data.shape_keys.key_blocks[f'Joined fitted cloth {f:03}'].data[i].co] for i in ids]})
record('contact_probe.json',{'candidate_sha256':r['candidate_sha256'],'rows':report,'scope':'Only0 and54 actual upper-seam diagnostic; not whole-action clearance'})
print([(x['frame'],x['body'],x['pairs'],len(x['base_cloth_ids'])) for x in report],flush=True)
