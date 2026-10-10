"""Package factual evidence only after checks and explicit visual review exist."""
import json
from common import *
def read(name):return json.loads((OUT/name).read_text())
r=read('manifest.json');assert sha(OUT/r['candidate'])==r['candidate_sha256']
protected=read('protected_checks.json');assert protected['passed']
c=read('native_checks.json');a=read('asset_checks.json');p=read('replay_checks.json');s=read('structure_regression.json');m=read('media_checks.json');v=read('video_checks.json');visual=read('visual_review.json');media=read('media_receipt.json')
for report in (c,a,p,s,m,visual):assert report['candidate_sha256']==r['candidate_sha256']
assert c['passed_new_upper_and_floor'] and c['passed_new_seam_and_floor']
assert a['passed'] and p['passed'] and s['passed']
assert visual['native_frames_inspected']==489 and visual['author_review']=='pending'
expected={bank['path']:bank['sha256'] for rec in media.values() for bank in rec['banks']}
assert visual['banks_inspected']==expected
for view,report in v.items():assert report['candidate_sha256']==r['candidate_sha256'] and report['decoded_timing_table_sample_count']==163
receipt={'revision':REV,'source_sha256':SOURCE_SHA,'candidate_sha256':r['candidate_sha256'],'candidate':r['candidate'],'author_review':'pending','game_installed':False,'cloth_method':r['cloth_method'],'protected_source_hashes':protected['protected_source_hashes'],'asset_summary':{'meshes':len(a['original_mesh_names']),'materials':len(a['original_material_names']),'native_bones':a['original_native_bone_count'],'original_actions':a['original_complete_action_curves_preserved']},'new_upper_contact_rows':len(c['changed_upper_contact_rows']),'new_seam_contact_rows':len(c['new_seam_contact_rows']),'floor_issues':len(c['floor_issues']),'whole_garment_contact_rows':len(c['all_contact_rows']),'native_visual_review':visual,'video_checks':v,'local_evidence_hashes':{name:sha(OUT/name) for name in ('manifest.json','native_checks.json','replay_checks.json','asset_checks.json','structure_regression.json','media_receipt.json','media_checks.json','video_receipt.json','video_checks.json','visual_review.json','protected_checks.json')}}
(H/'REVIEW_RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n')
folder=OUT.as_posix()
text=f'''# Continuous melee-death cloak: {REV}

PROPOSED for author review. Original melee R1 was rejected for a split cloak;
the earlier R5 body/fall approval and separate R25 climbing approval stay scoped.
Source SHA-256: `{SOURCE_SHA}`. Selected scene SHA-256:
`{r['candidate_sha256']}`. No game/export/installation changes.

The original shoulder wrap and back mantle now share one rendered garment and
a correctly wound seam. Fresh coupled native cloth uses sewing springs,
original neckline support and animated body/gear/floor colliders. Twenty
standing warm-up frames settle the join before the 0..162 action; those frames
are excluded from the previews. The displayed freeze is checked against every
native solved sample, including actual KEY action-slot binding. The original
body, release, passive shield, blood and finger actions are unchanged.

![Game-angle preview]({folder}/varangian_sword_melee_game_joined_cloak_{REV}.mp4)

[Quarter view]({folder}/varangian_sword_melee_quarter_joined_cloak_{REV}.mp4)
and [side view]({folder}/varangian_sword_melee_side_joined_cloak_{REV}.mp4).
All three contain 163 native frames at 30 fps, 5.4333 seconds. Actual MP4 sample
and timing tables were checked; no interpolation or skipped native frames.

Checks: {len(a['original_mesh_names'])} original meshes,
{len(a['original_material_names'])} material graphs, actual decoded source images,
{a['original_native_bone_count']} rig bones and all
{a['original_complete_action_curves_preserved']} original actions with their complete curves preserved.
Saved garment is one connected component, with no nonmanifold edges. All 163
displayed integer samples have zero new upper-cape/seam contact rows against
the eleven named body/gear targets and zero cape-floor issues. All 489 rendered
samples were self-inspected by Sol/Codex across 21 numbered native banks;
initial/impact/settling stills were also viewed at native size. Alpha bounds
are clear of every frame edge. Hashes and exact coverage: REVIEW_RECEIPT.json.

Limits: the whole garment report retains {len(c['all_contact_rows'])} contact rows,
including neckline/head/mail/wrap contacts. These are not waived or certified
collision-free by the new seam gate. The original source contact probe covers
only 0, 5, 54; it does not establish that every retained contact is inherited.
No subframe, penetration-depth, full-containment or cloth-self-contact
certification. Native frame inspection is a self-review, not independent or
author acceptance, and does not establish in-game quality. The author's
verdict on this corrected preview remains pending; the unit stays open.
'''
(H/'REVIEW.md').write_text(text)
print('REVIEW_PACKAGED',REV,r['candidate_sha256'])
