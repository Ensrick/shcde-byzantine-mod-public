"""Preserve the actual Blender4.4 action-slot binding, not only action metadata."""
from triangulate_cloth_input_v2 import triangulate_initial_cloth as reconstruct_mesh

def triangulate_initial_cloth(cloth,cl):
    action=cloth.data.shape_keys.animation_data.action
    slot=cloth.data.shape_keys.animation_data.action_slot
    assert slot is not None and slot.target_id_type=='KEY'
    mesh,receipt=reconstruct_mesh(cloth,cl)
    assert mesh.shape_keys.animation_data.action==action
    mesh.shape_keys.animation_data.action_slot=slot
    assert mesh.shape_keys.animation_data.action_slot==slot
    receipt.update(controller_action_slot_exact=True,action_slot_identifier=slot.identifier)
    return mesh,receipt
