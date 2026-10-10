"""Reproduce actual source cloak contacts before attributing new candidate failures."""
from pathlib import Path
code=Path(__file__).with_name('check.py').read_text();marker='rows=[];changed=[];minz=100;floor=[];areas=[];original_faces=1384'
assert code.count(marker)==1
exec(compile(code.split(marker)[0],str(Path(__file__).with_name('check.py')),'exec'))
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False);sc=bpy.context.scene;bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
rows=[]
for f in (0,5,54):
 sc.frame_set(f);bpy.context.view_layer.update()
 for cloth_name in (WRAP,CAPE):
  obj=bpy.data.objects[cloth_name];count=len(obj.data.vertices);v,tri,polys,tree=surface(obj)
  for body_name in ('Varangian_Armour_Torso','Varangian_Armour_BG'):
   a,b,c,t=surface(bpy.data.objects[body_name]);pairs=tree.overlap(t)
   rows.append({'frame':f,'cloth':cloth_name,'body':body_name,'pairs':len(pairs),'cape_upper_six_rows':sum(all(k%count<6*41 for k in tri[i]) for i,j in pairs) if cloth_name==CAPE else None})
record('source_contact_probe.json',{'source_sha256':SOURCE_SHA,'rows':rows,'scope':'Original displayed-thickness cloth at0,5,54, actual torso/BG; limited causal diagnostic, not full baseline coverage'})
print(rows,flush=True)
