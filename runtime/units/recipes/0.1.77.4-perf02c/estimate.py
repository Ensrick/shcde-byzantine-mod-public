"""PERF-02b offline estimate from S1 run-20261127-141859: each Byzantine placement frame over 100 ms, re-played under
the new policy. Art-phase rows carry their START time (utc) and duration, so each slow frame is cut into segments:
  pre     frame start -> first ByzantineUnits/ByzantinePreview row (the game's own work this frame),
  colour  a page's colour step: its read/hash (if read here), upload and capture, up to the mask step,
  mask    the mask step: upload, capture, materials, up to the next page or the end of our work,
  post    after the last page step -> frame end (sprite apply, standing heraldry, everything else).
PERF-02b moves read/hash to the prefetch workers and allows one upload per frame, so each colour or mask segment
(minus any read/hash) lands in its own frame next to that frame's own work; the post work comes with the first
draw. Estimated frame for a segment = pre + segment; the worst of them is reported. Stock frames per new page =
frames until its bytes are verified (the measured read+hash, colour and mask in parallel) plus its two upload frames.
"""
import sys, json, os, collections, math
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'attribute.py'), encoding='utf-8').read()
exec(src.split("rows = [json.loads")[0])
rows = [json.loads(l) for l in open(run + '/result.jsonl', encoding='utf-8') if l.strip()]
frames = [r for r in rows if r.get('type') == 'bzstat' and r.get('topic') == 'frame' and (r.get('window') if r.get('window') is not None else -1) >= 0]
ours = ('ByzantineUnits', 'ByzantinePreview')
print(f"{'window':<22} {'today':>6} {'pre':>6} {'colour steps (ms)':<26} {'mask steps (ms)':<24} {'post':>6} {'est. worst':>10}  stock frames per page")
worst_all = 0.0
for f in sorted(frames, key=lambda f: -f['dt_ms']):
    if f['dt_ms'] <= 100: continue
    end = ts(f['frame_utc']); start = end - f['dt_ms'] / 1000.0
    inside = sorted([o for o in ops if start - 0.002 <= o['t'] <= end + 0.002], key=lambda o: o['t'])
    mine = [o for o in inside if o['plugin'] in ours]
    if not mine: continue
    pre = (mine[0]['t'] - start) * 1000
    # page steps keyed by realization parent; colour = rows before the mask's first row
    pages = collections.OrderedDict()
    for o in mine:
        if o['stage'] in ('read', 'hash', 'prefetch-take', 'upload', 'upload_call', 'capture', 'context', 'keep', 'material-create') and o['parent']:
            pages.setdefault(o['parent'], []).append(o)
    marks = []
    for parent, rs in pages.items():
        names = [r['asset'] for r in rs]
        mask_first = next((r['t'] for r in rs if r['stage'] in ('prefetch-take', 'read', 'upload') and ('_m' in r['asset'].split('\\')[-1])), None)
        if mask_first is None: continue
        first = rs[0]['t']; last = max(r['t'] + r['ms'] / 1000 for r in rs)
        readhash_colour = sum(r['ms'] for r in rs if r['stage'] in ('read', 'hash') and r['t'] < mask_first)
        readhash_mask = sum(r['ms'] for r in rs if r['stage'] in ('read', 'hash') and r['t'] >= mask_first)
        colour = (mask_first - first) * 1000 - readhash_colour
        mask = (last - mask_first) * 1000 - readhash_mask
        wait = max([r['ms'] for r in rs if r['stage'] in ('read', 'hash')], default=0.0)
        marks.append((first, last, colour, mask, readhash_colour + readhash_mask, wait))
    if not marks: continue
    post = (end - max(m[1] for m in marks)) * 1000
    if '--warm-heraldry' in sys.argv:
        # Heraldry 0.1.7.2: its standing files are read once in the background at registry load, so each Unity-thread
        # header read costs the measured warmed median (0.06 ms, warm-check) instead of its logged time.
        last = max(m[1] for m in marks)
        for o in inside:
            if o['plugin'] == 'ByzantineTeamHeraldry' and o['stage'] == 'header-read':
                saved = max(0.0, o['ms'] - 0.06)
                if o['t'] >= last: post -= saved
                elif o['t'] < mine[0]['t']: pre -= saved
    gaps = sum(max(0.0, (marks[i + 1][0] - marks[i][1]) * 1000) for i in range(len(marks) - 1))
    segments = [m[2] for m in marks] + [m[3] for m in marks] + [post + gaps]
    est = pre + max(segments)
    worst_all = max(worst_all, est)
    frame_ms = max(16.7, pre)
    stock = [math.ceil(m[5] / frame_ms) + 2 for m in marks]
    label = f"#{f['window']} {f.get('label')}"
    print(f"{label:<22} {f['dt_ms']:6.1f} {pre:6.1f} {', '.join(f'{m[2]:.1f}' for m in marks):<26} {', '.join(f'{m[3]:.1f}' for m in marks):<24} "
          f"{post + gaps:6.1f} {est:10.1f}  {', '.join(map(str, stock))}")
print(f"worst estimated frame {worst_all:.1f} ms (limit 100){' with the Heraldry warm' if '--warm-heraldry' in sys.argv else ''}; today worst {max(f['dt_ms'] for f in frames):.1f} ms")
