"""Isolated R6: small right-arm clearance correction and matte quilted armor.

Never edits/saves production inputs. Original hand orientation and finger-local
poses remain intact; the old elbow position supplies the IK bend direction.
"""
import hashlib
import json
import math
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import quiver_fit_r5 as fit
base,maps=fit.base,fit.maps
OUT=base.ART/'border_rider'/'review'/'idle_padded_r6'

def material_signature(mat):
    nodes=[]
    for n in mat.node_tree.nodes:
        inputs=[]
        for s in n.inputs:
            if not hasattr(s,'default_value'):continue
            v=s.default_value
            try:v=list(v)
            except TypeError:pass
            inputs.append((s.identifier,v))
        nodes.append((n.name,n.bl_idname,inputs,
                      getattr(getattr(n,'image',None),'filepath',None)))
    links=sorted((l.from_node.name,l.from_socket.identifier,
                  l.to_node.name,l.to_socket.identifier) for l in mat.node_tree.links)
    return hashlib.sha256(json.dumps([nodes,links],sort_keys=True).encode()).hexdigest()

def move_arm(stage, original, outward=.060, forward=.025, elbow_outward=.090):
    p=original.clone()
    hand=p.m['hand_r'].copy()
    root=p.head('upperarm_r')
    old_elbow=p.head('lowerarm_r')
    # Actor frame: -X is the rider's right, -Y is forward. Keep this small
    # correction on top of each original full-body idle sample.
    actor=stage.sc.tt.matrix_world.to_3x3()
    delta=actor @ Vector((-outward,-forward,0))
    hand.translation+=delta
    axis=(hand.translation-root).normalized()
    pole=old_elbow-root+actor @ Vector((-elbow_outward,0,0))
    pole-=axis*pole.dot(axis)
    assert pole.length>.001, 'Degenerate old elbow direction'
    old_basis=original.basis()
    short,bend=base.br.hinge_limb(p,'upperarm_r','lowerarm_r',hand.translation,
                                pole,stage.sc.signs['upperarm_r'])
    p.set('hand_r',Matrix.Translation(p.head('hand_r'))@hand.to_3x3().to_4x4())
    changed=set(p.subtree('upperarm_r'))
    for n in p.order:
        if n not in changed:
            assert np.allclose(np.array(p.m[n]),np.array(original.m[n]),atol=2e-6), n
    new_basis=p.basis()
    fingers=[n for n in p.subtree('hand_r') if n!='hand_r']
    assert fingers, 'Empty finger preservation coverage'
    for n in fingers:
        assert np.allclose(np.array(old_basis[n]),np.array(new_basis[n]),atol=2e-5), n
    assert hand.to_quaternion().rotation_difference(p.m['hand_r'].to_quaternion()).angle<1e-5
    return p,{'shift_m':list(delta),'elbow_pole_outward_m':elbow_outward,
              'unreachable_mm':short*1000,'elbow_bend_deg':bend,
              'wrist_diagnostic_deg':base.br.wrist_bend(p,'r',stage.sc.grip['r']['straight']),
              'finger_local_matrices_preserved':len(fingers),
              'elbow_travel_m':(p.head('lowerarm_r')-old_elbow).length,
              'wrist_target_error_mm':(p.head('hand_r')-hand.translation).length*1000}

