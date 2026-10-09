"""Controlled old-body experiment: omit only expanded glove hulls; never save art."""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent
p=H/'simulate_props.py'
t=p.read_text().split('world=s.rigidbody_world;world.substeps_per_frame=40')[0]
t=t.replace("B=json.loads((H/'body_receipt.json').read_text())", "B=json.loads((H/'body_receipt_before_kit_fit.json').read_text())")
exec(compile(t,str(p),'exec'))
removed=[]
for o in list(s.objects):
    if o.rigid_body and o.name.startswith('MAM_R70_Closed_') and '_Gloved_Hands_' in o.name:
        removed.append(o.name);bpy.data.objects.remove(o,do_unlink=True)
world=s.rigidbody_world;world.substeps_per_frame=40;world.solver_iterations=100;world.point_cache.frame_start=1;world.point_cache.frame_end=193
s.frame_end=193;world.enabled=True;frame(1);raw={'shield':[],'sabre':[]}
for f in range(1,194):
    frame(f)
    for key,ob in [('shield',proxy),('sabre',weapon)]:raw[key].append(np.array(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world))
np.savez_compressed(O/'grip_envelope_control.npz',**raw)
(H/'grip_envelope_diagnostic.json').write_text(json.dumps({'input_body_sha256':B['sha256'],'removed_simulation_only_envelopes':removed,'endpoint_positions':{k:np.array(v)[-1,:3,3].tolist() for k,v in raw.items()},'scope':'One-variable old-body diagnostic; not accepted equipment motion; art and fingers unchanged'},indent=2))
print('## glove-envelope control',json.dumps({k:np.array(v)[-1,:3,3].tolist() for k,v in raw.items()}),flush=True)
