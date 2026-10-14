"""Freeze all source inputs and prepare an isolated exact-production-state harness."""
from pathlib import Path
import json,hashlib,shutil
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';W.mkdir(exist_ok=True)
read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
current=read(H.parent/'shield_packages_r100/catalog.json');old=read(R/'art/cataphract/shields/catalog.json');catalog=[]
for v in current['entries']:catalog.append({'key':v['key'],'library':v['library'],'sha256':v['sha256'],'kind':'current','source':v})
for v in old['entries']:
 if v['shape']=='long_kite':catalog.append({'key':v['key'],'library':v['library'],'sha256':v['library_sha256'],'kind':'retained_triangle','source':v})
assert len(catalog)==23
for v in catalog:assert sha(R/v['library'])==v['sha256'],v['key']
actor=read(H.parent/'wrist_connection_r111/scene_receipt.json');assert sha(R/actor['scene'])==actor['scene_sha256']
palette=read(R/'art/sentinel/review/team_depth_r65/native_palette.json')
sources=[R/'art/cataphract/shields/VARIANT_RULES.md',H.parent/'shield_packages_r100/catalog.json',H.parent/'shield_packages_r100/load.py',
 H.parent/'shield_masks_r101/adapter.py',R/'art/cataphract/shields/catalog.json',R/'art/sentinel/review/team_depth_r65/native_palette.json',
 R/'runtime/shared/CataphractVariantState.cs',R/'runtime/shared/HorseCoatState.cs',R/'runtime/shared/checks/Program.cs',R/'runtime/shared/checks/HorseCoatChecks.csproj']
case={'request':'Every shield in every native team color; lamellar and scale in normal/fire-gilded finishes; review actual and planned appearance selection.',
 'actor':actor,'shields':catalog,'inputs':{p.relative_to(R).as_posix():sha(p) for p in sources},'palette':palette,
 'protected':'Original current actor/rig/fists/wrist, all UVs/geometry/weights/actions/materials/cloth. Temporary render-copy tint/mask/material/visibility only; no saved scene/source changes.',
 'status':'IN PROGRESS, static native review only; no export/install/author acceptance.'}
(H/'case.json').write_text(json.dumps(case,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
runner=(H.parent/'lance_walk_r112/run.ps1').read_text().replace('lance_walk_r112','variant_palette_r113').replace('R112','R113')
(H/'run.ps1').write_text(runner,encoding='utf8')
test=W/'variant_harness';test.mkdir(exist_ok=True)
for name in ['CataphractVariantState.cs','HorseCoatState.cs']:shutil.copyfile(R/'runtime/shared'/name,test/name)
shutil.copyfile(R/'runtime/shared/checks/Program.cs',test/'OriginalChecks.cs')
# Actual production sources, isolated build/output. No plugin/BepInEx/API dependency.
(test/'VariantReview.csproj').write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net9.0</TargetFramework><EnableDefaultCompileItems>false</EnableDefaultCompileItems><TreatWarningsAsErrors>true</TreatWarningsAsErrors></PropertyGroup><ItemGroup><Compile Include="CataphractVariantState.cs"/><Compile Include="HorseCoatState.cs"/><Compile Include="Program.cs"/></ItemGroup></Project>\n')
original=(test/'OriginalChecks.cs').read_text()
trace='''
var reviewState = new CataphractVariantState(new Random(1701));
var reviewRows = Enumerable.Range(1,56).Select(n => new { recruit=n, appearance=reviewState.Assign(n,1) }).Select(x => new { x.recruit, coat=x.appearance.Coat.ToString(), weapon=x.appearance.Weapon.ToString(), finish=x.appearance.Lamellar.ToString(), card=x.appearance.Card }).ToArray();
System.IO.File.WriteAllText(args[0], System.Text.Json.JsonSerializer.Serialize(reviewRows,new System.Text.Json.JsonSerializerOptions {WriteIndented=true}));
Console.WriteLine("Exact-production-state56-recruit review trace exported.");
'''
(test/'Program.cs').write_text(original+trace,encoding='utf8')
print('R113 frozen23 shield libraries/current actor/palette; isolated exact-source harness prepared.')
