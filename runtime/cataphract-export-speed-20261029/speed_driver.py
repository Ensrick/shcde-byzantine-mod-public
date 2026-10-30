"""One action through frozen Writer/Shadow/emit_phase and a qualified adapter."""
import argparse
import importlib.util
from pathlib import Path
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import continue_speed as speed
assert Path(speed.__file__).resolve()==HERE/'continue_speed.py'


class BankExporter:
    """Keep the frozen checkpoint boundary; factories are explicit test seams.

    Production selects only the explicit qualified capture and shadow pair.
    Additional adapters require their own source/native proof before selection.
    """
    def __init__(self, args, *, native=None, capture_factory=None, shadow_factory=None):
        self.args, self.native = args, native
        self.capture_factory, self.shadow_factory = capture_factory, shadow_factory

    def run(self):
        control, reference = speed.control, speed.reference
        args=self.args
        base=control.pin(args.qualification)
        quality=speed.qualified_speed(args.speed_qualification,args.speed_qualification_sha256,base,args.source_ref)
        sources=speed.speed_source_pins(args.source_ref,quality['policy'])
        bank,run,attempt=[Path(getattr(args,name)).resolve() for name in ('bank','run_root','attempt_root')]
        speed._need(bank.is_relative_to(control.WORK) and run.is_relative_to(speed.RUNS) and
                    run!=speed.RUNS and not run.is_relative_to(bank) and attempt.is_relative_to(run) and attempt.exists(),
                    'Owned speed run and bank paths required')
        owner=control.read(bank/'LOW_MEMORY_WRITER_LOCK.json')
        speed._need(owner['run']==str(run) and owner['source_ref']==args.source_ref and
                    owner['qualification']==base and owner['speed_qualification']==control.pin(args.speed_qualification) and
                    control.pin(bank/'STOP')==owner['legacy_stop'], 'Exclusive native/speed writer ownership changed')
        speed._need(control.sha(args.qualification)==args.qualification_sha256, 'BaseQ3 pin differs from launch')
        if self.native is None:
            spec=importlib.util.spec_from_file_location('cat_speed_pinned_native_driver',speed.H/'full_driver.py')
            self.native=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.native)
        if self.capture_factory is None:
            capture_name='efficient_capture.py' if quality['policy']['capturePolicy']=='efficient' else 'speed_capture.py'
            spec=importlib.util.spec_from_file_location('cat_speed_qualified_capture',speed.HERE/capture_name)
            module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
            self.capture_factory=module.LowMemoryCapture
        if self.shadow_factory is None:
            if quality['policy'].get('shadowPolicy','original')=='grouped-union':
                spec=importlib.util.spec_from_file_location('cat_speed_qualified_shadow',speed.HERE/'shadow_union.py')
                module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
                self.shadow_factory=module.Shadow
            else:
                self.shadow_factory=self.native.Shadow
        item=next(row for row in reference.read(reference.FROZEN/'inputs.json')['actions'] if row['action']==args.action)
        folder=bank/args.action;folder.mkdir(exist_ok=True)
        speed._need(not (folder/'receipt.json').exists(), 'Retain closed native actions')
        recipe=dict(producer_commit=control.CORE,recipe_sha256={path.name:reference.sha(path) for path in reference.FROZEN.glob('*.py')},
                    input_catalog_sha256=reference.sha(reference.FROZEN/'inputs.json'),action=item)
        reference.frozen_sources(recipe)
        if (folder/'recipe.json').exists():
            speed._need(control.read(folder/'recipe.json')==recipe, 'Partial frozen recipe changed')
        else:
            control.save(folder/'recipe.json',recipe,exclusive=True)
        progress=control.read(folder/'progress.json') if (folder/'progress.json').exists() else None
        if progress:
            speed._need(progress['producer_commit']==control.CORE and progress['action']==args.action, 'Partial native identity changed')
        done=progress['phases_done'] if progress else 0
        speed._need(type(done) is int and 0<=done<item['phases']==len(item['frames']), 'Invalid retained phase checkpoint')
        ledger=dict(schema='cat-low-memory-action-attempt/1',core=control.CORE,source_ref=args.source_ref,
            source_files=control.source_pins(speed.BASE_REF),speed_source_files=sources,native_qualification=base,
            speed_qualification=control.pin(args.speed_qualification),action=args.action,phase_begin=done,started=time.time(),
            implementation=quality['implementation'],loop_order='phase-then-face-then-group',per_stream_slot='phase*8+face',
            frozen_recipe=control.pin(folder/'recipe.json'),release_gate_integration_pending=True,policy=quality['policy'])
        control.save(attempt/'POLICY.json',ledger,exclusive=True)
        extra,shadows={},{}
        for style in ('lamellar','scale'):
            for shape,shield in (('almond_kite','almond_kite/chevrons_white'),('sentinel_round',None),('long_kite','long_kite/chevrons_white')):
                key='shadow_'+style+'_'+shape
                if shield: extra[key]=dict(style=style,shield=shield)
                shadows[key]=key if shield else 'core_'+style+'_steel'
        capture,shadow,writers,timings,success=None,None,{},[],False
        started=time.monotonic()
        try:
            capture=self.capture_factory(item,attempt/'temporary',extra=extra,mask_mode='native')
            speed._need(capture.s.cycles.samples==64 and capture.s.render.threads==2 and
                        capture.out.format.exr_codec==capture.fields.format.exr_codec=='ZIP', 'Frozen render defaults changed')
            capture.out.format.exr_codec=capture.fields.format.exr_codec=quality['policy']['exrCodec']
            keys=[key for key in capture.cases if not key.startswith('shadow_')]
            groups=control.component_groups(keys)
            for key in keys+list(shadows): writers[key]=self.native.Writer(folder,key,done*8)
            speed._need(len(writers)==80, 'All native stream writers required')
            control.save(attempt/'RESUME_TAILS.json',dict(recipe=recipe,tails=[writer.tail for writer in writers.values()]),exclusive=True)
            shadow=self.shadow_factory(attempt)
            for phase in range(done,item['phases']):
                began=time.monotonic()
                complete=self.native.emit_phase(capture,writers,shadow,groups,shadows,phase,item['frames'][phase])
                timings.append(dict(phase=phase,seconds=time.monotonic()-began))
                control.save(folder/'progress.json',dict(complete=False,action=args.action,phases_done=complete,
                    phases_total=item['phases'],bytes=sum(writer.path.stat().st_size+writer.index.stat().st_size for writer in writers.values()),
                    elapsed_seconds=time.monotonic()-started,last_phase_seconds=timings[-1]['seconds'],producer_commit=control.CORE,
                    execution_policy=control.pin(attempt/'POLICY.json'),speed_qualification=control.pin(args.speed_qualification)))
                ledger.update(phase_end=complete,diagnostics=capture.diagnostics(),phase_seconds=timings)
                control.save(attempt/'POLICY_PROGRESS.json',ledger)
                print('## CAT qualified speed bank',args.action,complete,'/',item['phases'],'phase_seconds',round(timings[-1]['seconds'],2),flush=True)
            guard=capture.verify()
            speed._need(guard['original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged'] is True and
                        0<=guard['maximum_snapshot_error_m']<4e-6, 'Native source/pose guard failed')
            speed._need(speed.speed_source_pins(args.source_ref,quality['policy'])==sources and control.pin(bank/'STOP')==owner['legacy_stop'], 'Speed source or legacy STOP changed')
            banks=[writer.finish(item['phases']*8) for writer in writers.values()]
            ledger.update(phase_end=item['phases'],finished=time.time(),source_guard=guard,phase_seconds=timings,
                          status='CLOSED_NATIVE_LOW_MEMORY_ACTION_NOT_INSTALLED')
            control.save(attempt/'POLICY_CLOSED.json',ledger,exclusive=True)
            receipt=dict(guard,status='CLOSED_NATIVE_LOW_MEMORY_ACTION_NOT_INSTALLED',partial=False,producer=recipe,banks=banks,
                slots=item['phases']*8,phases=item['phases'],phase_seconds=[row['seconds'] for row in timings],
                execution_policy=control.pin(attempt/'POLICY_CLOSED.json'),native_qualification=base,
                speed_qualification=control.pin(args.speed_qualification),release_gate_integration_pending=True,
                team_source='Unchanged frozen native shader AOV',
                shadow_source=('Native projected silhouettes via qualified grouped-union adapter' if
                               quality['policy'].get('shadowPolicy','original')=='grouped-union' else 'Unchanged frozen Shadow.packet'))
            control.save(folder/'receipt.json',receipt,exclusive=True)
            control.save(folder/'progress.json',dict(complete=True,action=args.action,phases_done=item['phases'],producer_commit=control.CORE,
                         execution_policy=control.pin(attempt/'POLICY_CLOSED.json'),speed_qualification=control.pin(args.speed_qualification)))
            success=True
        finally:
            errors=[]
            for writer in writers.values():
                try:
                    if not writer.data.closed: writer.close()
                except BaseException as error: errors.append(repr(error))
            if shadow is not None:
                try: shadow.close()
                except BaseException as error: errors.append(repr(error))
            control.save(attempt/'DRIVER_END.json',dict(success=success and not errors,cleanupErrors=errors,phase_begin=done,
                phase_end=control.read(folder/'progress.json')['phases_done'] if (folder/'progress.json').exists() else done,
                source_ref=args.source_ref,qualification=base,speed_qualification=control.pin(args.speed_qualification),
                seconds=time.monotonic()-started),exclusive=True)
            if errors and sys.exc_info()[0] is None: raise RuntimeError('Owned native writer/worker cleanup failed: '+repr(errors))


def main():
    parser=argparse.ArgumentParser()
    for name in ('bank','run-root','attempt-root','action','source-ref','qualification','qualification-sha256',
                 'speed-qualification','speed-qualification-sha256'):
        parser.add_argument('--'+name,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    BankExporter(args).run()


if __name__=='__main__': main()
