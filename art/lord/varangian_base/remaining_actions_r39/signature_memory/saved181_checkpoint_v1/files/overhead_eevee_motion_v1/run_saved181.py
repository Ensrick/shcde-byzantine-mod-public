"""One explicitly granted saved181 attempt. Never launches on import or auto-retries."""
import argparse
import ast
import ctypes
import datetime
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from ctypes import wintypes
import common_eevee as c
from saved181_contract import clean_resource,completed,prior_owned_closure,tag

OWN=Path(__file__).resolve().parent


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def release_closed_owned_lock(bank,attempt,freeze_sha,candidate_sha):
    lock_path=bank/'AUDIT_LOCK.json'
    if not lock_path.exists():return None
    lock=c.read(lock_path);matches=[]
    for index in range(1,attempt):
        job=bank.parent/(bank.name+'_audit_attempt_'+str(index))
        if (job/'COMPLETED.json').exists() and (job/'STARTED.json').exists():
            record=c.read(job/'COMPLETED.json')
            if record.get('resource_grant')==lock.get('resource_grant'):
                matches.append((job,record,c.read(job/'STARTED.json')))
    c.require(len(matches)==1,'No unique prior retained-child closure receipt for audit lock')
    job,record,started=matches[0]
    prior_owned_closure(lock,record,started,freeze_sha,candidate_sha)
    archived=bank/('AUDIT_LOCK.CLOSED.'+tag(lock['resource_grant'])+'.json')
    c.require(not archived.exists(),'Prior owned lock archive already exists')
    lock_path.rename(archived)
    return dict(prior_attempt=str(job),completed_sha256=c.sha(job/'COMPLETED.json'),
                started_sha256=c.sha(job/'STARTED.json'),archived_lock_sha256=c.sha(archived),
                authority='Prior exact original retained child exit; no PID query/reacquisition')


def main():
    p=argparse.ArgumentParser();p.add_argument('--bank',required=True);p.add_argument('--attempt',type=int,required=True)
    p.add_argument('--expected-freeze-sha256',required=True);p.add_argument('--resource-grant',required=True);a=p.parse_args()
    c.require(os.name=='nt' and a.bank.startswith('overhead_saved181_') and 1<=a.attempt<=100,'Explicit bounded Windows saved-audit case/attempt required')
    bank,spec,freeze=c.verify_bank(a.bank);freeze_sha=c.sha(bank/'FREEZE.json');run=tag(a.resource_grant)
    c.require(freeze_sha==a.expected_freeze_sha256 and spec['overhead_audit_mode']=='private_pending_v22','Exact actual pending audit freeze required')
    c.require(not (bank/('AUDIT_ENTRY.'+run+'.json')).exists() and not (bank/('AUDIT_ONLY.'+run+'.json')).exists() and
              not (bank/('AUDIT_REFUSAL.'+run+'.json')).exists(),'Root grant already used; no automatic retry')
    job=bank.parent/(a.bank+'_audit_attempt_'+str(a.attempt));c.require(not job.exists(),'Attempt outcome must remain immutable');job.mkdir()
    monitor=load('_saved181_owned',freeze['owned_monitor']);gate=load('_saved181_gate',freeze['launch_gate'])
    tree=ast.parse(Path(freeze['affinity_source']).read_text());nodes=[n for n in tree.body if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in ('ProcessMemory','child_resources')]
    c.require(len(nodes)==2,'Original CPU2 affinity definitions missing');env={'ctypes':ctypes,'wintypes':wintypes}
    exec(compile(ast.Module(body=nodes,type_ignores=[]),freeze['affinity_source'],'exec'),env)
    api=monitor.Windows();gate_start=time.monotonic()
    record=dict(status='PRELAUNCH',native_launches=0,resource_grant=a.resource_grant,attempt=a.attempt,
        freeze_sha256=freeze_sha,source_sha256=spec['scene']['sha256'],protected_source_sha256=spec['protected_source_sha256'],
        threads=2,priority='BelowNormal',startup_floor_gib=5.5,live_floor_gib=2,child_wall_seconds=600,
        started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat());code=1
    try:
        record['prior_owned_lock_closure']=release_closed_owned_lock(bank,a.attempt,freeze_sha,spec['scene']['sha256'])
        gate.post_validation_gate(api,gate_start,record)
        c.verify_bank(a.bank);c.require(c.sha(bank/'FREEZE.json')==freeze_sha,'Immutable launch freeze changed')
        gate.post_validation_gate(api,gate_start,record)
        command=[str(c.BLENDER),'--factory-startup','--background',spec['scene']['path'],'--threads','2',
                 '--python-exit-code','1','--python',str(OWN/'audit_native.py'),'--','--bank',a.bank,
                 '--expected-freeze-sha256',freeze_sha,'--resource-grant',a.resource_grant]
        record['command']=command;holder={}
        with (job/'stdout.log').open('xb') as stdout,(job/'stderr.log').open('xb') as stderr,(job/'MEMORY.jsonl').open('x',encoding='utf-8') as samples:
            def factory():
                child=subprocess.Popen(command,cwd=c.REPO,stdout=stdout,stderr=stderr,
                    creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
                holder['child']=child;return child
            def started(actual):
                record['cpu_affinity_mask']=env['child_resources'](holder['child'],set_affinity=True)
                c.write_new(job/'STARTED.json',{**record,**actual});print('SAVED181 OWNED PID',actual['owned_pid'],flush=True)
            def sample(row):samples.write(json.dumps(row,allow_nan=False)+'\n');samples.flush()
            monitor.monitor_owned(factory,api,str(c.BLENDER),api.now(),started,sample,
                wall_seconds=600,reserve_gib=2,poll_seconds=.5,outcome=record)
        c.verify_bank(a.bank);c.require(c.sha(bank/'FREEZE.json')==freeze_sha,'Immutable launch snapshot changed after child')
        clean_resource(record)
        record['completed_output']=completed(bank,spec,freeze_sha,a.resource_grant)
        eligibility=bank/('ELIGIBLE.'+run+'.json')
        c.write_new(eligibility,dict(status='SAVED181 AUDIT QUALIFIED FOR UNACCEPTED BODY MOTION REVIEW ONLY',
            resource_grant=a.resource_grant,clean_owned_resource_outcome=True,
            resource_summary={k:record[k] for k in ('owned_pid','exit_code','memory_samples','minimum_available_ram_gib_observed','elapsed_seconds')},
            **record['completed_output']))
        record['eligibility_receipt']=str(eligibility);record['eligibility_sha256']=c.sha(eligibility)
        record['status']='PASS COMPLETE REOPENED181; ORIGINAL QUALITY RED RETAINED';code=0
    except BaseException as error:record.update(status='REFUSED/INCOMPLETE',error=repr(error))
    record['caller_exit_code']=code;c.write_new(job/'COMPLETED.json',record)
    print(json.dumps(record,allow_nan=False),flush=True);raise SystemExit(code)


if __name__=='__main__':main()
