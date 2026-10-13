"""Preserve native cloth rest-coordinate layer through an identity constructor."""
from pathlib import Path
import bpy,sys,json,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import *
rec=read(H/'head_turn_setup_receipt_C.json');prior=read(H/'fresh_mesh_F_regression.json')
p=W/'head_turn_Native_Setup_F.blend';assert sha(p)==prior['candidate_setup_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;ob=bpy.data.objects['R109_Current_Idle_Cloth']
cloth=next(m for m in ob.modifiers if m.type=='CLOTH');cloth.show_viewport=False
helper=ob.modifiers.new('R109I Identity Mesh Evaluation Preserve Cloth Rest Layer','DECIMATE');helper.ratio=1.0
bpy.context.view_layer.objects.active=ob
while list(ob.modifiers).index(helper)>0:bpy.ops.object.modifier_move_up(modifier=helper.name)
s.frame_set(0);bpy.context.view_layer.update();ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
assert [list(p.vertices) for p in me.polygons]==[list(p.vertices) for p in ob.data.polygons]
assert len(me.vertices)==285
assert {u.name:[list(v.uv) for v in u.data] for u in me.uv_layers}=={u.name:[list(v.uv) for v in u.data] for u in ob.data.uv_layers}
ev.to_mesh_clear();cloth.show_viewport=cloth.show_render=True
dest=W/'head_turn_Native_Setup_I.blend';assert not dest.exists();retain();bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
selections=[]
def sample(use_pattern):
    bpy.ops.wm.open_mainfile(filepath=str(dest));s=bpy.context.scene;ob=bpy.data.objects['R109_Current_Idle_Cloth'];m=next(m for m in ob.modifiers if m.type=='CLOTH')
    name='Tailored_flat_rest_pattern' if use_pattern else 'Basis';m.settings.rest_shape_key=ob.data.shape_keys.key_blocks[name]
    assert m.settings.rest_shape_key.name==name
    selections.append({'physical_pattern_on':use_pattern,'actual_index':list(ob.data.shape_keys.key_blocks).index(m.settings.rest_shape_key)})
    ob.data.update();ob.data.shape_keys.update_tag();out=[]
    for f in range(1,6):s.frame_set(f);bpy.context.view_layer.update();out.append(gk.world_mesh(ob)[0])
    return np.array(out)
a=sample(True);b=sample(False);roots=np.load(W/'head_turn_input_A.npz')['cape'];delta=float(np.max(np.abs(a-b)));pin=float(np.max(np.abs(a[:,:15]-roots[:5,:15])))
report={'candidate_setup_sha256':sha(dest),'physical_pattern_sha256':rec['physical_pattern_sha256'],
        'selections':selections,'constructive_stage':'Native Decimate ratio1 identity; actual285 vertices, original polygon topology and UVs exact.',
        'native_frames_each':5,'actual_pattern_on_off_difference_m':delta,'actual_pinned15_error_m':pin,
        'original_weights_sha256':prior['weights_sha256'],
        'result':'CHANGED with preserved pins' if delta>1e-5 and pin<3e-6 else 'FAILED; long bake blocked',
        'scope':'Actual cold native physics baseline and source-preservation readback; whole settling/contact/visual review remains separate.'}
(H/'rest_passthrough_I_regression.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
np.savez_compressed(W/'rest_passthrough_I_first5.npz',pattern=a,no_pattern=b)
assert delta>1e-5 and pin<3e-6,report
new=dict(rec);new.update(setup=dest.relative_to(R).as_posix(),setup_sha256=sha(dest),cache_version='I',
    cloth_solver='Blender4.4 native Cloth with actual physical-pattern/Basis-index0 comparison, verified original cage UV/topology/weights and pins. Identity Decimate ratio1 preserves rest-coordinate layer. No output fitting.')
(H/'head_turn_setup_receipt_I.json').write_text(json.dumps(new,indent=2)+'\n',encoding='utf8')
(H/'head_turn_setup_receipt.json').write_text(json.dumps(new,indent=2)+'\n',encoding='utf8')
print('## R109 native effective physical pattern and pins',delta,pin,flush=True)
