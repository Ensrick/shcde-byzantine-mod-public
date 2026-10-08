"""Actual R11 constraints: original stable native cloth must be preserved.

Unrestricted R8/R9 cloth bunched, including a zero-wind diagnostic. Soft goals
are retained deliberately at original strength, not mislabeled free cloth.
"""
import argparse,bpy,hashlib,json,sys
from pathlib import Path
ap=argparse.ArgumentParser();ap.add_argument('--report',required=True);ap.add_argument('--expect',choices=('PASS','FAIL'),required=True)
a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=Path(bpy.data.filepath).parent
r=json.loads((folder/'receipt.json').read_text(encoding='utf-8'));rows=[]
for rr in r['native_cloths'][1:]:
    o=bpy.data.objects[rr['object']];m=next(x for x in o.modifiers if x.type=='CLOTH');g=o.vertex_groups[m.settings.vertex_group_mass]
    soft=[];pins=[];weights=[]
    for v in o.data.vertices:
        weight=next((w.weight for w in v.groups if w.group==g.index),0)
        if 0<weight<.99999:soft.append(v.index);weights.append(weight)
        elif weight>=.99999:pins.append(v.index)
    fields=[f for f in m.settings.effector_weights.collection.objects if f.field.type=='WIND']
    expected_pins=70 if rr['kind']=='IB_Banner' else 14
    checks={'original_soft_support_preserved':len(soft)==(1463 if rr['kind']=='IB_Banner' else 329) and all(abs(w-.20)<1e-6 for w in weights),'original_sewn_top_preserved':len(pins)==expected_pins,
            'original_noise_free_wind':len(fields)==1 and fields[0].field.noise==0 and fields[0].field.strength==65 and fields[0].field.flow==1,
            'original_material_preserved':m.settings.quality==14 and abs(m.settings.mass-.002)<1e-8 and m.settings.air_damping==4 and m.settings.bending_damping==2 and m.collision_settings.collision_quality==4,
            'full_gravity':m.settings.effector_weights.gravity==1}
    rows.append({'object':o.name,'soft_goal_vertices':len(soft),'soft_weight_range':[min(weights),max(weights)] if weights else None,'sewn_vertices':len(pins),'checks':checks})
protected_fields={n:{'strength':bpy.data.objects[n].field.strength,'flow':bpy.data.objects[n].field.flow} for n in ('IB_R84_Steady_Headwind','IB_R85_Cape_Only_Gentle_Wind')}
field_preserved=protected_fields['IB_R84_Steady_Headwind']=={'strength':65.0,'flow':1.0} and protected_fields['IB_R85_Cape_Only_Gentle_Wind']=={'strength':5.0,'flow':0.0}
result='PASS' if all(all(x['checks'].values()) for x in rows) and field_preserved else 'FAIL'
rep={'scene_sha256':hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),'result':result,'rows':rows,'original_fields':protected_fields,'protected_fields_preserved':field_preserved,
     'limits':'Actual constraints/forces regression only; native deformation, equipped contacts and complete visual/author review still required.'}
Path(a.report).write_text(json.dumps(rep,indent=2),encoding='utf-8');print('## banner goals',result,rows,flush=True)
assert result==a.expect,(result,a.expect)
