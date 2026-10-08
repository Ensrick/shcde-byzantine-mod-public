"""Read-only verification of the supported SE bundle and compile inputs."""
import hashlib,json,xml.etree.ElementTree as ET
from pathlib import Path
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper()

def inventory(game,units,receipt,stack_receipt):
    package=json.loads(receipt.read_text())
    assert package['version'] in ('2.14.0','2.14.1') and package['completeBundle']
    bundle=[]
    for row in package['bundleFiles']:
        if row['path'].startswith('BepInEx/config/'):continue
        actual=sha(game/row['path']);assert actual==row['sha256'],row['path']
        bundle.append({'path':row['path'],'sha256':actual})
    stack=json.loads(stack_receipt.read_text())
    assert stack['passed'] and stack['bootstrap']['tag']=='v5.4.23.5'
    assert stack['bootstrap']['archiveSha256']=='82f9878551030f54657792c0740d9d51a09500eeae1fba21106b0c441e6732c4'
    bootstrap=[row for row in stack['members'] if row['kind']=='BepInEx']
    assert bootstrap
    for row in stack['members']:assert sha(game/row['path'])==row['sha256'],row['path']
    core=game/'BepInEx/core/BepInEx.dll'
    assert sha(core)=='8255B28902886085C578B9E427D3073C97002DB85176D2090CDEDA90EF14CE70'
    values={'GameDir':str(game),'ManagedDir':str(game/'Stronghold Crusader Definitive Edition_Data/Managed'),'ExtenderDir':str(game/'BepInEx/plugins/000shcdese')}
    references=[]
    for ref in ET.parse(units/'ByzantineUnits.csproj').findall('.//Reference'):
        name=ref.findtext('HintPath');assert name
        for key,value in values.items():name=name.replace('$('+key+')',value)
        path=Path(name.replace('\\','/'));assert path.is_relative_to(game)
        references.append({'path':path.relative_to(game).as_posix(),'sha256':sha(path),'reference':ref.attrib['Include']})
    # Runtime checks separately verify their exact native binary path/offsets.
    return {'supported_bepinex':'5.4.23.5','bepinex_sha256':sha(core),
        'bepinex_authority':stack['bootstrap']['officialRelease'],
        'bootstrap_complete_bundle_files':bootstrap,'stack_receipt_sha256':sha(stack_receipt),
        'bootstrap_changed_by':'Icon Bearer owner; this Sentinel installer preserves the already installed bootstrap',
        'upstream_bepinex_latest_reviewed':'5.4.23.5','se_bundle_receipt_sha256':sha(receipt),
        'se_bundle_release':package['releaseUrl'],'se_complete_bundle_files':bundle,
        'compile_references':references,'live_activation':'pending author launch'}

def pinned(game,evidence):
    for row in evidence['se_complete_bundle_files']+evidence['bootstrap_complete_bundle_files']+evidence['compile_references']:
        assert sha(game/row['path'])==row['sha256'],'Dependency changed: '+row['path']
