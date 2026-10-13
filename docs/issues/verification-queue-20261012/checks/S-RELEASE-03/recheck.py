import json, hashlib, os, sys
root, appr = sys.argv[1], sys.argv[2]
A = json.load(open(appr, encoding='utf-8'))['files']
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest().upper()
art = []
for d, _, fs in os.walk(root):
    for f in fs:
        if f.endswith('.dll') or f == 'info.json':
            continue
        art.append(os.path.join(d, f))
atl = {}
for p in art:
    if os.path.basename(p) == 'manifest.json':
        m = json.load(open(p, encoding='utf-8'))
        atl[os.path.dirname(p)] = {'manifest.json', 'frames.tsv'} | {x['name'] for x in m.get('pages', [])} | {x.get('mask') for x in m.get('pages', [])}
probs = []
ok = []
models = set()
for p in sorted(art):
    key = os.path.relpath(p, root).replace(os.sep, '/')
    mem = atl.get(os.path.dirname(p))
    if mem and os.path.basename(p) != 'manifest.json':
        if os.path.basename(p) not in mem:
            probs.append('unlisted ' + key)
        continue
    e = A.get(key)
    h = sha(p)
    if not e:
        probs.append('NOT REVIEWED ' + key + ' ' + h[:8])
        continue
    if e['sha256'] != h:
        probs.append('CHANGED ' + key + ' ' + h[:8] + ' (was ' + e['sha256'][:8] + ', review models ' + ','.join(e.get('models') or []) + ')')
        continue
    ok.append(key)
    models |= set(e.get('models') or [])
print('art', len(art), 'atlases', len(atl), 'reviewed-ok', len(ok), 'problems', len(probs))
print('\n'.join(probs))
print('models via ok reviews:', sorted(models))
