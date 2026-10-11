"""Publish completed R32 evidence and a readback-verified native backup."""
from pathlib import Path
import hashlib
import json
import shutil
import sys
import zipfile

OWN = Path(__file__).resolve().parent
EXTERNAL = Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32')
DOWNLOADS = Path('C:/Users/danjo/Downloads/Lord_Elbow_R32')
SOURCE_SHA = '6257c32855b2f5b8ddc4f5329e38a24316e66ee1a600fd2b4bf032b50b7a2112'
CANDIDATE_SHA = 'f68c4539d51339a7e89ae5d329e9bcd19549f6c6a40c0ce7c51cafedbe063ce6'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
load = lambda p: json.loads(Path(p).read_text(encoding='utf-8-sig'))
write = lambda p, d: Path(p).write_text(json.dumps(d, indent=2), encoding='utf-8')

capture = Path(sys.argv[2]).resolve()
receipt = load(capture/'receipt.json')
audit = load(capture/'audit.json')
assert audit['status'] == 'PASS' and audit['native_saves'] == 0
assert receipt['source_sha256'] == SOURCE_SHA
assert receipt['candidate_sha256'] == CANDIDATE_SHA
assert sha(receipt['source']) == SOURCE_SHA
assert sha(receipt['candidate']) == CANDIDATE_SHA
for name, digest in receipt['files'].items():
    assert sha(capture/name) == digest
for path, digest in receipt['dependencies'].items():
    assert sha(path) == digest
diagnostic_path = Path(sys.argv[1]).resolve()
diagnostic = load(diagnostic_path)
assert diagnostic['status'].startswith('PASS DECLARED INPUT/PRESERVATION CHECKS')
assert diagnostic['native_phases'] == 241
assert diagnostic['source_sha256'] == SOURCE_SHA
assert diagnostic['candidate_sha256'] == CANDIDATE_SHA
assert diagnostic['capture_receipt_sha256'] == sha(capture/'receipt.json')
assert diagnostic['candidate_motion_sha256'] == sha(capture/'motion.npz')
visual = load(OWN/'VISUAL_REVIEW.json')
assert visual['candidate_sha256'] == CANDIDATE_SHA
assert visual['inspected']['total_native_frames'] == 180
for name in ['audit.json', 'receipt.json', 'modifier_source_receipt.json']:
    target = OWN/('SAVED_'+name.upper())
    assert not target.exists()
    shutil.copyfile(capture/name, target)
coverage_summary = {k: v for k, v in diagnostic.items() if k != 'records'}
coverage_summary['full_diagnostic'] = str(diagnostic_path)
coverage_summary['full_diagnostic_sha256'] = sha(diagnostic_path)
write(OWN/'ADJOINING_SURFACE_REVIEW.json', coverage_summary)
proposal = {
    'status': 'PROPOSED FOR AUTHOR 3D REVIEW', 'date': '2026-10-11',
    'author_feedback': 'Better, I just noticed his arm appears to not connect properly to the elbow of that scale armor.',
    'source': receipt['source'], 'source_sha256': SOURCE_SHA,
    'candidate': receipt['candidate'], 'candidate_sha256': CANDIDATE_SHA,
    'change': 'Two fitted source-topology elbow underlayers only. Every preexisting R31 surface, rig, action, material, waist and grip retained.',
    'construction': 'Source-derived 0.72 radial inset about the original rest arm centerline; exact prescribed new coordinates, source UV/topology/skin/binding.',
    'authority': str(capture/'plan_authority.json'),
    'authority_sha256': sha(capture/'plan_authority.json'),
    'fresh_saved_capture': str(capture), 'capture_receipt_sha256': sha(capture/'receipt.json'),
    'preservation': audit,
    'adjoining_surface_review': str(OWN/'ADJOINING_SURFACE_REVIEW.json'),
    'visual_review': str(OWN/'VISUAL_REVIEW.json'), 'visual_review_sha256': sha(OWN/'VISUAL_REVIEW.json'),
    'author_verdict': 'PENDING; Better refers to the previous waist improvement, not this new elbow proposal.',
    'limits': visual['limits'] + [diagnostic['limits']],
    'review_folder': str(DOWNLOADS), 'sprites_exported': False, 'installed': False,
    'next': 'Author checks elbow join during the complete walk. After accepted fitting, solve equipped cape and check remaining actions before export.'
}
write(OWN/'PROPOSED_REVIEW.json', proposal)
write(OWN/'FIT_AUTHORITY.json', {
    'selected_native_sha256': CANDIDATE_SHA,
    'source_sha256': SOURCE_SHA, 'selected_addition_plan': str(capture/'plan.json'),
    'plan_sha256': sha(capture/'plan.json'),
    'fresh_saved_audit': sha(capture/'receipt.json'),
    'final_visual_review': sha(OWN/'VISUAL_REVIEW.json'),
    'publication_only': 'Final proposed-review pin; the actual edit prescription and source authority were frozen before candidate validation. Author acceptance remains pending.'
})
for name in ['README.md', 'FAILURE_REVIEW.md', 'PROPOSED_REVIEW.json',
             'SAVED_AUDIT.JSON', 'SAVED_RECEIPT.JSON', 'ADJOINING_SURFACE_REVIEW.json']:
    shutil.copyfile(OWN/name, DOWNLOADS/name)
archive = DOWNLOADS.parent/'Lord_Elbow_R32_Native.zip'
assert not archive.exists(), 'Preserve prior archive; use a new name if necessary.'
members = {'Lord_R32_Fitted_Elbows.blend': Path(receipt['candidate'])}
for path in OWN.rglob('*'):
    if path.is_file() and '__pycache__' not in path.parts:
        members['elbow_fit_r32/'+path.relative_to(OWN).as_posix()] = path
hashes = {name: sha(path) for name, path in members.items()}
with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED, compresslevel=2) as z:
    for name, path in members.items():
        z.write(path, name)
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    assert set(z.namelist()) == set(hashes)
    for name, expected in hashes.items():
        assert hashlib.sha256(z.read(name)).hexdigest() == expected
assert hashes['Lord_R32_Fitted_Elbows.blend'] == CANDIDATE_SHA
assert sha(receipt['source']) == SOURCE_SHA
assert sha(receipt['candidate']) == CANDIDATE_SHA
backup = {'archive': str(archive), 'sha256': sha(archive),
          'native_sha256': CANDIDATE_SHA, 'members': hashes,
          'verified': 'ZIP CRC and every member SHA256 readback; source/candidate native SHA unchanged.'}
write(OWN/'DOWNLOADS_RECEIPT.json', backup)
write(DOWNLOADS/'DOWNLOADS_RECEIPT.json', backup)
print('Published final review and verified native ZIP', archive)
