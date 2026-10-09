"""Original safe cape clock, gentler drag correction; independent livelier banners."""
import hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
src=ROOT/'art/icon_bearer/review/varangian_cut_settle_r7/bake_cape_r11.py'
assert hashlib.sha256(src.read_bytes()).hexdigest()=='cdef52b93c278ca0a5a4114a4642a4d39d05ad012fe86b73a8651bd57dfb3fd6'
sys.dont_write_bytecode=True;sys.path.insert(0,str(src.parent));sys.path.insert(0,str(HERE))
code=src.read_text()
def replace(old,new):
    global code
    assert code.count(old)==1,(old,code.count(old));code=code.replace(old,new)
replace("SOURCE=Path('D:/CodexArtReviews/icon_bearer_varangian_cut_settle_r10/icon_bearer_varangian_cut_settle_r10_LOCAL.blend')","SOURCE=Path('D:/CodexArtReviews/icon_bearer_varangian_cut_settle_r11/icon_bearer_varangian_cut_settle_r11_LOCAL.blend')")
replace("OUT=Path('D:/CodexArtReviews/icon_bearer_varangian_cut_settle_r11')","OUT=Path('D:/CodexArtReviews/icon_bearer_varangian_cut_response_r15')")
replace('shutil.copy2(SOURCE,INPUT);shutil.copytree(source_cache,cache_dir)','shutil.copy2(SOURCE,INPUT);cache_dir.mkdir() # Every old Cloth is disabled; cape will be fresh, banners frozen and copied selectively.')
code=code.replace('IB_Cut_Settle_R11_','IB_Cut_Response_R15_')
replace("revision='11'","revision='15'")
begin=code.index('cape=src.copy();cape.data=src.data.copy();')
end=code.index('assert cm.settings.mass==sm.settings.mass',begin)
code=code[:begin]+'''cape=bpy.data.objects.new('IB_Cut_Response_R15_Cape',src.data.copy())
sc.collection.objects.link(cape);cape.matrix_world=src.matrix_world.copy()
for key in src.keys():
    if key!='_RNA_UI':cape[key]=src[key]
assert src.parent is None and len(cape.data.vertices)==3965
for oldmod in src.modifiers:
    mod=cape.modifiers.new(oldmod.name,oldmod.type)
    if oldmod.type=='CLOTH':
        cm=mod;copy_settings(oldmod.settings,cm.settings);copy_settings(oldmod.settings.effector_weights,cm.settings.effector_weights);copy_settings(oldmod.collision_settings,cm.collision_settings)
        cm.settings.rest_shape_key=cape.data.shape_keys.key_blocks['Basis']
    else:copy_settings(oldmod,mod)
assert [m.type for m in cape.modifiers]==[m.type for m in src.modifiers]
group=cape.vertex_groups[cm.settings.vertex_group_mass]
assert sum(any(g.group==group.index and g.weight>.99999 for g in v.groups) for v in cape.data.vertices)==195
cape.hide_render=False;cape.hide_viewport=False;cape.hide_set(False)
'''+code[end:]
replace('DAMP=sm.settings.air_damping\nassert DAMP==cm.settings.air_damping==10==cm.settings.bl_rna.properties[\'air_damping\'].hard_max',"DAMP=7.\nassert sm.settings.air_damping==cm.settings.air_damping==10==cm.settings.bl_rna.properties['air_damping'].hard_max")
replace('wind.extend((f,strength));air.extend((f,DAMP))',"wind.extend((f,strength));air.extend((f,DAMP+(10-DAMP)*smooth((f-fade0)/(fade1-fade0))))")
start=code.index("for r in rep['native_cloths'][1:]:\n    assert len(r['cache_manifest_sha256'])==END")
end=code.index('cm.show_viewport=cm.show_render=True',start)
code=code[:start]+"from attach_livelier_banners import attach_livelier_banners\nattach_livelier_banners(rep,body,cache_dir)\n"+code[end:]
# Append/deduplicate/validate before the expensive simulation begins.
replace("print('## R11 native cape only; wind fades before late recovery'","print('## R15 original cape clock, native drag7 during delivery ->10 in recovery'")
replace("sc.frame_start,sc.frame_end=FIRST,round(LAST);sc.frame_set(FIRST);bpy.context.view_layer.update()", "rep.update(native_cape_fps=30,banner_native_fps=30,effective_delivery_air=7.,cape_settle_drag=[7,10,'effective air7 through source107.1128, smooth rise to10 by115'],cape_field='Original noiseless Wind5 envelope, air7 through delivery, smoothly10 by source115; original slower cape clock.',banner_field='Independent fresh R12 native results aligned by original source phase, no output filtering.',limits=['Original R11 body/cape clock and body checkpoint byte-exact; failed fast-cape R12/R13/R14 trials retained separately.','Native cape drag7 during delivery ->10 for recovery; original native cloth rest,195 sewn pins, mass/stiffness/colliders retained.','Independent R12 banner native coordinates via R14 frozen displays; pendant/print action phase map preserved.','No output projection/filter/forced return, no added standing tail, no export/install or author approval.'])\nsc.frame_start,sc.frame_end=FIRST,round(LAST);sc.frame_set(FIRST);bpy.context.view_layer.update()")
replace("print('## R11 complete'","print('## R15 complete'")
sys.argv=[str(__file__),'--','--source-sha','54f4ddfd6061cd4c763017af6a93b5299cf755d5a4358d06602df0d7cec8f1c0']
exec(compile(code,str(__file__),'exec'),globals())
