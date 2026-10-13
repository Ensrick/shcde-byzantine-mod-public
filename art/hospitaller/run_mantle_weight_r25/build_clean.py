"""Replay only a validated clean startup, preserving its native headwind and mass."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
stage = Path(sys.argv[sys.argv.index('--stage') + 1])
receipt = json.loads(stage.with_name('startup.json').read_text())
assert receipt['stage_sha256'] == 'ccd95e773012581029e004d373f601ddd2ab3d756d4f11952e372abaade4b83a'
assert receipt['rest_sha256'] == '7c4efdd2b2a692688710eee020f110122acb878d39ad491fb376191a96bd45d6'
assert receipt['free_start_contacts_clear']
assert receipt['after']['zero_edges'] == receipt['after']['degenerate_triangles'] == receipt['after']['disjoint_self_crossings'] == 0
assert receipt['capture_verification']['samples'] == 481
assert max(receipt['capture_verification']['maximum_bone_world_drift'],
           receipt['capture_verification']['maximum_source_surface_world_drift']) < 2e-6
implementation = HERE / 'build.py'
code = implementation.read_text()
marker = "STAGE_SHA='8d4875719bd726c8647e0e377fd0ae0d7878a2903f3ed024e7b35531b2342d16'"
assert code.count(marker) == 1
code = code.replace(marker, f"STAGE_SHA='{receipt['candidate_sha256']}'")
marker = "    r['correction_round']='R25 mass-only native-stage replay'"
assert code.count(marker) == 1
code = code.replace(marker, """    assert a.mass_multiplier==1
    assert cloth.settings.effector_weights.wind==1
    r['correction_round']='R25 clean relaxed startup, original mass and headwind'
    r['mantle_mass_trial']['change']='Mass unchanged; validated native_startup contains initialization changes'
    r['clean_replay_builder_sha256']=sha(implementation)""")
scope = dict(__file__=str(Path(__file__)), __name__='r25_clean_replay', implementation=implementation)
exec(compile(code, str(implementation), 'exec'), scope)
scope['main']()
