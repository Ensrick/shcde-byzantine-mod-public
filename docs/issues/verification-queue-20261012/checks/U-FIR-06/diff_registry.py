"""U-FIR-06 offline check: approved Fire Siphoner source registry vs installed art manifest.

Read-only. Stdlib only (py -3 -I). Inputs are passed as absolute paths; output JSON goes to the
scratch folder given as the last argument.
"""
import csv, hashlib, json, sys
from collections import Counter, defaultdict
from pathlib import Path

REPO, ATLAS, STATS, OUT = map(Path, sys.argv[1:5])
FS = REPO / 'art/fire_siphoner'

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

finish = json.loads((FS / 'finish_r1/final_receipt.json').read_text(encoding='utf-8'))
r3 = json.loads((FS / 'firing_candidate/r3/receipt.json').read_text(encoding='utf-8'))
r2 = json.loads((FS / 'firing_candidate/r2/receipt.json').read_text(encoding='utf-8'))
r3_approval = json.loads((FS / 'firing_candidate/r3/author_approval.json').read_text(encoding='utf-8'))
mapping_checks = json.loads((FS / 'game_r1/export_mapping_checks.json').read_text(encoding='utf-8'))
manifest = json.loads((ATLAS / 'manifest.json').read_text(encoding='utf-8'))

# --- installed frames ---
rows = list(csv.DictReader(open(ATLAS / 'frames.tsv', encoding='utf-8'), delimiter='\t'))
stats = {(int(r['slot']), int(r['alt'])): r for r in csv.DictReader(open(STATS, encoding='utf-8'), delimiter='\t')}
prim = {int(r['slot']) for r in rows if r['alt'] == '0'}
alt = {int(r['slot']) for r in rows if r['alt'] == '1'}

# --- the frozen export mapping (replicated from runtime/preview/tools/unit_fire_siphoner_final.py,
#     unit_fire_siphoner_game.py and unit_fire_siphoner_gpu_game_r2.py) ---
NATIVE = {  # block: (first slot formula, phases, facings)
    'walk': None, 'melee': (120, range(1, 33)), 'aim': (376, range(1, 33)), 'idle': None,
    'death_arrow': (672, range(1, 25)), 'death_back': (864, range(1, 25)), 'death_forward': (1056, range(1, 25)),
}
DEATHS = {'death_arrow': 'arrow', 'death_back': 'forward', 'death_forward': 'forward'}
BANKS = {'ready': (1256, 32, True), 'rest': (1512, 40, True), 'inspection': (1832, 48, False), 'run': (2216, 16, True),
         'vertical': (2344, 32, False), 'cheer': (2600, 32, False), 'aim_low': (2856, 32, False), 'aim_high': (3112, 32, False)}

def plan():
    out = []  # (block, phase, facing, alt, slot, label)
    for p in range(16):
        for a in (False, True):
            for f in range(8):
                out.append(('walk', p, f, a, 8 * p + f, 'walk'))
    for p in range(1, 33):
        for f in range(8):
            out.append(('melee', p, f, False, 120 + 8 * p + f, 'diagonal'))
            lab = 'ready_to_aim' if p <= 8 else 'aim' if p <= 24 else 'aim_to_ready'
            out.append(('aim', p, f, False, 376 + 8 * p + f, lab))
    for p in range(1, 41):
        out.append(('idle', p, 3, False, p + 639, 'ready' if p < 16 else 'rest'))
    for b, base in (('death_arrow', 672), ('death_back', 864), ('death_forward', 1056)):
        for p in range(1, 25):
            for f in range(8):
                out.append((b, p, f, False, base + 8 * p + f, 'death_' + DEATHS[b]))
    for lab, (first, count, _c) in BANKS.items():
        for p in range(count):
            for f in range(8):
                if lab in ('aim_low', 'aim_high'):
                    q = p + 1
                    l2 = 'ready_to_' + lab if q <= 8 else lab if q <= 24 else lab + '_to_ready'  # r2 corrected labels
                else:
                    l2 = lab
                out.append(('private_' + lab, p, f, False, first + 8 * p + f, l2))
    return out

planned = plan()
planned_keys = {(s, int(a)) for _b, _p, _f, a, s, _l in planned}
installed_keys = {(int(r['slot']), int(r['alt'])) for r in rows}
by_block = defaultdict(list)
for item in planned:
    by_block[item[0]].append(item)

