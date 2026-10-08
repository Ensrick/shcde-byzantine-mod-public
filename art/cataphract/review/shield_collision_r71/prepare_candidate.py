"""Produce the bounded candidate recipe from retained V6 diagnostic."""
from intake import *
t=(H/'simulate_v6.py').read_text(encoding='utf-8')
t=t.replace("bpy.ops.wm.open_mainfile(filepath=str(S))", "assert sha(S)=='4b152ff9a2b898924c62b4d8a8af2c7147feafd51c371774734280f3b374ea86'\nbpy.ops.wm.open_mainfile(filepath=str(S))")
old="v,_=gk.world_mesh(grip); pivot=Vector(v.mean(0))"
new=old+"\nshape='teardrop' if '--teardrop' in sys.argv else 'round'\nshield_source=None\nif shape=='teardrop':\n from mount_teardrop import mount\n visible,shield_source=mount()\nfrom shield_geometry import physical_mesh"
assert old in t;t=t.replace(old,new)
t=t.replace("v,t=gk.world_mesh(o); faces.extend((t+len(points)).tolist()); points.extend(v.tolist())", "v,t,excluded=physical_mesh(o); print('## excluded hollow straps/pads',o.name,excluded,flush=True); faces.extend((t+len(points)).tolist()); points.extend(v.tolist())")
t=t.replace('b.mass=3.5; b.linear_damping=.25; b.angular_damping=.35',"b.mass=5.0 if shape=='teardrop' else 3.5; b.linear_damping=.45; b.angular_damping=.5")
old="local_points=[list(inv@Vector(vertices[i])) for i in indices]"
new="""local_points=np.array([list(inv@Vector(vertices[i])) for i in indices])
  middle=local_points.mean(0);vectors=local_points-middle;lengths=np.linalg.norm(vectors,axis=1)
  local_points=(local_points+vectors/np.maximum(lengths[:,None],1e-8)*.015).tolist() # bounded 15mm collision-only garment envelope"""
assert old in t;t=t.replace(old,new)
t=t.replace("stem='round_v6_free' if '--free' in sys.argv else 'round_v6_point'", "assert '--free' in sys.argv,'Candidate release route only; retained tether test is rejected'\nstem=shape+'_candidate'")
t=t.replace("'mass_kg':3.5", "'mass_kg':5.0 if shape=='teardrop' else 3.5,'shield_source':shield_source,'release_attachment':'comes loose; author choice/whole action review pending','envelope_m':.015")
t=t.replace("'status':'PROTOTYPE, contact review required'", "'status':'PROPOSED native physics; complete saved contact and visual checks still required'")
(H/'simulate_candidate.py').write_text(t,encoding='utf-8')
