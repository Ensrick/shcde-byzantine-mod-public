"""Original greeting V8 saved audit with an explicitly bound import-only native shim."""
from pathlib import Path
import argparse
import sys

OWN=Path(__file__).resolve().parent
CLOTH=OWN.parent/'cloth'
UNIT=OWN.parents[1]
sys.path.insert(0,str(CLOTH))
from case_common import c,PIPE,load

SOURCE_HASHES={'cloth_pipeline/saved_audit_v8/run_saved_audit_v8.py': 'c24c0b37380eb9330af551f4e922f8668bc3726c57b3b554d575938b3d4ccf74', 'cloth_pipeline/run_saved_audit.py': '7e0a0e1e572f204d29ac70f7ddee268bb698f952591e3d250ddfe94f08356a77', 'cloth_pipeline/dispatch.py': '6cab2e4ecb7ea07f269071cd091f0f51bf3f1dd7dfd07c00556653868f40e3d9', 'cloth_pipeline/audit_saved.py': 'f694410cdf0de3bc316e46defebad0d8230c974e551182a64be39f8caf317b68', 'cloth_pipeline/contract.py': '4f5ea2f0043139dea99a9dcebf824172ea7bd1261b7c98804ae09fa0e294e37a', 'cloth_pipeline/completed_output.py': '6a9c85ba4efc12ff0925b206d41dde0e254cf4cd1d50f09e33d190a8ba91bbb7', 'greeting_r41/cloth/case_common.py': 'd0a2903533ed807208204927c724ec99b5cf1cd9b6305f6c6b45ffc42d99bd39', 'greeting_r41/cloth/native_bootstrap.py': '8894cfc759b89adaf70658c8cefa51038a094fafbd454793382bb7ab555b6a41', 'greeting_r41/cloth/audit_dispatch.py': '7fd18cdd46d9b548fd81db09bbc4e2879dfb0e76c458b4b31c92e7adf10b40bc', 'greeting_r41/cloth/owned_process.py': 'c43744a8cff3d0a6aa72c53158e184e2d753a2c755f93adc36e8b95e9d32be95', 'greeting_r41/cloth/material_readback.py': '20ac92eb1319bdb4d0e09ec15766098b4a26081a9aa26acc38b9e6346361492c'}
NATIVE_SHA='c66ecedc108e34fae1d8d3500ad6a3c317be69793c0658c54634c5825b3241ab'


def bound_sources(expected_recipe_sha):
    c.require(c.sha(__file__)==expected_recipe_sha,'Reviewed R48 host recipe changed')
    files={str((UNIT/relative).resolve()):digest for relative,digest in SOURCE_HASHES.items()}
    files[str((OWN/'native_audit.py').resolve())]=NATIVE_SHA
    files[str(Path(__file__).resolve())]=expected_recipe_sha
    c.verify_files(files)
    return files


def adapted_source():
    original=PIPE/'saved_audit_v8/run_saved_audit_v8.py'
    text=original.read_text(encoding='utf-8')
    # Exactly the existing frozen greeting adapter's resource changes.
    c.require(text.count("'gate_seconds': 600.")==1 and text.count('now - gate_start < 600')==1,
              'Original V8 startup deadline anchors changed')
    text=text.replace("'gate_seconds': 600.","'gate_seconds': 300.").replace('now - gate_start < 600','now - gate_start < 300')
    old="            def factory():\n                return subprocess.Popen"
    new="            def factory():\n                fresh=api.ram()\n                c.require(fresh>=6. and time.monotonic()-gate_start<300, 'Fresh saved observer6GiB/300s gate refused before child')\n                record['actual_pre_popen_available_gib']=fresh\n                return subprocess.Popen"
    c.require(text.count(old)==1,'Original V8 retained-handle factory anchor changed')
    text=text.replace(old,new)
    # Only two R48 additions: bind actual new sources and launch the new shim.
    old="    fp = job / 'FREEZE.json'; c.write(fp, freeze)"
    new="    own_sha.update(_r48_sources)\n    fp = job / 'FREEZE.json'; c.write(fp, freeze)"
    c.require(text.count(old)==1,'Original V8 orchestration freeze anchor changed')
    text=text.replace(old,new)
    old="str(OWN / 'native_bootstrap.py')"
    c.require(text.count(old)==1,'Original V8 native command anchor changed')
    text=text.replace(old,'str(_r48_bootstrap)')
    return original,text


def main():
    parser=argparse.ArgumentParser(add_help=False)
    parser.add_argument('--recipe-sha256',required=True)
    args,remaining=parser.parse_known_args()
    sources=bound_sources(args.recipe_sha256)
    sys.argv=[sys.argv[0]]+remaining
    load('owned_process',CLOTH/'owned_process.py')
    # Host imports stay explicit too; the frozen V8 module subsequently puts
    # PIPE first, while the native bootstrap still needs its own preload.
    dispatch=load('dispatch',PIPE/'dispatch.py')
    c.require(dispatch.c is c and sys.modules['contract'] is c,'Cached greeting contract changed')
    original,text=adapted_source()
    module=load('_r48_original_greeting_saved_dispatch',original,text)
    module.OWN=CLOTH
    module._r48_sources=sources
    module._r48_bootstrap=OWN/'native_audit.py'
    return module.main()


if __name__=='__main__':raise SystemExit(main())
