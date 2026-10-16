"""Exact V3 solve retry, stronger startup reserve; one root Blender job at a time."""
import argparse,hashlib,json,sys
from pathlib import Path

OWN=Path(__file__).resolve().parent
sys.path.insert(0,str(OWN/'cloth_adapter_v3'))
from case_common import install,case_from_freeze,load,host_source,PIPE,MONITOR,OWN as ADAPTER

def main():
    p=argparse.ArgumentParser(add_help=False);p.add_argument('--freeze',type=Path,required=True)
    p.add_argument('--stage',choices=('solve',),required=True);a,_=p.parse_known_args()
    case=case_from_freeze(a.freeze);c=install(case);c.validate_freeze(c.read(a.freeze))
    require=c.require
    require(not (case/'dispatch_solve').exists(),'Failed job must be archived and hashed first')
    require(not Path(c.read(a.freeze)['native_out']).exists(),'Failed native output must be archived first')
    archive=case/'dispatch_solve_memory_refused_20261016/COMPLETED.json'
    failed=c.read(archive)
    require(failed['caller_exit_code']==1 and 'below2GiB' in failed['termination']
            and failed['source_hash_unchanged'] and failed['freeze_snapshot_unchanged'],
            'Exact preserved resource failure required, no invented retry justification')
    source=PIPE/'dispatch_v7/dispatch_v7.py';text=host_source(source)
    changes={
        "'entry_gib': 6.":"'entry_gib': 12.",
        'if ram >= 6:':'if ram >= 12:',
        'fresh>=6.':'fresh>=12.',
        "'gate_seconds': 300.":"'gate_seconds': 1800.",
        'now - gate_start < 300':'now - gate_start < 1800',
        'time.monotonic()-gate_start<300':'time.monotonic()-gate_start<1800',
        'Fresh6GiB/300s gate refused before child':'Fresh12GiB/1800s gate refused before child',
    }
    for old,new in changes.items():
        require(text.count(old)==1,'Unchanged resource anchor differs:'+old)
        text=text.replace(old,new)
    proof=dict(status='RESOURCE_ONLY_RETRY_INPUT',freeze_sha256=c.sha(a.freeze),
        wrapper_sha256=c.sha(__file__),actual_host_source_sha256=hashlib.sha256(text.encode()).hexdigest(),
        original_host_source_sha256=c.sha(source),failed_receipt_sha256=c.sha(archive),
        entry_ram_gib=12,entry_sustained_seconds=15,pre_native_wait_bound_seconds=1800,
        native_wall_seconds=1500,native_solve_work_seconds=1200,live_reserve_gib=2,cpu_threads=2,
        root_native_jobs_parallelized=False,other_jobs_controlled=False,
        body_geometry_clock_physics_native_stage_sources_changed=False,
        scope='Fresh solve from original initial fit, never resume/reconstruct partial physical state.')
    out=case/'EXCLUSIVE_SOLVE_LAUNCH.json';require(not out.exists(),'Preserve previous retry proof')
    c.write(out,proof);load('owned_process',MONITOR)
    module=load('_r43_root_exclusive_retry_dispatch',source,text)
    require(module.c is c,'Resource-only wrapper lost exact native contract')
    module.OWN=ADAPTER;module.R43_MONITOR_PATH=MONITOR
    return module.main()

if __name__=='__main__':raise SystemExit(main())
