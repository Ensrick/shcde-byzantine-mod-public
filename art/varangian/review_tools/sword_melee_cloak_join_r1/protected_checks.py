"""Verify exact protected source scene bytes after candidate preparation."""
from common import *
targets={
 'art/varangian/review/sword_remaining_overnight_r1/melee/Varangian_Sword_Melee_Overnight_R1.blend':SOURCE_SHA,
 'art/varangian/review/sword_disease_r5/Varangian_Sword_Disease_R5.blend':'611922f1e821886692a96fcc20a4dc283f08288e875ea06d8ea19331eebaf69a',
 'art/varangian/review/sword_climb_cloak_fit_r1/r25/Varangian_Sword_Climb_Fitted_Cloak_R25.blend':'8052b68d13b91d7fc0a7ea13d27dfcc733c557531d4cbf01d036d8f6681ca8a8'
}
for path,digest in targets.items():assert sha(ROOT/path)==digest,path
record('protected_checks.json',{'candidate_revision':REV,'protected_source_hashes':targets,'passed':True,'scope':'Original failed melee scene, approved R5 body checkpoint and approved R25 climb byte hashes; no approval inferred for new candidate'})
print('PROTECTED_CHECKPOINT_BYTES_UNCHANGED')
