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
    check('S1 run has no S2 section', '## S2 travel speed' not in text)
    check('S1 run has no S5 section', '## S5 skirmish' not in text)
    check('run without known-issue lines has no known-issue section', '## Known issues' not in text)
    print('fixture: %s' % run)

    s2_writer_fight(root / 'run-20261013-020000', check)
    s2_probe_incomplete(root / 'run-20261013-030000', check)
    s2_regressions(root, check)
    known_issue_section(root / 'run-20261013-040000', check)
    memory_floor_aborts(root, check)
    s5_section(root / 'run-20261126-050000', check)
    print('test_summarize: %d FAIL' % len(failures))
    return 1 if failures else 0


def s5_section(run, check):
    '''An S5 run folder: the s5-result.json table, native limits, the cap and stop reasons, save/load identities; a
    foreign schema is reported, never raised.'''
    run.mkdir(parents=True, exist_ok=False)
    (run / 'overall.txt').write_text('OVERALL INCOMPLETE\n', encoding='utf-8')
    (run / 'result.txt').write_text('INCOMPLETE\nSKIP S5 step 10000: military units spawned and alive: stopped early\n', encoding='utf-8')
    write_jsonl(run / 'result.jsonl', [{'type': 'run', 'scenario': 'S5', 'harness_version': '0.1.11+abc', 'harness_sha256': SHA}])
    data = {
        'schema': 'byz-s5-stress/1', 'run': 'byz-5', 'status': 'stopped-early', 'stop_reason': 'memory: available physical RAM 5.10 GiB under the S5 soft floor 6 GiB',
        'plan_sha256': 'cd' * 32, 'seed': 20261126, 'opponents': 4,
        'map': {'file': 'The Killing Plains.map', 'max_players': 8, 'world_size': 400},
        'limits': {'chimps_limit': 10000, 'se_unit_record_span': 9999, 'usable_unit_ceiling': 9999, 'tribes_limit': 2000, 'tribes_count_at_baseline': 40,
                   'structs_limit': 4000, 'structs_count_at_baseline': 300},
        'steps': [
            {'target': 500, 'capped_target': 500, 'status': 'completed', 'spawn': {'confirmed': 470, 'failed': 0}, 'census_after_spawn': {'military_alive': 236},
             'census_after_init': {'military_alive': 512},
             'harness_account_step_end': {'alive': 450, 'deleted_after_melee_kill': 8, 'deleted_after_projectile_kill': 4, 'deleted_without_kill_event': 1, 'missing': 0},
             'movement': {'moved_fraction': 0.93}, 'battle': {'kills_melee': 40, 'kills_projectile': 12, 'battle_window_kills_per_second': 0.4, 'battle_window_peak_slice_kills_per_second': 1.2},
             'tick_interval': {'p50_ms': 26, 'p99_ms': 31, 'max_ms': 44.2}, 'memory': {'peak_job_commit_gib': 9.5}},
            {'target': 10000, 'capped_target': 9200, 'cap_reason': 'requested 10000 military units; the native unit limit leaves room for 9200',
             'status': 'stopped-early', 'stop_reason': 'memory: available physical RAM 5.10 GiB under the S5 soft floor 6 GiB',
             'spawn': {'confirmed': 3100, 'failed': 2}, 'census_after_spawn': {'military_alive': 5300}},
            {'target': 20000, 'status': 'skipped', 'reason': 'not started: an earlier step stopped early'},
        ],
        'save_load': [{'after_step': 500, 'save': {'ms': 812.5, 'bytes': 4100000}, 'load': {'ms': 6400.0}, 'ontick_gap_ms': 2839.3,
                       'conservation': {'verdict': 'Exact', 'missing': 0, 'extra': 0, 'changed': 0}}],
        'harness_account': {'spawned': 3570, 'alive': 3400, 'deleted_after_melee_kill': 120, 'deleted_after_projectile_kill': 49, 'deleted_without_kill_event': 1, 'missing': 0},
        'run_peak': {'job_commit_gib': 14.2, 'job_limit_gib': 22.0, 'working_set_gib': 7.9},
    }
    (run / 's5-result.json').write_text(json.dumps(data, indent=2), encoding='utf-8')
    rc = summarize.main([str(run)])
    text = (run / 'summary.md').read_text(encoding='utf-8')
    check('S5 exit 0', rc == 0)
    check('S5 section and status', '## S5 skirmish AI/unit stress' in text and '- status **stopped-early** (memory: available physical RAM 5.10 GiB' in text)
    check('S5 native limits line', 'engine unit limit (PlayState.chimps_limit) 10000, SE unit record span 9999, usable ceiling 9999; tribes 40/2000' in text)
    check('S5 completed step row: census after init, harness account, battle kills per second',
          '| 500 | 500 | completed | 512 | 470 / 0 | 450 / 12 / 1 / 0 | 0.93 | 40 / 12 | 0.4 (1.2) | 26 / 31 / 44.2 | 9.5 |  |' in text)
    check('S5 stopped step row (a pre-0.1.17 step: census after spawn, no account) names the stop reason',
          '| 10000 | 9200 | stopped-early | 5300 | 3100 / 2 | - |' in text and 'under the S5 soft floor 6 GiB |' in text)
    check('S5 skipped step row', '| 20000 | - | skipped | - | - / - | - | - | - / - | - | - / - / - | - | not started: an earlier step stopped early |' in text)
    check('S5 save/load line with the pause gap', '- save/load after step 500: run save 812.5 ms 4100000 bytes, load 6400.0 ms; OnTick gap across the pause 2839.3 ms; identities Exact (missing 0, extra 0, changed 0)' in text)
    check('S5 harness account line', '- harness units at the end: 3570 spawned, 3400 alive, 120 deleted after a melee kill, 49 after a projectile kill, 1 without a kill event, 0 gone without a delete event' in text)
    check('S5 run peaks', 'run peaks: job commit 14.2 GiB (job cap 22.0 GiB), working set 7.9 GiB' in text)
    # Both the current ambiguous record and an earlier diagnostic record with placeholder
    # counts must leave missing, extra, changed and unexplained differences unreported.
    data['save_load'].append({'after_step': 2000, 'status': 'failed', 'conservation': {
        'verdict': 'Mismatch', 'duplicate_global_records_before': 2, 'duplicate_global_records_after': 1}})
    data['save_load'].append({'after_step': 3000, 'status': 'failed', 'conservation': {
        'verdict': 'Mismatch', 'duplicate_global_records_before': 0, 'duplicate_global_records_after': 3,
        'missing': 0, 'extra': 0, 'changed': 0, 'unexplained': 3}})
    (run / 's5-result.json').write_text(json.dumps(data), encoding='utf-8')
    summarize.main([str(run)])
    lines = (run / 'summary.md').read_text(encoding='utf-8').splitlines()
    invalid = [line for line in lines if 'identities Mismatch' in line]
    check('S5 ambiguous save/load reports duplicate records and no measured differences',
          len(invalid) == 2 and 'before save 2, after load 1' in invalid[0] and 'before save 0, after load 3' in invalid[1]
          and all('comparison unavailable' in line and not any(count in line for count in ('missing ', 'extra ', 'changed ', 'unexplained '))
                  for line in invalid))
    (run / 's5-result.json').write_text(json.dumps(dict(data, schema='byz-s5-stress/0')), encoding='utf-8')
    summarize.main([str(run)])
    text = (run / 'summary.md').read_text(encoding='utf-8')
    check('S5 foreign schema reported, not raised', "- s5-result.json unreadable: schema 'byz-s5-stress/0' is not byz-s5-stress/1" in text)
    (run / 's5-result.json').write_text('{"schema": ', encoding='utf-8')
    summarize.main([str(run)])
    text = (run / 'summary.md').read_text(encoding='utf-8')
    check('S5 broken JSON reported, not raised', '- s5-result.json unreadable: not JSON' in text)
    data2, problem = summarize.read_s5_result(run / 'missing.json')
    check('S5 missing result is a problem, not an exception', data2 is None and problem == 'no s5-result.json')


