"""Unique actual V4 BODY REVIEW attempts; unchanged protected V2 inputs."""
import argparse
import json
import re
import subprocess
import time
from pathlib import Path
from dispatch_light import available, own_memory, sha, write
from launch_gate_attack_v3 import post_validation_gate

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[4]
WORK = Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions')
NATIVE = Path('D:/CodexArtBackups/lord-varangian/remaining_actions_r39/existing_actions')
BLENDER = Path('C:/Program Files/Blender Foundation/Blender 4.4/blender.exe')
SOURCE = Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend')
V2_FREEZE_SHA = '009e85975f5f7141443c8c514b8c1c5e794aa3025988045110de4774eb95c301'
BODY_FREEZE_SHA = 'b76180b04e5adbd37dec9f4f87ecd583288a10c9439b7c68c0ef7403ce9594cc'


def attempt_paths(action, attempt):
    if action not in ('sweep', 'right_diagonal') or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', attempt):
        raise ValueError('Fixed action and safe unique attempt ID required')
    name = 'native_' + action + '_body_review_v4_' + attempt
    return NATIVE / name, WORK / (name + '.log')


def native_command(action, recipe, output):
    return [str(BLENDER), '--background', '--factory-startup', '-t', '2', '--python-exit-code', '1',
            str(SOURCE), '--python', str(recipe), '--', action, str(output)]


def capture_schedule(count):
    yield ('source',0,240,None)
    for stage in ('prekey','keyed'):
        for index in range(count):
            yield (stage,index,240+index,index/2)
    for frame in (240+count,240+count+29,240+count+119):
        yield ('hold',frame,frame,(count-1)/2)


def check_capture_position(capture, expected):
    actual=(capture['stage'],capture['index'],capture['frame'],capture['source_phase'])
    assert expected is not None and actual==expected, ('Incomplete/wrong actual native capture schedule',actual,expected)


def verified_startup(api, gate_started, record, verify, clock=time.monotonic, sleep=time.sleep):
    while True:
        post_validation_gate(api, gate_started, record, clock, sleep)
        verify()
        # No hash or other slow input work follows this actual launch sample.
        free = api.ram()
        if clock() - gate_started >= 300:
            raise ValueError('Bounded300s startup budget expired after verification; no child launched')
        if free >= 5:
            record['actual_pre_popen_available_bytes'] = int(free * 1024**3)
            return int(free * 1024**3)
        record.setdefault('post_hash_dip_resets', []).append(dict(seconds=clock() - gate_started, available_gib=free))
        # Restart a complete stable interval inside the same overall budget.


def verify_inputs(inputs):
    changed = [path for path, expected in inputs.items() if not Path(path).is_file() or sha(path) != expected]
    if changed:
        raise RuntimeError('Frozen input drift; no unreviewed launch: ' + repr(changed))


