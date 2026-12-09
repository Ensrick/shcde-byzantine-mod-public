"""Freeze the exact diagnosticV2 media job after actual render Job closure.

Reads/verifies old inventory and actual receipts; writes only the fresh private
MEDIA_LAUNCH_V2.json. It never launches a process, inspects a GUI or edits assets.
The old render packet is inventory/provenance, never a media authorization.
"""
import hashlib
import json
import os
from pathlib import Path
import sys

OWN = Path(__file__).resolve().parent
NEXT = OWN/'next_stage_20261208'
REPO = OWN.parents[5]
PRIVATE = REPO/'.codex-tmp/lord-greeting-preview-20261208'
INVENTORY = PRIVATE/'DIAGNOSTIC_LAUNCH_V2.json'
INVENTORY_SHA = 'd4cadfc1dd4427788a4423fe029c98bb9d12ca3be42158ef6a8ae024f89c6859'
RUN = PRIVATE/'diagnostic_runs/render_2'
RENDER = PRIVATE/'DIAGNOSTIC_RENDER_V2.json'
MEDIA_RECEIPT = PRIVATE/'DIAGNOSTIC_MEDIA_V2.json'
OUTPUT = Path('C:/CodexArtReviews/lord-greeting-r43-20261208-diagnostic-v2/media')
PACKET = PRIVATE/'MEDIA_LAUNCH_V2.json'
AUDIT = Path('D:/CodexArtWork/Lord_Greeting_Cape_R43/cloth_tailored_r2/saved_audit_20261208_1/RESULTS.json')
AUDIT_SHA = 'e7088b198af35579512ca2e07f1fbc29da578e2a7f55efef5aa8ecf2de8ec057'
SCENE_SHA = '8e1960dc2c5a9082f4732444a6d16a108472dc0257c674a85c1a9fedc6381779'
REBINDS = {
    OWN/'envelope.py': ('bbd76e678413bd68b311f5588af288943b13ab3ee4f29849e3cd496d19dd8779',
                        '13d1fce513d8ac2de9898583a14ab0a49a5811de26281b0438177e05b65fbfbd'),
    OWN/'run_host.ps1': ('0fe282e84e59dd9a62e999da49b54e53a1eb73726dc2968d3b500425935c035a',
                         '6ae368697f9b22c6a3f344269c0c0e3913fa63b7ff508e8305148fe3927cc6f0'),
}


def require(value, reason):
    if not value:
        raise RuntimeError(reason)


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def validate_closure(request, result, host, guardian):
    """Actual retained-handle receipts are mandatory; PNG cardinality is not closure."""
    require(request['manifest_sha256'] == INVENTORY_SHA
            and Path(request['manifest_path']).resolve() == INVENTORY.resolve()
            and Path(request['out']).resolve() == RUN.resolve(), 'Wrong historical render launch identity')
    nonce = request['nonce']
    require(result['nonce'] == host['nonce'] == guardian['nonce'] == nonce,
            'Render closure receipts belong to different launches')
    require(result['manifest_sha256'] == INVENTORY_SHA
            and result['status'] == 'WIP_CONTACT_AUDIT_FAILED_DIAGNOSTIC_RENDER_DISPATCH_COMPLETED; NO_PROMOTION'
            and result['host_exit_code'] == result['guardian_exit_code'] == 0
            and result['cleanup_errors'] == [] and result['real_job_admitted'] is True,
            'Actual render host/guardian completion and clean closure required')
    require(result['host'] == host and host['status'] == 'PASS' and host['exit_code'] == 0
            and host['exit_proven'] is True and host['disposed'] is True
            and host['packet_unchanged'] is True and host['inputs_unchanged'] is True
            and host['manifest_unchanged'] is True and not host['WatchdogReason']
            and host['cleanup_failures'] == [], 'Actual clean native Job disposal/input proof required')
    require(guardian['ps_host_exit_proven'] is True and guardian['terminated_ps_host'] is False
            and not guardian.get('failure'), 'Natural owned PS handle exit proof required')


def validate_render(render, audit):
    require(render['status'] == 'COMPLETE_WIP_CONTACT_AUDIT_FAILED_CPU_RENDER_BANK'
            and render['diagnostic_only'] is True
            and all(render[key] is False for key in ('author_approved','export_allowed','install_allowed')),
            'Actual full WIP/no-promotion render receipt required')
    require(render['scene_sha256'] == audit['candidate_sha256'] == SCENE_SHA
            and render['audit_status'] == audit['status'] == 'REJECT: actual measured contact(s); no promotion'
            and Path(render['audit_receipt_path']).resolve() == AUDIT.resolve()
            and render['audit_receipt_sha256'] == AUDIT_SHA, 'Actual exact rejected audit identity required')
    require(render['total_body_crossings'] == audit['total_body_crossings'] == 294
            and render['total_nonadjacent_self_crossings'] == audit['total_nonadjacent_self_crossings'] == 1229
            and audit['actual_saved_integer_contact_frames'] == audit['actual_self_frames'] == 433
            and audit['raw_replay_half_and_integer_samples'] == 865, 'Actual measured audit coverage/counts differ')
    require(render['dimensions'] == [320,384] and len(render['records']) == 651,
            'Actual complete320px three-angle bank required')
    expected = [(view,index,frame) for view in ('front_quarter','rear_quarter','right_side')
                for index,frame in enumerate(range(0,433,2))]
    for row,identity in zip(render['records'],expected):
        view,index,frame=identity
        require((row['view'],row['index'],row['frame']) == identity
                and Path(row['file']).resolve() == OUTPUT.parent/view/(str(index).zfill(4)+'.png'),
                'Actual camera/source-phase frame assignment differs')


