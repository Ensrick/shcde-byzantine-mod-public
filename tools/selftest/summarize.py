"""Turn one self-test run folder (tools/selftest/run_headless.ps1) into a short markdown summary.

    py -3 -I tools/selftest/summarize.py <run folder> [--out <file>] [--max-lines N]

Reads overall.txt, result.txt, result.jsonl (schema byz-selftest/1), bzstat.log and, when present, the run's
LogOutput.log (BZSTAT lines of other plugins, CONVENTIONS.md section 9). Writes <run folder>/summary.md (or
--out) and prints it. Sections: verdict (PASS / FAIL / INCOMPLETE: a required check SKIP never reads as PASS), an
environment abort when a memory kill floor ended the run (available RAM or commit headroom: the author's own programs
needed the memory, not a harness or mod failure) and runner checks; harness and DLL SHA-256; FAIL/SKIP checks and the required checks that were not measured; the
PERF-02 line (limit, worst Byzantine and stock windows, kinds whose art path ran); the stall table (one row per
placement: arm route, call ms, lock wait ms, frames over 50 ms and over the limit, simulation gaps, UNCAPPED art
counters of the owning assembly - pages and sprites realized - units drawn, and the capped page-realized notices);
the batch-mode scope; readback mismatches (BZSTAT sight lines marked WARN); the roster profile lines; S2 travel
speed (a warning when no Byzantine unit was measured; the probe, the test area, legs run and expected keys not
measured; one row per measured unit with its unit id: axis pace in tiles per OnTick event and ticks per tile, tiles/s at
the nominal 40 ticks/s, diagonal pace apart, ratios to Crossbowman, Spearman and the stock carrier, the dominant speed
fields after the writers, speed bonus and AI state while moving, speed-field changes and flips, the target and the
verdicts; the legs not paced, the contradictions of tagged units and the other S2 FAIL lines apart, and the MEASURE
lines); Unity exceptions with a Byzantine frame (unity-exceptions.txt); BZSTAT counts by kind/topic and plugin.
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


MEMORY_FLOOR = re.compile(r'(?:environment abort: memory floor \(|The run ended normally: killed: )(?P<what>(?:available RAM|commit headroom) [^);]*)')


def memory_floor_abort(overall):
    """(what, old_format) when a memory kill floor ended the run, else None. The runner writes
    'NOTE [runner] environment abort: memory floor (<what>): ...' since 2026-10-13; older runners wrote
    'FAIL [runner] The run ended normally: killed: available RAM <x> GB under <y> GB; ...' and counted it as a FAIL."""
    for l in overall:
        if l.startswith(('NOTE [runner] environment abort: memory floor (', 'FAIL [runner] The run ended normally: killed: ')):
            m = MEMORY_FLOOR.search(l)
            if m:
                return m.group('what').strip(), l.startswith('FAIL ')
    return None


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
    run_row = next((r for r in rows if r.get('type') == 'run'), {})
    s2_no_tagged = run_row.get('scenario') == 'S2' and not any(r.get('type') == 's2_unit' and r.get('key') for r in rows)
    w('**%s**%s' % (verdict, ' (S2 measured no Byzantine unit)' if s2_no_tagged and 'PASS' in verdict else ''))
    abort = memory_floor_abort(overall)
    if abort:
        w('')
        w('**Environment abort: memory floor (%s).** The game was killed to keep memory free for the author\'s programs: '
          'not a harness or mod failure. %s Run it again when more memory is free.' % (abort[0], (
              'This run\'s runner predates 2026-10-13 and counted the abort as a FAIL; the current runner reads it INCOMPLETE '
              'unless another check failed.') if abort[1] else 'The run is at most INCOMPLETE (a FAIL measured before the abort still counts).'))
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

    # Lines of tools/selftest/known_issues.json (runtime/selftest/src/KnownIssues.cs): reported, not counted.
    known = [l[len('NOTE '):] for l in result if l.startswith('NOTE KNOWN ')]
    absent = [l[len('NOTE '):] for l in result if l.startswith('NOTE Known issue ') and ' did not occur in this run ' in l]
    if known or absent:
        w('')
        w('## Known issues (tools/selftest/known_issues.json): %d line(s) not counted' % len(known))
        w('')
        for l in known[:max_lines]:
            w('- ' + (l if len(l) < 700 else l[:700] + ' ...'))
        for l in absent:
            w('- ' + l)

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

    sights = [b for b in bz if b.get('kind') == 'sight' and b.get('src') != 'editor-selftest-s2']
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

    s2_lines(out, run, rows, bz, result, max_lines)
    s5_lines(out, run)

    unity = read_lines(run / 'unity-exceptions.txt')
    if unity:
        blocks = [l for l in unity if l.startswith('--- unity.log line ')]
        w('')
        w('## Unity exceptions with a Byzantine frame: %d (unity-exceptions.txt)' % len(blocks))
        w('')
        for i, l in enumerate(unity):
            if l.startswith('--- unity.log line ') and len([x for x in unity[:i] if x.startswith('--- ')]) < 5:
                w('- %s: `%s`' % (l[4:], md_cell(unity[i + 1] if i + 1 < len(unity) else '')))

    profiles = [b for b in bz if b.get('kind') == 'profile' and not str(b.get('topic', '')).startswith('s2-')]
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


def fmt3(v):
    v = num(v, None) if v is not None else None
    return '-' if v is None else '%.3f' % v


def read_s5_result(path):
    '''<run>/s5-result.json (schema byz-s5-stress/1) as a dict, or (None, problem). Mirrors S5ResultReader.Parse in
    runtime/selftest/src/S5StressContract.cs: a missing or foreign file is a problem, never an exception.'''
    path = Path(path)
    if not path.exists():
        return None, 'no s5-result.json'
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as e:
        return None, 'not JSON: %s' % e
    if not isinstance(data, dict) or data.get('schema') != 'byz-s5-stress/1':
        return None, 'schema %r is not byz-s5-stress/1' % (data.get('schema') if isinstance(data, dict) else None)
    if not isinstance(data.get('steps'), list):
        return None, 'steps missing'
    return data, None


def s5_lines(out, run):
    '''The S5 stress section (nothing when the run folder has no s5-result.json).'''
    data, problem = read_s5_result(Path(run) / 's5-result.json')
    if data is None and problem == 'no s5-result.json':
        return
    w = out.append
    w('')
    w('## S5 skirmish AI/unit stress')
    w('')
    if data is None:
        w('- s5-result.json unreadable: %s' % problem)
        return
    m = data.get('map') or {}
    lim = data.get('limits') or {}
    peak = data.get('run_peak') or {}
    w('- status **%s**%s; %s computer opponents; map `%s` (max players %s, world %s); plan sha256 `%s`, seed %s' % (
        data.get('status'), ' (%s)' % data['stop_reason'] if data.get('stop_reason') else '', data.get('opponents'), m.get('file'),
        m.get('max_players'), m.get('world_size'), data.get('plan_sha256'), data.get('seed')))
    if lim:
        w('- native limits: engine unit limit (PlayState.chimps_limit) %s, SE unit record span %s, usable ceiling %s; tribes %s/%s; structures %s/%s' % (
            lim.get('chimps_limit'), lim.get('se_unit_record_span'), lim.get('usable_unit_ceiling'), lim.get('tribes_count_at_baseline'),
            lim.get('tribes_limit'), lim.get('structs_count_at_baseline'), lim.get('structs_limit')))
    w('- run peaks: job commit %s GiB (job cap %s GiB), working set %s GiB' % (peak.get('job_commit_gib'), peak.get('job_limit_gib'), peak.get('working_set_gib')))
    w('')
    w('| target | capped | status | military alive after init | spawned / refused | step units alive / deleted after kill / without kill / missing | moved fraction | kills melee / projectile | battle kills/s (peak slice) | OnTick p50 / p99 / max ms | peak job GiB | stop or cap reason |')
    w('|---:|---:|---|---:|---|---|---:|---|---|---|---:|---|')
    for s in data['steps']:
        sp = s.get('spawn') or {}
        # 0.1.17+ judges after the spawned units initialized; older results only have the census right after spawning.
        ca = s.get('census_after_init') or s.get('census_after_spawn') or {}
        ha = s.get('harness_account_step_end') or {}
        harness = '-' if not ha else '%s / %s / %s / %s' % (
            ha.get('alive', '-'), (ha.get('deleted_after_melee_kill') or 0) + (ha.get('deleted_after_projectile_kill') or 0),
            ha.get('deleted_without_kill_event', '-'), ha.get('missing', '-'))
        mv = s.get('movement') or {}
        bt = s.get('battle') or {}
        ti = s.get('tick_interval') or {}
        me = s.get('memory') or {}
        reason = s.get('stop_reason') or s.get('reason') or s.get('cap_reason') or ''
        kps = '-' if bt.get('battle_window_kills_per_second') is None else '%s (%s)' % (
            bt.get('battle_window_kills_per_second'), bt.get('battle_window_peak_slice_kills_per_second', '-'))
        w('| %s | %s | %s | %s | %s / %s | %s | %s | %s / %s | %s | %s / %s / %s | %s | %s |' % (
            s.get('target'), s.get('capped_target', '-'), s.get('status'), ca.get('military_alive', '-'), sp.get('confirmed', '-'), sp.get('failed', '-'),
            harness, mv.get('moved_fraction', '-'), bt.get('kills_melee', '-'), bt.get('kills_projectile', '-'), kps, ti.get('p50_ms', '-'), ti.get('p99_ms', '-'),
            ti.get('max_ms', '-'), me.get('peak_job_commit_gib', '-'), md_cell(str(reason))))
    cycles = data.get('save_load') or []
    if cycles:
        w('')
        for c in cycles:
            cons = c.get('conservation') or {}
            save = c.get('save') or {}
            load = c.get('load') or {}
            gap = '' if c.get('ontick_gap_ms') is None else '; OnTick gap across the pause %s ms' % c['ontick_gap_ms']
            duplicates_before = cons.get('duplicate_global_records_before', 0)
            duplicates_after = cons.get('duplicate_global_records_after', 0)
            if duplicates_before or duplicates_after:
                identities = 'duplicate global records beyond the first per ID (before save %s, after load %s); comparison unavailable' % (
                    duplicates_before, duplicates_after)
            else:
                # 0.1.19+: every measured difference is named by an observed event or state, or unexplained (a loss).
                named = ''
                if cons.get('unexplained') is not None:
                    reasons = cons.get('explained') or {}
                    named = '; unexplained %s%s' % (cons['unexplained'], ''.join('; %s %s' % (n, r) for r, n in sorted(reasons.items())))
                identities = 'missing %s, extra %s, changed %s%s' % (cons.get('missing', '-'), cons.get('extra', '-'), cons.get('changed', '-'), named)
            w('- save/load after step %s: %s save %s ms %s bytes, load %s ms%s; identities %s (%s)%s' % (
                c.get('after_step'), c.get('status', 'run'), save.get('ms', '-'), save.get('bytes', '-'), load.get('ms', '-'), gap, cons.get('verdict', '-'),
                identities, '; ' + c['reason'] if c.get('reason') else ''))
    acct = data.get('harness_account')
    if acct:
        w('')
        w('- harness units at the end: %s spawned, %s alive, %s deleted after a melee kill, %s after a projectile kill, %s without a kill event, %s gone without a delete event' % (
            acct.get('spawned'), acct.get('alive'), acct.get('deleted_after_melee_kill'), acct.get('deleted_after_projectile_kill'),
            acct.get('deleted_without_kill_event'), acct.get('missing')))


def s2_lines(out, run, rows, bz, result, max_lines):
    """The S2 travel-speed section (nothing when the run has no S2 record)."""
    w = out.append
    probes = [r for r in rows if r.get('type') == 's2_probe']
    areas = [r for r in rows if r.get('type') == 's2_area']
    units = [r for r in rows if r.get('type') == 's2_unit']
    legs = [r for r in rows if r.get('type') == 's2_leg']
    coverage = [r for r in rows if r.get('type') == 's2_coverage']
    run_row = next((r for r in rows if r.get('type') == 'run'), {})
    if not (probes or areas or units or legs or coverage or run_row.get('scenario') == 'S2'):
        return
    w('')
    w('## S2 travel speed (tiles per OnTick event = native tick; tiles/s at the nominal 40 ticks/s)')
    w('')
    tagged = [u for u in units if u.get('key')]
    if not tagged:
        w('**No Byzantine unit was measured in this S2 run: no PASS here is evidence about Byzantine speed.**')
        w('')
    if probes:
        p = probes[-1]
        if p.get('moved'):
            w('Probe: a stock Crossbowman came %s tiles closer to its target %s ticks after the order through the %s route (%s attempt(s)).' % (
                p.get('progress_tiles', '?'), p.get('progress_ticks', p.get('onset_ticks')), p.get('route'), p.get('attempts')))
        else:
            w('**Probe: NO MOVEMENT - no speed is reported (INCOMPLETE).** %s' % md_cell(p.get('reason', '')))
    else:
        w('Probe: not reached.')
    if areas:
        a = areas[-1]
        if a.get('ok') is False:
            w('')
            w('Area: none usable (%s)' % md_cell(a.get('tried', '')))
        else:
            w('')
            w('Area: legs of %s tiles around %s, %s lanes, probe at %s; heights %s..%s (%s)' % (
                a.get('leg_tiles'), a.get('centre'), a.get('lanes'), a.get('probe'), a.get('height_min'), a.get('height_max'),
                'flat' if a.get('flat') else 'NOT flat'))
    if coverage:
        c = coverage[-1]
        w('')
        w('Legs run: %s of %s%s' % (c.get('legs_run'), c.get('legs_planned'),
                                    '' if c.get('legs_run') == c.get('legs_planned') else ' - **' + md_cell(c.get('legs_why') or 'stopped early') + '**'))
        if c.get('not_measured'):
            w('')
            w('**Expected Byzantine keys not measured:** ' + md_cell(c.get('not_measured')))
    stops = [l for l in result if l.startswith(('NOTE S2 time budget', 'NOTE S2 stopped early', 'NOTE S2: no unit to move'))]
    for l in stops[:5]:
        w('')
        w('**' + md_cell(l[len('NOTE '):]) + '**')
    if legs:
        w('')
        w('Legs: ' + '; '.join('%s %s: %s/%s moved, %s arrived, %s clean, roster writer +%s in/+%s out of the before/after bracket, Hoplite writer +%s/+%s, %s ticks sampled (%s after the writers), %s native ticks dropped' % (
            l.get('leg'), l.get('dir'), l.get('moved'), l.get('units'), l.get('arrived'), l.get('clean', '?'), l.get('roster_global_in', l.get('roster_movement_adjustments')),
            l.get('roster_global_out', '?'), l.get('hoplite_global_in', l.get('hoplite_speed_applications')), l.get('hoplite_global_out', '?'),
            l.get('ontick_events'), l.get('post_events', '?'), l.get('dropped_ticks', '?')) for l in legs))
    if units:
        w('')
        w('| unit | id | key | carrier | moved/arrived/clean legs | ticks/tile (axis) | tiles/tick (axis) | tiles/s (axis) | tiles/tick (diagonal) | x Crossbowman | x Spearman | x carrier | d348/d346/bonus/walk | speed bonus +0x2BA | AI state | changes | max flips | default delay | target | verdicts |')
        w('|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')
        for u in units:
            target = '-'
            if u.get('target_ref') or u.get('target_ratio') is not None:
                target = '%sx%s %s (%s)' % ('' if u.get('target_confirmed') else 'UNCONFIRMED ', fmt3(u.get('target_ratio')), u.get('target_ref') or '-',
                                           'measured x' + fmt3(u.get('target_measured')))
            share = num(u.get('ai_share'), None)
            w('| %s | %s | %s | %s | %s/%s/%s of %s | %s | %s | %s | %s | %s | %s | %s (%s) | %s | %s | %s%s | %s | %s | %s | %s | %s |' % (
                md_cell(u.get('label')), u.get('unit'), u.get('key') or 'stock', u.get('carrier'), u.get('moved'), u.get('arrived'), u.get('clean', '?'), u.get('legs'),
                fmt3(u.get('ticks_per_tile')), fmt3(u.get('axis_tiles_per_tick', u.get('tiles_per_tick'))), fmt3(u.get('tiles_per_s_nominal')), fmt3(u.get('diag_tiles_per_tick')),
                fmt3(u.get('x_crossbowman')), fmt3(u.get('x_spearman')), fmt3(u.get('x_carrier')), u.get('carrier_ref'),
                u.get('signature'), md_cell(u.get('speed_bonus', u.get('gait'))), u.get('ai_mode'), '' if share is None else ' (%d%%)' % round(share * 100),
                u.get('changes'), str(u.get('max_flips')) + ('' if u.get('max_flip_field') in (None, '-') else ' (' + str(u.get('max_flip_field')) + ')'),
                u.get('default_delay'), md_cell(target), md_cell(u.get('verdicts') or '')))
        w('')
        w('Pace = tiles / OnTick events from the first tile entry to the arrival, on clean legs only (no stall, detour or re-entry; '
          'median over legs); the headline is the axis legs, diagonal legs apart. Ratios = median over legs of the pace next to the '
          'reference on the same leg through the same order route. d348..walk are the values after the OnTick speed writers. '
          'r_SpeedBonus is reported as "speed bonus", not as the drawn gait. Per-tick samples: the speed-<unit>.csv files.')
        not_paced = [u for u in units if u.get('not_paced')]
        if not_paced:
            w('')
            w('Legs not paced: ' + '; '.join('%s u%s: %s' % (u.get('label'), u.get('unit'), md_cell(u.get('not_paced'))) for u in not_paced[:max_lines]))
    fights = [l for l in result if l.startswith('FAIL S2 [')]
    if fights:
        w('')
        w('**S2 contradictions of tagged units (FAIL):**')
        w('')
        for l in fights[:max_lines]:
            w('- ' + (l if len(l) < 900 else l[:900] + ' ...'))
    other_fail = [l for l in result if l.startswith('FAIL S2 ') and not l.startswith('FAIL S2 [')]
    if other_fail:
        w('')
        w('**Other S2 FAIL lines (harness stages, identity, references):**')
        w('')
        for l in other_fail[:max_lines]:
            w('- ' + (l if len(l) < 900 else l[:900] + ' ...'))
    excluded = [b for b in bz if b.get('kind') == 'sight' and b.get('src') == 'editor-selftest-s2' and b.get('WARN')]
    if excluded:
        w('')
        w('Not measured: ' + '; '.join('%s unit %s (%s)' % (b.get('label'), b.get('unit'), b.get('mismatch')) for b in excluded[:max_lines]))
    measures = [l for l in result if l.startswith('MEASURE S2 ')]
    if measures:
        w('')
        w('MEASURE lines (result.txt):')
        w('')
        for l in measures[:max_lines]:
            w('- `%s`' % l.replace('`', "'"))
        if len(measures) > max_lines:
            w('- ... %d more in result.txt' % (len(measures) - max_lines))
    csvs = sorted(x.name for x in run.glob('speed-*.csv'))
    if csvs:
        w('')
        w('Per-tick CSV files: %d (%s)' % (len(csvs), ', '.join(csvs[:12]) + (' ...' if len(csvs) > 12 else '')))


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
