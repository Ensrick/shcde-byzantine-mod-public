"""Old production source RED/new case-local GREEN; controlled kernel fixtures.

This exercises the actual monitor code but simulates the timing of image-query
denial and original-handle signal. It is not a native future-job lifecycle pass.
"""
import importlib.util, json, hashlib, subprocess, sys
from pathlib import Path
OWN=Path(__file__).resolve().parent; REPO=OWN.parents[6]
OLD=REPO/'art/lord/varangian_base/remaining_actions_r39/signature_memory/owned_exit_v1/owned_process.py'
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path); module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module
original=load('terminal_original',OLD);candidate=load('terminal_candidate',OWN/'owned_process.py')
class Clock:
    t=0.
    def __call__(self):return self.t
class Child:
    pid=41;_handle=100
    def __init__(self,clock,delay=.15,code=0):
        self.clock=clock;self.delay=delay;self.code=code;self.killed=False;self.wait_code=None
    def poll(self):return self.code if self.killed or self.clock.t>=self.delay else None
    def wait(self,timeout=None):
        if self.poll() is None:
            self.clock.t+=timeout or 0.
            if self.poll() is None:raise subprocess.TimeoutExpired('controlled child',timeout)
        return self.code if self.wait_code is None else self.wait_code
    def kill(self):self.killed=True;self.code=73
class Api:
    def __init__(self,module,child,error_call=2,operation='QueryFullProcessImageNameW original Popen handle',winerror=5):
        self.module=module;self.child=child;self.calls=0;self.error_call=error_call;self.operation=operation;self.winerror=winerror
        self.available=6.;self.handles=[];self.exit_proof_failure=False
    def identity(self,handle):
        self.handles.append(handle);assert handle==100;self.calls+=1
        if self.calls>=self.error_call:
            error=PermissionError(13,self.operation);error.winerror=self.winerror;raise error
        return self.module.Identity(41,'C:/Apps/Blender/blender.exe',110)
    def exited_code(self,handle):
        self.handles.append(handle);assert handle==100
        if self.exit_proof_failure:raise OSError('controlled original-handle proof failure')
        return self.child.poll()
    def now(self):return 120
    def priority(self,handle):assert handle==100;return 0x4000
    def ram(self):return self.available
    def memory(self,handle):return dict(working_set_bytes=10,private_bytes=11,peak_working_set_bytes=12)
def run(module,child,api,clock,outcome,cap=600):
    return module.monitor_owned(lambda:child,api,'C:/Apps/Blender/blender.exe',100,
        lambda value:None,lambda row:None,wall_seconds=cap,reserve_gib=2,poll_seconds=.5,clock=clock,outcome=outcome)
def main():
    results=[]
    for name,module,changes,expected in [
        ('Old pre-signal teardown RED',original,{},'PermissionError'),
        ('New same-handle signal after150ms GREEN',candidate,{},None),
        ('Persistent denied live child refuses after500ms',candidate,{'delay':2.},'PermissionError'),
        ('No verified initial identity refuses',candidate,{'error_call':1},'PermissionError'),
        ('Other query operation refuses',candidate,{'operation':'GetProcessTimes original Popen handle'},'PermissionError'),
        ('Other native error refuses',candidate,{'winerror':6},'PermissionError'),
        ('Original-handle signal proof failure refuses',candidate,{'exit_proof_failure':True},'OSError'),
        ('RAM reserve enforced during grace',candidate,{'available':1.9},'ValueError'),
        ('Original wall cap enforced during grace',candidate,{'cap':.1},'ValueError'),
        ('Signaled code differs from Popen wait refuses',candidate,{'wait_code':7},'ValueError'),
        ('Nonzero original exit retained for caller refusal',candidate,{'code':7},'CALLER_NONZERO'),
    ]:
        clock=Clock();child=Child(clock,changes.get('delay',.15),changes.get('code',0));api=Api(module,child,
            error_call=changes.get('error_call',2),operation=changes.get('operation','QueryFullProcessImageNameW original Popen handle'),winerror=changes.get('winerror',5))
        api.available=changes.get('available',6.);api.exit_proof_failure=changes.get('exit_proof_failure',False);child.wait_code=changes.get('wait_code')
        outcome={};caught=None
        try:
            result=run(module,child,api,clock,outcome,changes.get('cap',600))
            if expected=='CALLER_NONZERO':
                assert result['exit_code']==7
                try:module.require(result['exit_code']==0,'Actual owned child did not exit zero')
                except ValueError:caught='CALLER_NONZERO'
            else:
                assert result['exit_code']==0 and not child.killed and result['terminal_identity_query_after_exit']['original_handle_signaled']
                assert result['terminal_pre_signal_grace']['elapsed_seconds']<=.5
                assert result['minimum_available_ram_gib_observed']==api.available
        except (PermissionError,ValueError,OSError) as error:caught=type(error).__name__
        assert caught==expected,(name,caught,expected)
        if expected not in (None,'CALLER_NONZERO') and child.poll() is None:raise AssertionError('Owned child left live')
        assert set(api.handles)=={100},'Any PID/foreign-handle reattachment'
        if name.startswith('Persistent'):assert .5<=clock.t<.501 and child.killed
        if name.startswith('Persistent') or name.startswith('RAM reserve'):
            assert outcome['terminal_pre_signal_grace']['ram_observations'], 'Partial grace observations lost on refusal'
            assert outcome['minimum_available_ram_gib_observed']==api.available
        results.append(dict(name=name,status='PASS scoped expected outcome',expected=expected,elapsed_seconds=clock.t,owned_child_killed=child.killed))
    sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
    assert sha(OLD)=='a78840b8320a0c9d7f440261f03bd32e87dce81955f20b1d76a87457693483af'
    receipt=dict(status='PASS11 controlled timing/boundary cases; no native future-job proof',original_monitor_sha256=sha(OLD),candidate_monitor_sha256=sha(OWN/'owned_process.py'),
        test_recipe_sha256=sha(__file__),results=results,limitations='Actual old/new monitor functions with controlled kernel/Popen timing only. No Blender/native render. Original G59 remains refused/nativeexitunknown; this helper is case-local and not yet used in a production launch.')
    target=Path(sys.argv[1]);target.write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8');print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