def write_jsonl(path, rows):
    with open(path, 'w', encoding='utf-8', newline='') as f:
        for r in rows:
            f.write(json.dumps(dict({'schema': 'byz-selftest/1', 'run': 'byz-2'}, **r)) + '\n')


FIGHT = ('FAIL S2 [byzantine:vanguard] Vanguard (shield shape 1) u31: no speed-field fight visible at OnTick (K=4): d348 (after the writers) flipped 79x in leg 0 axis+ '
         '(1004 d348 2->3, 1006 d348 3->2, 1008 d348 2->3, ...); stock carrier 0x')


def s2_unit_row(label, unit, key, carrier, moved, arrived, clean, axis, diag, verdicts, **extra):
    row = {'type': 's2_unit', 'label': label, 'unit': unit, 'key': key, 'carrier': carrier, 'default_delay': 2, 'legs': 8, 'moved': moved, 'arrived': arrived,
           'clean': clean, 'tiles_per_tick': axis, 'ticks_per_tile': None if axis is None else 1 / axis, 'tiles_per_s_nominal': None if axis is None else axis * 40,
           'axis_tiles_per_tick': axis, 'axis_legs': 4, 'diag_tiles_per_tick': diag, 'diag_legs': 4, 'x_crossbowman': 1.0, 'x_spearman': 0.75, 'x_carrier': 1.0,
           'carrier_ref': 'Crossbowman', 'signature': '2/2/0/0', 'speed_bonus': '0 (0x640)', 'ai_mode': 101, 'ai_share': 1.0, 'changes': 0, 'max_flips': 0,
           'max_flip_field': '-', 'tug_legs': 0, 'not_paced': '', 'target_ref': None, 'target_ratio': None, 'target_confirmed': False, 'target_measured': None,
           'verdicts': verdicts}
    row.update(extra)
    return row


