"""Read-only verification of the supported SE bundle and compile inputs."""
import hashlib,json,xml.etree.ElementTree as ET
from pathlib import Path
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper()

def inventory(game,units,receipt):
    package=json.loads(receipt.read_text())
    assert package['version']=='2.14.0' and package['completeBundle']
    bundle=[]
    for row in package['bundleFiles']:
        if row['path'].startswith('BepInEx/config/'):continue
        actual=sha(game/row['path']);assert actual==row['sha256'],row['path']
        bundle.append({'path':row['path'],'sha256':actual})
    # Official SE2.14 README targets this BepInEx distribution. Upstream5.4.23.5
    # exists; changing bootstrap distribution is separate maintained scope.
    core=game/'BepInEx/core/BepInEx.dll'
    assert sha(core)=='A64AC503266928D4A939821FBA912B0510BA4AF50A9649072F0C408146ABAD63'
    values={'GameDir':str(game),'ManagedDir':str(game/'Stronghold Crusader Definitive Edition_Data/Managed'),'ExtenderDir':str(game/'BepInEx/plugins/000shcdese')}
    references=[]
    for ref in ET.parse(units/'ByzantineUnits.csproj').findall('.//Reference'):
        name=ref.findtext('HintPath');assert name
        for key,value in values.items():name=name.replace('$('+key+')',value)
        path=Path(name.replace('\\','/'));assert path.is_relative_to(game)
        references.append({'path':path.relative_to(game).as_posix(),'sha256':sha(path),'reference':ref.attrib['Include']})
    native=game/'Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/Native.dll'
    # Runtime checks separately verify their exact native binary path/offsets.
    return {'supported_bepinex':'5.4.23.4','bepinex_sha256':sha(core),
        'bepinex_authority':'https://gitlab.com/rawra-stronghold-crusader/shcde-script-extender/-/blob/v2.14.0/README.md',
        'upstream_bepinex_latest_reviewed':'5.4.23.5','se_bundle_receipt_sha256':sha(receipt),
        'se_bundle_release':package['releaseUrl'],'se_complete_bundle_files':bundle,
        'compile_references':references,'live_activation':'pending author launch'}

def pinned(game,evidence):
    for row in evidence['se_complete_bundle_files']+evidence['compile_references']:
        assert sha(game/row['path'])==row['sha256'],'Dependency changed: '+row['path']
