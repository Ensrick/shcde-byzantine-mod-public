import re, sys, collections
for run in sys.argv[1:]:
    st = collections.defaultdict(lambda: [0, 0.0, 0.0, 0])
    for line in open(run + '/LogOutput.log', encoding='utf-8', errors='replace'):
        if 'event=art-phase' not in line: continue
        m = re.search(r'plugin=(Byzantine\S+) .*?event=art-phase stage=(\S+) .*?elapsed_ms=(\S+)', line)
        if not m: continue
        k = (m.group(1)[9:], m.group(2)); ms = float(m.group(3)); s = st[k]
        s[0] += 1; s[1] += ms; s[2] = max(s[2], ms); s[3] += ms > 50
    print('==', run[-19:])
    for k in sorted(st, key=lambda k: -st[k][1])[:16]:
        c, tot, mx, slow = st[k]; print(f'  {k[0]:>22} {k[1]:<20} n={c:5d} total={tot:8.1f} ms max={mx:7.1f} >50ms={slow}')
