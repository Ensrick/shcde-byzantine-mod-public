"""Independent, read-only binding gate for the converter's completed output."""
import hashlib, json, pathlib, struct, types
DESIGN_HASHES={'ASSET_CENSUS.json':'15f53071af04a0dde9b7d093c56aaac936350005d0334ded9a874feb2bb22c23','MANIFEST_REGISTRY_AUDIT.json':'0460922c8678403e9443e0221ab3e6eee7a97de5bf146698ad2f993ab97232e0'}

def sha(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def within(root,name):
    assert not pathlib.Path(name).is_absolute(), 'Rooted asset path'
    path=(root/name).resolve();assert path.is_relative_to(root.resolve()),'Escaping asset path'
    return path

def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))

def _mask_dependency_bytes(path,fingerprint,size):
    with path.open('rb') as stream:raw=stream.read(size+1)
    assert len(raw)==size and hashlib.sha256(raw).hexdigest()==fingerprint,'Canonical mask dependency bytes changed'
    return raw

def canonical_mask_policy(mapping):
    """Authenticate the exact direct-mask helper and current shader proof."""
    fields=('maskPolicy','maskPolicySource','maskShaderProof')
    if not any(name in mapping for name in fields):return None
    assert all(name in mapping for name in fields),'Incomplete canonical mask policy'
    source=pathlib.Path(__file__).resolve().parent.parent/'conversion'/'mask_policy.py'
    source_ref={'source':'runtime/troop-dds-20261012/conversion/mask_policy.py','sha256':'161ba8f3f42b999c1faae6159e06b560911088724f626a3e75036a6b155f7a1a','bytes':5217}
    assert mapping['maskPolicySource']==source_ref,'Canonical mask policy source differs'
    source_raw=_mask_dependency_bytes(source,source_ref['sha256'],source_ref['bytes'])
    helper=types.ModuleType('_troop_dds_transform_mask_policy');helper.__file__=str(source)
    exec(compile(source_raw,str(source),'exec'),helper.__dict__)
    binding={'policy':mapping['maskPolicy'],'policySource':mapping['maskPolicySource'],'shaderProof':mapping['maskShaderProof']}
    helper.require_policy(binding)
    proof_ref=binding['shaderProof']
    assert set(proof_ref)=={'path','sha256','bytes'} and isinstance(proof_ref['path'],str),'Malformed canonical shader proof reference'
    proof=pathlib.Path(proof_ref['path'])
    assert proof.is_absolute(),'Canonical shader proof must name its original absolute path'
    proof_raw=_mask_dependency_bytes(proof,helper.SHADER_PROOF_SHA256,4047)
    assert helper.shader_policy(proof)==binding,'Canonical shader proof binding differs'
    context={'helper':helper,'binding':binding,'source':source,'sourceRaw':source_raw,'proof':proof,'proofRaw':proof_raw}
    canonical_mask_bookend(context)
    return context

def validate_mask_policy_row(row,format_,context):
    """Select the explicit canonical route; legacy mask controls remain separate."""
    if row['role']!='mask' or context is None:
        assert row.get('maskEncoding') is None,'Mask encoding requires an explicit canonical mask policy and mask role'
        return False
    assert format_==row['format']=='BC7_UNORM','Canonical mask must use BC7'
    assert 'codecException' not in row and 'corpusRepair' not in row,'Canonical mask cannot claim legacy codec or repair controls'
    context['helper'].require_policy(context['binding'])
    context['helper'].require_encoding(row,context['binding'])
    return True

def canonical_mask_bookend(context):
    if context is None:return
    source_ref=context['binding']['policySource'];proof_ref=context['binding']['shaderProof']
    assert _mask_dependency_bytes(context['source'],source_ref['sha256'],source_ref['bytes'])==context['sourceRaw'],'Canonical mask policy changed during asset binding'
    assert _mask_dependency_bytes(context['proof'],proof_ref['sha256'],proof_ref['bytes'])==context['proofRaw'],'Canonical shader proof changed during asset binding'