def s2_writer_fight(run, check):
    """S2 run in which the Vanguard's +0x348 oscillates between two writers (FAIL) while the stock references are steady."""
    run.mkdir(parents=True, exist_ok=False)
    (run / 'overall.txt').write_text('OVERALL FAIL\nPASS [runner] No game window on the user\'s desktop: 0 hits\n\n--- driver (result.txt) ---\nFAIL\n', encoding='utf-8')
    (run / 'result.txt').write_text('\n'.join([
        'FAIL',
        'RUN byz-2 scenario S2 armed 2026-10-13T02:00:00.000Z (batch mode True)',
        'harness ByzantineSelfTest.dll byzantine.selftest 0.1.0+abc sha256 ' + SHA,
        's2 targets s2-speed-targets.json sha256 cd: 8 targets, 0 confirmed, tolerance 10% unconfirmed',
        'PASS S2 probe: a stock unit moves in the editor simulation: Crossbowman unit 1 came 2 tiles closer to its target 19 OnTick events after the order through the tribe route',
        'PASS S2 open flat test area for straight moves: leg 20 tiles around the map centre',
        'MEASURE S2 Crossbowman u1 [stock]: 0.125 tiles/tick on axis legs (8.000 ticks/tile, 5.000 tiles/s at 40 ticks/s; 4 legs); diagonal 0.125 tiles/tick (4 legs)',
        'MEASURE S2 Vanguard (shield shape 1) u31 [byzantine:vanguard]: 0.100 tiles/tick on axis legs (10.000 ticks/tile, 4.000 tiles/s at 40 ticks/s; 4 legs); x0.800 Crossbowman (8 legs)',
        FIGHT,
        'SKIP S2 [byzantine:vanguard] Vanguard (shield shape 1) u31: pace target: target unconfirmed (P-12 REPORT); tolerance 10% unconfirmed; measured x0.800 Crossbowman',
        'PASS S2 stock Crossbowman u1: travel measured: 8/8 legs with a clean pace (8 arrived)',
        'FAIL S2 stage LegWait: exception: System.NullReferenceException: x',
        'PASS S2 every planned move leg run: 8 of 8 legs run',
        'SKIP S2 every expected Byzantine kind measured: 1 of 2 expected keys not measured: byzantine:sentinel (not placed: refused)',
        'INCOMPLETE 2 required check(s) not measured: S2 [byzantine:vanguard] Vanguard (shield shape 1) u31: pace target; S2 every expected Byzantine kind measured',
        'END FAIL (4 PASS, 2 FAIL, 2 SKIP of which 2 required; 6 BZSTAT lines in bzstat.log)']) + '\n', encoding='utf-8')
    write_jsonl(run / 'result.jsonl', [
        {'type': 'run', 'scenario': 'S2', 'harness_version': '0.1.0+abc', 'harness_sha256': SHA},
        {'type': 's2_area', 'leg_tiles': 20, 'centre': '400,400', 'lanes': 27, 'probe': '363,368', 'height_min': 8, 'height_max': 8, 'flat': True},
        {'type': 's2_probe', 'moved': True, 'route': 'tribe', 'progress_tiles': 2, 'progress_ticks': 19, 'onset_ticks': 3, 'samples': 20, 'attempts': 1},
        {'type': 's2_leg', 'leg': 0, 'dir': 'axis+', 'units': 2, 'moved': 2, 'arrived': 2, 'clean': 2, 'ontick_events': 230, 'post_events': 230, 'dropped_ticks': 0,
         'roster_global_in': 160, 'roster_global_out': 0, 'hoplite_global_in': 0, 'hoplite_global_out': 0},
        s2_unit_row('Crossbowman', 1, None, 'CHIMP_TYPE_XBOWMAN', 8, 8, 8, 0.125, 0.125, 'PASS S2 stock Crossbowman u1: travel measured'),
        s2_unit_row('Vanguard (shield shape 1)', 31, 'byzantine:vanguard', 'CHIMP_TYPE_BEDOUIN_SKIRMISHER', 8, 8, 7, 0.1, 0.09,
                    'PASS S2 [byzantine:vanguard] Vanguard (shield shape 1) u31: arrives when its stock carrier arrives | FAIL S2 [byzantine:vanguard] Vanguard (shield shape 1) u31: no speed-field fight visible',
                    x_crossbowman=0.8, x_spearman=0.6, x_carrier=0.4, carrier_ref='Skirmisher', signature='3/3/0/0', ai_share=0.97, changes=316, max_flips=79,
                    max_flip_field='d348 leg 0', target_ref='Crossbowman', target_ratio=1.0, target_measured=0.8, default_delay=1,
                    not_paced='leg 5 axis-: stall 41 ticks on one tile (median 10)'),
        {'type': 's2_coverage', 'legs_planned': 8, 'legs_run': 8, 'legs_why': None, 'expected_keys': 'byzantine:sentinel,byzantine:vanguard', 'measured_keys': 'byzantine:vanguard',
         'not_measured': 'S2 [byzantine:sentinel]: travel measured: not placed: refused', 'tagged_units_measured': 1},
        {'type': 'end', 'status': 'FAIL', 'pass': 4, 'fail': 2, 'skip': 2},
    ])
    (run / 'bzstat.log').write_text('\n'.join([
        bz('registry', 0, 'topic=speed-writer writer=ByzantineRosterBalance fields=+0x348,+0x346 dll_sha256=754c3a81aa derived_from=754c3a81'),
        bz('registry', 0, 'topic=speed-owner key=byzantine:sentinel fields=+0x348 writers="ByzantineRosterBalance (ExactStats runtime, movement on); ByzantineUnits SentinelGameplay" WARN conflict=1'),
        bz('profile', 0, 'topic=s2-target key=byzantine:vanguard reference=Crossbowman ratio=1 gait=walk confirmed=0'),
        bz('sight', 40, 'src=editor-selftest-s2 phase=at-rest label="Varangian (danish_axe)" unit=40 key=byzantine:varangian:danish_axe WARN mismatch="exact identity none instead of byzantine:varangian:danish_axe"'),
        bz('travel', 300, 'src=editor-selftest-s2 label="Vanguard (shield shape 1)" unit=31 leg=0 dir=axis+ end=arrived tiles=20 travel_ticks=200 tiles_per_tick=0.1 flips348=79'),
        bz('summary', 900, 'topic=s2-unit label="Vanguard (shield shape 1)" unit=31 key=byzantine:vanguard tiles_per_tick=0.1 WARN'),
    ]) + '\n', encoding='utf-8')
    (run / 'speed-vanguard-shield-shape-1-u31.csv').write_text('tick,leg\n1004,0\n', encoding='utf-8')
    (run / 'speed-crossbowman-u1.csv').write_text('tick,leg\n1004,0\n', encoding='utf-8')
    summarize.main([str(run), '--max-lines', '10'])
    text = (run / 'summary.md').read_text(encoding='utf-8')
    check('S2: section present', '## S2 travel speed (tiles per OnTick event = native tick; tiles/s at the nominal 40 ticks/s)' in text)
    check('S2: probe line (tile progress)', 'Probe: a stock Crossbowman came 2 tiles closer to its target 19 ticks after the order through the tribe route (1 attempt(s)).' in text)
    check('S2: area line', 'Area: legs of 20 tiles around 400,400, 27 lanes, probe at 363,368; heights 8..8 (flat)' in text)
    check('S2: legs run line', 'Legs run: 8 of 8' in text)
    check('S2: expected keys not measured', '**Expected Byzantine keys not measured:** S2 [byzantine:sentinel]: travel measured: not placed: refused' in text)
    check('S2: leg line with the bracketed writer counters', 'Legs: 0 axis+: 2/2 moved, 2 arrived, 2 clean, roster writer +160 in/+0 out of the before/after bracket, Hoplite writer +0/+0, 230 ticks sampled (230 after the writers), 0 native ticks dropped' in text)
    check('S2: stock row with unit id and the axis/diagonal split',
          '| Crossbowman | 1 | stock | CHIMP_TYPE_XBOWMAN | 8/8/8 of 8 | 8.000 | 0.125 | 5.000 | 0.125 | 1.000 | 0.750 | 1.000 (Crossbowman) | 2/2/0/0 | 0 (0x640) | 101 (100%) | 0 | 0 | 2 | - |' in text)
    check('S2: Vanguard row with unit id, ratios, flips and the unconfirmed target',
          '| Vanguard (shield shape 1) | 31 | byzantine:vanguard | CHIMP_TYPE_BEDOUIN_SKIRMISHER | 8/8/7 of 8 | 10.000 | 0.100 | 4.000 | 0.090 | 0.800 | 0.600 | 0.400 (Skirmisher) | 3/3/0/0 | 0 (0x640) | 101 (97%) | 316 | 79 (d348 leg 0) | 1 | UNCONFIRMED x1.000 Crossbowman (measured x0.800) |' in text)
    check('S2: legs not paced listed', 'Legs not paced: Vanguard (shield shape 1) u31: leg 5 axis-: stall 41 ticks on one tile (median 10)' in text)
    check('S2: writer fight listed as a contradiction of a tagged unit', '**S2 contradictions of tagged units (FAIL):**' in text and '- ' + FIGHT in text)
    i = text.find('**S2 contradictions of tagged units (FAIL):**')
    j = text.find('**Other S2 FAIL lines')
    check('SA2 a harness exception is NOT a contradiction; it is listed apart', j > i >= 0 and 'FAIL S2 stage LegWait' not in text[i:j] and 'FAIL S2 stage LegWait' in text[j:])
    check('S2: excluded unit named', 'Not measured: Varangian (danish_axe) unit 40 (exact identity none instead of byzantine:varangian:danish_axe)' in text)
    check('S2: MEASURE lines listed with unit ids', '- `MEASURE S2 Vanguard (shield shape 1) u31 [byzantine:vanguard]: 0.100 tiles/tick' in text)
    check('S2: CSV files listed', 'Per-tick CSV files: 2 (speed-crossbowman-u1.csv, speed-vanguard-shield-shape-1-u31.csv)' in text)
    check('S2: MEASURE lines are not counted as checks', '## Checks: 4 PASS, 2 FAIL, 2 SKIP (2 required, 0 optional)' in text)
    check('S2: no S1 readback or profile section for S2 lines', '## Readback' not in text and '## Installed roster profile' not in text)
    check('S2: verdict FAIL', '**OVERALL FAIL**' in text)
    check('S2: no "no Byzantine unit" warning when one was measured', 'No Byzantine unit was measured' not in text)


