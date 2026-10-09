"""Compare donor and Lord-specific shoulder garments without changing either."""
import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
source=Path(bpy.data.filepath);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];scene=bpy.context.scene
names=['R2 physical cloak | Shoulder wrap','Broad shoulder drape and clasp fronts']
assert all(n in bpy.data.objects for n in names)
garments=[bpy.data.objects[n] for n in names]
body=[o for o in scene.objects if o.type=='MESH' and not o.hide_render and o not in garments and 'Cloak' not in o.name and 'cloak' not in o.name]
rows=[]
for f in [0,20,30,40,60,90,130,162]:
 scene.frame_set(f);bpy.context.view_layer.update();T=(rig.matrix_world@rig.pose.bones['spine_03'].matrix).inverted()
 for o in garments:
  v,t=gk.world_mesh(o);tree=gk.world_bvh(o);contacts={b.name:len(tree.overlap(gk.world_bvh(b))) for b in body if len(b.data.vertices)}
  rows.append(dict(frame=f,object=o.name,hidden=o.hide_render,vertices=len(v),bounds=[v.min(0).tolist(),v.max(0).tolist()],minimum_z=float(v[:,2].min()),chest_relative_centroid=list(T@o.matrix_world.translation),contacts={k:n for k,n in contacts.items() if n},modifiers=[dict(type=m.type,name=m.name,enabled=m.show_viewport) for m in o.modifiers]))
result=dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),observations=rows,
 scope='Read-only original approved0-162 death scene, actual thick mantle surfaces at8 diagnostic times. Hidden Broad placement and displayed R2 donor compared. Not complete cloak acceptance or continuous contacts.')
out=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14/original_mantle_comparison.json');assert not out.exists();out.write_text(json.dumps(result,indent=2));print('## Original mantle comparison',len(rows),flush=True)
