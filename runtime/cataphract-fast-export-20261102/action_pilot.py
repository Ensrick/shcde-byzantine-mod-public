"""Explicit capability for one isolated1..4-phase FAST bank pilot; no bulk mode.

The existing supervisor still owns Job/START/affinity/resource monitoring. Its
default bank-argument refusal changes only for this exact validated capability.
No command here installs art, opens the desktop or qualifies rendering quality.
"""
import argparse
import ast
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import resource_safety
assert Path(resource_safety.__file__).resolve()==HERE/'resource_safety.py'
ROOT=HERE.parents[1]
WORK=ROOT/'_work/cataphract-fast-export-20261102'
NATIVE=ROOT/'_work/cataphract-full-variants-20261028'
PILOT_BANKS=NATIVE/'fast_pilot_banks'
PILOT_SCRATCH=NATIVE/'fast_pilot_scratch'
WORKER=HERE/'action_export.py'
MAX_JOB_BYTES=21*2**28  #5.25GiB, including owned shadow descendants.


def need(ok,message):
    if not ok:raise ValueError(message)


def committed(path,source_ref):
    raw=path.read_bytes();relative=path.relative_to(ROOT).as_posix()
    canonical=subprocess.check_output(['git','-C',str(ROOT),'show',source_ref+':'+relative],
        creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),timeout=20)
    need(raw.replace(b'\r\n',b'\n')==canonical,'Uncommitted finite pilot source: '+relative)
    return dict(path=str(path),source_ref=source_ref,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def state(path):
    value=path.stat()
    return dict(bytes=value.st_size,mtime_ns=value.st_mtime_ns,inode=value.st_ino,device=value.st_dev,links=value.st_nlink)


class FiniteBankCapability:
    """Canonical worker args and read-only admission proof, rechecked pre-START."""
    def __init__(self,run_root,*,bank,out,scratch,cache,dll,build_manifest,python,source_ref,action,max_phases,
                 prefix_copy_manifest=None,verify_source=committed,action_readback=False):
        need(type(source_ref) is str and re.fullmatch('[0-9a-f]{40}',source_ref),'Full committed source reference required')
        need(type(max_phases) is int and 1<=max_phases<=4,'Only an explicit1..4-phase pilot is permitted')
        need(type(action_readback) is bool and (not action_readback or action=='lance_walk'),
             'Opt-in action readback is restricted to the existing finite lance_walk gate')
        self.action_readback=action_readback
        self.run=Path(run_root).resolve();self.source_ref=source_ref
        self.paths={name:Path(value).resolve() for name,value in dict(bank=bank,out=out,scratch=scratch,
            cache=cache,dll=dll,build_manifest=build_manifest,python=python).items()}
        self.action,self.maximum,self.verify_source=action,max_phases,verify_source
        self.copy_manifest=Path(prefix_copy_manifest).resolve() if prefix_copy_manifest is not None else None
        self._states=None;self._bank_proof=None
        self.args=tuple(value for name in ('bank','out','scratch','cache','dll','build_manifest','python')
                        for value in ('--'+name.replace('_','-'),str(self.paths[name])))
        self.args+=('--source-ref',source_ref,'--action',action,'--max-phases',str(max_phases))
        if self.copy_manifest is not None:self.args+=('--prefix-copy-manifest',str(self.copy_manifest))
        if self.action_readback:self.args+=('--action-readback',)

    def _bank(self,driver,item):
        bank=self.paths['bank']
        need(bank.is_relative_to(PILOT_BANKS) and bank!=PILOT_BANKS,'Explicit isolated fast_pilot_banks destination required')
        if not bank.exists() or (bank.is_dir() and not any(bank.iterdir())):
            need(self.copy_manifest is None,'A copy manifest requires its existing verified destination')
            return dict(mode='fresh',phase_begin=0,phase_end=min(self.maximum,item['phases'])),[]
        need(self.copy_manifest is not None,'An existing pilot bank requires an explicit verified-copy manifest')
        manifest=driver.pinned(driver.pin(self.copy_manifest))
        need(manifest.get('schema')=='cat-fast-verified-prefix-copy/1' and manifest['destination_bank']==str(bank)
             and Path(manifest['source_bank']).resolve()==driver.PROTECTED_BANK
             and manifest['action']==self.action,'Copy capability identity differs from protected source/owned destination')
        done=manifest['phases_done'];need(type(done) is int and 0<done<item['phases'],'Finite incomplete copied checkpoint required')
        source=driver.PROTECTED_BANK/self.action;folder=(bank/self.action).resolve()
        need(folder.parent==bank and set(p.name for p in bank.iterdir())=={self.action},'Only one copied pilot action may be present')
        progress=driver.pinned(manifest['source_progress']);recipe=driver.pinned(manifest['source_recipe'])
        need(progress['producer_commit']==driver.CORE and progress['action']==self.action and progress['phases_done']==done
             and recipe['producer_commit']==driver.CORE and recipe['action']==item,'Original copied action/frame identity changed')
        need((folder/'progress.json').read_bytes()==Path(manifest['source_progress']['path']).read_bytes()
             and (folder/'recipe.json').read_bytes()==Path(manifest['source_recipe']['path']).read_bytes(),
             'Copied recipe/progress must retain exact original bytes')
        keys=tuple(manifest['prefixes']);need(len(keys)==len(set(keys))==80,'All80 copied native streams required')
        allowed={'recipe.json','progress.json'}|{key+suffix for key in keys for suffix in ('.bin.partial','.idx.partial')}
        need({p.name for p in folder.iterdir()}==allowed,'Copied pilot file domain is incomplete or contains unrelated files')
        driver.prefix_state(folder,keys,done*8,expected=manifest['prefixes'],strict=True)
        driver.prefix_state(source,keys,done*8,expected=manifest['prefixes'])
        files=[self.copy_manifest,folder/'recipe.json',folder/'progress.json',source/'recipe.json',source/'progress.json']
        for key in keys:
            data,index=folder/(key+'.bin.partial'),folder/(key+'.idx.partial')
            with data.open('rb') as payload,index.open('rb') as table:
                for slot in range(done*8):
                    row=table.read(44);offset,length=struct.unpack('<qI',row[:12]);packet=payload.read(length)
                    need(len(packet)==length and hashlib.sha256(packet).digest()==row[12:]
                         and packet[:4]==(b'CSH1' if key.startswith('shadow_') else b'CLY1'),
                         'Copied native packet digest or magic changed')
            files.extend((data,index,source/(key+'.bin.partial'),source/(key+'.idx.partial')))
        return dict(mode='verified-separate-copy',manifest=driver.pin(self.copy_manifest),phase_begin=done,
                    phase_end=min(done+self.maximum,item['phases']),file_domain=sorted(allowed)),files

    def validate(self,run_root,worker,args,budget,timeout):
        resource_safety.require_released_hold()
        need(Path(run_root).resolve()==self.run and Path(worker).resolve()==WORKER and tuple(args)==self.args,
             'Finite capability authorizes only its exact action_export worker and canonical arguments')
        need(type(budget) is int and 0<budget<=MAX_JOB_BYTES and type(timeout) in (int,float)
             and math.isfinite(timeout) and 0<timeout<=600,'Finite bank pilot requires<=5.25GiB and<=600seconds')
        need(all(path.resolve()==path for path in self.paths.values()),'Finite-pilot input/output paths changed resolution')
        sources=[self.verify_source(path,self.source_ref) for path in
                 (HERE/'action_pilot.py',WORKER,HERE/'supervise.py',HERE/'resource_safety.py',HERE/'shadow_service.py',
                  HERE/'material_probe.py',HERE/'hybrid_batch_probe.py')]
        if self.action_readback:
            sources.extend(self.verify_source(HERE/name,self.source_ref) for name in (
                'action_export_readback.py','action_readback.py','pool_readback.py','cycles_readback.py',
                'image_residency.py','view_probe.py','phase_export.py'))
        import action_export as driver  #stdlib-only; no actor, NumPy or Blender import.
        catalog_path=driver.FROZEN/'inputs.json';sources.append(self.verify_source(catalog_path,self.source_ref))
        need(self.action in driver.COUNTS,'Exact frozen action name required')
        item=driver.catalog_action(driver.read(catalog_path),self.action)
        out,scratch,cache,dll,manifest,python=(self.paths[k] for k in ('out','scratch','cache','dll','build_manifest','python'))
        need(self.run.is_relative_to(WORK) and self.run!=WORK and out.is_relative_to(self.run) and out!=self.run
             and not out.exists(),'Fresh worker output inside its owned pilot run required')
        driver.validate_scratch(scratch,self.paths['bank'])
        need(scratch.is_relative_to(PILOT_SCRATCH) and scratch!=PILOT_SCRATCH,'Dedicated fresh pilot scratch required')
        need(cache.is_file() and cache.is_relative_to(WORK/'prepared') and 0<cache.stat().st_size<=32*1024**2,
             'Existing bounded verified-preparation cache path required')
        from shadow_service import verify_build
        build=verify_build(dll,manifest)
        export=driver.FROZEN/'export_action.py';sources.append(self.verify_source(export,self.source_ref))
        assignment=next(n for n in ast.parse(export.read_bytes()).body if isinstance(n,ast.Assign)
                        and any(isinstance(t,ast.Name) and t.id=='PYTHON' for t in n.targets))
        need(python.is_file() and python==Path(ast.literal_eval(assignment.value)).resolve(),
             'The frozen shadow Python executable is required')
        if self._states is None:
            proof,files=self._bank(driver,item)
            files.extend((cache,dll,manifest,python))
            self._states={str(path):state(path) for path in files};self._bank_proof=proof
        else:
            need(all(state(Path(path))==before for path,before in self._states.items()),
                 'Admitted finite-pilot inputs changed before START')
            if self._bank_proof['mode']=='fresh':
                bank=self.paths['bank'];need(not bank.exists() or (bank.is_dir() and not any(bank.iterdir())),
                                            'Fresh pilot destination changed before START')
            else:
                need(set(p.name for p in self.paths['bank'].iterdir())=={self.action}
                     and {p.name for p in (self.paths['bank']/self.action).iterdir()}==set(self._bank_proof['file_domain']),
                     'Copied pilot bank ownership/domain changed before START')
        body=dict(schema='cat-finite-bank-capability/1',source_ref=self.source_ref,sources=sources,
            worker=str(WORKER),args=list(self.args),bank=str(self.paths['bank']),action=self.action,
            max_phases=self.maximum,bank_proof=self._bank_proof,hardJobCommitLimitBytes=budget,
            source_frames=item['frames'][self._bank_proof['phase_begin']:self._bank_proof['phase_end']],
            timeoutSeconds=timeout,native_build=[value.hex() for value in build],
            quality_equivalence_verified=False,full45minute_qualified=False,installed=False)
        body['sha256']=hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        return body


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('run-root','bank','out','scratch','cache','dll','build-manifest','python'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--source-ref',required=True);parser.add_argument('--action',required=True)
    parser.add_argument('--max-phases',type=int,choices=range(1,5),required=True)
    parser.add_argument('--prefix-copy-manifest',type=Path)
    parser.add_argument('--action-readback',action='store_true')
    parser.add_argument('--job-gib',type=float,default=5.25);parser.add_argument('--timeout',type=float,default=600.)
    args=parser.parse_args(argv)
    resource_safety.require_released_hold()
    from supervise import PilotSupervisor
    options={name:getattr(args,name) for name in ('bank','out','scratch','cache','dll','build_manifest','python',
                'source_ref','action','max_phases','prefix_copy_manifest','action_readback')}
    capability=FiniteBankCapability(args.run_root,**options)
    result=PilotSupervisor(args.run_root,WORKER,capability.args,job_gib=args.job_gib,timeout=args.timeout,
                           bank_capability=capability).run_pilot()
    print(json.dumps(dict(state=result['state'],reason=result['reason'],bankWriter=result['bankWriter'])))
    return 0 if result['state']=='EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED' else 1


if __name__=='__main__':
    # Canonical import keeps the exact capability class identity when this file
    # is invoked as a script rather than imported by the shared supervisor.
    from action_pilot import main as canonical_main
    raise SystemExit(canonical_main())
