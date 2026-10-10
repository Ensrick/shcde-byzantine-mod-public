"""All exported source samples: rigid palm attachment and equipped sheath surface contacts."""
import argparse,hashlib,importlib.util,json,math,sys
from pathlib import Path
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[2]
ap=argparse.ArgumentParser();ap.add_argument('--plan',type=Path,required=True);a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
p=json.loads(a.plan.read_text(encoding='utf-8'));O=Path(p['output']);sha=lambda f:hashlib.sha256(Path(f).read_bytes()).hexdigest()
sys.path.insert(0,str(R/'art/tools'));import anim_cookbook as ac
def module(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
adapter=module('spat_check',H.parent/'spathion_r129/adapter.py');fit=module('fit_check',H.parent/'spathion_r131/fit.py')
grasp=json.loads((R/'art/shared_humanoid/candidates/grip_wrap_solver/uniform_neutral_cup/power_grip_hand_local.json').read_text(encoding='utf-8'))
socket=Vector(grasp['body_sockets']['right_palm_power_grip']['translation_m']);records=[]
for g in p['groups']:
    assert sha(g['scene'])==g['sha256'].lower();bpy.ops.wm.open_mainfile(filepath=g['scene'])
    action=bpy.data.actions[g['action']];rigs=[o for o in bpy.context.scene.objects if o.type=='ARMATURE' and o.animation_data and o.animation_data.action==action]
    if not rigs:rigs=[o for o in bpy.context.scene.objects if o.type=='ARMATURE' and any(m.type=='ARMATURE' and m.object==o for ob in bpy.context.scene.objects if ob.type=='MESH' and not ob.hide_render for m in ob.modifiers)]
    assert len(rigs)==1;ac.play(rigs[0],action);bpy.context.scene.frame_set(1);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update()
    mount=adapter.fit();fit.apply();root=bpy.data.objects['SPATHION_DRAWN__grip_origin'];hip=bpy.data.objects['SPATHION_SHEATHED__mouth_grip_origin']
    basis=root.matrix_basis.copy();hb=hip.matrix_basis.copy();old=bpy.data.objects['Vanguard_Sword'];bone=rigs[0].pose.bones[old.parent_bone]
    parts=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and o.name.startswith('Sheathed_') and any(t in o.name for t in ('quillon','finial','rounded_grip','Pommel_rivet'))]
    surfaces=['Vanguard_Fantasy_Scale_Torso_Skirt_R17','Vanguard_Leather_Scale_Arms_R24_L','Vanguard_Closed_Brown_Torso_Lining_R60']
    for phase,frame in enumerate(g['samples']):
        bpy.context.scene.frame_set(math.floor(frame),subframe=frame%1);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
        palm=rigs[0].matrix_world@bone.matrix@socket;point=root.matrix_world@Vector(mount['new_grip_center_local']);error=(palm-point).length
        assert error<1e-5,(g['name'],phase,'grip drift',error)
        assert all(abs(root.matrix_basis[i][j]-basis[i][j])<1e-6 and abs(hip.matrix_basis[i][j]-hb[i][j])<1e-6 for i in range(4) for j in range(4)), 'attachment local frame changed'
        def tree(ob):
            e=ob.evaluated_get(dg);mesh=e.to_mesh();mesh.calc_loop_triangles()
            result=BVHTree.FromPolygons([e.matrix_world@v.co for v in mesh.vertices],[list(t.vertices) for t in mesh.loop_triangles],all_triangles=True);e.to_mesh_clear();return result
        hits={}
        if parts:
            body={name:tree(bpy.data.objects[name]) for name in surfaces}
            for ob in parts:
                prop=tree(ob)
                for name,t in body.items():
                    count=len(prop.overlap(t))
                    if count:hits[ob.name+' vs '+name]=count
        records.append({'group':g['name'],'phase':phase,'frame':frame,'gripErrorMetres':error,'surfacePairs':sum(hits.values()),'hits':hits,'occupiedSheath':bool(parts)})
    assert sha(g['scene'])==g['sha256'].lower();print('CHECKED full exported equipment motion',g['name'],flush=True)
result={'schema':'vanguard-r135-equipment-motion/1','frames':records,'attachmentsPassed':True,'samples':len(records),
        'limits':'Every exported source sample; palm and sheath-parent invariance, visible sheathed hilt against three named outfit surfaces. No enclosed-volume, hands, blade or suspension collision certification; those need visual review. All facings share these rigid contacts.'}
(O/'equipment_motion.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print('CHECKED',len(records),'samples; max surface pairs',max(r['surfacePairs'] for r in records),flush=True)
