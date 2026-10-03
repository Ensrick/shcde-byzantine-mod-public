"""Check guard continuity between the four native passes for every aim height."""
from pathlib import Path
import hashlib, json, math

HERE = Path(__file__).resolve().parent
rows = []
sources = {}
for pitch in ('up', 'level', 'down'):
    actions = {}
    for kind in ('low', 'high', 'overhand'):
        p = HERE / 'poses' / f'{kind}_{pitch}.json'
        sources[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
        actions[kind] = next(iter(json.loads(p.read_text())['actions'].values()))
    for before, after in [('low', 'high'), ('high', 'low'), ('low', 'overhand'), ('overhand', 'low')]:
        a, b = actions[before], actions[after]
        max_angle = max_distance = 0.0
        for bone, seq in a['rotation_quaternion'].items():
            q, r = seq[-1], b['rotation_quaternion'][bone][0]
            dot = abs(sum(x * y for x, y in zip(q, r)))
            dot /= math.sqrt(sum(x*x for x in q) * sum(x*x for x in r))
            max_angle = max(max_angle, math.degrees(2 * math.acos(min(1.0, dot))))
        for bone, seq in a['location'].items():
            max_distance = max(max_distance, math.dist(seq[-1], b['location'][bone][0]))
        rows.append(dict(pitch=pitch, before=before, after=after,
                         maximum_bone_rotation_degrees=max_angle,
                         maximum_bone_translation_m=max_distance))
report = dict(status='guard continuity pass', transitions=rows, source_sha256=sources,
              coverage='Actual last/first exported poses for every native style transition and aim height. Live game not observed.')
assert all(r['maximum_bone_rotation_degrees'] < .001 and r['maximum_bone_translation_m'] < 1e-6 for r in rows), rows
(HERE / 'transition_checks.json').write_text(json.dumps(report, indent=2)+'\n')
print('PASS: 12 native style/aim transitions share the same guard pose')
