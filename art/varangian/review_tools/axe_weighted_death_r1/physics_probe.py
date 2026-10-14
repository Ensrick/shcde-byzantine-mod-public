import bpy,sys
from pathlib import Path
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
bpy.ops.wm.open_mainfile(filepath=str(O/'failures/axe_proxy_launch/Axe_Bullet_Authoring.blend'),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);bpy.context.view_layer.update()
def tree(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles();v=[e.matrix_world@p.co for p in me.vertices];t=[tuple(p.vertices) for p in me.loop_triangles];e.to_mesh_clear();return BVHTree.FromPolygons(v,t,all_triangles=True)
physical=bpy.data.objects['Released head-heavy axe | native Bullet'];actual=bpy.data.objects[AXE];pt=tree(physical);at=tree(actual);rows=[]
for o in sc.objects:
 if not o.name.startswith('Axe collision |'):continue
 t=tree(o);rows.append({'name':o.name,'proxy_pairs':len(pt.overlap(t)),'actual_weapon_pairs':len(at.overlap(t))})
write('physics_proxy_probe.json',{'rows':rows,'scope':'Actual native frame0 authoring collision proxies versus original actual axe, not a visual verdict.'});print('PROXY_INITIAL_CONTACTS',[r for r in rows if r['proxy_pairs'] or r['actual_weapon_pairs']],flush=True)
