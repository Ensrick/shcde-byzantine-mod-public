"""Record read-only installed hash and whole-install ABI evidence; never launch."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest().upper()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--game', type=Path, required=True)
    ap.add_argument('--abi', type=Path, required=True)
    args = ap.parse_args()
    receipt = json.loads((ROOT/'runtime/icon-bearer/installed.json').read_text())
    assert receipt['version'] == '0.1.5' and receipt['state'] == 'INSTALLED'
    abi = json.loads(args.abi.read_text())
    target = args.game/receipt['target']
    for item in receipt['files']:
        assert sha(target/item['name']) == item['sha256'], item['name']
    owned = next(p for p in abi['Plugins'] if p['Path'].replace('\\','/').endswith(
        '/ByzantineIconBearerController/ByzantineIconBearerController.dll'))
    assert owned['Status'] == 'OK' and not owned['Errors'], owned
    assert owned['Sha256'].upper() == sha(target/'ByzantineIconBearerController.dll')
    main_owner = next(p for p in abi['Plugins'] if p['Path'].replace('\\','/').endswith(
        '/ByzantineUnits/ByzantineUnits.dll'))
    current_owner_hash = sha(args.game/'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll')
    assert main_owner['Sha256'].upper() == current_owner_hash, 'Owner changed after ABI audit'
    owner_receipt = json.loads((ROOT/'runtime/units/installed.json').read_text())
    owner_file = next(f for f in owner_receipt['files'] if f['path'] == 'ByzantineUnits.dll')
    assert owner_file['sha256'].upper() == current_owner_hash, 'Owner receipt mismatch'
    config = args.game/'BepInEx/config/ByzantinePreview.cfg'
    assert 'BroadCheer = true' in config.read_text(encoding='utf-8-sig')
    current = json.loads((ROOT/'art/icon_bearer/review/victory_r8/CURRENT.json').read_text())
    current.update(install_compatibility='passed' if abi['Summary']['Broken'] == 0 else 'blocked',
        integration_blockers=[p['Assembly'] for p in abi['Plugins'] if p['Status'] in ('BROKEN','ERROR')])
    record = {
        'schema':'icon-bearer-cheer-install-verification/1',
        'checkedAtUtc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'version':receipt['version'], 'sourceCommit':receipt['sourceCommit'],
        'installedAt':receipt['installed'], 'state':'INSTALLED',
        'approvedSceneSha256':receipt['victory']['sceneSha256'],
        'files':receipt['files'], 'allOwnedHashesMatch':True,
        'initialOwnerDllSha256':receipt['ownerDllSha256'],
        'currentOwnerDllSha256':current_owner_hash,
        'currentOwnerAssembly':main_owner['Assembly'],
        'currentOwnerSourceCommit':owner_receipt['sourceCommit'],
        'currentOwnerReceipt':'runtime/units/installed.json',
        'nativeMenuSetting':receipt['nativeMenuConfig']['setting'],
        'nativeMenuConfigSha256':sha(config), 'rollback':receipt['backup'],
        'bootstrap':receipt['dependencyStack']['bootstrap'],
        'dependencyExecutableMembers':len(receipt['dependencyStack']['members']),
        'wholeInstallAbi':{
            'checkedAtUtc':abi['CheckedAtUtc'], 'seVersion':abi['SeVersion'],
            'seSha256':abi['SeSha256'], 'nativeSha256':abi['NativeSha256'],
            'summary':abi['Summary'], 'controller':owned['Assembly'],
            'controllerStatus':owned['Status'], 'controllerErrors':owned['Errors'],
            'blockedAssemblies':current['integration_blockers'],
            'warnings':[{ 'assembly':p['Assembly'], 'warnings':p['Warnings'] }
                for p in abi['Plugins'] if p['Warnings']],
            'passed':abi['Summary']['Broken'] == 0,
            'boundary':'Offline exact assembly binding/native-site audit; no live SE/Unity feature acceptance.'},
        'gameStarted':False, 'desktopControlled':False, 'liveAcceptance':'pending'
    }
    output = ROOT/'runtime/icon-bearer/CHEER_INSTALL_VERIFICATION_2026-10-08.json'
    output.write_text(json.dumps(record,indent=2)+'\n')
    (ROOT/'art/icon_bearer/review/victory_r8/CURRENT.json').write_text(json.dumps(current,indent=2)+'\n')
    print('Owned installed hashes PASS; whole-install ABI '+current['install_compatibility'].upper())

if __name__ == '__main__':
    main()
