"""Exercise the retained Job primitives used by the render launcher with sleepers."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import monotonic, sleep

from run_probe import BLENDER, HERE, REPO, expected_job_images, load


def attempt(kill):
    owner=load('br_owned_run_fixture',REPO/'runtime/cataphract-fast-export-20261102/owned_run_native.py')
    native=owner.Native()
    with TemporaryDirectory(prefix='job-fixture-',dir=HERE/'_work') as sandbox:
        root=Path(sandbox)
        (root/'temp').mkdir()
        cap=128*1024**2
        job=owner.OwnedRunJob(native,owner.RunLimits(cap,cap,1))
        child=None
        try:
            args=[sys.executable,'-B','-c','import time; time.sleep(30)' if kill else 'pass']
            child=native.spawn_suspended(args,root,job)
            if kill:
                assert child.poll() is None and job.members()==[child.identity['pid']]
                job.stop()
            code=child.wait(5000)
            deadline=monotonic()+3
            while job.members():
                if monotonic()>=deadline:
                    raise RuntimeError('A retained Job member did not close')
                sleep(.015)
            assert code==(123 if kill else 0)
            result=dict(exit=code,membership_closed=True,caps=job.usage())
        finally:
            try:
                if child:
                    child.close()
            finally:
                job.close()
        result.update(process_handle_closed=child.record['processHandleClosed'],job_handle_closed=job.record['closeSucceeded'])
        return result


def check_images():
    import os

    python = Path(sys.executable).resolve()
    console = Path(os.environ['SystemRoot'])/'System32/conhost.exe'

    def entry(pid, image):
        return dict(identity=dict(pid=pid), path=str(image))

    worker = entry(1, python)
    windows_family = [worker, entry(2, console), entry(3, BLENDER), entry(4, console)]
    tests = [
        ([worker], [1], True),
        (windows_family, [1, 2, 3, 4], True),
        ([worker, entry(2, console.with_name('cmd.exe'))], [1, 2], False),
        ([worker, entry(2, console.parent.parent/'conhost.exe')], [1, 2], False),
        ([worker, entry(2, BLENDER), entry(3, BLENDER)], [1, 2, 3], False),
        (windows_family, [1, 2, 3, 4, 5], False),
        ([entry(2, BLENDER)], [2], False),
    ]
    for observed, active, expected in tests:
        assert expected_job_images(observed, active, 1, python, BLENDER, console) is expected
    return len(tests)


if __name__=='__main__':
    print(json.dumps(dict(natural=attempt(False),cancel=attempt(True),image_cases=check_images(),blender_started=False),indent=2))
