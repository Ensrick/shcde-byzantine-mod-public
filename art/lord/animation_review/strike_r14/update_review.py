"""Finalize scoped review metadata against delivered scene and render receipts."""
from pathlib import Path
import hashlib,json,shutil
ROOT=Path(__file__).resolve().parent;REPO=ROOT.parents[3]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
scene=ROOT/'Lord_R14_Descending_Strike_Backstep.blend';digest=sha(scene)
verification=json.loads((ROOT/'verification.json').read_text())
assert verification['candidate_sha256']==digest
receipt=json.loads((ROOT/'render_full_receipt.json').read_text())
assert receipt['scene_sha256']==digest and receipt['frame_samples']==list(range(45))
for name,frames in receipt['images'].items():
 for f,h in frames.items():assert sha(ROOT/'frames'/f'{name}_{int(f):03d}.png')==h
package=json.loads((ROOT/'package_receipt.json').read_text())
assert package['scene_sha256']==digest
for name,h in package['outputs'].items():assert sha(ROOT/name)==h
casepath=REPO/'art/reference_workflow/cases/lord-strike-backstep-r14/case.json'
case=json.loads(casepath.read_text())
case['scope']='author_directed_downstroke_backstep_segment; full combat recovery pending'
case['reference'].update(exact_equipment_match=False,visual_audition='whole source reviewed in five views and 21 samples',evidence=['art/reference_workflow/renderer/output/kaykit_twohand_chop','art/lord/animation_review/strike_r14/original_source_whole_action.jpg'])
case['allowed_changes']=['coordinated pelvis/spine/head motion','complete planted/stepping leg chains','native whole arm-chain fitting','dependent rigid equipment following']
case['protected_details']=['R13 approved entry pose','original fist and finger poses','84 mesh fingerprints','83 material graphs','17 original action fingerprints','weapon dimensions','R12 skirt attachment']
case['candidate']={'path':scene.relative_to(REPO).as_posix(),'sha256':digest}
case['required_phases']=['accepted_overhead','drive','backward_step','lowered_follow_through']
case['deferred_phases']=['return_to_ready','native complete combat loop']
case['evidence']=[str((ROOT/n).relative_to(REPO).as_posix()) for n in ['README.md','verification.json','manifest.json','render_full_receipt.json','reverse_receipt.json','package_receipt.json','strike_multiview.gif','reverse_phases.jpg']]
case['measurements']=[{'name':k,'value':verification[k]} for k in ['max_grip_error_m','max_wrist_bend_deg','min_boot_sole_z_m','max_bone_rotation_half_frame_deg']]
case['visual_review']={'status':'reviewed for delivery; author approval pending','candidate_sha256':digest,'reviewer':'Codex','observations':['Full front/quarter/side sequences inspected; opposite side/rear critical phases inspected','right-foot backward step, torso turn/dip and downward mace path visible','source fingers and accepted entry preserved'], 'remaining_defects':['return to ready excluded after frame-47 grip failure','skirt/trouser intersections during step (maximum 26 triangle pairs)','inherited raised shoulder/sleeve and rigid chest-following cape fit provisional','native timing and eight game-camera facings not exported']}
case['author_review']={'status':'pending','candidate_sha256':digest,'evidence':None}
casepath.write_text(json.dumps(case,indent=2)+'\n')
# Keep the latest unsuccessful extra-clearance probe explicitly separate from fit.json.
probe=ROOT/'coupled_fit_probe.json'
if probe.exists():shutil.copy2(probe,ROOT/'rejected_extra_front_clearance.json')
print('R14 delivery scene, all 135 frame hashes and GIF receipts verified; case updated.')
