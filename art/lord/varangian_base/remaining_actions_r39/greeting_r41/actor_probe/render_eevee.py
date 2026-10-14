"""Same R40 PBR lights/three cameras, isolated saved actor poses, no source edits."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
from adapter import OLD, UNIT, c, load, proof

m = load('_r41_probe_original_renderer',OLD/'render_eevee.py')


def initialize(spec):
    actor = proof(spec)
    r26 = m.loaded('_r41_probe_r26',UNIT.parent/'arm_reset_r26/guard.py')
    r28 = m.loaded('_r41_probe_r28',UNIT.parent/'carry_skirt_r28/clavicle_guard.py')
    exact = m.loaded('_r41_probe_material',UNIT/'signature_memory/rest_render_compare_v2/compare_render.py')
    collector = exact.material_collector(UNIT.parent/'skirt_restore_r29/model_signature.py')
    for name,assignment in actor['active_actions'].items():
        ob = bpy.data.objects[name]; action = ob.animation_data.action if ob.animation_data else None
        slot = getattr(ob.animation_data,'action_slot',None) if ob.animation_data else None
        c.require((action.name if action else None) == (assignment['name'] if assignment else None)
                  and (slot.identifier if slot else None) == (assignment['slot'] if assignment else None),
                  'Actual native actor action/slot changed:'+name)
    rig = bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig']
    c.require(len([ob for ob in bpy.data.objects if ob.type == 'MESH' and not ob.hide_render]) == 41,
              'Current41 visible mesh object IDs required; no cloak')
    m.RENDER_GUARDS.update(r26=r26.source_guard,r28=r28.check_clavicles,rig=rig,
        raw=bpy.data.objects['Lord_R26_Original_Quaternius_Arms'],reset=c.read(spec['reset_authority']),
        profile=json.loads(rig['R28_CLAVICLE_PROFILE']),collector=collector,materials=collector(),
        source_context=m.source_context(),anchors={},
        anchor_scope='Isolated source-hashed saved actor diagnostics; fresh capture fingerprints, original native limits/materials; no geometry-contact clearance claim')
    m.guard_render_state()


m.initialize_render_guards = initialize
if __name__ == '__main__': m.main()
