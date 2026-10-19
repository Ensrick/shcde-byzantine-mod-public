"""Offline exact-installed DDS transform builder. Never writes to the game.

Prepare compiles reviewed helpers/templates against public compile-only copies of the
frozen providers. Build additionally requires the real converter mapping and runs
the strict transform, exact scope, deterministic repeat and negative controls.
"""
import argparse, hashlib, json, pathlib, shutil, subprocess, sys
sys.dont_write_bytecode=True
from asset_gate import validate as validate_assets

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0,str(HERE.parent/'release'))
from capture_stack import canonical, validate_context
import transaction as release_guard
PROVIDERS = {
    'ByzantinePreview': ('0.1.12', '0.1.14'),
    'ByzantineUnits': ('0.1.71', '0.1.72'),
    'ByzantineBorderRiderActions': ('0.1.1', '0.1.3'),
    'ByzantineIconBearerController': ('0.1.8', '0.1.10'),
    'ByzantineTeamHeraldry': ('0.1.0.0', '0.1.3.0'),
}
BASELINE_HASH = '43343f686598ff6fa44f3c2792f3aeeabfcef693c870054467255f0d95a43064'
BODY_NAMES = {
    'ByzantinePreview': {'HopliteAppearanceArt::Size':'AppearanceSize','PreviewArtLoader::PngSize':'PrivateAtlasSize','PreviewArtLoader::LoadTexture':'PrivateAtlasTexture','DeferredArt::LoadTexture':'DeferredTexture','DemandLoader::ReadPage':'ReadPage'},
    'ByzantineUnits': {'AtlasManifest::PngSize':'AtlasSize','UnitArtLoader::LoadTexture':'AtlasTexture','DeferredArt::LoadTexture':'DeferredTexture','DemandLoader::ReadPage':'ReadPage'},
    'ByzantineBorderRiderActions': {'AssetContract::Size':'PageSize','ArtBank::Texture':'PageTexture'},
    'ByzantineIconBearerController': {'AttackArt::Texture':'PageTexture'},
    'ByzantineTeamHeraldry': {'SpriteArtwork::White':'White','StandingPreview::Texture':'StandingTexture'},
}

def sha(path):
    with path.open('rb') as f:
        h=hashlib.sha256()
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')

def run(command,log,cwd=None):
    result=subprocess.run([str(x) for x in command],cwd=REPO if cwd is None else cwd,capture_output=True,text=True)
    log.parent.mkdir(parents=True,exist_ok=True);log.write_text(result.stdout+result.stderr,encoding='utf-8')
    if result.returncode:
        write(log.with_suffix('.failure.json'),{'command':[str(x) for x in command],'exit':result.returncode,'sourceHashes':source_hashes()})
        raise RuntimeError(f'Command failed ({result.returncode}); preserved {log}')

def offline_build(args, project, work, properties, log, out):
    """Build only from the explicitly frozen offline cache and capture real Csc."""
    work.mkdir(parents=True,exist_ok=True)
    capture=work/'compile-capture'
    capture.mkdir(exist_ok=False)
    common=[
        '-p:ImportDirectoryBuildProps=false','-p:ImportDirectoryBuildTargets=false',
        '-p:UseSharedCompilation=false','-p:BuildInParallel=false','-p:TreatWarningsAsErrors=true',
        '-p:NuGetAudit=false','-p:RestoreFallbackFolders=',
        '-p:RestoreUseStaticGraphEvaluation=false',*properties]
    run([args.dotnet_host,'restore',project,'--disable-parallel','--no-cache',
         '--configfile',args.offline_config,'--packages',args.nuget_packages,*common],
        work/'restore.log',cwd=out)
    run([args.dotnet_host,'build',project,'-c','Release','--nologo','-v','q',
         '--no-restore','--disable-build-servers','-m:1','-nr:false',*common,
         '-p:CustomAfterMicrosoftCSharpTargets='+str(HERE.parent/'fixtures/CaptureFixtureCompilerInputs.targets'),
         '-p:ProvideCommandLineArgs=true','-p:SkipCompilerExecution=false',
         '-p:FixtureWork='+work.as_posix(),'-p:FixtureCaptureRoot='+capture.as_posix()],log,cwd=out)
    for name in ('files.b64','args.b64'):
        sidecar=capture/name
        if not sidecar.is_file() or not 0<sidecar.stat().st_size<=2*1024*1024:
            raise RuntimeError('Actual bounded Csc source/argument capture is required')



