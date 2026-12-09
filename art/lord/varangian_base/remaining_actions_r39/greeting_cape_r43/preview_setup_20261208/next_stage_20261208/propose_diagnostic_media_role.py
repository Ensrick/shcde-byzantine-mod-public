"""Create only unapplied media-role proposals; never launch or edit active hosts."""
import ast
import difflib
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
SETUP = HERE.parent
REPO = SETUP.parents[5]
PRIVATE = REPO / '.codex-tmp/lord-greeting-preview-20261208'
BASE = PRIVATE / 'audit_runs/audit_2/frozen_launch_source'
AUDIT_SHA = 'e7088b198af35579512ca2e07f1fbc29da578e2a7f55efef5aa8ecf2de8ec057'
DIAGNOSTIC_PARENT_SHA = 'd16fda71a3ab435a0a8d6a9691693476e1f7c8664f51e6fbada710bc4ea2b2ab'


def sha_bytes(value):
    return hashlib.sha256(value).hexdigest()


def sha(path):
    return sha_bytes(path.read_bytes())


def once(text, before, after):
    assert text.count(before) == 1, before[:180]
    return text.replace(before, after)


def apply_unified(old, patch):
    source = old.splitlines(True)
    lines = patch.splitlines(True)
    result, cursor, index = [], 0, 2
    while index < len(lines):
        match = re.match(r'@@ -(\d+)(?:,\d+)? \+\d+(?:,\d+)? @@', lines[index])
        assert match, lines[index]
        start = int(match[1]) - 1
        result.extend(source[cursor:start])
        cursor, index = start, index + 1
        while index < len(lines) and not lines[index].startswith('@@ '):
            line = lines[index]
            index += 1
            assert line[0] in ' +-'
            if line[0] in ' -':
                assert source[cursor] == line[1:]
                cursor += 1
            if line[0] in ' +':
                result.append(line[1:])
    result.extend(source[cursor:])
    return ''.join(result)


MEDIA_AUTHORITY = '''
def validate_diagnostic_media_authority(value, mapping):
    private = (REPO/'.codex-tmp/lord-greeting-preview-20261208').resolve()
    render_path = absolute(value['media_render_receipt_path'])
    receipt = absolute(value['media_receipt'])
    audit_path = absolute(value['audit_receipt_path'])
    output = absolute(value['media_output'])
    require(render_path == private/'DIAGNOSTIC_RENDER.json'
            and receipt == private/'DIAGNOSTIC_MEDIA.json', 'Exact private diagnostic media receipts required')
    require(output.name == 'media' and output.parent.parent == Path('C:/CodexArtReviews')
            and output.parent.name.startswith('lord-greeting-') and output.drive.upper() == 'C:',
            'Diagnostic media output must stay in the current C review')
    require(type(value['media_work_seconds']) is int and value['media_work_seconds'] == 180,
            'Diagnostic media has a180s worker bound')
    require(value['audit_receipt_sha256'] == 'AUDIT_SHA_PLACEHOLDER', 'Exact actual rejected audit SHA required')
    audit, render_receipt = read(audit_path), read(render_path)
    require(audit.get('status') == 'REJECT: actual measured contact(s); no promotion'
            and render_receipt.get('audit_status') == audit['status'], 'Retain actual rejected audit verdict')
    require(render_receipt.get('status') == 'COMPLETE_WIP_CONTACT_AUDIT_FAILED_CPU_RENDER_BANK'
            and render_receipt.get('diagnostic_only') is True
            and all(render_receipt.get(key) is False for key in ('author_approved','export_allowed','install_allowed')),
            'Only explicit rejected diagnostic render can be packaged')
    require(render_receipt.get('scene_sha256') == audit.get('candidate_sha256')
            == '8e1960dc2c5a9082f4732444a6d16a108472dc0257c674a85c1a9fedc6381779', 'Exact8e diagnostic scene required')
    require(absolute(render_receipt['audit_receipt_path']) == audit_path
            and render_receipt.get('audit_receipt_sha256') == value['audit_receipt_sha256'],
            'Actual rejected audit identity differs')
    for key, expected in (('total_body_crossings',294),('total_nonadjacent_self_crossings',1229)):
        require(type(audit.get(key)) is int and audit[key] == expected
                and type(render_receipt.get(key)) is int and render_receipt[key] == expected,
                'Exact measured diagnostic contact count differs:'+key)
    for key, expected in (('actual_saved_integer_contact_frames',433),('actual_self_frames',433),
                          ('raw_replay_half_and_integer_samples',865)):
        require(type(audit.get(key)) is int and audit[key] == expected, 'Actual audit scope differs:'+key)
    rows = render_receipt.get('records')
    require(type(rows) is list and len(rows) == 651 and render_receipt.get('dimensions') == [480,576],
            'Full actual651 frame render bank required')
    expected = [(view,index,frame) for view in ('front_quarter','rear_quarter','right_side')
                for index,frame in enumerate(range(0,433,2))]
    for row, (view,index,frame) in zip(rows, expected):
        require(row.get('view') == view and type(row.get('index')) is int and row['index'] == index
                and type(row.get('frame')) is int and row['frame'] == frame
                and absolute(row['file']) == output.parent/view/(str(index).zfill(4)+'.png')
                and isinstance(row.get('sha256'),str) and re.fullmatch('[0-9a-f]{64}',row['sha256']),
                'Actual diagnostic frame identity/path/clock differs')


'''.replace('AUDIT_SHA_PLACEHOLDER', AUDIT_SHA)


