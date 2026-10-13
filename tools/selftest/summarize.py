"""Turn one self-test run folder (tools/selftest/run_headless.ps1) into a short markdown summary.

    py -3 -I tools/selftest/summarize.py <run folder> [--out <file>] [--max-lines N]

Reads overall.txt, result.txt, result.jsonl (schema byz-selftest/1), bzstat.log and, when present, the run's
LogOutput.log (BZSTAT lines of other plugins, CONVENTIONS.md section 9). Writes <run folder>/summary.md (or
--out) and prints it. Sections: verdict (PASS / FAIL / INCOMPLETE: a required check SKIP never reads as PASS) and
runner checks; harness and DLL SHA-256; FAIL/SKIP checks and the required checks that were not measured; the
PERF-02 line (limit, worst Byzantine and stock windows, kinds whose art path ran); the stall table (one row per
placement: arm route, call ms, lock wait ms, frames over 50 ms and over the limit, simulation gaps, UNCAPPED art
counters of the owning assembly - pages and sprites realized - units drawn, and the capped page-realized notices);
the batch-mode scope; readback mismatches (BZSTAT sight lines marked WARN); the roster profile lines; Unity
exceptions with a Byzantine frame (unity-exceptions.txt); BZSTAT counts by kind/topic and plugin.
Standard library only; reads the run folder, writes only the summary file.
"""
import argparse
import json
import re
import sys
from collections import Counter, OrderedDict
from pathlib import Path

TOKEN = re.compile(r'(?:(?P<k>[A-Za-z_][\w.-]*)=(?P<v>"(?:[^"\\]|\\.)*"|\S+))|(?P<bare>\S+)')


def parse_bzstat(line):
    """BZSTAT schema=1 kind=... k=v ... -> OrderedDict (bare tokens such as WARN become key -> True)."""
    at = line.find('BZSTAT ')
    if at < 0:
        return None
    out = OrderedDict()
    for m in TOKEN.finditer(line[at + len('BZSTAT '):]):
        if m.group('k'):
            v = m.group('v')
            if len(v) >= 2 and v[0] == '"' and v[-1] == '"':
                v = re.sub(r'\\(.)', lambda x: {'n': '\n', 'r': '\r', 't': '\t'}.get(x.group(1), x.group(1)), v[1:-1])
            out[m.group('k')] = v
        else:
            out[m.group('bare')] = True
    return out


def read_lines(path):
    try:
        return path.read_text(encoding='utf-8', errors='replace').splitlines()
    except FileNotFoundError:
        return []


def read_jsonl(path):
    rows = []
    for line in read_lines(path):
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except ValueError:
            rows.append({'type': 'unparsable', 'text': line[:200]})
    return rows