def trusted_preview_registrations(contract):
    """Validate immutable Preview transport identities; never inspect payload files."""
    import re
    if contract.get('schema') != 'troop_dds_conversion/1' or contract.get('complete') is not True:
        raise ValueError('Complete accepted DDS contract required for Preview identities')
    prefix='BepInEx/plugins/ByzantinePreview/'
    rows=[];seen=set();pairs={}
    for page in contract.get('files',[]):
        target=page.get('target','')
        if not target.startswith(prefix):continue
        relative=target[len(prefix):]
        if (not relative.startswith('units/') or '\\' in relative or ':' in relative or
                any(part in ('','.','..') for part in relative.split('/')) or
                not re.fullmatch(r'page[0-9]+(?:_m)?[.]dds',relative.rsplit('/',1)[-1])):
            raise ValueError('Noncanonical Preview identity path')
        key=relative.casefold()
        if key in seen:raise ValueError('Duplicate Preview identity path')
        seen.add(key)
        role='mask' if relative.endswith('_m.dds') else 'colour'
        digest=page.get('newSHA256','');width=page.get('width');height=page.get('height')
        if (page.get('role')!=role or not re.fullmatch('[0-9a-fA-F]{64}',digest) or
                type(width) is not int or type(height) is not int or not 0<width<=16384 or not 0<height<=16384):
            raise ValueError('Invalid Preview identity role/hash/dimensions')
        dds=page.get('dds',{})
        if dds.get('width')!=width or dds.get('height')!=height or dds.get('mipLevels')!=1:
            raise ValueError('Preview DDS identity/header dimensions disagree')
        rows.append((relative,role,digest.lower(),width,height))
        partner=relative.replace('_m.dds','.dds')
        pairs.setdefault(partner,{})[role]=(width,height)
    if len(rows)!=324 or len(pairs)!=162 or any(set(pair)!= {'colour','mask'} or pair['colour']!=pair['mask'] for pair in pairs.values()):
        raise ValueError('Exactly324 complete frozen Preview colour/mask identities required')
    return sorted(rows)

def generate_preview_trusted_index(contract,path,*,code_only=False):
    if code_only:
        if contract.get('schema')!='troop_dds_prepare_contract/1' or contract.get('deployable') is not False:
            raise ValueError('Nondeployable prepare/check contract required for Preview preparation stub')
        rows=[]
        source=('// Nondeployable prepare/check stub. No transport identities; never usable at runtime.\n'
            'using System;\n'
            'namespace ByzantineTroopDds { internal static class TrustedPageIndexData {\n'
            ' internal static string OwnerRoot() { throw new InvalidOperationException("Nondeployable Preview preparation data cannot load assets."); }\n'
            ' internal static string[] Rows() { throw new InvalidOperationException("Nondeployable Preview preparation data cannot load assets."); }\n'
            '} }\n')
    else:
        rows=trusted_preview_registrations(contract)
        literals=',\n'.join('                '+json.dumps('\t'.join(map(str,row))) for row in rows)
        source=('// Generated only from the exact recipe-bound accepted DDS contract. No payload reads.\n'
            'using System; using System.IO; using System.Reflection;\n'
            'namespace ByzantineTroopDds { internal static class TrustedPageIndexData {\n'
            ' internal static string OwnerRoot() { return Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location); }\n'
            ' internal static string[] Rows() { return new string[] {\n'+literals+'\n }; }\n} }\n')
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(source,encoding='utf-8')
    return rows

