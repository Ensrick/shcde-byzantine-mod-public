"""PROPOSED next stage: resource-only CPU9 saved audit, after solve closure.

Derived from immutable audit_exclusive338ae949. The V8 audit, native bootstrap,
numeric completion predicates,1500s native wall and1200s audit work stay exact.
This file grants no current envelope role and never starts when imported.
"""
import argparse
import hashlib
import importlib.util
from pathlib import Path
import sys

NEW = Path(__file__).resolve().parent
SETUP = NEW.parent
OWN = NEW.parent.parent
PARENT = OWN/'audit_exclusive.py'
PARENT_SHA = '338ae949795355506aaca54d7bf63f1c8ca97af4c81d5162cba4adf1a6e82ef7'
JOB_GUARD = SETUP/'cpu_cloth_dispatch.py'
JOB_GUARD_SHA = '768f71618552110d53e9562707c878d0dcdfd16405936b51ce86dbb85a8c9cf6'
V8_SHA = 'c24c0b37380eb9330af551f4e922f8668bc3726c57b3b554d575938b3d4ccf74'
sys.path.insert(0, str(OWN/'cloth_adapter_v3'))
from case_common import (install, case_from_freeze, load, host_source, PIPE, MONITOR,
                         preload_core_dispatch, OWN as ADAPTER)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def resource_helper():
    require(sha(JOB_GUARD) == JOB_GUARD_SHA, 'Qualified actual Job guard source changed')
    spec = importlib.util.spec_from_file_location('_r43_next_saved_audit_job_guard', JOB_GUARD)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def job_guard():
    return resource_helper().require_capped_job()


def transformed_host():
    """Same old V8 host; only admission/queue/monitor-path substitutions."""
    source = PIPE/'saved_audit_v8/run_saved_audit_v8.py'
    require(sha(PARENT) == PARENT_SHA and sha(source) == V8_SHA, 'Exact original audit sources required')
    text = resource_helper().resource_source(host_source(source))
    return source, text


def main():
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('--solve-freeze', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args, _ = parser.parse_known_args()
    actual_job = job_guard()  # Actual3GiB kill-on-close requirement before install/queue.
    require(sha(PARENT) == PARENT_SHA, 'Original audit wrapper changed')
    case = case_from_freeze(args.solve_freeze); c = install(case)
    require(args.out.resolve().is_relative_to(case) and args.out.resolve() != case,
            'CPU saved audit output must be a child of the exact owned case')
    completed = c.read(case/'dispatch_solve/COMPLETED.json')
    require(completed['status'] == 'COMPLETED' and completed['caller_exit_code'] == 0
            and completed['exit_code'] == 0 and completed['source_hash_unchanged']
            and completed['freeze_snapshot_unchanged'], 'A complete unchanged fresh solve is required')
    require(not args.out.exists(), 'Preserve previous audit; fresh destination required')
    preload_core_dispatch(); load('owned_process', MONITOR)
    source, text = transformed_host()
    proof = dict(status='RESOURCE_ONLY_CPU_SAVED_AUDIT_9GIB_INPUT',
        wrapper_sha256=c.sha(__file__), parent_audit_wrapper=str(PARENT), parent_audit_wrapper_sha256=PARENT_SHA,
        actual_job_guard=actual_job, actual_job_guard_source_sha256=JOB_GUARD_SHA,
        solve_completion_sha256=c.sha(case/'dispatch_solve/COMPLETED.json'),
        solve_freeze_sha256=c.sha(args.solve_freeze),
        actual_host_source_sha256=hashlib.sha256(text.encode()).hexdigest(), original_host_source_sha256=c.sha(source),
        entry_ram_gib=9, entry_sustained_seconds=60, pre_native_wait_bound_seconds=90,
        native_wall_seconds=1500, native_audit_work_seconds=1200, live_reserve_gib=2, cpu_threads=2,
        root_native_jobs_parallelized=False, other_jobs_controlled=False,
        body_geometry_clock_physics_native_audit_sources_changed=False,
        scope='Saved CPU observer only under separate3GiB envelope and fresh9/16/16 admission; no render/GPU role.')
    record = args.out.with_name(args.out.name+'_CPU9_LAUNCH.json')
    require(not record.exists(), 'Preserve previous launch proof')
    c.write(record, proof)
    module = load('_r43_cpu9_saved_audit_dispatch', source, text)
    require(module.c is c, 'Resource-only audit wrapper lost actual native contract')
    module.OWN = ADAPTER; module.R43_MONITOR_PATH = MONITOR
    resources = resource_helper()
    proof_sha = c.sha(record)
    observer = args.out.parent/(args.out.name+'_dispatch/FREEZE.json')
    def verify_before_native():
        c.verify_files({str(PARENT): PARENT_SHA, str(JOB_GUARD): JOB_GUARD_SHA,
                        str(Path(__file__).resolve()): proof['wrapper_sha256'], str(record): proof_sha})
        frozen = c.read(observer)
        module.validate_audit_freeze(frozen)
        c.verify_files(frozen['orchestration_sha256'])
    def fresh_guard(api, gate_start, observation):
        def verify():
            verify_before_native()
            require(c.sha(observer) == observation['freeze_sha256'], 'Observer freeze changed before native launch')
        return resources.fresh_launch_guard(api, gate_start, observation,
                                            resources.blender_inventory, verify)
    module.QUIET_READY = resources.quiet_ready
    module.QUIET_INVENTORY = resources.blender_inventory
    module.QUIET_LAUNCH_GUARD = fresh_guard
    return module.main()


if __name__ == '__main__':
    raise SystemExit(main())
