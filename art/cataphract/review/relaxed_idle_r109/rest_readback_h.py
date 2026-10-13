"""Real disabled-rest baseline: None leaves the prior Blender4.4 key selected.

rna_key.cc index_set returns current for an absent pointer. Basis index0
disables Cloth's physical-rest-key path; read it back before comparing output.
"""
from pathlib import Path
import bpy,sys,json,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import *
rec=read(H/'head_turn_setup_receipt_C.json');prior=read(H/'rest_mesh_G_regression.json')
p=W/'head_turn_Native_Setup_G.blend';assert sha(p)==prior['candidate_setup_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;ob=bpy.data.objects['R109_Current_Idle_Cloth'];m=next(m for m in ob.modifiers if m.type=='CLOTH')
m.settings.rest_shape_key=None
none_readback=m.settings.rest_shape_key.name
assert none_readback=='Tailored_flat_rest_pattern','Reproduce the misleading baseline first'
m.settings.rest_shape_key=ob.data.shape_keys.key_blocks['Tailored_flat_rest_pattern']
s.frame_set(0);bpy.context.view_layer.update();dest=W/'head_turn_Native_Setup_H.blend';assert not dest.exists()
retain();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
selections=[]
def sample(use_pattern):
    bpy.ops.wm.open_mainfile(filepath=str(dest));s=bpy.context.scene;ob=bpy.data.objects['R109_Current_Idle_Cloth'];m=next(m for m in ob.modifiers if m.type=='CLOTH')
    name='Tailored_flat_rest_pattern' if use_pattern else 'Basis';m.settings.rest_shape_key=ob.data.shape_keys.key_blocks[name]
    assert m.settings.rest_shape_key.name==name
    idx=list(ob.data.shape_keys.key_blocks).index(m.settings.rest_shape_key)
    assert idx==(1 if use_pattern else 0)
    selections.append({'physical_pattern_on':use_pattern,'actual_key':name,'actual_index':idx})
    ob.data.update();ob.data.shape_keys.update_tag();out=[]
    for f in range(1,6):s.frame_set(f);bpy.context.view_layer.update();out.append(gk.world_mesh(ob)[0])
    return np.array(out)
a=sample(True);b=sample(False);roots=np.load(W/'head_turn_input_A.npz')['cape']
delta=float(np.max(np.abs(a-b)));pin=float(np.max(np.abs(a[:,:15]-roots[:5,:15])))
report={'candidate_setup_sha256':sha(dest),'physical_pattern_sha256':rec['physical_pattern_sha256'],
    'baseline_None_assignment_actual_readback':none_readback,'selections':selections,
    'native_frames_each':5,'actual_pattern_on_off_difference_m':delta,'actual_pinned15_error_m':pin,
    'original_weights_sha256':prior['original_weights_sha256'],
    'topology_uv_readback':prior['constructive_stage'],
    'result':'CHANGED with preserved pins' if delta>1e-5 and pin<3e-6 else 'FAILED; long bake blocked',
    'source_references':['https://raw.githubusercontent.com/blender/blender/v4.4.0/source/blender/makesrna/intern/rna_key.cc','https://raw.githubusercontent.com/blender/blender/v4.4.0/source/blender/blenkernel/intern/cloth.cc'],
    'scope':'Actual cold native physics baseline with selected-index readback. Whole settling, contact and visual review remain separate.'}
(H/'rest_readback_H_regression.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
np.savez_compressed(W/'rest_readback_H_first5.npz',pattern=a,no_pattern=b)
assert delta>1e-5 and pin<3e-6,report
new=dict(rec);new.update(setup=dest.relative_to(R).as_posix(),setup_sha256=sha(dest),cache_version='H',
    cloth_solver='Blender4.4 native Cloth: actual physical-pattern/Basis-index0 comparison passes; exact original cage UV/topology/weights and pinned collar retained. Identity constructive evaluation before Cloth. No output fitting.')
(H/'head_turn_setup_receipt_H.json').write_text(json.dumps(new,indent=2)+'\n',encoding='utf8')
(H/'head_turn_setup_receipt.json').write_text(json.dumps(new,indent=2)+'\n',encoding='utf8')
print('## R109 correct native rest baseline passes',delta,pin,flush=True)
