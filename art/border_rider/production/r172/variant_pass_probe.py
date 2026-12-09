"""Compare the original shield/coat pass layout to the faster native renderer."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter

from render_pass_probe import BASE, HERE, Passes
from variant_materials import apply


def setup(axis, key, action):
    path=BASE/'render.py'
    text=path.read_text(encoding='utf8')
    end=text.index("benchmark='benchmark' in args")
    text=text[:end]
    opening='bpy.ops.wm.open_mainfile(filepath=str(path));sc=bpy.context.scene'
    assert text.count(opening)==1
    operation="""
sc.frame_set(math.floor(row['source_phases'][0]), subframe=row['source_phases'][0]%1)
bpy.context.view_layer.update()
variant_report=VARIANT_APPLY(R, VARIANT_AXIS, VARIANT_KEY)
"""
    text=text.replace(opening,opening+'\n'+operation)
    sys.argv=['blender','--',action,'smoke']
    scope={'__file__':str(path),'VARIANT_APPLY':apply,'VARIANT_AXIS':axis,'VARIANT_KEY':key}
    exec(compile(text,str(path),'exec'),scope)
    return scope


def render_variant(axis,key,action,output,same_render):
    """Render a material variant without modifying the .blend or a base atlas."""
    if axis not in ('coat','shield') or same_render and axis!='shield':
        raise ValueError('Expected a lower coat or upper shield diagnostic')
    if not output.resolve().is_relative_to((HERE/'_work').resolve()):
        raise ValueError('Unexpected variant diagnosis output')
    output.mkdir(exist_ok=False)
    started=perf_counter()
    scope=setup(axis,key,action)
    engine=Passes(scope,output)
    rows=[]
    basis='upper' if axis=='shield' else 'lower'
    arms=[('baseline',[basis+'_beauty']+([basis+'_id'] if axis=='shield' else []))]
    if same_render:
        arms.append(('aov',[basis+'_beauty']))
    for arm,names in arms:
        if arm=='aov':
            engine.setup_aov()
        for name in names:
            engine.prepare_pass(arm,name,0)
            for facing in range(8):
                rows.append(engine.render(arm,name,0,facing))
    assert scope['sha'](scope['path'])==scope['row']['candidate_sha256']
    receipt=dict(schema='border-rider-r172-native-variant-probe/1',action=action,axis=axis,key=key,
                 material=scope['variant_report'],source_sha256=scope['row']['candidate_sha256'],
                 recipe_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                 seconds=perf_counter()-started,rows=rows,complete_action=False,installed=False)
    with (output/'VARIANT_PROBE.json').open('x',encoding='utf8') as stream:
        json.dump(receipt,stream,indent=2)
        stream.write('\n')
    return receipt


