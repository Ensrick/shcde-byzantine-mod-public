"""Narrow negative fixtures for the new input's strict existing protections."""
from pathlib import Path
import json
import time
import numpy as np
import contact_gate_uniform as gate
import fixed_triangle_connectivity as fixed

OWN=Path(__file__).resolve().parent
INPUT=Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r37/input_uniform_v1')
INPUT_SHA='ec0f9e65202df47ae39ec071723ed5028d44d6b8747189948f1838469979913f'
started=time.monotonic()
assert gate.sha(INPUT/'input.npz')==INPUT_SHA
with np.load(INPUT/'input.npz',allow_pickle=False) as a:
    p,t,f,pins=[a[k].copy() for k in ['positions','triangles','faces','pins']]
reference=gate.reference_binding()
binding=gate.audit_binding(p,pins,reference['bound'],reference['transforms'],reference['targets'],np.arange(121))
connectivity=fixed.require_fixed_connectivity(t,f,'actual complete uniform input')
remote={'Synthetic remote body':(np.array([[10.,10.,-1.],[11.,10.,1.],[10.,11.,1.]]),np.array([[0,1,2]],dtype=np.int32))}
assert gate.check_frame(p,t,remote,pins=pins,source_positions=reference['positions'],source_pins=reference['pins'],binding_declaration=binding)['status']=='PASS'
assert np.array_equal(fixed.canonical_oriented_triangles(t),fixed.canonical_oriented_triangles(t[::-1,[1,2,0]]))
probes=[]
def refusal(name,call):
    try:
        call()
    except gate.GateFailure as error:
        probes.append({'name':name,'status':'PASS EXPECTED REFUSAL','reason':str(error)})
    else:
        raise AssertionError('Guard accepted '+name)

alternate=t.copy();q=f[0];alternate[:2]=[[q[0],q[1],q[3]],[q[1],q[2],q[3]]]
refusal('one_cell_diagonal_flip',lambda:fixed.require_fixed_connectivity(alternate,f))
reverse=t.copy();reverse[0]=reverse[0,[0,2,1]]
refusal('one_triangle_reverse_winding',lambda:fixed.require_fixed_connectivity(reverse,f))
refusal('missing_fixed_triangle',lambda:fixed.require_fixed_connectivity(t[:-1],f))
duplicate=t.copy();duplicate[-1]=duplicate[0]
refusal('duplicated_fixed_triangle',lambda:fixed.require_fixed_connectivity(duplicate,f))
moved=p.copy();moved[pins[1],2]+=.001
refusal('one_original_anchor_moved',lambda:gate.audit_binding(moved,pins,reference['bound'],reference['transforms'],reference['targets'],np.arange(121)))
wrong=pins.copy();wrong[1]=2
refusal('wrong_pin_index',lambda:gate.audit_binding(p,wrong,reference['bound'],reference['transforms'],reference['targets'],np.arange(121)))
targets=reference['targets'].copy();targets[60,0,2]+=.001
refusal('altered_original_target',lambda:gate.audit_binding(p,pins,reference['bound'],reference['transforms'],targets,np.arange(121)))
refusal('incomplete_original_target_sequence',lambda:gate.audit_binding(p,pins,reference['bound'],reference['transforms'][:-1],reference['targets'][:-1],np.arange(120)))
refusal('old_grid_vertex_count',lambda:gate.check_frame(p[:1554],t,remote,pins=pins))
refusal('missing_full_grid_triangle',lambda:gate.check_frame(p,t[:-1],remote,pins=pins))
refusal('missing_actual_surface_inventory',lambda:gate.check_frame(p,t,remote,pins=pins,expected_surface_names=gate.EXPECTED_SURFACE_NAMES))
refusal('empty_exact_selection',lambda:gate.bounded_crossings(np.empty((0,3,3)),np.ones((1,3,3))))
stale=dict(binding);stale['grid']=[60,73]
refusal('stale_grid_binding_declaration',lambda:gate.check_frame(p,t,remote,pins=pins,binding_declaration=stale))
c,r=np.meshgrid(np.arange(gate.COLS),np.arange(gate.ROWS))
flat=np.column_stack([c.ravel()*.01,r.ravel()*.01,np.zeros(r.size)])
boundary={'Synthetic upper boundary':(np.array([[.101,.1801,-.1],[.101,.1899,-.1],[.101,.185,.1]]),np.array([[0,1,2]],dtype=np.int32))}
contact=gate.check_frame(flat,t,boundary,pins=pins)
assert contact['status']=='REJECT' and contact['total_upper_strip_pairs']>0
assert 19 in contact['objects']['Synthetic upper boundary']['grid_rows']
report={'status':'PASS 13 NARROW NEGATIVE PROBES AND EXPLICIT UPPER BOUNDARY CONTACT',
        'source_sha256':gate.SOURCE_SHA,'input_sha256':INPUT_SHA,'grid':[88,37],
        'pins':pins.tolist(),'original_binding':binding,'fixed_connectivity':connectivity,
        'negative_probes':probes,'upper_boundary_fixture':{'status':contact['status'],
            'upper_pairs':contact['total_upper_strip_pairs'],'grid_rows':contact['objects']['Synthetic upper boundary']['grid_rows']},
        'gate_sha256':gate.sha(gate.__file__),'fixed_sha256':gate.sha(fixed.__file__),'recipe_sha256':gate.sha(__file__),
        'elapsed_seconds':time.monotonic()-started,'native_simulations':0,'native_saves':0,
        'limits':'Synthetic guard rejection and exact actual input binding/connectivity only. Complete static actual shell and source readback are separate exact_gate.json; animated native/saved validity and weight remain pending.'}
assert len(probes)==13
target=OWN/'INPUT_GUARD_PROBES.json';assert not target.exists()
target.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8')
(INPUT/'INPUT_GUARD_PROBES.json').write_bytes(target.read_bytes())
print(json.dumps({'status':report['status'],'negative_probes':len(probes),'upper_boundary_contact_pairs':contact['total_upper_strip_pairs']},indent=2))
