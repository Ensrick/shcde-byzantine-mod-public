"""Read-only serialization and original-hand checks on actual final native banks."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
rows={}
for style in ['scale','lamellar']:
    appearance=BANKS[style];assert sha(appearance['scene'])==appearance['sha256'];bpy.ops.wm.open_mainfile(filepath=appearance['scene']);a.ACTOR='Mameluke_R92_Cataphract_Assembly_Rig'
    original_hand_hash=a.g.geo(bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']);r=bpy.data.objects[a.ACTOR]
    finger_reference={n:np.array(r.pose.bones[n].matrix_basis) for n in old.FINGERS(r)};assert len(finger_reference)==40
    original_rest=a.g.rest(r);original_profile=json.loads(r['cataphract_arm_guard_setup'])
    final=read('design_r111/'+style+'_scene_receipt.json');assert sha(final['scene'])==final['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=final['scene'])
    assert a.g.geo(bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2'])==original_hand_hash
    assert a.g.rest(bpy.data.objects['Mameluke_R92_Cataphract_Assembly_Rig'])==original_rest
    assert json.loads(bpy.data.objects['Mameluke_R92_Cataphract_Assembly_Rig']['cataphract_arm_guard_setup'])==original_profile
    action_checks={}
    for ident,p in final['presets'].items():
        activate(p);r=bpy.data.objects[a.ACTOR];limits(r);assert a.g.rest(r)==original_rest
        e=max(a.err(r.pose.bones[n].matrix_basis,m) for n,m in finger_reference.items());assert e<2e-5
        action_checks[ident]={'original_finger_basis_error':e,'exact_source_guard_profile':a.g.digest(json.loads(r['cataphract_arm_guard_setup']))==p['source_guard_profile_sha256'],'actual_visible_cuff':not bpy.data.objects[metal(p)].hide_render}
        assert action_checks[ident]['exact_source_guard_profile'] and action_checks[ident]['actual_visible_cuff']
    cr=read('design_r111/'+style+'_articulated_cuff_receipt.json');original=bpy.data.objects[cr['original']];derived=bpy.data.objects[cr['derived']]
    assert a.g.geo(original)==cr['original_geometry_sha256']
    ids=cr['changed_vertex_ids'];error=a.err([derived.data.vertices[i].co[:] for i in ids],cr['final_positions']);assert error<2e-7
    selected={row['id'] for row in cr['weight_changes']};fixed=sorted(set(range(len(original.data.vertices)))-selected)
    assert a.err([original.data.vertices[i].co[:] for i in fixed],[derived.data.vertices[i].co[:] for i in fixed])==0
    maximum_weight=0
    for record in cr['weight_changes']:
        vertex=derived.data.vertices[record['id']]
        for name,expected in record['after_deform_weights']:
            group=derived.vertex_groups[name].index;value=next((q.weight for q in vertex.groups if q.group==group),0);maximum_weight=max(maximum_weight,abs(value-expected))
    assert maximum_weight<1e-6
    row={'scene':final['scene'],'sha256':final['scene_sha256'],'original_hand_geometry_sha256':original_hand_hash,'original_current_rig_rest_and_guard_preserved':True,'actions':action_checks,'cuff':{'derived_geometry_sha256':a.g.geo(derived),'saved_changed_coordinate_error_m':error,'saved_weight_error':maximum_weight,'unchanged_other_vertices':len(fixed),'reference_surface_error_m':cr['reference_pose_reconstruction_error_m'],'selected_radial_clearance_m':cr['selected_trial']['radial_clearance_m']}}
    if style=='scale':
        dr=read('design_r111/scale_forearm_skin_delta.json');original=bpy.data.objects[dr['original']];derived=bpy.data.objects[dr['derived']];assert a.g.geo(original)==dr['original_geometry_sha256']
        ids=[q['id'] for q in dr['weight_changes']];error=a.err([derived.data.vertices[i].co[:] for i in ids],dr['fitted_positions']);assert error<2e-7
        maximum=0
        for change in dr['weight_changes']:
            vertex=derived.data.vertices[change['id']]
            for name,key in [('lowerarm_r','new_lowerarm_weight'),(CTRL[2],'new_twist_weight')]:
                index=derived.vertex_groups[name].index;value=next((w.weight for w in vertex.groups if w.group==index),0);maximum=max(maximum,abs(value-change[key]))
        assert maximum<1e-6
        fixed=sorted(set(range(len(original.data.vertices)))-set(ids));assert a.err([original.data.vertices[i].co[:] for i in fixed],[derived.data.vertices[i].co[:] for i in fixed])==0
        row['scale_forearm']={'derived_geometry_sha256':a.g.geo(derived),'saved_changed_coordinate_error_m':error,'saved_weight_error':maximum,'changed_vertices':len(ids),'unchanged_other_vertices':len(fixed),'reference_complete_surface_error_m':dr['reference_complete_surface_error_m'],'source_motion_changed':False,'contact_scope_note':'Only lowerarm-weighted contact vertices require Twist transfer; already hand-bound vertices intentionally remain unchanged.'}
    assert sha(final['scene'])==final['scene_sha256'];rows[style]=row;print('## native asset serialization and original fist proof',style,flush=True)
write('native_asset_integrity.json',{'banks':rows,'scope':'Actual final saved native files reopened read-only; original hands/fingers/idle rig and exact action profiles, fitted cuff/body coordinates and weights checked. No source saves or game/desktop use. Not author motion acceptance.'})
