"""Independent saved-scene arrow checks at half frames, including exterior cloth."""
import bpy,sys,math,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
r=json.loads((OUT/'manifest.json').read_text());assert sha(OUT/r['candidate'])==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(OUT/r['candidate']),load_ui=False)
sc=bpy.context.scene;arrow=bpy.data.objects['Overnight arrow shaft'];wing=bpy.data.objects['Overnight arrow fletching']
names=['Varangian_Core_sword_shield_Weapon','Varangian_Core_sword_shield_Shield','Male_Peasant_Arms','CC0_Head_Only','Varangian_Helmet_Steel','Varangian_Helmet_Silver','Varangian_Helmet_Gold','Varangian_Helmet_Mail','Varangian_Helmet_Coif']
def shape(v,t):
    assert v and t
    return {'v':v,'t':t,'lo':[min(p[i] for p in v) for i in range(3)],'hi':[max(p[i] for p in v) for i in range(3)],'tree':None}
def surface(o):
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@p.co for p in m.vertices];t=[tuple(p.vertices) for p in m.loop_triangles];e.to_mesh_clear();return shape(v,t)
def hit(a,b):
    if any(a['hi'][i]<b['lo'][i] or b['hi'][i]<a['lo'][i] for i in range(3)):return 0
    for q in (a,b):
        if q['tree'] is None:q['tree']=BVHTree.FromPolygons(q['v'],q['t'],all_triangles=True)
    return len(a['tree'].overlap(b['tree']))
extra_names=['Varangian_Armour_BG','Varangian_Armour_Throat','Chest clasp disk','Chest clasp inset','Chest clasp boss']
issues=[];entry=[];minimum=100;cloth_rows=[];torso_rows=[];costume_rows=[];basis=None;basis_error=0
for tick in range(4,325):
    f=tick/2;sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
    if basis is None:basis=arrow.matrix_basis.copy()
    basis_error=max(basis_error,max(abs(x-y) for a,b in zip(basis,arrow.matrix_basis) for x,y in zip(a,b)))
    bank={n:surface(bpy.data.objects[n]) for n in names};cloth=surface(bpy.data.objects[r['garment']]);torso=surface(bpy.data.objects['Varangian_Armour_Torso'])
    extra={n:surface(bpy.data.objects[n]) for n in extra_names}
    origin=arrow.matrix_world@Vector((0,0,0));torso['tree']=BVHTree.FromPolygons(torso['v'],torso['t'],all_triangles=True);nearest=torso['tree'].find_nearest(origin);assert nearest[0] is not None
    entry.append({'frame':f,'torso_surface_distance':nearest[3]})
    for obj in (arrow,wing):
        a=surface(obj);minimum=min(minimum,a['lo'][2])
        if a['lo'][2]<.001:issues.append({'frame':f,'arrow':obj.name,'floor_z':a['lo'][2]})
        for n,b in bank.items():
            pairs=hit(a,b)
            if pairs:issues.append({'frame':f,'arrow':obj.name,'gear':n,'triangle_pairs':pairs})
        # Rebuild shaft exterior triangles after the explicitly bounded 50mm
        # puncture neighbourhood; wings are already farther from the entry.
        if obj==arrow:
            inv=arrow.matrix_world.inverted();v=[]
            for point in a['v']:
                local=inv@point;local.z=max(local.z,.05);v.append(arrow.matrix_world@local)
            exposed=shape(v,a['t'])
        else:exposed=a
        for n,b,dest in [(r['garment'],cloth,cloth_rows),('Varangian_Armour_Torso',torso,torso_rows)]:
            pairs=hit(exposed,b)
            if pairs:dest.append({'frame':f,'arrow':obj.name,'body':n,'triangle_pairs':pairs})
        for n,b in extra.items():
            pairs=hit(exposed,b)
            if pairs:costume_rows.append({'frame':f,'arrow':obj.name,'body':n,'triangle_pairs':pairs})
    if tick%60==0:print('SAVED_HALF_FRAME_CONTACT',f,flush=True)
passed=not issues and not cloth_rows and not torso_rows and not costume_rows and basis_error<1e-6 and max(x['torso_surface_distance'] for x in entry)<.03
record('bg_contact_checks.json',{'candidate_sha256':r['candidate_sha256'],'frames':[2,162],'samples':321,'step':.5,'actual_meshes':extra_names,'issues':costume_rows,'passed':not costume_rows,'scope':'Saved actual exterior arrow beyond50mm entry neighbourhood and full feathers vs clothed BG/sleeves and chest fittings at321 half-frame samples; fused with complete saved arrow check.'})
record('contact_checks.json',{'candidate_sha256':r['candidate_sha256'],'samples':321,'frames':[2,162],'step':.5,'full_arrow_gear_floor_issues':issues,'exterior_cloth_contacts':cloth_rows,'exterior_torso_contacts':torso_rows,'minimum_arrow_z':minimum,'max_basis_error':basis_error,'maximum_entry_surface_distance':max(x['torso_surface_distance'] for x in entry),'entry_surface_rows':entry,'passed':passed,'limits':'Actual shaft/fletching vs selected props/arms/head/helmet/floor. Full arrow exterior beyond50mm entry neighbourhood vs torso and rendered garment. Intended chest puncture excluded only within that neighbourhood; nearest surface distance is not depth or full containment. Other inherited garment contacts remain disclosed. Integer and half-frame coverage, not all continuous time.'})
assert passed,('Arrow clearance failure',len(issues),len(cloth_rows),len(torso_rows),max(x['torso_surface_distance'] for x in entry))
print('SAVED_ARROW_CONTACT_PASS',minimum,flush=True)
