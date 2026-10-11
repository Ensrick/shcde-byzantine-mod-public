"""Read-only source-coordinate correspondence for restoring authored neck surface."""
from pathlib import Path
import bpy,json,numpy as np,hashlib
from mathutils.kdtree import KDTree
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');S=json.loads((H.parent.parent/'design_r92/scene_receipt.json').read_text())
bpy.ops.wm.open_mainfile(filepath=S['scene']);h=bpy.data.objects['CC0_Head_Only'];v=np.array([p.co[:] for p in h.data.vertices]);
for i,p in zip(S['assembly']['lower_neck_changed'],S['assembly']['lower_neck_original']):v[i]=p
used=sorted({i for p in h.data.polygons for i in p.vertices});groupweights=[{h.vertex_groups[q.group].name:q.weight for q in p.groups} for p in h.data.vertices];dst=v.copy()
srcpath=R/'art/shared_humanoid/assets/Superhero_Male_FullBody.gltf';bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(srcpath));o=bpy.data.objects['SuperHero_Male'];src=np.array([p.co[:] for p in o.data.vertices]);src[:,2]*=.9
k=KDTree(len(src))
for i,p in enumerate(src):k.insert(p,i)
k.balance();pairs=[(i,k.find(dst[i])[1],k.find(dst[i])[2]) for i in used];err=np.array([x[2] for x in pairs]);selected=[x for x in pairs if x[2]<1e-5];zdelta=np.median(np.array([dst[i]-src[j] for i,j,d in pairs]),axis=0)
out=dict(source_gltf=str(srcpath),native_source=S['scene'],src_vertices=len(src),destination_vertices=len(dst),destination_face_bearing=len(used),source_map='Source glTF imported by Blender native I/O, bind coordinate Z*0.9, XY unchanged',error=dict(min=float(err.min()),median=float(np.median(err)),max=float(err.max()),within_10um=len(selected)),median_delta=zdelta.tolist(),raw_destination_bounds=[dst[used].min(0).tolist(),dst[used].max(0).tolist()],raw_source_bounds=[src.min(0).tolist(),src.max(0).tolist()],matches=selected,groups_lower_band=[dict(original_id=i,coord=dst[i].tolist(),weights=groupweights[i]) for i in used if dst[i,2]<1.435])
(H/'source_correspondence.json').write_text(json.dumps(out,indent=2));print('## source match',{k:x for k,x in out.items() if k not in ['matches','groups_lower_band']},flush=True)