def padded_materials():
    changed=[]
    for mat in base.warrior._STATE['source'].data.materials:
        role=mat.name.split('.')[0].split('_',1)[-1].lower()
        if role not in ('mail','bracer'):continue
        nt=mat.node_tree; bs=nt.nodes.get('Principled BSDF')
        for key in ('Base Color','Metallic','Roughness','Normal'):
            for link in list(bs.inputs[key].links):nt.links.remove(link)
        bs.inputs['Metallic'].default_value=0
        bs.inputs['Roughness'].default_value=.88
        bs.inputs['Specular IOR Level'].default_value=.22
        uv=nt.nodes.new('ShaderNodeTexCoord')
        sep=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(uv.outputs['UV'],sep.inputs[0])
        u,v=sep.outputs['X'],sep.outputs['Y']
        add=maps._math(nt,'ADD',u,v);sub=maps._math(nt,'SUBTRACT',u,v)
        waves=[]
        for val in (add,sub):
            x=maps._math(nt,'FRACT',maps._math(nt,'MULTIPLY',val,14.0),0)
            waves.append(maps._math(nt,'SINE',maps._math(nt,'MULTIPLY',x,math.pi),0))
        pillow=maps._math(nt,'MULTIPLY',waves[0],waves[1])
        noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=850
        noise.inputs['Detail'].default_value=2
        nt.links.new(uv.outputs['UV'],noise.inputs['Vector'])
        broad=nt.nodes.new('ShaderNodeTexNoise');broad.inputs['Scale'].default_value=95
        broad.inputs['Detail'].default_value=2
        nt.links.new(uv.outputs['UV'],broad.inputs['Vector'])
        level=maps._math(nt,'ADD',.83,maps._math(nt,'MULTIPLY',broad.outputs['Fac'],.28))
        quilt_shade=maps._math(nt,'ADD',.84,maps._math(nt,'MULTIPLY',pillow,.16))
        color=maps._mix(nt,(.11,.052,.024,1),maps._math(nt,'MULTIPLY',level,quilt_shade))
        # Preserve baked large folds/occlusion, replacing the mail albedo and
        # chain-ring normal rather than merely dyeing shiny chainmail brown.
        # The original AO atlas contains individual dark chain rings. Keeping
        # that channel here would stamp chainmail back onto the padded fabric.
        # Actual garment folds still receive the unchanged Cycles lighting.
        nt.links.new(color,bs.inputs['Base Color'])
        height=maps._math(nt,'ADD',maps._math(nt,'MULTIPLY',pillow,.6),
                          maps._math(nt,'MULTIPLY',noise.outputs['Fac'],.055))
        bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.45
        bump.inputs['Distance'].default_value=.0025
        nt.links.new(height,bump.inputs['Height']);nt.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
        changed.append(mat.name)
    assert len(changed)==2
    return changed

def prepare():
    base.rr.wear_on_build(shield=True,team=base.cs.RED)
    stage=base.bid.Stage();base.warrior.build_parts()
    frames,_=base.bid.idle_props(stage,base.bid.idle_frames(stage))
    audit=maps.apply(base.warrior)
    q=stage.kit['quiver']
    leather={i for p in q.data.polygons if p.material_index==0 for i in p.vertices}
    assert leather
    for i in leather:q.data.vertices[i].co.z*=.72
    return stage,frames,audit

def apply(stage,f):
    base.apply(stage,f);fit.fit(stage,.20)
    for o in base.rr._SCENE['shields'].values():o.hide_render=True

