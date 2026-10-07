"""Check the compiled selector's temporal trace, then optionally gate release.

Frame coverage alone cannot catch reverse playback or an accelerated recovery.
This gate supplements pixel review; it never grants animation approval.
"""
import argparse, hashlib, json
from pathlib import Path

def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path): return json.loads(Path(path).read_text(encoding='utf-8'))

def validate(contract, trace):
    errors = []
    hz = contract['tick_hz']
    if trace.get('tick_hz') != hz: errors.append('simulation frequency mismatch')
    if not trace.get('selector', '').startswith('compiled '): errors.append('trace must come from compiled runtime selector')
    samples = trace.get('samples', [])
    if not samples: return ['missing complete playback trace']
    groups = []
    for row in samples:
        if not groups or groups[-1][0]['cycle'] != row['cycle']: groups.append([])
        groups[-1].append(row)
    order = contract['order']
    for i, rows in enumerate(groups):
        name = rows[0]['action']
        if name != order[i % len(order)]: errors.append(f'cycle {i}: wrong action order {name}')
        if name not in contract['actions']: errors.append(f'unknown action {name}'); continue
        spec = contract['actions'][name]
        phases = [r['phase'] for r in rows]
        u = [r['source_u'] for r in rows]
        ticks = [r['tick'] for r in rows]
        if any(r['action'] != name for r in rows): errors.append(f'{name}: action changes inside cycle')
        if any(b != a + 1 for a,b in zip(ticks,ticks[1:])): errors.append(f'{name}: skipped simulation ticks')
        if phases != list(range(spec['phases'])): errors.append(f'{name}: missing, repeated or reversed source phases')
        if abs(len(rows)/hz - spec['duration_s']) > 1e-6: errors.append(f'{name}: approved duration changed')
        if len(set(phases))/(len(rows)/hz) < spec['minimum_pose_hz'] - 1e-6: errors.append(f'{name}: too few unique poses per second')
        start,end=spec.get('source_u_start',0),spec.get('source_u_end',1)
        if abs(u[0]-start) > 1e-6 or abs(u[-1]-end) > 1e-6: errors.append(f'{name}: incomplete entry/recovery')
        if any(b <= a for a,b in zip(u,u[1:])): errors.append(f'{name}: source time reverses or stalls')
        if any(abs(v-(start+(end-start)*p/(spec['phases']-1))) > 1e-6 for p,v in zip(phases,u)): errors.append(f'{name}: dropped source interval')
        # This fixture renders pattern zero, facing three, using actual returned slots.
        if any(r['slot'] != spec['first']+r['phase']*8+3 for r in rows): errors.append(f'{name}: selected atlas slot mismatch')
        recorded = next((r for r in trace.get('contracts',[]) if r['action'] == name),{})
        if recorded.get('source_sha256') != spec['source_sha256']: errors.append(f'{name}: approved source mismatch')
    if len(groups) < len(order)*2: errors.append('need two complete cycles including recovery joins')
    if any(b['tick'] != a['tick']+1 for a,b in zip(samples,samples[1:])): errors.append('trace has a gap at an action join')
    return sorted(set(errors))

def assets(contract, root, release=False):
    errors=[]; summaries=[]; source_hashes={}
    facings=set(range(8)) if release else {1,2,3,7}
    banks=range(1,contract['patterns']+1) if release else (1,)
    for bank in banks:
        for name,spec in contract['actions'].items():
            folder=root/f'pattern_{bank}'/'finished'/name
            path=folder/'frames.json'
            if not path.exists(): errors.append(f'missing rendered action: {bank}/{name}'); continue
            manifest=read(path); rows=manifest['frames']
            expected={(phase,facing) for phase in range(1,spec['phases']+1) for facing in facings}
            got={(r['phase'],r['facing']) for r in rows}
            if got != expected or len(rows) != len(expected): errors.append(f'incomplete dense rendered coverage: {bank}/{name}')
            for row in rows:
                if row['source']['sha256'] != spec['source_sha256']: errors.append(f'render source mismatch: {bank}/{name}')
                source=Path(row['source']['source'])
                if source not in source_hashes: source_hashes[source]=sha(source) if source.exists() else None
                if source_hashes[source] != spec['source_sha256']: errors.append(f'protected source changed: {bank}/{name}')
                expected_slot=spec['first']+(row['phase']-1)*8+row['facing']
                if row['slot'] != f'body_archer-{expected_slot}': errors.append(f'rendered slot mismatch: {bank}/{name}')
                if row.get('render_evaluated_pose_error',1) >= 2e-5: errors.append(f'actual render pose unverified: {bank}/{name}')
                for field in ('image','mask'):
                    if not (folder/row[field]).exists(): errors.append(f'missing pixels: {bank}/{name}/{row[field]}')
            summaries.append({'bank':bank,'action':name,'rendered_frames':len(rows),'facings':sorted(facings)})
    return sorted(set(errors)), summaries

