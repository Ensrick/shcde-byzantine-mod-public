"""Pin current approved art and complete native motion inputs, without rewriting them."""
from pathlib import Path
import hashlib, json, subprocess

H = Path(__file__).resolve().parent
R = H.parents[3]
read = lambda p: json.loads(p.read_text(encoding='utf8'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
old = read(R / 'art/cataphract/review/sprite_pilot_r96/approved_sources.json')
actions = []
for src in old['actions']:
    item = {k: src[k] for k in ['action', 'scene', 'sha256', 'receipt', 'author_approval']}
    item['motion_authority'] = 'Earlier shown complete native action; subsequent fitting/material corrections must be transferred separately.'
    if item['action'] == 'medium_lance':
        p = 'art/cataphract/review/helmet_steel_r108/scene_receipt.json'
        rec = read(R / p)
        item.update(scene=rec['scene'], sha256=rec['scene_sha256'], receipt=p)
        item['motion_authority'] = 'R106 raised forward thrust with R105D corrected teardrop mount/rein; R108 approved helmet. Retain complete source recovery.'
    if item['action'] == 'downward_lance':
        p = 'art/cataphract/review/shield_forearm_fit_r105/fit_c_receipt.json'
        rec = read(R / p)
        item.update(scene=rec['candidate'], sha256=rec['candidate_sha256'], receipt=p)
        item['motion_authority'] = 'R94 original downward thrust with R105C corrected teardrop mount. Retain complete source recovery.'
    actions.append(item)
for action, path, approval in [
    ('rest', 'art/cataphract/review/variant_fit_finish_r114/fit_receipt.json', 'art/cataphract/review/variant_fit_finish_r114/author_approval.json'),
    ('rare_rest', 'art/cataphract/review/wrist_connection_r111/rare_scene_receipt.json', 'art/cataphract/review/lift_lower_shake_r48/author_approval.json'),
    ('lance_walk', 'art/cataphract/review/lance_walk_r112/scene_receipt.json', 'art/cataphract/review/lance_walk_r112/author_approval.json'),
]:
    rec = read(R / path)
    actions.append({'action': action, 'scene': rec['scene'], 'sha256': rec['scene_sha256'],
                    'receipt': path, 'author_approval': approval,
                    'motion_authority': 'Current source preserving approved native motion; exact shown fitting scope remains in approval record.'})
for item in actions:
    assert sha(R / item['scene']) == item['sha256'], item['action']
    item['receipt_sha256'] = sha(R / item['receipt'])
    item['approval_sha256'] = sha(R / item['author_approval'])
    item['source_bytes'] = (R / item['scene']).stat().st_size
art_inputs = [
    'art/cataphract/review/variant_fit_finish_r114/author_approval.json',
    'art/cataphract/review/variant_fit_finish_r114/fit_receipt.json',
    'art/cataphract/review/variant_fit_finish_r114/native_verification.json',
    'art/cataphract/review/variant_fit_finish_r114/materials.py',
    'art/cataphract/review/variant_fit_finish_r114/appearance_rules.json',
    'art/cataphract/review/variant_palette_r113/helpers.py',
    'art/cataphract/review/shield_masks_r101/adapter.py',
    'art/cataphract/review/sprite_pilot_r96/sprite_config.json',
    'art/cataphract/review/shield_packages_r100/catalog.json',
    'art/cataphract/shields/catalog.json',
    'art/hoplite/CARRIER_KNIGHT.md',
    'art/hoplite/sprites/render_sprites.py',
    'art/hoplite/sprites/finish_sprites.py',
]
record = {
    'schema': 'cataphract_production_inputs/1', 'date': '2026-10-14',
    'approval_commit': '99f700f30e',
    'checkpoint_head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=R).decode().strip(),
    'actions': actions, 'inputs': {p: sha(R / p) for p in art_inputs},
    'appearance': {'shields': 23, 'horse_coats': ['Bay', 'Black', 'IronGrey', 'Chestnut', 'Palomino', 'White'],
                   'armor_styles': ['lamellar', 'scale'], 'armor_finishes': ['steel', 'fire_gilded'],
                   'weapons': ['mace', 'lance'], 'owner_color_banks': ['normal', 'Black_depth', 'Yellow_white_gold_art']},
    'preservation': ['Original fists and rest binds', 'Source bone motion and recovery', 'Full native cloth/plume motion',
                     'Texture/UV and native 3D team eligibility', 'One native evaluated snapshot facing rotation'],
    'production_gates': {
        'source_compatible_fit_propagation': 'PENDING outside the approved current rest/lance walk',
        'complete_action_equipment_checks': 'PENDING for production assemblies',
        'sprite_export': 'PENDING; begin with approved rest, not the stale R96 walk pilot',
        'runtime_routing': 'PENDING shield/style/six-coat/owner-color and long secondary-loop routing',
        'installation': 'PENDING complete committed package; do not install partial pilot',
        'game_acceptance': 'PENDING author test',
    },
}
assert not (H / 'inputs.json').exists()
(H / 'inputs.json').write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
print('Pinned', len(actions), 'native motion sources;', sum(x['source_bytes'] for x in actions), 'bytes; no source write')
