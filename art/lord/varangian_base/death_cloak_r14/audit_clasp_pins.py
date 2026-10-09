"""Saved actual pin weights against the audited fixed collar/clasp socket map."""
import bpy,json,hashlib
from pathlib import Path
sockets=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14/front_socket_preflight_v2.json')
s=json.loads(sockets.read_text());assert s['pass_socket_margin'] and s['samples']==649
expected=set(range(1491,1491+33))|set(s['front_pins'])
ob=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];cl=next(m for m in ob.modifiers if m.type=='CLOTH');group=ob.vertex_groups[cl.settings.vertex_group_mass]
weights={v.index:g.weight for v in ob.data.vertices for g in v.groups if g.group==group.index and g.weight>0}
passed=set(weights)==expected and all(abs(w-1)<1e-7 for w in weights.values())
result=dict(setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),socket_preflight_sha256=hashlib.sha256(sockets.read_bytes()).hexdigest(),
 group=group.name,vertices=len(ob.data.vertices),positive_weights=len(weights),pins=sorted(weights),front_pins=s['front_pins'],weight_values=sorted(set(round(w,6) for w in weights.values())),pass_socket_map=passed,
 scope='Actual selected saved Cloth mass-group weights match33 rear collar and6 fixed audited front-clasp supports, with no extra positive pins. No naturalness or full garment contact certification.')
(Path(bpy.data.filepath).parent/'pin_weight_audit.json').write_text(json.dumps(result,indent=2));print('## Actual clasp pin map',len(weights),'pass',passed,flush=True);assert passed