def s2_probe_incomplete(run, check):
    """S2 run in which the probe Crossbowman never moved: INCOMPLETE, no speed reported."""
    run.mkdir(parents=True, exist_ok=False)
    reason = ('units did not move toward an ordered tile in the editor simulation under any order route; speeds are not reported. A skirmish would not help: the tagged '
              'Byzantine units are placed only through the editor routes. Attempts: tribe route: 0 tiles of progress | plugin route: 0 tiles of progress')
    (run / 'overall.txt').write_text('OVERALL INCOMPLETE\n\n--- driver (result.txt) ---\nINCOMPLETE\n', encoding='utf-8')
    (run / 'result.txt').write_text('\n'.join([
        'INCOMPLETE',
        'PASS S2 open flat test area for straight moves: leg 20 tiles',
        'SKIP S2 probe: a stock unit moves in the editor simulation: ' + reason,
        'SKIP S2 every planned move leg run: 0 of 8 legs run: not planned: the probe found no movement in the editor simulation',
        'INCOMPLETE 4 required check(s) not measured: S2 probe: a stock unit moves in the editor simulation; S2 every planned move leg run; S2 every expected Byzantine kind measured; S2 every planned kind placed',
        'END INCOMPLETE (1 PASS, 0 FAIL, 4 SKIP of which 4 required; 2 BZSTAT lines in bzstat.log)']) + '\n', encoding='utf-8')
    write_jsonl(run / 'result.jsonl', [
        {'type': 'run', 'scenario': 'S2'},
        {'type': 's2_area', 'leg_tiles': 20, 'centre': '400,400', 'lanes': 27, 'probe': '363,368', 'height_min': 8, 'height_max': 8, 'flat': True},
        {'type': 's2_probe', 'moved': False, 'reason': reason, 'attempts': 2},
        {'type': 's2_coverage', 'legs_planned': 8, 'legs_run': 0, 'legs_why': 'not planned: the probe found no movement in the editor simulation',
         'not_measured': 'S2 [byzantine:vanguard]: travel measured: not planned: the probe found no movement in the editor simulation'},
        {'type': 'end', 'status': 'INCOMPLETE', 'pass': 1, 'fail': 0, 'skip': 4},
    ])
    (run / 'bzstat.log').write_text(bz('counter', 200, 'topic=s2-probe moved=0 attempts=2 reason="no movement" WARN') + '\n', encoding='utf-8')
    summarize.main([str(run)])
    text = (run / 'summary.md').read_text(encoding='utf-8')
    check('S2 probe INCOMPLETE: verdict', '**OVERALL INCOMPLETE**' in text)
    check('S2 probe INCOMPLETE: not-measured line names the probe', '**Not measured (verdict INCOMPLETE, never PASS):** 4 required check(s) not measured: S2 probe' in text)
    check('S2 probe INCOMPLETE: probe line says no speed is reported', '**Probe: NO MOVEMENT - no speed is reported (INCOMPLETE).** units did not move toward an ordered tile' in text)
    check('S2 probe INCOMPLETE: no speed table', '| unit | id | key |' not in text and 'MEASURE lines' not in text)
    check('S2 probe INCOMPLETE: legs run 0 of 8 with the reason', 'Legs run: 0 of 8 - **not planned: the probe found no movement in the editor simulation**' in text)
    check('S2 probe INCOMPLETE: no Byzantine unit warning', '**No Byzantine unit was measured in this S2 run' in text)


