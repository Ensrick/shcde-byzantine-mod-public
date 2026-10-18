"""Private mask proof: choose intact official BC7 blocks under unchanged bounds.

No encoder invocation, installation, source-pixel change, or atlas repacking.
The complete output must pass the original frame gate and supplemental mask
preservation gate. A failed proof retains its output and reports passed:false.
"""
import sys
sys.dont_write_bytecode=True

import argparse
from collections import Counter
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import struct

import numpy as np
from PIL import Image

BASELINE_SHA = '43343f686598ff6fa44f3c2792f3aeeabfcef693c870054467255f0d95a43064'
QUALITY_SHA = '325b16559ba9a57d33f0f078b1391afbe42e03c28a5742ee888d3def029fa492'
CURRENT_QUALITY_SHA = '6795a66d07d0545da7de1dbc68f2117976b6260a70ce3f0c913bb597c60fe0b1'
CURRENT_MASK_POLICY_SHA = '161ba8f3f42b999c1faae6159e06b560911088724f626a3e75036a6b155f7a1a'
ENCODER_SHA = '563d9eca9882207438fe9bf39a03802c987692360da86f1aacab361f40ba904c'
FRAME_HEADER = 'slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu'
POLICY = {'schema': 'troop_dds_official_bc7_block_selection/1',
          'eligibility': 'Every physical 4x4 block raw alpha max error <=64',
          'score': 'sum(((sourceR-decodedR)*originalColourAlpha)^2+((sourceG-decodedG)*originalColourAlpha)^2)',
          'arithmetic': 'Exact nonnegative uint64 score; common255 divisor omitted',
          'tie': 'First candidate in explicitly bound recipe order',
          'blockBytes': 16, 'storage': 'Native bottom-up BC7; blocks copied intact',
          'limitsUnchanged': True}


def sha(path):
    with lexical_path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def json_file(path):
    return json.loads(lexical_path(path).read_text(encoding='utf-8-sig'))


def write_json(path, data):
    lexical_path(path).write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')


def lexical_path(path):
    """Check raw ancestry before resolve could hide Windows junctions/symlinks."""
    path=Path(path)
    if '..' in path.parts:
        raise ValueError('Unnormalized parent traversal is refused')
    absolute=Path(os.path.abspath(path))
    for part in (*reversed(absolute.parents),absolute):
        try:
            info=part.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info,'st_file_attributes',0)&0x400:
            raise ValueError('Symlink/reparse ancestry refused: '+str(part))
    return absolute


def proof_output(baseline, recipe_path, output):
    baseline,recipe_path,output=map(lexical_path,(baseline,recipe_path,output))
    if (baseline.name!='baseline' or baseline.parent.name!='bc7-dds-20261012'
            or baseline.parent.parent.name!='_work'):
        raise ValueError('Requires original isolated baseline namespace')
    namespace=baseline.parent/'conversion/block-proofs'
    if output==namespace or not output.is_relative_to(namespace) or output.exists():
        raise ValueError('Requires fresh child of the private block-proofs namespace')
    if any(output==p or output.is_relative_to(p) for p in (baseline,recipe_path.parent)):
        raise ValueError('Proof output overlaps immutable capture/official encoder inputs')
    return output


def match_hash(path,digest):
    if not re.fullmatch('[0-9a-f]{64}',str(digest)) or sha(path)!=digest:
        raise ValueError('Bound input hash differs: '+str(path))


def inside(root, relative):
    root=lexical_path(root)
    relative = Path(relative)
    if relative.is_absolute() or '..' in relative.parts:
        raise ValueError('Only contained relative input paths are allowed')
    result = lexical_path(root / relative)
    if not result.is_relative_to(root) or not result.is_file():
        raise ValueError('Missing or escaped input path')
    return result


