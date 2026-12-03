import json, re, sys, datetime
run, interval = sys.argv[1], int(sys.argv[2]); pad = float(sys.argv[3]) if len(sys.argv) > 3 else 0.03
def ts(t):
    t = t.rstrip('Z'); h, f = (t.split('.') + ['0'])[:2]
    return datetime.datetime.fromisoformat(h + '.' + (f + '000000')[:6]).replace(tzinfo=datetime.timezone.utc).timestamp()
rows = [json.loads(l) for l in open(run + '/result.jsonl', encoding='utf-8') if l.strip()]
f = [r for r in rows if r.get('topic') == 'frame' and r.get('driver_interval') == interval][0]
end = ts(f['frame_utc']); start = end - max(f['dt_ms'], f['sw_ms']) / 1000
print('interval', interval, 'dt', round(f['dt_ms'], 1), 'window', f.get('window'))
for line in open(run + '/LogOutput.log', encoding='utf-8', errors='replace'):
    if 'BZSTAT' not in line: continue
    m = re.search(r'plugin=(\S+) .*?utc=(\S+) .*?event=(art-phase|frame-phase) stage=(\S+)(.*)', line)
    if not m: continue
    t = ts(m.group(2))
    if start - pad <= t <= end + pad:
        rest = m.group(5)
        g = lambda k: (re.search(k + r'=(\S+)', rest) or [None, '-'])[1]
        a = g('asset'); print(f"{(t - start) * 1000:8.1f} {m.group(1)[9:]:>14} {m.group(4):<20} {g('elapsed_ms'):>9} op={g('operation_id')} par={g('parent_id')} fr={g('frame')} pf={g('paint_frame')} bytes={g('bytes')} res={g('result')} {a[-55:]}")
