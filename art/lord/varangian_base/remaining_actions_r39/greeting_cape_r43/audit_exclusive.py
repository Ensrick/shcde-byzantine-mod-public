"""Original saved audit with a12GiB startup gate; run after the sole solve ends."""
import argparse,hashlib,sys
from pathlib import Path

OWN=Path(__file__).resolve().parent
sys.path.insert(0,str(OWN/'cloth_adapter_v3'))
from case_common import (install,case_from_freeze,load,host_source,PIPE,MONITOR,
                         preload_core_dispatch,OWN as ADAPTER)

def main():
    p=argparse.ArgumentParser(add_help=False);p.add_argument('--solve-freeze',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);a,_=p.parse_known_args()
    case=case_from_freeze(a.solve_freeze);c=install(case);require=c.require
    require(a.out.resolve().is_relative_to(case) and a.out.resolve()!=case,
            'Exclusive saved audit output must be a child of the exact owned case')
    completed=c.read(case/'dispatch_solve/COMPLETED.json')
    require(completed['status']=='COMPLETED' and completed['caller_exit_code']==0
            and completed['exit_code']==0 and completed['source_hash_unchanged']
            and completed['freeze_snapshot_unchanged'],'A complete unchanged fresh solve is required')
    require(not a.out.exists(),'Preserve previous audit; fresh destination required')
    preload_core_dispatch();load('owned_process',MONITOR)
    source=PIPE/'saved_audit_v8/run_saved_audit_v8.py';text=host_source(source)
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
    proof=dict(status='RESOURCE_ONLY_SAVED_AUDIT_INPUT',wrapper_sha256=c.sha(__file__),
        solve_completion_sha256=c.sha(case/'dispatch_solve/COMPLETED.json'),solve_freeze_sha256=c.sha(a.solve_freeze),
        actual_host_source_sha256=hashlib.sha256(text.encode()).hexdigest(),original_host_source_sha256=c.sha(source),
        entry_ram_gib=12,entry_sustained_seconds=15,pre_native_wait_bound_seconds=1800,
        native_wall_seconds=1500,native_audit_work_seconds=1200,live_reserve_gib=2,cpu_threads=2,
        root_native_jobs_parallelized=False,other_jobs_controlled=False,
        body_geometry_clock_physics_native_audit_sources_changed=False)
    record=a.out.with_name(a.out.name+'_EXCLUSIVE_LAUNCH.json');require(not record.exists(),'Preserve previous launch proof')
    c.write(record,proof)
    module=load('_r43_root_exclusive_saved_audit',source,text)
    require(module.c is c,'Resource-only audit wrapper lost actual native contract')
    module.OWN=ADAPTER;module.R43_MONITOR_PATH=MONITOR
    return module.main()

if __name__=='__main__':raise SystemExit(main())
