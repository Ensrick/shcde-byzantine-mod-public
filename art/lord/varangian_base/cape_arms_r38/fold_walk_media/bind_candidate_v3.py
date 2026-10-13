"""Bind completed fold002 native data before first pixels; no scene import or save."""
from pathlib import Path
import argparse
import datetime
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import media_common_v3 as c


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--expect-sha256', required=True)
    args = parser.parse_args()
    c.require(len(args.expect_sha256) == 64 and all(q in '0123456789abcdef' for q in args.expect_sha256), 'Supply the actual completed candidate SHA256')
    c.require((c.OWN / 'FREEZE_V3.json').exists(), 'Recipe freeze must precede native binding')
    c.check_dependencies()
    runtime = c.check_package_runtime()
    c.check_executables(blender=True)
    inputs = c.candidate_inputs(c.CANDIDATE, require_binding=False)
    c.require(inputs['source_sha256'] == args.expect_sha256, 'Completed candidate differs from dispatch authority')
    c.owned_root(c.BANK_ROOT).mkdir(parents=True, exist_ok=True)
    c.require(not c.NATIVE_BINDING.exists(), 'Existing binding remains immutable')
    record = {'schema': 'R38 fold002 completed native corrected metadata binding v2',
              'created_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'status': 'ACTUAL COMPLETED NATIVE BOUND BEFORE PIXELS; SAVED SCENE CHECKS STILL REQUIRED',
              'expected_candidate_sha256': args.expect_sha256,
              'recipe_freeze_sha256': c.sha(c.OWN / 'FREEZE_V3.json'),
              'production_recipes': c.recipe_hashes(), 'native_inputs': inputs,
              'package_runtime': runtime, 'bind_script_sha256': c.sha(__file__),
              'new_pixels_before_binding': 0, 'prior_v1_pixel_adoption': 'Separately pinned actual original PNG bytes; no regenerated pixels claimed',
              'limits': 'Raw/source/setup/clock/pin/connectivity provenance only. Actual saved actor/replay/UV/material checks precede rendering. Contacts/full motion/author/loop acceptance unclaimed.'}
    c.write_new_json(c.NATIVE_BINDING, record)
    c.verify_inputs(inputs)
    print('Fold002 immutable native binding', c.NATIVE_BINDING, c.sha(c.NATIVE_BINDING), flush=True)


if __name__ == '__main__':
    main()
