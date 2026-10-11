"""Spatial source-belt field and explicitly scoped front armor response."""
import hashlib, json
from pathlib import Path
import numpy as np
from profile_original_seed import SEED_PATH, SEED_SHA, STATE_SHA
from profile import smooth, apply_weights, SOURCE_SHA, SKIRT

OWN = Path(__file__).parent
MAP = Path('C:/CodexArtBackups/lord-varangian/waist_connection_r31/reference_review/mapping_v3/mount_map.json')
MAP_SHA = 'ba6d4e89a9692e43bfbf427f341c1882fb8873e55056a48b1931d2b7e7ffaba6'
NAMES = ['Lord_R14_Belt', 'Lord_R14_Waist_Cushion', 'Lord_R14_Lamellar_Torso', SKIRT]

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def mix(old, target, alpha):
    return {n: (1-alpha)*old.get(n, 0)+alpha*target.get(n, 0)
            for n in sorted(set(old)|set(target))
            if (1-alpha)*old.get(n, 0)+alpha*target.get(n, 0) > 1e-9}

def apply_profile(front_relief=0.):
    import bpy
    from protected_skirt import snapshot
    from source_belt_field import BeltSpatialGuide
    assert front_relief in [0., .15, .35]
    assert sha(OWN/'audit_waist/source_belt_field.py') == '70ac593637b02a4d1b2d51ac928236e0c861eeee1f30b88b500608248316b984'
    assert sha(SEED_PATH) == SEED_SHA and sha(MAP) == MAP_SHA
    seed_record = json.loads(SEED_PATH.read_text()); seed = seed_record['state']
    assert hashlib.sha256(json.dumps(seed, sort_keys=True).encode()).hexdigest() == STATE_SHA
    mapping = json.loads(MAP.read_text())
    assert mapping['source_sha256'] == SOURCE_SHA and len(mapping['rows']) == 2182
    guide = BeltSpatialGuide()
    reports = {}; all_updates = {}
    for name in NAMES:
        obj = bpy.data.objects[name]; state = snapshot(obj); updates = {}; info = []
        if name == SKIRT:
            for key in ['co','faces','uv','groups','materials']:
                assert state[key] == seed[key], (name, key)
        for i, (co, current) in enumerate(zip(state['co'], state['weights'])):
            z = co[2]
            if name == 'Lord_R14_Lamellar_Torso' and z >= 1.12: continue
            if name == SKIRT:
                row = mapping['rows'][i]
                # Preserve old rear/lateral lower skin. A separate source-UV
                # front sector follows the leg while sharing more waist support.
                u = row['original_plate_uv'][0]
                front = 1-smooth(.4706, .546814, u)
                amount = smooth(.80, .87, z)
                if front_relief:
                    amount = amount+(1-amount)*front_relief*front
                if amount == 0: continue
                desired, evidence = guide.sample(co)
                replacement = mix(seed['weights'][i], desired, amount)
            else:
                desired, evidence = guide.sample(co)
                amount = 1-smooth(1.08, 1.12, z) if 'Torso' in name else 1.
                replacement = mix(current, desired, amount)
            if replacement != current:
                updates[i] = replacement
                info.append(dict(id=i,amount=amount,source_query=evidence))
        # Skin-only fitting needs no new mesh datablock. Explicitly require
        # single object ownership so another surface cannot receive the edits.
        owners = [o.name for o in bpy.data.objects if o.type == 'MESH' and o.data == obj.data]
        assert owners == [name], ('Shared skin data; do not change another object',name,owners)
        apply_weights(obj, updates)
        after = snapshot(obj)
        for key in ['co','faces','uv','groups','materials']:
            assert after[key] == state[key], (name,key)
        held = [i for i in range(len(state['co'])) if i not in updates]
        assert all(after['weights'][i] == state['weights'][i] for i in held)
        all_updates[name] = updates
        reports[name] = dict(changed_ids=sorted(updates), held_ids=held, query_receipts=info)
    return dict(status='UNSAVED PROFILE', front_relief=front_relief,
                source_sha256=SOURCE_SHA, map_sha256=MAP_SHA, seed_sha256=SEED_SHA,
                guide=dict(path=str(guide.path),sha256=guide.sha,current_bind_heads=guide.current_heads,
                  interpolation='Periodic angle/anatomical height; original exterior belt sheet; full weights first, then central-owner normalization; clamps explicit.'),
                objects=reports, expected_updates=all_updates)
