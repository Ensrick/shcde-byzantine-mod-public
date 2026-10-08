"""R61 native motion recipe, with only actual-frame diagonal mount corrected."""
from pathlib import Path
import sys,hashlib,json
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H))
import mount as diagonal_mount
import attachment_guard
source=H.parent/'design_r61/review.py';code=source.read_text()
def replace_once(old,new):
    global code
    assert code.count(old)==1,(old,code.count(old));code=code.replace(old,new)
replace_once('H=Path(__file__).resolve().parent;O=Path(',f'H=Path({str(H)!r});O=Path(')
replace_once('D:/CodexArt/shcde-mameluke-design/design_r61','D:/CodexArt/shcde-mameluke-design/design_r62')
start='\nS=rig.matrix_world@rig.pose.bones[\'spine_03\'].matrix\n'
assert code.count(start)==1
a=code.index(start);b=code.index('\nshield_rel=S.inverted()',a)
code=code[:a]+'''
S=rig.matrix_world@rig.pose.bones['spine_03'].matrix
rel,angle_info=diagonal_mount.fit(rig,shield,lance,45)
up=shield.matrix_world.to_3x3().col[2].normalized()
n=(-shield.matrix_world.to_3x3().col[1]).normalized()
axis=(S@rel).to_3x3().col[2].normalized()
'''+code[b:]
replace_once('    assert not lance.hide_render\n','    assert not lance.hide_render\n    diagonal=diagonal_mount.audit(shield,lance);diagonal_mount.require_diagonal(diagonal)\n')
replace_once('return dict(mode=mode,aim=', 'return dict(diagonal=diagonal,mode=mode,aim=')
replace_once("    assert max(err,sh)<2e-6,'Carry is drifting'", """
    attachments=[attachment_guard.measure(lance,S@rel),attachment_guard.measure(shield,S@shield_rel)]
    for row in attachments:
        try:attachment_guard.require(row)
        except AssertionError:
            (H/'attachment_failure.json').write_text(json.dumps(dict(mode=mode,aim=aim,index=i,attachment=row),indent=2))
            raise
    diagnostic_counter[0]+=1
    if diagnostic_counter[0]%32==0:print('## R62 attachment checks',diagnostic_counter[0],mode,aim,i,flush=True)
""")
replace_once('return dict(diagonal=diagonal,mode=', 'return dict(attachments=attachments,diagonal=diagonal,mode=')
replace_once("checks=[];frames={}\n", """
guard_regression=attachment_guard.reject_injected_movement(lance,(rig.matrix_world@rig.pose.bones['spine_03'].matrix)@rel)
(H/'attachment_regression.json').write_text(json.dumps(guard_regression,indent=2))
diagnostic_counter=[0]
checks=[];frames={}
""")
replace_once('targets=[shield,',"targets=[g['horse_mesh'],x['patch']]+[ob for ob in bpy.context.scene.objects if ob.type=='MESH' and not ob.hide_render and 'Quarter_Armor' in ob.name]+[shield,")
replace_once('Mameluke_R61_Lance_Under_Shield.blend','Mameluke_R62_Diagonal_Lance_Under_Shield.blend')
assert code.count('r61_loadout')==6,code.count('r61_loadout')
code=code.replace('r61_loadout','r62_loadout').replace('## R61','## R62').replace('R61 lance variant:', 'R62 lance variant:')
env={'__file__':str(H/'review.py'),'__name__':'mameluke_r62_complete_review','diagonal_mount':diagonal_mount,'attachment_guard':attachment_guard}
(H/'adapter.json').write_text(json.dumps(dict(source=str(source),sha256=hashlib.sha256(source.read_bytes()).hexdigest(),operation='Unique-marker replacement: shield-frame 45-degree mount + diagonal guard + actual horse/barding contact observations. Exact same whole-pose source and render sequence.',compiled_source_sha256=hashlib.sha256(code.encode()).hexdigest()),indent=2))
exec(compile(code,str(H/'review.py'),'exec'),env)
