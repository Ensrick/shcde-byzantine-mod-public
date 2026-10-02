"""Reopen the private proof and verify saved gear/geometry (no repairs)."""
import json,hashlib
from pathlib import Path
import bpy,numpy as np
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/barding_r2'
path=OUT/'_work/cataphract_barding_R2_PROOF.blend'
assert Path(bpy.data.filepath).resolve()==path.resolve()
ob=bpy.data.objects['Cataphract_Connected_Lamellar_Backing_R2']
head=bpy.data.objects['Cataphract_Horse_Forehead_Nasal_Armor_R2']
with np.load(OUT/'_work/barding_native_cloth_idle.npz') as data:
    wanted=data['X'][0]
actual=np.array([list(v.co) for v in ob.data.vertices]);drift=float(np.max(np.abs(actual-wanted)))
assert drift<1e-6,drift
assert len(ob.data.vertices)>1000 and len(head.data.vertices)>100
assert not ob.hide_render and not head.hide_render
assert not ob.modifiers['Heavy_barding_Cloth'].show_render
assert not ob.modifiers['Horse_pin_target_skin'].show_render
assert head.modifiers['Rigid_horse_head_socket'].object==ob.parent
adj=[set() for _ in ob.data.vertices]
for edge in ob.data.edges:
    a,b=edge.vertices;adj[a].add(b);adj[b].add(a)
visited=set();components=0
for first in range(len(adj)):
    if first in visited:continue
    components+=1;stack=[first];visited.add(first)
    while stack:
        for other in adj[stack.pop()]:
            if other not in visited:visited.add(other);stack.append(other)
assert components==1
checks=json.loads((OUT/'attachment_checks.json').read_text())
for name,expected in checks['protected_source_meshes'].items():
    mesh=bpy.data.objects[name].data
    sha=hashlib.sha256(np.array([list(v.co) for v in mesh.vertices],dtype=np.float64).tobytes()).hexdigest()
    assert sha==expected,name
report={'reopened_proof':str(path.relative_to(R)),'proof_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
        'backing_saved_position_max_drift_m':drift,'connected_components':components,
        'saved_backing_vertices':len(ob.data.vertices),'saved_head_vertices':len(head.data.vertices),
        'protected_source_meshes_checked':len(checks['protected_source_meshes']),
        'head_socket':'horse Head; rigid Armature weight','author_review':'pending'}
(OUT/'saved_proof_checks.json').write_text(json.dumps(report,indent=2))
print('## saved proof checks',report,flush=True)
