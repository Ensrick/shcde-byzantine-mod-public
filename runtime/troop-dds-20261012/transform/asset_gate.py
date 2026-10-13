"""Independent, read-only binding gate for the converter's completed output."""
import hashlib, json, pathlib, struct
DESIGN_HASHES={'ASSET_CENSUS.json':'ee9f1cc707c12f55c08db7394b7ddf4e6e72273c28990b6e50f5e966e8a27197','MANIFEST_REGISTRY_AUDIT.json':'a7501cf3ed866d7fcd497a431fb8dd7ccae84727579a5e68a61e478caccb45a9'}

def sha(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def within(root,name):
    assert not pathlib.Path(name).is_absolute(), 'Rooted asset path'
    path=(root/name).resolve();assert path.is_relative_to(root.resolve()),'Escaping asset path'
    return path

def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))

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
    assert mapping['padding']=='Transparent right/top only in Unity bottom-left coordinates'
    assert mapping['sourcePngRetainedInCapture'] is True
    art=mapping_path.parent/'art';source=baseline/'art';formats={71:('BC1_UNORM',8),77:('BC3_UNORM',16),98:('BC7_UNORM',16)}
    aliases={};exceptions=[]
    for row in rows:
        before=assets[row['source']]
        assert row['target']==str(pathlib.PurePosixPath(row['source']).with_suffix('.dds'))
        assert row['role']==before['role'] and [row['logicalWidth'],row['logicalHeight']]==before['dimensions']
        assert row['width']==(row['logicalWidth']+3)//4*4 and row['height']==(row['logicalHeight']+3)//4*4,'Wrong storage padding'
        assert sha(within(source,row['source']))==row['oldSHA256'].lower(),'Frozen art source changed'
        file=within(art,row['target']);assert sha(file)==row['newSHA256'].lower(),'Candidate DDS hash changed'
        with file.open('rb') as stream:header=stream.read(148)
        format_,payload=validate_dds_header(header,row,file.stat().st_size)
        if row['role']!='mask':assert format_=='BC7_UNORM','Colour/white role must use BC7'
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
    return {'schema':'troop_dds_transform_asset_binding/1','result':'PASS','mappingSHA256':sha(mapping_path),'ddsFiles':len(rows),'metadataFiles':len(metadata),'preservedFiles':len(preserved),'bc7MaskExceptions':exceptions,'physicalPadding':'right/top','logicalFramesPreserved':True,'pixelQualityEvidenceBound':True,'liveAcceptance':'PENDING'}
