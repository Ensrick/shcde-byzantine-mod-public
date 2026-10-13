"""V-15 extended Vanguard coverage audit (offline, read-only).

Derived from art/vanguard/game_ready_r139/audit_coverage.py (sha256 4dcb647a..., commit f4fe8eef).
Fixes its known gaps:
  * ACTION_RANGES now tile 0..4575 contiguously: adds ladder fall 2364-2427, the unassigned
    native gap 2136-2171, relaxed idle clips 2428-3195 (and the 2556-2683 hole), passing cut,
    Cheer and the four private idles; melee split into thrust/overhead.
  * Base-bank slots are mapped to look-2 groups through the per-group frames.json whose sha256
    equals manifest.replacements[].framesJsonSha256 (not framesFrom order).
  * Overlay slots are mapped to R138 groups by re-deriving keys from the per-group frames.json
    each R138 packer read (R135 pack.py rule), and the derived key set is compared with the
    installed frames.tsv.
  * Provenance is the page each resolved FrameArt lives on, after the installed loader's
    overlay fill (decompile 178aedb3 UnitsPlugin: Normal/Alternate null -> base object),
    for normal AND alternate requests (SetBodySpriteHook: Alternate[s] ?? Normal[s]).
Nothing is written outside --out.
"""
import argparse, csv, hashlib, json, re, os, glob
from pathlib import Path
from collections import Counter, defaultdict, OrderedDict

ACTION_RANGES = [  # name, lo, hi, reach
    ('walk_javelin', 0, 127, 'native'),
    ('walk_sword', 128, 255, 'native'),
    ('run_javelin', 256, 383, 'native'),
    ('run_sword', 384, 511, 'native'),
    ('melee_thrust', 512, 639, 'native'),
    ('melee_overhead', 640, 767, 'native'),
    ('dig_fill', 768, 887, 'native'),
    ('climb', 888, 983, 'native'),
    ('native_idle_javelin', 984, 1239, 'native'),
    ('native_idle_sword', 1240, 1495, 'native'),
    ('throw', 1496, 1751, 'native'),
    ('death_arrow_111', 1752, 1943, 'native'),
    ('death_backward_114_116', 1944, 2135, 'native'),
    ('gap_2136_2171', 2136, 2171, 'native-unassigned'),
    ('death_forward_113', 2172, 2363, 'native'),
    ('ladder_fall_112', 2364, 2427, 'native'),
    ('relaxed_clip_spin', 2428, 2555, 'private-relaxed'),
    ('gap_2556_2683', 2556, 2683, 'private-unassigned'),
    ('relaxed_clip_glance', 2684, 2939, 'private-relaxed'),
    ('relaxed_clip_swing', 2940, 3195, 'private-relaxed'),
    ('gap_3196_3199', 3196, 3199, 'private-unassigned'),
    ('passing_cut', 3200, 3327, 'private'),
    ('cheer', 3328, 3551, 'private'),
    ('private_alert_javelin', 3552, 3807, 'private'),
    ('private_rest_javelin', 3808, 4063, 'private'),
    ('private_alert_sword', 4064, 4319, 'private'),
    ('private_rest_sword', 4320, 4575, 'private'),
]
MAX_SLOT = 4575  # VanguardAnimation.MaxSlot / UnitVariant.MaxArtSlot for byzantine:vanguard
PAINTS = ["chevrons_white", "chevrons_gold", "diagonal_white", "diagonal_gold", "cross_bs_gold",
          "four_discs_gold", "crescent_star", "flower_border", "chi_rho_gold"]  # decompile order
NAME = re.compile(r'^(?P<file>[a-z0-9_]+)-(?P<slot>\d+)(?P<alt>x?)$')


_SHA = {}


def sha(p):
    k = os.path.normcase(os.path.abspath(str(p)))
    if k not in _SHA:
        _SHA[k] = hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()
    return _SHA[k]


def read_tsv(folder):
    with (folder / 'frames.tsv').open(encoding='utf8', newline='') as f:
        rows = list(csv.DictReader(f, delimiter='\t'))
    out = {}
    for r in rows:
        k = (int(r['slot']), int(r['alt']))
        assert k not in out, f'duplicate key {k} in {folder}'
        out[k] = r
    return out


