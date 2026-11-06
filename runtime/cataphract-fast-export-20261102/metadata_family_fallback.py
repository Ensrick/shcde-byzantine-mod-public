"""Fixed diagnostic fallback on one owned metadata-scope instance only."""
import hashlib
import struct
from pathlib import Path

from image_headers import parse_header
from native_image_metadata import NativeImageMetadataScope

FAMILY='Red_Chi_Rho_sign.png'
PAYLOAD_SHA='63f4ea3c9e1feddef0315feb1872fc732e7ce511e23697b4cd3e25061771ffa1'
PAYLOAD_BYTES=111634
MAX_IDS=9


def need(value,message):
    if not value:raise RuntimeError(message)


class TargetOriginalGetters:
    """Return None through the existing wrappers after bounded packed proof."""
    def __init__(self,scope):
        need(type(scope)is NativeImageMetadataScope and scope.active,'Exact active owned metadata scope required')
        self.scope,self.original=scope,scope.metadata
        self.had_override='metadata'in vars(scope);self.prior_override=vars(scope).get('metadata')
        self.hits,self.seen,self.closed=0,{},False
        scope.metadata=self

    def validate(self,image):
        """Fresh packed proof only; no seen/hit changes or decoded getters."""
        if image is None or not image.name.startswith(FAMILY):return None
        key=(int(image.as_pointer()),int(getattr(image,'session_uid',0)))
        need(key in self.seen or len(self.seen)<MAX_IDS,'Fixed image family exceeds nine unique IDs')
        need(image.source=='FILE'and image.type=='IMAGE'and not image.is_dirty
            and not image.is_multiview and not image.is_stereo_3d and not image.use_multiview,
            'Fixed static clean packed target family required')
        packed=image.packed_file
        need(packed is not None and len(image.packed_files)==1 and type(packed.size)is int
            and packed.size==PAYLOAD_BYTES,'Fixed target packed byte count required')
        data=packed.data
        need(type(data)is bytes and len(data)==PAYLOAD_BYTES and hashlib.sha256(data).hexdigest()==PAYLOAD_SHA,
            'Fixed target packed bytes changed')
        header=parse_header(data)
        need(header.format=='PNG'and header.size==[2000,2000]
            and struct.unpack_from('>IIBBBBB',data,16)[:3]==(2000,2000,8),
            'Fixed 2000-square eight-bit PNG with qualified four-channel native decode required')
        return key,image.name

    def observe(self,image):
        need(not self.closed and self.scope.active,'Closed target metadata fallback')
        observation=self.validate(image)
        if observation is not None:self.seen[observation[0]]=observation[1]
        return observation

    def __call__(self,image):
        if self.observe(image)is None:return self.original(image)
        self.hits+=1
        self.scope.fallback('diagnostic_target_original_getters')
        return None # Existing source/image wrappers invoke their exact originals.

    def close(self,*,cache_keys=()):
        if not self.closed:
            changed=self.scope.metadata is not self
            if self.had_override:self.scope.metadata=self.prior_override
            else:vars(self.scope).pop('metadata',None)
            self.closed=True
            need(not changed and self.scope.metadata==self.original,'Owned metadata method changed; original restored')
        pointers={pointer for pointer,uid in self.seen}
        return dict(family=FAMILY+'*',hits=self.hits,unique_image_ids=len(self.seen),
            source_key_count=len(pointers.intersection(cache_keys)),oracle_family_id_ceiling=MAX_IDS,
            payload_sha256=PAYLOAD_SHA,packed_bytes=PAYLOAD_BYTES,dimensions=[2000,2000],
            qualified_native_channels=4,bits=8,closed=self.closed,method_restored=self.scope.metadata==self.original,
            retained_payload_bytes=0,full_metadata_off=False,scope='Only fixed Red-prefixed images; other names use unchanged metadata method')


class FamilyImageBuffers:
    """Own one child-local factory substitution; original release for all others."""
    def __init__(self,policy,target):
        need(type(target)is TargetOriginalGetters and not target.closed,'Owned active target validator required')
        original=policy.ScopedImageBuffers
        expected=next(p for p in Path(__file__).resolve().parents if (p/'.git').exists())/'runtime/cataphract-low-memory-pilot-20261029/policy.py'
        need(isinstance(original,type)and original.__name__=='ScopedImageBuffers'
            and Path(original.release.__code__.co_filename).resolve()==expected,
            'Exact original child image-buffer factory required')
        self.policy,self.target,self.original=policy,target,original
        self.closed=False;self.retained_calls=self.family_calls=self.other_freed=0;self.retained_ids=set()
        owner=self
        class RetainedFamily(original):
            def release(self,image):
                owner.check()
                observation=owner.target.observe(image)
                if observation is not None:
                    owner.family_calls+=1
                    if image.has_data:
                        owner.retained_calls+=1;owner.retained_ids.add(observation[0])
                    return
                before=self.released
                super().release(image)
                owner.other_freed+=self.released-before
        self.factory=RetainedFamily
        policy.ScopedImageBuffers=self.factory

    def check(self):
        need(not self.closed and self.policy.ScopedImageBuffers is self.factory,
            'Owned child image-buffer factory changed')

    def close(self):
        if not self.closed:
            changed=self.policy.ScopedImageBuffers is not self.factory
            self.policy.ScopedImageBuffers=self.original;self.closed=True
            need(not changed,'Foreign image-buffer factory changed; original restored')
        return dict(family=FAMILY+'*',closed=self.closed,factory_restored=self.policy.ScopedImageBuffers is self.original,
            validated_family_release_calls=self.family_calls,retained_release_calls=self.retained_calls,
            unique_retained_image_ids=len(self.retained_ids),other_buffers_freed=self.other_freed,
            retained_image_references=0,retained_payload_bytes=0,maximum_family_ids=MAX_IDS,
            scope='Decoded buffers retained by existing Image IDs, not by this helper; no pixels or source properties changed')
