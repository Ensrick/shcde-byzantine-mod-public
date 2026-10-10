"""Actual evaluated43 fixed targets at all444 integers and324 review halves."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent;root=folder.parent
fixture_path=root/'shoulder_v1/audited_target_fixture.npz';fixture=np.load(fixture_path)
assert hashlib.sha256(fixture_path.read_bytes()).hexdigest()=='2da92dbbd3c4f336ab82b603c83b243186fe1235c92c6a7336366752c8fcdd5b'
cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];cl=next(m for m in cloth.modifiers if m.type=='CLOTH');group=cloth.vertex_groups[cl.settings.vertex_group_mass]
weights={v.index:g.weight for v in cloth.data.vertices for g in v.groups if g.group==group.index and g.weight>0}
pins=sorted(weights);assert len(pins)==43 and all(w==1 for w in weights.values())
selection=[fixture['pins'].tolist().index(i) for i in pins];targets=fixture['positions'][:,selection]
for ob in bpy.context.scene.objects:
    for modifier in ob.modifiers:
        if modifier.type=='CLOTH':modifier.show_viewport=False
rows=[]
for frame in sorted(list(range(1,445))+[120.5+i for i in range(324)]):
    bpy.context.scene.frame_set(int(frame),subframe=frame-int(frame));bpy.context.view_layer.update();q,t=gk.world_mesh(cloth)
    index=int(frame)-1;alpha=frame-int(frame)
    wanted=targets[index] if alpha==0 else targets[index]*(1-alpha)+targets[index+1]*alpha
    error=np.linalg.norm(q[pins]-wanted,axis=1)
    rows.append(dict(frame=frame,maximum_evaluated_target_error_m=float(error.max()),worst_vertex=int(pins[int(error.argmax())])))
record=dict(samples=768,pins=43,rows=rows,maximum_error_m=max(r['maximum_evaluated_target_error_m'] for r in rows),
    pass_evaluated_targets=all(r['maximum_evaluated_target_error_m']<1e-6 for r in rows),setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
    scope='Actual cloth-disabled evaluated world positions of43 rigid attachments versus original motion fixture at444 integer and324 review half-frame times. Proves active controller evaluation, not physical following or garment quality.')
(folder/'evaluated_fixed43_targets.json').write_text(json.dumps(record,indent=2));assert record['pass_evaluated_targets']
print('## Actual evaluated43 targets768 poses PASS; maximum',record['maximum_error_m'],flush=True)
