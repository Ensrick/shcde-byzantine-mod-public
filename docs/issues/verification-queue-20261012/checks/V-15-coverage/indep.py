import csv, sys, hashlib, json
from pathlib import Path
from collections import Counter
root = Path(sys.argv[1]) / 'BepInEx/plugins/ByzantineUnits/units/Vanguard'
def rows(d):
    with (d/'frames.tsv').open(encoding='utf8', newline='') as f:
        return {(int(r['slot']), int(r['alt'])): int(r['page']) for r in csv.DictReader(f, delimiter='\t')}
base = rows(root/'body_skirmisher')
print('base rows', len(base), 'by page', sorted(Counter(base.values()).items()))
print('base alt rows', sum(1 for k in base if k[1]==1), 'max slot', max(k[0] for k in base))
bm = json.loads((root/'body_skirmisher/manifest.json').read_text(encoding='utf8'))
print('base manifest pages', [(p['name'], p['sha256'][:8]) for p in bm['pages']])
banks = sorted((root/'shields').rglob('body_skirmisher/frames.tsv'))
print('banks', len(banks))
R = [('climb',888,983),('throw',1496,1751),('d1',1752,1943),('d2',1944,2135),('gap',2136,2171),('d3',2172,2363),('lf',2364,2427),('relax',2428,3195),('all',0,4575)]
tot_legacy_native = 0
sigs = Counter()
for t in banks:
    ov = rows(t.parent)
    cls = Counter()
    for s in range(0, 4576):
        for alt in (0, 1):
            # fill: ov alt else base alt; ov normal else base normal; pick alt if alt request and exists
            A = ('o', ov[(s,1)]) if (s,1) in ov else (('b', base[(s,1)]) if (s,1) in base else None)
            N = ('o', ov[(s,0)]) if (s,0) in ov else (('b', base[(s,0)]) if (s,0) in base else None)
            r = A if (alt and A) else N
            c = 'null' if r is None else ('cur' if r[0]=='o' else f'base{r[1]}')
            cls[(alt, c)] += 1
            if alt == 0 and r and r[0]=='b' and r[1] in (0,1) and s < 2428:
                tot_legacy_native += 1
    sigs[json.dumps(sorted((f'{k[0]}{k[1]}', v) for k, v in cls.items()))] += 1
    # check overlay pages only 0/1 and any overlay key in legacy ranges
    inleg = [k for k in ov if 888<=k[0]<=983 or 1496<=k[0]<=2427]
    if inleg: print('overlay has keys in legacy ranges', t.parent, len(inleg))
print('distinct class signatures', len(sigs)); print(list(sigs.items())[0])
print('legacy native normal slots across 18 (slots<2428):', tot_legacy_native)
# base page usage by range
for n, lo, hi in R:
    c = Counter((base[k], k[1]) for k in base if lo <= k[0] <= hi)
    print(n, lo, hi, sorted(c.items()))
