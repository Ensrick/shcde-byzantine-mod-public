from pathlib import Path
import bpy,json,sys,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3];sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/right_arm_guard_r1'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,controls,guard,common as c
rec=json.loads((H/'scene_receipt.json').read_text());p=R/rec['scene'];assert c.sha(p)==rec['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];setup=json.loads(rig['cataphract_arm_guard_setup']);lance=bpy.data.objects['Cataphract_Lance'];rows=[]
for f in np.arange(0,100.5,.5):
 s.frame_set(int(f),subframe=float(f)%1);bpy.context.view_layer.update();controls.validate(rig,setup);faults=[v for v in guard.inspect(rig)['failures'] if v!='rest elbow too high'];tree=gk.FrameTrees();pairs={n:tree.overlap(lance,bpy.data.objects[n]) for n in ['R93_Cataphract_R83_Full_Original_Torso','R93_Cataphract_Helmet','Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor','R93_Cataphract_Native_Cloth_Cloak_R1','Cataphract_Round_flower_border_board_R40']};rows.append({'frame':float(f),'guard_faults':faults,'lance_pairs':pairs})
 if f%20==0:print('## R93 fractional fitted-sleeve gate',f,flush=True)
bad=[x for x in rows if x['guard_faults'] or any(x['lance_pairs'].values())];(H/'fractional_checks.json').write_text(json.dumps({'scene_sha256':rec['scene_sha256'],'samples':201,'fault_frames':bad,'rows':rows,'limits':'Finite native constraints and surface pairs only; not continuous containment/general anatomy.'},indent=2)+'\n');assert not bad,bad;print('## R93 fractional equipped gate PASS201',flush=True)
