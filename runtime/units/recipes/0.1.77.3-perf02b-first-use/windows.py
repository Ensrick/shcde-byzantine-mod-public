"""Per placement window: lead time from the placement call to each page realization, and what each slow frame did."""
import sys, json, os, collections
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'attribute.py'), encoding='utf-8').read()
exec(src.split("rows = [json.loads")[0])
rows = [json.loads(l) for l in open(run + '/result.jsonl', encoding='utf-8') if l.strip()]
frames = [r for r in rows if r.get('type') == 'bzstat' and r.get('topic') == 'frame']
placements = [r for r in rows if r.get('type') == 'placement']
by_plugin_op = {(o['plugin'], o['op']): o for o in ops}
# A page realization = an op with stage 'realization' that has upload children (page path), or the upload rows' parent.
real = collections.defaultdict(list)
for o in ops:
    if o['stage'] in ('upload', 'read', 'hash', 'prefetch-take') and o['parent']:
        real[(o['plugin'], o['parent'])].append(o)
pages = []
for key, kids in real.items():
    if not any(k['stage'] == 'upload' for k in kids): continue
    if not key[0].startswith(('ByzantineUnits', 'ByzantinePreview')): continue
    t0 = min(k['t'] - k['ms'] / 1000 for k in kids); t1 = max(k['t'] for k in kids)
    label = [k['asset'] for k in kids if k['stage'] == 'upload'][0]
    misses = sum(1 for k in kids if k['stage'] == 'read'); takes = sum(1 for k in kids if k['stage'] == 'prefetch-take')
    up = sum(k['ms'] for k in kids if k['stage'] == 'upload'); rd = sum(k['ms'] for k in kids if k['stage'] in ('read', 'hash'))
    pages.append(dict(t0=t0, t1=t1, label=label, misses=misses, takes=takes, upload=up, readhash=rd))
pages.sort(key=lambda p: p['t0'])
slow = {f.get('window'): [] for f in frames}
for f in frames: slow[f.get('window')].append(f)
for p in placements:
    if p['group'] != 'units' and (p.get('key') or '').startswith('stock'): continue
    if not (p.get('key') or '').startswith('byzantine'): continue
    t = ts(p['start_utc'])
    nxt = [q for q in placements if ts(q['start_utc']) > t]
    tend = ts(nxt[0]['start_utc']) if nxt else t + 5
    inside = [g for g in pages if t - 0.05 <= g['t0'] < tend]
    over = p.get('max_frame_ms', 0)
    flag = 'FAIL' if over > 100 else '    '
    print(f"{flag} #{p['i']:<3} {p['label']:<26} max frame {over:6.1f} ms; page pairs realized {len(inside)}")
    for g in inside:
        print(f"        +{(g['t0'] - t) * 1000:7.1f} ms {g['label'][:58]:<58} upload {g['upload']:5.1f} read+hash {g['readhash']:5.1f} "
              f"(sync reads {g['misses']}, prefetch takes {g['takes']})")
