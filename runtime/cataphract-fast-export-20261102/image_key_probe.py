"""Observe exact constructor image keys; never substitute predicted metadata.

Blender4.4 official rna_image.cc describes channels/is_float as ImBuf state.
format_png.cc + oiio/openimageio_support.cc + allocimbuf.cc select float for
16-bit PNG and allocate four channels; jpeg.cc allocates four-channel bytes.
Actual native keys remain the oracle, including any decoder/state exceptions.
"""
import argparse
from contextlib import AbstractContextManager
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
MAX_IMAGES=1024
MAX_JSON=16*1024**2
PRIMARY_ROOT='https://github.com/blender/blender/blob/v4.4.0/source/blender/'
PRIMARY_SOURCES=[PRIMARY_ROOT+p for p in ('makesrna/intern/rna_image.cc','imbuf/intern/format_png.cc',
    'imbuf/intern/oiio/openimageio_support.cc','imbuf/intern/jpeg.cc','imbuf/intern/allocimbuf.cc')]


def plain_key(key):
    if (type(key) is not tuple or len(key)!=7 or not isinstance(key[0],str)
            or len(key[1])!=2 or type(key[2]) is not int or type(key[3]) is not bool
            or not all(type(v) is int for v in key[1])):
        raise ValueError('Original native image key schema changed')
    return dict(sha256=key[0],size=list(key[1]),channels=key[2],is_float=key[3],
        colorspace=key[4],alpha_mode=key[5],use_view_as_render=key[6])


def flags(image):
    if image is None:return None
    return dict(source=image.source,type=image.type,is_dirty=bool(image.is_dirty),
        colorspace=image.colorspace_settings.name,alpha_mode=image.alpha_mode,use_view_as_render=bool(image.use_view_as_render),
        is_multiview=bool(image.is_multiview),is_stereo_3d=bool(image.is_stereo_3d),use_multiview=bool(image.use_multiview),
        use_half_precision=bool(image.use_half_precision))


def encoded_metadata(image,headers):
    state=flags(image)
    if state['source']!='FILE' or state['type']!='IMAGE' or state['is_dirty']:
        raise headers.UnsupportedHeader('nonstatic_or_dirty')
    if state['is_multiview'] or state['is_stereo_3d'] or state['use_multiview']:
        raise headers.UnsupportedHeader('multiple_views')
    packed=image.packed_file
    if packed is None or len(image.packed_files)!=1:raise headers.UnsupportedHeader('not_one_packed_file')
    if type(packed.size) is not int or not 0<packed.size<=headers.MAX_BYTES:raise headers.UnsupportedHeader('payload_bound')
    data=packed.data
    if len(data)!=packed.size:raise headers.UnsupportedHeader('packed_length_changed')
    header=headers.parse_header(data)
    return dict(sha256=hashlib.sha256(data).hexdigest(),bytes=len(data),format=header.format,size=header.size,
        png_bit_depth=data[24] if header.format=='PNG' else None,
        predicted_channels=4,predicted_is_float=header.format=='PNG' and data[24]==16)