def source_hashes():
    return {p: sha(REPO / p) for p in sorted(release_guard.loader_source_paths())}

def source_build_package(args, out, stack, dependencies, original_binding, installation_binding):
    if (args.mapping is None or args.source_build_evidence is None or args.source_build_evidence_sha is None
            or args.repo is None or args.source_commit is None or out.exists()):
        raise RuntimeError('Fresh source-build output and explicit actual proof/repository/commit required')
    if not release_guard.re.fullmatch('[0-9a-f]{40}', args.source_commit):
        raise RuntimeError('Exact committed owning-source identity required')
    evidence_path = canonical(args.source_build_evidence)
    if sha(evidence_path) != args.source_build_evidence_sha:
        raise RuntimeError('Actual source-build evidence manifest differs')
    evidence = release_guard.source_build_pinned_json(evidence_path, args.source_build_evidence_sha)
    if evidence.get('schema') not in ('troop_dds_source_build_evidence/1', 'troop_dds_source_build_evidence/2') or evidence.get('sourceCommit') != args.source_commit:
        raise RuntimeError('Explicit actual owning-source build evidence required')
    compiler = release_guard.source_build_document(evidence_path.parent, evidence['compilerBuilds'])
    recipe = release_guard.source_build_document(evidence_path.parent, compiler['sourceRecipe'])
    paths = release_guard.loader_source_paths('owning-source', recipe)
    bindings = {}
    for relative in sorted(paths):
        exported = (REPO / relative).read_bytes()
        blob = subprocess.check_output(['git', '-C', str(args.repo), 'show', args.source_commit + ':' + relative])
        binary = relative in set(recipe.get('binarySources', []))
        if (blob != exported if binary else blob.replace(b'\r\n', b'\n') != exported.replace(b'\r\n', b'\n')):
            raise RuntimeError('Actual compiler source is not the declared committed export')
        bindings[relative] = {'blobSHA256': hashlib.sha256(blob).hexdigest(), 'exportSHA256': sha(REPO / relative)}
    candidate = 'candidateStackContext' in compiler
    candidate_path = getattr(args, 'candidate_stack_context', None)
    candidate_sha = getattr(args, 'candidate_stack_sha', None)
    if (candidate_path is None) != (candidate_sha is None):
        raise RuntimeError('Candidate stack context and SHA must be supplied together')
    if candidate != (candidate_path is not None):
        raise RuntimeError('Candidate compiler evidence requires exact explicit offline context selection')
    expected_evidence = 'troop_dds_source_build_evidence/2' if candidate else 'troop_dds_source_build_evidence/1'
    if evidence['schema'] != expected_evidence:
        raise RuntimeError('Source-build evidence/context profiles differ')
    if candidate:
        context_file = release_guard.source_build_file(evidence_path.parent, compiler['candidateStackContext'])
        if canonical(candidate_path) != canonical(context_file) or candidate_sha != compiler['candidateStackContext']['sha256']:
            raise RuntimeError('Explicit candidate context path/SHA differs from inventoried compiler proof')
        dependencies, _ = release_guard.source_candidate_stack_context(evidence_path.parent,
            compiler['candidateStackContext'], original_binding, installation_binding, recipe, bindings)
    mapping = release_guard.source_build_pinned_json(args.mapping, sha(args.mapping))
    if mapping.get('schema') != 'troop_dds_conversion/1' or mapping.get('complete') is not True:
        raise RuntimeError('Accepted complete physical mapping required')
    asset_binding = validate_assets(canonical(args.mapping), canonical(args.baseline), HERE.parent / 'design')
    receipt = dict(compiler)
    receipt.update(schema=('troop_dds_source_build_candidate_release/2' if candidate else 'troop_dds_source_build_release/1'),
                   mode='source-build', deployable=not candidate,
                   artifacts=evidence['artifacts'], compilerBuilds=evidence['compilerBuilds'], qa=evidence['qa'],
                   loaderBuildKind='owning-source',
                   sourceCommit=args.source_commit, baselineIndexSHA256=original_binding['indexSHA256'],
                   originalArtBaseline=original_binding, installationStackBaseline=installation_binding,
                   assetContractSHA256=sha(args.mapping),
                   sourceHashes={p: bindings[p]['exportSHA256'] for p in sorted(paths)},
                   authorAcceptance='PENDING')
    if candidate:
        receipt.update(contextKind='offline-source-build-candidate', installed=False,
                       gameWrites=False, liveAcceptance=False)
    release_guard.source_build_evidence(evidence_path.parent, receipt, dependencies, sha(args.mapping), bindings, allow_candidate=candidate)
    if any(item['source'].casefold() in ('receipt.json', 'asset-binding.json') for item in receipt['artifacts']):
        raise RuntimeError('Producer receipt/asset binding cannot be imported artifacts')
    out.mkdir(parents=True, exist_ok=False)
    for item in receipt['artifacts']:
        source = release_guard.source_build_file(evidence_path.parent, item)
        destination = release_guard.secure(out, item['source'])
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
        release_guard.source_build_file(out, item)
    write(out / 'asset-binding.json', asset_binding)
    release_guard.source_build_evidence(out, receipt, dependencies, sha(args.mapping), bindings, allow_candidate=candidate)
    validate_context(canonical(args.baseline), args.installation_stack_baseline, args.installation_stack_sha)
    if sha(evidence_path) != args.source_build_evidence_sha or any(sha(REPO / p) != bindings[p]['exportSHA256'] for p in paths):
        raise RuntimeError('Source-build inputs changed at final closure')
    release_guard.source_build_evidence(evidence_path.parent, receipt, dependencies, sha(args.mapping), bindings, allow_candidate=candidate)
    write(out / 'receipt.json', receipt)


