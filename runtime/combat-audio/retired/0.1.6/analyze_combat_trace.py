"""Summarize complete diagnostic JSONL. Reads files only; never starts/controls the game."""
import argparse
from collections import Counter, defaultdict
import json
import re
from pathlib import Path


def analyze(rows):
    kinds = Counter(r['kind'] for r in rows)
    finals = [r for r in rows if r['kind'] == 'audio_final']
    clips = defaultdict(lambda: dict(count=0, banks=Counter(), hashes=set(), max_repeat_run=0, same_clip_overlaps=0, exact_shield_origins=0, unattributed=0))
    pre = {r['seq']: r for r in rows if r['kind'] == 'melee_pre'}
    matchups = Counter((r.get('attackerIdentity', 'unknown'), r.get('victimIdentity', 'unknown'), r.get('reason', 'unknown')) for r in pre.values())
    shield = Counter(r['reason'] for r in rows if r['kind'] == 'shield_decision')
    for r in finals:
        c = clips[r['clip']]
        c['count'] += 1
        c['banks'][str(r.get('bank'))] += 1
        c['hashes'].add(r.get('pcm'))
        c['max_repeat_run'] = max(c['max_repeat_run'], r.get('repeatRun', 0))
        c['same_clip_overlaps'] += r.get('sameClipNominalOverlaps', 0) > 0
        if (r.get('origin') or '').startswith('shield:'):
            c['exact_shield_origins'] += 1
        else:
            c['unattributed'] += 1
    for c in clips.values():
        c['banks'] = dict(c['banks'])
        c['hashes'] = sorted(str(h) for h in c['hashes'])
    pcm_groups = defaultdict(set)
    for r in finals:
        if (r.get('pcm') or '').startswith('float32:'):
            pcm_groups[r['pcm']].add(r['clip'])
    results = [r for r in rows if r['kind'] == 'sfx_result']
    orphaned = []
    for r in finals:
        origin = r.get('origin') or ''
        if origin.startswith('shield:'):
            match = re.search(r'melee=(\d+)', origin)
            if not match or int(match[1]) not in pre:
                orphaned.append(r)
    return dict(events=dict(kinds), final_dispatches=len(finals),
                final_hook_armed=kinds['final_hook_armed'] > 0, clean_trace_end=kinds['trace_end'] > 0,
                clips=dict(sorted(clips.items(), key=lambda item: -item[1]['count'])),
                shared_pcm_clip_names={pcm: sorted(names) for pcm, names in pcm_groups.items() if len(names) > 1},
                matchups=[dict(attacker=a, defender=d, reason=reason, events=count) for (a, d, reason), count in matchups.most_common()],
                shield_decisions=dict(shield), requests_without_final=sum(r.get('finalCalls') == 0 for r in results),
                requests_with_multiple_final_calls=[r for r in results if r.get('finalCalls', 0) > 1],
                final_without_sfx_request=sum(r.get('request') is None for r in finals),
                unexpected_custom_shield_clips=[r for r in finals if r.get('matchesExpectedCustom') is False],
                shield_origins_missing_pre=orphaned,
                loss_reports=[r for r in rows if r['kind'] in ('summary', 'trace_end') and (r.get('dropped', 0) or r.get('writerError'))],
                diagnostic_errors=[r for r in rows if r['kind'] == 'diagnostic_error'],
                limits='Final dispatch is not speaker output. Nominal overlaps use clip duration, not channel lifetime. Native sounds have exact bank/request links; no unit association inferred from timing alone.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('trace', type=Path)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    rows = []
    partial = 0
    for line in args.trace.read_text(encoding='utf-8-sig').splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            partial += 1
    report = analyze(rows)
    report['incomplete_or_malformed_lines'] = partial
    body = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        args.out.write_text(body + '\n', encoding='utf-8')
    print(body)
