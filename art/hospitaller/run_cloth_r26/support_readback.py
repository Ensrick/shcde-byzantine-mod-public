"""Read saved support trial against original cape/cloth and sewn-frame authority."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from bake import dump,frame,sha
from inventory import properties


def mesh_signature(obj):
    data=[]
    for item,attribute,width in ((obj.data.vertices,'co',3),):
        value=np.empty(len(item)*width,dtype=np.float32)
        item.foreach_get(attribute,value)
        data.append(value.tobytes())
    data.append(repr([tuple(p.vertices) for p in obj.data.polygons]).encode())
    for layer in obj.data.uv_layers:
        value=np.empty(len(layer.data)*2,dtype=np.float32)
        layer.data.foreach_get('uv',value)
        data.append(value.tobytes())
    if obj.data.shape_keys:
        for key in obj.data.shape_keys.key_blocks:
            value=np.empty(len(key.data)*3,dtype=np.float32)
            key.data.foreach_get('co',value)
            data.append(value.tobytes())
    return hashlib.sha256(b''.join(data)).hexdigest()


def snapshot(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    for obj in bpy.context.scene.objects:
        for mod in obj.modifiers:
            if mod.type=='CLOTH':
                mod.show_viewport=mod.show_render=False
    frame(1)
    result={}
    for name in ('R23 | native mantle','R21 | native cloak','R26 | native cloak',
                 'R26 | immutable cloak_0 actual surface','R26 | native mantle'):
        obj=bpy.data.objects[name]
        cloth=next((m for m in obj.modifiers if m.type=='CLOTH'),None)
        result[name]=dict(mesh=mesh_signature(obj),
            materials=[m.name for m in obj.data.materials],
            constraints=[dict(name=c.name,type=c.type,influence=c.influence,mute=c.mute,
                             target=getattr(c,'target',None).name if getattr(c,'target',None) else None,
                             subtarget=getattr(c,'subtarget',None)) for c in obj.constraints])
        if cloth:
            group=obj.vertex_groups[cloth.settings.vertex_group_mass].index
            weights={v.index:next((g.weight for g in v.groups if g.group==group),0.) for v in obj.data.vertices}
            result[name].update(settings=properties(cloth.settings),collision=properties(cloth.collision_settings),weights=weights)
    return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--trial',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert not args.out.exists()
    assert sha(args.source)=='bb8b6025ba0da88f5e5273425102d1d393078ebd2d0ef48ab9a07bb5a77a8268'
    assert sha(args.trial)==json.loads(args.trial.with_name('prepare.json').read_text())['candidate_sha256']
    before=snapshot(args.source)
    after=snapshot(args.trial)
    for name in before:
        if name!='R26 | native mantle':
            assert before[name]==after[name],name
    name='R26 | native mantle'
    for key in ('mesh','materials','constraints'):
        assert before[name][key]==after[name][key],key
    old=before[name]['weights']
    new=after[name]['weights']
    hard={i for i,w in old.items() if w>=.999}
    assert len(hard)==150 and all(old[i]==new[i]==1. for i in hard)
    assert all(new[i]==0. for i in old if i not in hard)
    anchor=next(c for c in after[name]['constraints'] if c['name']=='R14 | sewn torso frame')
    assert anchor['target']=='Templar' and anchor['subtarget']=='mixamorig:Spine2' and anchor['influence']==1. and not anchor['mute']
    settings=[(key,before[name]['settings'][key],after[name]['settings'][key]) for key in before[name]['settings']
              if before[name]['settings'][key]!=after[name]['settings'][key]]
    collisions=[(key,before[name]['collision'][key],after[name]['collision'][key]) for key in before[name]['collision']
                if before[name]['collision'][key]!=after[name]['collision'][key]]
    assert {r[0] for r in settings}=={'quality','vertex_group_mass'}
    assert {r[0] for r in collisions}=={'collision_quality'}
    dump(args.out,dict(status='PASS saved secured-support scope',source_sha256=sha(args.source),trial_sha256=sha(args.trial),
        hard_weights_exactly_one=150,released_graded=339,sewing_constraint=anchor,
        native_setting_changes=settings,collision_setting_changes=collisions,
        unchanged_original_cloth_objects=['R23 | native mantle','R21 | native cloak'],
        unchanged_cape_objects=['R26 | native cloak','R26 | immutable cloak_0 actual surface'],
        boundary='Saved mesh/UV/key/material identities, native scalar RNA, weights and sewn-frame readback. '
                 'The bake separately audits original action/material property graphs; no native/appearance acceptance.'))
    print('R26 SAVED SUPPORT SCOPE PASS',settings,collisions,flush=True)


if __name__=='__main__':
    main()
