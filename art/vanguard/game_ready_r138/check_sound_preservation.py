"""Verify the frozen rebase chain and actual authorized sound state without playback."""
import argparse,hashlib,json
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
ap=argparse.ArgumentParser();ap.add_argument('--plan',type=Path,required=True);ap.add_argument('--runtime',type=Path,required=True);a=ap.parse_args()
p=read(a.plan);O=Path(p['output']);game=Path(p['game']);b=read(O/'build.json');rebase=read(a.runtime/'rebase.json')
assert sha(b['dll'])==rebase['candidateSHA256']==b['dllSha256']
single=read(a.runtime/'single_method_scope.json');scope=read(a.runtime/'compiled_scope.json')
assert single['passed'] and single['only_cosmetic_selector_and_plugin_version_changed']
assert single['after_sha256']==sha(b['dll']) and scope['unexpectedDifferences']==[]
bow=read(R/'runtime/combat-audio/BOW_SOUND_INSTALL_2026-10-09.json')
actual=[]
for rel,row in bow['files'].items():
 assert sha(game/rel)==row['after'];actual.append({'path':rel,'sha256':row['after']})
assert sha(game/'BepInEx/plugins/ByzantineCombatAudio/ByzantineCombatAudio.dll')==bow['pluginSHA256Unchanged']
absent=['ByzantineCombatAudio/ShieldHits.dat','ByzantineUnits/ArmorOrders.dat','ByzantinePreview/SpearAudio/SpearImpacts.dat']
for rel in absent:assert not(game/'BepInEx/plugins'/rel).exists()
result={'passed':True,'candidateSHA256':sha(b['dll']),'singleMethodRebaseReceiptSHA256':sha(a.runtime/'single_method_scope.json'),
 'currentForeignMethodScopeSHA256':sha(a.runtime/'compiled_scope.json'),'bowState':actual,'absentPacks':absent,
 'scope':'Exact quiet candidate chain, nonowned method preservation and authorized bow-only physical files; no playback/live cadence claim.'}
(O/'sound_preservation.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS frozen quiet runtime chain and current authorized bow/hurt state')
