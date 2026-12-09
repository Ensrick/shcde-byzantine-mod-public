"""Freeze the one staged Lord trial in the previously exercised CPU envelope.

This copies only the two immutable controller sources into a private output and
changes their command allowlists. It never runs a process or writes an asset.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]
PRIVATE = REPO / '.codex-tmp/lord-greeting-contact-20261209'
ORIGINAL = HERE.parent / 'preview_setup_20261208'
CONTROLLER_SHA = '13d1fce513d8ac2de9898583a14ab0a49a5811de26281b0438177e05b65fbfbd'
HOST_SHA = '6ae368697f9b22c6a3f344269c0c0e3913fa63b7ff508e8305148fe3927cc6f0'
SCHEMA = 'lord_r43_contact_correction_staged_cpu/1'
BLENDER = Path('C:/Program Files/Blender Foundation/Blender 4.4/blender.exe')
BLENDER_SHA = 'fd21f4b9f9e7ae317d5bb7f27eada83aab3952cb27e245d0e3f8ab810eb277b5'
BODY = Path('D:/CodexArtWork/Lord_Greeting_R42/actor_v7_keys_diagnostic/Lord_R42_Unarmed_Greeting_Diagnostic.blend')
BODY_SHA = '6d442b4e4a01992939c1c065efba8d5774eff2333c9b9bd7c1037b35a2f0b1bf'
CANDIDATE = Path('D:/CodexArtBackups/lord-varangian/greeting_cape_r43/greeting_cape_r43_contact1/Lord_R39_greeting_cape_r43_contact1_Cape.blend')
AUDIT = Path('D:/CodexArtWork/Lord_Greeting_Cape_R43/cloth_contact1_20261209/saved_audit/RESULTS.json')
STAGES = ('solve', 'audit', 'render')


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def source(path, expected):
    require(sha(path) == expected, 'Exact exercised base changed: ' + path.name)
    return path.read_text(encoding='utf-8')


def replace_once(text, old, new):
    require(text.count(old) == 1, 'Exercised source anchor changed: ' + old[:100])
    return text.replace(old, new)


def replace_span(text, start, end, new):
    require(text.count(start) == text.count(end) == 1, 'Exercised source span changed: ' + start)
    left = text.index(start)
    right = text.index(end, left)
    return text[:left] + new + text[right:]


def controller_source(worker_sha):
    code = source(ORIGINAL / 'envelope.py', CONTROLLER_SHA)
    code = replace_once(code, 'REPO = OWN.parents[5]', 'REPO = OWN.parents[3]')
    code = replace_once(code, 'R43 = OWN.parent',
                        "R43 = REPO / 'art/lord/varangian_base/remaining_actions_r39/greeting_cape_r43'")
    code = replace_span(code, 'LEGACY = ', '\n\ndef require(', f'''TRIAL_SCHEMA = {SCHEMA!r}
PRIVATE = REPO / '.codex-tmp/lord-greeting-contact-20261209'
WORKER = R43 / 'contact_correction_20261209/native_worker.py'
WORKER_SHA = {worker_sha!r}
BLENDER = Path({BLENDER.as_posix()!r})
BLENDER_SHA = {BLENDER_SHA!r}
BODY = Path({BODY.as_posix()!r})
BODY_SHA = {BODY_SHA!r}
CANDIDATE = Path({CANDIDATE.as_posix()!r})
AUDIT = Path({AUDIT.as_posix()!r})
STAGES = {STAGES!r}
OWN_CODE = ('envelope.py', 'run_host.ps1')
''')
    code = replace_span(code, 'def validate_manifest(', '\n\ndef load_probe(', '''def verify_render_audit(plan, mapping):
    audit = absolute(plan['audit_receipt_path'])
    require(audit == AUDIT.resolve(), 'Only the trial saved audit may authorize rendering')
    require(mapping.get(str(audit)) == plan['audit_receipt_sha256'], 'Trial audit must be pinned')
    proof = read(audit)
    require(proof.get('source_sha256') == BODY_SHA and proof.get('candidate_sha256') == plan['scene_sha256'],
            'Trial contact evidence belongs to another scene or body')
    require(all(type(proof.get(key)) is int and proof[key] == count for key, count in
                [('actual_saved_integer_contact_frames', 433), ('actual_self_frames', 433),
                 ('raw_replay_half_and_integer_samples', 865)]), 'Complete trial contact evidence required')
    body = proof.get('total_body_crossings'); cloth = proof.get('total_nonadjacent_self_crossings')
    require(type(body) is int and body >= 0 and type(cloth) is int and cloth >= 0, 'Invalid contact counts')
    if plan.get('audit_mode') == 'pass':
        require(proof.get('status') == 'PASS: actual saved scoped geometry; pixels/author pending'
                and body == cloth == 0, 'Only a zero-contact saved PASS authorizes clean review')
    else:
        require(plan.get('audit_mode') == 'measured_reject_diagnostic'
                and proof.get('status') == 'REJECT: actual measured contact(s); no promotion'
                and body + cloth > 0, 'Expected exact measured rejection and diagnostic scope')


def validate_manifest(value, fixture=False):
    require(not fixture and type(value) is dict, 'Trial controller accepts no fixture')
    fields = {'schema', 'input_files', 'python_path', 'pwsh_path', 'output_root',
              'scope_process_minimum', 'stage', 'plan_path', 'plan_sha256',
              'scene_path', 'scene_sha256'}
    require(value.keys() == fields and value['schema'] == TRIAL_SCHEMA, 'Unexpected trial launch manifest')
    stage = value['stage']; require(stage in STAGES, 'Unknown trial stage')
    require(type(value['scope_process_minimum']) is int and value['scope_process_minimum'] >= 341,
            'Permitted full-host visibility floor required')
    mapping = value['input_files']
    require(type(mapping) is dict and 2 <= len(mapping) <= 256, 'Finite input map required')
    require(all(str(absolute(path)) == path for path in mapping), 'Exact normalized input paths required')
    require(len({path.casefold() for path in mapping}) == len(mapping), 'Aliased input path')
    python = absolute(value['python_path']); pwsh = absolute(value['pwsh_path'])
    require(python.name.casefold() == 'python.exe' and os.path.samefile(python, sys.executable),
            'Run with the pinned Python executable')
    require(pwsh.name.casefold() == 'pwsh.exe' and str(python) in mapping and str(pwsh) in mapping,
            'Exact pinned Python and pwsh required')
    require(absolute(value['output_root']) == (PRIVATE / 'runs').resolve(), 'Only the exact trial run root is allowed')
    scene = absolute(value['scene_path']); required = BODY if stage == 'solve' else CANDIDATE
    require(scene == required.resolve(), 'Only the stage-specific scene may be opened')
    if stage == 'solve':
        require(value['scene_sha256'] == BODY_SHA, 'Original greeting actor SHA changed')
    plan = absolute(value['plan_path'])
    require(plan == (PRIVATE / 'plans' / (stage + '.json')).resolve(), 'Only the exact trial stage plan is allowed')
    must = {str(HIDDEN.resolve()): HIDDEN_SHA, str(PROBE.resolve()): PROBE_SHA,
            str(BLENDER.resolve()): BLENDER_SHA, str(WORKER.resolve()): WORKER_SHA,
            str(scene): value['scene_sha256'], str(plan): value['plan_sha256']}
    must.update({str(OWN / name): digest(OWN / name) for name in OWN_CODE})
    for path, expected in must.items():
        require(mapping.get(path) == expected, 'Missing exact trial source or authority pin: ' + path)
    verify_files(mapping)
    frozen = read(plan)
    require(frozen['stage'] == stage and absolute(frozen['scene_path']) == scene
            and frozen['scene_sha256'] == value['scene_sha256'], 'Stage plan scene/identity differs')
    for path, expected in frozen.get('input_files', {}).items():
        require(mapping.get(str(absolute(path))) == expected, 'Plan dependency omitted from launch closure: ' + path)
    if stage == 'render':
        verify_render_audit(frozen, mapping)
    return value
''')
    code = replace_span(code, 'def build_command(', '\n\ndef guardian(', '''def build_command(manifest, out, nonce, fixture=None):
    require(fixture is None and re.fullmatch('[0-9a-f]{32}', nonce or '') is not None,
            'Only a real nonce-bound trial stage may launch')
    return {'exe': str(BLENDER.resolve()), 'cwd': str(REPO), 'arguments':
            ['--factory-startup', '-b', manifest['scene_path'], '-t', '2', '--python-exit-code', '1',
             '--python', str(WORKER.resolve()), '--', '--plan', manifest['plan_path'],
             '--expected-plan-sha256', manifest['plan_sha256']]}
''')
    code = replace_once(code,
        "    render = not fixture and manifest['schema'] == DIAGNOSTIC_RENDER_SCHEMA\n"
        "    media = not fixture and manifest['schema'] == MEDIA_SCHEMA\n",
        "    require(not fixture, 'No fixture stages use this trial controller')\n")
    code = replace_once(code, "12 if fixture else 300 if media else 1500 if render else 1600", '1500')
    code = replace_once(code, "    if render or media:\n        env.update(NUMEXPR_NUM_THREADS='2', CUDA_VISIBLE_DEVICES='-1', HIP_VISIBLE_DEVICES='-1', ROCR_VISIBLE_DEVICES='-1')",
                             "    env.update(NUMEXPR_NUM_THREADS='2', CUDA_VISIBLE_DEVICES='-1', HIP_VISIBLE_DEVICES='-1', ROCR_VISIBLE_DEVICES='-1')")
    code = replace_span(code, "            result.update(status='QUALIFIED_TINY_NATURAL_EXIT_ONLY'", '        require(digest(packet_path)',
        "            result.update(status='TRIAL_STAGE_COMPLETED; NO_GAME_OR_EXPORT_AUTHORITY',\n"
        "                          stage=manifest['stage'], real_job_admitted=True, host=host_result)\n")
    code = replace_once(code, "    mode.add_argument('--fixture', choices=('natural', 'cancel', 'stale'))\n", "    parser.set_defaults(fixture=None)\n")
    compile(code, 'envelope.py', 'exec')
    return code


def host_source(worker_sha):
    code = source(ORIGINAL / 'run_host.ps1', HOST_SHA)
    code = replace_span(code, '    $audRole =', '    $root =', f'''    Require (-not $Request.fixture -and $null -eq $Request.fixture_case) 'Only real trial stages are permitted'
    Require ($Manifest.schema -ceq '{SCHEMA}') 'Expected the exact trial schema'
    $fields = @('schema', 'input_files', 'python_path', 'pwsh_path', 'output_root', 'scope_process_minimum',
        'stage', 'plan_path', 'plan_sha256', 'scene_path', 'scene_sha256')
    foreach ($field in $fields) {{ Require ($Manifest.Contains($field)) ('Trial manifest field missing: ' + $field) }}
    Require ($Manifest.Count -eq $fields.Count) 'Unexpected trial manifest fields'
    Require ($Manifest.stage -is [string] -and $Manifest.stage -cin @('solve', 'audit', 'render')) 'Unsupported trial stage'
    Require ((IntegerValue $Manifest.scope_process_minimum 'Process visibility floor') -ge 341) 'Original process floor remains required'
''')
    code = replace_once(code,
        "    $out = AbsolutePath $Request.out 'Request output'",
        "    $private = [IO.Path]::Combine($repoAbsolute, '.codex-tmp', 'lord-greeting-contact-20261209')\n"
        "    Require ([StringComparer]::OrdinalIgnoreCase.Equals($root, [IO.Path]::Combine($private, 'runs'))) 'Only the exact trial run root is allowed'\n"
        "    $out = AbsolutePath $Request.out 'Request output'")
    code = replace_span(code, "    foreach ($name in @('envelope.py', 'run_host.ps1', 'tiny_fixture.py'))", '    Require ($Request.command.arguments.Count -eq', f'''    foreach ($name in @('envelope.py', 'run_host.ps1')) {{
        Require ($manifestInputs.ContainsKey([IO.Path]::Combine($own, $name))) ('Required trial source SHA pin missing: ' + $name)
    }}
    Require ($Request.command -is [Collections.IDictionary] -and $Request.command.arguments -is [array]) 'Exact command object and argument array required'
    $blender = [IO.Path]::GetFullPath('{BLENDER.as_posix()}')
    Require ($manifestInputs.ContainsKey($blender) -and $manifestInputs[$blender] -ceq '{BLENDER_SHA}') 'Exact Blender runtime changed'
    Require ([StringComparer]::OrdinalIgnoreCase.Equals((AbsolutePath $Request.command.exe 'Requested executable'), $blender)) 'Only the pinned Blender runtime may be started'
    Require ([StringComparer]::OrdinalIgnoreCase.Equals((AbsolutePath $Request.command.cwd 'Requested working directory'), $repoAbsolute)) 'Requested working directory escaped the repository'
    $worker = [IO.Path]::Combine($repoAbsolute, 'art', 'lord', 'varangian_base', 'remaining_actions_r39', 'greeting_cape_r43', 'contact_correction_20261209', 'native_worker.py')
    Require ($manifestInputs.ContainsKey($worker) -and $manifestInputs[$worker] -ceq '{worker_sha}') 'Exact native trial worker changed'
    $plan = AbsolutePath $Manifest.plan_path 'Trial stage plan'
    Require ([StringComparer]::OrdinalIgnoreCase.Equals($plan, [IO.Path]::Combine($private, 'plans', ($Manifest.stage + '.json')))) 'Trial stage plan path differs'
    $scene = AbsolutePath $Manifest.scene_path 'Trial stage scene'
    $allowedScene = if ($Manifest.stage -ceq 'solve') {{ [IO.Path]::GetFullPath('{BODY.as_posix()}') }}
        else {{ [IO.Path]::GetFullPath('{CANDIDATE.as_posix()}') }}
    Require ([StringComparer]::OrdinalIgnoreCase.Equals($scene, $allowedScene)) 'Unexpected scene for trial stage'
    if ($Manifest.stage -ceq 'solve') {{ Require ($Manifest.scene_sha256 -ceq '{BODY_SHA}') 'Original greeting actor SHA changed' }}
    foreach ($pair in @(@{{path=$scene; digest=$Manifest.scene_sha256}}, @{{path=$plan; digest=$Manifest.plan_sha256}})) {{
        Require ($pair.digest -is [string] -and $pair.digest -cmatch '\\A[0-9a-f]{{64}}\\z' -and
            $manifestInputs.ContainsKey($pair.path) -and $manifestInputs[$pair.path] -ceq $pair.digest) 'Trial scene/plan must have exact SHA pins'
    }}
    $expectedArgs = @('--factory-startup', '-b', $scene, '-t', '2', '--python-exit-code', '1',
        '--python', $worker, '--', '--plan', $plan, '--expected-plan-sha256', $Manifest.plan_sha256)
''')
    code = replace_span(code, 'function ValidateDiagnosticRenderAuditReceipt(', 'function StreamSha(', '')
    code = replace_once(code,
        "[string[]]@($PSScriptRoot, '..', '..', '..', '..', '..', '..', 'tools', 'selftest', 'HiddenDesktopProcess.cs')",
        "[string[]]@($PSScriptRoot, '..', '..', '..', '..', 'tools', 'selftest', 'HiddenDesktopProcess.cs')")
    code = replace_span(code, '    $renderRole = -not $request.fixture', '    $allowlistedStaleFixture = $request.fixture',
        "    Require ($childWall -eq 1500) 'Trial stage retains the exact1500-second native wall cap'\n")
    code = replace_span(code, '    if ($renderRole -or $mediaRole) {\n        # Static proof', "    Require ((StreamSha $packetStream) -ceq $packetSha) 'Immutable packet changed before compilation'", f'''    function ReadTrialInput([string]$Path) {{
        Require ($inputStreams.ContainsKey($Path)) 'Trial proof must be an already retained input'
        $stream = $inputStreams[$Path]
        Require ($stream.Length -gt 0 -and $stream.Length -le 2MB) 'Trial proof exceeds the2MiB budget'
        $stream.Position = 0
        $reader = [IO.StreamReader]::new($stream, [Text.UTF8Encoding]::new($false,$true), $true, 4096, $true)
        try {{ $rawTrialInput = $reader.ReadToEnd() }} finally {{ $reader.Dispose() }}
        return ConvertFrom-Json -InputObject $rawTrialInput -AsHashtable -Depth 16
    }}
    $planPath = AbsolutePath $supportingManifest.plan_path 'Trial stage plan'
    $trialPlan = ReadTrialInput $planPath
    Require ($trialPlan.stage -ceq $supportingManifest.stage -and
        [StringComparer]::OrdinalIgnoreCase.Equals((AbsolutePath $trialPlan.scene_path 'Trial plan scene'), $supportingManifest.scene_path) -and
        $trialPlan.scene_sha256 -ceq $supportingManifest.scene_sha256) 'Retained trial plan scene/role differs'
    if ($supportingManifest.stage -ceq 'render') {{
        $auditPath = AbsolutePath $trialPlan.audit_receipt_path 'Trial audit receipt'
        Require ([StringComparer]::OrdinalIgnoreCase.Equals($auditPath, [IO.Path]::GetFullPath('{AUDIT.as_posix()}'))) 'Only the exact trial audit path is allowed'
        $auditProof = ReadTrialInput $auditPath
        Require ((StreamSha $inputStreams[$auditPath]) -ceq $trialPlan.audit_receipt_sha256 -and
            $auditProof.source_sha256 -ceq '{BODY_SHA}' -and $auditProof.candidate_sha256 -ceq $trialPlan.scene_sha256) 'Retained trial audit source/hash differs'
        Require ((IntegerValue $auditProof.actual_saved_integer_contact_frames 'Body contact phases') -eq 433 -and
            (IntegerValue $auditProof.actual_self_frames 'Self contact phases') -eq 433 -and
            (IntegerValue $auditProof.raw_replay_half_and_integer_samples 'Replay samples') -eq 865) 'Full saved trial contact evidence required'
        $bodyContacts = IntegerValue $auditProof.total_body_crossings 'Body contacts'
        $selfContacts = IntegerValue $auditProof.total_nonadjacent_self_crossings 'Self contacts'
        Require ($bodyContacts -ge 0 -and $selfContacts -ge 0) 'Invalid trial counts'
        if ($trialPlan.audit_mode -ceq 'pass') {{
            Require ($auditProof.status -ceq 'PASS: actual saved scoped geometry; pixels/author pending' -and
                $bodyContacts -eq 0 -and $selfContacts -eq 0) 'Clean review requires a full zero-contact PASS'
        }} else {{
            Require ($trialPlan.audit_mode -ceq 'measured_reject_diagnostic' -and
                $auditProof.status -ceq 'REJECT: actual measured contact(s); no promotion' -and
                ($bodyContacts -gt 0 -or $selfContacts -gt 0)) 'Measured contact rejection may only be rendered for diagnosis'
        }}
    }}
''')
    code = replace_span(code, '    if ($renderRole -or $mediaRole) {\n        # Render/media-only', '    MeasureWorkingSets $false\n    if (-not $request.fixture) {', '''    foreach ($name in @('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS')) {
        $childEnvironment[$name] = '2'
    }
    foreach ($name in @('CUDA_VISIBLE_DEVICES', 'HIP_VISIBLE_DEVICES', 'ROCR_VISIBLE_DEVICES')) {
        $childEnvironment[$name] = '-1'
    }
''')
    return code


def write_exact(path, data):
    if path.exists():
        require(data == path.read_bytes(), 'Existing derived bytes differ: ' + str(path))
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', choices=STAGES, required=True)
    parser.add_argument('--host-census', type=Path, required=True)
    parser.add_argument('--dependencies', type=Path, action='append', default=[])
    args = parser.parse_args()
    plan_path = PRIVATE / 'plans' / (args.stage + '.json')
    require(plan_path.resolve() == plan_path, 'Trial plan may not resolve outside the exact leaf')
    plan = read(plan_path)
    require(plan.get('stage') == args.stage, 'Transport stage and plan stage differ')
    scene = Path(plan['scene_path']).resolve()
    require(scene == (BODY if args.stage == 'solve' else CANDIDATE).resolve(), 'Stage has an invalid opener')
    census = read(args.host_census)
    count = census['processCount']
    require(type(count) is int and count >= 341, 'Permitted full-host census required')
    worker = HERE / 'native_worker.py'
    worker_sha = sha(worker)
    controlled = PRIVATE / 'transport' / worker_sha
    write_exact(controlled / 'envelope.py', controller_source(worker_sha).encode('utf-8'))
    write_exact(controlled / 'run_host.ps1', host_source(worker_sha).encode('utf-8'))
    files = {}

    def add(path, expected=None):
        path = Path(path).resolve()
        actual = sha(path)
        require(expected is None or actual == expected, 'Input sha differs: ' + str(path))
        require(str(path) not in files or files[str(path)] == actual, 'Conflicting duplicate input pin')
        files[str(path)] = actual

    for path in (Path(__file__), args.host_census, plan_path, Path(sys.executable), Path(census['pwsh']),
                 controlled / 'envelope.py', controlled / 'run_host.ps1'):
        add(path)
    add(worker, worker_sha)
    add(ORIGINAL / 'envelope.py', CONTROLLER_SHA)
    add(ORIGINAL / 'run_host.ps1', HOST_SHA)
    add(REPO / 'tools/selftest/HiddenDesktopProcess.cs',
        '62bac34b9e02f14ce3c706d88d02698a53b064e7a92898eb3c58ebe6f1e88408')
    add(REPO / 'runtime/cataphract-export-speed-20261029/system_probe.py',
        'e230b8129d2e7c9284bfd61ff98996888238aaa7f6a01cda46f9939b0af97098')
    add(BLENDER, BLENDER_SHA)
    add(scene, BODY_SHA if args.stage == 'solve' else plan['scene_sha256'])
    require(files[str(scene)] == plan['scene_sha256'], 'Exact opened scene and frozen plan differ')
    if args.stage == 'render':
        require(Path(plan['package_python']).resolve() == Path(sys.executable).resolve(),
                'Render packaging must use the same admitted Python')
        import preview
        for path, expected in preview.required_inputs().items():
            add(path, expected)
        add(HERE / 'preview.py')
        require(Path(plan['audit_receipt_path']).resolve() == AUDIT.resolve(), 'Only the exact trial audit is allowed')
        add(AUDIT, plan['audit_receipt_sha256'])
    for path, expected in plan.get('input_files', {}).items():
        add(path, expected)
    for extra in args.dependencies:
        external = read(extra)
        for path, expected in external.items():
            require(re.fullmatch('[0-9a-f]{64}', expected) is not None, 'Additional input must have an exact SHA')
            add(path, expected)
        add(extra)
    require(len(files) <= 256, 'The finite admission input map may not exceed256 files')
    packet = dict(schema=SCHEMA, stage=args.stage, input_files=files,
                  python_path=str(Path(sys.executable).resolve()), pwsh_path=str(Path(census['pwsh']).resolve()),
                  output_root=str(PRIVATE / 'runs'), scope_process_minimum=max(341, count * 3 // 4),
                  plan_path=str(plan_path), plan_sha256=files[str(plan_path)],
                  scene_path=str(scene), scene_sha256=files[str(scene)])
    manifest = PRIVATE / 'launch' / (args.stage + '.json')
    write_exact(manifest, (json.dumps(packet, indent=2) + '\n').encode('utf-8'))
    print(json.dumps(dict(envelope=str(controlled / 'envelope.py'), manifest=str(manifest),
                          manifest_sha256=sha(manifest), worker_sha256=worker_sha,
                          output=str(PRIVATE / 'runs' / args.stage), inputs=len(files))))


if __name__ == '__main__':
    main()
