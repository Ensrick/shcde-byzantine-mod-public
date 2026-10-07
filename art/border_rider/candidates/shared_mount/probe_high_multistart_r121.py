"""Bounded alternative initial guesses, no rig or limit changes."""
import sys,json
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import high_stab_r121 as r
r.DIRECTION=Vector((0,-1,.30)).normalized();r.use_direction()
old,source,rig,body,arm=r.receipt();original=rig.animation_data.action;bpy.context.scene.frame_set(1);rig.animation_data.action=None;r.body_overlay(rig,body,1)
seed=r.controls_vector(rig,source['setup']);parent=r.build.matrices(rig,[arm.parent])[arm.parent];right,forward=body.frame();rng=np.random.default_rng(121);rows=[]
for i in range(20):
    guess=seed if i==0 else rng.uniform(arm.lo,arm.hi)
    x,metrics=arm.solve(Vector((-.42,-.3,1.60)),parent,guess,seed[3],right,forward)
    rows.append({'guess':i,'controls':x.tolist(),'metrics':metrics});print('## high multistart',i,json.dumps({k:v for k,v in metrics.items() if k not in ('grip','shaft')}),flush=True)
(r.OUT/'_work/high_multistart.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
