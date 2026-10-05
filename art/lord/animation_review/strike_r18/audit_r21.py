"""Reopen complete R21 native motion at half-frame intervals, original R13 seal."""
from pathlib import Path
P=Path(__file__).parent
exec(compile((P/'author.py').read_text().split('rows=[]\nfor phase')[0],str(P/'author.py'),'exec'))
OUT=Path('D:/CodexArtBackups/lord-attack-r21');meta=json.loads((OUT/'authoring_report.json').read_text())
# Mode 'cloth_trial_N' audits that trial's own report (Claude 2026-10-05); bare 'cloth' kept for history.
mode=sys.argv[-1];cloth=OUT/mode/'cloth_report.json' if mode.startswith('cloth_trial_') else OUT/'cloth_report.json'
info=json.loads(cloth.read_text()) if mode.startswith('cloth_trial_') or (cloth.exists() and mode=='cloth') else meta
bpy.ops.wm.open_mainfile(filepath=info['candidate']);assert sha(info['candidate'])==info['candidate_sha256']
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];guard.rig=rig;scene=bpy.context.scene;weapon=bpy.data.objects['Lord_Drawn_Spathion'];skin=bpy.data.objects['Male_Peasant_Arms'];torso=bpy.data.objects['Lord_R14_Lamellar_Torso']
shift=info.get('frame_start',0);sourceSamples=json.loads(Path('D:/CodexArtBackups/lord-attack-r20/authoring_report.json').read_text())['samples']
gripShift=originalSockets['l'][2]-(weaponLocal[:,2].min()+.045);originalSockets['l'][2]-=gripShift;originalSockets['r'][2]-=gripShift;sockets['l']=originalSockets['l'].copy()
rows=[];failures=[];prev=None;minFlex=180.;maxGrip=0.;topology=set()
for k in range(641):
 f=k/4;i=min(int(f),159);a=f-i;t=meta['samples'][i]['source_time']*(1-a)+meta['samples'][i+1]['source_time']*a
 # The source contact preference slides only during preparation. Interpolate
 # actual authored sockets between integer keys for the reopened geometry test.
 za=originalSockets['r'][2]-.04*s5(sourceSamples[min(55,round(meta['samples'][i]['source_time']))]['phase']/.4)
 zb=originalSockets['r'][2]-.04*s5(sourceSamples[min(55,round(meta['samples'][i+1]['source_time']))]['phase']/.4);sockets['r'][2]=za*(1-a)+zb*a
 scene.frame_set(int(f+shift),subframe=f+shift-int(f+shift));bpy.context.view_layer.update();problems=[];obs={}
 try:prev=guard.structural(prev,.25 if prev else None);obs=observe(weapon.matrix_world.copy());equipped_observation(obs)
 except Exception as e:problems.append(str(e));prev=guard.pose()
 if obs:minFlex=min(minFlex,min(obs[s]['profiles']['signed_elbow_flex_deg'] for s in 'lr'));maxGrip=max(maxGrip,max(obs[s]['palm_error_mm'] for s in 'lr'))
 boots={s:float(gk.world_mesh(bpy.data.objects['Lord_Varangian_BootGreave_'+s.upper()])[0][:,2].min()) for s in 'lr'}
 if min(boots.values())<-.006:problems.append('Boot ground penetration')
 ev=bpy.data.objects['Male_Peasant_Body'].evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();topology.add((len(mesh.vertices),len(mesh.polygons)));ev.to_mesh_clear()
 if problems:failures.append(dict(frame=f,problems=problems))
 rows.append(dict(frame=f,arms=obs,boots=boots,problems=problems))
 if k%40==0:print('## R21 reopened',f,'failures',len(failures),flush=True)
(Path(info['candidate']).parent/('verification_cloth.json' if shift else 'verification_motion.json')).write_text(json.dumps(dict(candidate_sha256=info['candidate_sha256'],samples=rows,minimum_elbow_flex_deg=minFlex,maximum_grip_error_mm=maxGrip,body_topology=list(topology),failures=failures,measured_subset_passed=not failures,scope='Native R13 sealed controls/fists/hinges, actual equipped arms/mace against chest, grips, boots and stable jacket topology. Cape requires its separate simulation/contact review.'),indent=2));assert not failures,failures[:4];print('## R21 motion audit passed',minFlex,maxGrip,flush=True)