def range_of(slot):
    for name, lo, hi, reach in ACTION_RANGES:
        if lo <= slot <= hi:
            return name
    return None


def look2_groups(manifest, repo):
    """(slot, alt) -> look-2 group, from the frames.json whose sha256 == framesJsonSha256."""
    want = {r['framesJsonSha256'].upper(): r for r in manifest['replacements']}
    found = {}
    for p in sorted(glob.glob(str(repo / 'runtime/preview/out/vanguard/frames*/*/frames.json'))):
        h = sha(p)
        if h in want and want[h]['group'] not in found:
            found[want[h]['group']] = p
    missing = [r['group'] for r in manifest['replacements'] if r['group'] not in found]
    assert not missing, f'frames.json not found for {missing}'
    keymap, evidence = {}, []
    for r in manifest['replacements']:
        p = found[r['group']]
        doc = json.loads(Path(p).read_text(encoding='utf8'))
        n = 0
        for rec in doc['frames']:
            if not rec.get('slot'):
                continue
            m = NAME.match(rec['slot'])
            k = (int(m['slot']), 1 if m['alt'] == 'x' else 0)
            assert k not in keymap, k
            keymap[k] = r['group']
            n += 1
        assert n == r['framesHere'], (r['group'], n, r['framesHere'])
        evidence.append({'group': r['group'], 'framesJson': os.path.relpath(p, repo).replace('\\', '/'),
                         'sha256': r['framesJsonSha256'], 'keys': n})
    return keymap, evidence


