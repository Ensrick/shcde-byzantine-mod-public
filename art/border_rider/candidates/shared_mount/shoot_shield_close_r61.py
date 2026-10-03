"""Close native preview of unchanged shooting, stationary horse, eight aims."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
import shoot_shield_r57 as shot
import mantle_r58 as mantle
base=shot.base
OUT=base.ART/'border_rider/review/shoot_shield_close_r61'
VIEWS=[('forward',0),('forward_right',45),('right',90),('rear_right',135),('rear',180),('rear_left',-135),('left',-90),('forward_left',-45)]

def main(probe=False):
    OUT.mkdir(parents=True,exist_ok=True)
    deps=[Path(__file__),Path(shot.__file__),Path(shot.prior.__file__),Path(shot.prior.shot.__file__),shot.SHIELD_SCENE,base.br.DATA/'actions.json']
    frozen={str(p):base.sha(p) for p in deps}
    s=shot.setup();stage=s['stage'];indices=base.warrior._STATE['parts']
    seam=sorted(set(indices['upper'][1])&set(np.concatenate([indices[n][1] for n in ('skirt_l','skirt_r','leg_l','leg_r')])))
    assert len(seam)>20
    def waist():
        obj=base.warrior._STATE['display']
        return sum((obj.matrix_world@obj.data.vertices[int(k)].co for k in seam),Vector())/len(seam)
    base.rs.setup_render(base.CFG,8);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    cam=base.hc.gk.ensure_camera('BR_R61_Close_Shield_Shooting')
    base.hc.gk.aim_camera(cam,Vector((0,-.25,1.90)),Vector((-1,1,-.16)),1.65)
    phases=[0,20,31] if probe else list(range(32))
    rows=[];images={};members=None
    for phase in phases:
        # A fixed standing pose makes the horse genuinely stationary in this
        # equipment-focused preview. No change to source gait or shot motion.
        f=shot.apply(s,phase,0,False)
        ids,points=shot.prior.source.source_hand_local(stage)
        error=float(np.abs(points-np.array(s['reference']['hand_local_coordinates'])).max())
        assert ids==s['reference']['ids'] and error<3e-6
        rawwaist=waist();source_visible=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render]
        lower={stage.sc.horse_mesh,stage.kit['tack'],stage.kit['reins'],stage.kit['quiver'],stage.kit['case']}
        lower.update(s['parts'][n] for n in ('leg_l','leg_r','skirt_l','skirt_r'))
        lower.update(o for o in source_visible if o.name.startswith(('Kenchoo_','BR_Harness','BR_Rear','BR_R30','BR_R31','BR_R32')))
        upper=set(source_visible)-lower
        assert s['parts']['upper'] in upper and stage.sc.horse_mesh in lower
        assert all(o in upper for o in s['shieldparts'])
        # Freeze evaluated meshes for rigid layer heading preview. Rotating a
        # live skinned mesh object alone can cancel against its armature space.
        copies={o:mantle.world_copy(o) for o in source_visible}
        restcoords={o:np.array([tuple(v.co) for v in c.data.vertices]) for o,c in copies.items()}
        saved={o:o.hide_render for o in source_visible}
        for o in source_visible:o.hide_render=True
        phase_rows=[]
        for name,deg in VIEWS:
            if probe and name not in ('forward','left','rear_left'):continue
            turn=Matrix.Rotation(math.radians(deg),4,'Z')
            matrix=Matrix.Translation(rawwaist)@turn@Matrix.Translation(-rawwaist)
            for original,copy in copies.items():
                copy.matrix_world=matrix if original in upper else Matrix.Identity(4)
            bpy.context.view_layer.update()
            shield=[copies[o] for o in s['shieldparts']]
            targets={'bow':[copies[stage.kit['bow']]],'string':[copies[s['string']]],'horse':[copies[stage.sc.horse_mesh]],'arrow':[] if s['arrow'] not in copies else [copies[s['arrow']]]}
            pairs={key:base.bm.crossings(shield,base.bm.tree_of(obs)) if obs else 0 for key,obs in targets.items()}
            assert (matrix@rawwaist-rawwaist).length<1e-6
            path=OUT/('_probe' if probe else '_frames')/name/f'{phase+1:02d}.png';path.parent.mkdir(parents=True,exist_ok=True)
            base.hc.gk.render_png(cam,path,(512,512));images[str(path.relative_to(OUT))]=base.sha(path)
            phase_rows.append(dict(aim=name,degrees=deg,shield_triangle_pairs=pairs,waist_anchor_error_m=(matrix@rawwaist-rawwaist).length))
        for original,copy in copies.items():
            assert np.array_equal(restcoords[original],np.array([tuple(v.co) for v in copy.data.vertices]))
            mesh=copy.data;bpy.data.objects.remove(copy,do_unlink=True);bpy.data.meshes.remove(mesh)
            original.hide_render=saved[original]
        rows.append(dict(phase=phase+1,original_fist_max_error_m=error,aims=phase_rows))
        print('## R61 close shot phase',phase+1,'of',32,'rendered',len(phase_rows),'aims',flush=True)
    for n,h in s['donor'].items():assert shot.prior.cloth.geometry_digest(bpy.data.objects[n])==h
    assert all(base.sha(Path(p))==h for p,h in frozen.items())
    result=dict(source_hashes=frozen,shield_mount=shot.OUT.joinpath('mount.json').as_posix(),
        shot_table=shot.prior.shot.ba.SHOT_TABLE,shot_entry_ms=50,
        frames=images,phases=phases,aims=VIEWS,checks=rows,waist_seam_vertices=len(seam),
        scope='Unchanged R38/R57 shooting motion, current exact Sentinel Chi-Rho shield. Horse held in its stationary rest pose; upper geometry rotates around calibrated waist for eight independent aim headings. No new cape or gait integration.',
        render='Native Cycles with unit lighting, 8 samples, 512px close camera',
        limitations='Equipment contacts remain diagnostic; no clearance correction, full asynchronous clocks, sprite export, runtime offsets, or installation.',
        author_review='pending',installed=False)
    (OUT/('probe_receipt.json' if probe else 'receipt.json')).write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('## R61 complete',len(images),'native images',flush=True)

if __name__=='__main__':main('--probe' in sys.argv)
