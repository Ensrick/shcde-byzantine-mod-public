"""Offline test of tools/selftest/summarize.py on a synthetic run folder written in the plugin's own formats
(runtime/selftest/src/Evidence.cs: BZSTAT quoting, the bare WARN token, result.jsonl schema byz-selftest/1).

    py -3 -I tools/selftest/test_summarize.py [--work <empty folder>]

Exit 0 when every assertion holds. The fixture folder is left in place (nothing is deleted).
"""
import argparse
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import summarize  # noqa: E402

SHA = 'ab' * 32
HEAD = 'BZSTAT schema=1 kind=%s plugin=byzantine.selftest ver=0.1.0+abc sha256=' + SHA + ' tick=%d utc=2026-10-13T01:00:00.000Z'


def bz(kind, tick, rest):
    return (HEAD % (kind, tick)) + ' ' + rest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--work')
    o = ap.parse_args()
    root = Path(o.work) if o.work else Path(tempfile.mkdtemp(prefix='byz-selftest-summ-'))
    run = root / 'run-20261013-010000'
    run.mkdir(parents=True, exist_ok=False)
    failures = []

    def check(name, ok):
        print(('PASS ' if ok else 'FAIL ') + name)
        if not ok:
            failures.append(name)

    # parse_bzstat: quoting, escapes, bare WARN.
    p = summarize.parse_bzstat(bz('sight', 7, 'label="Varangian (danish_axe)" unit=12 key=byzantine:varangian:danish_axe msg="say \\"hi\\" a=b" WARN mismatch=max_hp'))
    check('parse quoted value with spaces', p['label'] == 'Varangian (danish_axe)')
    check('parse escaped quotes and =', p['msg'] == 'say "hi" a=b')
    check('parse bare WARN token', p.get('WARN') is True and p['mismatch'] == 'max_hp')
    check('parse header fields', p['kind'] == 'sight' and p['tick'] == '7' and p['sha256'] == SHA)
    check('non-BZSTAT line', summarize.parse_bzstat('[Info   :Byzantine units] hello') is None)

    (run / 'overall.txt').write_text('\n'.join([
        'OVERALL INCOMPLETE',
        "PASS [runner] No game window on the user's desktop: 0 hits",
        'FAIL [runner] Every restore action succeeded: 1 action(s): changed BepInEx/plugins/A/A.dll -> no before-copy',
        'NOTE [runner] peak job memory 21.30 GB of a 24.0 GB cap',
        '', '--- driver (result.txt) ---', 'INCOMPLETE']) + '\n', encoding='utf-8')
    (run / 'result.txt').write_text('\n'.join([
        'INCOMPLETE',
        'RUN byz-1 scenario S1 armed 2026-10-13T01:00:00.000Z (batch mode True)',
        'harness ByzantineSelfTest.dll byzantine.selftest 0.1.0+abc sha256 ' + SHA,
        'dll BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll sha256 178aedb3 plugin ByzantineUnits 0.1.71',
        'PASS Main menu reached: 40 s',
        'FAIL S1 Vanguard: max HP: unit 31 max 15000, expected 18000 (default 15000)',
        'SKIP (optional) S1 speed outcome (travel): needs a movement scenario',
        'SKIP S1 PERF-02 placement stall [batch-mode subset]: art path not exercised for: Sentinel',
        'INCOMPLETE 1 required check(s) not measured: S1 PERF-02 placement stall [batch-mode subset]',
        'END INCOMPLETE (1 PASS, 1 FAIL, 2 SKIP of which 1 required; 9 BZSTAT lines in bzstat.log)']) + '\n', encoding='utf-8')
    rows = [
        {'schema': 'byz-selftest/1', 'run': 'byz-1', 'type': 'run', 'scenario': 'S1', 'harness_version': '0.1.0+abc', 'harness_sha256': SHA},
        {'schema': 'byz-selftest/1', 'run': 'byz-1', 'type': 'placement', 'i': 0, 'label': 'Crossbowman', 'key': None, 'player': 1, 'route': 'native editor tool', 'button_route': False, 'fallback': False, 'refused': None,
         'call_ms': 1.25, 'lock_wait_ms': 0.01, 'arm_ms': 0.3, 'stall_limit_ms': 100, 'frames_over50': 0, 'frames_over100': 0, 'frames_over_limit': 0, 'max_frame_ms': 0, 'sim_gaps': 0, 'max_sim_gap_ms': 0,
         'art_pages_delta': 0, 'art_sprites_delta': 0, 'rendered_units': 1, 'art_notices': 0, 'placed_log': None, 'error': None},
        {'schema': 'byz-selftest/1', 'run': 'byz-1', 'type': 'placement', 'i': 30, 'label': 'Vanguard', 'key': 'byzantine:vanguard', 'player': 2, 'route': 'editor button', 'button_route': True, 'fallback': False, 'refused': None,
         'call_ms': 812.4, 'lock_wait_ms': 0.02, 'arm_ms': 0.5, 'stall_limit_ms': 100, 'frames_over50': 3, 'frames_over100': 2, 'frames_over_limit': 2, 'max_frame_ms': 910.0, 'sim_gaps': 1, 'max_sim_gap_ms': 840,
         'art_pages_delta': 17, 'art_sprites_delta': 40, 'rendered_units': 1, 'art_notices': 0,
         'placed_log': '[Byzantine units] Vanguard placed in the editor: unit 31, global 62, tile 1,2.', 'error': None},
        {'schema': 'byz-selftest/1', 'run': 'byz-1', 'type': 'placement', 'i': 31, 'label': 'Sentinel', 'key': 'byzantine:sentinel', 'player': 1, 'route': 'fallback', 'button_route': False, 'fallback': True, 'refused': None,
         'call_ms': 3.0, 'lock_wait_ms': 0.0, 'arm_ms': 0.4, 'stall_limit_ms': 100, 'frames_over50': 0, 'frames_over100': 0, 'frames_over_limit': 0, 'max_frame_ms': 0, 'sim_gaps': 0, 'max_sim_gap_ms': 0,
         'art_pages_delta': -1, 'art_sprites_delta': -1, 'rendered_units': 0, 'art_notices': 0, 'placed_log': None, 'error': 'did not arm'},
        {'schema': 'byz-selftest/1', 'run': 'byz-1', 'type': 'placement', 'i': 32, 'label': 'Hoplite', 'key': 'byzantine:hoplite', 'player': 2, 'route': 'tile body not run', 'button_route': False, 'fallback': False,
         'refused': "the author's tile refuses: byzantine:hoplite ExternalAction.Ready() is false",
         'call_ms': 0, 'lock_wait_ms': 0, 'arm_ms': 0.1, 'stall_limit_ms': 100, 'frames_over50': 0, 'frames_over100': 0, 'frames_over_limit': 0, 'max_frame_ms': 0, 'sim_gaps': 0, 'max_sim_gap_ms': 0,
         'art_pages_delta': 0, 'art_sprites_delta': 0, 'rendered_units': 0, 'art_notices': 0, 'placed_log': None, 'error': "the author's tile refuses"},
        {'schema': 'byz-selftest/1', 'run': 'byz-1', 'type': 'end', 'status': 'INCOMPLETE', 'pass': 1, 'fail': 1, 'skip': 2},
    ]
    with open(run / 'result.jsonl', 'w', encoding='utf-8', newline='') as f:
        for r in rows:
            f.write(json.dumps(r) + '\n')
    lines = [
        bz('registry', 0, 'topic=writer writer=byzantine.selftest fields=none'),
        bz('profile', 0, 'key=byzantine:vanguard role=roster carrier=CHIMP_TYPE_BEDOUIN_SKIRMISHER native_hp=15000 hp=18000 live_default_hp=15000 exp_max_hp=18000 native_speed=1 speed=2 live_default_speed=2 exp_moving_delay=3'),
        bz('summary', 5, 'topic=placement i=30 label=Vanguard call_ms=812.4'),
        bz('counter', 5, 'topic=frame frame=900 dt_ms=910 window=30 label=Vanguard'),
        bz('sight', 6, 'src=editor-selftest phase=after-placements label=Vanguard unit=31 key=byzantine:vanguard expect_key=byzantine:vanguard max_hp=15000 exp_max_hp=18000 carrier=CHIMP_TYPE_BEDOUIN_SKIRMISHER owner=2 planned_player=2 delay348=2 delay346=0 bonus2BA=0 walk408=0 f2B8=0 ai2BC=1 default_delay=2 WARN mismatch=max_hp'),
        bz('sight', 9, 'src=editor-selftest phase=after-ticks label=Vanguard unit=31 key=byzantine:vanguard expect_key=byzantine:vanguard max_hp=15000 exp_max_hp=18000 carrier=CHIMP_TYPE_BEDOUIN_SKIRMISHER owner=2 planned_player=2 delay348=2 delay346=0 bonus2BA=0 walk408=0 f2B8=0 ai2BC=1 default_delay=2 WARN mismatch=max_hp'),
        bz('sight', 9, 'src=editor-selftest phase=after-ticks label=Crossbowman unit=1 key=none expect_key=none max_hp=10000 exp_max_hp=10000 carrier=CHIMP_TYPE_XBOWMAN owner=1 planned_player=1 delay348=2 delay346=0 bonus2BA=0 walk408=0 f2B8=0 ai2BC=1 default_delay=2 mismatch=-'),
        bz('fault', 9, 'topic=exception stage=S1.Place error=NullReferenceException message="x y"'),
        bz('summary', 9, 'topic=perf02 stall_limit_ms=100 byz_worst_ms=910 stock_worst_ms=1.25 byz_placements=2 stock_placements=1 kinds_art_exercised=1 kinds=2 not_exercised=Sentinel byz_windows_over_limit=1 stock_windows_over_limit=0 rendered_byz_units=1'),
        bz('summary', 1, 'topic=batch-scope subject=ByzantineCombatAudio not_exercised="combat audio swaps and the hurt filter" dll_sha256=8f383ba7aa derived_from=8f383ba7 observed=1'),
    ]
    (run / 'bzstat.log').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    (run / 'unity-exceptions.txt').write_text('--- unity.log line 2\nNullReferenceException: Object reference not set\n  at ByzantineUnits.EditorPanel.Update () [0x0] in <a>:0\n', encoding='utf-8')
    (run / 'LogOutput.log').write_text('\n'.join([
        '[Info   :Byzantine units] Vanguard placed in the editor: unit 31, global 62, tile 1,2.',
        '[Info   :Byzantine roster balance] BZSTAT schema=1 kind=sight plugin=ByzantineRosterBalance ver=0.1.5 sha256=cd tick=3 utc=x key=byzantine:vanguard WARN mismatch=max_hp',
        '[Info   :Byzantine self-test (never shipped)] ' + lines[0]]) + '\n', encoding='utf-8')

    rc = summarize.main([str(run), '--max-lines', '10'])
    text = (run / 'summary.md').read_text(encoding='utf-8')
    check('exit 0', rc == 0)
    check('verdict line', '**OVERALL INCOMPLETE**' in text)
    check('not-measured line', '**Not measured (verdict INCOMPLETE, never PASS):** 1 required check(s) not measured: S1 PERF-02' in text)
    check('runner FAIL listed', 'FAIL [runner] Every restore action succeeded' in text)
    check('harness and DLL SHA listed', 'harness ByzantineSelfTest.dll' in text and 'dll BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll sha256 178aedb3' in text)
    check('check counts', '## Checks: 1 PASS, 1 FAIL, 2 SKIP (1 required, 1 optional)' in text)
    check('stall table names its limit', '## Stall table (one row per placement; frames and gaps inside its settle window; limit 100 ms)' in text)
    check('stall row for the Vanguard', '| 30 | Vanguard | 2 | button | 812 | 0.0 | 0.5 | 3 | 2 | 910 | 1 | 840 | 17 | 40 | 1 | 0 | yes |  |' in text)
    check('stall row marks fallback, unreadable art counters and a missing placement log', '| 31 | Sentinel | 1 | fallback | 3.0 | 0.0 | 0.4 | 0 | 0 | 0.0 | 0 | 0.0 | ? | ? | 0 | 0 | NO | did not arm |' in text)
    check('stall row marks a refused tile', '| 32 | Hoplite | 2 | REFUSED |' in text)
    check('stock row has no placement-log expectation', '| 0 | Crossbowman | 1 | native | 1.2 |' in text and '| 0 | 0 | 1 | 0 | - |  |' in text)
    check('notice cap explained', 'stop after 16 per assembly' in text)
    check('PERF-02 line', 'Limit 100 ms; worst Byzantine window 910 ms, worst stock 1.2 ms' in text and '1 of 2 (not: Sentinel)' in text)
    check('batch-mode scope', '- ByzantineCombatAudio: combat audio swaps and the hurt filter (dll 8f383ba7, list derived from 8f383ba7...)' in text)
    check('unity exceptions', '## Unity exceptions with a Byzantine frame: 1' in text and 'NullReferenceException: Object reference not set' in text)
    check('per-kind worst line', '- Vanguard: 812 / 910 / 2' in text)
    check('readback mismatch table', '| after-ticks | 31 | Vanguard | max_hp | byzantine:vanguard / byzantine:vanguard | 15000 / 18000 |' in text)
    check('readback group table', '| Vanguard | byzantine:vanguard | 1 | 15000 | 2 | 0 | 0 | 0 | 0 | 1 | 2 |' in text)
    check('profile line', 'key=byzantine:vanguard role=roster carrier=CHIMP_TYPE_BEDOUIN_SKIRMISHER native_hp=15000 hp=18000' in text)
    check('BZSTAT counts', '## BZSTAT lines in bzstat.log: 10' in text and 'sight/- 3' in text)
    check('fault listed', 'fault: kind=fault' in text and 'message=x y' in text)
    check('other plugins in LogOutput.log', "## BZSTAT lines of other plugins in the run's LogOutput.log: 1" in text and 'ByzantineRosterBalance sight 1' in text)
    print('fixture: %s' % run)
    print('test_summarize: %d FAIL' % len(failures))
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
