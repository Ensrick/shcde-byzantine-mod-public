"""Source proposal: finish/pack one recovered raw action; never render or install.

Reuse R165's existing guarded child launcher unchanged, with separate operation
state. Full-action semantic proof requires a fresh native diagnostic render and
is deliberately outside this no-render proposal.
"""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

import recover_stale_pilot as recovery

ACTION = 'standing_aim_3'
WORK = recovery.OWN + '/_work/finishpack-standing_aim_3-raw-e788f35f'
RESULT_SHA256 = '2b0abb446d939ae518e05b15c15e1f94514943321af4fd6ea2ff18c472f57bb6'


class RecoveredAction:
    def __init__(self, repo, queue, guard=None, preservation_sha256=RESULT_SHA256):
        self.repo = Path(repo).resolve()
        self.queue = queue
        self.guard = guard or recovery.PilotRecovery(self.repo, json.loads(
            (self.repo / recovery.OWN / 'known-pilot.json').read_bytes()))
        self.preservation_sha256 = preservation_sha256

    def plan(self, lock_token=None):
        require = recovery.require
        lock = self.guard.path(recovery.LOCK)
        require(not lock.exists() if lock_token is None else lock.read_bytes() == lock_token,
                'Existing producer lock is live or changed')
        self.guard.verify_stopped_evidence()
        archive = self.guard.path(recovery.ARCHIVE)
        require(recovery.sha(archive / 'result.json') == self.preservation_sha256,
                'Reviewed preservation result changed')
        result = json.loads((archive / 'result.json').read_bytes())
        require(result['pilotPreserved'] and result['rawReceiptUnchanged'] and result['sourceNowAbsent'] and
                not result['exportStarted'] and not result['installed'], 'Preservation is not closed')
        require(self.guard.inventory(archive / 'finished') == self.guard.known['pilotFiles'], 'Preserved pilot changed')
        raw_receipt = self.guard.path(recovery.RAW + '/frames.json')
        require(recovery.sha(raw_receipt) == self.guard.known['rawReceiptSha256'],
                'Complete raw receipt changed')
        require(json.loads(raw_receipt.read_bytes())['camera']['canvas'] == [384, 384],
                'Finite storage bound requires the frozen384 by384 canvas')
        for category in ('finished', 'atlas', 'semantic'):
            require(not self.guard.path('art/border_rider/production/r164/_work/' + category + '/' + ACTION).exists(),
                    'Existing output must be inspected; no overwrite or automatic retry: ' + category)
        require(not self.guard.path(WORK).exists(), 'Prior operation evidence exists; no restart')
        return dict(schema='border-rider-r169-finishpack-plan/1', action=ACTION,
                    sourceSha256=recovery.sha(Path(__file__)), preservationSha256=self.preservation_sha256,
                    rawReceiptSha256=self.guard.known['rawReceiptSha256'],
                    producerPlanSha256=recovery.sha(self.guard.path('art/border_rider/production/r165/plan.json')),
                    pythonExecutable=sys.executable, pythonSha256=recovery.sha(Path(sys.executable)),
                    commands=[['art/border_rider/production/r164/' + name, ACTION] for name in ('finish.py', 'pack.py')],
                    childCount=2, nativeRenderChildren=0, work=WORK,
                    storagePeakGiB=4, workingReserveGiB=200,
                    memoryPolicy='Unchanged R165 CPU launch3GiB/live2GiB; per-stage1800s and900s launch wait',
                    fullFrozenSceneCheck='Deferred to unchanged R165 launch before each child',
                    completion='finishpack-complete-semantic-pending; not an adopted complete action')

    def run(self, plan, plan_sha256):
        require = recovery.require
        require(not sys.flags.optimize, 'Original assertion-based producer checks require normal Python mode')
        require(recovery.hashlib.sha256(recovery.canonical(plan)).hexdigest() == plan_sha256, 'Reviewed plan hash differs')
        lock = self.guard.path(recovery.LOCK)
        token = str(os.getpid()).encode()
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        state = None
        old_work = self.queue.W
        work = self.guard.path(WORK)
        try:
            with os.fdopen(fd, 'wb') as stream:
                stream.write(token)
            require(self.plan(token) == plan, 'Exact reviewed inputs changed')
            self.guard.verify_raw_pixels()
            producer = json.loads(self.guard.path('art/border_rider/production/r165/plan.json').read_bytes())
            row = next(row for row in producer['actions'] if row['id'] == ACTION)
            require(row['samples'] == 64 and row['facings'] == list(range(8)), 'Unexpected finite action contract')
            q, source = self.queue, self.queue.S
            require(q.ex.raw_receipt(source / '_work/raw' / ACTION, row,
                    q.sha(source / 'render.py'), q.sha(source / 'inputs.json')), 'Original complete raw contract failed')
            work.mkdir(parents=True, exist_ok=False)
            (work / 'logs').mkdir()
            self.queue.W = work
            # Child-process settings only; frozen plan file is never edited.
            launch_plan = dict(producer, storage_peak_gib=4, temporary_directory=WORK + '/native_temp')
            state = dict(schema='border-rider-r169-finishpack-operation/1', worker_pid=os.getpid(),
                         action=ACTION, processes=[], reviewed_plan_sha256=plan_sha256,
                         full_action_complete=False, semantic_pending=True, installed=False)
            q.update(state, state='preflight', child_pid=None)
            q.launch([sys.executable, source / 'finish.py', ACTION], ACTION + '/finish', state, launch_plan)
            require(q.ex.finished_receipt(source / '_work/finished' / ACTION,
                    source / '_work/raw' / ACTION / 'frames.json', q.sha(source / 'finish.py')),
                    'Original finished receipt contract failed')
            require(not (source / '_work/atlas' / ACTION).exists(), 'Unexpected atlas before pack')
            q.launch([sys.executable, source / 'pack.py', ACTION], ACTION + '/pack', state, launch_plan)
            require(q.ex.packed_receipts(source / '_work/atlas' / ACTION,
                    source / '_work/finished' / ACTION / 'frames.json', 512), 'Original packed contract failed')
            self.guard.verify_stopped_evidence()
            require(self.guard.inventory(self.guard.path(recovery.ARCHIVE) / 'finished') == self.guard.known['pilotFiles'],
                    'Preserved pilot changed during downstream work')
            require(recovery.sha(source / '_work/raw' / ACTION / 'frames.json') == plan['rawReceiptSha256'], 'Raw receipt changed')
            require(not (source / '_work/semantic' / ACTION).exists(), 'Unexpected semantic output')
            require(lock.read_bytes() == token, 'Producer lock changed')
            q.update(state, state='finishpack-complete-semantic-pending', child_pid=None,
                     finished_receipt_sha256=q.sha(source / '_work/finished' / ACTION / 'frames.json'),
                     atlas_receipt_sha256=[q.sha(source / '_work/atlas' / ACTION / layer / 'manifest.json') for layer in ('lower', 'upper')])
            return state
        except BaseException as error:
            if state is not None:
                self.queue.update(state, state='stopped-needs-review', child_pid=None,
                                  error=type(error).__name__ + ': ' + str(error))
            raise
        finally:
            self.queue.W = old_work
            if lock.exists() and lock.read_bytes() == token:
                lock.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('plan', 'run'))
    parser.add_argument('--plan', type=Path, required=True)
    parser.add_argument('--plan-sha256')
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[4]
    spec = importlib.util.spec_from_file_location('r169_original_queue', repo / 'art/border_rider/production/r165/run_bank.py')
    queue = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(queue)
    action = RecoveredAction(repo, queue)
    if args.mode == 'plan':
        plan = action.plan()
        recovery.write_new(args.plan, plan)
        print(json.dumps(dict(plan=str(args.plan.resolve()), planSha256=recovery.hashlib.sha256(recovery.canonical(plan)).hexdigest(), executed=False)))
    else:
        recovery.require(args.plan_sha256 is not None, 'Exact reviewed plan hash is required')
        recovery.assert_committed(repo)
        relative = recovery.OWN + '/finish_recovered_action.py'
        committed = subprocess.check_output(['git', '-C', str(repo), 'show', 'HEAD:' + relative])
        recovery.require((repo / relative).read_bytes().replace(b'\r\n', b'\n') == committed, 'Exact committed downstream source required')
        print(json.dumps(action.run(json.loads(args.plan.read_bytes()), args.plan_sha256)))


if __name__ == '__main__':
    main()