def main():
    require(not PACKET.exists() and not MEDIA_RECEIPT.exists() and not OUTPUT.exists(),
            'Preserve existing packet/media evidence; fresh exact outputs required')
    require(sha(INVENTORY) == INVENTORY_SHA, 'Historical render inventory changed')
    inventory = read(INVENTORY)
    request,result,host,guardian = [read(RUN/name) for name in
        ('REQUEST.json','RESULTS.json','HOST_RESULT.json','GUARDIAN_RESULT.json')]
    validate_closure(request,result,host,guardian)
    require(result['request_sha256'] == sha(RUN/'REQUEST.json'), 'Actual completed request bytes changed')
    require(sha(AUDIT) == AUDIT_SHA, 'Actual rejected audit bytes changed')
    render,audit = read(RENDER),read(AUDIT)
    validate_render(render,audit)
    require(render['plan_sha256'] == inventory['plan_sha256']
            and render['adapter_sha256'] == 'add54f6b78229fcd995c901ec1b0552985c9caf73e8e3bb4ee65c1a263f47478'
            and render['resource_grant'] == inventory['render_grant']
            and render['source_saved'] is False and render['cloth_solved'] is False,
            'Completed render receipt must bind the actual closed launch plan/worker and read-only scope')
    files = {}
    for name,expected in inventory['input_files'].items():
        path=Path(name).resolve()
        if path in REBINDS:
            before,after=REBINDS[path]
            require(expected == before, 'Historical owned host binding differs')
            expected=after
        require(sha(path) == expected, 'Changed historical input outside permitted media-role rebinding: '+name)
        files[str(path)] = expected
    require(Path(sys.executable).resolve() == Path(inventory['python_path']).resolve(),
            'Run packet maker with exact inventory Python')

    def add(path,expected=None):
        path=Path(path).resolve()
        actual=sha(path)
        require(expected is None or actual == expected, 'Changed required media input: '+str(path))
        files[str(path)]=actual

    add(__file__)
    add(INVENTORY,INVENTORY_SHA)
    add(NEXT/'package_diagnostic_320_v2.py','7a81fbb97568998ab0da44366bcf6b548944b41a02ffb36850c99d689d596050')
    add(OWN.parent.parent/'greeting_r42/package_v2.py','bb0134c170a5ade5fa98d41b09f18ec3782d4cc8928d49d3a355ce1669c30c20')
    add(OWN.parent.parent/'media/common.py','3c8d39bd978a9afe1b086f3cfd60127ce90f3f1cca81a48091615afc64a9f908')
    add(OWN.parent.parent/'media/pixel_guard.py','bae47456d070bc0e9dda9096696fe2f44ccaa84217f9c6a90b7713972349fede')
    local=Path(os.environ['LOCALAPPDATA'])
    add(local/'Programs/Python/Python313/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v7.1.exe',
        '2ce797a0f88d7f067180338fb227f7b1928ea727bd9a4d7a1d022f7c52af71a3')
    add(local/'Programs/youtube-dl-gui/resources/app.asar.unpacked/binaries/ffprobe.exe',
        'ae5db42a4b7d7fa719a325082e447adb5df674a69935117eb9dff2292a1f23ec')
    add(RENDER)
    add(AUDIT,AUDIT_SHA)
    for name in ('REQUEST.json','RESULTS.json','HOST_RESULT.json','GUARDIAN_RESULT.json'):
        add(RUN/name)
    require(len(files) <= 256, 'Preserve existing finite input-map cap')
    packet = dict(schema='lord_r43_cpu_diagnostic_media_9gib_launch/1',input_files=files,
        python_path=inventory['python_path'],pwsh_path=inventory['pwsh_path'],
        output_root=str(PRIVATE/'media_runs'),scope_process_minimum=inventory['scope_process_minimum'],
        freeze_path=inventory['freeze_path'],freeze_sha256=inventory['freeze_sha256'],
        stage='CPU diagnostic media only',rendering_authorized_by_this_packet=False,
        media_render_receipt_path=str(RENDER),media_render_receipt_sha256=files[str(RENDER)],
        audit_receipt_path=str(AUDIT),audit_receipt_sha256=AUDIT_SHA,
        media_output=str(OUTPUT),media_receipt=str(MEDIA_RECEIPT),media_work_seconds=180,
        scope_evidence='Exact completed render handle/Job receipts plus historical inventory; only owned media-role envelope/host rebound to explicit hashes. Fresh current admission remains the launcher responsibility.',
        preserved_appearance='Read-only WIP contact-failed R43 greeting; exact R42 body and R43 opening fit; no approval/export/install.')
    with PACKET.open('x',encoding='utf-8') as destination:
        json.dump(packet,destination,indent=2,allow_nan=False)
        destination.write('\n')
    print(json.dumps(dict(packet=str(PACKET),sha256=sha(PACKET),input_files=len(files),native_launches=0)))


if __name__ == '__main__':
    main()
