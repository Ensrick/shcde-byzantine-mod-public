"""Payload-qualified metadata only for clean, unloaded static packed images.

Pixels/properties/source bindings are never written. Unknown or already loaded
buffers use the original functions; native cached-key hits are forwarded too.
Every actual fast metadata call hashes current packed bytes. No bytes or Image
RNA objects are retained by this scope.
"""
from contextlib import AbstractContextManager
import hashlib
import json
import re
from types import MappingProxyType

_SEAL=object()


def _size(value):
    if type(value) not in (list,tuple) or len(value)!=2 or any(type(x) is not int or not 0<x<=65536 for x in value):
        raise ValueError('Invalid qualified image dimensions')
    return tuple(value)


def _sha(value):
    if not isinstance(value,str) or not re.fullmatch('[0-9a-f]{64}',value):raise ValueError('Invalid qualified payload SHA')
    return value


def _key(row):
    if (set(row)!={'sha256','size','channels','is_float','colorspace','alpha_mode','use_view_as_render'}
            or type(row['channels']) is not int or type(row['is_float']) is not bool
            or type(row['use_view_as_render']) is not bool or not isinstance(row['colorspace'],str)
            or not isinstance(row['alpha_mode'],str)):
        raise ValueError('Invalid seven-field native key')
    return (_sha(row['sha256']),_size(row['size']),row['channels'],row['is_float'],
            row['colorspace'],row['alpha_mode'],row['use_view_as_render'])


def _interpretation(sha,colorspace,alpha,view,half):return sha,colorspace,alpha,view,half


class QualifiedMetadata:
    def __init__(self,keys,dimensions,decoder,proof,*,_token=None):
        if _token is not _SEAL:raise ValueError('Complete original native oracle proof required')
        self.keys=MappingProxyType(dict(keys));self.dimensions=MappingProxyType(dict(dimensions))
        self.decoder=tuple(decoder);self.proof=MappingProxyType(dict(proof))

    @classmethod
    def from_oracle(cls,oracle,result):
        o=oracle['observation']
        if (oracle.get('schema')!='cat-native-image-key-oracle/1' or result.get('state')!='CLOSED'
                or not result.get('checks') or not all(v is True for v in result['checks'].values())
                or (o['unique_key_identities'],o['unique_source_hash_identities'],o['key_calls'],o['source_sha_calls'])!=(393,170,761,492)
                or len(o['native_keys'])!=393 or len(o['source_hashes'])!=170
                or not o['helpers_restored'] or o['retained_live_image_references'] or o['fast_substitutions']
                or o['retained_encoded_payload_bytes'] or o['decoded_getters_added_by_observer']
                or result.get('source_guard',{}).get('original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged') is not True
                or result.get('inventory',{}).get('sources')!=170 or result.get('inventory',{}).get('cases')!=78):
            raise ValueError('Complete393-key/170-source original oracle required')
        keys,dimensions={},{}
        def dimension(sha,size):
            sha,size=_sha(sha),_size(size)
            if sha in dimensions and dimensions[sha]!=size:raise ValueError('Conflicting qualified dimensions')
            dimensions[sha]=size
        for pointer,value in o['native_keys'].items():
            row=o['rows'][pointer];native=value['native'];encoded=row['encoded'];flags=row['flags']
            key=_key(native)
            if (value['prediction_matches'] is not True or value['proposed']!=native or row['unsupported'] is not None
                    or key[0]!=encoded['sha256'] or key[1]!=_size(encoded['size'])
                    or flags['source']!='FILE' or flags['type']!='IMAGE' or flags['is_dirty']
                    or any(flags[k] for k in ('is_multiview','is_stereo_3d','use_multiview'))):
                raise ValueError('Native key/payload oracle mismatch')
            lookup=_interpretation(key[0],key[4],key[5],key[6],flags['use_half_precision'])
            if lookup in keys and keys[lookup]!=key:raise ValueError('Conflicting qualified key storage')
            keys[lookup]=key;dimension(key[0],key[1])
        for pointer,value in o['source_hashes'].items():
            native=value['native_input'];encoded=o['rows'][pointer]['encoded']
            expected=hashlib.sha256(json.dumps(native,sort_keys=True).encode()).hexdigest()
            if (value['matches'] is not True or value['original_digest']!=expected
                    or value['proposed_digest']!=expected or native['source']!='FILE'
                    or native['packed']!=encoded['sha256'] or _size(native['size'])!=_size(encoded['size'])):
                raise ValueError('Original source SHA oracle mismatch')
            dimension(native['packed'],native['size'])
        env=oracle['preparation']['dependency_manifest']['environment']
        return cls(keys,dimensions,(env['blender_version'],env['blender_build']),
            dict(source_ref=oracle['source_ref'],key_identities=393,source_identities=170),_token=_SEAL)


