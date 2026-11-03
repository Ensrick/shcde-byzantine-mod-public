"""One CPU-only native-bank integration gate, not a graphics export.

Replay stored half/mm CLY fields for phase96 into export phase0. Actual full
source construction and staged geometry are used only for same-capture shadow
comparison. No RGB render, old-bank write, installation or fidelity claim.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import struct
import sys
import time
import traceback

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
FROZEN=ROOT/'art/cataphract/production/full_variants_20261028'
CORPUS=ROOT/'_work/cataphract-fast-export-20261102/codec_audit/RESULT.json'
SOURCE_PHASE=96
COMPLETED=103
MAX_JOB_BYTES=7*2**29


def sha(data):return hashlib.sha256(data).hexdigest()


def state(path):
    s=Path(path).stat()
    return dict(bytes=s.st_size,mtime_ns=s.st_mtime_ns,inode=s.st_ino,device=s.st_dev)


def json_input(path,limit=4*1024**2):
    before=state(path)
    if not 0<before['bytes']<=limit:raise ValueError('Bounded JSON input required: '+str(path))
    with Path(path).open('rb') as stream:raw=stream.read(limit+1)
    if state(path)!=before or len(raw)!=before['bytes']:raise RuntimeError('JSON input changed')
    return json.loads(raw),dict(path=str(path),sha256=sha(raw),**before)


def validate_budget(value):
    if type(value) is not int or not 0<value<=MAX_JOB_BYTES:raise RuntimeError('Replay worker requires hard Job at most3.5GiB')
    return value


def prefix_state(data,index,slots,magic):
    """Read/check/hash completed packets only; never read an uncommitted tail."""
    if type(slots) is not int or not 0<slots<=COMPLETED*8 or magic not in (b'CLY1',b'CSH1'):
        raise ValueError('Bounded completed prefix required')
    data,index=Path(data),Path(index); before_data,before_index=state(data),state(index)
    with index.open('rb') as stream:table=stream.read(slots*44)
    if len(table)!=slots*44:raise ValueError('Completed native index prefix truncated')
    end=0; digest=hashlib.sha256()
    with data.open('rb') as stream:
        for slot in range(slots):
            row=table[slot*44:(slot+1)*44];offset,length=struct.unpack('<qI',row[:12])
            if offset!=end or not 8<=length<=64*1024**2 or offset+length>before_data['bytes']:
                raise ValueError('Invalid completed native index extent')
            packet=stream.read(length)
            if len(packet)!=length or packet[:4]!=magic or hashlib.sha256(packet).digest()!=row[12:]:
                raise ValueError('Completed native packet changed')
            digest.update(packet);end+=length
    if state(data)!=before_data or state(index)!=before_index:raise RuntimeError('Native prefix changed during verification')
    return dict(data=before_data,index=before_index,slots=slots,prefix_bytes=end,
        prefix_sha256=digest.hexdigest(),index_prefix_sha256=sha(table),
        unread_data_tail_bytes=before_data['bytes']-end,unread_index_tail_bytes=before_index['bytes']-len(table))


class RetainedPhase:
    def __init__(self,manifest,render_keys,shadow_keys):
        self.manifest_path=Path(manifest).resolve()
        self.data,self.manifest_pin=json_input(self.manifest_path)
        d=self.data
        if (d.get('schema')!='cat-full-pose-lossless-codec-audit/1' or d.get('action')!='lance_walk'
                or d.get('phase')!=SOURCE_PHASE or d.get('completedPhases')!=COMPLETED
                or d.get('packets')!=592 or d.get('keys')!=74 or d.get('facings')!=8):
            raise ValueError('Only the qualified completed103/phase96 replay corpus is supported')
        self.bank=Path(d['bank']).resolve(); old_work=(ROOT/'_work/cataphract-full-variants-20261028').resolve()
        if self.bank.name!='lance_walk' or self.bank==old_work or not self.bank.is_relative_to(old_work):
            raise ValueError('Explicit retained native lance_walk input bank required')
        self.keys=tuple(render_keys)+tuple(shadow_keys)
        self.render_keys,self.shadow_keys=tuple(render_keys),tuple(shadow_keys)
        if len(set(self.keys))!=80 or len(self.render_keys)!=74 or len(self.shadow_keys)!=6:
            raise ValueError('Exact80 native bank inventory required')
        self.rows=d['packetsMetadata'];self.by_identity={}
        if len(self.rows)!=592:raise ValueError('Complete592-packet replay required')
        for sequence,row in enumerate(self.rows):
            key,face=row['key'],row['face']
            if (row['sequence']!=sequence or key not in self.render_keys or type(face) is not int
                    or not 0<=face<8 or row['slot']!=SOURCE_PHASE*8+face
                    or Path(row['file']).resolve()!=self.bank/(key+'.bin.partial')
                    or (key,face) in self.by_identity):raise ValueError('Replay packet identity/path changed')
            self.by_identity[key,face]=row
        if set(self.by_identity)!={(key,face) for key in self.render_keys for face in range(8)}:
            raise ValueError('Replay case/facing coverage incomplete')
        self.before=self.freeze()

    def freeze(self):
        started=time.monotonic()
        d,p=json_input(self.bank/'progress.json');recipe,r=json_input(self.bank/'recipe.json')
        if (d.get('phases_done')!=COMPLETED or d.get('phases_total')!=128 or d.get('action')!='lance_walk'
                or d.get('producer_commit')!=recipe.get('producer_commit')
                or recipe['action']['action']!='lance_walk' or recipe['action']['frames'][SOURCE_PHASE]!=96
                or recipe['input_catalog_sha256']!=sha((FROZEN/'inputs.json').read_bytes())):
            raise ValueError('Retained recipe/checkpoint/catalog differs from qualified phase')
        recipe_sources={}
        if not 1<=len(recipe['recipe_sha256'])<=100:raise ValueError('Bounded frozen recipe required')
        for name,expected in recipe['recipe_sha256'].items():
            if Path(name).name!=name or not name.endswith('.py'):raise ValueError('Frozen recipe path changed')
            path=FROZEN/name
            before=state(path)
            if not 0<before['bytes']<=1024**2:raise ValueError('Frozen recipe source exceeds bound')
            raw=path.read_bytes()
            if sha(raw)!=expected or state(path)!=before:raise RuntimeError('Frozen input recipe source changed')
            recipe_sources[name]=expected
        receipts={}
        for name in ('execution_policy','speed_qualification'):
            row=d[name]; path=Path(row['path']); value,pin=json_input(path)
            if pin['bytes']!=row['bytes'] or pin['sha256']!=row['sha256']:
                raise ValueError('Qualified checkpoint dependency changed')
            receipts[name]=pin
        prefixes={}
        for key in sorted(self.keys):
            data,index=self.bank/(key+'.bin.partial'),self.bank/(key+'.idx.partial')
            prefixes[key]=prefix_state(data,index,COMPLETED*8,b'CSH1' if key in self.shadow_keys else b'CLY1')
            for path in (data,index):
                historical=self.data['sourceFiles'].get(str(path))
                if historical is None:
                    # Saved JSON may retain a compatibility-junction spelling.
                    historical=next((v for k,v in self.data['sourceFiles'].items() if Path(k).resolve()==path),None)
                if historical is not None:
                    current=state(path)
                    if current['bytes']!=historical['bytes'] or current['mtime_ns']!=historical['modified_ns']:
                        raise RuntimeError('Source bank changed since qualified codec audit')
                    if path==index and historical['bytes']==COMPLETED*8*44 and prefixes[key]['index_prefix_sha256']!=historical['sha256']:
                        raise RuntimeError('Qualified native index changed')
        self.last_freeze_seconds=time.monotonic()-started
        return dict(progress=p,recipe=r,recipe_sources=recipe_sources,checkpoint_dependencies=receipts,prefixes=prefixes)

    def verify(self):
        if self.freeze()!=self.before:raise RuntimeError('Protected retained103-pose prefix changed')
        _,pin=json_input(self.manifest_path)
        if pin!=self.manifest_pin:raise RuntimeError('Replay qualification manifest changed')
        return dict(unchanged=True,qa_seconds=self.last_freeze_seconds,completed_phases=COMPLETED,
                    prefix_bytes=sum(v['prefix_bytes'] for v in self.before['prefixes'].values()))

    def packet(self,key,face):
        row=self.by_identity[key,face];end=self.before['prefixes'][key]['prefix_bytes']
        if (type(row['offset']) is not int or type(row['packetBytes']) is not int
                or not 0<=row['offset']<end or not 16<=row['packetBytes']<=64*1024**2
                or row['offset']+row['packetBytes']>end):raise ValueError('Replay selected extent outside completed prefix')
        with (self.bank/(key+'.idx.partial')).open('rb') as stream:
            stream.seek(row['slot']*44);entry=stream.read(44)
        if (len(entry)!=44 or struct.unpack('<qI',entry[:12])!=(row['offset'],row['packetBytes'])
                or entry[12:].hex()!=row['sha256']):raise RuntimeError('Qualified phase96 physical index differs')
        with (self.bank/(key+'.bin.partial')).open('rb') as stream:
            stream.seek(row['offset']);packet=stream.read(row['packetBytes'])
        if len(packet)!=row['packetBytes'] or sha(packet)!=row['sha256']:raise RuntimeError('Qualified selected packet changed')
        return packet


class ReplayCapture:
    def __init__(self,capture,retained,render_keys,snapshot,np,reader):
        self.source,self.retained,self.render_keys,self._snapshot,self.np,self.reader=capture,retained,tuple(render_keys),snapshot,np,reader
        self.cases=capture.cases;self.base_cases={key:capture.cases[key] for key in render_keys}
        self.entry_views={key+'__face_'+str(face):(key,face) for key in render_keys for face in range(8)}
        self.snapshot_calls=0
    def __getattr__(self,name):return getattr(self.source,name)
    def snapshot(self,frame):
        if frame!=SOURCE_PHASE or self.snapshot_calls:raise ValueError('Replay owns one authoritative source96 snapshot')
        self._snapshot(self.source,frame);self.snapshot_calls+=1
    def stream_fields(self,consume,*,mode):
        if mode!='pbr2x' or self.snapshot_calls!=1 or self.phase!=SOURCE_PHASE:
            raise RuntimeError('Source96 snapshot must precede retained field replay')
        count=0
        # Exercise canonical spool ordering using the reverse qualified input order.
        for row in reversed(self.retained.rows):
            key,face=row['key'],row['face']
            packet=self.retained.packet(key,face)
            rgba,depth,team,origin=self.reader(packet,self.np)
            arrays=tuple(value.view() for value in (rgba,depth,team))
            for value in arrays:value.flags.writeable=False
            metadata=dict(case=key,phase=SOURCE_PHASE,facing=face,scale=2,origin=list(origin),
                representation='pbr2x',field_source='Retained quantized CLY1 replay; NO_RGB_RENDER')
            consume((key,SOURCE_PHASE,face),*arrays,origin,metadata);count+=1
            del packet,rgba,depth,team,arrays,value
        return dict(views=count,rgb_rendered=False,replay_order='reverse-qualified-metadata')


def fresh_bank_directory(out,input_bank):
    path=Path(out).resolve()/'banks';input_bank=Path(input_bank).resolve()
    if path.exists() or path==input_bank or path.is_relative_to(input_bank) or input_bank.is_relative_to(path):
        raise ValueError('Fresh separate output banks required; never resume/truncate input banks')
    path.mkdir();return path


def closed_index(directory,key):
    data,index=Path(directory)/(key+'.bin'),Path(directory)/(key+'.bin.idx')
    with index.open('rb') as stream:table=stream.read(8+8*44+1)
    if len(table)!=8+8*44 or struct.unpack('<4sI',table[:8])!=(b'CIX1',8):raise ValueError('Closed CIX1 eight-slot table required')
    rows=[];end=0
    for face in range(8):
        row=table[8+face*44:8+(face+1)*44];offset,length=struct.unpack('<qI',row[:12])
        if offset!=end or not 8<=length<=64*1024**2:raise ValueError('Closed bank offsets are not canonical')
        rows.append((face,offset,length,row[12:]));end+=length
    if end!=data.stat().st_size:raise ValueError('Closed bank has trailing or missing bytes')
    return data,rows


def closed_packets(directory,key):
    data,rows=closed_index(directory,key)
    with data.open('rb') as stream:
        for face,offset,length,digest in rows:
            packet=stream.read(length)
            if len(packet)!=length or hashlib.sha256(packet).digest()!=digest:raise ValueError('Closed bank packet hash differs')
            yield face,packet


def closed_packet(directory,key,face):
    if type(face) is not int or not 0<=face<8:raise ValueError('Native face0..7 required')
    data,rows=closed_index(directory,key);_,offset,length,digest=rows[face]
    with data.open('rb') as stream:stream.seek(offset);packet=stream.read(length)
    if len(packet)!=length or hashlib.sha256(packet).digest()!=digest:raise ValueError('Closed packet changed')
    return packet


def verify_banks(directory,retained,keys,shadow_keys,decode):
    rows=[];render_count=shadow_count=0
    for key in sorted(keys):
        for face,packet in closed_packets(directory,key):
            expected=b'CSH1' if key in shadow_keys else b'CLY1'
            if packet[:4]!=expected:raise ValueError('Closed bank native magic changed')
            row=dict(key=key,face=face,bytes=len(packet),sha256=sha(packet))
            if expected==b'CLY1':
                old=retained.packet(key,face);header,raw=decode(packet);old_header,old_raw=decode(old)
                if header!=old_header or raw!=old_raw:raise RuntimeError('Replayed native header/pixel payload changed')
                row.update(header_exact=True,raw_exact=True,raw_bytes=len(raw));render_count+=1
            else:shadow_count+=1
            rows.append(row)
    if (render_count,shadow_count)!=(592,48):raise RuntimeError('Closed80-bank coverage incomplete')
    return dict(banks=80,slots_per_bank=8,render_packets=render_count,shadow_packets=shadow_count,packets=rows)


def publish(out,result):
    path=Path(out)/'MANIFEST.json';pending=path.with_suffix('.pending')
    pending.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8');pending.replace(path)


def close_resources(resources,errors):
    for label,resource in resources:
        if resource is not None:
            try:resource.close()
            except Exception as error:errors.append(label+': '+repr(error))


def main():
    parser=argparse.ArgumentParser()
    for name in ('start-token','out','scratch','cache','dll','build-manifest','python'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--source-ref',required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);sys.path.insert(0,str(HERE))
    from hybrid_batch_probe import validate_paths,pin_sources,source_paths,StageLog,current_memory_sampler
    from material_probe import await_start
    from execution_inputs import ExecutionInputs
    out,scratch,cache=validate_paths(args.out,args.scratch,args.cache)
    own=[HERE/name for name in ('phase_replay_probe.py','native_packet_read.py','phase_export.py',
        'phase_spool.py','packet_pipeline.py','shadow_client.py','shadow_service.py','shadow_raster.py',
        'execution_inputs.py','native_shadow/bridge.py','native_shadow/build.py','native_shadow/batch.c',
        'native_shadow/pillow_polygon.inc','native_shadow/LICENSE.Pillow')]
    own.append(FROZEN.parent/'first_test_20261022/fast_shadow.py')
    pins=pin_sources(args.source_ref,paths=source_paths()+own)
    execution=ExecutionInputs(ROOT,args.source_ref,'lance_walk')
    await_start(args.start_token);budget=validate_budget(json.loads(args.start_token.read_text())['jobCommitLimitBytes'])
    from shadow_service import verify_build
    out.mkdir(parents=True,exist_ok=True);sample,startup=current_memory_sampler();stages=StageLog(out/'stages.jsonl',sample)
    cap=boundary=retained=client=oracle=None;writers={};result=dict(complete=False,errors=[],cleanup_errors=[],
        NO_RGB_RENDER=True,quality_equivalence_verified=False,installed=False,export_phase=0,source_phase=96,
        isolated_new_bank_writes=True,protected_input_bank_written=False,
        hard_job_limit_bytes=budget,memory_startup=startup)
    try:
        import bpy
        import numpy as np
        from selective import staged
        from assembly_probe import (full_capture_class,shadow_catalog,freeze_snapshot_boundary,
            clear_owned_snapshot)
        from hybrid_batch import inventory_cases
        from native_packet_read import decode,fields
        from phase_export import PhaseExporter
        from shadow_client import ShadowClient
        from source_refs import load_prepared
        from view_probe import verified_preparation
        def loaded():return [Path(m.__file__) for m in list(sys.modules.values())
            if isinstance(getattr(m,'__file__',None),str) and Path(m.__file__).is_relative_to(ROOT) and Path(m.__file__).suffix=='.py']
        pins.update(pin_sources(args.source_ref,paths=loaded()))
        render_keys=tuple(inventory_cases());_,shadow_keys=shadow_catalog()
        stages('before_retained_prefix_qa');retained=RetainedPhase(CORPUS,render_keys,shadow_keys)
        result['input_prefix_before']=retained.before;result['input_qa_initial_seconds']=retained.last_freeze_seconds
        stages('after_retained_prefix_qa')
        result['native_build']=dict(zip(('dll_sha256','receipt_sha256'),(v.hex() for v in verify_build(args.dll,args.build_manifest))))
        identity=lambda:(bpy.data.filepath,tuple((s.name,s.as_pointer()) for s in bpy.data.scenes))
        def hit_only(path,root,loadout,**kwargs):
            def refuse():raise RuntimeError('Replay requires existing prepared cache HIT')
            return load_prepared(path,root,loadout,discovery_context_factory=refuse)
        prepared,preparation=verified_preparation(hit_only,cache,ROOT,sys.modules['loadout'],identity)
        if not preparation['first']['hit']:raise RuntimeError('Prepared references must HIT')
        item=next(row for row in json.loads((FROZEN/'inputs.json').read_text())['actions'] if row['action']=='lance_walk')
        spec=importlib.util.spec_from_file_location('cat_replay_original_export',FROZEN/'export_action.py')
        original=importlib.util.module_from_spec(spec);spec.loader.exec_module(original)
        if args.python.resolve()!=Path(original.PYTHON).resolve():raise ValueError('Native and frozen oracle must use original qualified Python')
        stages('before_constructor');cap=full_capture_class(staged)(item,scratch,prepared=prepared);stages('after_constructor')
        if len(cap.sources)!=170 or len(cap.cases)!=78 or cap.clones or cap.tiles:raise RuntimeError('Exact full170/78 untiled constructor required')
        execution.verify('after-construction');pins.update(pin_sources(args.source_ref,paths=loaded()))
        result['source_guard_before']=cap.verify();result['preparation']=preparation
        boundary=freeze_snapshot_boundary(cap,objects=bpy.data.objects,meshes=bpy.data.meshes,main_identity=identity)
        proxy=ReplayCapture(cap,retained,render_keys,staged.StagedNativeCapture.snapshot,np,fields)
        directory=fresh_bank_directory(out,retained.bank)
        for key in (*render_keys,*shadow_keys):writers[key]=original.Writer(directory,key,0)
        client=ShadowClient(args.python,args.dll,args.build_manifest,out/'native-client',max_job_bytes=MAX_JOB_BYTES)
        result['native_client_ready']=client.ready
        stages('before_phase_export');result['phase_export']=PhaseExporter(proxy,writers,client,out/'spool').export_phase(0,96)
        stages('after_phase_export');client.close()
        result['closed_banks']=[writer.finish(8) for writer in writers.values()]
        result['bank_verification']=verify_banks(directory,retained,(*render_keys,*shadow_keys),shadow_keys,decode)
        # Oracle starts after native service closes: no unnecessary child overlap.
        oracle=original.Shadow(out);proof=[]
        for face in range(8):
            for output,source in shadow_keys.items():
                packet=closed_packet(directory,output,face)
                expected=oracle.packet(proxy,source,face)
                if packet!=expected:
                    (out/(output+'_f'+str(face)+'_native.csh')).write_bytes(packet)
                    (out/(output+'_f'+str(face)+'_oracle.csh')).write_bytes(expected)
                    raise RuntimeError('Same-capture native shadow differs from original Pillow: '+output+':'+str(face))
                proof.append(dict(key=output,source_case=source,face=face,sha256=sha(packet),bytes=len(packet)))
        result['same_capture_shadow_oracle']=dict(exact=True,packets=proof,source_frame=cap.phase)
        oracle.close();result['source_guard_after']=cap.verify();execution.verify('before-close')
        result['complete']=True
    except Exception as error:
        result['errors'].append(repr(error));(out/'FAILED.log').write_text(traceback.format_exc(),encoding='utf-8')
    finally:
        close_resources((('native_client',client),('original_shadow',oracle),*writers.items()),result['cleanup_errors'])
        if cap is not None:
            try:result['source_guard_final']=cap.verify()
            except Exception as error:result['cleanup_errors'].append('source_guard: '+repr(error))
            if boundary is not None:
                try:result['snapshot_cleanup']=clear_owned_snapshot(cap,boundary,objects=bpy.data.objects,meshes=bpy.data.meshes,main_identity=identity)
                except Exception as error:result['cleanup_errors'].append('snapshot: '+repr(error))
        if retained is not None:
            try:result['input_prefix_after']=retained.verify()
            except Exception as error:result['cleanup_errors'].append('protected_bank: '+repr(error))
        try:
            execution.verify('final-close')
            if pin_sources(args.source_ref,paths=[ROOT/p for p in pins])!=pins:raise RuntimeError('Executed helper/source changed')
            actual=dict(zip(('dll_sha256','receipt_sha256'),(v.hex() for v in verify_build(args.dll,args.build_manifest))))
            if result.get('native_build') is not None and actual!=result['native_build']:raise RuntimeError('Pinned native DLL/BUILD changed')
            result['native_build_after']=actual
        except Exception as error:result['cleanup_errors'].append('input_source_bookend: '+repr(error))
        if result['cleanup_errors']:result['complete']=False
        result.update(schema='cat-one-phase-replay-integration/1',source_ref=args.source_ref,source_files=pins,
            execution_inputs=execution.receipt(),stage_memory=stages.summary(),
            limits='Replay validates native80-bank transport and same-source shadow raster only; no RGB render/fidelity/installation/full45-minute throughput claim.')
        stages.close();publish(out,result)
    if not result['complete']:raise RuntimeError('Phase replay gate failed; inspect retained MANIFEST/FAILED evidence')
    print(json.dumps(dict(manifest=str(out/'MANIFEST.json'),complete=True,NO_RGB_RENDER=True)))


if __name__=='__main__':main()
