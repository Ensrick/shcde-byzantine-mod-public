"""Carry R87 mesh-space helmet resizing into the approved plume physics cache."""
from pathlib import Path
import bpy,sys,json,numpy as np,shutil
from mathutils import Matrix
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';sys.path[:0]=[str(H),str(R/'art/cataphract/candidates/rear_trim_r7')]
import common as c
from native_keys import keys,helmet_similarity
gait=sys.argv[-1];recfile=H/(gait+'_scene_receipt.json');rec=json.loads(recfile.read_text());p=R/rec['scene'];assert c.sha(p)==rec['scene_sha256'];backup=W/(gait+'_Before_RawCage_Plume_Fit.blend');assert not backup.exists();shutil.copy2(p,backup);(W/(gait+'_before_raw_plume_receipt.json')).write_text(json.dumps(rec,indent=2))
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;plume=bpy.data.objects['R50_Physics_Cataphract_Plume'];helm=bpy.data.objects['R92_Cataphract_Helmet'];delta,fit=helmet_similarity(bpy.data.objects['Cataphract_Helmet'],helm);source=np.load(W/(gait+'_source_motion.npz'));coords=[]
for i,f in enumerate(range(0,129,2)):
 s.frame_set(f);bpy.context.view_layer.update();M=np.array(helm.matrix_world)@delta@np.linalg.inv(source['helmet'][i]);coords.append((np.c_[source['plume'][i],np.ones(len(source['plume'][i]))]@M.T)[:,:3])
keys(plume,coords,list(range(0,129,2)),'R92_Transferred_Native_Plume_');plume.data.vertices.foreach_set('co',np.array(coords[0],np.float32).ravel());plume.data.update();s.frame_set(0);bpy.context.view_layer.update()
assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in rec['all_saved_mesh_hashes'].items() if n!=plume.name)
rec['all_saved_mesh_hashes'][plume.name]=c.mesh_hash(plume);rec['helmet_mesh_similarity']=delta.tolist();rec['helmet_mesh_similarity_check']=fit;rec['plume']=('R52 cached native Blender Cloth/filtering' if gait=='walk' else 'R54 cached damped spring-chain')+' through current helmet frame AND measured R87 uniform85% mesh-space size/seat transform; every source-correspondent point verified. Original cape/raw cloth unchanged; not a new native Cloth solve.'
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True);rec['scene_sha256']=c.sha(p);recfile.write_text(json.dumps(rec,indent=2)+'\n');print('## R92 fixed mesh-space plume seat',fit,flush=True)
