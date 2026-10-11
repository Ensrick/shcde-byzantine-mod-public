from pathlib import Path
import bpy,sys,json,hashlib,importlib.util,numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';W.mkdir(exist_ok=True)
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c
receipt=json.loads((H.parent/'scale_actions_r94/downward_scene_receipt.json').read_text())
src=R/receipt['scene']; assert c.sha(src)==receipt['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src))
spec=importlib.util.spec_from_file_location('r105_shield_loader',H.parent/'shield_packages_r100/load.py');loader=importlib.util.module_from_spec(spec);spec.loader.exec_module(loader)
carrier=bpy.data.objects['Cataphract_Shield'];pack=loader.append_variant('almond_kite/chevrons_white',carrier)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];pb=rig.pose.bones
def point(m,p):return list(m@p)
def frame(f):bpy.context.scene.frame_set(f);bpy.context.view_layer.update()
out={'source':receipt['scene'],'sha256':receipt['scene_sha256'],'phases':[]}
for f in [0,13,24,50,100]:
 frame(f);lo=rig.matrix_world@pb['lowerarm_l'].matrix;hand=rig.matrix_world@pb['hand_l'].matrix
 row={'frame':f,'joints':{n:point(rig.matrix_world,pb[n].head) for n in ['upperarm_l','lowerarm_l','hand_l']},'lower_matrix':c.matrix(lo),'hand_matrix':c.matrix(hand),'carrier_matrix':c.matrix(carrier.matrix_world),'parts':[]}
 for o in pack['parts']:
  v,t=gk.world_mesh(o);vl=(np.c_[v,np.ones(len(v))]@np.array(lo.inverted()).T)[:,:3]
  vals,axes=np.linalg.eigh(np.cov(vl.T));row['parts'].append({'name':o.name,'source':pack['entry']['mesh_checks'][o.name]['source_part'],'bounds_lower_local':[vl.min(0).tolist(),vl.max(0).tolist()],'mean_lower_local':vl.mean(0).tolist(),'pca_values':vals.tolist(),'pca_axes_columns':axes.tolist()})
 gloves=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2'];v,t=gk.world_mesh(gloves);ev=gloves.evaluated_get(bpy.context.evaluated_depsgraph_get());ids=[x.index for x in ev.data.vertices if sum(g.weight for g in x.groups if gloves.vertex_groups[g.group].name=='hand_l')>.999];assert len(ev.data.vertices)==len(v) and len(ids)>40
 gh=(np.c_[v[ids],np.ones(len(ids))]@np.array(hand.inverted()).T)[:,:3];row['glove_hand_local']={'count':len(ids),'bounds':[gh.min(0).tolist(),gh.max(0).tolist()],'mean':gh.mean(0).tolist()}
 out['phases'].append(row)
(H/'attachment_probe.json').write_text(json.dumps(out,indent=2)+'\n')
print('## R105 attachment axes inventoried, no scene saved',flush=True)