def num(v, default=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def fmt_ms(v):
    v = num(v, None) if v is not None else None
    return '-' if v is None else ('%.0f' % v if v >= 100 else '%.1f' % v)


def md_cell(text):
    return str(text).replace('|', '\\|').replace('\n', ' ')


def summarize(run, max_lines=40):
    run = Path(run)
    overall = read_lines(run / 'overall.txt')
    result = read_lines(run / 'result.txt')
    rows = read_jsonl(run / 'result.jsonl')
    bz = [p for p in (parse_bzstat(l) for l in read_lines(run / 'bzstat.log')) if p]
    out = []
    w = out.append

    verdict = overall[0] if overall else ('DRIVER ' + result[0] if result else 'no overall.txt and no result.txt')
    w('# Self-test run %s' % run.name)
    w('')
    w('**%s**' % verdict)
    run_row = next((r for r in rows if r.get('type') == 'run'), {})
    if run_row:
        w('')
        w('Scenario %s, run id `%s`, harness %s sha256 `%s`' % (run_row.get('scenario'), run_row.get('run'), run_row.get('harness_version'), run_row.get('harness_sha256')))
    end = next((r for r in rows if r.get('type') == 'end'), None)
    if end:
        w('Driver: %s (%s PASS, %s FAIL, %s SKIP)' % (end.get('status'), end.get('pass'), end.get('fail'), end.get('skip')))
    elif result:
        w('Driver: no end record (the run did not finish); result.txt first line: %s' % result[0])

    runner = [l for l in overall if l.startswith(('PASS [runner]', 'FAIL [runner]', 'NOTE [runner]'))]
    if runner:
        w('')
        w('## Runner')
        w('')
        for l in runner:
            w('- ' + (l if len(l) < 600 else l[:600] + ' ...'))

    dlls = [l for l in result if l.startswith(('harness ', 'dll '))]
    if dlls:
        w('')
        w('## Harness and Byzantine DLLs (SHA-256 from disk at the census)')
        w('')
        for l in dlls:
            w('- `%s`' % l)

    bad = [l for l in result if l.startswith(('FAIL ', 'SKIP '))]
    passes = sum(1 for l in result if l.startswith('PASS '))
    optional = sum(1 for l in bad if l.startswith('SKIP (optional) '))
    w('')
    w('## Checks: %d PASS, %d FAIL, %d SKIP (%d required, %d optional)' % (
        passes, sum(1 for l in bad if l.startswith('FAIL')), sum(1 for l in bad if l.startswith('SKIP')),
        sum(1 for l in bad if l.startswith('SKIP')) - optional, optional))
    incomplete = [l for l in result if l.startswith('INCOMPLETE ')]
    if incomplete:
        w('')
        w('**Not measured (verdict INCOMPLETE, never PASS):** ' + incomplete[0][len('INCOMPLETE '):])
    if bad:
        w('')
        for l in bad[:max_lines]:
            w('- ' + (l if len(l) < 700 else l[:700] + ' ...'))
        if len(bad) > max_lines:
            w('- ... %d more in result.txt' % (len(bad) - max_lines))

    perf = [b for b in bz if b.get('kind') == 'summary' and b.get('topic') == 'perf02']
    if perf:
        b = perf[-1]
        w('')
        w('## PERF-02 (batch-mode subset)')
        w('')
        w('Limit %s ms; worst Byzantine window %s ms, worst stock %s ms; Byzantine windows over the limit %s, stock %s; '
          'kinds whose art path ran (pages/sprites realized or a unit drawn): %s of %s (not: %s); Byzantine units drawn %s' % (
              b.get('stall_limit_ms'), fmt_ms(b.get('byz_worst_ms')), fmt_ms(b.get('stock_worst_ms')), b.get('byz_windows_over_limit'),
              b.get('stock_windows_over_limit'), b.get('kinds_art_exercised'), b.get('kinds'), b.get('not_exercised'), b.get('rendered_byz_units')))

    placements = [r for r in rows if r.get('type') == 'placement']
    if placements:
        limit = next((p.get('stall_limit_ms') for p in placements if p.get('stall_limit_ms') is not None), None)
        w('')
        w('## Stall table (one row per placement; frames and gaps inside its settle window; limit %s ms)' % (fmt_ms(limit) if limit is not None else '?'))
        w('')
        w('| # | unit | player | route | call ms | lock wait ms | arm ms | frames >50 | frames >limit | max frame ms | sim gaps | max gap ms | art pages | art sprites | drawn | notices | placed log | error |')
        w('|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')

        def route(p):
            if p.get('key') is None:
                return 'native'
            if p.get('refused'):
                return 'REFUSED'
            if p.get('button_route'):
                return 'button'
            if p.get('fallback'):
                return 'fallback'
            return '-'

        def counter(v):
            return '?' if v is None or (isinstance(v, (int, float)) and v < 0) else v

        for p in placements:
            w('| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |' % (
                p.get('i'), md_cell(p.get('label')), p.get('player'), route(p), fmt_ms(p.get('call_ms')), fmt_ms(p.get('lock_wait_ms')), fmt_ms(p.get('arm_ms')),
                p.get('frames_over50'), p.get('frames_over_limit', p.get('frames_over100')), fmt_ms(p.get('max_frame_ms')), p.get('sim_gaps'), fmt_ms(p.get('max_sim_gap_ms')),
                counter(p.get('art_pages_delta')), counter(p.get('art_sprites_delta')), p.get('rendered_units', '-'), p.get('art_notices', p.get('art_pages')),
                'yes' if p.get('placed_log') else ('-' if p.get('key') is None else 'NO'), md_cell(p.get('error') or '')))
        w('')
        w('art pages / art sprites: uncapped DeferredArt.GetStatistics deltas of the owning assembly (? = not readable); '
          'notices: "startup-art|stage=page-realized" lines, which stop after 16 per assembly and session.')
        by_label = OrderedDict()
        for p in placements:
            by_label.setdefault(p.get('label'), []).append(p)
        w('')
        w('Per unit kind: worst call ms / worst frame ms / frames over 100 ms in total')
        w('')
        for label, ps in by_label.items():
            w('- %s: %s / %s / %d' % (label, fmt_ms(max(num(p.get('call_ms')) for p in ps)), fmt_ms(max(num(p.get('max_frame_ms')) for p in ps)),
                                       sum(int(num(p.get('frames_over100'))) for p in ps)))
        routes = Counter(p.get('route') for p in placements)
        w('')
        w('Arm routes: ' + '; '.join('%s (%d)' % (r, n) for r, n in routes.items()))

    sights = [b for b in bz if b.get('kind') == 'sight']
    warned = [b for b in sights if b.get('WARN')]
    if sights:
        phases = Counter(b.get('phase') for b in sights)
        w('')
        w('## Readback (%s)' % ', '.join('%s: %d units' % kv for kv in phases.items()))
        w('')
        if not warned:
            w('No mismatch: every unit has its planned carrier, owner, exact key and expected max HP.')
        else:
            w('| phase | unit | label | mismatch | key / expected | max HP / expected | HP basis | carrier | owner / planned |')
            w('|---|---|---|---|---|---|---|---|---|')
            for b in warned[:max_lines]:
                w('| %s | %s | %s | %s | %s / %s | %s / %s | %s | %s | %s / %s |' % (
                    b.get('phase'), b.get('unit'), md_cell(b.get('label')), b.get('mismatch'), b.get('key'), b.get('expect_key'),
                    b.get('max_hp'), b.get('exp_max_hp'), md_cell(b.get('hp_basis', '-')), b.get('carrier'), b.get('owner'), b.get('planned_player')))
            if len(warned) > max_lines:
                w('')
                w('... %d more WARN mismatch lines in bzstat.log' % (len(warned) - max_lines))
        after = [b for b in sights if b.get('phase') == 'after-ticks'] or sights
        groups = OrderedDict()
        for b in after:
            groups.setdefault((b.get('label'), b.get('key')), []).append(b)
        w('')
        w('| unit kind | key | n | max HP | delay +0x348 | +0x346 | bonus +0x2BA | walk +0x408 | +0x2B8 | AI state | default delay |')
        w('|---|---|---|---|---|---|---|---|---|---|---|')
        for (label, key), bs in groups.items():
            def vals(k):
                return '/'.join(sorted({str(b.get(k)) for b in bs}))
            w('| %s | %s | %d | %s | %s | %s | %s | %s | %s | %s | %s |' % (md_cell(label), key, len(bs), vals('max_hp'), vals('delay348'), vals('delay346'),
                                                                       vals('bonus2BA'), vals('walk408'), vals('f2B8'), vals('ai2BC'), vals('default_delay')))

    scope = [b for b in bz if b.get('kind') == 'summary' and b.get('topic') == 'batch-scope']
    if scope:
        w('')
        w('## Batch-mode scope (not exercised by this run)')
        w('')
        for b in scope:
            w('- %s: %s (dll %s, list derived from %s...)' % (b.get('subject'), b.get('not_exercised'), str(b.get('dll_sha256'))[:8], b.get('derived_from')))

    unity = read_lines(run / 'unity-exceptions.txt')
    if unity:
        blocks = [l for l in unity if l.startswith('--- unity.log line ')]
        w('')
        w('## Unity exceptions with a Byzantine frame: %d (unity-exceptions.txt)' % len(blocks))
        w('')
        for i, l in enumerate(unity):
            if l.startswith('--- unity.log line ') and len([x for x in unity[:i] if x.startswith('--- ')]) < 5:
                w('- %s: `%s`' % (l[4:], md_cell(unity[i + 1] if i + 1 < len(unity) else '')))

    profiles = [b for b in bz if b.get('kind') == 'profile']
    if profiles:
        w('')
        w('## Installed roster profile and reference defaults')
        w('')
        for b in profiles:
            keys = ('key', 'role', 'carrier', 'native_hp', 'hp', 'live_default_hp', 'approved_max_hp', 'writer_ratio_max_hp', 'exp_max_hp',
                    'native_speed', 'speed', 'live_default_speed', 'exp_moving_delay', 'cfg_enabled', 'cfg_health', 'mismatch')
            w('- ' + ' '.join('%s=%s' % (k, b[k]) for k in keys if k in b))

    counts = Counter((b.get('kind'), b.get('topic', '-')) for b in bz)
    if counts:
        w('')
        w('## BZSTAT lines in bzstat.log: %d' % len(bz))
        w('')
        w(', '.join('%s/%s %d' % (k, t, n) for (k, t), n in sorted(counts.items())))
    faults = [b for b in bz if b.get('kind') == 'fault']
    for b in faults[:10]:
        w('- fault: ' + ' '.join('%s=%s' % (k, v) for k, v in b.items() if k not in ('schema', 'plugin', 'ver', 'sha256')))

    other = [p for p in (parse_bzstat(l) for l in read_lines(run / 'LogOutput.log')) if p and p.get('plugin') != 'byzantine.selftest']
    if (run / 'LogOutput.log').exists():
        w('')
        if other:
            by_plugin = Counter((p.get('plugin'), p.get('kind')) for p in other)
            w('## BZSTAT lines of other plugins in the run\'s LogOutput.log: %d' % len(other))
            w('')
            w(', '.join('%s %s %d' % (pl, k, n) for (pl, k), n in sorted(by_plugin.items(), key=lambda x: (str(x[0][0]), str(x[0][1])))))
            for p in [p for p in other if p.get('WARN')][:max_lines]:
                w('- WARN ' + ' '.join('%s=%s' % (k, v) for k, v in p.items() if k not in ('schema', 'sha256')))
        else:
            w('## Other plugins emitted no BZSTAT line in the run\'s LogOutput.log')
    return '\n'.join(out) + '\n'


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('run', help='run folder (_work/selftest/run-<stamp>)')
    ap.add_argument('--out', help='summary file (default: <run>/summary.md)')
    ap.add_argument('--max-lines', type=int, default=40)
    o = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(errors='replace')
    except (AttributeError, ValueError):
        pass
    run = Path(o.run)
    if not run.is_dir():
        print('not a folder: %s' % run, file=sys.stderr)
        return 1
    text = summarize(run, o.max_lines)
    out = Path(o.out) if o.out else run / 'summary.md'
    with open(out, 'w', encoding='utf-8', newline='') as f:
        f.write(text)
    sys.stdout.write(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