def proposed_envelope():
    base = BASE / 'envelope.py'
    assert sha(base) == '66d2cf56afbf0b3517268249fb650e31b76529e19de110a27f452ecac1530c79'
    old = apply_unified(base.read_text('utf-8'),
                        (HERE/'PROPOSED_ENVELOPE_CPU_DIAGNOSTIC_RENDER_ROLE.patch').read_text('utf-8'))
    assert sha_bytes(old.encode()) == DIAGNOSTIC_PARENT_SHA
    text = old
    packager_sha = sha(HERE/'package_diagnostic.py')
    text = once(text, "AUDIT_SCHEMA = 'lord_r43_cpu_saved_audit_9gib_launch/1'",
        "AUDIT_SCHEMA = 'lord_r43_cpu_saved_audit_9gib_launch/1'\n"
        "MEDIA_SCHEMA = 'lord_r43_cpu_diagnostic_media_9gib_launch/1'\n"
        "CPU_MEDIA = OWN/'next_stage_20261208/package_diagnostic.py'\nCPU_MEDIA_SHA = '"+packager_sha+"'")
    text = once(text, "    render = not fixture and value.get('schema') == DIAGNOSTIC_RENDER_SCHEMA",
        "    render = not fixture and value.get('schema') == DIAGNOSTIC_RENDER_SCHEMA\n"
        "    media = not fixture and value.get('schema') == MEDIA_SCHEMA")
    text = once(text, "    metadata = {'scope_evidence'",
        "    if media:\n"
        "        fields |= {'media_render_receipt_path','media_render_receipt_sha256','audit_receipt_path',\n"
        "                   'audit_receipt_sha256','media_output','media_receipt','media_work_seconds'}\n"
        "    metadata = {'scope_evidence'")
    text = once(text, "'CPU Cycles diagnostic render only' if render else 'CPU cloth solve only'",
        "'CPU Cycles diagnostic render only' if render else 'CPU diagnostic media only' if media else 'CPU cloth solve only'")
    text = once(text, "else DIAGNOSTIC_RENDER_SCHEMA if render else 'lord_r43_cpu_cloth_9gib_launch/1'",
        "else DIAGNOSTIC_RENDER_SCHEMA if render else MEDIA_SCHEMA if media else 'lord_r43_cpu_cloth_9gib_launch/1'")
    media = SETUP.parent.parent / 'media'
    pins = {str(media/'common.py'):sha(media/'common.py'), str(media/'pixel_guard.py'):sha(media/'pixel_guard.py'),
            str(SETUP.parent.parent/'greeting_r42/package_v2.py'):'bb0134c170a5ade5fa98d41b09f18ec3782d4cc8928d49d3a355ce1669c30c20'}
    block = """    if media:
        for field, hash_field in (('media_render_receipt_path','media_render_receipt_sha256'),
                                  ('audit_receipt_path','audit_receipt_sha256')):
            require(isinstance(value[hash_field],str) and re.fullmatch('[0-9a-f]{64}',value[hash_field]),
                    'Media authority SHA required:'+hash_field)
            must[str(absolute(value[field]))] = value[hash_field]
        must[str(CPU_MEDIA)] = CPU_MEDIA_SHA
"""
    for path, pin in pins.items():
        relative = Path(path).relative_to(REPO).as_posix()
        block += "        must[str(REPO/'"+relative+"')] = '"+pin+"'\n"
    block += """        local = Path(os.environ['LOCALAPPDATA'])
        must[str(local/'Programs/Python/Python313/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v7.1.exe')] = '2ce797a0f88d7f067180338fb227f7b1928ea727bd9a4d7a1d022f7c52af71a3'
        must[str(local/'Programs/youtube-dl-gui/resources/app.asar.unpacked/binaries/ffprobe.exe')] = 'ae5db42a4b7d7fa719a325082e447adb5df674a69935117eb9dff2292a1f23ec'
"""
    text = once(text, "    for path, expected in must.items():", block+"    for path, expected in must.items():")
    text = once(text, "    return value\n\n\n\ndef validate_cpu_diagnostic_render_authority", "    if media:\n        validate_diagnostic_media_authority(value,mapping)\n    return value\n\n\n\ndef validate_cpu_diagnostic_render_authority")
    text = once(text, 'def load_probe():', MEDIA_AUTHORITY+'def load_probe():')
    text = once(text, "    elif manifest['schema'] == DIAGNOSTIC_RENDER_SCHEMA:",
        "    elif manifest['schema'] == MEDIA_SCHEMA:\n"
        "        command['arguments'] += [str(CPU_MEDIA),'--render',manifest['media_render_receipt_path'],\n"
        "            '--audit',manifest['audit_receipt_path'],'--out',manifest['media_output'],\n"
        "            '--receipt',manifest['media_receipt']]\n"
        "    elif manifest['schema'] == DIAGNOSTIC_RENDER_SCHEMA:")
    text = once(text, "    render = not fixture and manifest['schema'] == DIAGNOSTIC_RENDER_SCHEMA",
        "    render = not fixture and manifest['schema'] == DIAGNOSTIC_RENDER_SCHEMA\n"
        "    media = not fixture and manifest['schema'] == MEDIA_SCHEMA")
    text = once(text, "'child_wall_seconds': 12 if fixture else 1500 if render else 1600,",
        "'child_wall_seconds': 12 if fixture else 300 if media else 1500 if render else 1600,")
    text = once(text, "    if render:\n        env.update(NUMEXPR_NUM_THREADS=", "    if render or media:\n        env.update(NUMEXPR_NUM_THREADS=")
    text = once(text, "else ('WIP_CONTACT_AUDIT_FAILED_DIAGNOSTIC_RENDER_DISPATCH_COMPLETED; NO_PROMOTION' if render else",
        "else ('WIP_CONTACT_AUDIT_FAILED_DIAGNOSTIC_MEDIA_DISPATCH_COMPLETED; NO_PROMOTION' if media else\n"
        "                                'WIP_CONTACT_AUDIT_FAILED_DIAGNOSTIC_RENDER_DISPATCH_COMPLETED; NO_PROMOTION' if render else")
    compile(text,str(SETUP/'envelope.py'),'exec')
    before = {n.name:ast.dump(n,include_attributes=False) for n in ast.parse(old).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
    after = {n.name:ast.dump(n,include_attributes=False) for n in ast.parse(text).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
    changed = [name for name in before if before[name] != after.get(name)]
    assert set(changed) == {'validate_manifest','build_command','launch'}
    return old,text,packager_sha,pins


def write_patch(name, target, old, text):
    output = HERE/name
    assert not output.exists()
    relative = target.relative_to(REPO).as_posix()
    patch = ''.join(difflib.unified_diff(old.splitlines(True),text.splitlines(True),
                                        fromfile='a/'+relative,tofile='b/'+relative))
    output.write_text(patch,encoding='utf-8')
    return dict(patch_sha256=sha(output), before_normalized_sha256=sha_bytes(old.encode()),
                proposed_normalized_sha256=sha_bytes(text.encode()))


PS_MEDIA_DESCRIPTOR = r'''        elseif ($mediaRole) {
            $privateRoot = [IO.Path]::Combine($repoAbsolute, '.codex-tmp', 'lord-greeting-preview-20261208')
            $renderReceipt = AbsolutePath $Manifest.media_render_receipt_path 'Actual diagnostic render receipt'
            $mediaReceipt = AbsolutePath $Manifest.media_receipt 'Private diagnostic media receipt'
            Require ([StringComparer]::OrdinalIgnoreCase.Equals($renderReceipt,[IO.Path]::Combine($privateRoot,'DIAGNOSTIC_RENDER.json')) -and
                [StringComparer]::OrdinalIgnoreCase.Equals($mediaReceipt,[IO.Path]::Combine($privateRoot,'DIAGNOSTIC_MEDIA.json'))) 'Only exact private diagnostic media receipts permitted'
            Require ($Manifest.media_render_receipt_sha256 -is [string] -and $Manifest.media_render_receipt_sha256 -cmatch '\A[0-9a-f]{64}\z' -and
                $manifestInputs.ContainsKey($renderReceipt) -and $manifestInputs[$renderReceipt] -ceq $Manifest.media_render_receipt_sha256) 'Actual diagnostic render receipt SHA pin differs'
            $auditReceipt = AbsolutePath $Manifest.audit_receipt_path 'Exact rejected saved audit receipt'
            Require ($Manifest.audit_receipt_sha256 -is [string] -and
                $Manifest.audit_receipt_sha256 -ceq 'e7088b198af35579512ca2e07f1fbc29da578e2a7f55efef5aa8ecf2de8ec057' -and
                $manifestInputs.ContainsKey($auditReceipt) -and $manifestInputs[$auditReceipt] -ceq $Manifest.audit_receipt_sha256) 'Exact rejected audit SHA pin differs'
            $mediaOutput = AbsolutePath $Manifest.media_output 'Diagnostic media output'
            $reviewRoot = [IO.Path]::GetDirectoryName($mediaOutput)
            Require ([IO.Path]::GetFileName($mediaOutput) -ceq 'media' -and [IO.Path]::GetFileName($reviewRoot).StartsWith('lord-greeting-',[StringComparison]::Ordinal) -and
                [StringComparer]::OrdinalIgnoreCase.Equals([IO.Path]::GetDirectoryName($reviewRoot),[IO.Path]::GetFullPath('C:/CodexArtReviews'))) 'Exact current C review media leaf required'
            Require (($Manifest.media_work_seconds -is [long] -or $Manifest.media_work_seconds -is [int]) -and $Manifest.media_work_seconds -eq 180) 'Exact180s diagnostic media bound required'
            $mediaWorker = [IO.Path]::Combine($own,'next_stage_20261208','package_diagnostic.py')
            $remaining = [IO.Path]::GetDirectoryName([IO.Path]::GetDirectoryName($own))
            $mediaPins = @{
                $mediaWorker = 'MEDIA_WORKER_SHA_PLACEHOLDER'
                ([IO.Path]::Combine($remaining,'greeting_r42','package_v2.py')) = 'bb0134c170a5ade5fa98d41b09f18ec3782d4cc8928d49d3a355ce1669c30c20'
                ([IO.Path]::Combine($remaining,'media','common.py')) = '3c8d39bd978a9afe1b086f3cfd60127ce90f3f1cca81a48091615afc64a9f908'
                ([IO.Path]::Combine($remaining,'media','pixel_guard.py')) = 'bae47456d070bc0e9dda9096696fe2f44ccaa84217f9c6a90b7713972349fede'
                ([IO.Path]::Combine($env:LOCALAPPDATA,'Programs','Python','Python313','Lib','site-packages','imageio_ffmpeg','binaries','ffmpeg-win-x86_64-v7.1.exe')) = '2ce797a0f88d7f067180338fb227f7b1928ea727bd9a4d7a1d022f7c52af71a3'
                ([IO.Path]::Combine($env:LOCALAPPDATA,'Programs','youtube-dl-gui','resources','app.asar.unpacked','binaries','ffprobe.exe')) = 'ae5db42a4b7d7fa719a325082e447adb5df674a69935117eb9dff2292a1f23ec'
            }
            foreach ($entry in $mediaPins.GetEnumerator()) {
                Require ($manifestInputs.ContainsKey($entry.Key) -and $manifestInputs[$entry.Key] -ceq $entry.Value) 'Exact diagnostic media source/binary SHA pin differs'
            }
            $expectedArgs = @('-I','-B',$mediaWorker,'--render',$renderReceipt,'--audit',$auditReceipt,
                '--out',$mediaOutput,'--receipt',$mediaReceipt)
        }
'''


PS_MEDIA_VALIDATOR = r'''
function ValidateDiagnosticMediaRenderReceipt([Collections.IDictionary]$Receipt) {
    Require ($Receipt -is [Collections.IDictionary]) 'Diagnostic render receipt must be an object'
    foreach ($field in @('status','diagnostic_only','author_approved','export_allowed','install_allowed','scene_sha256',
        'audit_status','audit_receipt_sha256','total_body_crossings','total_nonadjacent_self_crossings','records','dimensions')) {
        Require ($Receipt.Contains($field)) ('Diagnostic render receipt missing: '+$field)
    }
    Require ($Receipt.status -is [string] -and $Receipt.status -ceq 'COMPLETE_WIP_CONTACT_AUDIT_FAILED_CPU_RENDER_BANK' -and
        $Receipt.diagnostic_only -is [bool] -and $Receipt.diagnostic_only) 'Explicit WIP diagnostic render required'
    foreach ($field in @('author_approved','export_allowed','install_allowed')) {
        Require ($Receipt[$field] -is [bool] -and -not $Receipt[$field]) ('Diagnostic render cannot claim '+$field)
    }
    Require ($Receipt.scene_sha256 -is [string] -and $Receipt.scene_sha256 -ceq '8e1960dc2c5a9082f4732444a6d16a108472dc0257c674a85c1a9fedc6381779' -and
        $Receipt.audit_status -is [string] -and $Receipt.audit_status -ceq 'REJECT: actual measured contact(s); no promotion' -and
        $Receipt.audit_receipt_sha256 -is [string] -and $Receipt.audit_receipt_sha256 -ceq 'e7088b198af35579512ca2e07f1fbc29da578e2a7f55efef5aa8ecf2de8ec057') 'Actual diagnostic scene/audit identity differs'
    foreach ($entry in (@{key='total_body_crossings';expected=294},@{key='total_nonadjacent_self_crossings';expected=1229})) {
        $value = $Receipt[$entry.key]
        Require (($value -is [long] -or $value -is [int]) -and $value -eq $entry.expected) 'Exact diagnostic contact counts required'
    }
    Require ($Receipt.records -is [array] -and $Receipt.records.Count -eq 651 -and $Receipt.dimensions -is [array] -and
        $Receipt.dimensions.Count -eq 2 -and $Receipt.dimensions[0] -eq 480 -and $Receipt.dimensions[1] -eq 576) 'Full original diagnostic frame bank required'
    return $true
}

'''


def proposed_host():
    base = BASE/'run_host.ps1'
    assert sha(base) == '3acaeeb83637c86a714c71892997965bdffbf3ecfcd26c166911ccf193ba3472'
    old = apply_unified(base.read_text('utf-8'),
                       (HERE/'PROPOSED_PS_CPU_DIAGNOSTIC_RENDER_ROLE.patch').read_text('utf-8'))
    assert sha_bytes(old.encode()) == '8df037b05e228a2cc730693d426dc2f70b104d2b8c822e4f44257e2d8e2ed546'
    text = old
    text = once(text,'$renderRole = $false\n','$renderRole = $false\n$mediaRole = $false\n$mediaAuditVerified = $false\n$mediaRenderVerified = $false\n')
    text = once(text,"        $Manifest.schema -ceq 'lord_r43_cpu_cycles_diagnostic_render_9gib_launch/1'\n",
        "        $Manifest.schema -ceq 'lord_r43_cpu_cycles_diagnostic_render_9gib_launch/1'\n"
        "    $mediaRole = -not $Request.fixture -and $Manifest.schema -is [string] -and\n"
        "        $Manifest.schema -ceq 'lord_r43_cpu_diagnostic_media_9gib_launch/1'\n")
    text = once(text,"    $allowed = $fields +",
        "    if ($mediaRole) {\n"
        "        $fields += @('media_render_receipt_path','media_render_receipt_sha256','audit_receipt_path',\n"
        "            'audit_receipt_sha256','media_output','media_receipt','media_work_seconds','stage','rendering_authorized_by_this_packet')\n"
        "    }\n    $allowed = $fields +")
    text = once(text,"        elseif ($renderRole) { 'lord_r43_cpu_cycles_diagnostic_render_9gib_launch/1' }\n",
        "        elseif ($renderRole) { 'lord_r43_cpu_cycles_diagnostic_render_9gib_launch/1' }\n"
        "        elseif ($mediaRole) { 'lord_r43_cpu_diagnostic_media_9gib_launch/1' }\n")
    text = once(text,"            elseif ($renderRole) { 'CPU Cycles diagnostic render only' }\n",
        "            elseif ($renderRole) { 'CPU Cycles diagnostic render only' }\n"
        "            elseif ($mediaRole) { 'CPU diagnostic media only' }\n")
    text = once(text,'        elseif ($audRole) {\n',PS_MEDIA_DESCRIPTOR.replace('MEDIA_WORKER_SHA_PLACEHOLDER',sha(HERE/'package_diagnostic.py'))+'        elseif ($audRole) {\n')
    text = once(text,'function StreamSha([IO.FileStream]$Stream) {',PS_MEDIA_VALIDATOR+'function StreamSha([IO.FileStream]$Stream) {')
    text = once(text,'$childWall -in @(1500, 1600)','$childWall -in @(300, 1500, 1600)')
    text = once(text,"        $supportingManifest.schema -ceq 'lord_r43_cpu_cycles_diagnostic_render_9gib_launch/1'\n",
        "        $supportingManifest.schema -ceq 'lord_r43_cpu_cycles_diagnostic_render_9gib_launch/1'\n"
        "    $mediaRole = -not $request.fixture -and $supportingManifest.schema -is [string] -and\n"
        "        $supportingManifest.schema -ceq 'lord_r43_cpu_diagnostic_media_9gib_launch/1'\n")
    text = once(text,'$exactChildWall = if ($renderRole) { 1500 } else { 1600 }',
        '$exactChildWall = if ($mediaRole) { 300 } elseif ($renderRole) { 1500 } else { 1600 }')
    text = once(text,'    if ($renderRole) {\n        # Static proof',
        '    if ($renderRole -or $mediaRole) {\n        # Static proof')
    text = once(text,'        $renderAuditVerified = $true\n',
        '        if ($mediaRole) { $mediaAuditVerified = $true } else { $renderAuditVerified = $true }\n')
    anchor = "    Require ((StreamSha $packetStream) -ceq $packetSha) 'Immutable packet changed before compilation'"
    text = once(text,anchor,"""    if ($mediaRole) {
        $renderPath = AbsolutePath $supportingManifest.media_render_receipt_path 'Actual diagnostic render receipt'
        Require ($inputStreams.ContainsKey($renderPath)) 'Actual diagnostic render proof must be retained'
        $renderStream = $inputStreams[$renderPath]
        Require ($renderStream.Length -gt 0 -and $renderStream.Length -le 2MB) 'Actual diagnostic render proof must be nonempty and at most2MiB'
        $renderStream.Position = 0
        $renderReader = [IO.StreamReader]::new($renderStream,[Text.UTF8Encoding]::new($false,$true),$true,4096,$true)
        try { $renderRaw = $renderReader.ReadToEnd() } finally { $renderReader.Dispose() }
        $renderProof = ConvertFrom-Json -InputObject $renderRaw -AsHashtable -Depth 16
        $null = ValidateDiagnosticMediaRenderReceipt $renderProof
        $mediaRenderVerified = $true
    }
"""+anchor)
    text = once(text,'    if ($renderRole) {\n        # Render-only copied child settings;',
        '    if ($renderRole -or $mediaRole) {\n        # Render/media-only copied child settings;')
    text = once(text,'    (-not $renderRole -or $renderAuditVerified)',
        '    (-not $renderRole -or $renderAuditVerified) -and\n    (-not $mediaRole -or ($mediaAuditVerified -and $mediaRenderVerified))')
    text = once(text,'        diagnostic_only = $renderRole;',
        '        cpu_diagnostic_media_role = $mediaRole; media_audit_verified = $mediaAuditVerified; media_render_verified = $mediaRenderVerified;\n        diagnostic_only = ($renderRole -or $mediaRole);')
    text = once(text,"diagnostic_contact_audit_status = $(if ($renderRole) { 'REJECT: actual measured contact(s); no promotion' }",
        "diagnostic_contact_audit_status = $(if ($renderRole -or $mediaRole) { 'REJECT: actual measured contact(s); no promotion' }")
    return old,text


def main():
    old,text,packager_sha,pins = proposed_envelope()
    record = write_patch('PROPOSED_ENVELOPE_DIAGNOSTIC_MEDIA_ROLE.patch',SETUP/'envelope.py',old,text)
    record.update(status='PROPOSED_UNAPPLIED; DIAGNOSTIC_MEDIA_ONLY', worker_sha256=packager_sha,
        source_pins={Path(path).relative_to(REPO).as_posix():digest for path,digest in pins.items()},
        native_launches=0,existing_files_modified=False,
        preserved='All existing guardian/admission/runtime/source/native checks; production and diagnostic render roles unchanged',
        limits='Source compilation and changed-function inventory only; actual PS and native lifecycle not yet checked')
    (HERE/'ENVELOPE_DIAGNOSTIC_MEDIA_PATCH.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(record,indent=2))


if __name__ == '__main__':
    main()