def approval_errors(root, trace_path):
    path=root/'playback_approval.json'
    if not path.exists(): return ['author playback approval missing; source-animation approval is separate']
    verdict=read(path); errors=[]
    if verdict.get('status') != 'author_approved_playback' or not verdict.get('author_words'): errors.append('author has not approved playback')
    if verdict.get('trace_sha256') != sha(trace_path): errors.append('approval belongs to a different playback trace')
    outputs=verdict.get('review_outputs',[])
    if not outputs: errors.append('approval has no reviewed media')
    required={'melee_chop_40fps.gif','melee_sweep_40fps.gif','melee_pair_40fps.gif'}
    if not required.issubset({r['file'] for r in outputs}): errors.append('approval must cover both complete attacks and their paired transitions')
    for item in outputs:
        output=root/item['file']
        if not output.exists() or sha(output) != item['sha256']: errors.append('review media changed after approval')
    receipt=root/'review_receipt.json'
    if not receipt.exists(): errors.append('agent complete pixel review missing')
    else:
        review=read(receipt)
        if review.get('trace_sha256') != sha(trace_path): errors.append('pixel review belongs to a different playback trace')
        if review.get('agent_pixel_review') != 'complete_decoded_motion_and_multiview_inspected': errors.append('agent complete pixel review missing')
        if len(review.get('guard_join_checks',[])) != 2 or not all(r['passed'] for r in review['guard_join_checks']): errors.append('guard transitions unchecked')
    return errors

def input_errors(root):
    path=root/'review_inputs.json'
    if not path.exists(): return ['frozen review inputs missing']
    repo=Path(__file__).resolve().parents[1];errors=[]
    for name,record in read(path)['inputs'].items():
        source=Path(name)
        if not source.is_absolute():source=repo/source
        if not source.exists() or sha(source) != record['sha256']:errors.append('frozen review input changed: '+name)
    return errors

def requested_review_errors(root, trace_path):
    """An explicit installation request allows author review in the game.

    This is separate from approving a paired GIF or accepting live gameplay;
    full timing/assets/freeze/agent pixel checks still apply.
    """
    path=root/'in_game_review_authorization.json'
    if not path.exists():return ['explicit author in-game review request missing']
    request=read(path);errors=[]
    if request.get('status')!='author_requested_in_game_review' or not request.get('author_words'):
        errors.append('explicit author in-game review request missing')
    if request.get('trace_sha256')!=sha(trace_path):errors.append('in-game review request bound to stale trace')
    outputs=request.get('review_outputs',[])
    if not {'melee_chop_40fps.gif','melee_sweep_40fps.gif','melee_pair_40fps.gif'}.issubset({r['file'] for r in outputs}):
        errors.append('complete paired agent review outputs missing')
    for item in outputs:
        output=root/item['file']
        if not output.exists() or sha(output)!=item['sha256']:errors.append('agent review media changed after release request binding')
    path=root/'review_receipt.json'
    if not path.exists():errors.append('agent complete pixel review missing')
    else:
        review=read(path)
        if review.get('trace_sha256')!=sha(trace_path):errors.append('pixel review belongs to a different playback trace')
        if review.get('agent_pixel_review')!='complete_decoded_motion_and_multiview_inspected':errors.append('agent complete pixel review missing')
        if len(review.get('guard_join_checks',[]))!=2 or not all(r['passed'] for r in review['guard_join_checks']):errors.append('guard transitions unchecked')
    return errors

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--contract',type=Path,required=True)
    ap.add_argument('--trace',type=Path,required=True); ap.add_argument('--root',type=Path)
    ap.add_argument('--release',action='store_true'); ap.add_argument('--report',type=Path,required=True)
    ap.add_argument('--in-game-review',action='store_true',help='Explicit author request to install for live review; never grants live acceptance')
    args=ap.parse_args(); contract=read(args.contract); errors=validate(contract,read(args.trace)); summaries=[]
    if args.root:
        extra,summaries=assets(contract,args.root,args.release);errors+=extra
        if args.release or (args.root/'review_inputs.json').exists():errors+=input_errors(args.root)
    if args.release:
        if args.root is None: errors.append('release requires full rendered asset bank and author approval')
        else: errors+=(requested_review_errors(args.root,args.trace) if args.in_game_review else approval_errors(args.root,args.trace))
    if args.in_game_review and not args.release:errors.append('in-game review authorization requires full release coverage')
    report={'passed':not errors,'release_requested':args.release,'errors':errors,'assets':summaries,
        'trace_sha256':sha(args.trace),'contract_sha256':sha(args.contract),
        'coverage':'Compiled selector timing, complete forward action order, duration, sampling, source hashes and optional rendered coverage. Pixel quality and live gameplay are separate.',
        'author_review':('Explicit author-requested in-game review; paired/live acceptance pending.' if args.in_game_review else 'Only explicit playback_approval.json can satisfy the release gate.')}
    args.report.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))
    raise SystemExit(0 if not errors else 1)
if __name__=='__main__': main()
