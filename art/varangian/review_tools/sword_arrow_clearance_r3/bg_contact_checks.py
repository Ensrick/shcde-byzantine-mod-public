"""Actual clothed sleeves/backing and chest fittings, outside bounded arrow entry."""
import bpy,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
r=json.loads((OUT/'manifest.json').read_text());assert sha(OUT/r['candidate'])==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(OUT/r['candidate']),load_ui=False)
sc=bpy.context.scene;arrow=bpy.data.objects['Overnight arrow shaft'];wing=bpy.data.objects['Overnight arrow fletching']
names=['Varangian_Armour_BG','Varangian_Armour_Throat','Chest clasp disk','Chest clasp inset','Chest clasp boss']
def surface(o,trim=False):
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@p.co for p in m.vertices];t=[tuple(p.vertices) for p in m.loop_triangles];e.to_mesh_clear();assert v and t
    if trim:
        inv=arrow.matrix_world.inverted();new=[]
        for point in v:
            p=inv@point;p.z=max(p.z,.05);new.append(arrow.matrix_world@p)
        v=new
    return {'v':v,'t':t,'lo':[min(p[i] for p in v) for i in range(3)],'hi':[max(p[i] for p in v) for i in range(3)],'tree':None}
def hit(a,b):
    if any(a['hi'][i]<b['lo'][i] or b['hi'][i]<a['lo'][i] for i in range(3)):return 0
    for q in (a,b):
        if q['tree'] is None:q['tree']=BVHTree.FromPolygons(q['v'],q['t'],all_triangles=True)
    return len(a['tree'].overlap(b['tree']))
rows=[]
for f in range(2,163):
    sc.frame_set(f);bpy.context.view_layer.update();bank={n:surface(bpy.data.objects[n]) for n in names}
    for o in (arrow,wing):
        a=surface(o,o==arrow)
        for n,b in bank.items():
            pairs=hit(a,b)
            if pairs:rows.append({'frame':f,'arrow':o.name,'body':n,'triangle_pairs':pairs})
    if f%40==0:print('CLOTHED_BG_AND_FITTINGS',f,flush=True)
record('bg_contact_checks.json',{'candidate_sha256':r['candidate_sha256'],'frames':[2,162],'samples':161,'actual_meshes':names,'issues':rows,'passed':not rows,'scope':'Actual arrow exterior beyond50mm entry neighbourhood and full feathers vs clothed BG sleeves/backing and chest fittings at every visible integer frame. Supplements bare-arm/torso/garment/gear/floor checks; no blanket backing-body exclusion.'})
assert not rows,'Arrow exterior intersects clothed backing/sleeve or chest fitting'
