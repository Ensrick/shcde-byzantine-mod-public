"""R9: small radial thickening of the existing skinned forearm sleeves."""
import sys,json,math,hashlib
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import wrist_r8 as r8
r7=r8.r7;r6=r8.r6;base=r8.base
OUT=base.ART/'border_rider'/'review'/'forearms_r9'

def mesh_fingerprint(me):
    return hashlib.sha256(repr(([(tuple(p.vertices),p.material_index) for p in me.polygons],
        [[(g.group,g.weight) for g in v.groups] for v in me.vertices],
        [[tuple(l.uv) for l in uv.data] for uv in me.uv_layers])).encode()).hexdigest()

def thickening(stage,amount=.18):
    obj=base.warrior._STATE['source'];me=obj.data
    original=np.array([list(v.co) for v in me.vertices]);updated=original.copy()
    protected=mesh_fingerprint(me)
    obj_to_rig=stage.sc.rig.matrix_world.inverted()@obj.matrix_world
    rig_to_obj=obj_to_rig.inverted();rows=[];selected=set()
    for side in ('l','r'):
        name='lowerarm_'+side;bone=stage.sc.rig.data.bones[name]
        vg=obj.vertex_groups[name];head=bone.head_local;axis=(bone.tail_local-head).normalized()
        lengths=[];old_radii=[];new_radii=[];count=0;peak=0
        for v in me.vertices:
            influence=sum(g.weight for g in v.groups if g.group==vg.index)
            if influence<.35:continue
            p=obj_to_rig@v.co;axial=(p-head).dot(axis);t=axial/bone.length
            if not 0<t<1:continue
            # Both end rings stay fixed, with a smooth transition to a fuller belly.
            fade=math.sin(math.pi*t)**.7
            weight=min(1.,max(0.,(influence-.35)/.45))
            gain=amount*fade*weight
            if gain<1e-7:continue
            centre=head+axis*axial;radial=p-centre
            q=centre+radial*(1+gain)
            updated[v.index]=list(rig_to_obj@q)
            assert abs((q-head).dot(axis)-axial)<1e-6
            selected.add(v.index);count+=1;peak=max(peak,gain)
            lengths.append(t)
            if .3<t<.7 and influence>.8:
                old_radii.append(radial.length);new_radii.append((q-centre).length)
        assert count>50 and old_radii,name
        rows.append({'bone':name,'selected_vertices':count,'peak_radial_increase_percent':peak*100,
                     'midsection_median_radius_before_mm':float(np.median(old_radii)*1000),
                     'midsection_median_radius_after_mm':float(np.median(new_radii)*1000)})
    assert mesh_fingerprint(me)==protected
    untouched=[i for i in range(len(original)) if i not in selected]
    assert np.array_equal(original[untouched],updated[untouched])
    me.vertices.foreach_set('co',updated.reshape(-1));me.update()
    assert mesh_fingerprint(me)==protected
    return original,updated,{'amount':amount,'arms':rows,'protected_vertices':len(untouched),
        'topology_skin_weights_uv_fingerprint':protected,
        'max_vertex_displacement_mm':float(np.linalg.norm(updated-original,axis=1).max()*1000)}

def set_geometry(co):
    me=base.warrior._STATE['source'].data
    me.vertices.foreach_set('co',co.reshape(-1));me.update();bpy.context.view_layer.update()

def sleeve_equipment_contacts(stage,sel):
    obj=base.warrior._STATE['display'];me=obj.data
    co,tr=base.hc.ac.world_mesh(obj);me.calc_loop_triangles()
    assert np.array_equal(tr,np.array([list(t.vertices) for t in me.loop_triangles]))
    roles=np.array([me.materials[me.polygons[t.polygon_index].material_index].name.split('.')[0]
                    for t in me.loop_triangles])
    mask=(np.min(sel[1][tr],axis=1)>.55)&(roles=='Warrior_Bracer')
    assert mask.sum()>20
    tree=BVHTree.FromPolygons(co.tolist(),tr[mask].tolist(),all_triangles=True)
    return {'forearm_selected_triangles':int(mask.sum()),
        **{name+'_pairs':base.bm.crossings(objs,tree) for name,objs in
           [('horse',[stage.sc.horse_mesh]),('quiver',[stage.kit['quiver']]),('bow',[stage.bow]),
            ('spear',[stage.kit['spear']])]}}

