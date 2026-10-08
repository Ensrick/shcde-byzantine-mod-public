"""Run only after all complete native banks have actually been inspected."""
import json,hashlib
from pathlib import Path
from PIL import Image
R=Path(__file__).absolute().parents[4];H=Path(__file__).parent;O=R/'art/varangian/review/sword_disease_r3'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((O/'manifest.json').read_text());digest=m['candidate_sha256'];assert sha(O/m['candidate'])==digest
observations=json.loads((O/'visual_observations.json').read_text(encoding='utf-8'))
assert observations['candidate_sha256']==digest and not observations['remaining_visual_views']
assert set(observations['views'])=={'quarter','side','game'}
assert all(v['native_frames_inspected']==163 and v['banks_inspected']==list(range(1,8)) for v in observations['views'].values())
assert sha(R/m['source_body_r7'])==m['source_body_r7_sha256']
names=['onset_checks.json','settle_checks.json','released_body_checks.json','final_body_checks.json','arms_floor_checks.json','asset_checks.json']
for n in names:assert json.loads((O/n).read_text())['all_passed'],n
render=json.loads((O/'render_receipt.json').read_text());assert render['candidate_sha256']==digest and render['dependencies_unchanged']
for path,d in render['renderer_dependencies'].items():assert sha(R/path)==d
videos=json.loads((O/'video_checks.json').read_text());views={}
for v in ['quarter','side','game']:
    frames=sorted((O/'frames'/v).glob('*.png'));assert len(frames)==163;bounds=[]
    for p in frames:
        with Image.open(p) as im:
            assert im.size==(400,400) and im.mode=='RGBA'
            b=im.getchannel('A').point(lambda a:255 if a>=128 else 0).getbbox();assert b and b[0]>0 and b[1]>0 and b[2]<400 and b[3]<400,(v,p.name,b);bounds.append(b)
    banks=[f'{v}_phases_{i:02}.jpg' for i in range(1,8)];assert all((O/n).is_file() for n in banks)
    assert videos[v]['decoded_timing_table_sample_count']==163 and videos[v]['constant_fps']==30
    assert sha(O/f'varangian_sword_disease_{v}_r3.mp4')==videos[v]['video_sha256']
    views[v]={'native_frames_inspected':163,'banks':{n:sha(O/n) for n in banks},'native_frame_hashes':{p.name:sha(p) for p in frames},'opaque_bounds_union':[min(b[0] for b in bounds),min(b[1] for b in bounds),max(b[2] for b in bounds),max(b[3] for b in bounds)]}
def opaque_bounds(path):
    with Image.open(path) as im:return im.getchannel('A').point(lambda a:255 if a>=128 else 0).getbbox()
failed_bounds=opaque_bounds(O/'failed_camera_g_frames/quarter/090.png')
corrected_bounds=opaque_bounds(O/'frames/quarter/090.png')
assert failed_bounds[2]==400 and corrected_bounds[2]<400
framing={'candidate_sha256':digest,'all_passed':True,'native_frame_count':489,'views':{v:x['opaque_bounds_union'] for v,x in views.items()},'failed_quarter90_bounds':failed_bounds,'corrected_quarter90_bounds':corrected_bounds,'camera_fit_sha256':sha(O/'camera_fit.json'),'coverage':'Every native RGBA frame: nonempty opaque alpha bounds strictly inside400px image. Failed original quarter90 is RED at right edge; corrected quarter90 GREEN. No continuous or transparent-edge visibility proof.'}
(O/'framing_checks.json').write_text(json.dumps(framing,indent=2),encoding='utf-8')
review={'state':'PROPOSED','date':'2026-10-08','candidate_sha256':digest,'reviewer':'Sol (ChatGPT Codex), self-review, not independent','views':views,'observations':json.loads((O/'visual_observations.json').read_text()),'coverage':'325 half-frame original rig/grip/length and physical shield shared-anchor/nominal45deg soft pivot observations with explicitly bounded5deg solver/interpolation overshoot,163 integer actual equipped mesh contacts and floor,163 actual arm/body floor, final saved cloth-scene15 equipment phases (cloth surfaces excluded), complete original assets/decoded textures. All489 native render frames in21 readable banks inspected, encoded30fps163sample MP4 tables verified.','limits':['Segment fractions and selected limb COM from published anthropometry, body size/gear loads and native segmented-trunk mapping are declared estimates. Native convex shape inertia rather than a calibrated human tensor.','Weighted convex Bullet proxies except left forearm actual weighted rigid triangle patches (native active MESH/GImpact), original native-length fitting and small recorded vertical floor/shared shield anchor fit; conservative collision margins, grip/seam exclusions. Nominal45deg pivot with5deg finite soft solver/interpolation allowance (measured48.7783deg) is a loosened strap approximation, not a calibrated leather model. No clinical anatomical certificate.','Actual contacts are sampled, exclude cloth and grip-region skin, no containment/continuous contact proof. Native cloth requires visual quality review.','Original fingers remain closed after sword release. Self-review of native render samples, no independent real-time playback or author acceptance.','Source only; no other death/attack, blood/arrow, export, sprite, runtime, installation or game test.'],'author_review':'pending'}
(O/'self_review.json').write_text(json.dumps(review,indent=2),encoding='utf-8')
receipts=['manifest.json','body_source_receipt.json',*names,'cameras.json','camera_fit.json','framing_checks.json','render_receipt.json','media_receipt.json','video_receipt.json','video_checks.json','worker_status.json','native_pipeline_status.json','self_review.json']
for n in receipts:(H/n).write_bytes((O/n).read_bytes())
case=json.loads((H/'case.json').read_text());case.update(state='PROPOSED',candidate_sha256=digest,self_review='Complete163 frames/three views; author verdict pending',coverage=review['coverage'],allowed_changes='Body mass/COM/damping, shield elbow/forearm dynamics, bounded passive shield strap pivot with a preserved shared forearm anchor, death trajectory and fresh cloth. Original shield guard mount and full clasp mounts remain protected; nominal45deg passive pivot with5deg finite soft allowance only after loss of support. Preserve original65-bone rests/lengths/modes,40 finger bases and all model/material/texture assets. No other actions, sprites, runtime, game or desktop.');(H/'case.json').write_text(json.dumps(case,indent=2),encoding='utf-8')
inventory={'candidate_sha256':digest,'artifact_directory':str(O.resolve()),'helpers':{p.name:sha(p) for p in H.glob('*.py')},'receipts':{n:sha(O/n) for n in receipts},'physics':{n:sha(O/n) for n in ['body_physics.json','sword_physics.json','trajectory_fit.json','shield_anchor_fit.json','Body_Bullet_Authoring.blend']},'failed_evidence':{p.name:sha(p) for p in O.glob('failed_*') if p.is_file()}}
(H/'evidence_inventory.json').write_text(json.dumps(inventory,indent=2),encoding='utf-8');print('FROZEN_PROPOSED',digest,flush=True)
