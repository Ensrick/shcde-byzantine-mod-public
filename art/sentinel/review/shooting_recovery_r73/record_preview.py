"""Record actual completed evidence and row-owned review state without approval."""
import argparse,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;UNIT=HERE.parents[1];REPO=HERE.parents[3]
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8')
def clean(value):
    if isinstance(value,dict):return {k:clean(v) for k,v in value.items()}
    if isinstance(value,list):return [clean(v) for v in value]
    if isinstance(value,str):return value.replace(str(REPO),'_REPO_').replace(REPO.as_posix(),'_REPO_')
    return value
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,required=True);ap.add_argument('--agent-reviewed',action='store_true');a=ap.parse_args();root=a.root
    preview=read(root/'preview_receipt.json');assert preview['state']=='complete_level_source_preview_pending_author'
    assert not preview['installed']
    checks=read(root/'selector_checks.json');scope=read(root/'compiled_scope_final.json')
    write(HERE/'preview_receipt.json',clean(preview));write(HERE/'selector_checks.json',checks);write(HERE/'compiled_scope.json',scope)
    baseline=read(root/'installed_baseline/evidence.json')
    baseline['collection_tool_scope_label']=baseline['scope']
    baseline['scope']='Actual installed 0.1.53/R70 evidence preserved before R73 correction; existing log only. R72 remains staged.'
    write(HERE/'baseline_evidence.json',baseline)
    results=[]
    for block in ('draw_level','release_level'):
        d=read(root/'audit_final'/(block+'_contact.json'));rows=d['records']
        assert not any(r['arm_surface_pairs'] or r['contained_arm_points'] for r in rows),block
        results.append({'block':block,'samples':len(rows),'source_sha256':d['source_sha256'],
            'contact_report_sha256':sha(root/'audit_final'/(block+'_contact.json')),
            'selected_arm_vertices_min':{s:min(r['contacts'][s]['selected_vertices'] for r in rows) for s in 'lr'},
            'arm_surface_pairs':0,'contained_arm_points':0,
            'elbow_flexion_degrees':{s:[min(r['joints'][s]['elbow_flexion_deg'] for r in rows),max(r['joints'][s]['elbow_flexion_deg'] for r in rows)] for s in 'lr'},
            'string_length_error_max_m':max(abs(q['string_length_error_m']) for r in rows for q in r['bow'].values()),
            'source_unchanged':d['source_unchanged'],'limitations':d['coverage']})
    write(HERE/'equipped_audit.json',{'results':results,'continuous_collision':False,'author_review':'pending'})
    inputs=[]
    for block in ('draw_level','release_level','alert','relaxed','rest'):
        folder=(root/'final' if block.startswith(('draw_','release_')) else root)/'pattern_1/finished'/block
        man=read(folder/'frames.json');paths=[folder/'frames.json']+[folder/r[k] for r in man['frames'] for k in ('image','mask')]
        inputs.extend({'path':str(p),'sha256':sha(p)} for p in paths)
    inputs.extend({'path':p.relative_to(REPO).as_posix(),'sha256':sha(p)} for p in HERE.glob('*.py'))
    for p in (UNIT/'game_ready_r66/export_inputs.json',REPO/'runtime/units/src/SentinelRangedAnimation.cs',
              UNIT/'review/rear_foot_r27/Sentinel_Rear_Foot_Bow_R27.blend',root/'installed_baseline/ByzantineUnits.dll'):
        inputs.append({'path':clean(str(p)),'sha256':sha(p)})
    write(HERE/'frozen_preview_inputs.json',{'schema':'sentinel_r73_preview/1','inputs':inputs,'complete_release_export':False})
    reviewed={'agent_review':'complete decoded phase sheets and before/after proof inspected' if a.agent_reviewed else 'pending',
        'author_review':'pending','installed':False,'source_level_hz':40,'idle_bank_preview_hz':10,
        'visual_scope':'Pattern one, level shot in four views; alert/relaxed/rest all eight directions. Other shot heights and alert entry not visually certified.'}
    write(HERE/'visual_review.json',reviewed)
    current=read(UNIT/'CURRENT_REVIEW.json');current['shooting_recovery_r73'].update(state='complete_level_preview_pending_author',preview='D:/CodexArtReviews/sentinel_shooting_recovery_r73/shot_complete_40fps.gif',
        idle_preview='D:/CodexArtReviews/sentinel_shooting_recovery_r73/relaxed_eight_directions.gif',source_review=reviewed,selector_checks=checks['checks'],compiled_scope='review/shooting_recovery_r73/compiled_scope.json')
    current['active_candidate_preview']=current['shooting_recovery_r73']['preview'];current['next_review']='R73 complete level firing entry/recovery and eight-facing idle bank; source verdict before complete export.'
    observed=root/'installed_after_concurrent_update.json'
    if observed.exists():current['shooting_recovery_r73']['latest_installed_observation']=read(observed)
    write(UNIT/'CURRENT_REVIEW.json',current)
    checklist=read(UNIT/'ANIMATION_CHECKLIST.json')
    for r in checklist['rows']:
        if r['id'] in ('shoot_level','shoot_up','shoot_down','alert_idle','relaxed_idle','standing_rest'):
            r['sprite_stage']='FAILED author live integration review on 0.1.53/R70: firing recovery/front-only idle. Previous 3D source approval retained; R73 complete level/directional-idle preview pending author, uninstalled.'
            r['current_integration_correction']='review/shooting_recovery_r73/INCIDENT.md'
    write(UNIT/'ANIMATION_CHECKLIST.json',checklist)
    path=REPO/'PROJECT_WORK_ITEMS.json';d=read(path);p=next(r for r in d['deliverables'] if r['id']=='U-SEN')
    if observed.exists():p['current_parts']='Failed Sentinel live baseline 0.1.53/R70; separate runtime work installed 0.1.54 during R73 authoring with Sentinel atlas unchanged. Approved R71/R72 faster horizontal remains staged only. Complete R73 level recovery/eight-facing idle source preview ready; corrected integration uninstalled.'
    for r in p['items']:
        if r['id']=='U-SEN-10':r['evidence']='R73 complete equipped level/native-cadence preview and eight-direction idle bank ready for author review. 126 fresh equipped arm/body samples clear; 121,869 selector checks and 816 unrelated compiled methods preserved. Other height/alert-entry previews, complete export/install and exact-version live acceptance pending.'
    write(path,d)
    additions={
        'WORK_LOG.md':'\n2026-10-07 Sol: R73 complete level shooting/step-back source preview and eight-facing current idle bank ready, uninstalled. 126 fresh equipped arm/body samples clear after retaining and correcting the initial two-triangle lowering contact; native 129-update shot and phase-six arrow event unchanged. 121,869 actual selector checks; isolated installed-source net481 build has zero warnings/errors and preserves 816 unrelated compiled methods/171 types. Complete decoded pixels reviewed; author source verdict and other-height/alert-entry review precede full export. R72 remains staged, actual runtime 0.1.53/R70. Incident and unit remain OPEN.\n',
        'art/sentinel/ANIMATION_CHECKLIST.md':'\n2026-10-07 R73: author live firing snap/front-only idle reported on actual 0.1.53/R70. Previous R27/R31/R38/R39 source approvals retained. Complete current-look level recovery and all-eight-direction idle bank preview await author verdict; no new installation. See review/shooting_recovery_r73/README.md.\n',
        'art/ART_PROCESS.md':'\nSentinel R73 integration lesson (2026-10-07): native Archer idle slots do not encode facing; a complete native-slot atlas can still contain only front-facing idles. Check eight output directions and repaint on held images. A source recovery endpoint must match the actually installed idle, not merely its own first pose. Follow native repeated/held firing table entries, retain the native projectile event, and inspect every dense recovery sample with current equipment. In this scoped candidate, two left-arm/body triangles were caught only in the full lowering audit and corrected before source review. These checks do not establish corrected live acceptance.\n'}
    for name,addition in additions.items():
        path=REPO/name;data=path.read_bytes()
        if addition.strip().encode() not in data:path.write_bytes(data+addition.encode())
    additions['WORK_LOG.md']+='\n2026-10-07 Sol final verification: separate runtime work installed 0.1.54 during R73 authoring, source 2c5b21933eab3a7f4e35bbfe58d2ebff99f45c52. Sentinel atlas remains R70. The earlier 0.1.53 statement describes the failed collected baseline; rebase eventual correction onto latest committed runtime before delivery. R73 did not install.\n'
    log=REPO/'WORK_LOG.md';last=additions['WORK_LOG.md'].splitlines(keepends=True)[-1].encode()
    if last.strip() not in log.read_bytes():log.write_bytes(log.read_bytes()+last)
    additions['WORK_LOG.md']='\n2026-10-07 Sol: claim Sentinel R73 firing recovery/eight-facing idle incident. Preserved actual 0.1.53/R70 receipt, DLL, manifest and existing log; author melee okay but slow, firing/idle FAILED live review. R72 is staged only. Scope: approved R27/R31 shot timing/relaxed joins and Sentinel-only cosmetic routing; preserve other owners and all gameplay/audio.\n'+additions['WORK_LOG.md']
    additions['DESIGN.md']='\nSentinel correction, author 2026-10-07: smooth step into/out of the shooting stance after each shot preferred; retain direction in all eight idle facings. Current installed melee looks okay but a little slow. Preserve approved Varangian overhead and accelerated horizontal; shooting/idle failed live acceptance remains open.\n'
    write(root/'own_addenda.json',additions)
    print('Recorded complete preview, uninstalled and pending author. Previous source approvals retained.')
if __name__=='__main__':main()
