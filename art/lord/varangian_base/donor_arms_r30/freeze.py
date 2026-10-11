"""Freeze completed native evidence and prepare an isolated owned-file/row commit."""
from pathlib import Path
import hashlib, json, shutil, sys

repo = Path('C:/Users/danjo/source/repos/shcde-byzantine-mod'); own = Path(__file__).parent
root = Path('C:/CodexArtBackups/lord-varangian/donor_arms_r30')
downloads = Path('C:/Users/danjo/Downloads/Lord_Waist_Arms_R30')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text(encoding='utf-8-sig'))
fit = read(root/'combined_v1/waist.json'); audit = read(root/'audit_combined_v1/audit.json')
media = read(downloads/'MEDIA.json'); visual = read(own/'VISUAL_REVIEW.json')
arms = read(own/'ARM_FIT_AUTHORITY.json'); arm_audit = read(arms['source_audit'])
field_path = Path(sys.argv[1]); field = read(field_path)
signature_tests = read(root/'signature_tests_v1/tests.json')
dispatch_tests = read(root/'dispatch_tests_v2/tests.json')
stills = read(root/'review_combined_stills_v1/render.json')
assert fit['candidate_sha256'] == audit['candidate_sha256'] == media['sha256'] == visual['candidate_sha256'] == stills['source_sha256'] == sha(fit['candidate'])
assert sha(arms['candidate']) == arms['candidate_sha256'] == fit['source_sha256']
assert sha(arms['source_audit']) == arms['source_audit_sha256']
assert audit['status'].startswith('PASS') and arm_audit['status'].startswith('PASS')
assert field['status'] == 'PASS', field['status']
assert audit['whole_R29_skirt_held'] and audit['protected_upper_torso_vertices'] == 919
assert audit['native_guard_checks'] == 241 and audit['protected_motion_frames'] == 121
assert audit['protected_lower_vertices'] == 1192 and all(v == 0 for v in audit['max_errors'].values())
assert visual['reviewed_complete_views'] == ['quarter', 'left_side', 'rear'] and visual['frames_per_view'] == 60
assert signature_tests['raw_coordinate_weight_and_key_mutations_rejected']
assert all(c['rejected'] and not c['blender_dispatched'] for c in dispatch_tests['cases'])
for name, h in media['files'].items(): assert sha(downloads/name) == h
renders = {}; dispatches = {}
for view in ['quarter', 'left_side', 'rear']:
    r = read(root/('review_combined_v1_'+view)/'render.json')
    assert r['source_sha256'] == fit['candidate_sha256'] and len(r['frames']) == 60
    renders[view] = r
for folder in ['combined_v1', 'audit_combined_v1', 'review_combined_stills_v1'] + ['review_combined_v1_'+v for v in renders]:
    path = root/(folder+'.dispatch')/'dispatch.json'; record = read(path)
    assert sha(record['recipe_snapshot']) == record['recipe_sha256']
    dispatches[folder] = dict(receipt=str(path), receipt_sha256=sha(path), **record)
for name, h in stills['files'].items():
    p = root/'review_combined_stills_v1'/name; assert sha(p) == h
    shutil.copyfile(p, downloads/name)
