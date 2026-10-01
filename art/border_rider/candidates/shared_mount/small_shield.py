"""Mounted-archer shield: same design, 39.2 cm instead of 56 cm diameter."""
from mathutils import Matrix
import chi_rho_shield as cs
_build = cs.build

def build(*args, **kwargs):
    obj = _build(*args, **kwargs)
    obj.data.transform(Matrix.Scale(.7, 4))
    obj['mounted_archer_shield_scale'] = .7
    return obj

cs.build = build
