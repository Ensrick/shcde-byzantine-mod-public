"""Offline dry run of the accepted PERF-02 GC acceptance (lead, 2026-11-27) on one S1 run folder.

Reference for the in-process S1 check (stress-harness); reads result.jsonl and BepInEx LogOutput.log of the run.
Lead amendment (2026-11-27): the 150 ms backstop (3) covers every frame of the placement phase, in or out of a window,
that holds any of our rows (driver/placement phases, hook-covered, art, alloc-frame); frames over 150 ms outside the
Byzantine windows with none of our rows are reported, not counted.
Lead amendment (2026-11-27, after the collector-mode row showed mode=Enabled incremental=true slice_ns=3000000): (2b)
counts only collections in frames over 50 ms (the blocking ones the player feels), each in the window of its frame
record. Units 0.1.77.7 adds the tab-click and tab-native stages to our work rows.
Lead amendment (2026-12-03): (3) counts a frame over 150 ms against us only when our rows are what push it over (frame
minus our rows' time under 150 ms) or are at least half of it; otherwise it is reported, not counted. A Byzantine window
frame that (3) does not count is still judged by (1) and (2). Our rows' time: the top-level Units/Preview phases
(driver-*, tab-click, place-call), plus hook-covered (its outside_ms from Units 0.1.77.9 / Preview 0.1.18.10, else all
of it), plus top-level (parent 0) art rows of CataphractTest and IconBearerController, which have no phase rows.
Usage: py -3 gc_acceptance_dryrun.py <run folder>
"""
import datetime, json, re, statistics, sys

LIMIT, BACKSTOP, WORK_MS = 100.0, 150.0, 2.0
TIMED = {'driver-panel', 'driver-refresh', 'driver-late', 'driver-menu', 'hook-covered', 'place-call', 'place-native',
         'tab-click', 'tab-native'}


def ts(t):
    t = t.rstrip('Z'); h, f = (t.split('.') + ['0'])[:2]
    return datetime.datetime.fromisoformat(h + '.' + (f + '000000')[:6]).replace(tzinfo=datetime.timezone.utc).timestamp()


