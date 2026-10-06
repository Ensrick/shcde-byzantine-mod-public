"""Independent saved-display contact check; separate pinned neck from free cloth."""
import hashlib
import json
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

source,out = [Path(p) for p in sys.argv[sys.argv.index('--')+1:][:2]]
bpy.ops.wm.open_mainfile(filepath=str(source))
scene=bpy.context.scene
display=bpy.data.objects['R4 diagnostic | frozen front cloth']
native=bpy.data.objects.get('Crusader R4 | native pinned surface driver') or bpy.data.objects['Crusader R4 | sewn neck and split forepart']
horse=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']
pin=native.vertex_groups['R4 cloth attachment'].index
fixed={v.index for v in native.data.vertices if any(g.group==pin and g.weight>.99 for g in v.groups)}
n=len(native.data.vertices)
construction=json.loads((source.parent.parent/'templar-d/build_receipt.json').read_text())
seam=construction['body_ring_ids'][0]
rows=[]
captured=np.load(source.parent/'native_front_thin_samples.npy')
display_deltas=[]

def geometry(o):
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles()
    p=[ev.matrix_world@v.co for v in me.vertices];tri=[tuple(t.vertices) for t in me.loop_triangles]
    ev.to_mesh_clear()
    return p,tri

for f in range(129,161):
    scene.frame_set(f);bpy.context.view_layer.update()
    p,tr=geometry(display);q,ht=geometry(horse)
    display_deltas.append(float(np.max(np.linalg.norm(np.array(p[:n])-captured[f-129],axis=1))))
    ct=BVHTree.FromPolygons(p,tr,all_triangles=True);horse_tree=BVHTree.FromPolygons(q,ht,all_triangles=True)
    pairs=ct.overlap(horse_tree)
    centers=[sum((p[i] for i in tr[a]),Vector())/3 for a,b in pairs]
    pinned=sum(all(i%n in fixed for i in tr[a]) for a,b in pairs)
    attachment_error=None
    if native.data.shape_keys and 'native pinned surface' in native.name:
        targets=native.data.shape_keys.key_blocks[f'Sewn skin targets / phase {(f-1)%32:02}']
        assert len(p)==2*n
        attachment_error=max(((p[i]+p[i+n])/2-native.matrix_world@targets.data[i].co).length for i in seam)
    rows.append({'frame':f,'all_pairs':len(pairs),'fully_pinned_pairs':pinned,'free_or_transition_pairs':len(pairs)-pinned,
                 'shared_collar_target_max_error_m':attachment_error,
                 'contacts_below_1m':sum(p.z<1 for p in centers),
                 'min':None if not centers else np.array(centers).min(0).tolist(),
                 'max':None if not centers else np.array(centers).max(0).tolist()})
result={'candidate_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'rows':rows,
        'saved_display_vs_captured_first_shell_max_delta_m':max(display_deltas),
        'horse_dqs':next(m.use_deform_preserve_volume for m in horse.modifiers if m.type=='ARMATURE'),
        'cloth_dqs':next((m.use_deform_preserve_volume for m in native.modifiers if m.type=='ARMATURE'),None),
        'scope':'Frozen saved thick display, 32 complete gallop frames, surface crossings; no containment/loop approval.'}
out.write_text(json.dumps(result,indent=2))
print(json.dumps(result),flush=True)