def dds_header(path):
    path=lexical_path(path)
    with path.open('rb') as stream:
        header = stream.read(148)
    if len(header) != 148 or header[:4] != b'DDS ' or struct.unpack_from('<I', header, 4)[0] != 124:
        raise ValueError('Invalid DDS header')
    height, width = struct.unpack_from('<II', header, 12)
    if not width or not height or width % 4 or height % 4 or width > 4096 or height > 4096:
        raise ValueError('Invalid or oversized physical BC7 page')
    flags=struct.unpack_from('<I',header,8)[0]
    mips=struct.unpack_from('<I',header,28)[0]
    if (flags&0x81007!=0x81007 or flags&~0xA1007 or mips>1 or flags&0x20000 and mips!=1
            or struct.unpack_from('<I',header,20)[0]!=width*height
            # DDS dwDepth is unused for2D; official DirectXTex writes1.
            # Accept only0/1 behind unchanged no-DEPTH/no-volume/2D checks.
            or struct.unpack_from('<I',header,24)[0] not in (0,1)
            or any(struct.unpack_from('<I',header,i)[0] for i in range(32,76,4))
            or struct.unpack_from('<I',header,80)[0] not in (4,5)
            or any(struct.unpack_from('<I',header,i)[0] for i in range(88,108,4))
            or struct.unpack_from('<I',header,108)[0]!=0x1000
            or any(struct.unpack_from('<I',header,i)[0] for i in range(112,128,4))
            or struct.unpack_from('<I', header, 76)[0] != 32 or header[84:88] != b'DX10'
            or struct.unpack_from('<IIIII', header, 128) != (98, 3, 0, 1, 1)
            ):
        raise ValueError('Requires exact single-level straight-alpha DX10 BC7 2D contract')
    expected = 148 + width * height
    if path.stat().st_size != expected:
        raise ValueError('DDS payload length does not match physical page')
    return header, width, height


def decode(path):
    with Image.open(lexical_path(path)) as image:
        image.load()
        return np.asarray(image.convert('RGBA').transpose(Image.Transpose.FLIP_TOP_BOTTOM))


