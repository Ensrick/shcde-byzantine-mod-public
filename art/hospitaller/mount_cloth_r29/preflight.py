"""Exercise cloth setup rejection, including deliberately missing body collision."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bpy

p=argparse.ArgumentParser()
p.add_argument('--baseline',type=Path,required=True)
p.add_argument('--setup',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
assert not a.out.exists()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def check():
    cloth=[(o,m) for o in bpy.context.scene.objects for m in o.modifiers
           if m.type=='CLOTH' and m.show_viewport]
    if len(cloth)!=1:
        return False,'Exactly one current native garment must be live'
    obj,mod=cloth[0]
    group=mod.collision_settings.collection
    if group is None:
        return False,'Missing isolated collision collection'
    for name in ('R29 collider | R21 | transfer body and dependent drape',
                 'R29 collider | R13 helmet | full stem and eye rims',
                 'R29 collider | R21 | sheathed longsword carrier',
                 'R29 collider | Kenchoo_Body_CC0_Gaits_PROOF',
                 'R29 collider | R21 transfer | R20 | enlarged mounted cataphract_kite_no_boss'):
        target=bpy.data.objects.get(name)
        if target is None or target not in list(group.objects):
            return False,'Missing required actual collider: '+name
        live=[m for m in target.modifiers if m.type=='COLLISION' and m.show_viewport]
        if len(live)!=1 or not len(target.data.vertices):
            return False,'Missing post-deformation collider: '+name
    weights=mod.settings.effector_weights
    if weights.collection is None:
        return False,'Missing isolated field collection'
    fields=[o for o in weights.collection.objects if o.field and o.field.type!='NONE']
    if len(fields)!=1 or fields[0].field.type!='WIND' or fields[0].field.noise!=0 or fields[0].field.strength<=0:
        return False,'Headwind must be single and noise-free'
    pin=obj.vertex_groups.get(mod.settings.vertex_group_mass)
    if pin is None or not any(g.group==pin.index and g.weight>0 for v in obj.data.vertices for g in v.groups):
        return False,'Missing nonempty garment attachment group'
    return True,'Current native cloth, required actual colliders, isolated noise-free wind'


results={}
bpy.ops.wm.open_mainfile(filepath=str(a.baseline))
results['frozen_baseline']=dict(zip(('pass','reason'),check()))
bpy.ops.wm.open_mainfile(filepath=str(a.setup))
results['current_setup']=dict(zip(('pass','reason'),check()))
cloth=next(m for o in bpy.context.scene.objects for m in o.modifiers if m.type=='CLOTH' and m.show_viewport)
group=cloth.collision_settings.collection
body=bpy.data.objects['R29 collider | R21 | transfer body and dependent drape']
group.objects.unlink(body)
results['injected_missing_body']=dict(zip(('pass','reason'),check()))
group.objects.link(body)
wind=next(o for o in cloth.settings.effector_weights.collection.objects if o.field.type=='WIND')
wind.field.noise=.1
results['injected_wind_noise']=dict(zip(('pass','reason'),check()))
wind.field.noise=0
results['restored_setup']=dict(zip(('pass','reason'),check()))
a.out.write_text(json.dumps(dict(baseline_sha256=sha(a.baseline),setup_sha256=sha(a.setup),results=results,
    limitations=['Setup-state regression only, not cloth motion/contact clearance or author approval',
                 'Frozen baseline is valid for playback, but not for starting a new native bake']),indent=2))
assert [results[k]['pass'] for k in results]==[False,True,False,False,True]
print(json.dumps(results),flush=True)