def main():
    if not __debug__:raise RuntimeError('Optimized Python is forbidden for release gates')
    ap=argparse.ArgumentParser();ap.add_argument('mode',choices=['prepare','check','build','source-build']);ap.add_argument('--baseline',type=pathlib.Path,required=True);ap.add_argument('--out',type=pathlib.Path,required=True);ap.add_argument('--mapping',type=pathlib.Path)
    ap.add_argument('--installation-stack-baseline',type=pathlib.Path);ap.add_argument('--installation-stack-sha')
    ap.add_argument('--candidate-stack-context',type=pathlib.Path);ap.add_argument('--candidate-stack-sha')
    ap.add_argument('--source-build-evidence',type=pathlib.Path);ap.add_argument('--source-build-evidence-sha')
    ap.add_argument('--repo',type=pathlib.Path);ap.add_argument('--source-commit')
    ap.add_argument('--dotnet-host',type=pathlib.Path);ap.add_argument('--offline-config',type=pathlib.Path)
    ap.add_argument('--nuget-packages',type=pathlib.Path);ap.add_argument('--sdk-version');ap.add_argument('--runtime-version')
    args=ap.parse_args();baseline=canonical(args.baseline.absolute());out=canonical(args.out.absolute())
    if (args.candidate_stack_context is None) != (args.candidate_stack_sha is None):
        raise RuntimeError('Candidate context/SHA must be supplied together')
    if args.candidate_stack_context is not None and args.mode != 'source-build':
        raise RuntimeError('Candidate stack is admitted only for offline source-build')
    assert (args.installation_stack_baseline is None)==(args.installation_stack_sha is None),'Current stack root and SHA must be explicitly supplied together'
    assert sha(baseline/'index.json')==BASELINE_HASH,'Frozen baseline index differs'
    # The committed source may be an export checkout; the immutable baseline's
    # sibling transform workspace is the explicitly assigned output location.
    assert baseline.name=='baseline' and baseline.parent.name=='bc7-dds-20261012'
    assert out.is_relative_to(baseline.parent/'transform'),'Output outside owned private transform root'
    assert not out.is_relative_to(HERE),'Generated outputs cannot become source inputs'
    index=json.loads((baseline/'index.json').read_text());assert index['complete'] and index['schema']=='troop_dds_baseline/1'
    stack,dependencies,source_context=validate_context(baseline,args.installation_stack_baseline,args.installation_stack_sha)
    original_binding={'path':str(baseline),'indexSHA256':BASELINE_HASH,'schema':'troop_dds_baseline/1'}
    installation_binding={'path':source_context['installationStackBaseline'],'indexSHA256':source_context['installationStackBaselineIndexSHA256'],'schema':source_context['installationStackBaselineSchema']}
    if args.mode == 'source-build':
        source_build_package(args, out, stack, dependencies, original_binding, installation_binding)
        return
    if any(x is not None for x in (args.source_build_evidence, args.source_build_evidence_sha, args.repo, args.source_commit)):
        raise RuntimeError('Source-build arguments mixed with legacy transform mode')
    if any(value is None for value in (args.dotnet_host,args.offline_config,args.nuget_packages,args.sdk_version,args.runtime_version)):
        raise RuntimeError('Explicit dotnet host, offline config/cache, SDK and runtime versions are required')
    args.dotnet_host=canonical(args.dotnet_host.absolute());args.offline_config=canonical(args.offline_config.absolute())
    args.nuget_packages=canonical(args.nuget_packages.absolute())
    if not args.dotnet_host.is_file() or not args.offline_config.is_file() or not args.nuget_packages.is_dir():
        raise RuntimeError('Declared offline build prerequisites are missing')
    if not all(release_guard.re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+',value) for value in (args.sdk_version,args.runtime_version)):
        raise RuntimeError('Exact stable SDK/runtime versions are required')
    if out.exists():raise RuntimeError('Fresh owned transform output is required')
    out.mkdir(parents=True,exist_ok=False)
    write(out/'global.json',{'sdk':{'version':args.sdk_version,'rollForward':'disable','allowPrerelease':False}})
    managed=next(stack.glob('*_Data/Managed'))
    tool=out/'tool/TroopDdsTransform.dll'
    offline_build(args,HERE/'Tool.csproj',out/'tool',[
        f'-p:BaseIntermediateOutputPath={out}/tool-obj/',f'-p:MSBuildProjectExtensionsPath={out}/tool-obj/',
        f'-p:OutputPath={out}/tool/','-p:AppendTargetFrameworkToOutputPath=false',
        '-p:RuntimeFrameworkVersion='+args.runtime_version,'-p:TargetLatestRuntimePatch=true'],out/'tool-build.log',out)
    contract={'schema':'troop_dds_prepare_contract/1','baselineIndexSHA256':BASELINE_HASH,'originalArtBaseline':original_binding,'installationStackBaseline':installation_binding,'deployable':False,'sourceHashes':source_hashes()}
    if args.mode=='build':
        assert args.mapping is not None,'Real converted asset mapping required'
        contract=json.loads(args.mapping.read_text());assert contract['schema']=='troop_dds_conversion/1'
        write(out/'asset-binding.json',validate_assets(args.mapping.resolve(),baseline,HERE.parent/'design'))
    write(out/'asset-contract.json',contract)
    receipts=[]
    for provider,(old,new) in PROVIDERS.items():
        target=next(n for n in dependencies if n.endswith('/'+provider+'.dll'))
        before=stack/target;work=out/provider;work.mkdir(parents=True,exist_ok=True)
        audit=work/'audit.json';run([args.dotnet_host,tool,'audit',stack,before,audit],work/'audit.log',cwd=out);data=json.loads(audit.read_text())
        recipe={'schema':'troop_dds_transform/1','provider':provider,'beforeSHA256':dependencies[target],'beforeVersion':old,'afterVersion':new,'target':target,'versionKind':'library' if provider=='ByzantineTeamHeraldry' else 'plugin','addSeReference':provider=='ByzantineTeamHeraldry','helperSHA256':'','helperAssemblyName':'ByzantineTroopDds.Helpers','dependencies':dependencies,'assetContractPath':'asset-contract.json','assetContractSHA256':sha(out/'asset-contract.json'),'assetContractSchema':contract['schema'],'edits':[],'bodies':[]}
        recipe.update(originalArtBaselinePath=str(baseline),originalArtBaselineIndexSHA256=BASELINE_HASH,installationStackBaselinePath=source_context['installationStackBaseline'],installationStackBaselineIndexSHA256=source_context['installationStackBaselineIndexSHA256'],installationStackBaselineSchema=source_context['installationStackBaselineSchema'])
        # Exact audit recommendations are validated independently by the transform;
        # no loaded flag supplies a true startup/time context.
        diagnostics=data['recommendedArtDiagnostics'];bootstraps=data['recommendedArtBootstraps'];notices=data['recommendedArtNoticeBodies']
        assert all(not row['Ready'] for row in bootstraps),'Unproven tick readiness forbidden'
        versions=[row['arguments'][0] for row in data['assemblyVersionAttributes']
                  if row['type']=='System.Reflection.AssemblyInformationalVersionAttribute']
        assert len(versions)==1,'Captured provider informational-version identity must be unique'
        recipe.update(artEvidenceIntegration=True,addBepInExReference=provider=='ByzantineTeamHeraldry',
                      beforeInformationalVersion=versions[0],
                      afterInformationalVersion=('0.1.3' if provider=='ByzantineTeamHeraldry' else new)+'+troop-dds-20261012',
                      artDiagnostics=diagnostics,artBootstraps=bootstraps)
        notice_bodies={row['method']:row for row in notices}
        assert len(notice_bodies)==len(notices),'Duplicate art notice body recommendation'
        for m in data['methods']:
            notice=notice_bodies.get(m['method'])
            if notice:
                assert notice['token']==m['token'] and notice['beforeBodySHA256']==m['bodySHA256'],'Notice original body differs'
            match=notice['templateName'] if notice else next((value for key,value in BODY_NAMES[provider].items() if key+'(' in m['method']),None)
            if match:
                # Completed from compiler audit after building this exact template.
                recipe['bodies'].append({'method':m['method'],'token':m['token'],'beforeBodySHA256':m['bodySHA256'],'templateName':match,'templateMethod':''});continue
            factory_methods={
                'System.String ByzantineTeamHeraldry.SpriteArtwork::Hash(System.Byte[])':100663301,
                'System.String ByzantineTeamHeraldry.StandingPreview::Hash(System.Byte[])':100663312,
            }
            if provider=='ByzantineTeamHeraldry' and m['method'] in factory_methods:
                calls=[i for i in m['instructions'] if i['opCode']=='call' and i['operand']=='System.Security.Cryptography.SHA256 System.Security.Cryptography.SHA256::Create()']
                assert m['token']==factory_methods[m['method']] and m['bodySHA256']=='5a7911f08593ca69046a21371a46d156958757b96edaa7a49cf61085697e2109' and len(calls)==1 and calls[0]['index']==0 and calls[0]['offset']==0,'Exact original Heraldry fingerprint factory differs'
                i=calls[0]
                recipe['edits'].append(dict(method=m['method'],token=m['token'],index=i['index'],offset=i['offset'],opCode=i['opCode'],before=i['operand'],kind='call',after='System.Security.Cryptography.SHA256 ByzantineStartupHash.FastHash::Create()'))
            for i in m['instructions']:
                if i['opCode']=='ldstr' and '.png' in i['operand']:
                    recipe['edits'].append(dict(method=m['method'],token=m['token'],index=i['index'],offset=i['offset'],opCode=i['opCode'],before=i['operand'],kind='string',after=i['operand'].replace('.png','.dds')))
                elif provider=='ByzantinePreview' and 'HopliteAppearanceArt::Preflight(' in m['method'] and i['operand']=='System.Byte[] ByzantineStartupHash.HeaderOnly::Read(System.String)':
                    recipe['edits'].append(dict(method=m['method'],token=m['token'],index=i['index'],offset=i['offset'],opCode=i['opCode'],before=i['operand'],kind='call',after='System.Byte[] ByzantineTroopDds.DdsHeader::ReadPrefix(System.String)'))
                # The isolated metadata Console block and capped Ready/Failure
                # notices are replaced by owner-channel diagnostics. Their old
                # labels therefore have no remaining operand-edit target.
        if provider=='ByzantineTeamHeraldry':
            factories=[e for e in recipe['edits'] if e['after']=='System.Security.Cryptography.SHA256 ByzantineStartupHash.FastHash::Create()']
            assert len(factories)==2 and {e['method'] for e in factories}==set(factory_methods),'Both exact Heraldry fingerprint edits required'
        recipepath=out/(provider+'.recipe.json');write(recipepath,recipe)
        public=work/'public-ref'/before.name
        run([args.dotnet_host,tool,'ref',stack,before,public,recipepath],work/'public-ref.log',cwd=out)
        if provider=='ByzantinePreview':generate_preview_trusted_index(contract,work/'helper/TrustedPageIndexData.g.cs',code_only=args.mode in ('prepare','check'))
        offline_build(args,HERE/'Templates.csproj',work/'helper',[f'-p:HelperWork={work}/helper',f'-p:StackPath={stack}',f'-p:ManagedPath={managed}',f'-p:PublicReference={public}',f'-p:Provider={provider}'],work/'helper-build.log',out)
        helper=work/'helper/bin/ByzantineTroopDds.Helpers.dll';recipe['helperSHA256']=sha(helper)
        # Template signatures are deterministic source contracts, not inferred runtime behavior.
        for body in recipe['bodies']:
            name=body.pop('templateName');method=body['method'];ret,rest=method.split(' ',1);params=rest.split('(',1)[1][:-1]
            if provider=='ByzantineIconBearerController':params='ByzantineIconBearer.AttackArt,'+params
            body['templateMethod']=ret+' ByzantineTroopDdsTemplates.Templates::'+name+'('+params+')'
        write(recipepath,recipe)
        if args.mode!='prepare':
            candidate=work/'candidate'/before.name;scope=work/'scope.json'
            run([args.dotnet_host,tool,'patch',stack,before,candidate,helper,recipepath,scope],work/'patch.log',cwd=out)
            repeat=work/'repeat'/before.name
            run([args.dotnet_host,tool,'patch',stack,before,repeat,helper,recipepath,work/'repeat-scope.json'],work/'repeat.log',cwd=out);assert sha(candidate)==sha(repeat),'Non-deterministic output'
            run([args.dotnet_host,tool,'test',stack,before,candidate,helper,recipepath,scope],work/'negative-controls.log',cwd=out)
            receipts.append({'target':target,'beforeSHA256':sha(before),'afterSHA256':sha(candidate),'recipeSHA256':sha(recipepath),'helperSHA256':sha(helper),'scopeSHA256':sha(scope)})
        print(provider,'prepared' if args.mode=='prepare' else 'verified',flush=True)
    validate_context(baseline,args.installation_stack_baseline,args.installation_stack_sha)
    write(out/'receipt.json',{'schema':'troop_dds_transform_release/1','mode':args.mode,'deployable':args.mode=='build','baselineIndexSHA256':BASELINE_HASH,'originalArtBaseline':original_binding,'installationStackBaseline':installation_binding,'assetContractSHA256':sha(out/'asset-contract.json'),'sourceHashes':source_hashes(),'providers':receipts,'authorAcceptance':'PENDING'})

if __name__=='__main__':main()
