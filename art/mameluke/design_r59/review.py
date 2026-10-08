"""R59: shooting hides the lance; approved whole-body bow motion is immutable."""
from pathlib import Path
import sys,json,hashlib
sys.dont_write_bytecode=True
import bpy,numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent
O=Path('D:/CodexArt/shcde-mameluke-design/design_r59');O.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=H.parent/'design_r58/review.py'
protected=json.loads((H.parent/'design_r58/source_preservation.json').read_text())
frozen={r['path']:r['expected'] for r in protected['protected_baseline']+protected['protected_action_dependencies']}
frozen.update(protected['current_recipe_hashes'])
assert all(sha(p)==h for p,h in frozen.items()),'Protected bow source changed'
# Reuse the exact whole-pose adapter; stop before the historical mount search.
code=source.read_text();marker='# Prove the fast path against the original full solver before adjusting gear.'
assert code.count(marker)==1
code=code.split(marker)[0]
needle="x=scene.build(receipt_path=H/'setup_receipt.json')"
assert code.count(needle)==1
code=code.replace(needle,f'x=scene.build(receipt_path=Path({str(H/"setup_receipt.json")!r}))')
e={'__file__':str(source),'__name__':'mameluke_r59_approved_adapter'}
exec(compile(code,str(source),'exec'),e)
x=e['x'];g=e['g'];m=e['m'];rig=e['rig'];lance=e['lance'];g['OUT']=O
fit=json.loads((H.parent/'design_r58/mount_fit.json').read_text())
delta=Matrix(fit['delta_spine']);rel=Matrix(fit['source_rel']);old_carry=m['carry']
def carry():
    old_carry();lance.matrix_world=(rig.matrix_world@rig.pose.bones['spine_03'].matrix)@delta@rel
m['carry']=carry

# Actual ownership: lance, its descendants, and the known ornament namespaces.
# No such ornaments were appended to R58's R42 shooting assembly; retain the
# explicit family rule for future loadouts without hiding unrelated equipment.
ornament_prefixes=('Mameluke_R46_','Mameluke_R47_','Mameluke_R48_')
targets={lance}
for ob in bpy.context.scene.objects:
    parent=ob.parent
    while parent is not None:
        if parent==lance:targets.add(ob);break
        parent=parent.parent
    if ob.name.startswith(ornament_prefixes):targets.add(ob)
original_enforce=m['enforce']
def enforce():
    original_enforce()
    for ob in targets:ob.hide_render=True
m['enforce']=enforce

def policy_check():
    original_enforce()
    before={ob.name:bool(ob.hide_render) for ob in bpy.context.scene.objects}
    matrices={ob.name:np.array(ob.matrix_world).copy() for ob in bpy.context.scene.objects}
    assert not lance.hide_render,'Expected historical visible-lance failure absent'
    enforce()
    after={ob.name:bool(ob.hide_render) for ob in bpy.context.scene.objects}
    changed=sorted(n for n in before if before[n]!=after[n])
    assert set(changed).issubset({ob.name for ob in targets})
    assert lance.name in changed and all(ob.hide_render for ob in targets)
    assert all(np.array_equal(matrices[ob.name],np.array(ob.matrix_world)) for ob in bpy.context.scene.objects),'Visibility altered geometry transforms'
    return dict(baseline_lance_visible=True,candidate_lance_visible=False,changed_visibility=changed,transforms_unchanged=True)

checks=[];frames={};indices=sorted(set(range(0,121,3))|{25,55,62,70,119})
for mode in ('stationary','riding'):
    for aim,(name,_,_,_) in enumerate(x['bank'].AIMS):
        for i in indices:
            up,low,f,c,bow,fitting=e['pose'](aim,i,mode)
            assert all(ob.hide_render for ob in targets),'Equipment update restored lance'
            row=policy_check();row.update(mode=mode,aim=name,index=i)
            checks.append(row)
            if i<120 and i%3==0:
                p=O/'frames'/mode/name/f'{i:03d}.png'
                g['shoot'](p,'game',384);frames[str(p)]=sha(p)
            if i==55:
                for view in ('game','side'):g['shoot'](O/'probe'/f'{mode}_{name}_{view}.png',view,512)
        (H/'review_receipt.json').write_text(json.dumps(dict(checks=checks,frames=frames,hidden_objects=sorted(o.name for o in targets),source_hashes=frozen,underlap_errors_m=x['underlap_errors'],motion_approval='R58 author: Other than that, these look good',visibility_review='pending',installed=False),indent=2))
        print('## R59 complete lance-hidden action',mode,name,flush=True)
assert all(sha(p)==h for p,h in frozen.items()),'Protected source changed during review'
e['pose'](0,0,'riding');assert all(ob.hide_render for ob in targets)
bpy.ops.wm.save_as_mainfile(filepath=str(O/'Mameluke_R59_Bow_Lance_Hidden.blend'))
print('## R59 complete',len(checks),'visibility regressions',len(frames),'native frames',flush=True)
