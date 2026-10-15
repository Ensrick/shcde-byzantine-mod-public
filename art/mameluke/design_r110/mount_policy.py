"""Source comparison applies to physical gear in the selected loadout."""
SWORD='Mameluke_Sabre_Roll_Corrected_R10';LANCE='Mameluke_Arabic_Lance_R42'
def source_mounts(loadout):
    assert loadout in ['saber','lance']
    return [SWORD] if loadout=='saber' else [SWORD,LANCE]
def accepted(loadout,errors,tolerance=2e-5):
    import math
    return all(n in errors and math.isfinite(errors[n]) and errors[n]<tolerance for n in source_mounts(loadout))