class ImageKeyOracle(AbstractContextManager):
    def __init__(self,native,image_class,headers,identity):
        self.native,self.image_class,self.headers,self.identity=native,image_class,headers,identity
        self.rows,self.keys,self.source_hashes,self.references={},{},{},{}
        self.bindings={};self.stack=[];self.main=None
        self.key_calls=self.sha_calls=self.unsupported_calls=0
        self.restored=False

    def same_main(self):
        actual=self.identity()
        if self.main is None:self.main=actual
        elif actual!=self.main:raise RuntimeError('Image oracle Main changed after first image observation')

    def row(self,image):
        self.same_main();pointer=int(image.as_pointer());key=str(pointer)
        if key in self.rows:
            if image!=self.references[key]:raise RuntimeError('Image oracle identity recycled')
            if flags(image)!=self.rows[key]['flags']:raise RuntimeError('Image interpretation changed during oracle')
            return key,self.rows[key]
        if len(self.rows)>=MAX_IMAGES:raise ValueError('Image oracle live identity bound exceeded')
        row=dict(pointer=pointer,name=image.name,flags=flags(image),encoded=None,unsupported=None)
        try:row['encoded']=encoded_metadata(image,self.headers)
        except self.headers.UnsupportedHeader as error:row['unsupported']=str(error)
        self.rows[key],self.references[key]=row,image
        return key,row

    def __enter__(self):
        self.old_sha,self.old_digest,self.old_image=self.native.sha_image,self.native.c.digest,self.image_class.image
        def digest(value):
            result=self.old_digest(value)
            if self.stack:self.stack[-1].append(copy.deepcopy(value))
            return result
        def source(image):
            self.sha_calls+=1;capture=[];self.stack.append(capture)
            try:result=self.old_sha(image)
            finally:self.stack.pop()
            if len(capture)!=1 or set(capture[0])!={'size','source','colorspace','packed'}:
                raise ValueError('Original sha_image digest input schema changed')
            key,row=self.row(image);value=capture[0]
            observed=dict(native_input=value,original_digest=result)
            encoded=row['encoded']
            if encoded:
                proposed=dict(size=encoded['size'],source=row['flags']['source'],colorspace=row['flags']['colorspace'],packed=encoded['sha256'])
                proposed_digest=self.old_digest(proposed)
                observed.update(proposed_digest=proposed_digest,matches=(value==proposed and result==proposed_digest))
            else:observed.update(proposed_digest=None,matches=None)
            if key in self.source_hashes and self.source_hashes[key]!=observed:
                raise RuntimeError('Original source image hash changed during constructor')
            self.source_hashes[key]=observed
            return result
        def image_method(cache,image):
            self.key_calls+=1
            result=self.old_image(cache,image)  # Exact original method, unchanged return.
            if image is None:self.unsupported_calls+=1;return result
            key,row=self.row(image);native_key=cache.keys.get(image.as_pointer())
            if native_key is None:self.unsupported_calls+=1;return result
            actual=plain_key(native_key);encoded=row['encoded']
            observed=dict(native=actual,prediction_matches=None)
            if encoded:
                proposed=dict(sha256=encoded['sha256'],size=encoded['size'],channels=encoded['predicted_channels'],
                    is_float=encoded['predicted_is_float'],colorspace=row['flags']['colorspace'],
                    alpha_mode=row['flags']['alpha_mode'],use_view_as_render=row['flags']['use_view_as_render'])
                observed.update(proposed=proposed,prediction_matches=actual==proposed)
            if key in self.keys and self.keys[key]!=observed:raise RuntimeError('Native key changed for a live image identity')
            self.keys[key]=observed
            binding=str(id(cache))+':'+key
            pointer=int(result.as_pointer()) if result is not None else None
            if binding in self.bindings and self.bindings[binding]!=pointer:raise RuntimeError('Native canonical image result changed')
            self.bindings[binding]=pointer
            self.same_main()
            return result
        self.wrappers=(source,digest,image_method)
        self.native.sha_image,self.native.c.digest,self.image_class.image=self.wrappers
        return self

    def __exit__(self,kind,error,traceback):
        changed=(self.native.sha_image,self.native.c.digest,self.image_class.image)!=self.wrappers
        self.native.sha_image,self.native.c.digest,self.image_class.image=self.old_sha,self.old_digest,self.old_image
        self.references.clear();self.stack.clear()
        self.restored=(self.native.sha_image is self.old_sha and self.native.c.digest is self.old_digest
                       and self.image_class.image is self.old_image)
        if changed:
            failure=RuntimeError('Image oracle helper binding changed while active')
            if error is not None:error.add_note(str(failure))
            else:raise failure
        return False

    def report(self):
        return dict(rows=self.rows,native_keys=self.keys,source_hashes=self.source_hashes,
            canonical_bindings=self.bindings,key_calls=self.key_calls,source_sha_calls=self.sha_calls,
            unique_key_identities=len(self.keys),unique_source_hash_identities=len(self.source_hashes),
            unsupported_key_calls=self.unsupported_calls,helpers_restored=self.restored,
            retained_live_image_references=len(self.references),retained_encoded_payload_bytes=0,
            decoded_getters_added_by_observer=0,fast_substitutions=0,main_identity=self.main)


def native_bindings(capture):
    result=[]
    for material in capture.materials.values():
        for node in material.node_tree.nodes:
            if node.type!='TEX_IMAGE' or node.image is None:continue
            image=node.image;key=capture.images.keys.get(image.as_pointer())
            if key is None or capture.images.canonical[key]!=image:
                raise RuntimeError('Actual PBR image binding differs from original canonical method')
            result.append(dict(material=material.name,node=node.name,image=int(image.as_pointer())))
    return result