class NativeImageMetadataScope(AbstractContextManager):
    def __init__(self,native,image_class,headers,catalog,*,decoder,identity):
        if not isinstance(catalog,QualifiedMetadata):raise TypeError('Qualified metadata catalog required')
        self.native,self.image_class,self.headers,self.catalog=native,image_class,headers,catalog
        self.decoder,self.identity=tuple(decoder),identity
        self.main=None;self.active=self.used=self.restored=False
        self.sha_fast=self.key_fast=self.cached_key_original=self.packed_bytes_hashed=0
        self.fallbacks={}

    def fallback(self,reason):self.fallbacks[reason]=self.fallbacks.get(reason,0)+1

    def same_main(self,image):
        if image is None:return
        current=self.identity()
        if self.main is None:self.main=current
        elif self.main!=current:raise RuntimeError('Metadata scope Main changed')

    def metadata(self,image):
        if self.decoder!=self.catalog.decoder:self.fallback('decoder');return None
        if image is None:self.fallback('none');return None
        if image.has_data:self.fallback('loaded_buffer');return None
        if image.source!='FILE' or image.type!='IMAGE' or image.is_dirty:self.fallback('nonstatic_or_dirty');return None
        if image.is_multiview or image.is_stereo_3d or image.use_multiview:self.fallback('multiple_views');return None
        packed=image.packed_file
        if packed is None or len(image.packed_files)!=1:self.fallback('not_one_packed_file');return None
        if type(packed.size) is not int or not 0<packed.size<=self.headers.MAX_BYTES:
            self.fallback('payload_bound');return None
        data=packed.data
        if len(data)!=packed.size:self.fallback('packed_length_changed');return None
        digest=hashlib.sha256(data).hexdigest();self.packed_bytes_hashed+=len(data)
        if digest not in self.catalog.dimensions:self.fallback('unqualified_payload');return None
        try:header=self.headers.parse_header(data)
        except self.headers.UnsupportedHeader as error:self.fallback('header:'+str(error));return None
        if tuple(header.size)!=self.catalog.dimensions[digest]:self.fallback('dimension_mismatch');return None
        if image.has_data or image.is_dirty:self.fallback('buffer_state_changed');return None
        return (digest,tuple(header.size),image.colorspace_settings.name,image.alpha_mode,
                bool(image.use_view_as_render),bool(image.use_half_precision))

    def __enter__(self):
        if self.used:raise RuntimeError('Metadata scope is single-use')
        self.used=self.active=True
        self.old_sha,self.old_image=self.native.sha_image,self.image_class.image
        def source(image):
            self.same_main(image);meta=self.metadata(image)
            if meta is None:return self.old_sha(image)
            digest,size,colorspace,_,_,_=meta;self.sha_fast+=1
            return self.native.c.digest(dict(size=list(size),source=image.source,colorspace=colorspace,packed=digest))
        def image_method(cache,image):
            self.same_main(image)
            if image is not None and image.as_pointer() in cache.keys:
                self.cached_key_original+=1;return self.old_image(cache,image)
            meta=self.metadata(image)
            if meta is None:return self.old_image(cache,image)
            digest,_,colorspace,alpha,view,half=meta
            key=self.catalog.keys.get(_interpretation(digest,colorspace,alpha,view,half))
            if key is None:self.fallback('unqualified_interpretation');return self.old_image(cache,image)
            pointer=image.as_pointer();cache.keys[pointer]=key
            if key not in cache.canonical:cache.canonical[key]=image
            result=cache.canonical[key]
            if result!=image:cache.reused+=1
            self.key_fast+=1
            return result
        self.wrappers=(source,image_method)
        self.native.sha_image,self.image_class.image=self.wrappers
        return self

    def __exit__(self,kind,error,traceback):
        changed=(self.native.sha_image,self.image_class.image)!=self.wrappers
        self.native.sha_image,self.image_class.image=self.old_sha,self.old_image
        self.active=False;self.restored=self.native.sha_image is self.old_sha and self.image_class.image is self.old_image
        if changed:
            failure=RuntimeError('Metadata helper binding changed while scope active')
            if error is not None:error.add_note(str(failure))
            else:raise failure
        return False

    def report(self):
        return dict(source_fast_calls=self.sha_fast,new_key_fast_calls=self.key_fast,
            cached_key_calls_original=self.cached_key_original,fallbacks=dict(self.fallbacks),
            packed_bytes_hashed=self.packed_bytes_hashed,active=self.active,helpers_restored=self.restored,
            retained_image_references=0,retained_payload_bytes=0,decoder=list(self.decoder))