def r138_groups(plan_path, bank_rel):
    """Re-derive (slot, alt) -> R138 group exactly as R135 pack.py (as adapted by R137 pack.py /
    R138 pack_triangle.py) did, from the per-group frames.json each packer read."""
    plan = json.loads(Path(plan_path).read_text(encoding='utf8'))
    tri = bank_rel.startswith('triangular/')
    key = bank_rel.split('/')[-1]
    keymap, files = {}, []
    for g in plan['groups']:
        if tri:
            d = Path(plan['triangle_output']) / 'frames' / key / g['name']
        else:
            d = Path(plan['dig_output'] if g['name'] == 'dig' else plan['retained_r135_output']) / 'frames' / key / g['name']
        rec = json.loads((d / 'frames.json').read_text(encoding='utf8'))
        assert rec['source'] == g, ('source != plan group', bank_rel, g['name'])
        if tri:
            assert rec.get('shield_shape') == 'triangular'
        assert len(rec['frames']) == len(g['samples']) * 8
        files.append((g['name'], str(d / 'frames.json'), sha(d / 'frames.json')))
        for row in rec['frames']:
            phase, facing = row['phase'], row['facing']
            if g.get('kind') == 'movement':
                ks = [(g['first'] + (phase // 2) * 8 + facing, phase % 2)]
            else:
                ks = [(g['first'] + phase * 8 + facing, 0)]
                if g.get('kind') == 'idle' and phase % 2 == 0:
                    first = {'alert_javelin': 984, 'rest_javelin': 1112, 'alert_sword': 1240, 'rest_sword': 1368}[g['name']]
                    ks.append((first + (phase // 2) * 8 + facing, 0))
            for k in ks:
                assert k not in keymap, (bank_rel, k)
                keymap[k] = g['name'] + ('' if k[0] == ks[0][0] else '(native-idle-copy)')
    return keymap, files


def classify_base_page(page):
    return {0: 'LEGACY look-2 base page0 (2026-09-28)', 1: 'LEGACY look-2 base page1 (2026-09-28)',
            2: 'R122 base page2 (2026-10-08 06:19)', 3: 'R123/R124 base page3 (2026-10-08 10:23)',
            4: 'CURRENT R138 base page4 (chevrons_white paint)', 5: 'CURRENT R138 base page5 (chevrons_white paint)'}[page]


def resolve(slot, alt_request, ov, base):
    """Return (source, page) after the loader fill + SetBodySpriteHook precedence.
    ov=None means the base bank itself is drawn (global 0 / ghost / shields rejected)."""
    def get(tbl, k):
        r = tbl.get(k) if tbl is not None else None
        return None if r is None else int(r['page'])
    bankA = bankN = None
    if ov is not None:
        p = get(ov, (slot, 1)); bankA = ('overlay', p) if p is not None else None
        p = get(ov, (slot, 0)); bankN = ('overlay', p) if p is not None else None
    if bankA is None:
        p = get(base, (slot, 1)); bankA = ('base', p) if p is not None else None
    if bankN is None:
        p = get(base, (slot, 0)); bankN = ('base', p) if p is not None else None
    if alt_request and bankA is not None:
        return bankA
    return bankN


def label(res, bank_rel):
    if res is None:
        return 'NULL'
    src, page = res
    if src == 'overlay':
        return f'CURRENT R138 own overlay page{page}'
    return classify_base_page(page) + ('' if bank_rel == 'base' else ' via base fill')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--game', type=Path, required=True)
    ap.add_argument('--repo', type=Path, required=True)
    ap.add_argument('--plan', type=Path, required=True, help='C:/CodexArtWork/vanguard-game-r138-final/plan.json')
    ap.add_argument('--r138-receipt', type=Path, required=True)
    ap.add_argument('--log', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()

    # contiguous tiling check
    exp = 0
    for name, lo, hi, _ in ACTION_RANGES:
        assert lo == exp, (name, lo, exp); exp = hi + 1
    assert exp == MAX_SLOT + 1

    root = a.game / 'BepInEx/plugins/ByzantineUnits/units/Vanguard'
    base_dir = root / 'body_skirmisher'
    bm = json.loads((base_dir / 'manifest.json').read_text(encoding='utf8'))
    assert sha(base_dir / 'frames.tsv') == bm['framesSha256'].upper()
    base = read_tsv(base_dir)
    for i, p in enumerate(bm['pages']):
        assert sha(base_dir / p['name']) == p['sha256'].upper() and sha(base_dir / p['mask']) == p['maskSha256'].upper(), p
    banks = OrderedDict()
    for shape in (0, 1):
        for paint in PAINTS:
            rel = paint if shape == 0 else 'triangular/' + paint
            d = root / 'shields' / rel / 'body_skirmisher'
            m = json.loads((d / 'manifest.json').read_text(encoding='utf8'))
            assert sha(d / 'frames.tsv') == m['framesSha256'].upper(), rel
            for p in m['pages']:
                assert sha(d / p['name']) == p['sha256'].upper() and sha(d / p['mask']) == p['maskSha256'].upper(), (rel, p)
            banks[rel] = {'dir': d, 'manifest': m, 'rows': read_tsv(d)}
    assert len(banks) == 18 and len(list((root / 'shields').rglob('body_skirmisher/frames.tsv'))) == 18

    # --- provenance: installed bytes vs R138 receipt
    rc = json.loads(a.r138_receipt.read_text(encoding='utf8'))
    rec_files = {f['target']: f['sha256'].upper() for f in rc['installedFiles']}
    prov = {'r138ReceiptFiles': 0, 'r138Match': 0, 'r138Mismatch': [], 'notInR138Receipt': []}
    for f in sorted((root).rglob('*')):
        if f.is_file():
            t = 'BepInEx/plugins/ByzantineUnits/units/Vanguard/' + f.relative_to(root).as_posix()
            if t in rec_files:
                prov['r138ReceiptFiles'] += 1
                if sha(f) == rec_files[t]:
                    prov['r138Match'] += 1
                else:
                    prov['r138Mismatch'].append(t)
            else:
                prov['notInR138Receipt'].append({'file': t, 'sha256': sha(f), 'mtime': os.path.getmtime(f)})

    # base pages 4/5 == chevrons_white overlay pages 0/1 ?
    cw = banks['chevrons_white']
    page_eq = {f'base page{4+i}': (bm['pages'][4 + i]['sha256'].upper() == cw['manifest']['pages'][i]['sha256'].upper())
               for i in range(2)}
    # base rows on page 4/5 identical to chevrons_white overlay rows (page - 4)?
    cw_rows = cw['rows']
    same = diff = 0
    for k, r in base.items():
        if int(r['page']) >= 4:
            o = cw_rows.get(k)
            if o and int(o['page']) == int(r['page']) - 4 and all(o[c] == r[c] for c in ('x', 'y', 'w', 'h', 'pivot_x', 'pivot_y')):
                same += 1
            else:
                diff += 1
    base_from_cw = {'rowsOnPage4or5': same + diff, 'identicalToChevronsWhiteOverlay': same, 'different': diff,
                    'chevronsWhiteOverlayKeys': len(cw_rows),
                    'overlayKeysNotOnBasePage4or5': sorted(k for k in cw_rows if int(base.get(k, {'page': '-1'})['page']) < 4)[:20]}

    # --- group maps
    l2map, l2evidence = look2_groups(bm, a.repo)
    r122 = {}
    for s in bm.get('r122Sources', []):
        for i in range(len(s['samples']) * 8):
            r122[(s['first'] + i, 0)] = 'r122:' + s['name']
    r138 = {}
    r138files = {}
    for rel, b in banks.items():
        km, files = r138_groups(a.plan, rel)
        r138[rel] = km
        r138files[rel] = files
        inst = set(b['rows'])
        der = set(km)
        assert inst == der, (rel, len(inst - der), len(der - inst), sorted(inst ^ der)[:10])

    # base rows by page and by look-2 group
    base_page_by_range = defaultdict(Counter)
    base_group_by_page = defaultdict(Counter)
    for k, r in base.items():
        pg = int(r['page'])
        base_page_by_range[range_of(k[0])][(pg, k[1])] += 1
        g = l2map.get(k) if pg in (0, 1) else (r122.get(k, 'r122:?') if pg == 2 else ('r123/124' if pg == 3 else 'r138:' + r138['chevrons_white'].get(k, '?')))
        base_group_by_page[pg][g] += 1
    # look-2 keys superseded (look-2 group key now on a later page)
    l2_superseded = Counter()
    l2_live = Counter()
    for k, g in l2map.items():
        r = base.get(k)
        if r is None:
            l2_superseded[g + ':MISSING'] += 1
        elif int(r['page']) in (0, 1):
            l2_live[g] += 1
        else:
            l2_superseded[g] += 1

    # --- resolution table
    table = []  # rows: bank, range, request, label, count
    summary = defaultdict(lambda: defaultdict(Counter))
    all_banks = [('base', None)] + [(rel, b['rows']) for rel, b in banks.items()]
    for rel, ov in all_banks:
        for name, lo, hi, reach in ACTION_RANGES:
            for req in ('normal', 'alternate'):
                c = Counter()
                for s in range(lo, hi + 1):
                    c[label(resolve(s, req == 'alternate', ov, base), rel)] += 1
                for lab, n in sorted(c.items()):
                    table.append({'bank': rel, 'range': name, 'lo': lo, 'hi': hi, 'reach': reach, 'request': req, 'resolvesTo': lab, 'slots': n})
                summary[rel][(name, req)] = c

    # identical-across-overlays check
    sig = {}
    for rel in banks:
        sig[rel] = json.dumps({f'{k[0]}|{k[1]}': dict(v) for k, v in summary[rel].items()}, sort_keys=True)
    distinct = Counter(sig.values())

    # --- log cross-check
    routes = []
    for i, line in enumerate(a.log.read_text(encoding='utf8', errors='replace').splitlines(), 1):
        if 'VANGUARD_ROUTE ' in line:
            d = json.loads(line.split('VANGUARD_ROUTE ', 1)[1])
            art, alt = d['art'], d['alternate']
            preds = Counter()
            labs = Counter()
            for rel, b in banks.items():
                res = resolve(art, alt, b['rows'], base)
                preds[res is not None and res[0] == 'base'] += 1
                labs[label(res, rel)] += 1
            pred = None if len(preds) != 1 else list(preds)[0]
            routes.append({'line': i, 'global': d['global'], 'native': d['native'], 'art': art, 'aiState(owner)': d['owner'],
                           'alternate': alt, 'action': d['action'], 'loggedBaseBankReuse': d['baseBankReuse'],
                           'predictedBaseBankReuseAll18': pred, 'agrees': pred == d['baseBankReuse'],
                           'artRange': range_of(art), 'drawnArt': dict(labs), 'assignedAtHook': d['assignedAtHook']})

    # --- headline counts (native reachable normal requests on overlays)
    legacy_native = Counter()
    for rel in banks:
        for name, lo, hi, reach in ACTION_RANGES:
            for lab, n in summary[rel][(name, 'normal')].items():
                if lab.startswith('LEGACY'):
                    legacy_native[(reach, name)] += n

    out = {
        'schema': 'v15-vanguard-coverage-offline/1',
        'scope': 'Installed bytes only, read-only. Provenance = page of the FrameArt the installed loader+hook resolve for each (slot, request). Reachability per decompile 178aedb3; no game run.',
        'inputs': {
            'baseManifestSha256': sha(base_dir / 'manifest.json'), 'baseFramesSha256': bm['framesSha256'],
            'plan': str(a.plan), 'planSha256': sha(a.plan), 'r138Receipt': str(a.r138_receipt), 'r138ReceiptSha256': sha(a.r138_receipt),
            'log': str(a.log), 'logSha256': sha(a.log),
            'overlayFramesSha256': {rel: b['manifest']['framesSha256'] for rel, b in banks.items()},
        },
        'provenance': prov, 'basePage45EqualsChevronsWhiteOverlay': page_eq, 'baseRowsFromChevronsWhite': base_from_cw,
        'basePages': [{'page': i, 'name': p['name'], 'sha256': p['sha256'], 'size': [p['width'], p['height']],
                       'mtime': os.path.getmtime(base_dir / p['name'])} for i, p in enumerate(bm['pages'])],
        'look2GroupEvidence': l2evidence,
        'look2KeysStillLiveOnPage0or1': dict(l2_live), 'look2KeysSuperseded': dict(l2_superseded),
        'baseRowsByPageGroup': {str(k): dict(v) for k, v in sorted(base_group_by_page.items())},
        'baseRowsByRangePageAlt': {k: {f'p{p}a{al}': n for (p, al), n in sorted(v.items())} for k, v in base_page_by_range.items()},
        'r138OverlayDerivationEqualsInstalled': True,
        'r138FramesJson': {rel: f for rel, f in r138files.items()},
        'overlaySignaturesDistinct': len(distinct),
        'legacyNormalRequestSlotsAcross18': {f'{r}:{n}': c for (r, n), c in sorted(legacy_native.items())},
        'routes': routes,
        'table': table,
    }
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / 'coverage_v15.json').write_text(json.dumps(out, indent=1, default=str) + '\n', encoding='utf8')
    with (a.out / 'coverage_v15_table.tsv').open('w', encoding='utf8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(table[0]), delimiter='\t', lineterminator='\n'); w.writeheader(); w.writerows(table)

    # console summary
    print('provenance', {k: (v if not isinstance(v, list) else len(v)) for k, v in prov.items()})
    print('notInR138Receipt', [(x['file'].split('Vanguard/')[1], x['sha256'][:12]) for x in prov['notInR138Receipt']])
    print('basePage45==chevrons_white', page_eq, base_from_cw)
    print('look2 live', dict(l2_live)); print('look2 superseded', dict(l2_superseded))
    print('base rows by page/group', {k: dict(v) for k, v in sorted(base_group_by_page.items())})
    print('overlay signature groups:', len(distinct))
    for rel in ['base', 'chevrons_white', 'triangular/chi_rho_gold']:
        print('==', rel)
        for name, lo, hi, reach in ACTION_RANGES:
            n = summary[rel][(name, 'normal')]; al = summary[rel][(name, 'alternate')]
            print(f'  {name:24s} {lo:4d}-{hi:4d} {reach:18s} N:{dict(n)}  A:{dict(al) if al != n else "same"}')
    print('legacy normal slots across 18:', sum(legacy_native.values()), {f'{n}': c for (r, n), c in legacy_native.items()})
    agree = sum(r['agrees'] for r in routes)
    print(f'routes {len(routes)} agree {agree}')
    for r in routes:
        print(' ', r['line'], r['action'], 'native', r['native'], 'art', r['art'], 'alt', r['alternate'], 'st', r['aiState(owner)'],
              'logged', r['loggedBaseBankReuse'], 'pred', r['predictedBaseBankReuseAll18'], list(r['drawnArt'])[0] if len(r['drawnArt']) == 1 else r['drawnArt'])


if __name__ == '__main__':
    main()
