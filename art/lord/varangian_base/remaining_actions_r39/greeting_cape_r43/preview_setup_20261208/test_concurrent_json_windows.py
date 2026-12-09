"""Bounded actual Python-publication/PowerShell-handshake concurrency test.

Only small owned files and two file-I/O PowerShell processes are used. Neither
host script body, Add-Type, Job, tiny fixture, actor nor Blender is executed.
"""
import argparse
import base64
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import time

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]
READS = 4000
WRITES = 1000

READER = r'''
$ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
$tokens=$null; $errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($env:R43_READ_SOURCE,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'Parser error'}
foreach($fn in $ast.FindAll({param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst]},$true)){
    Invoke-Expression $fn.Extent.Text
}
[IO.File]::WriteAllText($env:R43_READER_READY,'ready')
$count=0; $failed=[Collections.Generic.List[object]]::new(); $clock=[Diagnostics.Stopwatch]::StartNew()
for($i=0;$i -lt 4000;$i++){
    if($clock.Elapsed.TotalSeconds -gt 10){throw 'File-only reader exceeded10s'}
    try{
        $row=ReadSmallJson $env:R43_HEARTBEAT_PATH
        if($row.nonce -cne 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa' -or $row.utc_ms -ne 1000){throw 'Changed payload/timestamp'}
        $count++
    }catch{
        $native=$_.Exception
        while($null -ne $native.InnerException){$native=$native.InnerException}
        $failed.Add(@{code=($native.HResult -band 0xffff); type=$native.GetType().FullName; message=$native.Message})
    }
}
@{successes=$count; failures=@($failed); elapsed_seconds=$clock.Elapsed.TotalSeconds} |
    ConvertTo-Json -Depth 6 -Compress | Set-Content -LiteralPath $env:R43_READER_RESULT -Encoding utf8NoBOM
'''


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--pwsh', type=Path, required=True)
    args = parser.parse_args()
    assert os.name == 'nt'
    out = args.out.resolve(); allowed = REPO/'.codex-tmp/lord-greeting-preview-20261208'
    assert out.is_relative_to(allowed) and out != allowed and not out.exists()
    out.mkdir(parents=True)
    spec = importlib.util.spec_from_file_location('_actual_concurrent_json_writer', HERE/'envelope.py')
    e = importlib.util.module_from_spec(spec); spec.loader.exec_module(e)
    old = HERE/'failed_cancel1_sources/run_host.ps1'
    assert sha(old) == '67c2875a73387a1c1642d21fc5aec12b8ecce6fbd13d9362279a66f5ea2cd0a1'
    rows = []
    for label, source in [('old_no_missing_retry', old), ('new_bounded_dynamic_retry', HERE/'run_host.ps1')]:
        case = out/label; case.mkdir()
        path = case/'CONTROLLER_HEARTBEAT.json'
        e.write(path, {'nonce': 'a'*32, 'utc_ms': 1000, 'sequence': 0})
        env = dict(os.environ, R43_READ_SOURCE=str(source), R43_HEARTBEAT_PATH=str(path),
                   R43_READER_READY=str(case/'READY'), R43_READER_RESULT=str(case/'READS.json'))
        command = [str(args.pwsh.resolve()), '-NoLogo', '-NoProfile', '-NonInteractive',
                   '-EncodedCommand', base64.b64encode(READER.encode('utf-16-le')).decode('ascii')]
        began = time.perf_counter(); child = None
        try:
            with (case/'stdout.log').open('xb') as stdout, (case/'stderr.log').open('xb') as stderr:
                child = subprocess.Popen(command, cwd=REPO, env=env, stdin=subprocess.DEVNULL,
                    stdout=stdout, stderr=stderr,
                    creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            while not (case/'READY').exists():
                assert child.poll() is None and time.perf_counter()-began < 4, 'Reader did not become ready'
                time.sleep(.005)
            for sequence in range(1, WRITES+1):
                assert time.perf_counter()-began < 12, 'File-only producer exceeded12s'
                e.write(path, {'nonce': 'a'*32, 'utc_ms': 1000, 'sequence': sequence})
                time.sleep(.001)
            child.wait(timeout=max(.1, 14-(time.perf_counter()-began)))
            assert child.returncode == 0, (case/'stderr.log').read_text('utf-8')
            observed = e.read(case/'READS.json')
            assert observed['successes']+len(observed['failures']) == READS
            if label.startswith('new'):
                assert observed['successes'] == READS and not observed['failures'], observed
            rows.append({'case': label, 'source_sha256': sha(source), 'replacements': WRITES,
                         'actual_reader': observed,
                         'status': ('OLD_RED_REPRODUCED' if observed['failures'] else
                                    'OLD_RACE_NOT_REPRODUCED') if label.startswith('old') else 'NEW_GREEN'})
        finally:
            if child is not None and child.poll() is None:
                child.kill(); child.wait(timeout=3)  # Only the created file-I/O process handle.
    receipt = {'schema': 'lord_r43_concurrent_handshake_file_regression/1',
               'status': 'PASS_ACTUAL_CONCURRENT_FILE_IO_ONLY', 'cases': rows,
               'python_writer_sha256': sha(HERE/'envelope.py'), 'auxiliary_file_io_ps_processes': 2,
               'Job_fixture_runs': 0, 'AddType_calls': 0, 'blender_launches': 0,
               'coverage': 'Actual production Python write and AST-extracted old/new PS ReadSmallJson; '
                           'bounded repeated publication, unchanged nonce/timestamp. No Job/guardian lifecycle or cloth qualification.'}
    e.write(out/'REGRESSION.json', receipt)
    print(json.dumps({'receipt': str(out/'REGRESSION.json'), 'sha256': sha(out/'REGRESSION.json'),
                      'old_failures': len(rows[0]['actual_reader']['failures']),
                      'new_failures': len(rows[1]['actual_reader']['failures'])}))


if __name__ == '__main__':
    main()
