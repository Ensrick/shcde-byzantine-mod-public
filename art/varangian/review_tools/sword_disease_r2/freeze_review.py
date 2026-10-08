"""Run after complete native three-view bank self-review and video checks.

Records the self-review, not an author verdict or an in-game acceptance.
"""
import json,hashlib
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).absolute().parents[4];H=Path(__file__).absolute().parent;O=ROOT/'art/varangian/review/sword_disease_r2'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=json.loads((O/'manifest.json').read_text());candidate=r['candidate_sha256'];assert sha(O/r['candidate'])==candidate
assert sha(ROOT/r['source_body_r7'])==r['source_body_r7_sha256']
for name in ['onset_checks.json','released_body_checks.json','final_body_checks.json','arms_floor_checks.json','asset_checks.json']:
    assert json.loads((O/name).read_text())['all_passed'],name
render=json.loads((O/'render_receipt.json').read_text());assert render['candidate_sha256']==candidate and render['dependencies_unchanged']
for path,digest in render['renderer_dependencies'].items():assert sha(ROOT/path)==digest
videos=json.loads((O/'video_checks.json').read_text());views={}
for view in ['quarter','side','game']:
    frames=sorted((O/'frames'/view).glob('*.png'));assert len(frames)==163
    bounds=[]
    for p in frames:
        with Image.open(p) as im:
            assert im.size==(400,400) and im.mode=='RGBA'
            b=im.getchannel('A').point(lambda a:255 if a>=128 else 0).getbbox();assert b and b[0]>0 and b[1]>0 and b[2]<400 and b[3]<400,(view,p.name,b)
            bounds.append(b)
    banks=[f'{view}_phases_{i:02}.jpg' for i in range(1,8)];assert all((O/n).is_file() for n in banks)
    assert videos[view]['decoded_timing_table_sample_count']==163 and videos[view]['constant_fps']==30
    assert sha(O/f'varangian_sword_disease_{view}_r2.mp4')==videos[view]['video_sha256']
    views[view]={'native_frames_inspected':163,'banks':{n:sha(O/n) for n in banks},'native_frame_hashes':{p.name:sha(p) for p in frames},'opaque_bounds_union':[min(b[0] for b in bounds),min(b[1] for b in bounds),max(b[2] for b in bounds),max(b[3] for b in bounds)],'phases':'Complete0-162: immediate collapse, knees/torso landing, prop release, settling and corpse hold.'}
review={'state':'PROPOSED','date':'2026-10-08','candidate_sha256':candidate,'reviewer':'Sol (ChatGPT Codex), self-review; not independent review','views':views,
 'observations':[
  'Opening is the original current sword guard. No donor-pose windup or upward hit-reaction precedes collapse; knee support gives way promptly and torso follows.',
  'Current fitted shield remains forearm-mounted, with the original bent shield elbow/wrist; right arm moves with the new physical fall and sword releases separately.',
  'Body, sword and cloak use fresh native simulations. Original-length rig fit and surface floor adjustments are explicit; the rendered rig is not the unconstrained raw body proxy.',
  'Full production-material native integer banks reviewed for landing, equipment, cloak neckline and final rest. All actor/prop pixels remain in the frozen camera bounds.'
  ,'The strapped shield rests angled over the side of the body and partly obscures the torso in quarter/game; the side view exposes the landing and cloak settling.'
 ],
 'coverage':'325 native half-frame preservation/grip/length samples;163 actual equipped body/head/weighted-leg triangle contacts and floor samples, plus163 whole-skinned arm/torso/BG floor samples. Final cloth scene15 equipment phases, full original asset semantics and decoded textures. All489 native integer rendered frames in21 banks inspected; MP4 samples/timing verified.',
 'limits':[
  'Self-review of rendered samples, not independently inspected real-time playback or author acceptance.',
  'Actual contacts are sampled, exclude cloth and sword grip-region arm-skin intersections, and do not prove containment or continuous clearance.',
  'Coupled finite-mass body, strapped shield and released sword use convex surrogates. Initial seams, temporary forearm grip clearance through5 and conservative collision buffers are disclosed; raw physics is fitted to original native lengths.',
  'Shield elbow/wrist retain initial bend; shoulders/body/other limbs dynamic. Closed original fingers remain after release; no clinical signed-joint anatomy certificate.',
  'Fresh native Cloth quality is visually reviewed, not certified by an all-garment triangle gate.',
  'No blood/arrow, sprite export, installation, runtime timing or in-game acceptance claimed.'
 ],'author_review':'pending'}
(O/'self_review.json').write_text(json.dumps(review,indent=2)+'\n')
receipts=['manifest.json','body_source_receipt.json','onset_checks.json','released_body_checks.json','final_body_checks.json','arms_floor_checks.json','asset_checks.json','cameras.json','render_receipt.json','media_receipt.json','video_receipt.json','video_checks.json','pipeline_status.json','self_review.json']
for name in receipts:(H/name).write_bytes((O/name).read_bytes())
inventory={'candidate_sha256':candidate,'artifact_directory':str(O.resolve()),'helpers':{p.name:sha(p) for p in sorted(H.glob('*.py'))},'receipts':{n:sha(O/n) for n in receipts},'physics':{n:sha(O/n) for n in ['body_physics.json','sword_physics.json','trajectory_fit.json','Body_Bullet_Authoring.blend']},'failed_evidence':{p.name:sha(p) for p in sorted(O.glob('failed_*')) if p.is_file()}}
(H/'evidence_inventory.json').write_text(json.dumps(inventory,indent=2)+'\n')
case=json.loads((H/'case.json').read_text());case.update(state='PROPOSED',candidate_sha256=candidate,self_review='Complete163 frames/three views; author verdict pending',coverage=review['coverage']);(H/'case.json').write_text(json.dumps(case,indent=2)+'\n')
print('FROZEN_PROPOSED',candidate,flush=True)
