"""Record the exact R71 visual verdict and narrower shared-motion scope."""
from intake import *

quote = "It's great, but I didn't necissarily need different versions for every shield, just wanted to pick a shield that works with all of them."
evidence = {}
for shape in ('round', 'teardrop'):
    rec = json.loads((H / (shape + '_scene_receipt.json')).read_text(encoding='utf-8'))
    media = json.loads((H / (shape + '_media_receipt.json')).read_text(encoding='utf-8'))
    assert sha(Path(rec['scene'])) == rec['sha256']
    assert sha(H / media['game']['path']) == media['game']['sha256']
    evidence[shape] = {'scene': rec['scene'], 'sha256': rec['sha256'], 'shown_game_view': media['game']}

approval = {
    'status': '3D-APPROVED shown R71 shield-drop previews only',
    'date': '2026-10-08', 'author_quote': quote,
    'candidate_commit': '7f677b32f27affc2e468a7fb52b1d646933d076d',
    'scope': 'Shown round and white-chevron teardrop complete death previews; shield release accepted in those shown assemblies.',
    'production_direction': 'One shared shield-drop animation. Use the larger teardrop as the reference candidate; check other shield shapes against that same bake. Separate trajectories are not a requirement.',
    'canonical_shared_candidate': 'teardrop',
    'canonical_choice': 'Agent choice of existing larger-shield candidate, not a separate author selection between trajectories.',
    'evidence': evidence,
    'remaining': ['Compatibility checks of all retained shield shapes on the shared bake', 'Exact appearance/material preservation on swaps', 'Export, routing, installation and author in-game verdict'],
    'not_accepted': ['Unshown combinations', 'Universal shield compatibility', 'Sprites', 'Installation', 'Game behavior'],
}
(H / 'author_approval.json').write_text(json.dumps(approval, indent=2) + '\n', encoding='utf-8')

p = H / 'README.md'; t = p.read_text(encoding='utf-8')
t = t.replace('Native review proposal: the author reopened shield contact in the otherwise approved',
    'Author approved the two shown R71 previews on 2026-10-08; see `author_approval.json`.\nThe production direction is **one shared shield-drop animation**, with the larger\nteardrop candidate as the reference for compatibility checks. Existing round and\nteardrop experiments remain preserved; they are not a requirement for separate\nanimations per shield.\n\nThe author reopened shield contact in the otherwise approved')
t = t.replace('A complete native preview and author verdict\nare required before promotion.', 'Shown native previews are approved; shared-bake compatibility, export and\nin-game acceptance remain open.')
t = t.replace('The loose attachment is proposed, not author-approved.', 'The release is approved in the shown previews; compatibility with unshown shields remains open.')
t = t.replace('Author\napproval of the release and whole motion remains a separate gate.', 'The shown release has author approval. Unshown combinations and game behavior\nremain separate gates.')
t = t.replace('Different physical geometry needs its own\nsimulation and actual-surface checks; matching bounds alone does not justify\nreusing a trajectory.', 'Different physical geometry needs actual-surface checks against the same\nshared bake; matching bounds alone does not certify compatibility. Resimulation\nis only needed if that shared result fails, not automatically for each design.')
t = t.replace('No candidate motion in this review', 'Pending compatibility check on the shared teardrop bake')
t = t.replace('This table groups measured actual surfaces, not historical unit names or\npaint colours. It does not grant an automatic shared physics bake. The next\nauthor review is the release behavior on the two complete candidates; then\nvalidate each remaining physical group and individual appearance before export.',
    'This table groups measured actual surfaces, not historical unit names or\npaint colours. Next, swap each retained shape onto the shared teardrop bake\nand verify actual contacts and preserved appearance. Keep one production\nanimation wherever those checks pass; correct only actual compatibility failures.')
t = t.replace('the author has not approved that choice yet.', 'the author approved the shown release on 2026-10-08.')
t = t.replace('white-chevron; other teardrop physical groups need separate trajectories\n  and review.', 'white-chevron; remaining groups need compatibility checks on the common\n  trajectory, not a separate animation by default.')
p.write_text(t, encoding='utf-8')

p = R / 'art/cataphract/CURRENT_RIDER_REVIEW.json'; d = json.loads(p.read_text(encoding='utf-8'))
d['shield_death_contact_status'] = '3D-APPROVED shown R71 round/white-chevron teardrop previews, 2026-10-08. Author clarifies one shared shield-drop animation, not one per shield. Larger teardrop selected as reference for shared-bake shape compatibility checks; those checks/export/install/game remain open. Original fall and R69 approval preserved.'
d['shield_death_contact_author_approval'] = 'art/cataphract/review/shield_collision_r71/author_approval.json'
d['shield_death_shared_reference'] = 'art/cataphract/review/shield_collision_r71/teardrop_scene_receipt.json'
p.write_text(json.dumps(d, indent=2) + '\n', encoding='utf-8')

p = R / 'art/cataphract/APPROVALS.md'; t = p.read_text(encoding='utf-8')
old = next(s for s in t.splitlines() if s.startswith('| Death shield collision |'))
new = '| Death shield collision | 3D-APPROVED shown R71 previews, 2026-10-08 | review/shield_collision_r71/author_approval.json; exact scenes/game-view hashes | Author: "It\'s great"; one shared shield-drop animation requested. Larger teardrop reference selected for compatibility checking; original fall protected | Unshown shared-bake combinations, export and game remain open; no per-shield animation requirement |'
p.write_text(t.replace(old, new), encoding='utf-8')

p = R / 'PROJECT_WORK_ITEMS.json'; d = json.loads(p.read_text(encoding='utf-8')); cat = next(x for x in d['deliverables'] if x['id'] == 'U-CAT')
cat['current_parts'] = cat['current_parts'].split(' Shield contact R71:')[0] + ' Shield contact R71: shown round/teardrop drops3D-APPROVED 2026-10-08; author wants one shared animation. Larger teardrop reference selected; check retained shapes against the common bake. Compatibility/export/game open; no install.'
item = next(x for x in cat['items'] if x['id'] == 'U-CAT-02')
item['evidence'] = item['evidence'].split(' R71 shield contact:')[0] + ' R71 shield contact: art/cataphract/review/shield_collision_r71/author_approval.json. Shown round/white-chevron teardrop full drops3D-APPROVED 2026-10-08. Author clarifies one shared animation; larger teardrop reference selected for all retained shapes. Common-bake contact/material compatibility checks remain; separate simulations are not required by default. Export/game and the full work item remain open; no install.'
p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

p = R / 'WORK_LOG.md'; lines = p.read_text(encoding='utf-8').splitlines()
for i, line in enumerate(lines):
    if 'Cataphract chat)' in line and '| Shield death collisions R71 |' in line:
        lines[i] = line.split('| ACTIVE:')[0].replace('| Shield death collisions R71 |', '| ~~Shield death collisions R71~~ |') + '| RECORDED: author approves shown R71 drops and clarifies one shared animation. Larger teardrop reference selected; remaining shapes need common-bake compatibility checks only. Exact scenes/media retained; no model/export/install changes |'
p.write_text('\n'.join(lines) + '\n', encoding='utf-8')
print('Recorded exact shown-preview approval and single shared-animation scope; no art bytes changed.')