def write_json(profile,path,value):
    data=json.dumps(value,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode()
    if len(data)>MAX_JSON:raise ValueError('Image key oracle JSON exceeds16MiB')
    profile.publish(path,data)


def main():
    parser=argparse.ArgumentParser()
    for name in ('start-token','out','scratch'):parser.add_argument('--'+name,required=True,type=Path)
    parser.add_argument('--source-ref',required=True)
    parser.add_argument('--cache',type=Path,default=ROOT/'_work/cataphract-fast-export-20261102/prepared/references.cpr')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);sys.path.insert(0,str(HERE))
    import assembly_probe as assembly
    budget=assembly.await_budget(args.start_token)
    if budget>4*1024**3:raise RuntimeError('Image key oracle requires a hard Job cap at most4GiB')
    sources=assembly.committed_sources(args.source_ref);owned={}
    for name in ('image_key_probe.py','execution_inputs.py','constructor_profile.py','image_headers.py'):
        path=HERE/name;logical=path.relative_to(ROOT).as_posix();raw=path.read_bytes()
        canonical=subprocess.check_output(['git','-C',str(ROOT),'show',args.source_ref+':'+logical],creationflags=subprocess.CREATE_NO_WINDOW)
        if raw.replace(b'\r\n',b'\n')!=canonical:raise RuntimeError('Uncommitted image oracle helper: '+logical)
        owned[logical]=raw;sources[logical]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
    out,scratch=args.out.resolve(),args.scratch.resolve();work=(ROOT/'_work').resolve();native_work=work/'cataphract-full-variants-20261028'
    if (out==work or not out.is_relative_to(work) or scratch==native_work or not scratch.is_relative_to(native_work)
            or out==scratch or out.is_relative_to(scratch) or scratch.is_relative_to(out)
            or not args.cache.resolve().is_relative_to(work/'cataphract-fast-export-20261102')):
        raise ValueError('Separate owned image oracle output/scratch/cache required')
    out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()) or (scratch.exists() and any(scratch.iterdir())):raise ValueError('Preserve prior oracle/scratch evidence')
    from execution_inputs import ExecutionInputs
    execution=ExecutionInputs(ROOT,args.source_ref,'lance_walk')
    import constructor_profile as profile
    import image_headers as headers
    import bpy
    import selective
    from source_refs import load_prepared
    loadout=sys.modules['loadout'];native=loadout.n
    prepared,preparation=load_prepared(args.cache,ROOT,loadout,discovery_context_factory=profile.refuse_discovery)
    if preparation.get('hit') is not True:raise RuntimeError('Actual prepared cache HIT required')
    cache=selective.staged.efficient.speed_capture.cache
    if (Path(native.sha_image.__code__.co_filename).resolve()!=ROOT/'art/cataphract/review/relaxed_idle_r109/native.py'
            or Path(cache.Images.image.__code__.co_filename).resolve()!=assembly.FROZEN/'image_reuse.py'):
        raise RuntimeError('Exact original native image functions required')
    item=next(v for v in json.loads((assembly.FROZEN/'inputs.json').read_text())['actions'] if v['action']=='lance_walk')
    Full=assembly.full_capture_class(selective.staged)
    identity=lambda:(bpy.data.filepath,tuple((s.name,int(s.as_pointer())) for s in bpy.data.scenes))
    observer=ImageKeyOracle(native,cache.Images,headers,identity)
    capture=None;error=None;started=time.monotonic()
    try:
        with observer:capture=Full(item,scratch,prepared=prepared)
    except BaseException as failure:error=failure
    elapsed=time.monotonic()-started;observed=observer.report();close_errors=[]
    try:
        write_json(profile,out/'ORACLE.json',dict(schema='cat-native-image-key-oracle/1',source_ref=args.source_ref,sources=sources,
            execution_inputs=execution.receipt(),preparation=preparation,constructor_observed_seconds=elapsed,
            observation_overhead_isolated=False,primary_decoder_sources=PRIMARY_SOURCES,observation=observed))
    except BaseException as failure:
        close_errors.append(str(failure))
        if error is None:error=failure
        else:error.add_note('Oracle publication error: '+str(failure))
    inventory=guard=None;bindings=[]
    try:
        if capture is not None:
            inventory=profile.native_inventory(capture);bindings=native_bindings(capture)
    except BaseException as failure:
        close_errors.append(str(failure));error=error or failure
    try:
        if capture is not None:guard=capture.verify()
    except BaseException as failure:
        close_errors.append(str(failure));error=error or failure
    try:
        execution.verify('after_image_oracle')
    except BaseException as failure:
        close_errors.append(str(failure));error=error or failure
    try:
        if assembly.committed_sources(args.source_ref)!={k:v for k,v in sources.items() if k not in owned}:
            raise RuntimeError('Image oracle assembly closure changed')
        if any((ROOT/k).read_bytes()!=raw for k,raw in owned.items()):raise RuntimeError('Image oracle source changed')
    except BaseException as failure:
        close_errors.append(str(failure));error=error or failure
    checks=dict(all393_key_identities=observed['unique_key_identities']==393,all170_source_identities=observed['unique_source_hash_identities']==170,
        logical_key761=observed['key_calls']==761,logical_source492=observed['source_sha_calls']==492,
        every_key_prediction=all(r['prediction_matches'] is True for r in observed['native_keys'].values()),
        every_source_prediction=all(r['matches'] is True for r in observed['source_hashes'].values()),
        restored=observed['helpers_restored'],no_retained_images=observed['retained_live_image_references']==0,
        original_guard=bool(guard and guard['original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged']))
    if not all(checks.values()) and error is None:error=RuntimeError('Image key oracle incomplete or mismatched; no qualification')
    try:
        write_json(profile,out/'RESULT.json',dict(schema='cat-native-image-key-oracle-result/1',state='CLOSED' if error is None else 'FAILED',
            checks=checks,inventory=inventory,source_guard=guard,execution_inputs=execution.receipt(),actual_native_bindings=bindings,
            close_errors=close_errors,error=None if error is None else type(error).__name__+': '+str(error),
            helper_fastpath_promoted=False,render_calls=0,installed=False))
    except BaseException as failure:
        if error is None:error=failure
        else:error.add_note('Oracle closure receipt error: '+str(failure))
    if error is not None:raise error
    print(json.dumps(dict(state='CLOSED',oracle=str(out/'ORACLE.json'),unique_keys=len(observed['native_keys']))),flush=True)


if __name__=='__main__':main()