def known_issue_section(run, check):
    """R0 follow-up 3: a line of tools/selftest/known_issues.json is listed as KNOWN, not counted; an absent entry is noted."""
    run.mkdir(parents=True, exist_ok=False)
    line = ('KNOWN FWP-D2-05 (Byzantine/companion sources logged no Error/Fatal line): line 980 [Error:Border Rider approved action bank] '
            '[BR_R138] startup refused; existing Border Rider kept')
    (run / 'overall.txt').write_text('OVERALL PASS' + chr(10), encoding='utf-8')
    (run / 'result.txt').write_text(chr(10).join([
        'PASS',
        'PASS Byzantine/companion sources logged no Error/Fatal line: 12 companion sources checked; 1 KNOWN line(s), not counted: FWP-D2-05: line 980',
        'NOTE ' + line,
        "NOTE Known issue X-99 did not occur in this run ([Error:Other] 'something failed'): if its row is fixed, remove the entry from tools/selftest/known_issues.json",
        'END PASS (1 PASS, 0 FAIL, 0 SKIP of which 0 required; 0 BZSTAT lines in bzstat.log)']) + chr(10), encoding='utf-8')
    rc = summarize.main([str(run)])
    text = (run / 'summary.md').read_text(encoding='utf-8')
    check('known issues: exit 0', rc == 0)
    check('known issues: section counts the KNOWN line', '## Known issues (tools/selftest/known_issues.json): 1 line(s) not counted' in text)
    check('known issues: verbatim KNOWN line listed', '- ' + line in text)
    check('known issues: an entry that did not occur is listed', '- Known issue X-99 did not occur in this run' in text)
    check('known issues: the check stays a PASS in the counts', '## Checks: 1 PASS, 0 FAIL, 0 SKIP' in text)


