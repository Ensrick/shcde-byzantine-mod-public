"""Camera-only, eight-direction resting review of the unchanged R12 assembly."""
import sys,json,math
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import quiver_r12 as r12
base=r12.base;r6=r12.r6;r9=r12.r9;r10=r12.r10;r11=r12.r11
OUT=base.ART/'border_rider'/'review'/'rest_all_angles_r13'
VIEWS=['front','front_right','right','back_right','back','back_left','left','front_left']

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    checkpoint=json.loads((r12.OUT/'proof_manifest.json').read_text())
    frozen=dict(checkpoint['source_sha256'])
    frozen[str(Path(__file__).relative_to(base.REPO))]=base.sha(Path(__file__))
    for rel,expected in frozen.items():assert base.sha(base.REPO/rel)==expected,rel
    stage,frames,_=r6.prepare();r6.padded_materials();r9.thickening(stage)
    stage.sc.horse_rest();r11.rebuild(stage);_,geometry=r12.rebuild(stage)
    assert geometry==checkpoint['geometry'],'R12 rebuild differs'
    corrected={f['p']:r10.frame(stage,f) for f in frames}
    protected={o.name:r12.fingerprint(o.data) for o in [stage.kit['tack'],stage.kit['quiver'],base.warrior._STATE['source'],stage.sc.horse_mesh]}
    material_signatures={m.name:r6.material_signature(m) for m in base.warrior._STATE['source'].data.materials}
    assert material_signatures==checkpoint['material_signatures'],'Rider materials differ'
    # Record additional imported repository helper dependencies without silently
    # upgrading the old checkpoint's evidence: these are current-run snapshots.
    additional={}
    for mod in list(sys.modules.values()):
        name=getattr(mod,'__file__',None)
        if not name:continue
        path=Path(name).resolve()
        if path.suffix=='.py' and path.is_relative_to(base.REPO):
            rel=str(path.relative_to(base.REPO))
            if rel not in frozen:additional[rel]=base.sha(path)
    base.rs.setup_render(base.CFG,16)
    base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('BorderRider_R13_AllDirections')
    targets=[];rendered=[]
    # Render every distinct pose actually present in the 71-entry carrier idle.
    # Source phases 25–32 are not played in that table and are not called missing.
    phases=sorted(set(base.bid.IDLE_TABLE))
    for phase in phases:
        f=corrected[phase];r10.apply(stage,f)
        assert stage.kit['case'].hide_render
        for index,name in enumerate(VIEWS):
            theta=math.radians(index*45)
            d=Vector((math.sin(theta),math.cos(theta),-math.tan(math.radians(30))))
            target=Vector((0,0,1.4))
            base.hc.gk.aim_camera(cam,target,d,3.9)
            dest=OUT/'frames'/name/f'{phase:02d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
            base.hc.gk.render_png(cam,dest,(448,448))
            rendered.append(str(dest.relative_to(OUT)))
        print('## R13 completed phase',phase,'of',len(phases),'all eight directions',flush=True)
    for o in [stage.kit['tack'],stage.kit['quiver'],base.warrior._STATE['source'],stage.sc.horse_mesh]:
        assert r12.fingerprint(o.data)==protected[o.name],o.name
    for m in base.warrior._STATE['source'].data.materials:assert r6.material_signature(m)==material_signatures[m.name],m.name
    for rel,expected in {**frozen,**additional}.items():assert base.sha(base.REPO/rel)==expected,rel
    report={'assembly_checkpoint':'1fa89be / R12','change':'Cameras and review outputs only; no model or animation edits',
        'source_sha256':frozen,'additional_current_run_helper_sha256':additional,
        'protected_mesh_hashes':protected,'material_signatures':material_signatures,
        'views':VIEWS,'camera_elevation_degrees':30,'camera_ortho_m':3.9,
        'render_resolution':[448,448],'renderer':'Cycles, 16 samples, existing sprite-config lights and red team tint',
        'rendered_files':rendered,'phases_rendered':phases,'idle_table':base.bid.IDLE_TABLE,
        'entry_duration_ms':150,'duration_ms':len(base.bid.IDLE_TABLE)*150,
        'timing_evidence':'Existing 71-entry Horse Archer carrier table at 150 ms per entry; no new live-game trace',
        'author_review':'pending','installed':False,
        'limits':['Shield remains hidden as in R12 arm review.','Existing R11 hidden saddle fit contacts remain unresolved.',
                  'No new anatomy or continuous collision audit; R12 quiver-contact sampling remains separate evidence.',
                  'This is the current procedural mounted idle, not a newly authored or donor rider animation.']}
    (OUT/'manifest.json').write_text(json.dumps(report,indent=2))
    print('## R13 finished',len(rendered),'renders;',report['duration_ms'],'ms loop',flush=True)

if __name__=='__main__':main()
