"""Freeze the fast Lord trial in the reviewed shared-CPU transport."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import concurrent_transport as shared
import fast_trial as fast
import transport


def retarget(source):
    for old, new in (('lord-greeting-contact-20261209', 'lord-greeting-contact-20261209-fast'),
                     ('cloth_contact1_20261209', 'cloth_contact2_20261209'),
                     ('greeting_cape_r43_contact1', 'greeting_cape_r43_contact2'),
                     ('native_worker.py', 'fast_bootstrap.py')):
        transport.require(old in source, 'Original trial identity missing: ' + old)
        source = source.replace(old, new)
    return source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', choices=transport.STAGES, required=True)
    parser.add_argument('--host-census', type=Path, required=True)
    parser.add_argument('--retry-admission', action='store_true',
                        help='Use a separately frozen 15-second stability window with the same resource floors')
    parser.add_argument('--measured-reserve', action='store_true',
                        help='Allow 8 GiB startup RAM: 4 GiB runtime floor, 3 GiB Job cap and 1 GiB overlap allowance')
    args = parser.parse_args()
    plan_path = fast.PRIVATE / 'plans' / f'{args.stage}.json'
    plan = transport.read(plan_path)
    transport.require(plan['stage'] == args.stage, 'Wrong plan stage')
    scene = Path(plan['scene_path']).resolve()
    transport.require(scene == (transport.BODY if args.stage == 'solve' else fast.CANDIDATE).resolve(),
                      'Only the exact fast trial stage scene is permitted')
    transport.require(transport.sha(Path(transport.__file__)) == shared.LEGACY_SHA, 'Frozen trial transport changed')
    census = transport.read(args.host_census)
    floor = shared.census_floor(census)
    worker = (fast.HERE / 'fast_bootstrap.py').resolve()
    worker_sha = transport.sha(worker)
    controller = shared.controller_source(worker_sha, floor, base=retarget(transport.controller_source(worker_sha)))
    host = shared.host_source(worker_sha, floor, base=retarget(transport.host_source(worker_sha)))
    if args.retry_admission:
        controller = transport.replace_once(controller, 'now-stable >= 60.', 'now-stable >= 15.')
        controller = transport.replace_once(controller, "'stable60s_checked': False", "'required_stable_seconds': 15")
    if args.measured_reserve:
        controller = transport.replace_once(controller, 'else (9*GIB, 16*GIB)', 'else (8*GIB, 16*GIB)')
        host = transport.replace_once(host, '$sample.availablePhysical -ge 9GB', '$sample.availablePhysical -ge 8GB')
        host = transport.replace_once(host, 'Fresh9GiB physical', 'Fresh8GiB physical')
        host = transport.replace_once(host, 'physical_admission_bytes = 9GB', 'physical_admission_bytes = 8GB')
    variant = hashlib.sha256((controller + host).encode('utf-8')).hexdigest()
    code = fast.PRIVATE / 'transport' / variant
    transport.write_exact(code / 'envelope.py', controller.encode('utf-8'))
    transport.write_exact(code / 'run_host.ps1', host.encode('utf-8'))

    files = {}

    def add(path, expected=None):
        path = Path(path).resolve()
        actual = transport.sha(path)
        transport.require(expected is None or expected == actual, 'Input hash differs: ' + path.name)
        files[str(path)] = actual

    for path, digest in plan['input_files'].items():
        add(path, digest)
    for path in (plan_path, Path(__file__), Path(shared.__file__), Path(transport.__file__), args.host_census,
                 code / 'envelope.py', code / 'run_host.ps1', Path(sys.executable), Path(census['pwsh']), worker,
                 fast.HERE / 'native_worker.py', fast.WORKER, fast.HERE / 'fast_trial.py', fast.HERE / 'trial.py',
                 fast.HERE / 'fast_binding.py', fast.HERE / 'reuse_preparation.py'):
        add(path)
    add(transport.ORIGINAL / 'envelope.py', transport.CONTROLLER_SHA)
    add(transport.ORIGINAL / 'run_host.ps1', transport.HOST_SHA)
    add(transport.ORIGINAL / 'cpu_cloth_dispatch.py', '768f71618552110d53e9562707c878d0dcdfd16405936b51ce86dbb85a8c9cf6')
    add(transport.REPO / 'tools/selftest/HiddenDesktopProcess.cs', '62bac34b9e02f14ce3c706d88d02698a53b064e7a92898eb3c58ebe6f1e88408')
    add(transport.REPO / 'runtime/cataphract-export-speed-20261029/system_probe.py', 'e230b8129d2e7c9284bfd61ff98996888238aaa7f6a01cda46f9939b0af97098')
    add(transport.BLENDER, transport.BLENDER_SHA)
    add(scene, plan['scene_sha256'])
    if args.stage == 'render':
        import fast_preview
        for path, digest in fast_preview.required_inputs().items():
            add(path, digest)
        add(Path(fast_preview.__file__))
        transport.require(Path(plan['package_python']).resolve() == Path(sys.executable).resolve(),
                          'Preview must use the admitted packaging Python')
    transport.require(len(files) <= 256, 'Finite input map exceeded')
    packet = dict(schema=shared.SCHEMA, stage=args.stage, input_files=files,
                  python_path=str(Path(sys.executable).resolve()), pwsh_path=str(Path(census['pwsh']).resolve()),
                  output_root=str(fast.PRIVATE / 'runs'), scope_process_minimum=floor,
                  plan_path=str(plan_path), plan_sha256=files[str(plan_path)],
                  scene_path=str(scene), scene_sha256=files[str(scene)])
    suffix = ('-short-window' if args.retry_admission else '') + ('-8gib' if args.measured_reserve else '')
    manifest = fast.PRIVATE / 'launch' / f'{args.stage}{suffix}.json'
    transport.write_exact(manifest, (json.dumps(packet, indent=2) + '\n').encode('utf-8'))
    print(json.dumps(dict(envelope=str(code / 'envelope.py'), manifest=str(manifest),
                          manifest_sha256=transport.sha(manifest), output=str(fast.PRIVATE / 'runs' / args.stage),
                          input_count=len(files), process_floor=floor)))


if __name__ == '__main__':
    main()
