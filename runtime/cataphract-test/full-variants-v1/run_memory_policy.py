"""Frozen core826 supervisor plus a committed, recorded decoded-buffer policy.

Only the exact owned Blender export command gains a bootstrap. Core recipe,
packets, sources, cadence, native guards and every install/game byte are preserved.
"""
from pathlib import Path
import argparse,hashlib,importlib.util,json,os,subprocess,sys,time
H=Path(__file__).resolve().parent;R=H.parents[2];F=R/'art/cataphract/production/full_variants_20261028';W=R/'_work/cataphract-full-variants-20261028'
s=importlib.util.spec_from_file_location('frozen_driver',F/'run_production.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
FILES=['run_memory_policy.py','memory_bootstrap.py','cache_probe_images.py','cache_probe.py']
def admission(path,timeout=120,*,sample=None,clock=None,sleep=None,publish=None,stopped=None):
    """Require stable real system headroom before launch; never change core counters."""
    sample=sample or (lambda:(*b.available(),b.game_running()))
    clock=clock or time.monotonic;sleep=sleep or time.sleep
    publish=publish or (lambda value:b.write(path,value));stopped=stopped or (lambda:False)
    started=clock();good_since=None;minimum_physical=None;minimum_commit=None
    while True:
        now=clock()
        if stopped():raise RuntimeError('Strict admission stopped by request; no renderer launched')
        physical,commit,game=sample()
        minimum_physical=physical if minimum_physical is None else min(minimum_physical,physical)
        minimum_commit=commit if minimum_commit is None else min(minimum_commit,commit)
        eligible=physical>=14*2**30 and commit>=20*2**30 and not game
        if eligible:
            if good_since is None:good_since=now
        else:good_since=None
        state={'state':'WAITING_FOR_STABLE_START_RESERVE','pid':os.getpid(),'observed':time.time(),'physical_bytes':physical,'commit_bytes':commit,'game_running':game,'minimum_physical_bytes':minimum_physical,'minimum_commit_bytes':minimum_commit,'required_physical_GiB':14,'required_commit_GiB':20,'required_stable_seconds':30,'stable_seconds':now-good_since if good_since is not None else 0,'wait_seconds':now-started,'timeout_seconds':timeout,'renderer_launched':False,'original_watchdogs_unchanged':True}
        if good_since is not None and now-good_since>=30:
            state['state']='ADMITTED_TO_UNCHANGED_CORE';publish(state);return state
        if now-started>=timeout:
            state['state']='START_RESERVE_WAIT_EXPIRED_NO_RENDERER';publish(state)
            raise RuntimeError('Strict startup reserve not stable; no renderer launched')
        publish(state);sleep(5)

def admission_controls():
    class Clock:
        def __init__(self):self.t=0
        def now(self):return self.t
        def sleep(self,seconds):self.t+=seconds
    def exercise(case,timeout=60,stop=None):
        c=Clock();rows=[]
        try:
            value=admission(None,timeout,sample=lambda:case(c.t),clock=c.now,sleep=c.sleep,publish=lambda value:rows.append(value),stopped=stop or (lambda:False));return value,rows,None
        except RuntimeError as error:return None,rows,str(error)
    gib=2**30
    value,rows,error=exercise(lambda t:(14*gib,20*gib,False));assert not error and value['wait_seconds']==30
    value,rows,error=exercise(lambda t:((13 if t==10 else 14)*gib,20*gib,False));assert not error and value['wait_seconds']==45
    value,rows,error=exercise(lambda t:(14*gib,20*gib,t<15));assert not error and value['wait_seconds']==45
    value,rows,error=exercise(lambda t:(14*gib,(19 if t<15 else 20)*gib,False));assert not error and value['wait_seconds']==45
    value,rows,error=exercise(lambda t:(12*gib,30*gib,False),timeout=20);assert value is None and 'not stable' in error and rows[-1]['state']=='START_RESERVE_WAIT_EXPIRED_NO_RENDERER'
    value,rows,error=exercise(lambda t:(14*gib,20*gib,False),stop=lambda:True);assert value is None and not rows and 'stopped by request' in error
    print('PASS6 actual admission-function controls with synthetic counters/clock: stable, dip, game, commit, expiry, STOP; no renderer launched')

def transformed(command):
    if not isinstance(command,list) or not command or Path(command[0]).name.lower()!='blender.exe':return False
    try:index=command.index('--python')
    except ValueError:return False
    if index+1>=len(command) or Path(command[index+1]).resolve()!=(F/'export_action.py').resolve():return False
    command[index:index]=['--python',str(H/'memory_bootstrap.py')];return True
def main():
    p=argparse.ArgumentParser();p.add_argument('--ref',required=True);p.add_argument('--policy-ref');p.add_argument('--out',required=True);p.add_argument('--test',action='store_true');a=p.parse_args()
    if a.test:
        c=['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe','--python',str(F/'export_action.py'),'--','--action','mace_walk'];original=c.copy();assert transformed(c) and c.count('--python')==2 and c[-3:]==original[-3:]
        for c in [['python.exe','--python',str(F/'export_action.py')],['blender.exe','--python','other.py'],['blender.exe']]:prior=c.copy();assert not transformed(c) and c==prior
        print('PASS4 exact-command bootstrap/refusal controls; no process launched');admission_controls();return
    if not a.policy_ref:p.error('--policy-ref required')
    a.ref=subprocess.check_output(['git','-C',str(R),'rev-parse',a.ref+'^{commit}']).decode().strip()
    out=Path(a.out).resolve();assert out.is_relative_to(W) and out!=W
    policy_ref=subprocess.check_output(['git','-C',str(R),'rev-parse',a.policy_ref+'^{commit}']).decode().strip();files={};canonical={}
    for name in FILES:
        path=H/name;rel=path.relative_to(R).as_posix();blob=subprocess.check_output(['git','-C',str(R),'show',policy_ref+':'+rel]);assert path.read_bytes().replace(b'\r\n',b'\n')==blob,('Uncommitted policy',name)
        files[rel]=b.sha(path);canonical[rel]=hashlib.sha256(blob).hexdigest()
    base_popen=subprocess.Popen
    class PolicyProcess(base_popen):
        def __init__(self,command,*args,**kwargs):
            self.policy=None;self.sealed=False;self._child_created=False
            if transformed(command):
                assert all(b.sha(R/name)==digest for name,digest in files.items()),'Policy changed during export'
                action=command[command.index('--action')+1];folder=out/action;progress=folder/'progress.json'
                destination=folder/'execution_policies'/('image_'+str(time.time_ns()));destination.mkdir(parents=True,exist_ok=False)
                self.policy={'schema':1,'core_producer':a.ref,'source_commit':policy_ref,'source_files':canonical,'execution_file_hashes':files,'policy':'free-unused-decoded-packed-image-buffers+stable-start-reserve','python_hash_seed':'0','phase_begin':b.read(progress)['phases_done'] if progress.exists() else 0,'started':time.time(),'action':action,'directory':str(destination)}
                b.write(destination/'attempt.json',self.policy)
                env=dict(kwargs.get('env') or os.environ,PYTHONHASHSEED='0',CAT_IMAGE_POLICY_SOURCE=policy_ref,CAT_IMAGE_POLICY_FILES=json.dumps(files),CAT_IMAGE_POLICY_DIRECTORY=str(destination));kwargs['env']=env
            try:
                if self.policy is not None:
                    self.policy['launch_admission']=admission(Path(self.policy['directory'])/'admission.json',stopped=lambda:(out/'STOP').exists())
                    self.policy['launch_requested']=time.time();b.write(Path(self.policy['directory'])/'attempt.json',self.policy)
                    assert all(b.sha(R/name)==digest for name,digest in files.items()),'Policy changed during admission wait'
                super().__init__(command,*args,**kwargs)
                if self.policy is not None:
                    self.policy.update(renderer_pid=self.pid,process_created=time.time());b.write(Path(self.policy['directory'])/'attempt.json',self.policy)
            except BaseException as error:
                if self.policy is not None:
                    self.sealed=True;self.policy.update(finished=time.time(),phase_end=self.policy['phase_begin'],exit_code=None,launch_error=repr(error));b.write(Path(self.policy['directory'])/'attempt.json',self.policy)
                raise
        def wait(self,*args,**kwargs):
            code=super().wait(*args,**kwargs)
            if self.policy is not None and not self.sealed:
                self.sealed=True;value=self.policy;folder=out/value['action'];progress=folder/'progress.json';destination=Path(value['directory']);value.update(finished=time.time(),exit_code=code,phase_end=b.read(progress)['phases_done'] if progress.exists() else value['phase_begin'])
                if (destination/'image_buffer_policy.json').exists():value['buffer_evidence_sha256']=b.sha(destination/'image_buffer_policy.json')
                if (folder/'recipe.json').exists():value['frozen_core_recipe_sha256']=b.sha(folder/'recipe.json')
                b.write(destination/'attempt.json',value)
            return code
    original_argv=sys.argv;subprocess.Popen=PolicyProcess
    try:
        out.mkdir(parents=True,exist_ok=True)
        admission(out/'STRICT_ADMISSION.json',timeout=7200,stopped=lambda:(out/'STOP').exists())
        sys.argv=[str(F/'run_production.py'),'--ref',a.ref,'--out',str(out)];b.main()
    finally:
        subprocess.Popen=base_popen;sys.argv=original_argv
        attempts=[{'path':p.relative_to(out).as_posix(),'sha256':b.sha(p)} for p in sorted(out.glob('*/execution_policies/*/attempt.json'))]
        b.write(out/'execution_policy_ledger.json',{'schema':1,'core_recipe_preserved':True,'attempts':attempts,'not_installed':True})
        if (out/'CLOSED.json').exists():
            closed=b.read(out/'CLOSED.json');closed['execution_policy_ledger']={'path':'execution_policy_ledger.json','sha256':b.sha(out/'execution_policy_ledger.json')};b.write(out/'CLOSED.json',closed)
if __name__=='__main__':main()
