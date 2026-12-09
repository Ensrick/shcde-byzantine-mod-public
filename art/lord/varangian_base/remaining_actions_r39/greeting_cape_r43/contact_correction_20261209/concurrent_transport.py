"""Bind the R43 greeting trial to a headroom-based CPU admission policy.

The existing controller, guardians and manifests remain frozen. This builder
creates a separate controller pair for the same worker and stage. Existing
Blender processes are counted conservatively and are never opened or changed.
"""
import argparse
import hashlib
import json
from pathlib import Path
import time

import transport


SCHEMA = 'lord_r43_contact_correction_shared_cpu/1'
LEGACY_SHA = '4185e4c0718a6e32fb60a57f8407f9050c7f13553bc3fef0ee2ccc2454aad557'
MAX_OTHER_BLENDER = 2
JOB_GIB = 3
PHYSICAL_FLOOR_GIB = 4
COMMIT_FLOOR_GIB = 6
# Count existing workload in measured available memory. Before adding this
# Job, budget its entire commit cap toward either resource plus 2 GiB physical
# and 7 GiB commit fluctuation allowance above the existing runtime floors.
INITIAL_PHYSICAL_GIB = PHYSICAL_FLOOR_GIB + JOB_GIB + 2
INITIAL_COMMIT_GIB = COMMIT_FLOOR_GIB + JOB_GIB + 7


