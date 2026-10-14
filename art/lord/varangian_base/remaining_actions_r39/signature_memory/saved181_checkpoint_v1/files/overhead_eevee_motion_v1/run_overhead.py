"""One fresh full-overhead EEVEE capture. Importing never launches a native process."""
import argparse
import ast
import ctypes
import datetime
import importlib.util
import json
import math
import os
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

import common_eevee as c

OWN=Path(__file__).resolve().parent
BANK='overhead_eevee_motion_v1'


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def clean_resource(record):
    c.require(record['exit_code']==0, 'Actual owned child did not exit zero')
    c.require(not any(record.get(key) for key in ['termination','monitor_failure','exception_cleanup_owned_child_stopped']), 'Recorded live resource/monitor stop cannot pass')
    minimum=record['minimum_available_ram_gib_observed']
    c.require(record['memory_samples']>0 and isinstance(minimum,(int,float)) and math.isfinite(minimum) and minimum>=2, 'Complete finite live reserve observations required')


def completed(bank,spec,freeze_sha,grant):
    result=c.read(bank/'RENDER.json');intent=c.read(bank/'INTENT.json');entry=c.read(bank/'NATIVE_ENTRY.json')
    c.require(not (bank/'LOCK.json').exists() and not list(bank.glob('REFUSAL.*.json')), 'Native lock/refusal remains')
    c.require(result['status']=='COMPLETE GUARDED EEVEE MOTION PNG BANK; VISUAL REVIEW PENDING', 'Native result incomplete')
    c.require(result['spec_sha256']==intent['spec_sha256']==c.sha(bank/'SPEC.json') and result['intent_sha256']==c.sha(bank/'INTENT.json'), 'Immutable native output binding differs')
    c.require(result['freeze_sha256']==entry['freeze_sha256']==freeze_sha and result['resource_grant']==entry['resource_grant']==grant, 'Native entry/result launch identity differs')
    c.require(Path(entry['opened_file']).resolve()==Path(spec['scene']['path']).resolve() and result['source_sha256']==entry['source_sha256']==spec['scene']['sha256'], 'Native source identity differs')
    c.require(result['native_entry_sha256']==c.sha(bank/'NATIVE_ENTRY.json') and result['render_times_sha256']==c.sha(bank/'RENDER_TIMES.jsonl'), 'Durable native evidence drift')
    c.require(result['render_engine']==intent['render_engine']=='BLENDER_EEVEE_NEXT' and result['samples']==intent['samples']==32 and result['raytracing'] is intent['raytracing'] is False, 'True EEVEE sample/engine proof missing')
    c.require(result['native_saves']==result['native_solves']==0 and result['source_context_exact'] is True, 'Save/solve/context preservation proof missing')
    phases=c.unique_phases(spec)
    c.require(len(phases)==91 and result['unique_phases']==phases and result['expected_unique_phases_per_view']==91 and result['expected_output_frames_per_view']==120, 'Complete source phase plan differs')
    c.require(set(result['views'])==set(spec['views']) and set(intent['observations'])=={str(p) for p in phases}, 'Complete geometry/view proof missing')
    c.require(intent['freeze_sha256']==freeze_sha and len(intent['source_context']['actions'])==191 and intent['source_context']==result['source_context'], 'Complete unchanged overhead action/context proof missing')
    audit=c.read(bank/'SAVED_AUDIT.json');c.require(audit['status']=='COMPLETE REOPENED181 EXACT CURRENT OVERHEAD DOMAIN; ORIGINAL RED RETAINED' and result['saved_audit_sha256']==intent['saved_audit_sha256']==c.sha(bank/'SAVED_AUDIT.json'), 'Fresh completed saved181 proof missing')
    c.require(audit['candidate_sha256']==spec['scene']['sha256'] and audit['freeze_sha256']==freeze_sha and audit['resource_grant']==grant and audit['samples']==181 and audit['exact_geometry_pose_samples']==181 and audit['canonical_original_actions']==188 and audit['native_saves']==0 and audit['native_solves']==0, 'Saved181 audit identity/count differs')
    c.require(audit['phases_sha256']==c.sha(bank/'SAVED_PHASES.jsonl') and [json.loads(line)['frame'] for line in (bank/'SAVED_PHASES.jsonl').read_text().splitlines()]==list(range(240,421)), 'Complete reopened181 durable phase domain missing')
    c.require(all(len(row['visible_meshes'])==41 and len(row['actual_geometry_and_rigs_sha256'])==64 for row in intent['observations'].values()), 'Complete visible geometry fingerprints required')
    times=[json.loads(line) for line in (bank/'RENDER_TIMES.jsonl').read_text().splitlines()]
    c.require(len(times)==273 and {(row['view'],row['scene_frame']) for row in times}=={('R39 '+v,p) for v in spec['views'] for p in phases}, 'Complete actual render domain required')
    for row in times:
        c.require(row['actual_settings']=={'engine':'BLENDER_EEVEE_NEXT','samples':32,'raytracing':False} and math.isfinite(row['render_and_write_seconds']) and row['render_and_write_seconds']>=0, 'Actual render setting/time proof differs')
    for view in spec['views']:
        c.require(set(result['views'][view])==set(intent['framing'][view])=={str(p) for p in phases}, 'Full view phase/framing domain missing')
        c.require(len(list((bank/view/'frames').glob('*.png')))==len(list((bank/view/'receipts').glob('*.json')))==91, 'Exact new PNG/receipt count required')
        for index,phase in enumerate(phases):
            row=result['views'][view][str(phase)];path=bank/view/'frames'/f'{index:04d}.png';receipt=bank/view/'receipts'/f'{index:04d}.json';native=c.read(receipt)
            c.require(Path(row['path']).resolve()==path.resolve() and c.sha(path)==row['sha256']==native['sha256'] and c.sha(receipt)==row['receipt_sha256'], 'Actual PNG/receipt hash or path drift')
            contract={'view':view,'scene_frame':phase,'intent_sha256':c.sha(bank/'INTENT.json'),'dimensions':list(c.SIZE),'samples':32,'engine':'BLENDER_EEVEE_NEXT','raytracing':False}
            c.require(native['contract']==contract and native['pixel_guard']['passed'] and native['actual_engine_settings']=={'engine':'BLENDER_EEVEE_NEXT','samples':32,'raytracing':False}, 'Exact engine/source phase contract differs')
            c.validate_png(path,spec,view,phase)
            backend=native['actual_gpu_backend'];c.require('3080' in backend['renderer'] and 'NVIDIA' in backend['vendor'].upper(), 'Actual EEVEE graphics device proof missing')
            guards=intent['observations'][str(phase)]['source_guard_checks']
            c.require(guards['r26']['status']=='PASS R26 source arm/rig/fist guard' and guards['r28']['status']=='PASS sealed source clavicle hinges', 'Source rig/fist guard proof missing')
    return {'render_sha256':c.sha(bank/'RENDER.json'),'images':273,'views':3,'source_phases':91,'complete_source_seconds':3.,'movie_frames_per_view':120,'declared_endpoint_hold_seconds':1.,'visual_review':'PENDING','export_allowed':False}


