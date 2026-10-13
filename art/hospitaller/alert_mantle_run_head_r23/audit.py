"""Reopened baseline/candidate scoped drift, cloth clock and contact audit."""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'combat_ready_slash_r17'))
from common_r17 import dump,fit,frame,P,prior,sha


def open_scene(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    for o in bpy.context.scene.objects:
        if o.type=='MESH' and not o.hide_render:
            o.hide_viewport=False
            o.hide_set(False)
    return bpy.data.objects['Templar']


def collect(path,mode,mantle,contacts):
    rig=open_scene(path)
    rows=[]
    frames=np.arange(121,241.01,.5)
    for f in frames:
        frame(float(f))
        bone={b.name:np.array(fit.world(rig,b)).astype(np.float32) for b in rig.pose.bones}
        gear={o.name:np.array(o.matrix_world).astype(np.float32) for o in bpy.context.scene.objects
              if o.type=='MESH' and not o.hide_render and not 'native mantle' in o.name}
        garments=['R21 | frozen native cloak']
        if mode=='run':
            garments.append('R21 | frozen native mantle')
        cloth={n:np.array([list(v) for v in fit.evaluated(bpy.data.objects[n])[0]],dtype=np.float32) for n in garments}
        head=fit.world(rig,rig.pose.bones[P+'Head'])
        head_chain=[b.name for b in rig.pose.bones if b.name==P+'Head' or any(parent.name==P+'Head' for parent in b.parent_recursive)]
        row=dict(frame=float(f),bones=bone,gear=gear,cloth=cloth,head_chain=head_chain,
            head_tilt=math.degrees(head.to_3x3().col[1].normalized().angle(Vector((0,0,1)))))
        if mode=='alert' and contacts:
            garment=bpy.data.objects[mantle]
            surface=fit.evaluated(garment)
            pins=garment.vertex_groups['R21 | sewn collar and both front ends'].index
            hard={v.index for v in garment.data.vertices if any(g.group==pins and g.weight>.99 for g in v.groups)}
            assert len(surface[0])==2*len(garment.data.vertices)
            sewn=[all(i%len(garment.data.vertices) in hard for i in face) for face in surface[1]]
            bodypoints,bodyfaces=fit.evaluated(bpy.data.objects['Foot R1 | body'])
            pairs=fit.crossings(*surface,bodypoints,bodyfaces)
            mids=[sum((bodypoints[i] for i in bodyfaces[b]),Vector())/3 for _,b in pairs]
            row['contacts']=dict(body=len(pairs),right_shoulder=sum(p.x<-.35 and 3.3<p.z<3.85 for p in mids),
                right_shoulder_fully_sewn=sum(p.x<-.35 and 3.3<p.z<3.85 and sewn[i] for (i,_),p in zip(pairs,mids)),
                right_shoulder_free=sum(p.x<-.35 and 3.3<p.z<3.85 and not sewn[i] for (i,_),p in zip(pairs,mids)),
                left_shoulder=sum(p.x>.35 and 3.3<p.z<3.85 for p in mids),
                shield=len(fit.crossings(*surface,*fit.evaluated(bpy.data.objects['R9 board | templar_heater']))),
                cloak=len(fit.crossings(*surface,*fit.evaluated(bpy.data.objects['R21 | frozen native cloak']))))
        rows.append(row)
        if f%30==0:
            print('R23 AUDIT',path.parent.name,f,flush=True)
    return rows


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--mode',choices=['alert','run'],required=True)
    p.add_argument('--contacts',action='store_true')
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    r=json.loads(a.source.with_name('bake.json').read_text())
    assert sha(a.source)==r['candidate_sha256']
    baseline=collect(Path(r['baseline']),a.mode,'R21 | frozen native mantle',a.contacts)
    candidate=collect(a.source,a.mode,'R23 | frozen native mantle' if a.mode=='alert' else 'R21 | frozen native mantle',a.contacts)
    rows=[]
    for old,new in zip(baseline,candidate):
        bones={n:float(np.abs(v-new['bones'][n]).max()) for n,v in old['bones'].items() if a.mode=='alert' or n not in old['head_chain']}
        gear={n:float(np.abs(v-new['gear'][n]).max()) for n,v in old['gear'].items() if n in new['gear']}
        cloth={n:float(np.abs(v-new['cloth'][n]).max()) for n,v in old['cloth'].items()}
        assert max(bones.values())<2e-6,(old['frame'],bones)
        assert max(gear.values())<2e-6,(old['frame'],gear)
        assert max(cloth.values())<2e-6,(old['frame'],cloth)
        if a.mode=='run':
            assert new['head_tilt']<old['head_tilt']
        rows.append(dict(frame=old['frame'],bone_drift=max(bones.values()),gear_drift=max(gear.values()),
            cloth_drift=max(cloth.values()),before_head_tilt=old['head_tilt'],after_head_tilt=new['head_tilt'],
            before_contacts=old.get('contacts'),after_contacts=new.get('contacts')))
    live=[(o.name,m.name) for o in bpy.context.scene.objects for m in o.modifiers
          if m.type in ('CLOTH','COLLISION') and (m.show_viewport or m.show_render)]
    assert not live,live
    if a.mode=='alert':
        native=next(m for m in bpy.data.objects['R23 | native mantle'].modifiers if m.type=='CLOTH')
        source=next(m for m in bpy.data.objects['R21 | native mantle'].modifiers if m.type=='CLOTH')
        assert native.settings.effector_weights.collection == source.settings.effector_weights.collection
        wind=next(iter(native.settings.effector_weights.collection.objects))
        assert len(native.settings.effector_weights.collection.objects)==1 and wind.field.type=='WIND'
        assert abs(wind.field.strength-6)<1e-6 and wind.field.noise==0
        assert native.settings.vertex_group_mass==source.settings.vertex_group_mass
        exclusion=r['mantle_correction'].get('collision_exclusion')
        if exclusion:
            obj=bpy.data.objects['R23 | native mantle']
            pin_group=obj.vertex_groups[native.settings.vertex_group_mass].index
            mask_group=obj.vertex_groups[native.collision_settings.vertex_group_object_collisions].index
            pin_ids={v.index for v in obj.data.vertices if any(g.group==pin_group and g.weight>.99 for g in v.groups)}
            mask_ids={v.index for v in obj.data.vertices if any(g.group==mask_group and g.weight>0 for g in v.groups)}
            assert len(pin_ids)==exclusion['after_vertices']==150 and mask_ids==pin_ids
        assert bpy.data.objects['R21 | frozen native mantle'] not in native.collision_settings.collection.objects[:]
        raw=np.load(a.source.with_name('native_cloth.npz'))['mantle']
        obj=bpy.data.objects['R23 | frozen native mantle']
        keys=obj.data.shape_keys
        assert len(keys.key_blocks)==242 and not keys.animation_data.drivers
        errors=[]
        for i in range(1,242):
            key=keys.key_blocks[f'Native {i:04d}']
            data=np.empty(len(key.data)*3,dtype=np.float32)
            key.data.foreach_get('co',data)
            assert np.array_equal(data.reshape(-1,3),raw[i-1])
            frame(i)
            errors.append(abs(keys.eval_time-key.frame))
        assert max(errors)<.001
    result=dict(candidate_sha256=sha(a.source),baseline_sha256=r['baseline_sha256'],mode=a.mode,
        full_integer_and_half_frame_rows=rows,maximum_non_head_bone_drift=max(x['bone_drift'] for x in rows),
        maximum_gear_drift=max(x['gear_drift'] for x in rows),maximum_protected_cloth_drift=max(x['cloth_drift'] for x in rows),
        final_live_physics=live,scope_drift_passed=True,contact_audit=a.contacts,
        native_raw_key_equality=True if a.mode=='alert' else None,
        maximum_native_clock_error=max(errors) if a.mode=='alert' else None,
        intentional_head_hierarchy=candidate[0]['head_chain'] if a.mode=='run' else [],
        strict_all_shoulder_and_shield_clear=all(x['after_contacts']['shield']==0 and x['after_contacts']['right_shoulder']==0 for x in rows) if a.contacts else None,
        target_definition='Same shoulder bounds; free triangles clear, old fully sewn contacts may not increase, shield entirely clear',
        target_clear=all(x['after_contacts']['shield']==0 and x['after_contacts']['right_shoulder_free']==0 and
            x['after_contacts']['right_shoulder_fully_sewn']<=x['before_contacts']['right_shoulder_fully_sewn'] for x in rows) if a.contacts else None)
    dump(a.source.with_name('audit.json'),result)
    print('R23 AUDIT COMPLETE', {k:v for k,v in result.items() if k!='full_integer_and_half_frame_rows'},flush=True)


if __name__=='__main__':
    main()
