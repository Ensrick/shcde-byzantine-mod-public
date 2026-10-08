"""Reproduce duplicate legacy print and upward-bunched cloth on actual scenes.

One drawn print, and gravity-hanging recovery, are specific to this standard.
This is not a general cloth-quality certification or a replacement for pixels.
"""
import argparse,bpy,hashlib,json,math,sys
from pathlib import Path
import numpy as np
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT/'art/tools'));import anim_cookbook as ac
ap=argparse.ArgumentParser();ap.add_argument('--report',required=True);ap.add_argument('--expect',choices=('PASS','FAIL'),required=True)
a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=Path(bpy.data.filepath).parent;r=json.loads((folder/'receipt.json').read_text())
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];std=bpy.data.objects['IB_Icon_Standard']
visible=[o.name for o in bpy.data.objects if 'Conforming_Eagle_Print' in o.name and not o.hide_render]
ac.play(rig,bpy.data.actions['IB_R82_Restrained_Forearm_Roll']);sc.frame_set(1);bpy.context.view_layer.update();M0=std.matrix_world.inverted()
cloths=[]
for rr in r['native_cloths'][1:]:
    o=bpy.data.objects[rr['object']];m=next(x for x in o.modifiers if x.type=='CLOTH');g=o.vertex_groups[m.settings.vertex_group_mass]
    pins=[v.index for v in o.data.vertices if any(w.group==g.index and w.weight>.99999 for w in v.groups)]
    N=len(o.data.vertices)-(24 if rr['kind']=='IB_Banner' else 8)
    rest=[M0@o.matrix_world@v.co for v in m.settings.rest_shape_key.data][:N]
    rest_drop=float(np.mean([rest[i].z for i in pins])-min(v.z for v in rest))
    cloths.append({'obj':o,'pins':pins,'N':N,'rest_drop':rest_drop,'samples':[]})
ac.play(rig,bpy.data.actions[r['action']]);start,end=r['frames']['review_cycle'];last=end+45
for f in range(end+16,last+1,2):
    sc.frame_set(f);bpy.context.view_layer.update();M=std.matrix_world.inverted()
    for c in cloths:
        ev=c['obj'].evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();co=[M@ev.matrix_world@v.co for v in me.vertices][:c['N']];ev.to_mesh_clear()
        drop=float(np.mean([co[i].z for i in c['pins']])-min(v.z for v in co))
        c['samples'].append({'frame':f,'drop_m':drop,'ratio_of_original_drop':drop/c['rest_drop']})
rows=[{'object':c['obj'].name,'rest_drop_m':c['rest_drop'],'minimum_recovery_drop_ratio':min(x['ratio_of_original_drop'] for x in c['samples']),'samples':c['samples']} for c in cloths]
checks={'one_conforming_print_drawn':len(visible)==1,'weighted_banners_hang_in_recovery':all(x['minimum_recovery_drop_ratio']>=.65 for x in rows)}
result='PASS' if all(checks.values()) else 'FAIL'
rep={'scene_sha256':hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),'result':result,'checks':checks,'visible_prints':visible,'cloths':rows,
     'limits':'Late recovery at2-frame intervals; deliberately permissive65% of original drop rejects upward bunching, not ordinary folds. Not continuous collision, print-to-triangle binding accuracy or animation quality.'}
Path(a.report).write_text(json.dumps(rep,indent=2),encoding='utf-8');print('## banner display',result,checks,[(x['object'],round(x['minimum_recovery_drop_ratio'],3)) for x in rows],flush=True)
assert result==a.expect,(result,a.expect)
