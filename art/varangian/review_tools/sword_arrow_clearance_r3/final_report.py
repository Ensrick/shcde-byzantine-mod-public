"""Package actual completed checks and explicit visual records, never infer a verdict."""
from common import *
from datetime import datetime,timezone
names=['manifest.json','asset_checks.json','contact_checks.json','bg_contact_checks.json','pose_preservation.json','native_checks.json','source_contact_audit.json','render_receipt.json','media_receipt.json','media_checks.json','visual_review.json','video_receipt.json','video_checks.json']
data={n:json.loads((OUT/n).read_text()) for n in names}
r=data['manifest.json'];assert sha(OUT/r['candidate'])==r['candidate_sha256']
assert data['asset_checks.json']['passed'] and data['contact_checks.json']['passed'] and data['pose_preservation.json']['passed'] and data['source_contact_audit.json']['identical']
assert data['bg_contact_checks.json']['passed']
assert set(data['media_checks.json']['views'])=={'game','quarter','side'}
assert all(v['native_frames']==163 and v['minimum_edge_padding']>0 for v in data['media_checks.json']['views'].values())
assert set(data['video_checks.json'])=={'game','quarter','side'}
assert all(v['decoded_timing_table_sample_count']==163 and v['constant_fps']==30 for v in data['video_checks.json'].values())
assert data['visual_review.json']['native_frames_inspected']==489
assert set(data['visual_review.json']['views'])=={'game','quarter','side'}
issues=data['native_checks.json']['issues']
assert all(i.get('prop')=='Varangian_Core_sword_shield_Shield' and i.get('body')=='Varangian_Armour_BG' for i in issues),'Unexpected full native issue'
protected={str(SOURCE.relative_to(ROOT)).replace('\\','/'):SOURCE_SHA,str(OLD.relative_to(ROOT)).replace('\\','/'):OLD_SHA,'art/varangian/review/sword_disease_r5/Varangian_Sword_Disease_R5.blend':'611922f1e821886692a96fcc20a4dc283f08288e875ea06d8ea19331eebaf69a','art/varangian/review/sword_climb_cloak_fit_r1/r25/Varangian_Sword_Climb_Fitted_Cloak_R25.blend':'8052b68d13b91d7fc0a7ea13d27dfcc733c557531d4cbf01d036d8f6681ca8a8'}
for p,d in protected.items():assert sha(ROOT/p)==d,p
rec={'recorded_utc':datetime.now(timezone.utc).isoformat(),'revision':REV,'candidate':str(OUT/r['candidate']),'candidate_sha256':r['candidate_sha256'],'source_sha256':SOURCE_SHA,'author_review':'pending','game_installed':False,'protected_source_hashes':protected,'evidence_hashes':{n:sha(OUT/n) for n in names},'asset_counts':{'source_mesh_objects':len(data['asset_checks.json']['original_mesh_names']),'material_graphs':len(data['asset_checks.json']['original_material_names']),'images':len(data['asset_checks.json']['original_image_names']),'complete_source_action_curves':data['asset_checks.json']['original_complete_action_curves_preserved'],'native_bones':data['asset_checks.json']['original_native_bone_count']},'arrow_contacts':{k:v for k,v in data['contact_checks.json'].items() if k!='entry_surface_rows'},'unchanged_evaluated_pose_phases':data['pose_preservation.json']['frames'],'inherited_native_shield_sleeve_rows':len(issues),'source_contact_pairs_identical':True,'native_visual_review':data['visual_review.json'],'videos':data['video_receipt.json'],'video_checks':data['video_checks.json'],'inherited_cloth_limits':'R10 original all163-frame whole garment contact report retained662 rows. New arrow exterior gate is not a whole-garment collision-free certification; original neck/head/mail/wrap contacts were not repaired here. Preserved approved cloth display, no fresh physics solve.'}
rec['legacy_report_labels']='Source contact audit opens pinned R10 scene as shown by source_sha256; its legacy disease-R5 wording describes inherited motion. Asset check legacy climb-transform wording does not apply to this arrow action; five actual source pose/display phases match exactly.'
rec['image_pixel_limits']=data['asset_checks.json']['source_snapshot_unsupported']
rec['allowed_changes']=['Original arrow torso mount/visibility','15mm nock-only shaft trim','Remove five melee-only blood objects; historical actions retained']
record('final_review_receipt.json',rec)
(H/'REVIEW_RECEIPT.json').write_text(json.dumps(rec,indent=2)+'\n',encoding='utf-8')
print('PACKAGE_CHECKED_AUTHOR_REVIEW_PENDING',r['candidate_sha256'])
