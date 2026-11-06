"""Fixed diagnostic fallback on one owned metadata-scope instance only."""
import hashlib
import struct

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

    def __call__(self,image):
        need(not self.closed and self.scope.active,'Closed target metadata fallback')
        if image is None or not image.name.startswith(FAMILY):return self.original(image)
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
        self.seen[key]=image.name;self.hits+=1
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
