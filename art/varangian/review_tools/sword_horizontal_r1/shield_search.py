"""Find a modest complete-arm shield carry that clears actual follow-through."""
import bpy,json,math,hashlib
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_horizontal_r1'
r=json.loads((OUT/'manifest.json').read_text());source=OUT/(r['candidate']+'.before-shield-fit')
assert hashlib.sha256(source.read_bytes()).hexdigest()==r['body_before_shield_fit_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];shield=bpy.data.objects['Varangian_Core_sword_shield_Shield'];mount=Matrix(r['mounts'][shield.name]);shield.animation_data_clear()
for o in sc.objects:
    for m in o.modifiers:
        if m.type=='COLLISION':m.show_viewport=False;m.show_render=False
def tree(o):
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles()
    verts=[e.matrix_world@v.co for v in m.vertices];tris=[tuple(t.vertices) for t in m.loop_triangles];e.to_mesh_clear()
    return BVHTree.FromPolygons(verts,tris,all_triangles=True),verts
trials=[(0,-15,30),(15,-15,30),(30,-15,30),(0,-30,30),(15,-30,30),(30,-30,30),(0,-15,-30),(15,-30,-30),(30,-30,-30),(0,-30,-30),(30,-15,-30),(0,0,-30),(15,0,-30),(0,-45,-30),(15,-45,-30),(30,-45,-30),(-15,-30,-30),(-30,-30,-30),(0,-45,0),(0,-30,0),(-15,-15,0),(-30,-15,0)]
rows={str(a):[] for a in trials}
for f in (81,85):
    sc.frame_set(f);bpy.context.view_layer.update();upper=rig.pose.bones['upperarm_l'];original=upper.matrix.copy();pivot=upper.head.copy()
    sword,_=tree(bpy.data.objects['Varangian_Core_sword_shield_Weapon'])
    for ax,ay,az in trials:
        upper.matrix=Matrix.Translation(pivot)@Matrix.Rotation(math.radians(az),4,'Z')@Matrix.Rotation(math.radians(ay),4,'Y')@Matrix.Rotation(math.radians(ax),4,'X')@Matrix.Translation(-pivot)@original
        bpy.context.view_layer.update();shield.matrix_world=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix@mount;bpy.context.view_layer.update()
        board,verts=tree(shield);hand=rig.matrix_world@rig.pose.bones['hand_l'].head
        rows[str((ax,ay,az))].append({'frame':f,'weapon_shield_crossings':len(sword.overlap(board)), 'hand_world':list(hand),'shield_bounds':[[min(p[i] for p in verts),max(p[i] for p in verts)] for i in range(3)]})
        upper.matrix=original;bpy.context.view_layer.update()
report={'source_sha256':r['body_before_shield_fit_sha256'],'trials':rows,'limits':'Follow-through surface clearance only; visual anatomy and whole motion remain required.'}
(OUT/'shield_search.json').write_text(json.dumps(report,indent=2))
print('CLEAR_TRIALS',json.dumps({n:v for n,v in rows.items() if not any(x['weapon_shield_crossings'] for x in v)}),flush=True)
