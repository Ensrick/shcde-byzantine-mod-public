"""Reproduce R3 rebound, verify body-first native setup and bounded R4 settle."""
import bpy,json,math,hashlib
from pathlib import Path
R=Path(__file__).absolute().parents[4];O=R/'art/varangian/review/sword_disease_r5'
d=json.loads((O/'body_physics.json').read_text(encoding='utf-8'));m=json.loads((O/'manifest.json').read_text(encoding='utf-8'));old=json.loads((R/'art/varangian/review/sword_disease_r3/body_physics.json').read_text(encoding='utf-8'))
def rebound(data):
    head=[x['matrices']['Head'][2][3] for x in data['rows']]
    return max(head[51:])-min(head[24:51])
path=json.loads((O/'controlled_body_path.json').read_text(encoding='utf-8'));assert path['raw_body_physics_sha256']==hashlib.sha256((O/'body_physics.json').read_bytes()).hexdigest()
effective=dict(d,rows=path['rows']);baseline=rebound(old);now=rebound(effective);assert baseline>.15 and now<.05,(baseline,now)
assert d['rows'][-1]['matrices']['pelvis'][2][3]>.30, 'Raw raised-hip defect was not reproduced'
assert effective['rows'][-1]['matrices']['pelvis'][2][3]<.30 and effective['rows'][-1]['matrices']['Head'][2][3]<.30, 'Guided final body remains raised'
p=d['mass_profile'];assert abs(sum(p['body_segment_kg'].values())-80)<1e-8
assert abs((p['body_segment_kg']['thigh_l']+p['body_segment_kg']['thigh_r'])/80-.2832)<1e-8
assert sum(p['shield_load_distribution_kg'].values())==5
assert 'shield' not in d['rows'][0]['matrices'] and all('shield' not in (j['parent'],j['child']) for j in d['joints'])
head=[x['matrices']['Head'][2][3] for x in d['rows']];pelvis=[x['matrices']['pelvis'][2][3] for x in d['rows']]
onset={'release_frame':d['release_frame'],'head_drop_by12_m':head[0]-head[12],'pelvis_drop_by12_m':pelvis[0]-pelvis[12],'first18_head_rise_m':max(head[:19])-head[0]}
assert onset['release_frame']==2 and onset['head_drop_by12_m']>.3 and onset['pelvis_drop_by12_m']>.3 and onset['first18_head_rise_m']<.004
bpy.ops.wm.open_mainfile(filepath=str(O/'Body_Bullet_Authoring.blend'),load_ui=False)
assert 'Bullet shield' not in bpy.data.objects and 'Joint forearm straps' not in bpy.data.objects
assert bpy.data.objects['Varangian_Core_sword_shield_Shield'].rigid_body is None
active={o.name for o in bpy.context.scene.rigidbody_world.collection.objects if o.rigid_body and o.rigid_body.type=='ACTIVE'}
assert active=={'Bullet '+n for n in p['body_segment_kg']}|{'Bullet sword'},active
actual={n:bpy.data.objects['Bullet '+n].rigid_body.mass for n in p['body_segment_kg']}
assert all(abs(actual[n]-p['body_segment_kg'][n]-p['equipment_segment_kg'].get(n,0)-p['shield_load_distribution_kg'].get(n,0))<1e-5 for n in actual)
assert all(abs(bpy.data.objects['Bullet '+n].rigid_body.angular_damping-.8)<1e-5 for n in actual)
record={'candidate_sha256':m['candidate_sha256'],'all_passed':True,'baseline_r3_head_rebound_m':baseline,'candidate_head_rebound_m':now,'physical_onset':onset,'mass_profile':p,'reopened_segment_masses':actual,'active_native_bodies':sorted(active),'no_shield_feedback':True,'limits':'Native body setup and raw trajectory regression only. Does not establish naturalness, mesh contact, clinical anatomy or author acceptance.'}
record.update(raw_final_pelvis_height_m=d['rows'][-1]['matrices']['pelvis'][2][3],guided_final_pelvis_height_m=effective['rows'][-1]['matrices']['pelvis'][2][3],guided_finish=path['method'],raw_head_rebound_m=rebound(d),controlled_body_path_sha256=hashlib.sha256((O/'controlled_body_path.json').read_bytes()).hexdigest())
(O/'onset_checks.json').write_text(json.dumps(record,indent=2),encoding='utf-8');print('BODY_FIRST_REGRESSION_PASS',baseline,now,flush=True)