def census_floor(reference):
    count = reference.get('processCount')
    stamp = reference.get('captured_utc_ms')
    transport.require(type(count) is int and count > 0 and type(stamp) is int,
                      'A current independent host census is required')
    transport.require(0 <= time.time_ns() // 1_000_000 - stamp <= 120_000,
                      'Independent host census is stale or from the future')
    return max(1, count - max(24, count // 6))


def controller_source(worker_hash, floor, base=None):
    code = transport.controller_source(worker_hash) if base is None else base
    code = transport.replace_once(code, repr(transport.SCHEMA), repr(SCHEMA))
    code = transport.replace_once(
        code, "value['scope_process_minimum'] >= 341",
        f"value['scope_process_minimum'] == {floor}")
    code = transport.replace_once(
        code, "    require(type(minimum) is int and minimum >= 341, 'Dated full-host scope floor cannot be lowered')",
        f"    require(type(minimum) is int and minimum == {floor}, 'Scope differs from the independent host census')")
    code = transport.replace_once(code,
        "        return {'count': len(names), 'blenders': [dict(pid=p, exe=n) for p, n in names\n"
        "                                                  if n.casefold() == 'blender.exe']}",
        "        host_names = {name.casefold() for _, name in names}\n"
        "        visible_system = any(pid == 4 and name.casefold() == 'system' for pid, name in names)\n"
        "        return {'count': len(names),\n"
        "                'host_system_visible': visible_system and {'wininit.exe', 'services.exe', 'lsass.exe'} <= host_names,\n"
        "                'blenders': [dict(pid=pid, exe=name) for pid, name in names if name.casefold() == 'blender.exe']}")
    code = transport.replace_once(code,
        "            and type(census.get('blenders')) is list\n",
        "            and census.get('host_system_visible') is True\n"
        "            and type(census.get('blenders')) is list\n")
    code = transport.replace_once(code,
        "    physical, commit = (4*GIB, 6*GIB) if fixture else (9*GIB, 16*GIB)",
        f"    physical, commit = (4*GIB, 6*GIB) if fixture else ({INITIAL_PHYSICAL_GIB}*GIB, {INITIAL_COMMIT_GIB}*GIB)")
    code = transport.replace_once(code,
        "            and (fixture or not census['blenders']))",
        f"            and (fixture or len(census['blenders']) <= {MAX_OTHER_BLENDER}))")
    code = controller_heartbeats(code)
    compile(code, 'shared-envelope.py', 'exec')
    return code


def host_source(worker_hash, floor, base=None):
    code = transport.host_source(worker_hash) if base is None else base
    code = transport.replace_once(code, transport.SCHEMA, SCHEMA)
    code = transport.replace_once(code,
        "    Require ((IntegerValue $Manifest.scope_process_minimum 'Process visibility floor') -ge 341) 'Original process floor remains required'",
        f"    Require ((IntegerValue $Manifest.scope_process_minimum 'Process visibility floor') -eq {floor}) 'Independent live census floor differs'")
    code = transport.replace_once(code, '$MinimumProcessCount -ge 341', f'$MinimumProcessCount -eq {floor}')
    code = transport.replace_once(code,
        "$census.blenders -is [array] -and $census.blenders.Count -eq 0 -and",
        f"$census.host_system_visible -is [bool] -and $census.host_system_visible -and\n"
        f"        $census.blenders -is [array] -and $census.blenders.Count -le {MAX_OTHER_BLENDER} -and")
    code = transport.replace_once(code, 'Fresh full-host zero-Blender visibility is unproved',
                                  'Fresh full-host visibility or Blender overlap limit refused')
    return host_heartbeats(code)


def controller_heartbeats(code):
    """Bound retry to the original verified heartbeat's own freshness."""
    code = transport.replace_once(code, 'def sharing_retry(', 'class HandshakeDeadline(TimeoutError):\n    pass\n\n\ndef sharing_retry(')
    deadline_error = "raise TimeoutError('JSON I/O exceeded250ms deadline')"
    transport.require(code.count(deadline_error) == 2, 'Changed handshake deadline anchors')
    code = code.replace(deadline_error, "raise HandshakeDeadline('JSON I/O exceeded250ms deadline')")
    code = transport.replace_once(code, '\n\ndef build_command(', '''

def transient_heartbeat_io(error):
    code = getattr(error, 'winerror', None)
    return isinstance(error, HandshakeDeadline) or code in (2, 32, 33) or (code is None and error.errno == 2)


def check_published_heartbeat(previous, nonce, error):
    if previous is None or not transient_heartbeat_io(error):
        raise error
    fresh_heartbeat(previous, nonce, utc_ms())


def build_command(''')
    code = transport.replace_once(code,
        "        fresh_heartbeat(read_handshake(packet['controller_heartbeat'], 65536), nonce, utc_ms())\n"
        "        write(out/'GUARDIAN_READY.json'",
        "        cached_heartbeat = read_handshake(packet['controller_heartbeat'], 65536)\n"
        "        fresh_heartbeat(cached_heartbeat, nonce, utc_ms())\n"
        "        write(out/'GUARDIAN_READY.json'")
    code = transport.replace_once(code,
        "                fresh_heartbeat(read_handshake(packet['controller_heartbeat'], 65536), nonce, utc_ms())",
        "                try:\n"
        "                    current_heartbeat = read_handshake(packet['controller_heartbeat'], 65536)\n"
        "                except OSError as error:\n"
        "                    check_published_heartbeat(cached_heartbeat, nonce, error)\n"
        "                    result['heartbeat_read_retries'] = result.get('heartbeat_read_retries', 0) + 1\n"
        "                else:\n"
        "                    fresh_heartbeat(current_heartbeat, nonce, utc_ms())\n"
        "                    cached_heartbeat = current_heartbeat")
    code = transport.replace_once(code,
        "\n    heartbeat(packet['controller_heartbeat'], nonce)",
        "\n    published_heartbeat = {'nonce': nonce, 'utc_ms': utc_ms()}\n"
        "    write(packet['controller_heartbeat'], published_heartbeat)")
    code = transport.replace_once(code, '        admission_ticket = None\n',
                                 '        admission_ticket = None\n        last_heartbeat_attempt = time.perf_counter()\n')
    code = transport.replace_once(code,
        "                if not stale_started:\n                    heartbeat(packet['controller_heartbeat'], nonce)",
        "                if not stale_started and now-last_heartbeat_attempt >= .5:\n"
        "                    last_heartbeat_attempt = now\n"
        "                    current_heartbeat = {'nonce': nonce, 'utc_ms': utc_ms()}\n"
        "                    try:\n"
        "                        write(packet['controller_heartbeat'], current_heartbeat)\n"
        "                    except OSError as error:\n"
        "                        check_published_heartbeat(published_heartbeat, nonce, error)\n"
        "                        result['heartbeat_write_retries'] = result.get('heartbeat_write_retries', 0) + 1\n"
        "                    else:\n"
        "                        published_heartbeat = current_heartbeat")
    return transport.replace_once(code,
        "                if not fixture and request_path.exists():",
        "                if not fixture and admission_ticket is None and request_path.exists():")


def host_heartbeats(code):
    code = transport.replace_once(code, '$hostClock = [Diagnostics.Stopwatch]::StartNew()',
        "$hostClock = [Diagnostics.Stopwatch]::StartNew()\n"
        "$hostHeartbeatClock = [Diagnostics.Stopwatch]::StartNew()\n"
        "$lastHostHeartbeat = $null\n"
        "$lastControllerStamp = $null\n"
        "$hostHeartbeatRetries = 0\n"
        "$controllerHeartbeatRetries = 0")
    code = transport.replace_once(code,
        "            Require ($retryClock.Elapsed.TotalMilliseconds -le 250) 'Dynamic JSON read exceeded250ms'",
        "            if ($retryClock.Elapsed.TotalMilliseconds -gt 250) { throw [TimeoutException]::new('Dynamic JSON read exceeded250ms') }")
    code = transport.replace_span(code, 'function CheckControllerHeartbeat {', '\nfunction CheckGuardianReady {', '''function TestTransientHeartbeatIo([Exception]$ErrorCause) {
    while ($null -ne $ErrorCause.InnerException) { $ErrorCause = $ErrorCause.InnerException }
    return ($ErrorCause -is [TimeoutException] -or
        ($ErrorCause -is [IO.IOException] -and ($ErrorCause.HResult -band 0xffff) -in @(2, 32, 33)))
}

function CheckControllerHeartbeat {
    try { $row = ReadSmallJson $request.controller_heartbeat }
    catch {
        if (-not $startPublished -or $null -eq $script:lastControllerStamp -or
            -not (TestTransientHeartbeatIo $_.Exception)) { throw }
        $age = (UtcMilliseconds) - $script:lastControllerStamp
        if ($age -lt 0 -or $age -gt 5000) { throw }
        $script:controllerHeartbeatRetries++
        return
    }
    Require ($row.Contains('nonce') -and $row.nonce -ceq $nonce -and $row.Contains('utc_ms')) 'Controller heartbeat identity differs'
    $stamp = IntegerValue $row.utc_ms 'Controller heartbeat utc_ms'
    $age = (UtcMilliseconds) - $stamp
    Require ($age -ge 0 -and $age -le 5000) 'Controller heartbeat is stale or from the future'
    $script:lastControllerStamp = $stamp
}
''')
    code = transport.replace_once(code, '        $stream.Flush($true)',
                                  "        $stream.Flush($Name -cne 'HOST_HEARTBEAT.json')")
    for check in ('-lt', '-le'):
        old = f"Require ($ioClock.Elapsed.TotalMilliseconds {check} 250) 'JSON publication exceeded250ms'"
        compare = {'-lt': '-ge', '-le': '-gt'}[check]
        code = transport.replace_once(code, old,
            f"if ($ioClock.Elapsed.TotalMilliseconds {compare} 250) {{ throw [TimeoutException]::new('JSON publication exceeded250ms') }}")
    code = transport.replace_once(code, "        Publish 'HOST_HEARTBEAT.json' ([ordered]@{",
        "        if ($exitProven -or $null -eq $lastHostHeartbeat -or $hostHeartbeatClock.Elapsed.TotalMilliseconds -ge 500) {\n"
        "        $currentHeartbeat = [ordered]@{")
    code = transport.replace_once(code,
        '            WatchdogReason = $watchdogReason; exit_proven = $exitProven})',
        '''            WatchdogReason = $watchdogReason; exit_proven = $exitProven}
        try {
            Publish 'HOST_HEARTBEAT.json' $currentHeartbeat
            $lastHostHeartbeat = $currentHeartbeat.utc_ms
        }
        catch {
            if ($null -eq $lastHostHeartbeat -or -not (TestTransientHeartbeatIo $_.Exception)) { throw }
            $age = (UtcMilliseconds) - $lastHostHeartbeat
            if ($age -lt 0 -or $age -gt 5000) { throw }
            $hostHeartbeatRetries++
        }
        finally { $hostHeartbeatClock.Restart() }
        }''')
    return transport.replace_once(code,
        '        exit_proven = $exitProven; exit_code = $childExit; disposed = $disposed; WatchdogReason = $watchdogReason;',
        '        exit_proven = $exitProven; exit_code = $childExit; disposed = $disposed; WatchdogReason = $watchdogReason;\n'
        '        host_heartbeat_io_retries = $hostHeartbeatRetries; controller_heartbeat_io_retries = $controllerHeartbeatRetries;')


def build(stage, census_path):
    transport.require(transport.sha(Path(transport.__file__)) == LEGACY_SHA,
                      'Existing trial transport differs from its frozen source')
    original_path = transport.PRIVATE / 'launch' / (stage + '.json')
    original = transport.read(original_path)
    transport.require(original['schema'] == transport.SCHEMA and original['stage'] == stage,
                      'Prepare the original stage manifest first')
    worker = transport.HERE / 'native_worker.py'
    worker_hash = transport.sha(worker)
    original_pair = transport.PRIVATE / 'transport' / worker_hash
    base_pins = original['input_files']
    transport.require(base_pins[str(worker.resolve())] == worker_hash
                      and all(transport.sha(Path(file)) == expected for file, expected in base_pins.items()),
                      'Original validated stage input bytes changed')
    floor = census_floor(transport.read(census_path))
    python_code = controller_source(worker_hash, floor).encode('utf-8')
    ps_code = host_source(worker_hash, floor).encode('utf-8')
    variant = hashlib.sha256(python_code + ps_code).hexdigest()
    controlled = transport.PRIVATE / 'concurrent' / variant
    controller = controlled / 'envelope.py'
    host = controlled / 'run_host.ps1'
    transport.write_exact(controller, python_code)
    transport.write_exact(host, ps_code)

    # Keep original sources as historical input pins too. The new controller
    # and host are the only executed files changed by this packet.
    transport.require(all(str((original_pair / name).resolve()) in base_pins
                          for name in ('envelope.py', 'run_host.ps1')),
                      'Missing original trial controllers')
    files = dict(base_pins)
    for file in (controller, host, original_path, census_path, Path(__file__)):
        file = file.resolve()
        files[str(file)] = transport.sha(file)
    transport.require(len(files) <= 256, 'Finite stage input map exceeded')
    packet = dict(original, schema=SCHEMA, scope_process_minimum=floor, input_files=files)
    manifest = controlled / ('LAUNCH_' + stage + '.json')
    transport.write_exact(manifest, (json.dumps(packet, indent=2) + '\n').encode('utf-8'))
    return dict(envelope=str(controller), manifest=str(manifest), manifest_sha256=transport.sha(manifest),
                output=str(transport.PRIVATE / 'runs' / stage), inputs=len(files), process_floor=floor,
                maximum_existing_blender=MAX_OTHER_BLENDER,
                admission_physical_gib=INITIAL_PHYSICAL_GIB, admission_commit_gib=INITIAL_COMMIT_GIB,
                runtime_physical_gib=PHYSICAL_FLOOR_GIB, runtime_commit_gib=COMMIT_FLOOR_GIB, job_gib=JOB_GIB)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', choices=transport.STAGES, required=True)
    parser.add_argument('--host-census', type=Path, required=True)
    options = parser.parse_args()
    print(json.dumps(build(options.stage, options.host_census)))


if __name__ == '__main__':
    main()