def block_metrics(original, decoded, colour_alpha):
    """Tiled, exact integer score. Never retain an entire float error image."""
    if original.shape != decoded.shape or original.shape[:2] != colour_alpha.shape:
        raise ValueError('Pixel layouts differ')
    height, width = colour_alpha.shape
    if height % 4 or width % 4:
        raise ValueError('Block metrics require physical block-aligned pixels')
    scores = np.empty((height // 4, width // 4), dtype=np.uint64)
    alpha_max = np.empty_like(scores, dtype=np.uint8)
    for top in range(0, height, 128):
        rows = min(128, height - top)
        a = original[top:top+rows].astype(np.int16)
        b = decoded[top:top+rows].astype(np.int16)
        alpha = colour_alpha[top:top+rows].astype(np.int32)
        r = ((a[:, :, 0].astype(np.int32) - b[:, :, 0]) * alpha).astype(np.int64)
        g = ((a[:, :, 1].astype(np.int32) - b[:, :, 1]) * alpha).astype(np.int64)
        error = (r * r + g * g).astype(np.uint64)
        scores[top//4:(top+rows)//4] = error.reshape(rows//4,4,width//4,4).sum(axis=(1,3), dtype=np.uint64)
        error_a = np.abs(a[:, :, 3] - b[:, :, 3]).astype(np.uint8)
        alpha_max[top//4:(top+rows)//4] = error_a.reshape(rows//4,4,width//4,4).max(axis=(1,3))
    return scores, alpha_max


def update_choice(best_score, chosen, scores, alpha_max, index):
    if best_score.shape != scores.shape or chosen.shape != scores.shape or alpha_max.shape != scores.shape:
        raise ValueError('Choice dimensions differ')
    if not 0 <= index < 255:
        raise ValueError('Invalid candidate index')
    use = (alpha_max <= 64) & (scores < best_score)
    chosen[use] = index
    best_score[use] = scores[use]
    return use


def native_choices(top_down):
    if top_down.ndim != 2 or top_down.dtype!=np.uint8 or np.any(top_down == 255):
        raise ValueError('Unresolved or malformed block choice map')
    return top_down[::-1].ravel().astype(np.uint8)


def assemble(header, payloads, selection):
    """Copy whole original16-byte blocks; no endpoint/index/mode rewriting."""
    if selection.ndim!=1 or selection.dtype!=np.uint8 or not payloads or len(payloads) > 254 or np.any(selection >= len(payloads)):
        raise ValueError('Invalid payload selection')
    count = len(selection)
    if any(len(data) != count * 16 for data in payloads):
        raise ValueError('Candidate payload sizes differ')
    result = np.empty((count,16), dtype=np.uint8)
    for index, data in enumerate(payloads):
        blocks = np.frombuffer(data, dtype=np.uint8).reshape(count,16)
        if np.any(blocks[:,0] == 0):
            raise ValueError('BC7 reserved/invalid mode block')
        use = selection == index
        result[use] = blocks[use]
    return header + result.tobytes()


def verify_selected_blocks(data,payloads,selection):
    if len(data)!=148+len(selection)*16:
        raise ValueError('Selected payload size differs')
    actual=np.frombuffer(data[148:],dtype=np.uint8).reshape(-1,16)
    for index,payload in enumerate(payloads):
        source=np.frombuffer(payload,dtype=np.uint8).reshape(-1,16)
        chosen=selection==index
        if not np.array_equal(actual[chosen],source[chosen]):
            raise ValueError('Selected official block differs at the same native offset')


def prepared_layout(mask,colour_pixels):
    if mask.shape!=colour_pixels.shape or mask.ndim!=3 or mask.shape[2]!=4 or mask.dtype!=np.uint8 or colour_pixels.dtype!=np.uint8:
        raise ValueError('Original colour/mask layouts differ')
    logical_h,logical_w=mask.shape[:2]
    if not logical_h or not logical_w or max(logical_w,logical_h)>4096:
        raise ValueError('Source exceeds bounded4K proof scope')
    physical_h,physical_w=(logical_h+3)//4*4,(logical_w+3)//4*4
    top_pad=physical_h-logical_h
    original=np.zeros((physical_h,physical_w,4),dtype=np.uint8)
    original[top_pad:,:logical_w]=mask
    colour_alpha=np.zeros((physical_h,physical_w),dtype=np.uint8)
    colour_alpha[top_pad:,:logical_w]=colour_pixels[:,:,3]
    return original,colour_alpha,top_pad,physical_w,physical_h


def match_layout(header,width,height,common_header,physical_w,physical_h):
    if (width,height)!=(physical_w,physical_h) or common_header is not None and header!=common_header:
        raise ValueError('Official candidate headers/layouts differ')


def load_quality(path, current_policy=None):
    path=lexical_path(path)
    observed = sha(path)
    if observed not in (QUALITY_SHA, CURRENT_QUALITY_SHA):
        raise ValueError('Requires exact frozen production quality source')
    current = observed == CURRENT_QUALITY_SHA
    if current:
        if current_policy is None or lexical_path(current_policy) != path.with_name('mask_policy.py'):
            raise ValueError('Current quality requires its explicitly bound sibling mask policy')
        policy_path = lexical_path(current_policy)
        policy_raw, quality_raw = policy_path.read_bytes(), path.read_bytes()
        if (len(policy_raw) != 5217 or hashlib.sha256(policy_raw).hexdigest() != CURRENT_MASK_POLICY_SHA
                or hashlib.sha256(quality_raw).hexdigest() != CURRENT_QUALITY_SHA):
            raise ValueError('Current quality or mask policy captured source differs')
        loaded = sys.modules.get('mask_policy')
        if loaded is not None and (not isinstance(getattr(loaded, '__file__', None), str)
                                   or lexical_path(loaded.__file__) != policy_path):
            raise ValueError('Preloaded mask policy origin differs from the bound sibling')
        policy_spec = importlib.util.spec_from_file_location('mask_policy', policy_path)
        policy_module = importlib.util.module_from_spec(policy_spec)
        exec(compile(policy_raw, str(policy_path), 'exec'), policy_module.__dict__)
        sys.modules['mask_policy'] = policy_module
    spec = importlib.util.spec_from_file_location('frozen_dds_quality', path)
    module = importlib.util.module_from_spec(spec)
    previous=sys.dont_write_bytecode
    try:
        sys.dont_write_bytecode=True
        if current:
            exec(compile(quality_raw, str(path), 'exec'), module.__dict__)
        else:
            spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode=previous
    if current:
        if (sys.modules.get('mask_policy') is not policy_module
                or module.CUTOFFS is not policy_module.CUTOFFS
                or module.MASK_POLICY is not policy_module.MASK_POLICY
                or lexical_path(policy_module.__file__) != policy_path
                or policy_path.read_bytes() != policy_raw or path.read_bytes() != quality_raw):
            raise ValueError('Current quality or mask policy source/origin changed during load')
    settings = {'schema': 'troop_dds_frame_gate/1', 'limits': module.LIMITS,
                'coverageAlpha': 128, 'opaqueOriginalAlpha': 224,
                'erasedDecodedAlpha': 160, 'clearHaloAlpha': 64}
    digest = hashlib.sha256(json.dumps(settings,sort_keys=True,separators=(',', ':')).encode()).hexdigest()
    if digest != '5e218c49d970e7aee298c7443ffbb0bbec5ebc7d56e5224353a72634db6843c3':
        raise ValueError('Frozen frame limits differ')
    return module, settings, digest


def frame_rows(path, page, width, height):
    lines = path.read_text(encoding='utf-8-sig').splitlines()
    if not lines or lines[0] != FRAME_HEADER:
        raise ValueError('Unexpected native frame table')
    result, seen = [], set()
    for line in lines[1:]:
        if not line:
            continue
        row = line.split('\t')
        if len(row) != 10:
            raise ValueError('Unexpected native frame columns')
        slot, alternate, p, x, y, w, h = map(int,row[:7])
        px, py, ppu = map(float,row[7:])
        if (slot < 0 or alternate not in (0,1) or p < 0 or (slot,alternate) in seen
                or not np.isfinite([px,py,ppu]).all() or ppu <= 0):
            raise ValueError('Invalid/duplicate native frame identity or pivot')
        seen.add((slot,alternate))
        if p != page:
            continue
        if x < 0 or y < 0 or w <= 0 or h <= 0 or x+w > width or y+h > height:
            raise ValueError('Frame outside original logical page')
        result.append({'slot':slot,'alternate':alternate,'page':p,'x':x,'y':y,'width':w,'height':h})
    if not result:
        raise ValueError('No actual frames on target page')
    return result


def raw_alpha_metrics(original, decoded, quality):
    # Exact same integer histogram policy as the frozen page validator.
    hist = np.zeros((2,256),dtype=np.int64)
    for top in range(0,len(original),128):
        a,b=original[top:top+128],decoded[top:top+128]
        errors=np.abs(a[:,:,3].astype(np.int16)-b[:,:,3].astype(np.int16))
        hist[0]+=np.bincount(errors.ravel(),minlength=256)
        hist[1]+=np.bincount(errors[np.any(a != 0,axis=2)],minlength=256)
    result={}
    for name,counts in zip(('allPixels','nonzeroSourcePixels'),hist):
        count=int(counts.sum())
        result[name]={'samples':count,'mae':float(counts@np.arange(256)/count) if count else 0.,
                      'p99':int(np.searchsorted(counts.cumsum(),int(np.ceil(count*.99)))) if count else 0,
                      'max':int(np.flatnonzero(counts)[-1]) if count else 0}
    return result


def supplemental_failures(row):
    return ['mask:'+name for name in ('blue','alpha')
            if row['maskVisibleWeighted'][name]['mae']>3 or row['maskVisibleWeighted'][name]['p99']>24]


def alpha_metrics_pass(metrics):
    return all(r['mae']<=2 and r['p99']<=24 and r['max']<=64 for r in metrics.values())


def dependency_inventory():
    roots={'numpy':lexical_path(np.__file__).parent,'PIL':lexical_path(Image.__file__).parent}
    for name in ('numpy.libs','pillow.libs'):
        root=roots['numpy'].parent/name
        if root.exists():
            roots[name]=lexical_path(root)
    files={}
    for name,root in roots.items():
        for path in sorted(root.rglob('*')):
            lexical_path(path)
            if path.is_file() and path.suffix.lower() in ('.py','.pyc','.pyd','.dll'):
                safe=lexical_path(path)
                files[str(safe)]={'role':name+'/'+path.relative_to(root).as_posix(),'sha256':sha(safe)}
    for path in (Path(sys.executable),Path(sys.base_prefix)/('python'+str(sys.version_info.major)+str(sys.version_info.minor)+'.dll')):
        if path.is_file():
            safe=lexical_path(path)
            files[str(safe)]={'role':'python/'+safe.name,'sha256':sha(safe)}
    if not any('_imaging' in row['role'] and row['role'].endswith('.pyd') for row in files.values()) or not any('DdsImagePlugin.py' in row['role'] for row in files.values()):
        raise ValueError('Actual Pillow DDS decoder/binary not inventoried')
    return {'python':sys.version,'numpy':np.__version__,'Pillow':Image.__version__,'bytecodeWritesDisabled':sys.dont_write_bytecode,
            'files':files,'inventorySHA256':hashlib.sha256(json.dumps(files,sort_keys=True,separators=(',',':')).encode()).hexdigest()}


def verify_control(report, row, recipe, source_sha, quality_sha):
    if (report.get('schema') != 'troop_dds_mask_codec_control/1'
            or report.get('source') != recipe['source'] or report.get('sourceSHA256') != source_sha
            or report.get('candidateSHA256') != row['sha256'] or report.get('format') != 'BC7_UNORM'
            or report.get('gateSettingsSHA256') != quality_sha):
        raise ValueError('Official encode control identity differs')
    settings=report.get('settings',{})
    required={'format':'BC7_UNORM','mipLevels':1,'forceDx10':True,'vflip':True,
              'ignoreSrgb':True,'separateAlpha':False,'premultiply':False,'backend':'gpu',
              'adapterIndex':0,'compressionBackend':'gpu','alphaModeFromEncoder':1,
              'headerNormalized':False,'uniformBcWeights':False,'singleProc':True,
              'blockCompressionFlags':'x','extraBC7Modes':[0,2]}
    if any(settings.get(k) != v for k,v in required.items()) or settings.get('alphaWeight') != row['alphaWeight']:
        raise ValueError('Official encoder flags/settings differ')
    names=row.get('bindingNames',{})
    bindings=report.get('bindings',{})
    roles={'encoder':(ENCODER_SHA,'/texconv.exe'),
           'sourceMask':(source_sha,'/baseline/art/'+recipe['source']),
           'sourceColour':(recipe['colourSourceSHA256'],'/baseline/art/'+recipe['colourSource']),
           'frozenQuality':(QUALITY_SHA,'/runtime/troop-dds-20261012/conversion/quality.py'),
           'preparedInput':(recipe['preparedFileSHA256'],None)}
    if set(names)!=set(roles):
        raise ValueError('Control requires complete named source/encoder/quality roles')
    for role,(digest,suffix) in roles.items():
        name=names[role]
        if bindings.get(name)!=digest or suffix is not None and not name.replace('\\','/').lower().endswith(suffix.lower()):
            raise ValueError('Named control binding identity differs: '+role)


def run(args):
    baseline=lexical_path(args.baseline)
    recipe_path=lexical_path(args.encodes)
    output=proof_output(baseline,recipe_path,args.out)
    args.quality_source=lexical_path(args.quality_source)
    args.colour_dds=lexical_path(args.colour_dds)
    args.prepared_input=lexical_path(args.prepared_input)
    args.encoder=lexical_path(args.encoder)
    dependencies=dependency_inventory()
    match_hash(args.encoder,ENCODER_SHA)
    index_path=baseline/'index.json'
    if sha(index_path) != BASELINE_SHA:
        raise ValueError('Requires exact immutable original baseline')
    index=json_file(index_path)
    if index.get('schema') != 'troop_dds_baseline/1' or index.get('complete') is not True:
        raise ValueError('Incomplete baseline')
    indexed={r['source']:r for r in index['records']}
    recipe=json_file(recipe_path)
    if recipe.get('schema') != 'troop_dds_official_bc7_candidates/1' or not re.fullmatch(r'[0-9a-f]{40}',args.source_commit):
        raise ValueError('Unexpected recipe/source commit')
    relative=recipe['source']
    match=re.fullmatch(r'(.+)/page([0-9]+)_m\.png',relative)
    if not match:
        raise ValueError('Only original numbered troop mask pages are in scope')
    bank,page=match.group(1),int(match.group(2))
    colour_relative=bank+'/page'+str(page)+'.png'
    if recipe.get('colourSource') != colour_relative:
        raise ValueError('Colour/mask page identities differ')
    source=inside(baseline/'art',relative)
    colour=inside(baseline/'art',colour_relative)
    table=inside(baseline/'art',bank+'/frames.tsv')
    bound={str(p):sha(p) for p in (index_path,source,colour,table,recipe_path,args.quality_source,args.colour_dds,args.prepared_input,args.encoder,lexical_path(__file__))}
    bound.update({path:row['sha256'] for path,row in dependencies['files'].items()})
    for rel,path in ((relative,source),(colour_relative,colour),(bank+'/frames.tsv',table)):
        if rel not in indexed or bound[str(path)] != indexed[rel]['sha256']:
            raise ValueError('Original capture source/table changed')
    if recipe.get('sourceSHA256') != sha(source) or recipe.get('colourSourceSHA256') != sha(colour) or recipe.get('colourDdsSHA256') != sha(args.colour_dds):
        raise ValueError('Recipe source or fixed colour DDS differs')
    quality,settings,gate_sha=load_quality(args.quality_source)
    with Image.open(source) as image:
        if max(image.size)>4096:
            raise ValueError('Source exceeds bounded4K proof scope')
        mask=np.asarray(image.convert('RGBA'))
    with Image.open(colour) as image:
        colour_pixels=np.asarray(image.convert('RGBA'))
    logical_h,logical_w=mask.shape[:2]
    original,colour_alpha,top_pad,physical_w,physical_h=prepared_layout(mask,colour_pixels)
    if sha(args.prepared_input)!=recipe.get('preparedFileSHA256'):
        raise ValueError('Actual encoder input file hash differs')
    with Image.open(args.prepared_input) as image:
        if image.size!=(physical_w,physical_h) or not np.array_equal(np.asarray(image.convert('RGBA')),original):
            raise ValueError('Actual encoder input does not preserve exact padded source pixels')
    original_pixel_sha=hashlib.sha256(original.tobytes()).hexdigest()
    if recipe.get('preparedPixelSHA256') != original_pixel_sha:
        raise ValueError('Prepared source pixels/layout differ')
    entries=frame_rows(table,page,logical_w,logical_h)
    if len(entries) != recipe.get('expectedPageFrames'):
        raise ValueError('Missing/unexpected original frame identities')
    candidates=recipe.get('encodes',[])
    if not 2 <= len(candidates) <= 16 or len({r['id'] for r in candidates}) != len(candidates):
        raise ValueError('Requires2..16 unique explicitly ordered official encodes')
    best=np.full((physical_h//4,physical_w//4),np.iinfo(np.uint64).max,dtype=np.uint64)
    chosen=np.full(best.shape,255,dtype=np.uint8)
    selected_pixels=np.zeros_like(original)
    common_header=None
    payloads=[]
    candidate_receipts=[]
    for number,row in enumerate(candidates):
        path=inside(recipe_path.parent,row['path'])
        control_path=inside(recipe_path.parent,row['control']['source'])
        match_hash(path,row['sha256'])
        match_hash(control_path,row['control']['sha256'])
        bound.update({str(path):row['sha256'],str(control_path):row['control']['sha256']})
        report=json_file(control_path)
        verify_control(report,row,recipe,sha(source),gate_sha)
        expected_command=[str(args.encoder),'-nologo','-m','1','-f','BC7_UNORM','-dx10','-vflip',
                          '--ignore-srgb','-o',str(path.parent),'--single-proc','-gpu','0',
                          '-aw',str(float(row['alphaWeight'])),'-bc','x',str(args.prepared_input)]
        if report.get('timing',{}).get('command')!=expected_command:
            raise ValueError('Actual pinned encode command differs from declared candidate')
        header,w,h=dds_header(path)
        match_layout(header,w,h,common_header,physical_w,physical_h)
        common_header=header
        decoded=decode(path)
        scores,alpha_max=block_metrics(original,decoded,colour_alpha)
        use=update_choice(best,chosen,scores,alpha_max,number)
        pixel_use=np.repeat(np.repeat(use,4,axis=0),4,axis=1)
        selected_pixels[pixel_use]=decoded[pixel_use]
        payloads.append(path.read_bytes()[148:])
        candidate_receipts.append({'id':row['id'],'sha256':row['sha256'],'control':row['control'],
                                   'settings':report['settings'],'eligibleBlocks':int(np.count_nonzero(alpha_max<=64))})
        del decoded,scores,alpha_max,pixel_use
    native=native_choices(chosen)
    proof_output(baseline,recipe_path,output)
    if any(Path(p).is_relative_to(output) for p in bound):
        raise ValueError('Proof output contains an input')
    output.mkdir(parents=True,exist_ok=False)
    dds_path=output/'selected-mask.dds'
    data=assemble(common_header,payloads,native)
    verify_selected_blocks(data,payloads,native)
    dds_path.write_bytes(data)
    (output/'selected-blocks.bin').write_bytes(native.tobytes())
    decoded=decode(dds_path)
    if not np.array_equal(decoded,selected_pixels):
        raise ValueError('Copied native blocks do not decode identically to chosen official blocks')
    final_mask=decoded[top_pad:,:logical_w]
    colour_header,cw,ch=dds_header(args.colour_dds)
    if (cw,ch) != (physical_w,physical_h):
        raise ValueError('Fixed colour DDS physical dimensions differ')
    colour_decoded=decode(args.colour_dds)[top_pad:,:logical_w]
    frames=[]
    for number,entry in enumerate(entries):
        x,y,w,h=(entry[k] for k in ('x','y','width','height'))
        top=logical_h-y-h
        rect=(slice(top,top+h),slice(x,x+w))
        row=quality.frame_report(colour_pixels[rect],colour_decoded[rect],mask[rect],final_mask[rect],
                                 palettes=number in (0,len(entries)//2,len(entries)-1))
        row.update({k:entry[k] for k in ('slot','alternate','page')})
        row['supplementalFailures']=supplemental_failures(row)
        frames.append(row)
    alpha_metrics=raw_alpha_metrics(mask,final_mask,quality)
    alpha_pass=alpha_metrics_pass(alpha_metrics)
    original_fail=sum(not r['passed'] for r in frames)
    supplement_fail=sum(bool(r['supplementalFailures']) for r in frames)
    receipt={'schema':'troop_dds_mask_block_selection_proof/1','sourceCommit':args.source_commit,
             'source':relative,'sourceSHA256':sha(source),'sourceColourSHA256':sha(colour),
             'preparedPixelSHA256':original_pixel_sha,'framesSHA256':sha(table),
             'encoderSHA256':ENCODER_SHA,'frozenQualitySHA256':QUALITY_SHA,'selectorSHA256':sha(Path(__file__)),
             'baselineIndexSHA256':BASELINE_SHA,'recipeSHA256':sha(recipe_path),'inputs':bound,
             'dimensions':{'logicalWidth':logical_w,'logicalHeight':logical_h,'physicalWidth':physical_w,'physicalHeight':physical_h},
             'policy':POLICY,'candidateEncodes':candidate_receipts,'gateSettings':settings,'gateSettingsSHA256':gate_sha,
             'chosenNativeIndicesSHA256':sha(output/'selected-blocks.bin'),
             'chosenCounts':{r['id']:int(np.count_nonzero(chosen==i)) for i,r in enumerate(candidates)},
             'candidateSHA256':sha(dds_path),'candidateHeaderSHA256':hashlib.sha256(common_header).hexdigest(),
             'payloadLengthBytes':len(native)*16,'everyBlockRawAlphaMaxAtMost64':True,
             'everyDecodedPixelEqualsSelectedOfficialBlock':True,'originalPageFrameCount':len(frames),
             'everySelectedBlockEqualsOfficialSameNativeOffset':True,
             'originalFailedFrames':original_fail,'supplementalFailedFrames':supplement_fail,
             'maskRawAlpha':alpha_metrics,'maskRawAlphaPassed':alpha_pass,
             'passed':not original_fail and not supplement_fail and alpha_pass,
             'scope':'Mask-only private proof; intact official encoded blocks. All original frame/pivot/packing metadata preserved. Software decoding; no native shader/GPU upload/live startup acceptance.',
             'frames':frames,'decoder':'Pillow '+Image.__version__,'numpyVersion':np.__version__,'dependencies':dependencies}
    for path,digest in bound.items():
        if sha(path) != digest:
            raise ValueError('Bound input changed during proof')
    if dependency_inventory()!=dependencies:
        raise ValueError('Actual decoder/NumPy package inventory changed during proof')
    write_json(output/'receipt.json',receipt)
    print(json.dumps({k:v for k,v in receipt.items() if k in ('passed','candidateSHA256','originalPageFrameCount','originalFailedFrames','supplementalFailedFrames','maskRawAlpha','chosenCounts')},indent=2))
    return 0 if receipt['passed'] else 1


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline',type=Path,required=True)
    parser.add_argument('--quality-source',type=Path,required=True)
    parser.add_argument('--encodes',type=Path,required=True)
    parser.add_argument('--colour-dds',type=Path,required=True)
    parser.add_argument('--prepared-input',type=Path,required=True)
    parser.add_argument('--encoder',type=Path,required=True)
    parser.add_argument('--source-commit',required=True)
    parser.add_argument('--out',type=Path,required=True)
    return run(parser.parse_args())


if __name__=='__main__':
    raise SystemExit(main())