def memory_floor_aborts(root, check):
    """Review 2026-10-13: a memory kill floor (runner poll or native watchdog) is an environment abort, shown next to the verdict."""
    provisional = ['FAIL', 'RUN byz-3 scenario S2 armed 2026-10-13T05:00:00.000Z (batch mode True)', 'PASS Main menu reached: 40 s',
                   'FAIL the run did not finish (the game stopped, hung, was stopped by the runner or crashed before the end)']
    # The native watchdog ended the job (new format: NOTE, OVERALL INCOMPLETE).
    run = root / 'run-mem-watchdog'
    run.mkdir(parents=True, exist_ok=False)
    note = ("NOTE [runner] environment abort: memory floor (commit headroom 7.6 GB under 8 GB, native watchdog at 2026-10-13T05:03:00.120Z): "
            "the game was killed to keep memory free for the author's programs, not a harness or mod failure; OVERALL is at most INCOMPLETE; "
            "run again when more memory is free (driver END line: False)")
    (run / 'overall.txt').write_text('\n'.join(['OVERALL INCOMPLETE', "PASS [runner] No game window on the user's desktop: 0 hits", note,
                                                '', '--- driver (result.txt) ---'] + provisional) + '\n', encoding='utf-8')
    (run / 'result.txt').write_text('\n'.join(provisional) + '\n', encoding='utf-8')
    summarize.main([str(run)])
    text = (run / 'summary.md').read_text(encoding='utf-8')
    check('memory floor: verdict INCOMPLETE', '**OVERALL INCOMPLETE**' in text)
    check('memory floor: watchdog abort shown next to the verdict',
          '**Environment abort: memory floor (commit headroom 7.6 GB under 8 GB, native watchdog at 2026-10-13T05:03:00.120Z).** The game was killed' in text
          and text.find('**Environment abort') < text.find('## Runner'))
    check('memory floor: not called a harness or mod failure', 'not a harness or mod failure. The run is at most INCOMPLETE' in text and 'predates 2026-10-13' not in text)
    check('memory floor: the runner NOTE is listed', '- ' + note[:120] in text)
    # The runner's own poll (available RAM).
    run = root / 'run-mem-poll'
    run.mkdir(parents=True, exist_ok=False)
    (run / 'overall.txt').write_text('\n'.join(['OVERALL INCOMPLETE', 'NOTE [runner] environment abort: memory floor (available RAM 3.8 GB under 4 GB): the game was killed '
                                                "to keep memory free for the author's programs, not a harness or mod failure", '', '--- driver (result.txt) ---'] + provisional) + '\n', encoding='utf-8')
    (run / 'result.txt').write_text('\n'.join(provisional) + '\n', encoding='utf-8')
    summarize.main([str(run)])
    text = (run / 'summary.md').read_text(encoding='utf-8')
    check('memory floor: available RAM abort shown', '**Environment abort: memory floor (available RAM 3.8 GB under 4 GB).**' in text)
    # An older runner counted the available-RAM kill as a FAIL: still recognised, and said so.
    run = root / 'run-mem-old-format'
    run.mkdir(parents=True, exist_ok=False)
    (run / 'overall.txt').write_text('\n'.join(['OVERALL FAIL', 'FAIL [runner] The run ended normally: killed: available RAM 3.2 GB under 4 GB; driver END line: False',
                                                '', '--- driver (result.txt) ---'] + provisional) + '\n', encoding='utf-8')
    (run / 'result.txt').write_text('\n'.join(provisional) + '\n', encoding='utf-8')
    summarize.main([str(run)])
    text = (run / 'summary.md').read_text(encoding='utf-8')
    check('memory floor (old runner): abort recognised in the FAIL line', '**Environment abort: memory floor (available RAM 3.2 GB under 4 GB).**' in text
          and "predates 2026-10-13 and counted the abort as a FAIL; the current runner reads it INCOMPLETE unless another check failed" in text
          and 'The run is at most INCOMPLETE' not in text)
    # Another kill (timeout) is not an environment abort.
    run = root / 'run-timeout'
    run.mkdir(parents=True, exist_ok=False)
    (run / 'overall.txt').write_text('\n'.join(['OVERALL FAIL', 'FAIL [runner] The run ended normally: killed: timeout after 480 s; driver END line: False']) + '\n', encoding='utf-8')
    (run / 'result.txt').write_text('\n'.join(provisional) + '\n', encoding='utf-8')
    summarize.main([str(run)])
    text = (run / 'summary.md').read_text(encoding='utf-8')
    check('a timeout kill is not shown as an environment abort', 'Environment abort' not in text and '**OVERALL FAIL**' in text)
    check('memory_floor_abort: None without a floor line', summarize.memory_floor_abort(['OVERALL PASS', 'PASS [runner] The run ended normally: the game exited by itself (exit code 0)']) is None)


