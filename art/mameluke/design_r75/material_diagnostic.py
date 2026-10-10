from pathlib import Path
import json,sys,ast
import bpy
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');I=json.loads((H/'intake.json').read_text());red=json.loads((H/'material_retention_red.json').read_text());names=red['missing_original_materials'];p=R/'art/cataphract/candidates/rear_trim_r7/common.py';text=p.read_text();node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name=='material_hash');env={'digest':lambda v:v};exec(compile(ast.get_source_segment(text,node),str(p),'exec'),env);signature=env['material_hash']
bpy.ops.wm.open_mainfile(filepath=I['sources']['approved_idle']['scene']);before={n:signature(bpy.data.materials[n]) for n in names};users={n:bpy.data.materials[n].users for n in names}
bpy.ops.wm.open_mainfile(filepath=red['failed_native_scene'])
with bpy.data.libraries.load(I['sources']['approved_idle']['scene'],link=False) as (src,dst):dst.materials=list(names)
after={m.name:signature(m) for m in dst.materials};diff={}
def compare(a,b,path=''):
 if isinstance(a,dict) and isinstance(b,dict):return sum([compare(a[k],b.get(k),path+'/'+k) for k in a],[])
 if isinstance(a,list) and isinstance(b,list):return sum([compare(x,y,path+'/'+str(j)) for j,(x,y) in enumerate(zip(a,b))],[])+([] if len(a)==len(b) else [{'path':path,'lengths':[len(a),len(b)]}])
 return [] if a==b else [{'path':path,'before':a,'after':b}]
for n in names:diff[n]=compare(before[n],after[n]);print('## material import semantic difference',n,str(diff[n])[:1800],flush=True)
(H/'material_import_diagnostic.json').write_text(json.dumps({'source_original_users':users,'actual_fields_differing':diff,'before':before,'after':after,'installed':False},indent=2),encoding='utf-8')
