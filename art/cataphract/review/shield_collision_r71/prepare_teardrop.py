from intake import *
t=(H/'simulate_v5.py').read_text(encoding='utf-8')
t=t.replace("assert len(visible)==3\ngrip=next(o for o in visible if '_grip_' in o.name)\nv,_=gk.world_mesh(grip); pivot=Vector(v.mean(0))", "assert len(visible)==3\ngrip=next(o for o in visible if '_grip_' in o.name)\nv,_=gk.world_mesh(grip); pivot=Vector(v.mean(0))\nfrom mount_teardrop import mount\nvisible,shield_source=mount()")
t=t.replace('round_v5_free','teardrop_v5_free').replace('round_v5_point','teardrop_v5_point')
t=t.replace("b.mass=3.5", "b.mass=5.0").replace("'mass_kg':3.5", "'mass_kg':5.0,'shield_source':shield_source")
(H/'simulate_teardrop.py').write_text(t,encoding='utf-8')
