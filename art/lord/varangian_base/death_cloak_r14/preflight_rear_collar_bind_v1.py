"""Measured six-point rear mantle bindings; no body/pose or file changes."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
out=Path(sys.argv[-1]);assert not out.exists();out.mkdir(parents=True)
for ob in bpy.context.scene.objects:
    for m in ob.modifiers:
        if m.type=='CLOTH':m.show_viewport=False
scene=bpy.context.scene;scene.frame_set(120);bpy.context.view_layer.update()
cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
indices=[1310,1359,1360,1361,1408,1409];rest=cloth.data.shape_keys.key_blocks['Fixed connected fabric rest']
start=np.array([tuple(cloth.matrix_world@rest.data[i].co) for i in indices])
names=['neck_01','spine_03'];local={n:np.array([tuple((rig.matrix_world@rig.pose.bones[n].matrix).inverted()@Vector(p)) for p in start]) for n in names}
protected=[o for o in scene.objects if o.type=='MESH' and (not o.hide_render or o.name=='R14 thin helmet guard') and o.name not in ['Lord_R11_Continuous_Cloak','Lord_R14_Unified_Native_Cloth']]
scores={n:dict(minimum=[1e9]*6,floor=[1e9]*6,unsafe=[]) for n in names};targets={n:[] for n in names}
for step in range(649):
    f=120+step/2;scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()
    trees=[(o.name,gk.world_bvh(o)) for o in protected if len(o.data.vertices)]
    for n in names:
        matrix=np.array(rig.matrix_world@rig.pose.bones[n].matrix)
        q=(matrix@np.column_stack([local[n],np.ones(6)]).T).T[:,:3];targets[n].append(q)
        for j,p in enumerate(q):
            nearest=min((float(tree.find_nearest(Vector(p))[3]),name) for name,tree in trees)
            scores[n]['minimum'][j]=min(scores[n]['minimum'][j],nearest[0]);scores[n]['floor'][j]=min(scores[n]['floor'][j],float(p[2]))
            if nearest[0]<.0055 or p[2]<.0055:scores[n]['unsafe'].append(dict(frame=f,index=indices[j],nearest=nearest[1],gap=nearest[0],z=float(p[2])))
    if step%100==0:print('## Rear collar binding input',step,'unsafe',{n:len(scores[n]['unsafe']) for n in names},flush=True)
# One shared anatomical binding is preferred; do not invent per-frame corrected targets.
safe=[n for n in names if not scores[n]['unsafe']]
choice=max(safe,key=lambda n:min(scores[n]['minimum'])) if safe else None
np.savez_compressed(out/'binding_targets.npz',indices=np.array(indices),start=start,
 neck_targets=np.array(targets['neck_01']),chest_targets=np.array(targets['spine_03']),
 neck_local=local['neck_01'],chest_local=local['spine_03'])
record=dict(source_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),indices=indices,samples=649,scores=scores,
 chosen_bone=choice,pass_input=choice is not None,targets_sha256=hashlib.sha256((out/'binding_targets.npz').read_bytes()).hexdigest(),
 scope='Six loose rear-collar vertices identified in actual first failed raw contacts. Candidate rigid-bone targets only, not solved fabric. All original120 targets/body/action unchanged; no projection or simulation; unsafe targets prohibit launch.')
(out/'preflight.json').write_text(json.dumps(record,indent=2));print('## Rear collar input result',choice,flush=True)
assert choice is not None,'Neither anatomical trajectory has safe full-action targets.'
