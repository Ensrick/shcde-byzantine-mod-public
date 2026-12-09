"""Run the frozen cape preview recipe against the third saved trial."""

import hashlib
from pathlib import Path


PARENT = Path(__file__).resolve().with_name('preview.py')
PARENT_SHA = 'd52af121f91d38544528c87db8a1fbf207559f587060fac74f7afc793568aabb'


def load_recipe():
    raw = PARENT.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PARENT_SHA:
        raise RuntimeError('Original cape preview source changed')
    source = raw.decode('utf-8').replace('\r\n', '\n')
    paths = {
        "PRIVATE = REPO / '.codex-tmp/lord-greeting-contact-20261209'":
            "PRIVATE = REPO / '.codex-tmp/lord-greeting-contact-20261209-narrow'",
        "REVIEW = Path('C:/CodexArtReviews/byzantine-lord-greeting-contact-20261209')":
            "REVIEW = Path('C:/CodexArtReviews/byzantine-lord-greeting-contact-20261209-narrow')",
        'greeting_cape_r43_contact1': 'greeting_cape_r43_contact3',
        'cloth_contact1_20261209': 'cloth_contact3_20261209',
    }
    for old, new in paths.items():
        expected = 3 if old == 'greeting_cape_r43_contact1' else 1
        if source.count(old) != expected:
            raise RuntimeError('Changed cape trial path or action anchor: ' + old)
        source = source.replace(old, new)
    # The original recipe uses __file__ to launch its packaging stage. Keep this
    # adapter's filename so that process retains the same third-trial binding.
    scope = dict(__file__=__file__, __name__='_r43_third_preview_recipe')
    exec(compile(source, str(PARENT), 'exec'), scope)
    return scope


_recipe = load_recipe()
PASS = _recipe['PASS']
REJECT = _recipe['REJECT']
REVIEW = _recipe['REVIEW']
SCENE = _recipe['SCENE']
AUDIT = _recipe['AUDIT']
BODY_SHA = _recipe['BODY_SHA']
PYTHON_SHA = _recipe['PYTHON_SHA']
render = _recipe['render']
audit_authority = _recipe['audit_authority']
stage_paths = _recipe['stage_paths']


def required_inputs():
    return {**_recipe['required_inputs'](), str(PARENT): PARENT_SHA}


if __name__ == '__main__':
    import sys

    if len(sys.argv) != 4 or sys.argv[1] != '--package':
        raise SystemExit('Launch through the guarded trial worker')
    _recipe['package'](Path(sys.argv[2]).resolve(), sys.argv[3])
