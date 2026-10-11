"""Limit the static outfit fit to sewn shoulder rows, preserve free gait dynamics."""
from pathlib import Path
import bpy,json,sys,numpy as np,shutil
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';sys.path[:0]=[str(H),str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import common as c,gear_kit as gk
from native_keys import keys
gait=sys.argv[-1];rf=H/(gait+'_scene_receipt.json');rec=json.loads(rf.read_text());p=R/rec['scene'];assert c.sha(p)==rec['scene_sha256'];backup=W/(gait+'_Before_Root_Only_Cape_Fit.blend');assert not backup.exists();shutil.copy2(p,backup);old=np.load(R/rec['cloth_raw_file']);local=old['offset_chest_local'].copy();weights=np.zeros(285);weights[:15]=1;weights[15:30]=.5;local*=weights[:,None]
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];cape=bpy.data.objects['R92_Cataphract_Native_Cloth_Cloak_R1'];samples=[];rows=[]
for i,f in enumerate(range(0,129,2)):
 s.frame_set(f);bpy.context.view_layer.update();M=np.array((rig.matrix_world@rig.pose.bones['spine_03'].matrix).to_3x3());samples.append(old['source'][i]+local@M.T)
samples=np.array(samples);keys(cape,samples,list(range(0,129,2)),'R92_Shoulder_Fitted_Approved_Dynamics_');cape.data.vertices.foreach_set('co',samples[0].astype(np.float32).ravel());cape.data.update()
for f in range(0,129,2):
 s.frame_set(f);bpy.context.view_layer.update();tree=gk.FrameTrees();rows.append({'frame':f,'contacts':{n:tree.overlap(cape,bpy.data.objects[n]) for n in ['R92_Cataphract_R83_Full_Original_Torso','R50_Physics_Cataphract_R7_Hind_Quarter_Armor','Cataphract_R13_Upper_Tail_Lamellar_Closure']}})
np.savez_compressed(W/(gait+'_root_only_cape.npz'),raw=samples,source=old['source'],offset_chest_local=local,weights=weights)
rec['all_saved_mesh_hashes'][cape.name]=c.mesh_hash(cape);rec['cloth_raw_file']=(W/(gait+'_root_only_cape.npz')).relative_to(R).as_posix();rec['cloth_sample_start']=0;rec['cape_solver']='Approved cached gait dynamics, only sewn shoulder row fit(15 full/15 half,255 free unchanged). Static all-surface drape fit rejected for rear armor contacts. No new native dynamic solve.';rec['cape_fit_max_m']=float(np.linalg.norm(local,axis=1).max());rec['cape_root_only_contact_checks']=rows
s.frame_set(0);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True);rec['scene_sha256']=c.sha(p);rf.write_text(json.dumps(rec,indent=2)+'\n');print('## R92 root-only cape contacts',gait,{n:max(x['contacts'][n] for x in rows) for n in rows[0]['contacts']},flush=True)
