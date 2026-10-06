"""R23 copy (lord-attack-r23) of the R22 script; R22 header follows.
Reopen the R22 strike at quarter frames: R16 guard with the author-approved wrists.

Run on the protected R13 scene (author.py asserts its hash and initialises the
R16 guard there). argv[-1]: 'motion' audits Lord_R22_Strike_PRE_CLOTH.blend;
'cloth_trial_NN' audits that trial's review scene (motion shifted by its warm-up).
Same checks as audit_r21.py: native seal, step limits, equipped grips, torso
contact, boots above ground, jacket topology.
"""
from pathlib import Path
P=Path(__file__).parent
exec(compile((P/'author.py').read_text().split('rows=[]\nfor phase')[0],str(P/'author.py'),'exec'))
from approved_r22 import adopt_widened_wrists,equipped_observation_r22
ROOT=Path('D:/CodexArtBackups/lord-attack-r23');meta=json.loads((ROOT/'authoring_report.json').read_text())
mode=sys.argv[-1];info=json.loads((ROOT/mode/'cloth_report.json').read_text()) if mode.startswith('cloth_trial_') else meta
bpy.ops.wm.open_mainfile(filepath=info['candidate']);assert sha(info['candidate'])==info['candidate_sha256']
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];guard.rig=rig;adopt_widened_wrists(guard,rig)
scene=bpy.context.scene;weapon=bpy.data.objects['Lord_Drawn_Spathion'];skin=bpy.data.objects['Male_Peasant_Arms'];torso=bpy.data.objects['Lord_R14_Lamellar_Torso']
shift=info.get('frame_start',0) if mode.startswith('cloth_trial_') else 0
gripShift=originalSockets['l'][2]-(weaponLocal[:,2].min()+.045);originalSockets['l'][2]-=gripShift;originalSockets['r'][2]-=gripShift;sockets['l']=originalSockets['l'].copy()
samples=meta['samples'];rows=[];failures=[];prev=None;minFlex=180.;maxGrip=0.;maxBend=0.;topology=set()
for k in range(641):
 f=k/4;i=min(int(f),159);a=f-i
 sockets['r']=np.array(samples[i]['right_socket'])*(1-a)+np.array(samples[i+1]['right_socket'])*a
 scene.frame_set(int(f+shift),subframe=f+shift-int(f+shift));bpy.context.view_layer.update();problems=[];obs={}
 try:prev=guard.structural(prev,.25 if prev else None);obs=observe(weapon.matrix_world.copy());equipped_observation_r22(obs)
 except Exception as e:problems.append(str(e));prev=guard.pose()
 if obs:
  minFlex=min(minFlex,min(obs[s]['profiles']['signed_elbow_flex_deg'] for s in 'lr'));maxGrip=max(maxGrip,max(obs[s]['palm_error_mm'] for s in 'lr'))
  maxBend=max(maxBend,max(obs[s]['profiles']['actual_glove_to_forearm_deg'] for s in 'lr'))
 boots={s:float(gk.world_mesh(bpy.data.objects['Lord_Varangian_BootGreave_'+s.upper()])[0][:,2].min()) for s in 'lr'}
 if min(boots.values())<-.006:problems.append('Boot ground penetration')
 ev=bpy.data.objects['Male_Peasant_Body'].evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();topology.add((len(mesh.vertices),len(mesh.polygons)));ev.to_mesh_clear()
 if problems:failures.append(dict(frame=f,problems=problems))
 rows.append(dict(frame=f,arms=obs,boots=boots,problems=problems))
 if k%40==0:print('## R23 reopened',f,'failures',len(failures),flush=True)
out=Path(info['candidate']).parent/('verification_cloth.json' if shift else 'verification_motion.json')
out.write_text(json.dumps(dict(candidate_sha256=info['candidate_sha256'],samples=rows,minimum_elbow_flex_deg=minFlex,maximum_grip_error_mm=maxGrip,maximum_wrist_bend_deg=maxBend,body_topology=list(topology),failures=failures,measured_subset_passed=not failures,scope='R16 native seal with the author-approved wrist widening (approved_r22.py), step limits, equipped grips/torso contact, boots, jacket topology; quarter frames 0-160. Cape requires its separate simulation/contact review.'),indent=2))
print('## R23 audit',('passed' if not failures else f'FAILED {len(failures)}'),round(minFlex,3),round(maxGrip,3),round(maxBend,2),flush=True)
assert not failures,failures[:4]
