"""Actual caller predicates/CLI/output contracts, controlled data only."""
from pathlib import Path
import copy,json,math
import dispatch_overhead_v12_popen as d

class Clock:
    def __init__(self):self.value=0.
    def now(self):return self.value
    def sleep(self,t):self.value+=t
class API:
    def __init__(self,clock,mode):self.clock=clock;self.mode=mode;self.dip=False
    def ram(self):
        if self.dip:self.dip=False;return 4.9
        return 4.9 if self.mode=='low' or self.mode=='dip' and self.clock.value==10 else 5.2
gate_cases=[]
for mode in ('steady','dip','post-validation-dip','low'):
    clock=Clock();api=API(clock,mode);rows=[];calls=[]
    def validate():
        calls.append(clock.value)
        if mode=='post-validation-dip' and len(calls)==1:api.dip=True
    try:free=d.stable_gate(api,0,rows,validate,clock.now,clock.sleep)
    except RuntimeError:
        assert mode=='low' and clock.value==300 and not calls
    else:
        assert mode!='low' and free>=5 and clock.value>=15
        if mode=='dip':assert clock.value>=25
        if mode=='post-validation-dip':assert len(calls)==2 and clock.value>=30
    gate_cases.append(dict(mode=mode,elapsed=clock.value,post_validation_calls=len(calls)))
expected=[str(d.BLENDER),'--background','--factory-startup',str(d.SOURCE),'--threads','2','--python-exit-code','1','--python','recipe','--','output']
assert d.command(Path('recipe'),Path('output'))==expected
good=dict(owned_child_exited=True,priority_readback='BelowNormal',actual_native_identity={'pid':1,'exe':str(d.BLENDER),'creation_filetime':1},
    native_launches=1,monitor_returned=True,minimum_available_ram_gib_observed=2.3,elapsed_seconds=400,actual_pre_popen_available_gib=5.2,exit_code=1)
assert d.resource_clean(good)  # Resource success is separate from native quality exit1.
cases={'low_RAM':{'minimum_available_ram_gib_observed':1.9},'recorded_termination':{'termination':'reserve'},
 'monitor_error':{'monitor_failure':'failed'},'exception_cleanup':{'exception_cleanup_owned_child_stopped':True},
 'wall_bound':{'elapsed_seconds':600.01},'live_child':{'owned_child_exited':False},'not_returned':{'monitor_returned':False},
 'startup_low':{'actual_pre_popen_available_gib':4.9},'nan_memory':{'minimum_available_ram_gib_observed':math.nan},
 'identity_missing':{'actual_native_identity':None},'extra_child':{'native_launches':2}}
for name,change in cases.items():assert not d.resource_clean({**good,**change}),name

fixture=d.WORK/'popen_dispatch_regression_r1';fixture.mkdir(exist_ok=False)
surface=fixture/'fake_surface.bin';surface.write_bytes(b'controlled fixture, no actual geometry')
provenance=fixture/'fake_provenance.json';d.write(provenance,{'fixture':True})
matrices=fixture/'ACTUAL_PREKEY_MATRICES.json';d.write(matrices,dict(source_sha256=d.SOURCE_SHA,plan_sha256='controlled-plan',rows=[{} for _ in range(181)]))
prekey=dict(source_sha256=d.SOURCE_SHA,plan_sha256='controlled-plan',samples=181,rows=[dict(frame=240+i,source_phase=i*.5) for i in range(181)],
    actual_surfaces=str(surface),actual_surfaces_sha256=d.sha(surface),source_provenance=str(provenance),source_provenance_sha256=d.sha(provenance),
    actual_matrices_sha256=d.sha(matrices),violations=[{'kind':'controlled quality RED'}])
d.write(fixture/'PREKEY.json',prekey);failure=dict(completed_native_phases=181,arm_keys_written=False,native_saved=False);d.write(fixture/'FAILURE.json',failure)
assert d.validate_output(fixture,1).startswith('COMPLETE181 ACTUAL DIAGNOSTIC')
output_cases=[]
for name,change in [('partial',{'samples':15}),('capture_hash',{'actual_surfaces_sha256':'wrong'}),('missing_phase',{'rows':[dict(frame=240,source_phase=0)]*181})]:
    d.write(fixture/'PREKEY.json',{**prekey,**change})
    try:d.validate_output(fixture,1)
    except RuntimeError:output_cases.append(name)
    else:raise AssertionError(name)
d.write(fixture/'PREKEY.json',prekey);d.write(fixture/'FAILURE.json',{**failure,'native_saved':True})
try:d.validate_output(fixture,1)
except RuntimeError:output_cases.append('promoted failed diagnostic')
else:raise AssertionError('Saved failed diagnostic passed')
d.write(fixture/'FAILURE.json',failure)
try:d.validate_output(fixture,0)
except RuntimeError:output_cases.append('wrong diagnostic exit')
else:raise AssertionError('Diagnostic exit0 passed')
d.write(fixture/'PREKEY.json',prekey)
receipt=dict(status='PASS actual caller gates/resource/CLI/output predicates; NO NATIVE TEST',gate_cases=gate_cases,resource_negatives=list(cases),output_negatives=output_cases,
    dispatcher_sha256=d.sha(Path(d.__file__)),monitor_sha256=d.sha(d.MONITOR/'owned_process.py'),
    limitations='Controlled clocks, RAM values and output fixtures. No Windows identity/Popen/Blender/model/game/desktop call. Reused monitor native proof is separate; full181 actual observations remain pending.')
d.write(fixture/'RESULT.json',receipt);print(json.dumps(receipt,indent=2))
