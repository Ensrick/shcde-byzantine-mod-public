"""Pin freshly authenticated complete installed packages and actual compiler references."""
import hashlib,json,xml.etree.ElementTree as ET
from pathlib import Path
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()
def inventory(game,units,stack_receipt):
    stack=json.loads(stack_receipt.read_text(encoding='utf-8-sig'))
    assert stack['passed'] and stack['scriptExtender']['passed']
    assert stack['bootstrap']['tag']=='v5.4.23.5','Review changed supported bootstrap before promotion'
    assert stack['bootstrap']['archiveSha256']=='82f9878551030f54657792c0740d9d51a09500eeae1fba21106b0c441e6732c4'
    for row in stack['members']:assert sha(game/row['path'])==row['sha256'],row['path']
    bundle=[r for r in stack['members'] if r['kind']=='SE'];bootstrap=[r for r in stack['members'] if r['kind']=='BepInEx']
    assert bundle and bootstrap
    values={'GameDir':str(game),'ManagedDir':str(game/'Stronghold Crusader Definitive Edition_Data/Managed'),
            'ExtenderDir':str(game/'BepInEx/plugins/000shcdese')}
    refs=[]
    for ref in ET.parse(units/'ByzantineUnits.csproj').findall('.//Reference'):
        name=ref.findtext('HintPath');assert name
        for k,v in values.items():name=name.replace('$('+k+')',v)
        path=Path(name.replace('\\','/'));assert path.is_relative_to(game)
        refs.append({'path':path.relative_to(game).as_posix(),'sha256':sha(path),'reference':ref.attrib['Include']})
    return {'supported_bepinex':'5.4.23.5','se_version':stack['scriptExtender']['installedVersion'],
            'se_release':stack['scriptExtender']['officialReleaseUrl'],'se_archive_sha256':stack['seArchiveSha256'],
            'se_complete_bundle_files':bundle,'bootstrap_complete_bundle_files':bootstrap,'compile_references':refs,
            'stack_receipt_sha256':sha(stack_receipt),'live_activation':'requires author game session'}
def pinned(game,evidence):
    for row in evidence['se_complete_bundle_files']+evidence['bootstrap_complete_bundle_files']+evidence['compile_references']:
        assert sha(game/row['path'])==row['sha256'],'Dependency changed: '+row['path']
