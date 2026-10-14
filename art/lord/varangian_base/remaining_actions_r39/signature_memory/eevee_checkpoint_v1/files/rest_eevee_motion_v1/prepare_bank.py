"""Prepare only one metadata-only full-source rest EEVEE bank. No native launch."""
import ast
import copy
import difflib
import json
import shutil
from pathlib import Path
import common_eevee as c

OWN=Path(__file__).resolve().parent
ROOT=OWN.parents[1]
BASE=Path('__R39_BIND_WORK_ROOT_FWD__/media/rest_body_v1_source_v1')
BANK=c.ROOT/'rest_eevee_motion_v1'


def main():
    baseline=c.read(BASE/'FREEZE.json');original=c.read(BASE/'SPEC.json')
    c.require(c.sha(BASE/'SPEC.json')==baseline['spec_sha256']=='cf81d814be1964437c6ffd151c112b80e84578538247cfbb2d1a0606ec565fd7','Original rest phase plan drift')
    for role in ['recipes','binaries','input_hashes']:
        for path,digest in baseline[role].items():c.require(c.sha(path)==digest,'Original authority drift: '+path)
    spec=copy.deepcopy(original)
    spec.update(schema='lord_r39_eevee_motion_spec/1',id='rest_eevee32_motion_review',samples=32,
                render_engine='BLENDER_EEVEE_NEXT',raytracing=False,export_allowed=False,
                original_cycles_spec_sha256=baseline['spec_sha256'],source_time_only=True)
    spec['limitations']=['EEVEE32, ray tracing off: explicit body-motion-only lighting fidelity. Gold highlights and floor shadows differ from Cycles; no shading acceptance or sprite/game export.',
                          'Complete original source-time three-second rest action at60Hz, sampled at30fps in three fixed views. Native engine idle entry/facing/pose mapping is separate and remains pending.']+spec['limitations']
    extra={str(BASE/'SPEC.json'):c.sha(BASE/'SPEC.json'),str(BASE/'FREEZE.json'):c.sha(BASE/'FREEZE.json'),
           str(ROOT/'signature_memory/rest_render_compare_v2/G46_RECEIPT.json'):'f27b0f16cdc9302c967fc7bf966d56d64aa2d4900544150773dcd0a0a576b8d6',
           str(ROOT/'signature_memory/rest_render_compare_v2/compare_render.py'):'5e730c9509f757e378928d70e8095e4c4eef6be960dfade753d9d7b359005046',
           str(ROOT.parent/'skirt_restore_r29/model_signature.py'):'2bc2c1859be57ac2649e277c1a26326b2c787cd1ff3aff19f1fa57d281903e47',
           str(OWN.parent/'owned_exit_v1/FREEZE.json'):'c6ffafa8e09b2ee30733c63c0645dc1aca9b816cec1a4936074d7f733d1562fa',
           str(OWN.parent/'owned_exit_v1/owned_process.py'):'a78840b8320a0c9d7f440261f03bd32e87dce81955f20b1d76a87457693483af',
           str(OWN.parent/'owned_exit_v1_peer_review/INDEPENDENT_REVIEW.json'):'5c81436134cc14c4dbd3fab1573c7237172d2a5c54912363c7fd4325ed9c0f1c',
           str(ROOT/'media/guarded_dispatch_r1/launch_gate_media_v3.py'):'9f7422060d26bf08704016136da01f5e41bf7308c105c714ad865f574cc5e1db',
           str(OWN.parent/'lean_actor/run_authority.py'):'b33e8d47c7b144a999358d4eb41c5797224b5c75a701dad507fb7a3e40c4f6c1'}
    spec['check_authorities'].update(extra)
    c.validate_spec(spec);c.require(len(c.unique_phases(spec))==90,'Original complete phase plan required')
    for path,digest in extra.items():c.require(c.sha(path)==digest,'Extra authority drift: '+path)
    c.require(not BANK.exists() and BANK.parent.is_dir(),'Fresh documented output parent required')
    # Actual G46 sizes are small; retain a conservative local estimate before media creation.
    c.require(shutil.disk_usage(BANK.parent).free>2_000_000_000,'At least2GB work disk space required')
    BANK.mkdir();c.write_new(BANK/'SPEC.json',spec)
    recipes=dict(baseline['recipes'])
    for path in OWN.glob('*.py'):ast.parse(path.read_text());recipes[str(path)]=c.sha(path)
    freeze=dict(schema='lord_r39_eevee_motion_freeze/1',spec_sha256=c.sha(BANK/'SPEC.json'),recipes=recipes,
                binaries=baseline['binaries'],input_hashes=c.input_hashes(spec),unique_phases=c.unique_phases(spec),
                output_frames=90,views=spec['views'],duration_seconds=3.,render_engine='BLENDER_EEVEE_NEXT',samples=32,raytracing=False,
                owned_monitor=str(OWN.parent/'owned_exit_v1/owned_process.py'),launch_gate=str(ROOT/'media/guarded_dispatch_r1/launch_gate_media_v3.py'),
                affinity_source=str(OWN.parent/'lean_actor/run_authority.py'),native_saves=0,native_solves=0,
                estimated_new_media_bytes=200_000_000,source_time_only=True,export_allowed=False)
    c.write_new(BANK/'FREEZE.json',freeze)
    for orig,new in [('common.py','common_eevee.py'),('render_v3.py','render_eevee.py'),('package.py','package_eevee.py')]:
        (OWN/(new+'.original.diff')).write_text(''.join(difflib.unified_diff((ROOT/'media'/orig).read_text().splitlines(True),(OWN/new).read_text().splitlines(True),fromfile='original/'+orig,tofile='eevee/'+new)),encoding='utf-8')
    print(json.dumps({'bank':str(BANK),'spec_sha256':c.sha(BANK/'SPEC.json'),'freeze_sha256':c.sha(BANK/'FREEZE.json'),'native_launches':0,'expected_new_pngs':270,'source_time_only':True}))


if __name__=='__main__':main()
