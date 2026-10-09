"""Freeze only a completely inspected source proposal; acceptance remains pending."""
import json,hashlib
from pathlib import Path
from PIL import Image
R=Path(__file__).absolute().parents[4];H=Path(__file__).parent;O=R/'art/varangian/review/sword_disease_r5'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((O/'manifest.json').read_text(encoding='utf-8'));digest=m['candidate_sha256'];assert sha(O/m['candidate'])==digest
obs=json.loads((O/'visual_observations.json').read_text(encoding='utf-8'));assert obs['candidate_sha256']==digest and not obs['remaining_visual_views']
assert set(obs['views'])=={'quarter','side','game'} and all(v['native_frames_inspected']==163 and v['banks_inspected']==list(range(1,8)) for v in obs['views'].values())
assert sha(R/m['source_body_r7'])==m['source_body_r7_sha256']
names=['impulse_checks.json','onset_checks.json','settle_checks.json','released_body_checks.json','final_body_checks.json','arms_floor_checks.json','asset_checks.json']
for n in names:assert json.loads((O/n).read_text(encoding='utf-8'))['all_passed'],n
render=json.loads((O/'render_receipt.json').read_text(encoding='utf-8'));assert render['candidate_sha256']==digest and render['dependencies_unchanged']
for path,d in render['renderer_dependencies'].items():assert sha(R/path)==d
videos=json.loads((O/'video_checks.json').read_text(encoding='utf-8'));views={}
for v in ('quarter','side','game'):
    frames=sorted((O/'frames'/v).glob('*.png'));assert len(frames)==163;bounds=[]
    for p in frames:
        with Image.open(p) as im:
            assert im.size==(400,400) and im.mode=='RGBA';b=im.getchannel('A').point(lambda a:255 if a>=128 else 0).getbbox();assert b and b[0]>0 and b[1]>0 and b[2]<400 and b[3]<400,(v,p.name,b);bounds.append(b)
    banks=[f'{v}_phases_{i:02}.jpg' for i in range(1,8)];assert all((O/n).is_file() for n in banks)
    assert videos[v]['decoded_timing_table_sample_count']==163 and videos[v]['constant_fps']==30
    assert sha(O/f'varangian_sword_disease_{v}_r5.mp4')==videos[v]['video_sha256']
    views[v]={'frames':{p.name:sha(p) for p in frames},'banks':{n:sha(O/n) for n in banks},'opaque_bounds_union':[min(b[0] for b in bounds),min(b[1] for b in bounds),max(b[2] for b in bounds),max(b[3] for b in bounds)]}
(O/'framing_checks.json').write_text(json.dumps({'all_passed':True,'candidate_sha256':digest,'native_frame_count':489,'views':{v:d['opaque_bounds_union'] for v,d in views.items()},'limits':'Every native opaque-alpha frame inside fixed camera bounds; transparent edge detail not certified.'},indent=2),encoding='utf-8')
review={'state':'PROPOSED','date':'2026-10-08','candidate_sha256':digest,'reviewer':'Sol (ChatGPT Codex), self-review; no independent review','author_review':'pending','views':views,'observations':obs,'method':'Actual native forward horizontal acceleration4m/s2 over2..6, ordinary gravity restored7. Force-driven onset0..18; artist-guided body finish18..48 toward the preserved unapproved R4 low-rest path. 80kg body with declared segment fractions/selected limb COM,14.5kg worn equipment,5kg shield distributed to left arm and1.3kg released sword. Native body-first Bullet with .25/.8 damping, followed by explicit guided finish; raw raised-hip trajectory retained separately. Native-length left-arm guide5..18 with later settling48..72; passive shield follows a shared forearm anchor with75deg local play and less than9cm slide2..20. No shield body/contact/strap joint feeds into body. Fresh native Cloth.','coverage':'325 half-frame rig/finger/length/strap/mount observations;163 integer equipped surface/floor samples;163 actual arm/body floor samples;15 final cloth-scene equipment probes; complete preserved original assets/decoded textures; all489 render frames inspected in21 banks; three163-sample30fps MP4 timing tables.','limits':['Artist approximation: uniform horizontal acceleration stands in for a localized shove; late body path is guided and is not one complete native dynamic solve. Distributed shield load lacks board inertia/ground reaction on body. Left arm is guided, shield gravity orientation is geometric rather than dynamically integrated. Human body/gear masses are estimates, segmented trunk and convex inertia are not clinically calibrated.','Actual collision tests are sampled triangle overlap, exclude cloth and intentional grip/strap skin, do not prove containment or continuous contact. Cloth requires visual review.','Native samples self-reviewed, no independent review or real-time MP4 playback claimed.','Source proposal only; no other action, game, desktop, sprite export, runtime or installation changes.']}
(O/'self_review.json').write_text(json.dumps(review,indent=2),encoding='utf-8')
receipts=['manifest.json','body_source_receipt.json',*names,'cameras.json','camera_fit.json','framing_checks.json','render_receipt.json','media_receipt.json','video_receipt.json','video_checks.json','visual_observations.json','self_review.json']
for n in receipts:(H/n).write_bytes((O/n).read_bytes())
case=json.loads((H/'case.json').read_text(encoding='utf-8'));case.update(state='PROPOSED',candidate_sha256=digest,method=review['method'],author_review='pending',coverage=review['coverage']);(H/'case.json').write_text(json.dumps(case,indent=2),encoding='utf-8')
inventory={'candidate_sha256':digest,'artifact_directory':str(O.resolve()),'helpers':{p.name:sha(p) for p in H.glob('*.py')},'receipts':{n:sha(O/n) for n in receipts},'physics':{n:sha(O/n) for n in ('body_physics.json','sword_physics.json','trajectory_fit.json','arm_guide.json','shield_anchor_fit.json','controlled_body_path.json','Body_Before_Arm_Guide.blend','Body_Bullet_Authoring.blend')},'failed_evidence':{p.name:sha(p) for p in O.glob('failed_*') if p.is_file()}}
(H/'evidence_inventory.json').write_text(json.dumps(inventory,indent=2),encoding='utf-8');print('FROZEN_PROPOSED',digest)