def arm_body_check():
    """Disjoint skin-weight selections on actual draped geometry.

    Shoulder seam/blended triangles are excluded explicitly, not counted as a
    collision pass. Includes all strongly weighted right sleeve/bracer faces.
    """
    obj=base.warrior._STATE['source']
    rw=np.zeros(len(obj.data.vertices));aw=rw.copy()
    groups={g.index:g.name for g in obj.vertex_groups}
    for v in obj.data.vertices:
        for g in v.groups:
            n=groups[g.group]
            if n.startswith(('upperarm_','lowerarm_','hand_','index_','middle_','ring_','pinky_','thumb_')):
                aw[v.index]+=g.weight
                if n.endswith('_r'):rw[v.index]+=g.weight
    co,tr=base.hc.ac.world_mesh(base.warrior._STATE['display'])
    assert len(co)==len(rw)
    arms=tr[np.min(rw[tr],axis=1)>.55]
    torso=tr[np.max(aw[tr],axis=1)<.1]
    obj.data.calc_loop_triangles()
    bracer_faces=np.array([obj.data.materials[obj.data.polygons[t.polygon_index].material_index].name
                          .split('.')[0].endswith('_Bracer') for t in obj.data.loop_triangles])
    forearm=tr[(np.min(rw[tr],axis=1)>.55)&bracer_faces]
    assert len(arms)>0 and len(torso)>0
    assert len(forearm)>0
    at=BVHTree.FromPolygons(co.tolist(),arms.tolist(),all_triangles=True)
    bt=BVHTree.FromPolygons(co.tolist(),torso.tolist(),all_triangles=True)
    ft=BVHTree.FromPolygons(co.tolist(),forearm.tolist(),all_triangles=True)
    return {'right_arm_selected_triangles':len(arms),'body_selected_triangles':len(torso),
            'right_arm_body_pairs':len(at.overlap(bt)),
            'right_forearm_selected_triangles':len(forearm),
            'right_forearm_body_pairs':len(ft.overlap(bt)),
            'visible_hands_body_pairs':base.bm.crossings([bpy.data.objects[base.warrior.ARMS]],bt)}

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    frozen=json.loads((HERE/'_work'/'loop_report.json').read_text())['source_sha256']
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha, rel
    stage,frames,audit=prepare()
    mats=list(base.warrior._STATE['source'].data.materials)
    protected={m.name:material_signature(m) for m in mats
               if m.name.split('.')[0].split('_',1)[-1].lower() not in ('mail','bracer')}
    base.rs.setup_render(base.CFG,24)
    base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('IdlePaddedR6_Review')
    views={'front':(0,1,-.18),'right':(1,0,-.15),'front_right':(1,1,-.2),'back_right':(1,-1,-.18)}
    def render(prefix,f):
        apply(stage,f)
        for name,d in views.items():
            base.hc.gk.aim_camera(cam,Vector((-.05,-.1,1.78)),Vector(d),1.32)
            base.hc.gk.render_png(cam,OUT/f'{prefix}_{name}.png',(640,640))
            print('## R6 rendered',prefix,name,flush=True)
    if '--reuse-before' not in sys.argv:render('before',frames[0])
    checks=[];new_frames=[]
    for f in frames:
        apply(stage,f)
        before_contact=arm_body_check()
        pose,rep=move_arm(stage,f['pose'])
        nf={**f,'pose':pose};new_frames.append(nf)
        apply(stage,nf)
        quiver=stage.kit['quiver']
        rep.update(phase=f['p'],quiver_hand_pairs=base.bm.crossings([quiver],
                   base.bm.tree_of([bpy.data.objects[base.warrior.ARMS]])))
        rep.update(before_contact=before_contact,after_contact=arm_body_check())
        checks.append(rep)
    (OUT/'arm_checks.json').write_text(json.dumps(checks,indent=2))
    print('## R6 arm contact before/after',[(k,max(r[k]['right_arm_body_pairs'] for r in checks))
           for k in ('before_contact','after_contact')],flush=True)
    changed=padded_materials()
    for m in mats:
        if m.name in protected:assert material_signature(m)==protected[m.name], m.name
    render('after',new_frames[0])
    apply(stage,new_frames[0])
    base.hc.gk.aim_camera(cam,Vector((0,0,1.4)),Vector((1,1,-.35)),3.9)
    base.hc.gk.render_png(cam,OUT/'whole_rider.png',(640,640))
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    report={'change':'Right hand target moved 60mm outward, 25mm forward; old elbow direction biased outward by 90mm. Mail and bracers replaced with matte brown quilted shaders.',
            'protected_material_signatures':protected,'changed_materials':changed,
            'source_sha256':frozen,'recipe_sha256':base.sha(Path(__file__)),
            'maps':audit,'checks':checks,'installed':False,'author_review':'pending',
            'coverage':'32 original idle samples; hand orientation, finger-local matrices, all non-right-arm bones and non-armor material preservation; selected right sleeve/bracer vs non-arm body and actual masked hands triangle checks. Four matched static angles.',
            'limitations':['Arm/body classification excludes blended shoulder seams; triangle intersections alone cannot detect full containment or prove continuous clearance.',
                           'Limited wrist angle diagnostic is not an anatomical certification.',
                           'Shield fitting and remaining actions are separate unfinished tasks.']}
    (OUT/'manifest.json').write_text(json.dumps(report,indent=2))
    print('## R6 max', {k:max(r[k] for r in checks) for k in ('unreachable_mm','wrist_target_error_mm','quiver_hand_pairs')},flush=True)

if __name__=='__main__':main()
