"""Run the finite Border Rider comparison in one hidden, capped Windows Job."""
import argparse
import ctypes as c
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from time import monotonic, sleep
from hashlib import file_digest


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
BLENDER = Path('C:/Program Files/Blender Foundation/Blender 4.4/blender.exe')
BOOT = HERE.parent / 'r168/bootstrap.py'
GIB = 2**30
CAP = 4 * GIB
PERMITTED_SECONDS = 180
LIMIT_BYTES = 96 * 2**20
LAYER_WORKER = HERE.parent/'r174/render_layer.py'


def digest(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def child(work):
    # The supervisor starts this Python inside the Job before it can spawn
    # Blender. No breakaway and no inherited Job handle permit descendants to
    # extend the controller's lifetime or escape its allocation ceiling.
    env = dict(os.environ, OMP_NUM_THREADS='2', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1')
    ticket = json.loads((work/'INPUTS.json').read_bytes())
    if (ticket['work']!=str(work) or not all(digest(Path(name))==value for name,value in ticket['files'].items())):
        raise RuntimeError('Exact launch inputs changed')
    cpu = ticket['profile']=='cpu-id'
    layer = ticket.get('layer')
    script = LAYER_WORKER if layer else HERE/('cpu_id_probe.py' if cpu else 'render_pass_probe.py')
    if cpu:
        env['OMP_NUM_THREADS']='1'
    cmd = [str(BLENDER), '--background', '--factory-startup', '--disable-autoexec', '-t', '1' if cpu else '2',
           '--python-exit-code', '13', '--python', str(BOOT),
           '--python', str(script), '--', str(work/'pixels'), *(layer or ())]
    with (work/'blender.log').open('xb') as stream:
        return subprocess.run(cmd, cwd=REPO, env=env, stdin=subprocess.DEVNULL, stdout=stream,
                              stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW).returncode


def check_memory(sample, admission, cpu=False):
    physical = max(8*GIB, (sample['totalPhysical'] + 3)//4)
    commit = max(8*GIB, (sample['systemCommitLimit'] + 4)//5)
    if admission:
        budget = (5*GIB//2) if cpu else CAP
        physical = max(12*GIB, physical+budget) if not cpu else physical+budget
        commit += budget
    return (sample['availablePhysical'] >= physical and
            min(sample['systemAvailableCommit'], sample['processAvailableCommit']) >= commit)


def job_images(native, job, active, close_handle):
    images = []
    for pid in active:
        handle = native.api.OpenProcess(0x1000, False, pid)
        if not handle:
            images.append(dict(pid=pid, open_error=c.get_last_error()))
            continue
        try:
            if native.member(handle, job.handle):
                images.append(native.process_image(handle))
        except RuntimeError as error:
            images.append(dict(pid=pid, identity_error=str(error)))
        finally:
            close_handle(native.api.CloseHandle(handle), 'Close owned member image-query handle')
    return images


def expected_job_images(images, active, worker_pid, python, blender, console):
    """Windows can put a console host beside each actual worker in the Job."""
    rows = {entry['identity']['pid']: os.path.normcase(entry['path']) for entry in images if 'identity' in entry}
    python, blender, console = map(os.path.normcase, (str(python), str(blender), str(console)))
    if set(rows) != set(active) or rows.get(worker_pid) != python:
        return False
    children = [image for pid, image in rows.items() if pid != worker_pid]
    return (all(image in (blender, console) for image in children)
            and children.count(blender) <= 1 and children.count(console) <= 2)


def supervise(run, wait_seconds=0, cpu=False, layer=None):
    safe = load('br_owned_run_native', REPO/'runtime/cataphract-fast-export-20261102/owned_run_native.py')
    census = load('br_lord_host_census', REPO/'art/lord/varangian_base/remaining_actions_r39/greeting_cape_r43/preview_setup_20261208/envelope.py')
    native = safe.Native()
    root = (HERE/'_work').resolve()
    work = root/run
    if work.exists():
        raise ValueError('Use a fresh diagnostic run name')
    root.mkdir(exist_ok=True)
    work.mkdir()
    (work/'temp').mkdir()
    profile = 'optix-layer' if layer else 'cpu-id' if cpu else 'optix-matched'
    result = dict(installed=False, admitted=False, profile=profile, layer=layer)
    time_limit = 600 if layer else 90 if cpu else PERMITTED_SECONDS
    output_limit = 256 * 2**20 if layer else LIMIT_BYTES
    lease = root/'probe.lock'
    job = worker = None
    # One CPU-only diagnostic core can coexist with current Blender work when
    # measured headroom already covers all of it and another full Job budget.
    # Retain exclusive admission for the OptiX renderer.
    max_other_blender = 2 if cpu else 0

    def observe(admission, owned=()):
        sample = native.sample()
        processes = census.inventory()
        if (sample['osProcessCount'] < 300 or processes['count'] < 300 or
                abs(sample['osProcessCount'] - processes['count']) > 12 or
                monotonic()-sample['measuredAt'] > 1):
            raise RuntimeError('Whole-host process census or memory sample is inconsistent')
        others = [p for p in processes['blenders'] if p['pid'] not in owned]
        return sample, others, check_memory(sample, admission, cpu)

    def check_gpu():
        monitor=Path(os.environ['SystemRoot'])/'System32/nvidia-smi.exe'
        output=subprocess.check_output([str(monitor),'--query-gpu=memory.free','--format=csv,noheader,nounits'],
                                       text=True, timeout=3, creationflags=subprocess.CREATE_NO_WINDOW)
        free=[int(row) for row in output.splitlines() if row.strip()]
        if len(free)!=1 or free[0]<4096:
            raise RuntimeError(f'OptiX probe requires 4 GiB free on the one visible GPU: {free}')
        return free[0]

    try:
        with lease.open('x', encoding='utf8') as lock:
            lock.write(str(os.getpid()))
    except FileExistsError:
        raise RuntimeError('Another Border Rider diagnostic owns the runner')
    try:
        if not BLENDER.is_file():
            raise FileNotFoundError(BLENDER)
        plan_path = HERE.parent/('r166/plan.json' if layer else 'r165/plan.json')
        plan=json.loads(plan_path.read_bytes())
        if layer and layer[2] not in plan[{'coat':'coats','shield':'shields'}[layer[1]]]:
            raise ValueError('Unknown approved appearance')
        selected=next(row for row in plan['actions'] if row['id']==(layer[0] if layer else 'moving_aim_0'))
        files={str(REPO/path):value for path,value in plan['recipe_hashes'].items()
               if not layer or Path(path).suffix not in ('.blend', '.png') or Path(path).name.startswith('kenchoo_')}
        if layer and layer[1]=='shield' and layer[2]!='chi_rho':
            registry = json.loads((REPO/'art/sentinel/shield_patterns_r15/APPROVED_PATTERNS.json').read_bytes())
            pattern = next(row for row in registry['patterns'] if row['key']==layer[2] and not row.get('excluded'))
            files[str(REPO/'art/sentinel'/pattern['candidate'])] = pattern['candidate_sha256']
        files[str(REPO/selected['candidate'])]=selected['candidate_sha256']
        local = [BLENDER,Path(sys.executable).resolve(),HERE/'render_pass_probe.py',Path(__file__).resolve(),plan_path]
        if layer:
            local.extend((LAYER_WORKER, HERE/'variant_pass_probe.py', HERE/'variant_materials.py'))
        for path in local:
            files[str(path)]=digest(path)
        if cpu:
            files[str(HERE/'cpu_id_probe.py')]=digest(HERE/'cpu_id_probe.py')
        if not all(digest(Path(name))==value for name,value in files.items()):
            raise RuntimeError('Frozen render source or a loader helper differs from the approved recipe')
        with (work/'INPUTS.json').open('x',encoding='utf8') as stream:
            json.dump(dict(work=str(work),files=files,profile=result['profile'],layer=layer),stream,indent=2)
        storage = REPO.parent/'.storage-maintenance/Invoke-AIStorageMaintenance.ps1'
        preflight = ['powershell.exe', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass',
                     '-File', str(storage), '-Mode', 'FreeSpace', '-ProtectPath', str(work), '-RequiredGiB', '1']
        with (work/'storage.log').open('xb') as stream:
            subprocess.run(preflight, cwd=REPO, check=True, timeout=30, stdout=stream, stderr=subprocess.STDOUT,
                           creationflags=subprocess.CREATE_NO_WINDOW)
        deadline = monotonic()+wait_seconds+31
        ready = None
        reported = 0.0
        while monotonic() < deadline:
            sample, others, okay = observe(True)
            result.update(admission_sample=sample, foreign_blender_count=len(others))
            if len(others)>max_other_blender or not okay:
                ram = sample['availablePhysical']/GIB
                if not wait_seconds:
                    raise RuntimeError(f'Admission refused: {ram:.2f} GiB RAM, {len(others)} other Blender processes')
                ready = None
                if monotonic()-reported >= 20:
                    print(f'Waiting for render capacity: {ram:.2f} GiB RAM, {len(others)} other Blender processes', flush=True)
                    reported = monotonic()
            else:
                ready = ready if ready is not None else monotonic()
                if monotonic()-ready >= 30:
                    break
            sleep(1)
        if ready is None or monotonic()-ready < 30:
            raise RuntimeError('Stable admission interval incomplete')
        if not cpu:
            result['gpu_free_mib_at_admission']=check_gpu()
        sample, others, okay=observe(True)
        if len(others)>max_other_blender or not okay:
            raise RuntimeError('Final render admission changed')
        job_cap=(5*GIB//2) if cpu else CAP
        job = safe.OwnedRunJob(native, safe.RunLimits(job_cap, job_cap, 1 if cpu else 2))
        command = [str(Path(sys.executable).resolve()), '-B', str(Path(__file__).resolve()), '--child', str(work)]
        worker = native.spawn_suspended(command, work, job)
        result['admitted'] = True
        start = monotonic()
        min_ram = sample['availablePhysical']
        min_commit = sample['systemAvailableCommit']
        console = Path(os.environ['SystemRoot'])/'System32/conhost.exe'
        python = Path(sys.executable).resolve()
        previous_members = None
        while worker.poll() is None:
            snapshot = job.members_snapshot()
            active = job.members_from_snapshot(snapshot)
            if worker.poll() is not None:
                break
            if active != previous_members:
                images = job_images(native, job, active, safe.require)
                if worker.poll() is not None:
                    break
                if not expected_job_images(images, active, worker.identity['pid'], python, BLENDER, console):
                    result.update(rejected_membership=snapshot, rejected_member_images=images)
                    raise RuntimeError('Unexpected owned renderer process tree')
                result.setdefault('validated_member_transitions', []).append(images)
                previous_members = active
            sample, others, okay = observe(False, active)
            min_ram = min(min_ram, sample['availablePhysical'])
            min_commit = min(min_commit, sample['systemAvailableCommit'])
            if not okay or len(others)>max_other_blender:
                raise RuntimeError('Desktop reserve or exclusive-render admission lost')
            if shutil.disk_usage(work).free < 100*GIB + output_limit:
                raise RuntimeError('C: working reserve reached')
            if (monotonic()-start >= time_limit or
                    sum(p.stat().st_size for p in work.rglob('*') if p.is_file()) > output_limit):
                raise RuntimeError('Diagnostic wall-time or output ceiling reached')
            sleep(.25)
        result.update(elapsed_seconds=monotonic()-start, worker_exit=worker.poll(),
                      min_ram_bytes=min_ram, min_system_commit_bytes=min_commit)
        if result['worker_exit'] != 0 or not (work/'pixels/PROBE.json').is_file():
            raise RuntimeError('Renderer closed without the complete diagnostic receipt')
    except BaseException as error:
        result['error'] = f'{type(error).__name__}: {error}'
        raise
    finally:
        if job is not None:
            try:
                if worker is not None and (worker.poll() is None or job.members()):
                    job.stop()
                    result['closure_exit'] = worker.wait(5000)
                result['job_peaks'] = job.usage()
                result['remaining_owned_processes'] = job.members()
            finally:
                try:
                    if worker is not None:
                        worker.close()
                finally:
                    job.close()
                    result['job'] = job.record
                    if worker is not None:
                        result['worker'] = worker.record
        (work/'RUN.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf8')
        if lease.read_text(encoding='utf8')==str(os.getpid()):
            lease.unlink()
        print(json.dumps(result), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run')
    parser.add_argument('--wait-seconds', type=int, default=0, choices=(0, 120, 300, 600))
    parser.add_argument('--cpu-id', action='store_true')
    parser.add_argument('--layer', nargs=3, metavar=('ACTION','AXIS','APPEARANCE'))
    parser.add_argument('--child', type=Path)
    args = parser.parse_args()
    if args.child is not None:
        # This worker has one fixed command. Native render admission belongs
        # to the parent supervisor, which sets the child work directory.
        work = args.child.resolve(strict=True)
        safe = load('br_owned_run_native', REPO/'runtime/cataphract-fast-export-20261102/owned_run_native.py')
        import ctypes as c
        native = safe.Native()
        in_job = safe.W.BOOL()
        if (Path.cwd().resolve() != work or work.parent != (HERE/'_work').resolve() or
                not native.api.IsProcessInJob(native.api.GetCurrentProcess(), None, c.byref(in_job)) or not in_job.value):
            raise RuntimeError('The fixed renderer requires its owned Job and work directory')
        raise SystemExit(child(work))
    if not args.run or not args.run.isascii() or not args.run.replace('-', '').isalnum():
        parser.error('Use --run <fresh hyphenated diagnostic name>')
    if args.layer and args.cpu_id:
        parser.error('Choose CPU ID comparison or a complete OptiX layer')
    supervise(args.run, args.wait_seconds, args.cpu_id, args.layer)


if __name__ == '__main__':
    main()
