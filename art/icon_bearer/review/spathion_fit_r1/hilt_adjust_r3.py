"""Unit-local hilt edit; leaves the accepted shared source asset untouched."""
import bpy
from mathutils import Matrix

LENGTH=.80
WIDTH=.80
DEPTH=.88
GUARD_Z=.075

def adjust():
    transform=Matrix.Diagonal((WIDTH,DEPTH,LENGTH,1))
    transform.translation.z=GUARD_Z*(1-LENGTH)
    changed=[]
    for prefix in ('Drawn','Sheathed'):
        obj=bpy.data.objects[prefix+'_Continuous_rounded_grip_and_pommel']
        # This is its own mesh, not the guard or blade. No wrist or socket moves.
        obj.data.transform(obj.matrix_basis.inverted()@transform@obj.matrix_basis)
        obj.data.update();changed.append(obj.name)
        for i in (1,2):
            for face in (-1,1):
                rivet=bpy.data.objects[f'{prefix}_Pommel_rivet_{i}_{face}']
                rivet.matrix_basis=transform@rivet.matrix_basis
                changed.append(rivet.name)
    bpy.context.view_layer.update()
    return dict(length_factor=LENGTH,width_factor=WIDTH,depth_factor=DEPTH,
                fixed_guard_z_m=GUARD_Z,changed_objects=changed,
                guard_to_pommel_before_m=.075-(-.159),
                guard_to_pommel_after_m=LENGTH*(.075-(-.159)),
                maximum_grip_width_before_m=.050,maximum_grip_width_after_m=.050*WIDTH,
                shared_asset_changed=False)