def s2_regressions(root, check):
    """The 2026-10-13 review's summarize inputs (SA1, SA3, SA4, SA5; SA2 is in s2_writer_fight) and an S2 PASS fixture."""
    # SA1: an (old-format) S2 run that read PASS with only stock units: flagged next to the verdict and in the S2 section.
    run = root / 'run-sa1-stock-only'
    run.mkdir(parents=True, exist_ok=False)
    (run / 'overall.txt').write_text('OVERALL PASS\n', encoding='utf-8')
    (run / 'result.txt').write_text('\n'.join(['PASS', 'PASS S2 open flat test area for straight moves: leg 20', 'END PASS (2 PASS, 0 FAIL, 0 SKIP of which 0 required)']) + '\n', encoding='utf-8')
    write_jsonl(run / 'result.jsonl', [
        {'type': 'run', 'scenario': 'S2'},
        {'type': 's2_probe', 'moved': True, 'route': 'tribe', 'progress_tiles': 2, 'progress_ticks': 20, 'attempts': 1},
        s2_unit_row('Crossbowman', 1, None, 'CHIMP_TYPE_XBOWMAN', 8, 8, 8, 0.125, 0.125, 'PASS S2 stock Crossbowman u1: travel measured'),
        {'type': 'end', 'status': 'PASS'},
    ])
    (run / 'bzstat.log').write_text('', encoding='utf-8')
    summarize.main([str(run)])
    text = (run / 'summary.md').read_text(encoding='utf-8')
    check('SA1 a stock-only S2 PASS is flagged next to the verdict', '**OVERALL PASS** (S2 measured no Byzantine unit)' in text)
    check('SA1 and in the S2 section', '**No Byzantine unit was measured in this S2 run: no PASS here is evidence about Byzantine speed.**' in text)

    # SA3: 2 of 8 legs run (time budget): the row shows "of 8", the coverage line and the NOTE are surfaced.
    run = root / 'run-sa3-two-legs'
    run.mkdir(parents=True, exist_ok=False)
    (run / 'overall.txt').write_text('OVERALL INCOMPLETE\n', encoding='utf-8')
    (run / 'result.txt').write_text('\n'.join([
        'INCOMPLETE', 'NOTE S2 time budget: 150 s left before the run deadline; legs 2..7 not run (each needs up to 120 s)',
        'SKIP S2 every planned move leg run: 2 of 8 legs run: time budget: 150 s left before the run deadline at leg 2 (each leg needs up to 120 s)',
        'END INCOMPLETE (0 PASS, 0 FAIL, 1 SKIP of which 1 required)']) + '\n', encoding='utf-8')
    write_jsonl(run / 'result.jsonl', [
        {'type': 'run', 'scenario': 'S2'},
        s2_unit_row('Vanguard (shield shape 0)', 31, 'byzantine:vanguard', 'CHIMP_TYPE_BEDOUIN_SKIRMISHER', 2, 2, 2, 0.125, None, 'SKIP ...'),
        {'type': 's2_coverage', 'legs_planned': 8, 'legs_run': 2, 'legs_why': 'time budget: 150 s left before the run deadline at leg 2 (each leg needs up to 120 s)'},
        {'type': 'end', 'status': 'INCOMPLETE'},
    ])
    (run / 'bzstat.log').write_text('', encoding='utf-8')
    summarize.main([str(run)])
    text = (run / 'summary.md').read_text(encoding='utf-8')
    check('SA3 a 2-of-8-leg run reads "of 8" in the table', '| 2/2/2 of 8 |' in text)
    check('SA3 legs run 2 of 8 with the reason, and the time-budget NOTE surfaced', 'Legs run: 2 of 8 - **time budget' in text and '**S2 time budget: 150 s left' in text)

    # SA4 / SA5: two Vanguards of one label are told apart by the id column; the table has the axis/diagonal split.
    run = root / 'run-sa4-dup-labels'
    run.mkdir(parents=True, exist_ok=False)
    (run / 'overall.txt').write_text('OVERALL FAIL\n', encoding='utf-8')
    (run / 'result.txt').write_text('FAIL\nEND FAIL\n', encoding='utf-8')
    write_jsonl(run / 'result.jsonl', [
        {'type': 'run', 'scenario': 'S2'},
        s2_unit_row('Vanguard (shield shape 0)', 31, 'byzantine:vanguard', 'CHIMP_TYPE_BEDOUIN_SKIRMISHER', 4, 0, 0, None, None, 'FAIL ...'),
        s2_unit_row('Vanguard (shield shape 0)', 33, 'byzantine:vanguard', 'CHIMP_TYPE_BEDOUIN_SKIRMISHER', 4, 4, 4, 0.1, 0.08, 'PASS ...'),
        {'type': 'end', 'status': 'FAIL'},
    ])
    (run / 'bzstat.log').write_text('', encoding='utf-8')
    summarize.main([str(run)])
    text = (run / 'summary.md').read_text(encoding='utf-8')
    rows = [l for l in text.splitlines() if l.startswith('| Vanguard (shield shape 0) |')]
    check('SA4 two units of one label are told apart by the id column',
          len(rows) == 2 and rows[0].split('|')[2].strip() == '31' and rows[1].split('|')[2].strip() == '33')
    check('SA5 the table has the axis and diagonal pace columns', '| tiles/tick (axis) |' in text and '| tiles/tick (diagonal) |' in text and '| 0.100 | 4.000 | 0.080 |' in text)

    # An S2 run that PASSes (every target confirmed and met, every key measured): no warning, no contradiction section.
    run = root / 'run-s2-pass'
    run.mkdir(parents=True, exist_ok=False)
    (run / 'overall.txt').write_text('OVERALL PASS\n', encoding='utf-8')
    (run / 'result.txt').write_text('\n'.join([
        'PASS', 'PASS S2 probe: a stock unit moves in the editor simulation: came 2 tiles closer', 'PASS S2 open flat test area for straight moves: leg 20',
        "PASS S2 every planned kind placed through the author's editor entry: measured: 2 stock Crossbowman, 1 Vanguard",
        'PASS S2 [byzantine:vanguard] Vanguard (shield shape 0) u31: pace target: within 10%', 'PASS S2 every planned move leg run: 8 of 8 legs run',
        'PASS S2 [byzantine:vanguard]: travel measured: Vanguard (shield shape 0) u31 8 clean legs of 8', 'PASS S2 every expected Byzantine kind measured: all 1 expected keys measured',
        'END PASS (7 PASS, 0 FAIL, 0 SKIP of which 0 required)']) + '\n', encoding='utf-8')
    write_jsonl(run / 'result.jsonl', [
        {'type': 'run', 'scenario': 'S2'},
        {'type': 's2_probe', 'moved': True, 'route': 'tribe', 'progress_tiles': 2, 'progress_ticks': 20, 'attempts': 1},
        s2_unit_row('Crossbowman', 1, None, 'CHIMP_TYPE_XBOWMAN', 8, 8, 8, 0.125, 0.125, 'PASS'),
        s2_unit_row('Vanguard (shield shape 0)', 31, 'byzantine:vanguard', 'CHIMP_TYPE_BEDOUIN_SKIRMISHER', 8, 8, 8, 0.125, 0.125, 'PASS', target_ref='Crossbowman', target_ratio=1.0, target_confirmed=True, target_measured=1.0),
        {'type': 's2_coverage', 'legs_planned': 8, 'legs_run': 8, 'legs_why': None, 'not_measured': ''},
        {'type': 'end', 'status': 'PASS'},
    ])
    (run / 'bzstat.log').write_text('', encoding='utf-8')
    summarize.main([str(run)])
    text = (run / 'summary.md').read_text(encoding='utf-8')
    check('S2 PASS fixture: verdict PASS, not flagged', '**OVERALL PASS**\n' in text and 'measured no Byzantine unit' not in text)
    check('S2 PASS fixture: legs run 8 of 8, confirmed target shown, no contradiction section',
          'Legs run: 8 of 8\n' in text and '| x1.000 Crossbowman (measured x1.000) |' in text and 'contradictions' not in text and 'Expected Byzantine keys not measured' not in text)


if __name__ == '__main__':
    sys.exit(main())
