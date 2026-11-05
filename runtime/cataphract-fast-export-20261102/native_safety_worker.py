"""Fixed tiny sleeping helper for native_safety_qualification; no asset imports.

Only the parent waits for START; a leaf can only be launched by that parent
after its Job membership has been established by the qualification controller.
Parent and leaf each touch exactly512KiB once (1MiB total), then sleep.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time


TOUCH_BYTES = 512*1024
MAX_LIFETIME = 7.


def publish(path, value):
    temporary = path.with_name(path.name+'.pending')
    with temporary.open('x', encoding='utf-8') as stream:
        json.dump(value, stream)
    temporary.rename(path)


def read_small(path):
    with path.open('rb') as stream:
        raw = stream.read(4097)
    if len(raw) > 4096:
        raise RuntimeError('Oversized qualification handshake')
    return json.loads(raw)


class TinyWorker:
    def __init__(self, args):
        self.args, self.root = args, args.root.resolve()
        if (not self.root.is_dir() or not self.root.name in ('natural', 'stale', 'deadline')
                or args.mode not in ('parent', 'leaf') or len(args.nonce) != 32
                or any(c not in '0123456789abcdef' for c in args.nonce)):
            raise ValueError('Fixed qualification directory/mode/nonce required')
        self.source = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        if self.source != args.source_sha256:
            raise RuntimeError('Tiny worker source pin changed')
        self.deadline = time.perf_counter()+MAX_LIFETIME

    def wait_file(self, name):
        path = self.root/name
        while not path.exists():
            if time.perf_counter() >= self.deadline:
                raise TimeoutError('Tiny worker finite handshake deadline')
            time.sleep(.025)
        value = read_small(path)
        if value.get('nonce') != self.args.nonce:
            raise RuntimeError('Tiny handshake nonce differs')
        return value

    def touch(self):
        self.data = bytearray(TOUCH_BYTES)
        for offset in range(0, TOUCH_BYTES, 4096):
            self.data[offset] = 1

    def run(self):
        if os.getppid() != self.args.parent_pid:
            raise RuntimeError('Tiny worker parent identity differs')
        if self.args.mode == 'leaf':
            self.touch()
            publish(self.root/'LEAF_READY.json', dict(nonce=self.args.nonce, pid=os.getpid(),
                parentPid=os.getppid(), sourceSha256=self.source, touchedBytes=TOUCH_BYTES))
            if self.sleep_or_exit():
                self.natural_ack()
            return 0
        token = self.wait_file('START.json')
        if token != dict(nonce=self.args.nonce, pid=os.getpid(), supervisorPid=os.getppid()):
            raise RuntimeError('Tiny START identity differs')
        self.touch()
        command = [sys.executable, '-I', '-S', '-B', str(Path(__file__).resolve()), '--root', str(self.root),
            '--mode', 'leaf', '--parent-pid', str(os.getpid()), '--nonce', self.args.nonce,
            '--source-sha256', self.source]
        with subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS) as leaf:
            self.leaf_pid = leaf.pid
            ready = self.wait_file('LEAF_READY.json')
            if (ready.get('pid') != leaf.pid or ready.get('parentPid') != os.getpid()
                    or ready.get('sourceSha256') != self.source or ready.get('touchedBytes') != TOUCH_BYTES):
                raise RuntimeError('Tiny leaf identity differs')
            publish(self.root/'READY.json', dict(nonce=self.args.nonce, pid=os.getpid(),
                supervisorPid=os.getppid(), leafPid=leaf.pid, sourceSha256=self.source,
                touchedBytes=2*TOUCH_BYTES))
            natural = self.sleep_or_exit()
            # Natural case waits for the leaf; forced cases die on Job close.
            if self.root.name == 'natural':
                if leaf.wait(timeout=.75) != 0:
                    raise RuntimeError('Tiny leaf did not exit naturally')
                if natural:
                    self.natural_ack()
        return 0

    def sleep_or_exit(self):
        if self.root.name == 'natural':
            request = self.wait_file('EXIT_REQUEST.json')
            if request != dict(nonce=self.args.nonce, kind='natural-exit',
                    childPid=os.getpid() if self.args.mode == 'parent' else os.getppid(),
                    leafPid=self.leaf_pid if self.args.mode == 'parent' else os.getpid()):
                raise RuntimeError('Tiny natural exit request identity differs')
            return True
        finish = self.deadline
        while time.perf_counter() < finish:
            time.sleep(.025)
        return False

    def natural_ack(self):
        publish(self.root/('NATURAL_EXIT_'+self.args.mode.upper()+'.json'),
            dict(nonce=self.args.nonce, pid=os.getpid(), kind=self.args.mode))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--mode', choices=('parent', 'leaf'), required=True)
    parser.add_argument('--parent-pid', type=int, required=True)
    parser.add_argument('--nonce', required=True)
    parser.add_argument('--source-sha256', required=True)
    return TinyWorker(parser.parse_args()).run()


if __name__ == '__main__':
    raise SystemExit(main())
