"""Attribute every millisecond of S1's slow frames to the art-phase operations logged inside them.

    py -3 attribute.py <run folder> [--limit-ms 100]

Frames: the harness's BZSTAT frame counters in result.jsonl (dt_ms, frame_utc = end of the interval).
Operations: the plugins' BZSTAT event=art-phase rows in LogOutput.log (utc = when the row was written, at the end of
the operation; elapsed_ms; operation_id/parent_id per plugin). Self time = elapsed minus the elapsed of its logged
children, so nested operations are counted once.
"""
import collections, datetime, json, re, sys

run = sys.argv[1]
limit = float(sys.argv[sys.argv.index('--limit-ms') + 1]) if '--limit-ms' in sys.argv else 100.0


def ts(text):
    text = text.rstrip('Z')
    if '.' in text:
        head, frac = text.split('.')
        text = head + '.' + (frac + '000000')[:6]
    return datetime.datetime.fromisoformat(text).replace(tzinfo=datetime.timezone.utc).timestamp()


row = re.compile(r'\[\w+\s*:(?P<source>[^\]]+)\] BZSTAT .*?plugin=(?P<plugin>\S+) .*?utc=(?P<utc>\S+) .*?event=art-phase stage=(?P<stage>\S+) '
                 r'asset=(?P<asset>"[^"]*"|\S+) operation_id=(?P<op>\d+) parent_id=(?P<parent>\d+) result=(?P<result>\S+) elapsed_ms=(?P<ms>[\d.]+)'
                 r'.*?bytes=(?P<bytes>\d+) payload_bytes=(?P<payload>\d+)')
ops = []
for line in open(run + '/LogOutput.log', encoding='utf-8', errors='replace'):
    m = row.search(line)
    if not m: continue
    d = m.groupdict()
    asset = d['asset'].strip('"').replace('\\\\', '\\')
    asset = asset.split('\\plugins\\')[-1]
    ops.append(dict(plugin=d['plugin'], t=ts(d['utc']), stage=d['stage'], asset=asset, op=int(d['op']), parent=int(d['parent']),
                    result=d['result'], ms=float(d['ms']), bytes=int(d['bytes']), payload=int(d['payload'])))
# PERF-02c (Units 0.1.77.4 / Preview 0.1.18.5): event=frame-phase rows (driver phases, covered hook time, placement call,
# GC counts). Reported per frame beside the art rows; not added to the art self time (the covered hook time includes
# the realizations logged as art rows).
phase_row = re.compile(r'BZSTAT schema=1 kind=counter plugin=(?P<plugin>\S+) utc=(?P<utc>\S+) event=frame-phase stage=(?P<stage>\S+) '
                       r'frame=(?P<frame>\d+) elapsed_ms=(?P<ms>[\d.E+-]+)(?P<detail>.*)')
phases = []
for line in open(run + '/LogOutput.log', encoding='utf-8', errors='replace'):
    m = phase_row.search(line)
    if m:
        d = m.groupdict()
        phases.append(dict(plugin=d['plugin'], t=ts(d['utc']), stage=d['stage'], frame=int(d['frame']), ms=float(d['ms']), detail=d['detail'].strip()))
children = collections.defaultdict(float)
for o in ops:
    if o['parent']: children[(o['plugin'], o['parent'])] += o['ms']
for o in ops: o['self'] = max(0.0, o['ms'] - children.get((o['plugin'], o['op']), 0.0))

rows = [json.loads(l) for l in open(run + '/result.jsonl', encoding='utf-8') if l.strip()]
frames = [r for r in rows if r.get('type') == 'bzstat' and r.get('topic') == 'frame']
placements = {r['i']: r for r in rows if r.get('type') == 'placement'}
print(f'{len(ops)} art-phase rows; {len(phases)} frame-phase rows; {len(frames)} frame counters; frames over {limit} ms: '
      f'{sum(1 for f in frames if f["dt_ms"] > limit)}')

overall = collections.Counter()
for f in sorted(frames, key=lambda f: -f['dt_ms']):
    if f['dt_ms'] <= limit: continue
    end = ts(f['frame_utc']); start = end - f['dt_ms'] / 1000.0
    inside = [o for o in ops if start - 0.002 <= o['t'] <= end + 0.002]
    by = collections.defaultdict(lambda: [0.0, 0])
    for o in inside:
        k = (o['plugin'].replace('Byzantine', ''), o['stage'])
        by[k][0] += o['self']; by[k][1] += 1
    logged = sum(v[0] for v in by.values())
    print(f"\n== frame {f['frame']} window {f.get('window')} {f.get('label')}: dt {f['dt_ms']:.1f} ms (script {f.get('script_ms', 0):.1f}); "
          f"logged self time {logged:.1f} ms; unlogged {f['dt_ms'] - logged:.1f} ms")
    for k, v in sorted(by.items(), key=lambda kv: -kv[1][0]):
        if v[0] >= 0.5 or v[1] >= 20: print(f"   {k[0]:>8} {k[1]:<22} {v[0]:7.1f} ms  x{v[1]}")
        overall[k] += v[0]
    for ph in phases:
        if start - 0.002 <= ph['t'] <= end + 0.002 or (ph['stage'] in ('gc', 'hook-covered') and 0 <= ph['t'] - end < 0.25):
            print(f"   frame-phase {ph['plugin'].replace('Byzantine', ''):>8} {ph['stage']:<16} {ph['ms']:7.1f} ms  {ph['detail']}")
    pages = sorted({o['asset'] for o in inside if o['stage'] in ('upload', 'capture', 'texture-load', 'prefetch-take')})
    if pages: print('   pages: ' + ', '.join(p.split('\\')[-1] if '\\' in p else p for p in pages)[:400])

print('\n== all frames over the limit, self time by plugin/stage')
for k, v in overall.most_common(15): print(f"   {k[0]:>8} {k[1]:<22} {v:7.1f} ms")