def main():
    c.require(False,'UNBOUND renderer draft: audit-only run_saved181.py is the preparable route; no media grant/binding exists')
    p=argparse.ArgumentParser();p.add_argument('--expected-freeze-sha256',required=True);p.add_argument('--resource-grant',required=True);args=p.parse_args()
    c.require(os.name=='nt' and args.resource_grant.strip(), 'Explicit root exclusive Windows grant required')
    bank,spec,freeze=c.verify_bank(BANK);freeze_sha=c.sha(bank/'FREEZE.json')
    c.require(freeze_sha==args.expected_freeze_sha256, 'Immutable bank freeze differs')
    job=bank.parent/(BANK+'_dispatch');c.require(not job.exists() and set(q.name for q in bank.iterdir())=={'SPEC.json','FREEZE.json'}, 'Fresh metadata-only bank/dispatch required');job.mkdir()
    monitor=load('_overhead_eevee_owned',freeze['owned_monitor']);gate=load('_overhead_eevee_gate',freeze['launch_gate'])
    tree=ast.parse(Path(freeze['affinity_source']).read_text());nodes=[n for n in tree.body if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in ['ProcessMemory','child_resources']]
    c.require(len(nodes)==2,'Original affinity definitions missing');namespace={'ctypes':ctypes,'wintypes':wintypes};exec(compile(ast.Module(body=nodes,type_ignores=[]),freeze['affinity_source'],'exec'),namespace)
    api=monitor.Windows();gate_start=time.monotonic();record={'status':'PRELAUNCH','native_launches':0,'resource_grant':args.resource_grant,'freeze_sha256':freeze_sha,'source_sha256':spec['scene']['sha256'],'threads':2,'priority':'BelowNormal','startup_floor_gib':5.5,'live_floor_gib':2,'child_wall_seconds':600,'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()};code=1
    try:
        gate.post_validation_gate(api,gate_start,record)
        c.verify_bank(BANK);c.require(c.sha(bank/'FREEZE.json')==freeze_sha,'Immutable launch freeze changed')
        gate.post_validation_gate(api,gate_start,record)
        command=[str(c.BLENDER),'--factory-startup','--background',spec['scene']['path'],'--threads','2','--python-exit-code','1','--python',str(OWN/'render_eevee.py'),'--','--bank',BANK,'--expected-freeze-sha256',freeze_sha,'--resource-grant',args.resource_grant];record['command']=command;holder={}
        with (job/'stdout.log').open('xb') as stdout,(job/'stderr.log').open('xb') as stderr,(job/'MEMORY.jsonl').open('x',encoding='utf-8') as observations:
            def factory():
                child=subprocess.Popen(command,cwd=c.REPO,stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS);holder['child']=child;return child
            def started(actual):
                record['cpu_affinity_mask']=namespace['child_resources'](holder['child'],set_affinity=True);c.write_new(job/'STARTED.json',{**record,**actual});print('OVERHEAD EEVEE OWNED PID',actual['owned_pid'],flush=True)
            def sample(row):observations.write(json.dumps(row,allow_nan=False)+'\n');observations.flush()
            monitor.monitor_owned(factory,api,str(c.BLENDER),api.now(),started,sample,wall_seconds=600,reserve_gib=2,poll_seconds=.5,outcome=record)
        c.verify_bank(BANK);c.require(c.sha(bank/'FREEZE.json')==freeze_sha,'Immutable launch snapshot changed after child')
        clean_resource(record);record['completed_output']=completed(bank,spec,freeze_sha,args.resource_grant);record['status']='PASS COMPLETE NEW GUARDED EEVEE OVERHEAD PNG BANK; MOVIES/VISUAL REVIEW PENDING';code=0
    except BaseException as error:record.update(status='REFUSED/INCOMPLETE',error=repr(error))
    record['caller_exit_code']=code;c.write_new(job/'COMPLETED.json',record);print(json.dumps(record,allow_nan=False),flush=True);raise SystemExit(code)


if __name__=='__main__':main()
