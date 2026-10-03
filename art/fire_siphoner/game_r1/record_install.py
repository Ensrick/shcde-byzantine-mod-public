"""Record the installed Fire Siphoner scope without committing unrelated receipts.

Rechecks the actual installed bytes, source hashes and protected prior inventory.
Does not launch the game or write anything outside this unit's review folder.
"""
import hashlib, json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
record_path=ROOT/'runtime/units/installed.json'
record=json.loads(record_path.read_text(encoding='utf-8-sig'))
event=record['fireSiphonerAssemblyUpdates'][-1]
assert record['version']=='0.1.38' and event['version']=='0.1.38'
plugin=Path(record['game'])/'BepInEx/plugins/ByzantineUnits'
backup=Path(event['backup'])
assert backup.resolve().is_relative_to((ROOT/'runtime/units/backups').resolve())
previous=json.loads((backup/'installed.json').read_text(encoding='utf-8-sig'))
atlas_rel='units/FireSiphoner/body_arab_grenadier/'
changed_core={'ByzantineUnits.dll','info.json','units/FireSiphoner/siphon_attachments.json'}
unchanged=[]
for item in previous['files']:
    rel=item['path'].replace('\\','/')
    if rel in changed_core or rel.startswith(atlas_rel): continue
    assert sha(plugin/rel)==item['sha256'].lower(),rel
    unchanged.append(rel)
for item in record['files']:
    path=plugin/item['path'].replace('\\','/')
    assert path.stat().st_size==item['bytes'] and sha(path)==item['sha256'].lower(),path
assert len([p for p in plugin.rglob('*') if p.is_file()])==len(record['files'])
atlas=plugin/atlas_rel
manifest=json.loads((atlas/'manifest.json').read_text())
attachments=plugin/'units/FireSiphoner/siphon_attachments.json'
table=json.loads(attachments.read_text())
assert table['separate_effect'] and not table['fire_baked_into_sprites']
assert sha(atlas/'manifest.json')==table['atlas_manifest_sha256']
assert sha(plugin/'ByzantineUnits.dll')==event['assemblySha256'].lower()
assert sha(attachments)==event['attachmentSha256'].lower()
sources_path=ROOT/'runtime/preview/out/identity_units/FireSiphoner/sources.json'
sources=json.loads(sources_path.read_text(encoding='utf-8-sig'))
for rel,entry in sources['inputs'].items(): assert sha(ROOT/rel)==entry['sha256'].lower(),rel
checks_path=backup/'installed_checks.log'
checks=checks_path.read_text(encoding='utf-8-sig')
assert 'ALL CHECKS PASSED' in checks and '\nFAIL ' not in checks
final=json.loads((ROOT/'art/fire_siphoner/finish_r1/final_receipt.json').read_text())
source_model=ROOT/'art/fire_siphoner/finish_r1/fire_siphoner_final_art_r1.blend'
assert sha(source_model)==final['candidate_sha256']==table['model_sha256']
result={
    'schema':'byzantine_fire_siphoner_game_install/1','status':'installed; author live QA pending',
    'at':event['at'],'version':record['version'],'runtime_source_commit':event['sourceCommit'],
    'game':record['game'],'game_launched':False,'backup':str(backup),
    'atlas':str(atlas),'frames':manifest['frames'],'normal':manifest['normal'],
    'alternate':manifest['alternate'],'pages':len(manifest['pages']),
    'private_banks':['ready','rest','inspection','run','vertical','cheer','aim_low','aim_high'],
    'team_mask_strength':manifest['teamMaskStrength'],'round_trip':manifest['roundTrip'],
    'atlas_manifest_sha256':sha(atlas/'manifest.json'),
    'attachment_file':str(attachments),'attachment_sha256':sha(attachments),
    'attachment_frames':len(table['frames']),'fire_baked_into_model_or_sprites':False,
    'source_model':str(source_model),'source_model_sha256':sha(source_model),
    'source_inputs_rechecked':len(sources['inputs']),'source_record_sha256':sha(sources_path),
    'assembly_sha256':sha(plugin/'ByzantineUnits.dll'),
    'installed_receipt_sha256':sha(record_path),'installed_files_verified':len(record['files']),
    'unrelated_previous_files_verified_byte_identical':len(unchanged),
    'other_plugins_config_unchanged':'verified by scoped installer pre/post fingerprint',
    'offline_checks':'ALL CHECKS PASSED','offline_checks_log':str(checks_path),
    'offline_checks_sha256':sha(checks_path),
    'live_qa':str(HERE/'IN_GAME_QA.md'),
    'pending':['separate flame stream graphics/timing/mechanics',
               'independent 50/50 clean-shaven/black-beard shuffle bag (this atlas is bearded)',
               'new device sound effects (existing Greek voice pack preserved)',
               'additional carry/run/idle joins retained in art, beyond first native-state routing',
               'author in-game review of animation timing, masks, sounds and behavior'],
}
assert result['frames']==result['attachment_frames']==3496
(HERE/'install_receipt.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:result[k] for k in ('status','version','frames','attachment_frames',
    'source_inputs_rechecked','installed_files_verified','unrelated_previous_files_verified_byte_identical',
    'offline_checks','game_launched')}))
