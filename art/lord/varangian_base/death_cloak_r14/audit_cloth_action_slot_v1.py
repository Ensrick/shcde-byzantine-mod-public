"""Read-only action-slot state for generated-cloth controller debugging."""
import bpy,sys,json
from pathlib import Path
folder=Path(sys.argv[-1]);assert not folder.exists();folder.mkdir(parents=True)
cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];keys=cloth.data.shape_keys;ad=keys.animation_data
slot=ad.action_slot
record=dict(key_id=keys.name,action=ad.action.name,slot=slot.identifier if slot else None,slot_handle=ad.action_slot_handle,
    available_slots=[dict(identifier=s.identifier,handle=s.handle,target_id_type=s.target_id_type) for s in ad.action.slots])
(folder/'action_slot.json').write_text(json.dumps(record,indent=2));print('## Actual cloth action slot',json.dumps(record),flush=True)
