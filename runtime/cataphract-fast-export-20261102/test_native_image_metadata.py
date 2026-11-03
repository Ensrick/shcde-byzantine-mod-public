"""Small exact-method metadata controls; tiny catalog is explicitly a fixture."""
import hashlib
import importlib.util
from pathlib import Path
import sys
from types import SimpleNamespace as NS
import unittest

HERE=Path(__file__).resolve().parent


def load(name,file):
    spec=importlib.util.spec_from_file_location(name,HERE/file);m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m;spec.loader.exec_module(m);return m


subject=load('native_metadata_tested','native_image_metadata.py')
fixtures=load('metadata_key_fixtures','test_image_key_probe.py')
Image=fixtures.Image


def catalog(image):
    # Unit fixture uses the private seal. This is not native-oracle qualification.
    digest=hashlib.sha256(image.packed_file.data).hexdigest()
    key=(digest,tuple(image.dimensions),4,False,image.colorspace_settings.name,image.alpha_mode,image.use_view_as_render)
    lookup=subject._interpretation(digest,key[4],key[5],key[6],image.use_half_precision)
    return subject.QualifiedMetadata({lookup:key},{digest:tuple(image.dimensions)},('fixture','build'),
        {'fixture_only':True},_token=subject._SEAL)


class MetadataTests(unittest.TestCase):
    def setUp(self):
        self.native=fixtures.fixtures.native();self.Images=fixtures.original.Images
        self.original=(self.native.sha_image,self.Images.image);self.main=[1]
    def scope(self,authority=None,decoder=('fixture','build')):
        return subject.NativeImageMetadataScope(self.native,self.Images,fixtures.fixtures.subject,
            authority or catalog(Image()),decoder=decoder,identity=lambda:tuple(self.main))
    def restored(self,scope):
        self.assertIs(self.native.sha_image,self.original[0]);self.assertIs(self.Images.image,self.original[1])
        self.assertTrue(scope.report()['helpers_restored'])
        self.assertEqual(scope.report()['retained_payload_bytes'],0)
        self.assertEqual(scope.report()['retained_image_references'],0)

    def test_exact_digest_key_canonical_reused_and_no_decoded_getters(self):
        reference_a,reference_b=Image(pointer=1),Image(pointer=2)
        expected_sha=self.native.sha_image(reference_a);reference=self.Images()
        reference.image(reference_a);reference.image(reference_b);reference.image(reference_b)
        a,b=Image(pointer=1),Image(pointer=2);cache=self.Images();scope=self.scope()
        with scope:
            with fixtures.fixtures.controls.policy.ScopedImageBuffers(self.native,self.Images):
                self.assertEqual(self.native.sha_image(a),expected_sha)
                self.assertIs(cache.image(a),a);self.assertIs(cache.image(b),a);self.assertIs(cache.image(b),a)
        self.assertEqual(cache.keys,reference.keys);self.assertEqual(cache.reused,reference.reused)
        self.assertEqual((a.size_reads,a.channel_reads,a.float_reads),(0,0,0))
        self.assertEqual((b.size_reads,b.channel_reads,b.float_reads),(0,0,0))
        self.assertEqual(scope.sha_fast,1);self.assertEqual(scope.key_fast,2)
        self.assertEqual(scope.cached_key_original,1);self.restored(scope)

    def test_loaded_scaled_but_clean_buffer_uses_original_dimensions(self):
        image=Image();image.has_data=True;image.dimensions=[7,9]
        expected=self.native.sha_image(image);before=image.size_reads
        scope=self.scope();cache=self.Images()
        with scope:
            self.assertEqual(self.native.sha_image(image),expected)
            cache.image(image)
        self.assertEqual(cache.keys[1][1],(7,9));self.assertGreater(image.size_reads,before)
        self.assertEqual(scope.sha_fast+scope.key_fast,0)
        self.assertGreater(scope.fallbacks['loaded_buffer'],0);self.restored(scope)

    def test_dirty_generated_views_unknown_payload_and_decoder_fallback_original(self):
        changes=[lambda i:setattr(i,'is_dirty',True),lambda i:setattr(i,'source','GENERATED'),
            lambda i:setattr(i,'is_multiview',True),lambda i:setattr(i,'use_half_precision',False),
            lambda i:setattr(i,'packed_file',NS(data=fixtures.fixtures.png(4,3),size=len(fixtures.fixtures.png(4,3))))]
        for change in changes:
            image=Image();change(image);cache=self.Images();scope=self.scope()
            with scope:self.assertIs(cache.image(image),image)
            self.assertEqual(scope.key_fast,0);self.assertTrue(scope.fallbacks);self.restored(scope)
        image=Image();scope=self.scope(decoder=('unknown','decoder'))
        with scope:self.Images().image(image)
        self.assertEqual(scope.key_fast,0);self.assertIn('decoder',scope.fallbacks)

    def test_current_bytes_rehashed_each_fast_call_and_unknown_replacement_never_fast(self):
        image=Image();scope=self.scope();size=len(image.packed_file.data)
        with scope:
            self.native.sha_image(image);self.native.sha_image(image)
            self.assertEqual(scope.packed_bytes_hashed,2*size)
            image.packed_file=NS(data=fixtures.fixtures.png(5,3),size=len(fixtures.fixtures.png(5,3)))
            self.native.sha_image(image)
        self.assertEqual(scope.sha_fast,2);self.assertIn('unqualified_payload',scope.fallbacks)
        self.assertEqual(image.size_reads,1);self.restored(scope)

    def test_native_cached_key_forwarding_keeps_original_pointer_cache_behavior(self):
        image=Image();cache=self.Images();cache.image(image)
        original=cache.keys[1];image.has_data=False
        image.packed_file=NS(data=fixtures.fixtures.png(8,3),size=len(fixtures.fixtures.png(8,3)))
        scope=self.scope()
        with scope:self.assertIs(cache.image(image),image)
        self.assertEqual(cache.keys[1],original);self.assertEqual(scope.key_fast,0)
        self.assertEqual(scope.cached_key_original,1);self.assertEqual(scope.packed_bytes_hashed,0)

    def test_main_change_nested_binding_restoration_and_primary_error(self):
        scope=self.scope();primary=ValueError('primary')
        with self.assertRaises(ValueError) as caught:
            with scope:
                self.native.sha_image(Image());self.Images.image=lambda cache,image:image;raise primary
        self.assertIs(caught.exception,primary);self.assertTrue(primary.__notes__);self.restored(scope)
        scope=self.scope()
        with self.assertRaisesRegex(RuntimeError,'Main changed'):
            with scope:self.native.sha_image(Image());self.main[0]=2;self.native.sha_image(Image())
        self.restored(scope)
        with self.assertRaisesRegex(RuntimeError,'single-use'):
            with scope:pass

    def test_catalog_requires_complete_proof_and_is_immutable(self):
        with self.assertRaises(ValueError):subject.QualifiedMetadata({}, {}, ('v','b'), {})
        with self.assertRaises((ValueError,KeyError)):subject.QualifiedMetadata.from_oracle({}, {})
        value=catalog(Image())
        with self.assertRaises(TypeError):value.dimensions['new']=(1,1)
        with self.assertRaises(TypeError):value.keys['new']=()
        self.assertIsInstance(next(iter(value.keys.values()))[1],tuple)

    def test_no_input_or_native_source_properties_are_written(self):
        image=Image();before=(image.source,image.type,image.alpha_mode,image.use_view_as_render,
            image.use_half_precision,image.colorspace_settings.name,image.packed_file.data,image.has_data)
        scope=self.scope()
        with scope:self.native.sha_image(image);self.Images().image(image)
        after=(image.source,image.type,image.alpha_mode,image.use_view_as_render,
            image.use_half_precision,image.colorspace_settings.name,image.packed_file.data,image.has_data)
        self.assertEqual(before,after);self.restored(scope)


if __name__=='__main__':unittest.main()
