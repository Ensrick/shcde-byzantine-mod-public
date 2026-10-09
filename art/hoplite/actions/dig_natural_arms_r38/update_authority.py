"""Record the exact reviewed X candidate; never approves or installs it."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
H = Path(__file__).resolve().parent
ROOT = H.parents[3]
PUBLIC = ROOT/'art/hoplite/review/dig_natural_arms_r38/review_x'

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def pin(p):
    p = Path(p).resolve()
    return {'path': p.relative_to(ROOT).as_posix(), 'sha256': sha(p), 'bytes': p.stat().st_size}

def read(p):
    return json.loads(Path(p).read_bytes())

def save(p, data, original=None):
    p = Path(p).resolve()
    if not p.is_relative_to(ROOT):
        raise ValueError('Outside workspace')
    if original is not None and p.read_bytes() != original:
        raise ValueError('Concurrent file update: '+str(p))
    temp = p.with_name(p.name+'.r38.tmp')
    if temp.exists():
        raise ValueError('Existing temporary write')
    temp.write_bytes(data)
    os.replace(temp, p)

def encode(m):
    return (json.dumps(m, indent=2, ensure_ascii=False)+'\n').encode('utf-8')

scene = H/'out/hoplite_natural_arms_r38_x.blend'
recipe = H/'recipe_full_x.json'
mechanical = H/'out/independent_x_mechanical.json'
geometry = H/'out/independent_x_geometry.json'
summary = H/'out/independent_x_summary.json'
pixels = H/'out/independent_pixel_review_x.md'
publication = PUBLIC/'publication_manifest.json'
source_receipt = H/'out/source_body_action_x.json'
m, g, pub = read(mechanical), read(geometry), read(publication)
if (sha(scene) != '4ac5b314608cfe0baf2ae45f33652dad5639364996a3716c0715003ae3a6e604'
        or not m['mechanical_passed'] or not m['complete_motion_coverage']
        or not g['complete_motion_coverage'] or g['actual_geometry_sample_count'] != 295
        or pub['source_sha256'] != sha(scene) or pub['cycle_sha256'] != sha(recipe)
        or pub['status'] != 'complete' or pub['author_approved']):
    raise ValueError('Final evidence incomplete or mismatched')
if read(source_receipt)['status'] != 'CANDIDATE_UNAPPROVED':
    raise ValueError('Body source must remain unapproved')
candidate = {
    'revision': 'R38 X high-hip forward-weight dig',
    'state': 'AUTHOR_REVIEW_PENDING_LEFT_GARMENT_CONTACTS_OPEN',
    'scene': pin(scene), 'recipe': pin(recipe),
    'mechanical_review': pin(mechanical), 'equipped_geometry_review': pin(geometry),
    'mechanical_passed': True, 'equipped_geometry_passed': g['passed'],
    'summary': pin(summary), 'media_manifest': pin(publication),
    'preview': pin(PUBLIC/'dig_natural_arms_r38_4view.gif'), 'pixel_review': pin(pixels),
    'complete_native_loop': True, 'author_approved': False, 'installed': False,
    'scope': '4.9s complete high-hip forward hinge, direct ground press, right-grip pivot lever, common body/tool loaded lift, short side dump and exact empty return. Locked corrected BOTH-seed contacts and original p14 physical policy retained. Full shield surfaces clear; left elbow garment contacts and author style verdict remain open.',
    'shield_stow': pin(H/'out/stow_w2.json'),
    'prop_only_identity': pin(H/'out/rebind_shield_x.json'),
    'body_source_receipt': pin(source_receipt),
    'left_clothing_classification': pin(H/'out/classify_x_left_coat_summary.json'),
}
authority = ROOT/'art/hoplite/actions/DIG_CURRENT.json'
old = authority.read_bytes()
a = json.loads(old)
if a['current_dig_candidate']['scene']['sha256'] != '5839770ac2f3922b09c6f91df553d9630171c0b7555226d7b8a65e6f8c3f3463':
    raise ValueError('Authority changed from preserved rejected R37 D')
a['previous_r37_author_rejected_d'] = a['current_dig_candidate']
a['current_dig_candidate'] = a['current_motion'] = candidate
a['verification'] = pin(mechanical)
a['manifest'] = pin(publication)
a['preview'] = candidate['preview']
a['current_review_notes'] = pixels.relative_to(ROOT).as_posix()
a['dig_motion_status'] = 'R38 X complete four-view native review: high hips, forward weight, direct press/lever/lift. All589 joint/grip checks pass and shield surfaces clear all295 frames. LEFT elbow garment overlap and author choreography review remain open. No accepted dig/fill or game install.'
a['current_direction_review'] = candidate['media_manifest']
a['current_shared_dig_candidate'] = pin(H/'out/source_body_action_x.json.gz')
a['unapproved_reusable_body_source'] = pin(source_receipt)
a['unapproved_reusable_body_source_motion_verdict'] = candidate['state']
a['author_approved'] = a['installed'] = False
a['active_full_motion_development'] = H.relative_to(ROOT).as_posix()
a['next_work'] = 'Author reviews X complete native motion; resolve retained left elbow clothing overlap and working shield appearance before any source acceptance, dig/reverse-fill sprite export or game install.'
a['handoff'] = 'Use R38 X scene/recipe/summary/four-view preview and candidate-only65-bone source body bank. R37 D is author rejected. R complete draft had a real buried forearm; W/X common loaded lift removed all new centreline enclosure. Grips come from corrected BOTH seed, anatomy from original p14; do not reset caps, slide grips or certify an equipped retarget from the body bank alone.'
a['limitations'] = ['Author has not approved this new full motion.', 'LEFT elbow garment contacts remain refused; two inspected lever/lift poses have cloth/padding crossings, with no exposed-skin triangle crossings. The coat is open, so convex-hull enclosure does not establish signed solid penetration.', 'Working shield stow is visibly offset left and leaves a lower-back air gap; exact fixed mount and full selected arm/shield/coat clearance pass.', 'Numeric pose validity does not prove arm-dominant force, natural timing, dynamics or game behavior. No export, fill acceptance or installation.']
save(authority, encode(a), old)

# Retain every foreign byte while replacing only the owned work-item fields.
spec = importlib.util.spec_from_file_location('_r38_shared_owned_fields', H/'commit_review.py')
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)
pwi = ROOT/'PROJECT_WORK_ITEMS.json'
before = pwi.read_bytes()
w = json.loads(before)
parent = next(row for row in c.rows(w) if row.get('id') == 'U-HOP')
child = next(row for row in c.rows(w) if row.get('id') == 'U-HOP-02')
parent['current_parts'] = 'Installed appearance/movement/combat and historical p14 approvals retained. R38 X complete high-hip forward-weight dig has four-direction native review and reusable candidate body source; all589 joint/grip checks pass and full shield surfaces clear all295 frames. LEFT elbow garment overlap and author dig/fill acceptance remain open.'
child['status'] = 'open'
child['evidence'] += ' R38 X complete4.9s review: art/hoplite/actions/dig_natural_arms_r38/out/hoplite_natural_arms_r38_x.blend SHA4ac5b314608cfe0baf2ae45f33652dad5639364996a3716c0715003ae3a6e604; four-view loop art/hoplite/review/dig_natural_arms_r38/review_x/dig_natural_arms_r38_4view.gif. All589 saved joint/grip/feet/fingers/soil/loop checks pass; FULL selected arms/sleeves versus shield and shield/cuirass clear all295 frames. No new forearm centreline enclosure; LEFT elbow garment contacts/hull witnesses remain refused. Complete candidate65-bone body source exists, unapproved. Author motion/shield appearance verdict, garment cleanup, reverse-fill/export/game remain open.'
save(pwi, c.json_owned_rows(before, encode(w)), before)
for name, line in (
    ('WORK_LOG.md', '2026-10-08 Sol Hoplite R38: author rejected R37 robotic stroke/chair squat. Saved X4.9s complete high-hip forward-weight dig and four-view review; source4ac5b314. Replaced independent loaded-tool raise with common body/tool transport, removing deep LH centreline enclosure. Source physical caps and corrected BOTH full grasps pass all589 samples; new fixed work stow clears full selected arms/shield/coat all295 frames. LEFT elbow garment overlap remains refused; classification/pixel limits preserved. Candidate-only65-bone reusable source; no acceptance/export/install.'),
    ('DESIGN.md', '2026-10-08 Hoplite R38 confirmed: author wants high hips/soft knees, forward body weight and substantial shoulder/elbow shovel entry followed directly by handle-down levering and dirt extraction. Keep entire corrected BOTH-seed grasps and original p14 anatomy protections. X native/four-view/source bank is a complete unapproved candidate; safe joints and full shield clearance do not approve choreography or retained LEFT elbow garment overlap. Dig/fill sprites/game remain unchanged.')):
    p = ROOT/name
    before = p.read_bytes()
    if line.encode() in before:
        raise ValueError('Duplicate R38 tracking line')
    eol = b'\r\n' if b'\r\n' in before else b'\n'
    separator = eol if before.endswith(eol) else eol*2
    save(p, before+separator+line.encode()+eol, before)
print(json.dumps({'current': candidate['revision'], 'author_approved': False, 'installed': False,
                  'owned_work_item_fields_only': True}))
