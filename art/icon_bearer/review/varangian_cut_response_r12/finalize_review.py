"""Freeze complete review evidence; never infer new art approval or install."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
OUT=Path('D:/CodexArtReviews/icon_bearer_varangian_cut_response_r17')
body=json.loads((HERE/'body_receipt.json').read_text());rep=json.loads((HERE/'receipt.json').read_text())
audit=json.loads((HERE/'audit.json').read_text());settle=json.loads((HERE/'settle_audit.json').read_text())
inputs=json.loads((HERE/'native_inputs_audit.json').read_text());media=json.loads((HERE/'media/media_receipt.json').read_text())
response=json.loads((HERE/'candidate_response.json').read_text())
hotspot=json.loads((HERE/'hotspot_audit.json').read_text())
banner=json.loads((HERE/'banner_timing_audit.json').read_text())
equipment=json.loads((HERE/'equipment_hotspot_audit.json').read_text())
sha=rep['candidate_sha256']
assert all(r.get('candidate_sha256',r.get('scene_sha256'))==sha for r in (audit,settle,inputs,media,response,hotspot,banner,equipment))
assert hotspot['passed'] and banner['passed'] and equipment['passed']
assert hashlib.sha256((OUT/rep['candidate_file']).read_bytes()).hexdigest()==sha
assert media['agent_review']!='pending'
summary=audit['summary']
assert not any(summary['blade_contacts_max'].values()) and not any(summary['blade_cloth_max'].values())
assert not any(summary['cloth_helmet_max'].values()) and not any(summary['cape_body_max'].values()),'Review new contact before presenting'
current={'state':'PROPOSED_3D','author_words':'The banner and cloak seem a tad too resistant to motion','author_body_motion_review':'Previously accepted R6 path, exactly preserved','author_new_cloth_review':'pending','exported':False,'installed':False,'promotion_allowed':False,'baseline_case':'art/icon_bearer/review/varangian_cut_settle_r7/CURRENT.json','candidate_file':str(OUT/rep['candidate_file']),'candidate_sha256':sha,'action':body['action'],'body_checkpoint_file':str(OUT/(OUT.name+'_BODY_ONLY.blend')),'body_checkpoint_sha256':body['body_sha256'],'retiming':body['retiming'],'native_cloth_receipt':'receipt.json','native_inputs_audit':'native_inputs_audit.json','equipped_audit':'audit.json','settling_audit':'settle_audit.json','response_diagnostics':['baseline_response.json','candidate_response.json'],'settling_gate':{'passed':settle['candidate']['settled_at_actual_body_recovery'],'actual_active_boundary':settle['candidate']['rows'][0],'thresholds':settle['candidate']['thresholds'],'limits':'One runtime-frame averaged velocity includes body recovery; position/velocity diagnostics do not substitute for visual acceptance. Original guards retained.'},'audit_summary':summary,'review_media':'media/media_receipt.json','agent_review':media['agent_review'],'preservation':'Original body, palm mounts, finger poses, independent clasp/fastening path,32 mesh positions, native rest, material tables and texture inputs preserved. Four cloths freshly baked with actual colliders and weighted pendants; no output filtering, projection, blending, or forced return. Intended-speed preview uses the inverse source clock with no held tail. Existing runtime, atlas, cheer and other actions untouched.','open_items':['Author review of complete fabric response/recovery and loop join at intended speed.','Source approval/freeze, sprite export with inverse source-phase map, native cadence/joins, installation and live acceptance remain separate pending stages.','Integer surface checks do not prove continuous contact or containment.']}
if not current['settling_gate']['passed']:current['open_items'].insert(0,'Original conservative cloak endpoint guard remains RED; do not describe the return as verified settled.')
current['native_sampling']={'cape_fps':rep['native_cape_fps'],'banner_fps':rep['banner_native_fps'],'cape_clock':'Original R11 native clock preserved','banner_clock':rep['banner_phase_mapping'],'banner_timing_audit':'banner_timing_audit.json','quarter_native_hotspot_audit':'hotspot_audit.json'}
current['draw_shell_correction']=rep['draw_shell_correction']
current['scabbard_collision_correction']=rep['scabbard_collision_correction']
current['equipment_hotspot_audit']='equipment_hotspot_audit.json'
current['preservation']='Original body, palm mounts, finger poses, independent clasp/fastening path,32 mesh positions, native rest, material tables and texture inputs preserved. Original R11 body checkpoint and cape clock byte-exact; fresh cape native air7 during delivery ->10 for recovery. Only scabbard native clearance3mm to8mm and collision iterations8 to16; existing2mm draw shell outward. Independent R12 banner native coordinates and weighted pendants/print retained at equivalent original source phases on the R11 clock. Native cape and banner positions are verbatim; no output filtering, projection, blending or forced return. Intended-speed preview uses the inverse source clock with no held tail. Existing runtime, atlas, cheer and other actions untouched.'
(HERE/'CURRENT.json').write_text(json.dumps(current,indent=2)+'\n')
print('Preserved R17 review proposal; settled guard',current['settling_gate']['passed'],'no export/install promotion')