def validate_dds_header(header,row,file_bytes):
    """Exact2D DX10 header/payload contract, independently callable by controls."""
    formats={71:('BC1_UNORM',8),77:('BC3_UNORM',16),98:('BC7_UNORM',16)}
    assert len(header)==148 and header[:4]==b'DDS '
    words=struct.unpack('<37I',header)
    assert words[1]==124 and words[19]==32 and words[21]==0x30315844,'DX10 DDS header required'
    # The official mar2026 writer emits1 in the unused2D depth field. Depth
    # remains forbidden by flags/caps/resourceDimension; accept only0 or1.
    assert words[2]&0x81007==0x81007 and words[2]&~0xa1007==0 and words[6] in (0,1) and words[7] in (0,1)
    assert not any(words[8:19]) and words[20]&4==4 and words[20]&~5==0 and not any(words[22:27])
    assert words[27]==0x1000 and not any(words[28:32]) and words[33]==3 and words[34]==0 and words[35]==1 and words[36] in (0,1,3)
    assert words[32] in formats;format_,block=formats[words[32]]
    assert format_==row['format'] and words[4]==row['width'] and words[3]==row['height']
    payload=(row['width']//4)*(row['height']//4)*block
    assert payload==row['payloadBytes']==words[5] and file_bytes==148+payload,'DDS payload differs'
    return format_,payload

def validate(mapping_path,baseline,design):
    if not __debug__:raise RuntimeError('Optimized Python is forbidden for release gates')
    mapping=read(mapping_path);assert mapping['schema']=='troop_dds_conversion/1' and mapping['complete'] is True
    mask_context=canonical_mask_policy(mapping)
    for name,fingerprint in DESIGN_HASHES.items():assert sha(design/name)==fingerprint,'Exact committed design input changed'
    census=read(design/'ASSET_CENSUS.json');audit=read(design/'MANIFEST_REGISTRY_AUDIT.json')
    rows=mapping['files'];assets={r['path']:r for r in census['assets']}
    assert len(assets)==983 and len(rows)==len(assets)
    assert {r['source']:r['oldSHA256'].lower() for r in rows}=={k:r['sha256'].lower() for k,r in assets.items()},'DDS conversion source set differs from exact census'
    assert len({r['target'] for r in rows})==len(rows),'DDS target collision'
    metadata={r['path']:r['sha256'].lower() for key in ('manifests','hashInventories') for r in audit[key]}
    metadata.update({r['path']:r['sha256'].lower() for r in audit['heraldryRegistries'] if not r['path'].endswith('/standing-frames.tsv')})
    assert len(metadata)==168 and len(mapping['metadata'])==len(metadata)
    assert {r['source']:r['oldSHA256'].lower() for r in mapping['metadata']}==metadata,'Exact metadata migration set differs'
    assert mapping['unchangedFrameTables'] is True and mapping['installed'] is False and mapping['liveAcceptance']=='PENDING'
    assert mapping['quality']['passed'] is True and mapping['quality']['failedFrameCount']==0 and not mapping['quality']['failures']
    assert mapping['companionQuality']['passed'] is True and mapping['companionQuality']['failedCount']==0 and not mapping['companionQuality']['failures']
    expected_padding=('Right/top only in Unity bottom-left coordinates: original RGBA and colour input transparent; canonical mask input R/G unchanged, B0/A255 including padding' if mask_context else 'Transparent right/top only in Unity bottom-left coordinates')
    assert mapping['padding']==expected_padding
    assert mapping['sourcePngRetainedInCapture'] is True
    art=mapping_path.parent/'art';source=baseline/'art';formats={71:('BC1_UNORM',8),77:('BC3_UNORM',16),98:('BC7_UNORM',16)}
    aliases={};exceptions=[];canonical_masks=[]
    for row in rows:
        before=assets[row['source']]
        assert row['target']==str(pathlib.PurePosixPath(row['source']).with_suffix('.dds'))
        assert row['role']==before['role'] and [row['logicalWidth'],row['logicalHeight']]==before['dimensions']
        assert row['width']==(row['logicalWidth']+3)//4*4 and row['height']==(row['logicalHeight']+3)//4*4,'Wrong storage padding'
        assert sha(within(source,row['source']))==row['oldSHA256'].lower(),'Frozen art source changed'
        file=within(art,row['target']);assert sha(file)==row['newSHA256'].lower(),'Candidate DDS hash changed'
        with file.open('rb') as stream:header=stream.read(148)
        format_,payload=validate_dds_header(header,row,file.stat().st_size)
        canonical=validate_mask_policy_row(row,format_,mask_context)
        if row['role']!='mask':assert format_=='BC7_UNORM','Colour/white role must use BC7'
        elif canonical:canonical_masks.append(row['target'])
        elif format_=='BC7_UNORM':
            exception=row['codecException'];assert exception['reason']
            controls=[]
            for kind in ('failedControl','successfulControl'):
                record=exception[kind];path=within(mapping_path.parent,record['source']);assert sha(path)==record['sha256'];controls.append(read(path))
            # Receipt schemas remain the conversion owner's contract; bind exact
            # bytes and require an actual failed BC3 followed by passing BC7 control.
            failed,passed=controls
            assert failed['format']=='BC3_UNORM' and passed['format']=='BC7_UNORM'
            assert failed['passed'] is False and passed['passed'] is True
            assert passed['candidateSHA256']==row['newSHA256']
            assert failed['source']==passed['source']==row['source'] and failed['sourceSHA256']==passed['sourceSHA256']==row['oldSHA256']
            assert failed['gateSettingsSHA256']==passed['gateSettingsSHA256']==mapping['gateSettingsSHA256']
            assert failed['gateSettings']==passed['gateSettings']==mapping['gateSettings']
            assert any(not r['passed'] for r in failed['frames']) and all(r['passed'] for r in passed['frames'])
            assert all(reason in ('mask:redTeamTint','mask:greenChop') for r in failed['frames'] if not r['passed'] for reason in r['failures'])
            exceptions.append(row['target'])
        elif format_=='BC1_UNORM':assert before['fractionalAlphaPixels']==0,'Fractional alpha mask cannot select BC1'
        else:assert format_=='BC3_UNORM'
        key=(row['oldSHA256'].lower(),format_,row['width'],row['height'])
        assert key not in aliases or aliases[key]==row['newSHA256'].lower(),'Identical encoded alias differs'
        aliases[key]=row['newSHA256'].lower()
    for row in mapping['metadata']:
        assert row['target']==row['source'],'Metadata path changed'
        assert sha(within(source,row['source']))==row['oldSHA256'].lower()
        assert sha(within(art,row['target']))==row['newSHA256'].lower()
    index=read(baseline/'index.json');captured={r['source']:r['sha256'] for r in index['records'] if r['copy'].startswith('art/')}
    preserved={k:v for k,v in captured.items() if k not in assets and k not in metadata}
    assert mapping['preserved']==preserved,'Protected source/output scope differs'
    for name,fingerprint in preserved.items():
        assert sha(within(source,name))==fingerprint and sha(within(art,name))==fingerprint,'Protected frame/GUI/art bytes changed'
    canonical_mask_bookend(mask_context)
    result={'schema':'troop_dds_transform_asset_binding/1','result':'PASS','mappingSHA256':sha(mapping_path),'ddsFiles':len(rows),'metadataFiles':len(metadata),'preservedFiles':len(preserved),'bc7MaskExceptions':exceptions,'physicalPadding':'right/top','logicalFramesPreserved':True,'pixelQualityEvidenceBound':True,'liveAcceptance':'PENDING'}
    if mask_context:
        result.update({'maskPolicy':mapping['maskPolicy'],'maskPolicySource':mapping['maskPolicySource'],'maskShaderProof':mapping['maskShaderProof'],'canonicalMaskPages':canonical_masks})
    return result