def final_metrics(state, trace, read_available=available, hash_trace=sha):
    # Optional metrics must not erase the already determined child lifecycle.
    try:
        state['final_available_bytes']=read_available()
    except Exception as error:
        state['final_resource_read_error']=repr(error)
    try:
        state['memory_trace_sha256']=hash_trace(trace) if trace.exists() else None
    except Exception as error:
        state['final_trace_read_error']=repr(error)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--action', choices=['sweep', 'right_diagonal'], required=True)
    parser.add_argument('--attempt-id', required=True)
    parser.add_argument('--resource-grant', required=True)
    args = parser.parse_args()
    assert args.resource_grant.strip(), 'Explicit root grant required'
    out, log = attempt_paths(args.action, args.attempt_id)
    receipt, trace, recipe = log.with_suffix('.json'), log.with_suffix('.memory.jsonl'), log.with_suffix('.frozen.py')
    assert not any(path.exists() for path in (out, log, receipt, trace, recipe)), 'Unique fresh attempt required; preserve every prior refusal'
    v2_path = OWN / 'ATTACK_DIAGNOSTIC_V2_FREEZE.json'
    assert sha(v2_path) == V2_FREEZE_SHA, 'Frozen V2 input contract changed'
    v2 = json.loads(v2_path.read_text())
    assert len(v2['sha256']) == 45
    inputs = dict(v2['sha256'])
    inputs[str(v2_path)] = V2_FREEZE_SHA
    body_path=OWN/'ATTACK_BODY_REVIEW_V4_FREEZE.json'
    assert sha(body_path)==BODY_FREEZE_SHA,'Reviewed BODY writer contract changed'
    body=json.loads(body_path.read_text(encoding='utf-8-sig'))
    inputs.update(body['sha256']);inputs[str(body_path)]=BODY_FREEZE_SHA
    wrapper_freeze = OWN / 'ATTACK_BODY_DISPATCH_V4_FREEZE.json' 
    wrapper = json.loads(wrapper_freeze.read_text(encoding='utf-8-sig'))
    assert wrapper['v2_freeze_sha256'] == V2_FREEZE_SHA and wrapper['body_freeze_sha256']==BODY_FREEZE_SHA
    inputs.update(wrapper['sha256'])
    inputs[str(wrapper_freeze)] = sha(wrapper_freeze)
    verify_inputs(inputs)
    recipe.write_bytes((OWN / 'build_attack_body_review_v4.py').read_bytes())
    inputs[str(recipe)] = sha(recipe)
    assert inputs[str(recipe)] == inputs[str(OWN / 'build_attack_body_review_v4.py')], 'Launch snapshot differs from reviewed V2 writer'
    verify_inputs(inputs)
    command = native_command(args.action, recipe, out)
    state = dict(status='WAITING bounded sustained startup; no child', action=args.action, attempt_id=args.attempt_id,
                 resource_grant=args.resource_grant, command=command, dependencies=inputs, pid=None, owned_child_closed=True,
                 startup_budget_seconds=300, sustained_launch_gate_seconds=15, launch_floor_bytes=5*1024**3,
                 live_reserve_bytes=2*1024**3, priority='BelowNormal;CREATE_NO_WINDOW', threads=2, bound_seconds=1200,
                 v2_freeze_sha256=V2_FREEZE_SHA,body_freeze_sha256=BODY_FREEZE_SHA,scope='Exact frozen V4 BODY REVIEW derivative; original body/model/anatomy/fist/wrist/grip/critical weapon gates. Arm-armor contacts RED with durable actual pose capture; no production/cloth/export/promotion.')
    write(receipt, state)
    child = None
    reason = None
    started = None
    monitor_error = None
    gate_started = time.monotonic()
    try:
        with log.open('w', encoding='utf-8') as output, trace.open('w', encoding='utf-8') as metrics:
            class MemoryAPI:
                def ram(self):
                    value = available()
                    metrics.write(json.dumps(dict(stage='startup',seconds=time.monotonic()-gate_started,available=value))+'\n')
                    metrics.flush()
                    return value / 1024**3
            launch_free = verified_startup(MemoryAPI(), gate_started, state, lambda: verify_inputs(inputs))
            state.update(status='RUNNING UNACCEPTED frozen V2 diagnostic', launch_free_bytes=launch_free,owned_child_closed=False)
            started = time.monotonic()
            child = subprocess.Popen(command, cwd=REPO, stdout=output, stderr=subprocess.STDOUT,
                                     creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS | subprocess.CREATE_NO_WINDOW)
            state['pid'] = child.pid
            write(receipt, state)
            while child.poll() is None:
                free = available()
                metrics.write(json.dumps(dict(stage='native',seconds=time.monotonic()-started,available=free,child=own_memory(child)))+'\n')
                metrics.flush()
                if free < 2*1024**3:
                    reason = 'Live2GiB reserve fell'
                    break
                if time.monotonic()-started > 1200:
                    reason = 'Owned1200s child bound'
                    break
                time.sleep(.5)
    except BaseException as error:
        monitor_error = repr(error)
        reason = 'RESOURCE REFUSED before child launch' if child is None and isinstance(error, ValueError) else 'Owned startup/native monitor or input failure'
    finally:
        if child is not None and child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=20)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=20)
    state.update(status=reason or ('NATIVE OUTPUT VALIDATION PENDING' if child is not None and child.returncode==0 else 'FAILED native criterion or process'),
                 pid=child.pid if child is not None else None,exit_code=child.returncode if child is not None else None,
                 owned_child_closed=child is None or child.poll() is not None,monitor_error=monitor_error,
                 startup_elapsed_seconds=(started if started is not None else time.monotonic())-gate_started,
                 elapsed_seconds=time.monotonic()-started if started is not None else 0,
                 resource_outcome=reason or 'Owned child exited; contract validation follows')
    final_metrics(state,trace)
    write(receipt,state)
    try:
        verify_inputs(inputs)
    except Exception as error:
        state.update(status='FAILED frozen input drift',changed_input_error=repr(error))
    if state['status']=='NATIVE OUTPUT VALIDATION PENDING':
        try:
            result_path=out/'RESULT.json'
            result=json.loads(result_path.read_text())
            count=177 if args.action=='sweep' else 181
            assert result['diagnostic_preview_only'] and result['production_accepted'] is False
            assert result['source_sha256']==inputs[str(SOURCE)]
            assert result['prekey_samples']==result['keyed_samples']==count
            assert result['range']==[240,240+count-1] and result['fps']==60
            assert sha(result['candidate'])==result['candidate_sha256'] and Path(result['candidate']).resolve().parent==out.resolve()
            assert [row['frame'] for row in result['actual_terminal_holds']]==[240+count,240+count+29,240+count+119]
            with (out/'PHASE_OBSERVATIONS.jsonl').open(encoding='utf-8') as phase_stream:
                assert sum(1 for line in phase_stream if line.strip())==2*count
            capture_index=out/'CAPTURE_INDEX.jsonl'
            assert Path(result['actual_capture_index']).resolve()==capture_index.resolve()
            assert result['actual_capture_index_sha256']==sha(capture_index) and result['actual_capture_count']==2*count+4
            capture_counts={'source':0,'prekey':0,'keyed':0,'hold':0};seen=set();schedule=iter(capture_schedule(count))
            with capture_index.open(encoding='utf-8') as capture_stream:
                for line in capture_stream:
                    capture=json.loads(line);expected=next(schedule,None);check_capture_position(capture,expected);identity=(capture['stage'],capture['index'])
                    assert identity not in seen;seen.add(identity);capture_counts[capture['stage']]+=1
                    assert Path(capture['geometry']).resolve().parent==(out/'actual_pose_capture').resolve()
                    assert Path(capture['joints']).resolve().parent==(out/'actual_pose_capture').resolve()
                    assert sha(capture['geometry'])==capture['geometry_sha256'] and sha(capture['joints'])==capture['joints_sha256']
            assert next(schedule,None) is None,'Missing actual native capture tail'
            assert capture_counts==dict(source=1,prekey=count,keyed=count,hold=3)
            state['actual_capture_counts']=capture_counts
            state.update(status='COMPLETE UNACCEPTED BODY REVIEW V4 actor',result=str(result_path),result_sha256=sha(result_path),candidate=result['candidate'],candidate_sha256=result['candidate_sha256'])
        except Exception as error:
            state.update(status='FAILED native output contract',output_error=repr(error))
    failure=out/'FAILURE.json'
    if failure.exists():
        state['native_failure']=str(failure)
        try:
            state['native_failure_sha256']=sha(failure)
            failed=json.loads(failure.read_text())
            state.update(native_error=failed.get('error'),completed_native_phases=failed.get('completed_native_phases'))
        except Exception as error:
            state.update(status='FAILED incomplete native failure receipt; owned child closed',native_failure_read_error=repr(error))
    write(receipt,state)
    print(json.dumps({key:state.get(key) for key in ('status','attempt_id','pid','owned_child_closed','startup_elapsed_seconds','elapsed_seconds','native_error','completed_native_phases','candidate')}),flush=True)
    if not state['status'].startswith('COMPLETE UNACCEPTED'):
        raise SystemExit(2 if child is None else 1)


if __name__=='__main__':
    main()
