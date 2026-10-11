"""Replace the lumbar-only R29 target; never blend its blend a second time."""
import hashlib, json
from pathlib import Path
from profile import SOURCE_SHA, FIELD_PATH, FIELD_SHA, SKIRT, smooth, field, apply_weights

SEED_PATH = Path('C:/CodexArtBackups/lord-varangian/skirt_restore_r29/audit_attachment_v1/original_skirt_authority.json')
SEED_SHA = '039db0f8336777be59ef754c0aa1cd623ed39820c4a52f271671bef6debab813'
STATE_SHA = 'de001f2615a7a27abc1804235179bd59b51dcea32b5020a0a874b59f8efba9f7'

def upper_mount(current_state):
    assert hashlib.sha256(SEED_PATH.read_bytes()).hexdigest() == SEED_SHA, 'Original seed file changed'
    record = json.loads(SEED_PATH.read_text())
    seed = record['state']
    digest = hashlib.sha256(json.dumps(seed, sort_keys=True).encode()).hexdigest()
    assert digest == record['state_sha256'] == STATE_SHA, 'Original pre-attachment seed changed'
    for key in ['co', 'faces', 'uv', 'groups', 'materials']:
        assert current_state[key] == seed[key], ('Wrong original skirt surface', key)
    updates = {}
    for index, (co, original) in enumerate(zip(seed['co'], seed['weights'])):
        z = co[2]
        if z <= .80:
            assert current_state['weights'][index] == original
            continue
        t = smooth(.80, .87, z); target = field(z)
        # Change only the added mounting target. Original residual thigh/other
        # influence below the fully matched mount is preserved, not re-blended.
        weights = {n: (1-t)*original.get(n, 0)+t*target.get(n, 0) for n in set(original)|set(target)}
        updates[index] = {n: value for n, value in weights.items() if value > 1e-9}
    assert len(updates) == 990
    return updates
