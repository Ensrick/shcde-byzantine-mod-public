"""Qualified one-action continuation, preserving frozen826 per-stream checkpoints."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
FROZEN=ROOT/'art/cataphract/production/full_variants_20261028'
sys.path.insert(0,str(HERE))
sys.path.insert(0,str(FROZEN))
import reference
import continue_bank as control
from export_action import Writer,Shadow


def emit_phase_legacy(capture,writers,shadow,groups,shadows,phase,frame):
    """One complete frozen packet checkpoint; no publication until all80 agree."""
    capture.snapshot(frame)
    for group in groups:
        capture.prepare_group(group)
        for face in range(8):
            slot=control.slot_for(phase,face)
            rendered=capture.batch(group,face)
            for key,(packet,_,_) in rendered.items(): writers[key].add(slot,packet)
            rendered.clear();capture.rows.clear()
        capture.release_group()
    for face in range(8):
        for key,native in shadows.items(): writers[key].add(control.slot_for(phase,face),shadow.packet(capture,native,face))
    for writer in writers.values(): writer.flush()
    return control.checkpoint_after(phase,{key:writer.count for key,writer in writers.items()})


def emit_phase(capture,writers,shadow,groups,shadows,phase,frame):
    """Exact frozen face/group order, followed by all80-stream checkpoint check."""
    capture.snapshot(frame)
    for face in range(8):
        slot=control.slot_for(phase,face)
        for group in groups:
            rendered=capture.batch(group,face)
            for key,(packet,_,_) in rendered.items(): writers[key].add(slot,packet)
            rendered.clear();capture.rows.clear()
        for key,native in shadows.items(): writers[key].add(slot,shadow.packet(capture,native,face))
    for writer in writers.values(): writer.flush()
    return control.checkpoint_after(phase,{key:writer.count for key,writer in writers.items()})


def main():
    parser=argparse.ArgumentParser()
    for name in ['bank','run-root','attempt-root','action','source-ref','qualification','qualification-sha256']:
        parser.add_argument('--'+name,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    quality=control.qualified(args.qualification,args.qualification_sha256)
    sources=control.source_pins(args.source_ref)
    bank,run,attempt=Path(args.bank).resolve(),Path(args.run_root).resolve(),Path(args.attempt_root).resolve()
    assert bank.is_relative_to(control.WORK) and run.is_relative_to(control.RUNS) and run != control.RUNS and run.name.startswith('full_run') and not run.is_relative_to(bank)
    assert attempt.is_relative_to(run) and attempt.exists() and (bank/'STOP').is_file()
    owner=reference.read(bank/'LOW_MEMORY_WRITER_LOCK.json')
    assert owner['run']==str(run) and owner['source_ref']==args.source_ref
    item=next(v for v in reference.read(FROZEN/'inputs.json')['actions'] if v['action']==args.action)
    folder=bank/args.action; folder.mkdir(exist_ok=True)
    assert not (folder/'receipt.json').exists(),'Retain closed actions; do not rebuild them'
    recipe=dict(producer_commit=control.CORE,recipe_sha256={p.name:reference.sha(p) for p in FROZEN.glob('*.py')},input_catalog_sha256=reference.sha(FROZEN/'inputs.json'),action=item)
    reference.frozen_sources(recipe)
    if (folder/'recipe.json').exists(): assert reference.read(folder/'recipe.json')==recipe,'Cannot change a partial frozen recipe'
    else: control.save(folder/'recipe.json',recipe,exclusive=True)
    progress=reference.read(folder/'progress.json') if (folder/'progress.json').exists() else None
    if progress: assert progress['producer_commit']==control.CORE and progress['action']==args.action
    done=progress['phases_done'] if progress else 0
    assert 0<=done<item['phases']
    assert item['phases']==len(item['frames'])
    # qualified() admits schema2/3 to the same selected cache-only implementation.
    legacy=quality['schema']=='cat-low-memory-native-qualification/1'
    implementation='one-group-clean-packed-cache-eviction-v1' if legacy else control.IMPLEMENTATION
    ledger=dict(schema='cat-low-memory-action-attempt/1',core=control.CORE,source_ref=args.source_ref,source_files=sources,native_qualification=control.pin(args.qualification),action=args.action,phase_begin=done,started=time.time(),implementation=implementation,loop_order='group-then-eight-facings' if legacy else 'phase-then-face-then-group',per_stream_slot='phase*8+face',frozen_recipe=control.pin(folder/'recipe.json'),release_gate_integration_pending=True,**control.qualification_metadata(quality))
    control.save(attempt/'POLICY.json',ledger,exclusive=True)
    module=importlib.util.spec_from_file_location('cat_low_memory_full_capture',HERE/('capture.py' if legacy else 'cache_capture.py'));candidate=importlib.util.module_from_spec(module);module.loader.exec_module(candidate)
    extra,shadows={},{}
    for style in ['lamellar','scale']:
        for shape,shield in [('almond_kite','almond_kite/chevrons_white'),('sentinel_round',None),('long_kite','long_kite/chevrons_white')]:
            key='shadow_'+style+'_'+shape
            if shield: extra[key]=dict(style=style,shield=shield)
            shadows[key]=key if shield else 'core_'+style+'_steel'
    capture=None;writers={};shadow=None;timings=[];start=time.monotonic();success=False
    try:
        capture=candidate.LowMemoryCapture(item,attempt/'temporary',extra=extra,mask_mode='native')
        keys=[k for k in capture.cases if not k.startswith('shadow_')]
        groups=control.component_groups(keys)
        # Frozen Writer verifies retained index/packet bytes before trimming only
        # the uncheckpointed generated tail. No retained phase is reset or copied.
        for key in keys+list(shadows): writers[key]=Writer(folder,key,done*8)
        assert len(writers)==80
        control.save(attempt/'RESUME_TAILS.json',dict(recipe=recipe,tails=[w.tail for w in writers.values()]),exclusive=True)
        shadow=Shadow(attempt)
        for phase in range(done,len(item['frames'])):
            began=time.monotonic()
            complete=(emit_phase_legacy if legacy else emit_phase)(capture,writers,shadow,groups,shadows,phase,item['frames'][phase])
            timings.append(dict(phase=phase,seconds=time.monotonic()-began))
            control.save(folder/'progress.json',dict(complete=False,action=args.action,phases_done=complete,phases_total=item['phases'],bytes=sum(w.path.stat().st_size+w.index.stat().st_size for w in writers.values()),elapsed_seconds=time.monotonic()-start,last_phase_seconds=timings[-1]['seconds'],producer_commit=control.CORE,execution_policy=control.pin(attempt/'POLICY.json')))
            ledger.update(phase_end=complete,diagnostics=capture.diagnostics(),phase_seconds=timings)
            control.save(attempt/'POLICY_PROGRESS.json',ledger)
            print('## CAT low-memory bank',args.action,complete,'/',item['phases'],'phase_seconds',round(timings[-1]['seconds'],2),flush=True)
        guard=capture.verify()
        banks=[writer.finish(item['phases']*8) for writer in writers.values()]
        ledger.update(phase_end=item['phases'],finished=time.time(),source_guard=guard,phase_seconds=timings,status='CLOSED_NATIVE_LOW_MEMORY_ACTION_NOT_INSTALLED')
        control.save(attempt/'POLICY_CLOSED.json',ledger,exclusive=True)
        receipt=dict(guard,status='CLOSED_NATIVE_LOW_MEMORY_ACTION_NOT_INSTALLED',partial=False,producer=recipe,banks=banks,slots=item['phases']*8,phases=item['phases'],phase_seconds=[row['seconds'] for row in timings],execution_policy=control.pin(attempt/'POLICY_CLOSED.json'),native_qualification=control.pin(args.qualification),release_gate_integration_pending=True,team_source='Unchanged frozen native shader AOV',shadow_source='Unchanged frozen Shadow.packet')
        control.save(folder/'receipt.json',receipt,exclusive=True)
        control.save(folder/'progress.json',dict(complete=True,action=args.action,phases_done=item['phases'],producer_commit=control.CORE,execution_policy=control.pin(attempt/'POLICY_CLOSED.json')))
        success=True
    finally:
        cleaned=False
        try:
            for writer in writers.values():
                if not writer.data.closed: writer.close()
            if shadow is not None: shadow.close()
            cleaned=True
        finally:
            control.save(attempt/'DRIVER_END.json',dict(success=success and cleaned,phase_begin=done,phase_end=reference.read(folder/'progress.json')['phases_done'] if (folder/'progress.json').exists() else done,source_ref=args.source_ref,qualification=control.pin(args.qualification),seconds=time.monotonic()-start),exclusive=True)


if __name__=='__main__':
    main()
