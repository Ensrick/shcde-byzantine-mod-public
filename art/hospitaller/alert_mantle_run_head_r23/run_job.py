"""Persist a headless producer's log and exit status across chat interruptions."""
import argparse
import datetime
import json
import os
from pathlib import Path
import subprocess
import sys
import time


def stamp():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def save(path, value):
    temporary = path.with_suffix('.pending')
    temporary.write_text(json.dumps(value, indent=2) + '\n')
    temporary.replace(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('command', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command
    if command and command[0] == '--':
        command = command[1:]
    assert command
    args.out.mkdir(parents=True, exist_ok=False)
    record = dict(started=stamp(), runner_pid=os.getpid(), command=command,
                  cwd=str(Path.cwd()), state='RUNNING')
    started = time.monotonic()
    try:
        with (args.out/'producer.log').open('w', encoding='utf-8') as log:
            process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT,
                                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            record['producer_pid'] = process.pid
            save(args.out/'started.json', record)
            code = process.wait()
        record.update(exit_code=code, state='SUCCEEDED' if code == 0 else 'FAILED')
    except Exception as error:
        record.update(exit_code=None, state='FAILED', error=repr(error))
    record.update(finished=stamp(), elapsed_seconds=time.monotonic()-started)
    save(args.out/'completed.json', record)
    return 0 if record['exit_code'] == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
