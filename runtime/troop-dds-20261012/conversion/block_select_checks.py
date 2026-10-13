"""Focused controls; uses exact frozen quality source, no production payload proof."""
import sys
sys.dont_write_bytecode=True

import argparse
import copy
import json
import importlib.util
import os
from pathlib import Path
import struct
import subprocess
import tempfile
from types import SimpleNamespace

import numpy as np
from PIL import Image
import block_select as b


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--quality-source',type=Path,required=True)
    parser.add_argument('--baseline',type=Path)
    parser.add_argument('--encodes',type=Path)
    parser.add_argument('--colour-dds',type=Path)
    parser.add_argument('--prepared-input',type=Path)
    parser.add_argument('--encoder',type=Path)
    parser.add_argument('--previous-selector',type=Path,
                        help='Exact d784507562 committed selector for actual-header RED/GREEN')
    args=parser.parse_args()
    quality,settings,gate_sha=b.load_quality(args.quality_source)
    count=0
    def check(name,condition):
        nonlocal count
        assert condition,name
        count+=1
        print('PASS',name)
    def refuse(name,call,expected=None):
        try:
            call()
        except (ValueError,FileNotFoundError) as error:
            if expected is not None and expected not in str(error):
                raise AssertionError('Wrong refusal for '+name+': '+str(error))
            check(name,True)
            return
        raise AssertionError('Missing refusal: '+name)
    # Eligibility precedes minimization; alpha-unsafe lower RGB scores lose.
    original=np.zeros((4,8,4),dtype=np.uint8)
    original[:,:,3]=255
    alpha=np.full((4,8),255,dtype=np.uint8)
    first=original.copy();first[:,:,:2]=10
    first[:,:4,3]=190
    second=original.copy();second[:,:,:2]=20
    s0,a0=b.block_metrics(original,first,alpha)
    s1,a1=b.block_metrics(original,second,alpha)
    best=np.full((1,2),np.iinfo(np.uint64).max,dtype=np.uint64)
    chosen=np.full((1,2),255,dtype=np.uint8)
    b.update_choice(best,chosen,s0,a0,0)
    b.update_choice(best,chosen,s1,a1,1)
    check('alpha65 refuses otherwise better RGB block',chosen.tolist()==[[1,0]])
    tied=best.copy();before=chosen.copy()
    b.update_choice(best,chosen,tied,np.zeros((1,2),dtype=np.uint8),2)
    check('equal score keeps explicit first candidate order',np.array_equal(chosen,before))
    third=original.copy();third[:,:,3]=191
    s2,a2=b.block_metrics(original,third,alpha)
    b.update_choice(best,chosen,s2,a2,2)
    check('alpha64 eligible inclusive unchanged boundary',np.all(chosen==2))
    zero_alpha=np.zeros_like(alpha)
    sz,az=b.block_metrics(original,second,zero_alpha)
    check('original colour alpha weights only RG score',np.all(sz==0))
    first=original.copy();first[:2,:,0]=10;first[2:,:,0]=50
    second=original.copy();second[:2,:,0]=30;second[2:,:,0]=10
    varying=np.full_like(alpha,255);varying[2:,:]=32
    sfirst,_=b.block_metrics(original,first,varying)
    ssecond,_=b.block_metrics(original,second,varying)
    unweighted_first,_=b.block_metrics(original,first,alpha)
    unweighted_second,_=b.block_metrics(original,second,alpha)
    check('nonuniform partial alpha reverses winner within same block',sfirst[0,0]<ssecond[0,0] and unweighted_first[0,0]>unweighted_second[0,0] and int(sfirst[0,0])==8*((10*255)**2+(50*32)**2))
    # Integer score remains exact above2^32; no float tie drift/overflow.
    high=np.full_like(original,255);low=np.zeros_like(original)
    sh,ah=b.block_metrics(high,low,alpha)
    check('uint64 exact worst-case RG score',int(sh[0,0])==16*2*(255*255)**2)
    tiled=np.tile(original,(33,1,1));td=np.tile(second,(33,1,1));ta=np.tile(alpha,(33,1))
    st,at=b.block_metrics(tiled,td,ta)
    reference,_=b.block_metrics(original,second,alpha)
    check('tiled last4row chunk matches reference',np.array_equal(st,np.tile(reference,(33,1))) and np.all(at==0))
    refuse('mismatched pixel geometry refused',lambda:b.block_metrics(original,first[:3],alpha))
    refuse('nonaligned physical source refused',lambda:b.block_metrics(original[:3],first[:3],alpha[:3]))
    refuse('missing eligible block refused',lambda:b.native_choices(np.full((2,2),255,dtype=np.uint8)))
    refuse('invalid candidate index refused',lambda:b.update_choice(best,chosen,s1,a1,255))
    grid=np.asarray([[0,1,2],[2,0,1]],dtype=np.uint8)
    check('asymmetric3x2 native bottom-up block row mapping',b.native_choices(grid).tolist()==[2,0,1,0,1,2])
    padmask=np.arange(5*9*4,dtype=np.uint8).reshape(5,9,4)
    padcolour=padmask.copy()
    padded,padalpha,top,pw,ph=b.prepared_layout(padmask,padcolour)
    check('logical5x9 pads top3 right3 to physical8x12',padded.shape==(8,12,4) and (top,pw,ph)==(3,12,8))
    check('all original bottom-left pixels remain verbatim',np.array_equal(padded[top:,:9],padmask))
    check('only top/right transparent pixels added',not padded[:top].any() and not padded[:,9:].any())
    check('paired colour alpha preserves identical padded placement',np.array_equal(padalpha[top:,:9],padcolour[:,:,3]) and not padalpha[:top].any() and not padalpha[:,9:].any())
    refuse('oversized source bounded scope refused',lambda:b.prepared_layout(np.zeros((4,4097,4),dtype=np.uint8),np.zeros((4,4097,4),dtype=np.uint8)))
    with tempfile.TemporaryDirectory(prefix='troop-dds-block-controls-') as directory:
        root=b.lexical_path(directory)
        assert root.is_relative_to(b.lexical_path(tempfile.gettempdir())) and root.name.startswith('troop-dds-block-controls-')
        header=bytearray(148)
        header[:4]=b'DDS '
        for offset,value in ((4,124),(8,0xA1007),(12,8),(16,12),(20,96),(28,1),(76,32),(80,4),(108,0x1000)):
            struct.pack_into('<I',header,offset,value)
        header[84:88]=b'DX10'
        struct.pack_into('<IIIII',header,128,98,3,0,1,1)
        payloads=[b''.join(b'\x40'+bytes([(index*71+native*13+1)%256])*15 for native in range(6))for index in range(3)]
        payload0,payload1=payloads[:2]
        p0=root/'a.dds';p1=root/'b.dds'
        p0.write_bytes(header+payload0);p1.write_bytes(header+payload1)
        check('strict reviewed BC7 header accepted',b.dds_header(p0)[1:]==(12,8))
        depth1=root/'depth1.dds';depth1data=bytearray(p0.read_bytes())
        struct.pack_into('<I',depth1data,24,1);depth1.write_bytes(depth1data)
        check('official2D unused depth1 accepted with exact bytes preserved',b.dds_header(depth1)==(bytes(depth1data[:148]),12,8))
        out=root/'selected.dds'
        native=b.native_choices(grid)
        data=b.assemble(bytes(header),payloads,native)
        out.write_bytes(data)
        check('exact header and length preserved',data[:148]==bytes(header) and len(data)==244)
        check('distinct selected16byte blocks match same native offset',all(data[148+i*16:148+(i+1)*16]==payloads[int(which)][i*16:(i+1)*16]for i,which in enumerate(native)))
        b.verify_selected_blocks(data,payloads,native)
        swapped=bytearray(data);swapped[148:164]=payloads[2][16:32]
        refuse('wrong same-row source offset refused',lambda:b.verify_selected_blocks(bytes(swapped),payloads,native))
        d0,d1,ds=b.decode(p0),b.decode(p1),b.decode(out)
        p2=root/'c.dds';p2.write_bytes(header+payloads[2]);d2=b.decode(p2)
        check('independent decoder verifies asymmetric block row/column orientation',all(np.array_equal(ds[y*4:y*4+4,x*4:x*4+4],(d0,d1,d2)[grid[y,x]][y*4:y*4+4,x*4:x*4+4]) for y in range(2)for x in range(3)))
        refuse('mismatched candidate payload length refused',lambda:b.assemble(bytes(header),[payload0,payload1[:-1]],b.native_choices(grid)))
        refuse('unavailable payload index refused',lambda:b.assemble(bytes(header),[payload0],b.native_choices(grid)))
        refuse('invalid reserved BC7 block mode refused',lambda:b.assemble(bytes(header),[b'\x00'*96],np.zeros(6,dtype=np.uint8)))
        corrupt=root/'corrupt.dds'
        for name,offset,value in (('format28 refuses BGRA ambiguity',128,28),('alphaCustom4 refused',144,4),('mipchain refused',28,2),('array refused',140,2),('cube refused',136,4),('caps cube refused',112,512)):
            mutated=bytearray(data);struct.pack_into('<I',mutated,offset,value)
            corrupt.write_bytes(mutated)
            refuse(name,lambda:b.dds_header(corrupt))
        for name,offset,value in (('missing compressed flags',8,0x1007),('unknown flags',8,0xA1007|0x80000000),('linear size',20,95),('depth2',24,2),('DEPTH flag',8,0xA1007|0x800000),('volume caps',112,0x200000),('3D dimension',132,4),('reserved header',32,1),('missing FOURCC PF flag',80,1),('unsupported PF flag',80,12),('unused RGB field',88,32),('exact caps',108,0x1008),('reserved caps',124,1),('mip flag inconsistent',28,0)):
            mutated=bytearray(data);struct.pack_into('<I',mutated,offset,value)
            corrupt.write_bytes(mutated)
            refuse('strict loader '+name+' refused',lambda:b.dds_header(corrupt))
        refuse('mixed otherwise valid header flags refused',lambda:b.match_layout(bytes(header[:8])+struct.pack('<I',0x81007)+bytes(header[12:]),12,8,bytes(header),12,8))
        refuse('mixed physical dimensions refused',lambda:b.match_layout(bytes(header),8,8,bytes(header),12,8))
        corrupt.write_bytes(data[:-1])
        refuse('truncated final payload refused',lambda:b.dds_header(corrupt))
        refuse('relative traversal refused',lambda:b.inside(root,'../a.dds'))
        refuse('absolute input path refused',lambda:b.inside(root,str(p0.resolve())))
        check('contained path accepted',b.inside(root,'a.dds')==p0.resolve())
        b.match_hash(p0,b.sha(p0))
        refuse('actual file hash mismatch refused',lambda:b.match_hash(p0,'f'*64))
        linked=root/'linked'
        junction=False
        try:
            try:
                linked.symlink_to(root,target_is_directory=True)
            except OSError:
                if os.name!='nt':raise
                assert linked.parent==root and not linked.exists()
                created=subprocess.run(['cmd.exe','/d','/c','mklink','/J',str(linked),str(root)],capture_output=True,text=True)
                if created.returncode:raise AssertionError('Required junction control unavailable: '+created.stderr)
                assert linked.lstat().st_file_attributes&0x400
                junction=True
            refuse('actual lexical symlink/junction ancestry refused before resolve',lambda:b.inside(linked,'a.dds'))
            refuse('actual main raw reparse argument refused before resolve',lambda:b.run(SimpleNamespace(baseline=linked,encodes=root/'a.dds',out=root/'not-written')),expected='Symlink/reparse ancestry')
        finally:
            if junction:
                assert linked.parent==root and linked.lstat().st_file_attributes&0x400
                os.rmdir(linked)  # Removes only this verified owned junction, never its target.
            elif linked.is_symlink():linked.unlink()
        changed=root/'quality.py';changed.write_bytes(args.quality_source.read_bytes()+b'\n')
        refuse('changed frozen quality source refused',lambda:b.load_quality(changed))
    # Actual frozen frame metrics, including previously omitted B/A guards.
    colour=np.zeros((4,4,4),dtype=np.uint8);colour[:,:,3]=255
    mask=np.zeros_like(colour);mask[:,:,3]=255
    modified=mask.copy();modified[:,:,2]=25
    row=quality.frame_report(colour,colour,mask,modified)
    check('original gate permits blue control',row['passed'])
    check('supplemental weighted blue25 refused',b.supplemental_failures(row)==['mask:blue'])
    modified=mask.copy();modified[:,:,3]=230
    row=quality.frame_report(colour,colour,mask,modified)
    check('supplemental weighted alpha25 refused',b.supplemental_failures(row)==['mask:alpha'])
    metrics=b.raw_alpha_metrics(mask,modified,quality)
    check('raw page alpha p9925 refused',not b.alpha_metrics_pass(metrics))
    metrics={'allPixels':{'mae':2.,'p99':24.,'max':64.},'nonzeroSourcePixels':{'mae':2.,'p99':24.,'max':64.}}
    check('raw page alpha exact boundaries accepted',b.alpha_metrics_pass(metrics))
    for field,value in (('mae',2.01),('p99',24.01),('max',64.01)):
        bad=copy.deepcopy(metrics);bad['nonzeroSourcePixels'][field]=value
        check('raw nonzero alpha '+field+' refused',not b.alpha_metrics_pass(bad))
    source_sha='a'*64;colour_sha='b'*64;candidate_sha='c'*64
    prepared_sha='e'*64
    recipe={'source':'test/page4_m.png','colourSource':'test/page4.png','colourSourceSHA256':colour_sha,'preparedFileSHA256':prepared_sha}
    names={'encoder':'tools/texconv.exe','sourceMask':'capture/baseline/art/test/page4_m.png','sourceColour':'capture/baseline/art/test/page4.png','frozenQuality':'frozen/runtime/troop-dds-20261012/conversion/quality.py','preparedInput':'private/padded.png'}
    candidate={'sha256':candidate_sha,'alphaWeight':1,'bindingNames':names}
    report={'schema':'troop_dds_mask_codec_control/1','source':recipe['source'],'sourceSHA256':source_sha,
            'candidateSHA256':candidate_sha,'format':'BC7_UNORM','gateSettingsSHA256':gate_sha,
            'bindings':{names['encoder']:b.ENCODER_SHA,names['sourceMask']:source_sha,names['frozenQuality']:b.QUALITY_SHA,names['sourceColour']:colour_sha,names['preparedInput']:prepared_sha},
            'settings':{'format':'BC7_UNORM','mipLevels':1,'forceDx10':True,'vflip':True,'ignoreSrgb':True,
                        'separateAlpha':False,'premultiply':False,'backend':'gpu','adapterIndex':0,
                        'compressionBackend':'gpu','alphaModeFromEncoder':1,'headerNormalized':False,
                        'uniformBcWeights':False,'singleProc':True,'blockCompressionFlags':'x','extraBC7Modes':[0,2],'alphaWeight':1}}
    b.verify_control(report,candidate,recipe,source_sha,gate_sha)
    check('exact official encode control accepted',True)
    for name,key,value in (('wrong source','sourceSHA256','d'*64),('wrong output','candidateSHA256','d'*64),('wrong gate','gateSettingsSHA256','d'*64)):
        bad=copy.deepcopy(report);bad[key]=value
        refuse(name+' control refused',lambda:b.verify_control(bad,candidate,recipe,source_sha,gate_sha))
    bad=copy.deepcopy(report);bad['settings']['premultiply']=True
    refuse('premultiplied flag control refused',lambda:b.verify_control(bad,candidate,recipe,source_sha,gate_sha))
    bad=copy.deepcopy(report);del bad['bindings'][names['encoder']]
    refuse('missing pinned encoder control refused',lambda:b.verify_control(bad,candidate,recipe,source_sha,gate_sha))
    bad=copy.deepcopy(candidate);bad['bindingNames']['sourceMask']=names['sourceColour']
    refuse('source role substitution refused',lambda:b.verify_control(report,bad,recipe,source_sha,gate_sha))
    check('bytecode writes disabled before decoder imports',b.sys.dont_write_bytecode)
    if args.baseline:
        if any(v is None for v in (args.encodes,args.colour_dds,args.prepared_input,args.encoder,args.previous_selector)):
            raise ValueError('Real preflight controls require complete bound arguments')
        baseline=b.lexical_path(args.baseline)
        proofroot=baseline.parent/'conversion/block-proofs'
        args_main=SimpleNamespace(baseline=baseline,encodes=args.encodes,quality_source=args.quality_source,
                                 colour_dds=args.colour_dds,prepared_input=args.prepared_input,encoder=args.encoder,
                                 source_commit='ce5af5dcddc16f6a08e445dc7db5e38fce18fa2f',out=baseline/'art/new-proof')
        refuse('actual main refuses capture output before writes',lambda:b.run(args_main),expected='private block-proofs namespace')
        args_main.out=b.lexical_path(args.encodes).parent/'forbidden-main-output'
        refuse('actual main refuses encoder-input output before writes',lambda:b.run(args_main),expected='private block-proofs namespace')
        args_main.out=baseline.parent/'not-proof-namespace/new'
        refuse('actual main refuses foreign output namespace before writes',lambda:b.run(args_main),expected='private block-proofs namespace')
        # This directory is freshly allocated in the explicitly guarded private namespace.
        proofroot.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='negative-only-',dir=proofroot) as existing:
            existing=b.lexical_path(existing)
            assert existing.is_relative_to(proofroot)
            sentinel=existing/'sentinel';sentinel.write_bytes(b'protected-negative-control')
            args_main.out=existing
            refuse('actual main refuses existing private output',lambda:b.run(args_main),expected='fresh child')
            check('refused output sentinel remains verbatim',sentinel.read_bytes()==b'protected-negative-control')
        recipe_path=b.lexical_path(args.encodes)
        original_recipe=b.json_file(recipe_path)
        previous=b.lexical_path(args.previous_selector)
        b.match_hash(previous,'4abd3bb6235b57b4e136b4a31add780ad96b90775e760395a6a6ff298e807608')
        spec=importlib.util.spec_from_file_location('previous_committed_block_selector',previous)
        old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
        actual_row=original_recipe['encodes'][0]
        actual=b.inside(recipe_path.parent,actual_row['path'])
        b.match_hash(actual,actual_row['sha256'])
        with actual.open('rb') as stream:actual_header=stream.read(148)
        check('actual official encoder header has unused2D depth1',struct.unpack_from('<I',actual_header,24)[0]==1)
        refuse('d784 actual unchanged official header RED',lambda:old.dds_header(actual),expected='straight-alpha DX10 BC7 2D contract')
        accepted_header,actual_width,actual_height=b.dds_header(actual)
        check('corrected actual unchanged official header GREEN',accepted_header==actual_header and actual_width>0 and actual_height>0)
        check('actual official DDS SHA unchanged after RED/GREEN',b.sha(actual)==actual_row['sha256'])
        before={str(p):b.sha(p)for p in (baseline/'index.json',args.colour_dds,args.prepared_input)}
        for field in ('sourceSHA256','colourDdsSHA256'):
            modified=copy.deepcopy(original_recipe);modified[field]='f'*64
            changed=recipe_path.parent/('negative-'+field+'.json')
            if changed.exists():raise ValueError('Refuse reused negative recipe')
            changed.write_text(json.dumps(modified))
            args_main.encodes=changed
            args_main.out=proofroot/('negative-refused-'+field)
            try:
                refuse('actual main refuses '+field+' mismatch',lambda:b.run(args_main),expected='Recipe source or fixed colour DDS differs')
                check('actual refused '+field+' produces no output',not args_main.out.exists())
            finally:
                changed.unlink()
        check('actual preflight controls preserve all bound source inputs',all(b.sha(p)==digest for p,digest in before.items()))
    print('PASS total',count,'scope: synthetic selection/header/error controls; actual fullpage proof pending committed export')


if __name__=='__main__':
    main()
