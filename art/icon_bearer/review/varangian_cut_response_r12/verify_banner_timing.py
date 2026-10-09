"""Independent R12 fabric, print and pendants aligned by original body phase."""
import bpy,hashlib,json,math,sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT/'art/icon_bearer/review/varangian_cut_settle_r7'))
from clock import map_frame,source_phases
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
candidate=Path(bpy.data.filepath);rep=json.loads((candidate.parent/'receipt.json').read_text())
body=json.loads((candidate.parent/'body_receipt.json').read_text())
assert sha(candidate)==rep['candidate_sha256']
source=candidate.parent.parent/'icon_bearer_varangian_cut_response_r12/icon_bearer_varangian_cut_response_r12_LOCAL.blend'
assert sha(source)=='957a977d61ebd75abcb5bf8c1d17781291b5be67f8ede3de714a1a7b5a667521'
source_rep=json.loads((source.parent/'receipt.json').read_text())
source_body=json.loads((source.parent/'body_receipt.json').read_text())
phases=source_phases(body['retiming'])
props=[f'IB_Cut_Response_R12_Pendant_{i}' for i in range(1,6)]
printing='IB_Cut_Response_R12_Conforming_Eagle_Print'
def sample(receipt,clock):
    result={};sc=bpy.context.scene
    cloths=[r['object'] for r in receipt['native_cloths'][1:]]
    mapping=receipt.get('banner_phase_mapping',{}).get('source_to_actual_names',{})
    target_props=[mapping.get(n,n) for n in props]
    target_print=mapping.get(printing,printing)
    for o in bpy.data.objects:
        for m in o.modifiers:
            if m.type=='CLOTH':m.show_viewport=m.show_render=o.name in cloths
    for name in cloths+[target_print]+target_props:
        bpy.data.objects[name].hide_viewport=False;bpy.data.objects[name].hide_set(False)
    for phase in phases:
        f=map_frame(phase,clock);sc.frame_set(math.floor(f),subframe=f%1);bpy.context.view_layer.update()
        rows={label:np.array(bpy.data.objects[n].matrix_world) for label,n in zip(props,target_props)}
        for label,name in zip(('main','left','right','print'),cloths+[target_print]):
            ev=bpy.data.objects[name].evaluated_get(bpy.context.evaluated_depsgraph_get())
            me=ev.to_mesh();rows[label]=np.array([tuple(ev.matrix_world @ v.co) for v in me.vertices]);ev.to_mesh_clear()
            rows[label+'_material_slots']=[m.name if m else None for m in bpy.data.objects[name].data.materials]
        result[phase]=rows
    return result
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);before=sample(source_rep,source_body['retiming'])
bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False);after=sample(rep,body['retiming'])
errors={n:max(float(np.abs(before[f][n]-after[f][n]).max()) for f in phases) for n in before[phases[0]] if not n.endswith('_material_slots')}
assert all(before[f][n]==after[f][n] for f in phases for n in before[f] if n.endswith('_material_slots')),'Banner material slot identity changed'
assert max(errors.values())<1e-5,errors
out={'candidate_sha256':sha(candidate),'source_sha256':sha(source),'source_phase_samples':len(phases),'native_fps':body['frames']['fps'],'max_coordinate_or_matrix_errors':errors,'banner_material_slots_identical':True,'passed':True,'limits':'38 saved rendered-geometry/prop-matrix samples at equivalent original body phases, preserving the independent banner output. Native clocks may differ. Verbatim native coordinates checked by native_inputs_audit. Not a claim of continuous interpolation equality or visual acceptance.'}
(HERE/'banner_timing_audit.json').write_text(json.dumps(out,indent=2)+'\n')
print('## banner phase timing',json.dumps(out),flush=True)