dependencies = [
    'art/lord/varangian_base/arm_reset_r26/guard.py', 'art/lord/varangian_base/carry_skirt_r28/clavicle_guard.py',
    'art/lord/varangian_base/skirt_restore_r29/model_signature.py', 'art/lord/varangian_base/skirt_restore_r29/protected_skirt.py',
    'art/tools/gear_kit.py', 'art/hoplite/sprites/render_sprites.py', 'art/hoplite/sprites/sprite_config.json',
    'art/lord/varangian_base/game_team_tint.py', 'art/lord/animation_review/run_review.ps1',
]
receipt = dict(
    status='PROPOSED COMBINED DONOR ARMS AND COHERENT WAIST; AUTHOR REVIEW PENDING', date='2026-10-11',
    candidate=fit['candidate'], candidate_sha256=fit['candidate_sha256'],
    source_authority=dict(held_R29_native=audit['authority'], sha256=audit['authority_sha256'], commit='efd8845007',
        donor_arm_fit=arms, original_lower_skirt_authority='skirt_restore_r29/PROPOSED_REVIEW.json'),
    waist_fit=fit, combined_saved_checks=audit, donor_saved_checks=arm_audit,
    independent_saved_field_review=dict(path=str(field_path), sha256=sha(field_path), result=field),
    regression_checks=dict(signature=signature_tests, dispatch=dispatch_tests),
    visual_review=visual, renders=renders, stills=stills, media=media, checked_dispatches=dispatches,
    recipes={str(p.relative_to(own)).replace('\\', '/'): sha(p) for p in sorted(own.rglob('*')) if p.is_file() and p.suffix in ['.py', '.ps1']},
    dependency_hashes_at_freeze={n: sha(repo/n) for n in dependencies},
    inherited_asset_provenance=read(repo/'art/lord/varangian_base/arm_reset_r26/PROPOSED_REVIEW.json')['original_cc0_assets'],
    donor_provenance='audit_donor/DONOR_INVESTIGATION.md; source attribution retained in CREDITS.md',
    limits='Original rig/actions/source arms/fists/grip and whole R29 skirt held. Small new proximal arm supports have declared local fitting. Narrow original rear shoulder torso strip remains visible. Concealed garment overlaps are diagnostic, not clearance proof. Full carry-walk appearance is self-reviewed, author verdict pending. Cape hidden/preserved; equipped cloth bake and other-action fitting remain open. No sprite export, game install or desktop/game control.'
)
(own/'PROPOSED_REVIEW.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
shutil.copyfile(own/'PROPOSED_REVIEW.json', downloads/'REVIEW.json')
shutil.copyfile(own/'README.md', downloads/'README.md')
summary = ('R30 PROPOSED combined real Fantasy Scaled shoulders/upper arms/continuous elbow sleeves with original closed fists and lamellar bracers; oversized source caps hidden, source arm/rig/actions/grip exact. Coherent torso-derived linear belt/padding/lower chest skin; whole improved R29 skirt and 1,192 original lower-panel trajectories held, zero palm/mace/lower-panel error over121 frames, 241 half-phase source safeguards and919 upper torso dictionaries protected. Independent saved field and donor audits PASS. Complete60-frame/two-second quarter/side/rear carry walks reviewed, Downloads/Lord_Waist_Arms_R30. Failed fit/field trials retained; exact input/recipe dispatch checks and JSON tuple/list regression added without weakening raw/key checks. Narrow original rear shoulder strip remains. Author fit review and equipped cape bake pending. See art/lord/varangian_base/donor_arms_r30/PROPOSED_REVIEW.json; no new action/export/install.')
cloth = ('R30 donor-arm/waist fitting retains hidden original cape replays. Fresh equipped cape bake follows accepted fitting; no cloak improvement claimed. See donor_arms_r30/PROPOSED_REVIEW.json.')
data = read(repo/'PROJECT_WORK_ITEMS.json'); lord = next(p for p in data['deliverables'] if p['id'] == 'U-LORD'); rows = []
for ident, note in [('U-LORD-01', summary), ('U-LORD-02', summary), ('U-LORD-03', cloth)]:
    item = next(i for i in lord['items'] if i['id'] == ident)
    old = '"evidence": '+json.dumps(item['evidence'], ensure_ascii=False)+','
    item['evidence'] += ' '+note
    new = '"evidence": '+json.dumps(item['evidence'], ensure_ascii=False)+','
    rows.append(dict(path='PROJECT_WORK_ITEMS.json', after=None, text='', replace=[[old, new]]))
sys.path.insert(0, str(repo/'tools')); import project_work_items as wi
generated = wi.render(data).decode('utf-8'); issue_lines = (repo/'ISSUES.md').read_text(encoding='utf-8').splitlines()
for ident in ['U-LORD-01', 'U-LORD-02', 'U-LORD-03']:
    old = next(x for x in issue_lines if x.startswith('| '+ident+' - '))
    new = next(x for x in generated.splitlines() if x.startswith('| '+ident+' - '))
    rows.append(dict(path='ISSUES.md', after=None, text='', replace=[[old, new]]))
old = next(x for x in (repo/'art/lord/varangian_base/CHECKLIST.md').read_text(encoding='utf-8').splitlines() if x.startswith('| 2 | Armed walk |'))
new = old[:-1].rstrip()+'; [R30 real donor arms and coherent waist](donor_arms_r30/PROPOSED_REVIEW.json) PROPOSED complete three-angle carry-walk review; whole R29 skirt/source hands/actions held, independent guards and failure regressions; author fit verdict and equipped cape pending |'
rows.append(dict(path='art/lord/varangian_base/CHECKLIST.md', after=None, text='', replace=[[old, new]]))
log = (repo/'WORK_LOG.md').read_text(encoding='utf-8').splitlines()
for line in log:
    if line.startswith('~~'): continue
    if ('Donor arms and coherent waist R30' in line or 'Sol subagent donor-arm audit CLAIM R30:' in line
        or 'Sol donor-arm subagent CLAIM R30 EXPANDED' in line or 'Sol subagent waist_rig_review |' in line
        or 'Sol shape_key_signature_review subagent CLAIM:' in line):
        rows.append(dict(path='WORK_LOG.md', after=None, text=line))
        rows.append(dict(path='WORK_LOG.md', after=None, text='', replace=[[line, '~~'+line+'~~']]))
    elif '2026-10-11 Sol' in line and ('R30 RESULT / RELEASE:' in line or 'shape_key_signature_review RESULT/RELEASE:' in line):
        rows.append(dict(path='WORK_LOG.md', after=None, text=line))
rows.append(dict(path='WORK_LOG.md', after=None, text='- Sol 2026-10-11 RESULT: '+summary))
credit = ('\n## Lord donor arms R30 - 2026-10-11\n\nActual Fantasy Scaled armor shoulders, upper arms and elbow/forearm sleeves by nordwar (CC BY4.0) fitted to the Lord. Existing Viking lamellar bracers by nordwar (CC BY4.0), Chinese torso/skirt by ghostnoface (CC BY4.0), and Quaternius CC0 body/outfit/animation remain. Original UV/PBR textures retained; new metal tint and small fitted proximal supports are documented adaptations. Source URLs, donor component proof and exact hashes: art/lord/varangian_base/donor_arms_r30/audit_donor/DONOR_INVESTIGATION.md and PROPOSED_REVIEW.json. This is native art review, not deployed game sprites.')
rows.append(dict(path='CREDITS.md', after=None, text=credit))
whole = [str(p.relative_to(repo)).replace('\\', '/') for p in sorted(own.rglob('*')) if p.is_file() and (p.suffix in ['.py', '.ps1', '.json', '.md'] or p.name == '.gitignore')]
commit = root/'commit_v1'; commit.mkdir(exist_ok=False)
(commit/'spec.json').write_text(json.dumps(dict(whole=whole, rows=rows), indent=2), encoding='utf-8')
(commit/'message.txt').write_text('art(lord): fit real donor arms and coherent waistband\n\nPreserve the improved skirt, source fists, paired grip and carry action.\nReview complete native motion from three angles and freeze exact evidence.\nDocument failed fits and harden source dispatch and serialized signatures.\nAuthor fit review and equipped cape remain pending; no export or install.\n\nAgent: Sol (ChatGPT Codex)\n', encoding='utf-8')
print(json.dumps(dict(status=receipt['status'], candidate=receipt['candidate'], commit_spec=str(commit/'spec.json')), indent=2))
