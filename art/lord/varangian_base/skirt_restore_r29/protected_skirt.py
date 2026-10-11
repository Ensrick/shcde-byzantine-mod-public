"""Fail-closed skirt preservation: original shape and lower-panel articulation."""
import json,hashlib
from pathlib import Path
class SkirtViolation(ValueError):pass
def require(ok,message):
 if not ok:raise SkirtViolation(message)
def snapshot(o):
 return dict(co=[list(v.co) for v in o.data.vertices],faces=[list(p.vertices) for p in o.data.polygons],uv=[[list(x.uv) for x in u.data] for u in o.data.uv_layers],weights=[{o.vertex_groups[g.group].name:g.weight for g in v.groups} for v in o.data.vertices],groups=[g.name for g in o.vertex_groups],materials=[m.name for m in o.data.materials])
def check_skirt(o,original,allowed_weight_ids=()):
 now=snapshot(o);allowed=set(allowed_weight_ids)
 for field in ['co','faces','uv','groups','materials']:require(now[field]==original[field],'Original skirt '+field+' changed')
 changed=[i for i,(a,b) in enumerate(zip(now['weights'],original['weights'])) if a!=b]
 require(set(changed)<=allowed,'Skirt skin changed outside declared attachment region')
 for i in allowed:
  require(original['co'][i][2]>.80,'Allowed attachment includes protected leg-driven panel')
  require(abs(sum(now['weights'][i].values())-1)<2e-6,'Non-normalized attachment skin')
 return dict(status='PASS original skirt shape and protected lower-panel skin',vertices=len(now['co']),changed_weights=len(changed),allowed_attachment_vertices=len(allowed),protected_lower_vertices=sum(p[2]<=.80 for p in original['co']))
def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()