blocks = {}
for b, items in by_block.items():
    facings = sorted({f for _b, _p, f, _a, _s, _l in items})
    missing = [(s, int(a)) for _b, _p, _f, a, s, _l in items if (s, int(a)) not in installed_keys]
    red = [int(stats[(s, int(a))]['team_red_px']) for _b, _p, _f, a, s, _l in items if (s, int(a)) in stats]
    zero_red = [(s, int(a)) for _b, _p, _f, a, s, _l in items if (s, int(a)) in stats and int(stats[(s, int(a))]['team_red_px']) == 0]
    empty = [(s, int(a)) for _b, _p, _f, a, s, _l in items if (s, int(a)) in stats and int(stats[(s, int(a))]['opaque']) == 0]
    green0 = [(s, int(a)) for _b, _p, _f, a, s, _l in items if (s, int(a)) in stats and int(stats[(s, int(a))]['green_px']) == 0]
    per_facing_red = defaultdict(int)
    for _b, _p, f, a, s, _l in items:
        if (s, int(a)) in stats:
            per_facing_red[f] += int(stats[(s, int(a))]['team_red_px'])
    blocks[b] = {
        'frames': len(items), 'facings': facings, 'labels': dict(Counter(l for *_x, l in items)),
        'slots': f"{min(s for *_y, s, _l in items)}-{max(s for *_y, s, _l in items)}",
        'missing_frames': len(missing), 'empty_colour_frames': len(empty),
        'zero_team_mask_frames': len(zero_red), 'zero_team_mask_slots': zero_red[:24],
        'zero_green_ramp_frames': len(green0),
        'team_red_px_min': min(red) if red else None, 'team_red_px_median': sorted(red)[len(red) // 2] if red else None,
        'team_red_px_per_facing': dict(sorted(per_facing_red.items())),
        'max_red_value': max(int(stats[(s, int(a))]['max_red']) for _b, _p, _f, a, s, _l in items if (s, int(a)) in stats),
    }

# --- registry comparison ---
installed_labels = Counter(l for *_x, l in planned)
manifest_actions = sorted({src['action'] for rep in manifest['replacements'] for src in rep['sources']})
finish_labels = list(finish['pairs']) + ['death_' + d for d in finish['deaths']]
r3_labels = list(r3['pairs']) + ['death_' + d for d in r3['deaths']]
not_exported = [l for l in r3_labels if l not in installed_labels]
changed_since_install = {}
for lab in r3['pairs']:
    a, c = finish['pairs'][lab], r3['pairs'][lab]
    if (a['body'], a['prop'], a.get('plume')) != (c['body'], c['prop'], c.get('plume')) or a['range'] != c['range']:
        changed_since_install[lab] = {'installed_body': a['body'], 'approved_r3_body': c['body'],
                                      'installed_frames': installed_labels.get(lab, 0)}
stale_frames = sum(v['installed_frames'] for v in changed_since_install.values())

doc = {
    'check': 'U-FIR-06 registry vs installed manifest',
    'inputs': {
        'installed_manifest_sha256': sha(ATLAS / 'manifest.json'), 'installed_frames_tsv_sha256': sha(ATLAS / 'frames.tsv'),
        'finish_r1_receipt_sha256': sha(FS / 'finish_r1/final_receipt.json'),
        'r3_receipt_sha256': sha(FS / 'firing_candidate/r3/receipt.json'),
        'r3_approval': r3_approval,
        'export_mapping_checks_sha256': sha(FS / 'game_r1/export_mapping_checks.json'),
        'stats_tsv_sha256': sha(STATS),
    },
    'installed_source_blend_sha256': sorted({src['sha256'] for rep in manifest['replacements'] for src in rep['sources']}),
    'finish_r1_blend_sha256': finish['candidate_sha256'], 'r3_blend_sha256': r3['candidate_sha256'],
    'installed_frames': len(rows), 'installed_primary': len(prim), 'installed_alternate': len(alt),
    'planned_equals_installed': planned_keys == installed_keys,
    'extra_installed': sorted(installed_keys - planned_keys)[:20], 'missing_installed': sorted(planned_keys - installed_keys)[:20],
    'mapping_checks_blocks_match': {b: (mapping_checks['blocks'][b], len(by_block[b])) for b in by_block},
    'manifest_actions': manifest_actions,
    'installed_label_frames': dict(installed_labels),
    'registry_labels_finish_r1': len(finish_labels), 'registry_labels_r3': len(r3_labels),
    'approved_labels_not_exported': not_exported,
    'labels_changed_after_install_r3_vs_installed': changed_since_install,
    'installed_frames_from_superseded_actions': stale_frames,
    'blocks': blocks,
    'team_mask_red_pixels_total': sum(int(s['team_red_px']) for s in stats.values()),
}
OUT.write_text(json.dumps(doc, indent=1) + '\n', encoding='utf-8')
print(json.dumps({k: doc[k] for k in ('planned_equals_installed', 'installed_frames', 'approved_labels_not_exported',
                                       'installed_frames_from_superseded_actions', 'team_mask_red_pixels_total')}, indent=1))
for b, v in blocks.items():
    print(b, v['frames'], 'facings', v['facings'], 'missing', v['missing_frames'], 'empty', v['empty_colour_frames'],
          'zeroTeam', v['zero_team_mask_frames'], 'zeroGreen', v['zero_green_ramp_frames'], 'redMin', v['team_red_px_min'],
          'redMed', v['team_red_px_median'], 'maxRed', v['max_red_value'], v['labels'])
print('changed after install:', {k: v['installed_frames'] for k, v in changed_since_install.items()})