def main():
    mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'proof'
    OUT.mkdir(parents=True,exist_ok=True)
    frozen=json.loads((r8.OUT/'loop_manifest.json').read_text())['source_sha256']
    frozen[str(Path(__file__).relative_to(base.REPO))]=base.sha(Path(__file__))
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    stage,frames,_=r6.prepare();r6.padded_materials();sel=r7.selection()
    materials={m.name:r6.material_signature(m) for m in base.warrior._STATE['source'].data.materials}
    original,updated,geometry=thickening(stage)
    base.rs.setup_render(base.CFG,12 if mode=='loop' else 24)
    base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('ForearmsR9_Review')
    views={'front':(0,1,-.18),'left':(-1,0,-.15),'front_left':(-1,1,-.2),'back_left':(-1,-1,-.18)}
    new=[];checks=[]
    for f in frames:
        p6,_=r6.move_arm(stage,f['pose']);f6={**f,'pose':p6}
        p7,_=r7.correct(stage,p6);f7=r7.equipped_frame(stage,f6,p7)
        p8,_=r8.correct(p7);nf=r7.equipped_frame(stage,f7,p8);new.append(nf)
        right_sel=(sel[1]-sel[0],sel[1])
        set_geometry(original);r6.apply(stage,nf);before=r7.contacts(sel);right_before=r7.contacts(right_sel)
        set_geometry(updated);r6.apply(stage,nf)
        rep={'phase':f['p'],'before':before,'after':r7.contacts(sel),
             'right_before':right_before,'right_after':r7.contacts(right_sel),
             'forearm_equipment':sleeve_equipment_contacts(stage,sel),
             'hand_landmarks':r8.visible_hand_selection(stage,p8)}
        fa,ha=r8.directions(p8);rep['metacarpal_forearm_deg']=math.degrees(fa.angle(ha))
        for name,objs in [('horse',[stage.sc.horse_mesh]),('outfit',[base.warrior._STATE['display']]),('spear',[stage.kit['spear']])]:
            tree=base.bm.tree_of(objs)
            rep['bow_'+name+'_pairs']=base.bm.crossings([stage.bow],tree)
            rep['string_'+name+'_pairs']=base.bm.crossings([stage.kit['bow_string']],tree)
        checks.append(rep)
        if mode=='loop':
            for view in ('front_left','left'):
                dest=OUT/'loop'/view/f'{f["p"]:02d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
                base.hc.gk.aim_camera(cam,Vector((.05,-.1,1.78)),Vector(views[view]),1.32)
                base.hc.gk.render_png(cam,dest,(384,384))
            print('## R9 loop phase',f['p'],flush=True)
    if mode=='proof':
        for prefix,co in [('before',original),('after',updated)]:
            set_geometry(co);r6.apply(stage,new[0])
            for view,d in views.items():
                base.hc.gk.aim_camera(cam,Vector((.05,-.1,1.78)),Vector(d),1.32)
                base.hc.gk.render_png(cam,OUT/f'{prefix}_{view}.png',(640,640))
                print('## R9 rendered',prefix,view,flush=True)
        set_geometry(updated);r6.apply(stage,new[0])
        base.hc.gk.aim_camera(cam,Vector((0,0,1.4)),Vector((-1,1,-.35)),3.9)
        base.hc.gk.render_png(cam,OUT/'whole_rider.png',(640,640))
    assert mesh_fingerprint(base.warrior._STATE['source'].data)==geometry['topology_skin_weights_uv_fingerprint']
    for m in base.warrior._STATE['source'].data.materials:assert r6.material_signature(m)==materials[m.name],m.name
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    (OUT/f'{mode}_manifest.json').write_text(json.dumps({'geometry':geometry,'checks':checks,'material_signatures':materials,
        'idle_table':base.bid.IDLE_TABLE,'entry_duration_ms':150,'source_sha256':frozen,
        'method':'Radial sleeve expansion in rest-bone frame with smooth elbow/wrist taper; no pose edits beyond R8 baseline.',
        'author_review':'pending','installed':False},indent=2))
    print('## R9 geometry',geometry,flush=True)
    print('## R9 max contacts',max(c['after']['forearm_body_pairs'] for c in checks),flush=True)

if __name__=='__main__':main()
