"""Read-only source anatomy and gaze diagnostics for R130."""
import bpy, json, math, sys
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4]
O=R/'art/border_rider/review/head_target_r130'
O.mkdir(parents=True,exist_ok=True)
(O/'.gitignore').write_text('_work/\n',newline='\n')
(O/'.gitattributes').write_text('*.json -text\n',newline='\n')
rec=json.loads((R/'art/border_rider/review/attack_timing_r129/timing_receipt.json').read_text())
rows={}
for name,row in rec['actions'].items():
    if '--native' in sys.argv:
        receipt=R/('art/border_rider/review/shoulder_draw_r127/build_receipt.json' if name=='medium' else f'art/border_rider/review/height_draw_r128/{name}_build_receipt.json')
        native=json.loads(receipt.read_text())
        path=R/native['candidate'];start=1;count=60
    else:
        path=R/row['candidate'];start=row['start'];count=row['sample_count']
    bpy.ops.wm.open_mainfile(filepath=str(path))
    rigs=[o for o in bpy.data.objects if o.type=='ARMATURE']
    for r in rigs:
        print('## R130 available rig',r.name,[b.name for b in r.pose.bones],flush=True)
    rigs=[o for o in rigs if any('head' in b.name.lower() for b in o.pose.bones) and any('clavicle_r' == b.name for b in o.pose.bones)]
    assert len(rigs)==1
    rig=rigs[0]
    names=[p.name for p in rig.pose.bones if any(x in p.name.lower() for x in ('head','neck','spine'))]
    info={n:dict(parent=rig.pose.bones[n].parent.name if rig.pose.bones[n].parent else None,
        rotation_mode=rig.pose.bones[n].rotation_mode,
        rest_matrix=[list(v) for v in rig.data.bones[n].matrix_local],
        constraints=[dict(name=c.name,type=c.type) for c in rig.pose.bones[n].constraints],
        custom_properties=list(rig.pose.bones[n].keys())) for n in names}
    motion=[]
    for phase in (0.,.2,.4,.6,.8,1.):
        f=start+phase*count;bpy.context.scene.frame_set(int(f),subframe=f-int(f))
        motion.append(dict(phase=phase,bones={n:dict(
            basis=[list(v) for v in rig.pose.bones[n].matrix_basis],
            matrix=[list(v) for v in rig.pose.bones[n].matrix],
            euler_degrees=[math.degrees(x) for x in rig.pose.bones[n].rotation_euler]) for n in names}))
    actions=[]
    a=rig.animation_data.action
    for l in a.layers:
        for s in l.strips:
            for b in s.channelbags:
                for fc in b.fcurves:
                    if any('"'+n+'"' in fc.data_path for n in names):actions.append(dict(path=fc.data_path,index=fc.array_index,keys=len(fc.keyframe_points)))
    objects=[dict(name=o.name,parent=o.parent.name if o.parent else None,parent_bone=o.parent_bone,modifiers=[dict(name=m.name,type=m.type) for m in o.modifiers],shape_keys=bool(o.data.shape_keys),vertices=len(o.data.vertices)) for o in bpy.data.objects if o.type=='MESH' and not o.hide_render]
    rows[name]=dict(rig=rig.name,action=a.name,bones=info,phases=motion,curves=actions,visible=objects)
    print('## R130 source anatomy',name,rig.name,names,flush=True)
(O/('native_head_inventory.json' if '--native' in sys.argv else 'source_head_inventory.json')).write_text(json.dumps(rows,indent=2)+'\n',newline='\n')