def main(run):
    rows = [json.loads(l) for l in open(run + '/result.jsonl', encoding='utf-8') if l.strip()]
    frames = [r for r in rows if r.get('type') == 'bzstat' and r.get('topic') == 'frame']   # every frame over 50 ms
    wins = {r['i']: r for r in rows if r.get('type') == 'bzstat' and r.get('topic') == 'placement'}
    phase = re.compile(r'BZSTAT schema=1 kind=counter plugin=(\S+) utc=(\S+) event=frame-phase stage=(\S+) frame=(\d+) elapsed_ms=(\S+)(.*)')
    art = re.compile(r'plugin=(Byzantine\S+) .*?utc=(\S+) .*?event=art-phase stage=(\S+)(?: .*?elapsed_ms=(\S+))?')
    gc, work, alloc, arts, proof, mode = [], {}, {}, [], 0, None
    TOP = {'driver-panel', 'driver-refresh', 'driver-late', 'driver-menu', 'tab-click', 'place-call'}
    own_ms, own_art = {}, []   # (3) amendment: our rows' time per harness interval; top-level art rows without phases
    top_art = re.compile(r'plugin=(ByzantineCataphractTest|ByzantineIconBearerController) .*?utc=(\S+) .*?event=art-phase '
                         r'stage=\S+ .*?parent_id=0 .*?elapsed_ms=(\S+)')
    for line in open(run + '/LogOutput.log', encoding='utf-8', errors='replace'):
        m = phase.search(line)
        if not m:
            a = art.search(line) if 'event=art-phase' in line else None
            if a: arts.append((ts(a.group(2)), a.group(1)[9:] + ':' + a.group(3)))   # Unity-thread operations only
            t = top_art.search(line) if 'parent_id=0' in line else None
            if t: own_art.append((ts(t.group(2)), float(t.group(3))))
            continue
        plugin, utc, stage, frame, ms, rest = m.groups(); frame, ms = int(frame), float(ms)
        if plugin == 'ByzantineUnits': proof += 1
        if stage == 'gc' and plugin == 'ByzantineUnits':                     # exact stage match, never a prefix
            g = dict(re.findall(r'(gen\d)=\+(\d+)', rest))
            gc.append(dict(frame=frame, t=ts(utc), n=int(g.get('gen2', 0)), heap=re.search(r'heap_bytes=(\d+)', rest).group(1)))
        elif stage == 'alloc-frame':                                           # growth during frame F-1, like gc
            alloc.setdefault(frame - 1, []).append(f'{plugin[9:]}:alloc-frame {int(re.search(r"alloc_bytes=(\d+)", rest).group(1)) >> 20} MiB')
        elif stage == 'collector-mode' and plugin == 'ByzantineUnits':
            mode = rest.strip()
        elif stage in TIMED and ms >= WORK_MS:
            own = int(re.search(r'paint_frame=(\d+)', rest).group(1)) if stage == 'hook-covered' else frame
            work.setdefault(own, []).append(f'{plugin[9:]}:{stage} {ms:.1f}')
            if stage in TOP and plugin in ('ByzantineUnits', 'ByzantinePreview'):
                own_ms[own] = own_ms.get(own, 0.0) + ms
            elif stage == 'hook-covered':
                outside = re.search(r'outside_ms=(\S+)', rest)
                own_ms[own] = own_ms.get(own, 0.0) + (float(outside.group(1)) if outside else ms)
    print('GC evidence:', f'collector-mode {mode}' if mode else
          (f'no collector-mode row (Units older than 0.1.77.6); {proof} ByzantineUnits frame-phase rows' if proof else
           'ABSENT: ByzantineUnits frame-phase rows missing, GC acceptance cannot be evaluated (INCOMPLETE, never PASS)'))
    if not proof: return
    # A gc row at Unity frame F reports collections during frame F-1 = the harness interval whose driver_interval is F-1.
    rec = {f['driver_interval']: f for f in frames}
    def window_of(t):
        for i, w in wins.items():
            s = ts(w['start_utc'])
            if s <= t <= s + float(w['window_s']): return i
        return -1
    first = min(ts(w['start_utc']) for w in wins.values()); last = max(ts(w['start_utc']) + float(w['window_s']) for w in wins.values())
    phase_gc = [g for g in gc if first <= g['t'] <= last]
    for g in phase_gc:
        g['rec'] = rec.get(g['frame'] - 1); g['win'] = window_of(g['t'])
    long_gc = [g for g in phase_gc if g['rec']]
    only = [max(g['rec']['dt_ms'], g['rec']['sw_ms']) for g in long_gc if not work.get(g['frame'] - 1)]
    cost = statistics.median(only) if only else None
    print(f'collections in the placement phase: {sum(g["n"] for g in phase_gc)} ({len(phase_gc)} gc rows); '
          f'{len(long_gc)} of the rows fall in a frame over 50 ms')
    for g in long_gc:
        r = g['rec']; w = work.get(g['frame'] - 1, [])
        print(f"   frame {r['driver_interval']:>6} window {g['win']:>3} {wins.get(g['win'], {}).get('group', '-'):<8} "
              f"{max(r['dt_ms'], r['sw_ms']):6.1f} ms  heap {int(g['heap']) >> 20} MiB  our rows: {', '.join(w) or 'none (GC-only)'}")
    print('run GC cost (median GC-only frame over 50 ms in the placement phase):',
          'not measurable in this run' if cost is None else f'{cost:.1f} ms from {len(only)} frame(s)')
    byz = [i for i, w in wins.items() if w['group'] != 'stock' and w.get('error', '-') == '-']
    stock = [i for i, w in wins.items() if w['group'] == 'stock' and w.get('error', '-') == '-']
    def rate(ids):  # blocking collections only: the GC row's frame is a harness long frame, window = that record's
        hit = [g for g in long_gc if g['rec'].get('window', -1) in ids]
        n = sum(g['n'] for g in hit); s = sum(float(wins[i]['window_s']) for i in ids)
        held = len({g['rec']['window'] for g in hit}); return n, s, held
    bn, bs, bh = rate(byz); sn, ss, sh = rate(stock)
    br, sr = bn / bs, max(sn, 1) / ss                                             # stock count floored at one collection
    ok2b = br <= 2 * sr
    print(f'(2b) Byzantine windows {bn} blocking collections in {bs:.1f} s = {br:.3f}/s ({bh}/{len(byz)} windows); stock {sn} in {ss:.1f} s '
          f'= {sn / ss:.3f}/s, floored {sr:.3f}/s ({sh}/{len(stock)} windows): ratio {br / sr:.2f}, limit 2 -> {"PASS" if ok2b else "FAIL"}')
    verdicts = []

    def our_time(f):
        end = ts(f['frame_utc']); start = end - max(f['dt_ms'], f['sw_ms']) / 1000
        return own_ms.get(f['driver_interval'], 0.0) + sum(ms for t, ms in own_art if start <= t <= end)

    def counted3(f, ms):
        mine = our_time(f)
        return ms - mine < BACKSTOP or mine >= ms / 2, mine

    for i in byz:
        for f in (f for f in frames if f.get('window') == i):
            ms = max(f['dt_ms'], f['sw_ms']); g = next((g for g in long_gc if g['rec'] is f), None)
            if ms <= LIMIT: continue
            hit3, mine = counted3(f, ms) if ms > BACKSTOP else (False, 0.0)
            if ms > BACKSTOP and hit3: v = f'FAIL (3) over 150 ms, our rows {mine:.1f} ms'
            elif g is None: v = 'FAIL (1) no collection in this frame' + (f' ((3) not counted: our rows {mine:.1f} ms)' if ms > BACKSTOP else '')
            elif cost is None: v = 'INCOMPLETE (2a) run GC cost not measurable'
            elif ms - cost > LIMIT: v = f'FAIL (2a) {ms - cost:.1f} ms after the GC cost'
            elif not ok2b: v = f'FAIL (2b) {ms - cost:.1f} ms after the GC cost, but window GC rate {br / sr:.2f}x stock'
            else: v = f'PASS (2) {ms - cost:.1f} ms after the GC cost'
            verdicts.append(v); print(f"   #{i} {wins[i]['label']} frame {ms:.1f} ms: {v}")
    # (3) outside the Byzantine windows: stock windows and between windows, within the placement phase
    def ours(f):
        end = ts(f['frame_utc']); start = end - max(f['dt_ms'], f['sw_ms']) / 1000
        return (work.get(f['driver_interval'], []) + alloc.get(f['driver_interval'], [])
                + sorted({n for t, n in arts if start <= t <= end}))
    for f in frames:
        ms = max(f['dt_ms'], f['sw_ms']); end = ts(f['frame_utc'])
        if ms <= BACKSTOP or f.get('window', -1) in byz or not (first <= end <= last): continue
        o = ours(f); where = f"window {f['window']} ({wins[f['window']]['label']}, stock)" if f.get('window', -1) in wins else 'between windows'
        hit3, mine = counted3(f, ms)
        if o and hit3: v = f'FAIL (3) over 150 ms, our rows {mine:.1f} ms'; verdicts.append(v)
        elif o: v = f'reported, not counted (our rows {mine:.1f} ms; {ms - mine:.1f} ms without them)'
        else: v = 'reported, not counted (none of our rows)'
        print(f"   frame {f['driver_interval']} {where} {ms:.1f} ms: {v}; our rows: {', '.join(o[:6]) or 'none'}")
    print('PERF-02 frames:', 'FAIL' if any(v.startswith('FAIL') for v in verdicts) else
          'INCOMPLETE' if any(v.startswith('INCOMPLETE') for v in verdicts) else 'PASS (no over-limit frame left)', end='')
    print('' if verdicts else ' (calls and stock baseline still as the current check)')


if __name__ == '__main__':
    main(sys.argv[1])
