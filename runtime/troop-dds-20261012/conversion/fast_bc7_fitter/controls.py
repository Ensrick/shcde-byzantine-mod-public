"""Independent tiny-block decoder/fitter controls. No atlas or game operations."""
import argparse
import hashlib
import importlib.util
import stat
import types
import io
import json
import math
import os
from pathlib import Path
import struct
import subprocess
import sys
sys.dont_write_bytecode = True
os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['OMP_NUM_THREADS'] = '1'

if not globals().get('_CAPTURED_STAGE', False):
    _captured = Path(__file__).read_bytes()
    _raw_sha = hashlib.sha256(_captured).hexdigest()
    if Path(__file__).read_bytes() != _captured: raise RuntimeError('Own source changed before captured execution')
    _scope = {'__name__': __name__, '__file__': str(Path(__file__).absolute()), '_CAPTURED_STAGE': True, '_CAPTURED_SELF': _captured, '_RAW_BOOTSTRAP_SHA256': _raw_sha}
    exec(compile(_captured, _scope['__file__'], 'exec', dont_inherit=True), _scope)
    globals().update(_scope)
else:
    def early_absolute(value):
        path = Path(value)
        if not path.is_absolute() or '..' in path.parts: raise RuntimeError('Explicit nonescaping absolute path required')
        for item in (path, *path.parents):
            try: info = item.lstat()
            except FileNotFoundError: continue
            if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400: raise RuntimeError('Raw reparse ancestry refused')
        return path.resolve()

    def early_inventory(paths):
        result = {}
        for p in sorted(set(paths)):
            with p.open('rb') as stream: digest = hashlib.file_digest(stream, 'sha256').hexdigest()
            result[str(p)] = {'sha256': digest, 'bytes': p.stat().st_size}
        return result

    def package_files(roots):
        result = []
        for root in roots:
            if not root.is_dir(): raise RuntimeError('Declared package directory missing: ' + str(root))
            for p in root.rglob('*'):
                early_absolute(p)
                if p.is_file(): result.append(p)
        return sorted(result)

    def closure_controls(b, out, source, args):
        """Tiny real substitution fixtures; historical loader demonstrates the gap."""
        labels = []
        def check(value,label): b.require(value,label); labels.append(label)
        private = out / 'source-closure-controls'; private.mkdir()
        path = private / 'module.py'; original = b"value = 'original'\n"
        path.write_bytes(original); expected = hashlib.sha256(original).hexdigest()
        mutant = ("from pathlib import Path\nPath(__file__).write_bytes("+repr(original)+")\nvalue = 'substituted'\n").encode()
        path.write_bytes(mutant)
        # Exact historical source-loader pattern: substituted execution, restored disk.
        spec = importlib.util.spec_from_file_location('old_gap_fixture',path); old = importlib.util.module_from_spec(spec); spec.loader.exec_module(old)
        check(old.value == 'substituted' and b.sha(path) == expected, 'historical RED: restored disk hid executed source substitution')
        fresh = b.execute_captured(path,original,'new_bound_fixture',expected)
        check(fresh.value == 'original', 'corrected GREEN: captured original bytes execute after restored substitution')
        try: b.execute_captured(path,mutant,'stale_fixture',expected)
        except RuntimeError: check(True,'stale captured bytes refused before execution')
        else: raise AssertionError('Stale captured bytes accepted')
        path.write_bytes(mutant)
        try: b.execute_captured(path,original,'changed_disk_fixture',expected)
        except RuntimeError: check(True,'changed disk refused before captured execution')
        else: raise AssertionError('Changed disk accepted')
        path.write_bytes(original)
        with b.ReadLocks([path]):
            try: path.write_bytes(mutant)
            except PermissionError: check(True,'held Windows read lock refused private mid-run mutation')
            else: raise AssertionError('Locked source mutation succeeded')
        copy = private / 'wrapper.py'; data = (source/'build.py').read_bytes(); copy.write_bytes(data)
        wrapper = b.execute_captured(copy,data,'private_wrapper_fixture',hashlib.sha256(data).hexdigest())
        copy.write_bytes(data+b'\n# changed private copy\n')
        try: wrapper.own_binding()
        except RuntimeError: check(True,'private executed wrapper disk mutation refused')
        else: raise AssertionError('Changed executed wrapper accepted')
        copy.write_bytes(data)
        try: wrapper.build(source,out,private/'wrong-wrapper-output')
        except RuntimeError as exc: check('Declared build source differs' in str(exc),'wrong declared build source refused before output/execution')
        else: raise AssertionError('Wrong wrapper source accepted')
        # A pin change between the early check and inventory must refuse before worker execution.
        fake_binary = private/'fake.dll'; fake_binary.write_bytes(b'pinned'); fake_input = private/'fake-input.jsonl'; fake_input.write_bytes(b'{}\n')
        original_inventory = wrapper.inventory
        triggered = [False]
        def swap_before_inventory(paths):
            if not triggered[0]: fake_binary.write_bytes(b'substituted'); triggered[0] = True
            return original_inventory(paths)
        wrapper.inventory = swap_before_inventory
        wrapper.subprocess = types.SimpleNamespace(run=lambda *a,**k: (_ for _ in ()).throw(AssertionError('Worker executed after pin mutation')))
        try: wrapper.run(fake_binary,hashlib.sha256(b'pinned').hexdigest(),'decode',fake_input,private/'pin-race-output.jsonl')
        except RuntimeError as exc: check('Pinned binary differs before locked execution' in str(exc),'binary substitution between check and lock refused before worker execution')
        else: raise AssertionError('Binary pin race accepted')
        wrong = argparse.Namespace(**vars(args)); wrong.source = private
        try: main(wrong)
        except RuntimeError as exc: check('Declared controls source differs' in str(exc),'wrong declared controls source refused before imports/output')
        else: raise AssertionError('Wrong controls source accepted')
        try: main(args)
        except RuntimeError as exc: check('Preloaded unbound package' in str(exc),'preloaded NumPy/Pillow refused before imports/output')
        else: raise AssertionError('Preloaded packages accepted')
        package = private / 'PIL'; package.mkdir(); member = package / '__init__.py'; member.write_bytes(original)
        finder = b.CapturedPackageFinder({'PIL':package},{member:original})
        saved = sys.modules.pop('PIL',None); saved_path = sys.path[:]
        sys.path.insert(0,str(private))
        try:
            # Poisoned pyc is irrelevant: the captured-source loader compiles raw bytes.
            pyc = package/'__pycache__';pyc.mkdir();(pyc/'__init__.cpython-313.pyc').write_bytes(b'poisoned cache')
            spec = finder.find_spec('PIL'); module = importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
            check(module.value == 'original' and finder.executed['PIL']['executedCapturedSHA256'] == expected,'captured package source bypasses poisoned pyc with executed-byte hash')
            try: finder.find_spec('PIL.optional_missing',[str(package)])
            except ModuleNotFoundError as exc: check(exc.name == 'PIL.optional_missing','missing optional package module preserves ImportError refusal semantics')
            else: raise AssertionError('Missing package module accepted')
            extra = package/'late.py';extra.write_bytes(b"value='uncaptured'\n")
            try: finder.find_spec('PIL.late',[str(package)])
            except RuntimeError: check(True,'uncaptured late package member refused')
            else: raise AssertionError('Uncaptured package module accepted')
            check(set(package_files([package])) != {member},'package membership additions visible to re-enumeration')
        finally:
            sys.path[:] = saved_path
            if saved is not None: sys.modules['PIL'] = saved
        b.write(private/'receipt.json',{'passed':True,'checks':labels,'oldSourceLoaderAcceptedSubstitutedExecution':True,'newSourceLoaderExecutedCapturedBytes':True,'allFixturesPrivate':True})
        return labels

    def directed_alpha_inputs(args):
        """Only explicitly named closed metadata and the original worker's inventoried artifacts."""
        path = early_absolute(args.directed_alpha_controls); raw = path.read_bytes()
        if len(raw) > 8*1024*1024 or hashlib.sha256(raw).hexdigest() != args.directed_alpha_controls_sha256:
            raise RuntimeError('Directed-alpha descriptor differs')
        def unique(pairs):
            result = {}
            for key,value in pairs:
                if key in result: raise RuntimeError('Duplicate directed-alpha JSON key')
                result[key] = value
            return result
        load = lambda value: json.loads(value, object_pairs_hook=unique)
        spec = load(raw); roles = ('requestContexts','baselineInput','baselineOutput','closedContext','baselineResult','baselineFitterBinding','baselineBuild')
        if set(spec) not in ({'schema',*roles},{'schema',*roles,'budgetRegression'}) or spec['schema'] != 'troop_dds_directed_alpha_controls_inputs/1':
            raise RuntimeError('Exact directed-alpha closed-input descriptor required')
        expected = {path:hashlib.sha256(raw).hexdigest()}; documents = {}
        def read(ref):
            if type(ref) is not dict or set(ref) != {'path','sha256','bytes'} or type(ref['bytes']) is not int or not 0 <= ref['bytes'] <= 8*1024*1024:
                raise RuntimeError('Bounded exact directed-alpha raw descriptor required')
            target = early_absolute(ref['path']); data = target.read_bytes()
            if len(data) != ref['bytes'] or hashlib.sha256(data).hexdigest() != ref['sha256']:
                raise RuntimeError('Named directed-alpha input differs')
            if target in expected and expected[target] != ref['sha256']: raise RuntimeError('Directed-alpha pin conflict')
            expected[target] = ref['sha256']; return data
        for role in roles:
            data = read(spec[role]); documents[role] = [load(line) for line in data.splitlines()] if role in ('baselineInput','baselineOutput') else load(data)
        budget_data = None
        if 'budgetRegression' in spec:
            budget_spec = load(read(spec['budgetRegression']))
            budget_roles = ('producerSource','incidentClosedData','incidentInput','incidentOutput','fullInput','fullOutput')
            if set(budget_spec) != {'schema',*budget_roles} or budget_spec['schema'] != 'troop_dds_budget_cap_regression_inputs/1':
                raise RuntimeError('Exact budget-cap regression source/closed-data roles required')
            budget_documents = {}
            for role in budget_roles:
                raw_role = read(budget_spec[role])
                budget_documents[role] = raw_role if role=='producerSource' else [load(line) for line in raw_role.splitlines()] if role in ('incidentInput','incidentOutput','fullInput','fullOutput') else load(raw_role)
            budget_data = {'spec':budget_spec,'documents':budget_documents}
        binding,build = documents['baselineFitterBinding'],documents['baselineBuild']
        if (binding['binarySHA256'] != 'eae45f2e36f611e7741e7f377fb5011e397a359cd1b5a461ee081492d77bc1d1' or
                spec['baselineBuild']['sha256'] != binding['buildReceiptSHA256'] or
                early_absolute(spec['baselineBuild']['path']) != early_absolute(binding['buildReceipt']) or
                build.get('passed') is not True or build.get('sourceAndCompilerRuntimeStable') is not True or
                build['binarySHA256'] != binding['binarySHA256'] or early_absolute(build['binary']) != early_absolute(binding['worker'])):
            raise RuntimeError('Exact original closed fitter build/worker required')
        for name,row in build['artifacts'].items():
            target = early_absolute(name)
            if type(row) is not dict or set(row) != {'sha256','bytes'}: raise RuntimeError('Original worker artifact descriptor shape')
            read({'path':str(target),**row})
        worker = early_absolute(binding['worker'])
        if expected.get(worker) != binding['binarySHA256']: raise RuntimeError('Original worker absent from build artifact inventory')
        return {'spec':spec,'documents':documents,'expected':expected,'worker':worker,'workerSHA256':binding['binarySHA256'],'budgetRegression':budget_data}

    def directed_alpha_controls(data,b,binary,binary_sha,batch,fit_checks,pillow,codec,np,check,out):
        """Independent adjacent-index oracle; never reads art, pages or current game state."""
        docs = data['documents']; header,*requests = docs['baselineInput']; old_header,*old_tail = docs['baselineOutput']; old_rows,old_footer = old_tail[:-1],old_tail[-1]
        configs = [[4,r,s] for r in range(4) for s in range(2)]+[[5,r,0] for r in range(4)]
        check(header == {'schema':'troop_dds_fast_bc7_fit_batch/1','pixelOrder':'native-bottom-up-x+4*y','records':6,'configurations':configs,'starts':12,'iterations':8},'directed exact closed six input header')
        check(len(requests)==len(old_rows)==6 and len({r['id'] for r in requests})==6,'directed six unique identities')
        check(old_header['inputSHA256']==old_footer['inputSHA256']==data['spec']['baselineInput']['sha256'] and old_header['binarySHA256']==old_footer['binarySHA256']==data['workerSHA256'] and old_footer['completed']==6,'directed original output input/worker/footer joins')
        check(docs['baselineResult'].get('collectionComplete') is True and docs['baselineResult'].get('allHeldInputsBeforeEndStable') is True and docs['closedContext'].get('passed') is True and docs['closedContext'].get('allHeldInputsBeforeEndStable') is True,'directed original closed context/results')
        for name in ('baselineInput','baselineOutput'):
            check(docs['baselineResult']['traces']['input.jsonl' if name=='baselineInput' else 'output.jsonl']==data['spec'][name],'directed original trace '+name)
        def key(c): return (not c['hardAlpha']['passed'],c['hardAlpha']['alpha128ClassificationChanges'],c['objective'],c['payloadHex'])
        def candidate(payload,source):
            decoded = codec.decode(payload).tobytes(); delta = [abs(source[4*i+3]-decoded[4*i+3]) for i in range(16)]
            clear = sum(source[4*i+3]==0 and decoded[4*i+3]>64 for i in range(16)); opaque = sum(source[4*i+3]>=224 and decoded[4*i+3]<160 for i in range(16))
            flips = sum((source[4*i+3]>=128)!=(decoded[4*i+3]>=128) for i in range(16))
            hard = {'alphaMax':max(delta),'clearPixelsRaisedAbove64':clear,'opaquePixelsErased':opaque,'alpha128ClassificationChanges':flips,'passed':max(delta)<=64 and clear==0 and opaque==0}
            objective = 0.0
            for i in range(64): objective += (decoded[i]-source[i])**2*(16.0 if i%4==3 else source[4*(i//4)+3]/255.0)
            bad = sum(delta[i]>64 or (source[4*i+3]==0 and decoded[4*i+3]>64) or (source[4*i+3]>=224 and decoded[4*i+3]<160) for i in range(16))
            return {'payloadHex':payload.hex(),'mode':4,'rotation':0,'indexSelector':payload[0]>>7,'decodedNativeRGBAHex':decoded.hex(),'objective':objective,'fitObjective':objective+1e12*bad+1e7*flips,'hardAlpha':hard}
        def reference(source,base,role='colour',cap=108):
            check(cap in (3,12,27,108) and len(base)<=cap and len({c['payloadHex'] for c in base})==len(base),'directed base unique/budget cap')
            if role!='colour': return sorted(base,key=lambda c:(not c['hardAlpha']['passed'],0,c['objective'],c['payloadHex'])),{}
            present = {c['payloadHex'] for c in base}; additions = {}; origins = {}
            for parent in base:
                raw = bytes.fromhex(parent['payloadHex']); word = int.from_bytes(raw,'little')
                if word&127 != 16: continue  # exact Mode4 rotation0, either selector
                check((parent['mode'],parent['rotation'],parent['indexSelector'])==(4,0,word>>7&1),'directed parent payload metadata')
                selector = word>>7&1; width = 3 if selector==0 else 2; parent_pixels = codec.decode(raw).tobytes()
                for i in range(1,16):
                    if not 0<source[4*i+3]<255: continue
                    offset = 80+3*i if selector==0 else 49+2*i; mask = ((1<<width)-1)<<offset; old = word>>offset&((1<<width)-1)
                    for step in (-1,1):
                        index = old+step
                        if not 0<=index<1<<width: continue
                        payload = ((word&~mask)|(index<<offset)).to_bytes(16,'little'); c = candidate(payload,source); pixels = bytes.fromhex(c['decodedNativeRGBAHex'])
                        if not c['hardAlpha']['passed'] or pixels[4*i+3]==parent_pixels[4*i+3] or c['payloadHex'] in present: continue
                        check((int.from_bytes(payload,'little')^word)&~mask==0 and pixels[:4*i+3]==parent_pixels[:4*i+3] and pixels[4*i+4:]==parent_pixels[4*i+4:],'directed endpoints/RGB/otherpixels unchanged')
                        additions[c['payloadHex']] = c; origins[c['payloadHex']] = {'parentPayloadHex':parent['payloadHex'],'pixel':i,'indexBefore':old,'indexAfter':index,'scalarBits':width,'bitOffset':offset}
            chosen = sorted(additions.values(),key=key)[:cap-len(base)]
            return sorted(base+chosen,key=key),{c['payloadHex']:origins[c['payloadHex']] for c in chosen}
        def verify(source,base,actual,role='colour',cap=108):
            expected,origins = reference(source,base,role,cap); check([c['payloadHex'] for c in actual]==[c['payloadHex'] for c in expected],'directed exact full pool/order/cap')
            original = {c['payloadHex']:c for c in base}
            check(all(c in actual for c in base),'directed every original member and capacity slot retained')
            for got,wanted in zip(actual,expected):
                if got['payloadHex'] in original: check(got==original[got['payloadHex']],'directed original candidate fields unchanged')
                else:
                    check(set(got)==set(wanted) and all(got[k]==wanted[k] for k in wanted if k not in ('objective','fitObjective')),'directed exact new payload/metrics shape')
                    for name in ('objective','fitObjective'): check(math.isclose(got[name],wanted[name],rel_tol=1e-12,abs_tol=1e-7),'directed truthful '+name)
                    check(pillow(bytes.fromhex(got['payloadHex'])).tobytes()==bytes.fromhex(got['decodedNativeRGBAHex']),'directed new independent Pillow decode')
            return origins
        _,new_rows,_ = batch('fit',requests,configs,12,8); fit_checks(new_rows,requests)
        _,repeat,_ = batch('fit',requests,configs,12,8); check(new_rows==repeat,'directed six deterministic fresh-process repeat')
        summaries = []; old_cases = {x['requestId']:x for x in docs['baselineResult']['cases']}; contexts = {x['id']:x for x in docs['requestContexts']}
        block_contexts = {}
        for case in docs['closedContext']['cases']:
            for violation in case['allViolationsAbove64']:
                block = violation['rgbaBlockContext']; identity = (case['name'],block['nativeBlockX0'],block['nativeBlockY0'])
                check(identity not in block_contexts or block_contexts[identity]==block,'directed duplicate context consistency'); block_contexts[identity]=block
        def eligible(c,source,normal):
            pixels = bytes.fromhex(c['decodedNativeRGBAHex']); matte = []
            for i in range(16):
                a,da = source[4*i+3],pixels[4*i+3]
                for channel in range(3):
                    black = pixels[4*i+channel]*da-source[4*i+channel]*a
                    matte.extend((abs(black),abs(black-255*(da-a))))
            colour = max(abs(pixels[4*i+3]-source[4*i+3]) for i in range(16))<=64 and max(matte)<=128*255
            pair = max(abs(pixels[4*i+3]-normal[4*i+3]) for i in range(16))<=64
            return c['hardAlpha']['passed'],colour,pair
        for request,old,new in zip(requests,old_rows,new_rows):
            check(request['role']=='colour' and set(request)=={'id','role','rgbaHex'} and old['id']==new['id']==request['id'],'directed source role/id exact')
            source = bytes.fromhex(request['rgbaHex']); context = contexts[request['id']]; identity = context['contextIdentity']; block = block_contexts[(identity['name'],identity['nativeBlockX0'],identity['nativeBlockY0'])]
            source_context = bytes(v for pixel in block['sourceWhite']['rgba16NativeRowMajor'] for v in pixel); normal = bytes(v for pixel in block['fixedNormal']['rgba16NativeRowMajor'] for v in pixel)
            check(context['originalRGBANativeHex']==request['rgbaHex'] and source==source_context and hashlib.sha256(source).hexdigest()==identity['sourceNativeRGBA_SHA256'] and hashlib.sha256(normal).hexdigest()==identity['fixedNormalNativeRGBA_SHA256'] and identity['closedContextSHA256']==data['spec']['closedContext']['sha256'],'directed exact original source and fixed normal closed bytes')
            check(old['sourceRGBA_SHA256']==new['sourceRGBA_SHA256']==hashlib.sha256(source).hexdigest(),'directed original input byte hash unchanged')
            origins = verify(source,old['candidates'],new['candidates'])
            old_flags = [eligible(c,source,normal) for c in old['candidates']]; new_flags = [eligible(c,source,normal) for c in new['candidates']]
            counts = {'candidateCount':len(old_flags),'hardAlphaPassedCount':sum(x[0] for x in old_flags),'colourEligibleCount':sum(x[1] for x in old_flags),'pairMax64PassedCount':sum(x[2] for x in old_flags),'viableCount':sum(all(x) for x in old_flags)}
            check(all(old_cases[request['id']][k]==v for k,v in counts.items()),'directed recomputed closed old RED counts')
            viable = [c['payloadHex'] for c,flags in zip(new['candidates'],new_flags) if all(flags)]
            summaries.append({'id':request['id'],'oldViableCount':counts['viableCount'],'newViableCount':len(viable),'newViableIntactMembers':viable,'addedParentFacts':origins})
        check(any(x['oldViableCount']==0 for x in summaries),'directed old RED genuine missing member')
        check(all(x['newViableCount']>0 for x in summaries),'directed new GREEN all six have intact hard-alpha/matte/pairMAX64 member')
        # Small old/new worker controls: anchor-only partial alpha, all-clear/opaque, mixed alpha and MASK.
        pixels = bytearray(v for i in range(16) for v in (i*13,(15-i)*11,i*7,128 if i==0 else (255 if i%2 else 0)))
        manufactured = [{'id':'directed-anchor-only','role':'colour','rgbaHex':bytes(pixels).hex()}]
        for value in (0,255):
            p = bytearray(pixels); p[3::4] = bytes([value]*16); manufactured.append({'id':'directed-alpha-'+str(value),'role':'colour','rgbaHex':bytes(p).hex()})
        p = bytearray(pixels); p[3::4] = bytes([0,64,65,127,128,159,160,223,224,255,0,255,32,192,96,16]); manufactured.append({'id':'directed-mixed','role':'colour','rgbaHex':bytes(p).hex()})
        manufactured.append({'id':'directed-mask-unchanged','role':'mask','rgbaHex':bytes(p).hex(),'pairedAlphaHex':bytes(range(0,256,17)).hex()})
        _,manufactured_old,_ = batch('fit',manufactured,configs,6,8,worker=data['worker'],worker_sha=data['workerSHA256'])
        _,manufactured_new,_ = batch('fit',manufactured,configs,6,8); fit_checks(manufactured_new,manufactured)
        for request,old,new in zip(manufactured,manufactured_old,manufactured_new):
            verify(bytes.fromhex(request['rgbaHex']),old['candidates'],new['candidates'],request['role'])
            if request['role']=='mask' or request['id']!='directed-mixed': check(old==new,'directed excluded input/MASK original rows content exact '+request['id'])
        budget_report = None
        if data['budgetRegression'] is not None:
            regression = data['budgetRegression']; spec = regression['spec']; closed = regression['documents']
            producer = b.execute_captured(early_absolute(spec['producerSource']['path']),closed['producerSource'],'unchanged_budget_cap_producer',spec['producerSource']['sha256'])
            def production_requests(records,budget):
                return [{'id':r['id'],'role':r['role'],'originalRGBANativeHex':r['rgbaHex'],'pairedOriginalAlphaNativeHex':r.get('pairedAlphaHex'),'budget':budget} for r in records]
            def capture_green(records,budget,expected_cap):
                limits = producer.fit_batch_limits(production_requests(records,budget))
                check(limits['maxCandidatesPerRecord']==expected_cap,'budget canonical producer candidate bound '+str(expected_cap))
                check(batch.last_input.stat().st_size==limits['maximumInputBytes'],'budget actual serialized input bound '+str(expected_cap))
                captured,raw_sha = producer.capture_fit_output(batch.last_output,limits)
                check(raw_sha==b.sha(batch.last_output),'budget unchanged producer actual captured bytes '+str(expected_cap))
                return captured,limits
            incident_header,*incident_records = closed['incidentInput']; incident_budget = {k:incident_header[k] for k in ('configurations','starts','iterations')}
            incident_limits = producer.fit_batch_limits(production_requests(incident_records,incident_budget))
            observed_counts = [len(r['candidates']) for r in closed['incidentOutput'][1:-1]]
            check(incident_budget==producer.BUDGETS[0] and incident_limits['maxCandidatesPerRecord']==3 and incident_limits['maximumOutputBytes']==3814,'budget exact first-stage incident admission')
            check(observed_counts==[15,3] and spec['incidentInput']==closed['incidentClosedData']['input'] and spec['incidentOutput']==closed['incidentClosedData']['output'] and spec['producerSource']==closed['incidentClosedData']['producerSource'],'budget exact closed incident source/output joins')
            try: producer.capture_fit_output(early_absolute(spec['incidentOutput']['path']),incident_limits)
            except ValueError as exc: check(str(exc)=='Fitter output exceeds budget-aware byte bound','budget actual old RED byte-bound refusal')
            else: raise AssertionError('Old over-bound actual output accepted')
            check(closed['fullInput'][1:]==requests and {k:closed['fullInput'][0][k] for k in ('configurations','starts','iterations')}==producer.BUDGETS[2],'budget exact prior full-stage six source inputs')
            check(closed['fullOutput'][1:-1]==new_rows,'budget full-stage complete result rows unchanged excluding binary header/timing footer')
            check(closed['fullOutput'][0]['inputSHA256']==closed['fullOutput'][-1]['inputSHA256']==spec['fullInput']['sha256'] and closed['fullOutput'][-1]['completed']==6,'budget closed full-stage trace joins')
            first,incident_new,_ = batch('fit',incident_records,producer.FIRST_CONFIGS,1,1);fit_checks(incident_new,incident_records)
            captured,limits = capture_green(incident_records,producer.BUDGETS[0],3)
            check(captured[1:-1]==incident_new,'budget repaired incident parsed row equality')
            canonical = []
            # Same six original whites plus one original MASK control at both smaller canonical budgets.
            small_records = [*requests,manufactured[-1]]
            for budget,cap in zip(producer.BUDGETS[:2],(3,27)):
                _,base,_ = batch('fit',small_records,budget['configurations'],budget['starts'],budget['iterations'],worker=data['worker'],worker_sha=data['workerSHA256'])
                _,actual,_ = batch('fit',small_records,budget['configurations'],budget['starts'],budget['iterations']);fit_checks(actual,small_records)
                captured,limits = capture_green(small_records,budget,cap)
                check(captured[1:-1]==actual,'budget current parsed exact candidate rows '+str(cap))
                for request,old,now in zip(small_records,base,actual):
                    verify(bytes.fromhex(request['rgbaHex']),old['candidates'],now['candidates'],request['role'],cap)
                    if request['role']=='mask':check(old==now,'budget canonical MASK row content unchanged '+str(cap))
                _,repeat,_ = batch('fit',small_records,budget['configurations'],budget['starts'],budget['iterations'])
                capture_green(small_records,budget,cap);check(actual==repeat,'budget deterministic canonical fresh-process repeat '+str(cap))
                canonical.append({'budget':budget,'maxCandidatesPerRecord':cap,'actualCounts':[len(r['candidates']) for r in actual],'producerCapturePassed':True,'allOriginalMembersPreserved':True,'maskRowsContentExact':True,'deterministicRepeat':True})
            full_limits = producer.fit_batch_limits(production_requests(requests,producer.BUDGETS[2]))
            check(full_limits['maxCandidatesPerRecord']==108,'budget canonical full cap unchanged')
            producer.capture_fit_output(early_absolute(spec['fullOutput']['path']),full_limits)
            budget_report = {'executed':True,'passed':True,'closedInputs':spec,'oldCapturedByteBoundRefused':True,'oldObservedCandidateCounts':observed_counts,'oldCountRefusalBranchClaimed':False,'repairedIncidentCapturePassed':True,'canonicalBudgets':canonical,'priorFullStageCapturePassed':True,'priorFullStageAllResultRowsExact':True,'headersOrTimingsClaimedByteEqual':False}
        # Two focused protocol refusals; both retain partial private evidence and forbid success footers.
        for label in ('colour-paired-alpha','unknown-header'):
            bad_header = dict(header,records=1); bad_record = dict(requests[0])
            if label=='colour-paired-alpha': bad_record['pairedAlphaHex']='ff'*16
            else: bad_header['unexpectedDirectedField']=True
            bad_input=out/('directed-refusal-'+label+'.jsonl'); bad_output=out/('directed-refusal-'+label+'-output.jsonl')
            bad_input.write_text(json.dumps(bad_header)+'\n'+json.dumps(bad_record)+'\n',encoding='utf-8')
            check(b.sha(binary)==binary_sha,'directed refusal current binary pin '+label)
            result=subprocess.run(b.worker_command(binary,'fit',bad_input,bad_output),capture_output=True,text=True,env=dict(os.environ,DOTNET_TieredCompilation='0'),timeout=30,creationflags=subprocess.CREATE_NO_WINDOW)
            check(result.returncode!=0,'directed focused protocol refused '+label)
            check(not bad_output.exists() or 'troop_dds_fast_bc7_batch_complete/1' not in bad_output.read_text(encoding='utf-8'),'directed focused refusal has no success footer '+label)
        # Exercise independent reference refusal boundaries even if actual fits do not fill108 slots.
        source = bytes.fromhex(manufactured[-2]['rgbaHex']); base = manufactured_old[-2]['candidates']; check(bool(base),'directed manufactured base exists')
        full = []
        for i in range(108):
            c = dict(base[0]); c['payloadHex'] = (int.from_bytes(bytes.fromhex(c['payloadHex']),'little')^(i<<8)).to_bytes(16,'little').hex(); full.append(c)
        expected,_ = reference(source,full); check(len(expected)==108 and all(c in expected for c in full),'directed full108 base retains all slots without truncation')
        report = {'schema':'troop_dds_directed_alpha_focused_controls/1','passed':True,'closedInputs':data['spec'],'cases':summaries,'oldRed':True,'newGreen':True,'manufacturedInputs':len(manufactured),'manufacturedMaskRowsContentExact':True,'fullPageOrFrameOrGlobalPairMAEProof':False,'artOrNormalCacheOrThresholdsModified':False,'gameExecuted':False,'budgetRegression':budget_report}
        b.write(out/'directed-alpha-controls.json',report); return report
    def main(args):
        source = early_absolute(args.source); root = early_absolute(args.root); repo = early_absolute(args.repo)
        own = early_absolute(__file__)
        if own != source / 'controls.py': raise RuntimeError('Declared controls source differs from executed runner')
        if any(name == 'numpy' or name.startswith('numpy.') or name == 'PIL' or name.startswith('PIL.') or name == 'defusedxml' or name.startswith('defusedxml.') for name in sys.modules): raise RuntimeError('Preloaded unbound package refused')
        if bool(args.directed_alpha_controls) != bool(args.directed_alpha_controls_sha256) or (args.directed_alpha_only and not args.directed_alpha_controls):
            raise RuntimeError('Directed-alpha descriptor/hash required together; focused-only requires descriptor')
        directed = directed_alpha_inputs(args) if args.directed_alpha_controls else None
        source_paths = [early_absolute(p) for p in sorted(source.iterdir())]
        if any(not p.is_file() or p.suffix not in ('.py','.cs','.csproj','.json','.md') for p in source_paths): raise RuntimeError('Unexpected source member')
        source_bytes = {p: p.read_bytes() for p in source_paths}
        if source_bytes[own] != _CAPTURED_SELF: raise RuntimeError('Own captured source differs before dependency execution')
        codec_path = early_absolute(repo / 'runtime/troop-dds-20261012/conversion/block_codec.py')
        codec_bytes = codec_path.read_bytes()
        binary = early_absolute(args.binary); binary_sha = args.binary_sha256
        mask_path = repo / '_work/bc7-dds-20261012/conversion/block-proofs/owned-mask-90-e783167665/block-results.jsonl'
        colour_path = repo / '_work/bc7-dds-20261012/conversion/failure-1/owned-bc7-tail-fit-1/run-1/candidates.jsonl'
        mask_input = repo / '_work/bc7-dds-20261012/conversion/block-proofs/problem-blocks-a1477443d6/blocks.json'
        colour_input = repo / '_work/bc7-dds-20261012/conversion/failure-1/color-diagonal-owned-virtual-1/SOURCE_TAIL_BLOCKS_NATIVE.json'
        expected = {mask_path:'ddfd334276b7b8042849abd8829d6b5ff3d518dc09d770803bcd4e68660c86ba',
            colour_path:'5f8f71429a33d8a8c714340dafd892afc5be36969861b15673a3c8c5396bb872',
            mask_input:'3b02dc04928779f27dcf74c1b5d62d5914e2ddc74208027c2cb0293e13025843',
            colour_input:'096e1bc324fe141a3007c0602049bdad961c6d5a5266832024e32ce771866fa1'}
        if directed:
            if args.directed_alpha_only: expected = dict(directed['expected'])
            else: expected.update(directed['expected'])
        package_roots = {'numpy': early_absolute(Path(sys.executable).parent / 'Lib/site-packages/numpy'), 'PIL': early_absolute(Path(sys.executable).parent / 'Lib/site-packages/PIL' if args.directed_alpha_only else repo / '_work/editor-spear-20261010/deps/PIL')}
        tree_roots = [*package_roots.values(), package_roots['numpy'].parent / 'numpy.libs']
        dependencies = [early_absolute(sys.executable), *package_files(tree_roots)]
        paths = [*source_paths, codec_path, binary, *expected, *dependencies]
        before = early_inventory(paths)
        for p,h in expected.items():
            if before[str(p)]['sha256'] != h: raise RuntimeError('Actual cohort input differs')
        if before[str(binary)]['sha256'] != binary_sha: raise RuntimeError('Binary pin differs before external execution')
        for p,data in {**source_bytes,codec_path:codec_bytes}.items():
            if before[str(p)]['sha256'] != hashlib.sha256(data).hexdigest(): raise RuntimeError('Captured source differs from before inventory')
        package_bytes = {p:p.read_bytes() for p in dependencies if p.suffix == '.py'}
        for p,data in package_bytes.items():
            if before[str(p)]['sha256'] != hashlib.sha256(data).hexdigest(): raise RuntimeError('Captured package source differs from before inventory')
        build_path = source / 'build.py'; build_data = source_bytes[build_path]
        b = types.ModuleType('fast_bc7_build'); b.__file__ = str(build_path)
        b.__dict__.update(_CAPTURED_STAGE=True,_CAPTURED_SELF=build_data,_RAW_BOOTSTRAP_SHA256=hashlib.sha256(build_data).hexdigest())
        if before != early_inventory(paths): raise RuntimeError('Inputs changed before captured wrapper execution')
        exec(compile(build_data,str(build_path),'exec',dont_inherit=True),b.__dict__)
        b.own_binding()
        toolchain_before = b.toolchain(source)
        out = b.fresh(root,args.out,[source])
        b.write(out / 'inputs-before.json', {'files':before,'toolchain':toolchain_before,'capturedSource':b.captured_inventory({**source_bytes,codec_path:codec_bytes}), 'ownBootstrap':{'path':str(own),'rawBootstrapSHA256':_RAW_BOOTSTRAP_SHA256,'executedCapturedSHA256':hashlib.sha256(_CAPTURED_SELF).hexdigest()},'packageRoots':{k:str(v) for k,v in package_roots.items()},'trustBoundary':'Interpreter/stdlib/minimal bootstrap; declared package/native/compiler files are read locked before external loading.'})
        with b.ReadLocks([*paths,*[Path(p) for p in toolchain_before]]):
            b.require(before == b.inventory(paths) and toolchain_before == b.toolchain(source), 'Inputs changed before locked package execution')
            finder = b.CapturedPackageFinder(package_roots,{**package_bytes,**{p:b'' for p in dependencies if p.suffix == '.pyd'}})
            # Native members use the actual pinned byte hash rather than an empty Python-source placeholder.
            for p in dependencies:
                if p.suffix == '.pyd': finder.captured[p] = p.read_bytes()
            sys.meta_path.insert(0,finder)
            sys.path[:0] = [str(package_roots['PIL'].parent),str(package_roots['numpy'].parent)]
            try:
                import numpy as np
                from PIL import Image
                b.require(Path(np.__file__).resolve().parent == package_roots['numpy'] and Path(Image.__file__).resolve().parent == package_roots['PIL'],'Loaded package origin differs')
                codec = b.execute_captured(codec_path,codec_bytes,'frozen_python_codec',before[str(codec_path)]['sha256'])
                ctx = locals().copy();_run_controls(args,ctx)
            finally:
                sys.meta_path.remove(finder)

    def _run_controls(args,ctx):
        b,source,repo,out,binary,binary_sha,paths,before,toolchain_before,codec,np,Image,mask_path,colour_path,mask_input,colour_input,source_bytes,package_roots,tree_roots,finder,directed = [ctx[k] for k in ('b','source','repo','out','binary','binary_sha','paths','before','toolchain_before','codec','np','Image','mask_path','colour_path','mask_input','colour_input','source_bytes','package_roots','tree_roots','finder','directed')]
        tests = []; batch_number = 0
        def check(value, label):
            b.require(value, label); tests.append(label)
        if not args.directed_alpha_only: tests.extend(closure_controls(b,out,source,args))
        def batch(mode, records, configs=None, starts=6, iterations=8, worker=None, worker_sha=None):
            nonlocal batch_number
            batch_number += 1; path = out / f'input-{batch_number:04}.jsonl'; target = out / f'output-{batch_number:04}.jsonl'
            header = {'schema':f'troop_dds_fast_bc7_{mode}_batch/1','records':len(records)}
            if mode == 'fit': header.update(pixelOrder='native-bottom-up-x+4*y', configurations=configs or [[4,0,0],[4,0,1],[5,0,0]], starts=starts, iterations=iterations)
            with path.open('w',encoding='utf-8',newline='\n') as f:
                for row in [header, *records]: f.write(json.dumps(row,separators=(',',':'))+'\n')
            response = b.run(binary if worker is None else worker,binary_sha if worker_sha is None else worker_sha,mode,path,target)
            batch.last_input,batch.last_output = path,target
            return response
        def pillow(payload):
            fields=[124,0xA1007,4,4,16,1,1]+[0]*11+[32,4,int.from_bytes(b'DX10','little'),0,0,0,0,0,0x1000,0,0,0,0]
            data=b'DDS '+struct.pack('<31I',*fields)+struct.pack('<5I',98,3,0,1,1)+payload
            with Image.open(io.BytesIO(data)) as im: return np.asarray(im.convert('RGBA')).copy()
        def fit_checks(rows,inputs):
            for row,original in zip(rows,inputs):
                src=np.frombuffer(bytes.fromhex(original['rgbaHex']),dtype=np.uint8).reshape(4,4,4)
                for candidate in row['candidates']:
                    payload=bytes.fromhex(candidate['payloadHex']); decoded=codec.decode(payload)
                    check(decoded.tobytes()==bytes.fromhex(candidate['decodedNativeRGBAHex'])==pillow(payload).tobytes(),'new fitted independent decoder parity '+row['id'])
                    hard=codec.hard_alpha(src[:,:,3],decoded[:,:,3]);check(hard==candidate['hardAlpha'],'new hard-alpha metadata equality '+row['id'])
                    weights=np.ones((4,4,4),dtype=np.float64)
                    if original['role']=='colour':weights[:,:,:3]=src[:,:,3:4]/255.;weights[:,:,3]=16.
                    else:
                        paired=np.frombuffer(bytes.fromhex(original['pairedAlphaHex']),dtype=np.uint8).reshape(4,4)
                        weights[:,:,:2]=(paired[:,:,None]/255.)**2;weights[:,:,2]=.01;weights[:,:,3]=.05
                    expected_objective=float(np.sum((decoded.astype(np.float64)-src)**2*weights))
                    check(math.isclose(expected_objective,candidate['objective'],rel_tol=1e-11,abs_tol=1e-7),'independent objective equality '+row['id'])
        directed_report = None
        if directed:
            directed_report = directed_alpha_controls(directed,b,binary,binary_sha,batch,fit_checks,pillow,codec,np,check,out)
            if args.directed_alpha_only:
                after=b.inventory(paths); toolchain_after=b.toolchain(source)
                check(before==after and toolchain_before==toolchain_after,'focused source/compiler/runtime/package/input/binary closure')
                check(set(b.sources(source))==set(source_bytes),'focused source membership closure')
                check(set(package_files(tree_roots))==set(p for p in paths if any(p.is_relative_to(r) for r in tree_roots)),'focused package membership closure')
                check(b.sha(Path(__file__))==hashlib.sha256(_CAPTURED_SELF).hexdigest(),'focused own captured source closure')
                b.write(out/'inputs-after.json',{'files':after,'toolchain':toolchain_after})
                report={'schema':'troop_dds_fast_bc7_independent_controls/1','passed':True,'focusedDirectedAlphaOnly':True,'checks':len(tests),'directedAlpha':directed_report,'sourceAndDependenciesStable':True,'sourceBindings':b.inventory(b.sources(source)),'binarySHA256':binary_sha,'contracts':tests,'legacy2083FitCohortRerun':False,'fullPageOrFrameProof':False,'pageDDSWritten':False,'gameExecuted':False}
                b.write(out/'receipt.json',report); print(json.dumps({'passed':True,'focusedDirectedAlphaOnly':True,'checks':len(tests)})); return
        # Pack all configurations/anchors from independent expanded endpoint expectations.
        pack_rows=[]; pack_expected=[]; configurations=[]
        for mode in (4,5):
            for rotation in range(4):
                for selector in ((0,1) if mode==4 else (0,)):
                    configurations.append([mode,rotation,selector]); cb,ab=(5,6) if mode==4 else (7,8); vb,sb=((2,3) if selector==0 else (3,2)) if mode==4 else (2,2)
                    v=np.array([[7,12,21],[26,3,18]]) if mode==4 else np.array([[33,44,65],[97,121,7]])
                    s=np.array([3,47]) if mode==4 else np.array([43,223])
                    for anchors in range(4):
                        vi=np.array([(i*3+i//4)%(1<<vb) for i in range(16)]);si=np.array([(i+i//3)%(1<<sb) for i in range(16)])
                        vi[0]=(1<<(vb-1)) if anchors&1 else 0;si[0]=(1<<(sb-1)) if anchors&2 else 0
                        def pal(q,bits,indices,ib):
                            expanded=(q<<(8-bits))|(q>>(2*bits-8));w=[0,21,43,64] if ib==2 else [0,9,18,27,37,46,55,64]
                            return np.array([((64-w[i])*expanded[0]+w[i]*expanded[1]+32)>>6 for i in indices])
                        expected_pixels=np.column_stack((pal(v,cb,vi,vb),pal(s[:,None],ab,si,sb))).astype(np.uint8)
                        if rotation: expected_pixels[:,[rotation-1,3]]=expected_pixels[:,[3,rotation-1]]
                        payload=codec.pack(mode,rotation,selector,v,s,vi,si)
                        pack_rows.append({'id':f'pack-{mode}-{rotation}-{selector}-{anchors}','mode':mode,'rotation':rotation,'indexSelector':selector,'vectorEndpoints':v.tolist(),'scalarEndpoints':s.tolist(),'vectorIndices':vi.tolist(),'scalarIndices':si.tolist()})
                        pack_expected.append((payload,expected_pixels.tobytes()))
        _,packed,_=batch('pack',pack_rows)
        for row,(payload,pixels) in zip(packed,pack_expected):
            check(row['payloadHex']==payload.hex(),'48-configuration-anchor payload identity '+row['id'])
            check(bytes.fromhex(row['decodedNativeRGBAHex'])==pixels==pillow(payload).tobytes(),'independent manufactured decode '+row['id'])
        decode_records=[]; golden=[]
        for row in packed:
            payload=bytes.fromhex(row['payloadHex']); mode=next(p['mode'] for p in pack_rows if p['id']==row['id'])
            for bit in ((7,8,50,81) if mode==4 else (8,66,97)):
                changed=(int.from_bytes(payload,'little')^(1<<bit)).to_bytes(16,'little')
                check(pillow(changed).tobytes()!=bytes.fromhex(row['decodedNativeRGBAHex']),'corruption detected '+row['id']+'-'+str(bit))
                decode_records.append({'id':f'corrupt-{len(golden)}','payloadHex':changed.hex()});golden.append(pillow(changed).tobytes())
        cohort_records={'mask':0,'colour':0};cohort_payloads={'mask':0,'colour':0}
        for role,path in (('mask',mask_path),('colour',colour_path)):
            for line in path.open():
                original=json.loads(line);cohort_records[role]+=1
                for candidate in original['candidates']:
                    payload=bytes.fromhex(candidate.get('payloadHex',candidate.get('payload')))
                    expected_pixels=np.asarray(candidate.get('decodedNativeRows',candidate.get('decodedNativeRGBA')),dtype=np.uint8)
                    check(codec.decode(payload).tobytes()==expected_pixels.tobytes()==pillow(payload).tobytes(),'existing actual payload parity '+role+'-'+str(cohort_payloads[role]))
                    decode_records.append({'id':f'{role}-{cohort_payloads[role]}','payloadHex':payload.hex()});golden.append(expected_pixels.tobytes());cohort_payloads[role]+=1
        check(cohort_records=={'mask':90,'colour':1993},'exact actual record counts')
        for offset in range(0,len(decode_records),8192):
            _,decoded,_=batch('decode',decode_records[offset:offset+8192])
            for row, pixels in zip(decoded,golden[offset:offset+8192]): check(bytes.fromhex(row['decodedNativeRGBAHex'])==pixels,'managed actual/corruption decoder parity '+row['id'])
        # Manufactured fitting spans alpha boundaries and every budget/configuration.
        rgba=np.zeros((4,4,4),dtype=np.uint8);rgba[:,:,0]=np.arange(16,dtype=np.uint8).reshape(4,4)*13;rgba[:,:,1]=rgba[::-1,:,0];rgba[:,:,3]=np.array([0,64,65,127,128,159,160,223,224,255,0,255,32,192,96,16]).reshape(4,4)
        alpha=np.array([0,255,32,224,128,0,255,64,255,128,0,16,32,255,192,0],dtype=np.uint8)
        manufactured=[{'id':'manufactured-colour','role':'colour','rgbaHex':rgba.tobytes().hex()}, {'id':'manufactured-mask','role':'mask','rgbaHex':rgba.tobytes().hex(),'pairedAlphaHex':alpha.tobytes().hex()}]
        for starts,iterations in ((1,1),(6,8),(12,8)):
            _,rows,_=batch('fit',manufactured,configurations,starts,iterations);fit_checks(rows,manufactured)
            _,repeat,_=batch('fit',manufactured,configurations,starts,iterations);check(rows==repeat,'fresh-process deterministic fit '+str(starts))
        # Exact original tiny blocks; never reads/constructs a full image/DDS page.
        actual_inputs=[]
        for row in json.loads(mask_input.read_text())['blocks']:
            pixels=np.asarray(row['maskRGBANativeRows'],dtype=np.uint8);paired=np.asarray(row['pairedColourAlphaNativeRows'],dtype=np.uint8)
            check(hashlib.sha256(pixels.tobytes()).hexdigest()==row['maskNativeRowPixelSHA256'],'exact original mask pixels '+row['id'])
            actual_inputs.append({'id':'fit-mask-'+row['id'],'role':'mask','rgbaHex':pixels.tobytes().hex(),'pairedAlphaHex':paired.tobytes().hex()})
        for index,row in enumerate(json.loads(colour_input.read_text())['blocks']):
            pixels=np.asarray(row.get('sourceRGBANativeRows',row.get('sourcePixelsNativeRows')),dtype=np.uint8)
            expected_hash=row.get('sourceNativeSHA256',row.get('nativePixelsSHA256'));check(hashlib.sha256(pixels.tobytes()).hexdigest()==expected_hash,'exact original colour pixels '+str(index))
            actual_inputs.append({'id':f'fit-colour-{index}','role':'colour','rgbaHex':pixels.tobytes().hex()})
        _,actual_fit,fit_footer=batch('fit',actual_inputs);fit_checks(actual_fit,actual_inputs)
        b.write(out/'actual-fit-summary.json',{'blocks':len(actual_fit),'workerFitSeconds':fit_footer['fitSeconds'],'millisecondsPerBlock':1000*fit_footer['fitSeconds']/len(actual_fit),'targetMillisecondsPerBlock':1,'targetMet':1000*fit_footer['fitSeconds']/len(actual_fit)<=1,'noFrameOrPageQualityClaim':True})
        # Refusal controls retain every partial output and do not edit pinned binaries.
        for label,header,record in [
            ('bad-schema',{'schema':'wrong','records':1},{}),
            ('record-count0',{'schema':'troop_dds_fast_bc7_decode_batch/1','records':0},{}),
            ('reserved-mode',{'schema':'troop_dds_fast_bc7_decode_batch/1','records':1},{'id':'bad','payloadHex':'00'*16}),
            ('bad-hex-size',{'schema':'troop_dds_fast_bc7_decode_batch/1','records':1},{'id':'bad','payloadHex':'20'*15}),
            ('unknown-field',{'schema':'troop_dds_fast_bc7_decode_batch/1','records':1},{'id':'bad','payloadHex':pack_expected[0][0].hex(),'extra':True}),
        ]:
            path=out/(label+'.jsonl');path.write_text(json.dumps(header)+'\n'+json.dumps(record)+'\n');target=out/(label+'-output.jsonl')
            result=subprocess.run(b.worker_command(binary,'decode',path,target),capture_output=True,text=True)
            check(result.returncode!=0,'refused '+label)
        fit_header={'schema':'troop_dds_fast_bc7_fit_batch/1','pixelOrder':'native-bottom-up-x+4*y','records':1,'configurations':[[4,0,0],[4,0,1],[5,0,0]],'starts':6,'iterations':8}
        import copy
        refusals=[]
        def refusal(label, change_header=None, change_record=None, extra=None):
            header=copy.deepcopy(fit_header);record=copy.deepcopy(manufactured[0])
            if change_header:change_header(header)
            if change_record:change_record(record)
            refusals.append((label,header,record,extra))
        refusal('invalid-role',change_record=lambda r:r.update(role='invalid'))
        refusal('colour-paired-alpha',change_record=lambda r:r.update(pairedAlphaHex='ff'*16))
        refusal('mask-missing-paired',change_record=lambda r:r.update(role='mask'))
        refusal('mask-paired-length',change_record=lambda r:r.update(role='mask',pairedAlphaHex='ff'*15))
        refusal('uppercase-bytes',change_record=lambda r:r.update(rgbaHex='FF'*64))
        refusal('rgba-shape',change_record=lambda r:r.update(rgbaHex='00'*63))
        refusal('source-alpha-order',change_header=lambda h:h.update(pixelOrder='canonical-top-down'))
        refusal('invalid-starts',change_header=lambda h:h.update(starts=2))
        refusal('boolean-starts',change_header=lambda h:h.update(starts=True))
        refusal('invalid-iterations',change_header=lambda h:h.update(iterations=9))
        refusal('unsupported-configs',change_header=lambda h:h.update(configurations=[[6,0,0]]))
        refusal('duplicate-configs',change_header=lambda h:h.update(configurations=[[4,0,0],[4,0,0],[5,0,0]]))
        refusal('count-over-cap',change_header=lambda h:h.update(records=8193))
        refusal('duplicate-id',change_header=lambda h:h.update(records=2),extra=manufactured[0])
        refusal('trailing-record',extra=manufactured[0])
        refusal('oversized-id',change_record=lambda r:r.update(id='x'*241))
        refusal('unknown-header',change_header=lambda h:h.update(extra=1))
        for label,header,record,extra in refusals:
            path=out/(label+'.jsonl');target=out/(label+'-output.jsonl')
            path.write_text('\n'.join(json.dumps(v) for v in ([header,record]+([extra] if extra else [])))+'\n')
            result=subprocess.run(b.worker_command(binary,'fit',path,target),capture_output=True,text=True,env=dict(os.environ,DOTNET_TieredCompilation='0'))
            check(result.returncode!=0,'refused '+label)
            check(not target.exists() or 'troop_dds_fast_bc7_batch_complete/1' not in target.read_text(),'no success footer after refusal '+label)
        duplicate=out/'duplicate-json-field.jsonl';duplicate.write_text(json.dumps(fit_header)+'\n{"id":"same","id":"same","role":"colour","rgbaHex":"'+'00'*64+'"}\n')
        result=subprocess.run(b.worker_command(binary,'fit',duplicate,out/'duplicate-json-output.jsonl'),capture_output=True,text=True,env=dict(os.environ,DOTNET_TieredCompilation='0'));check(result.returncode!=0,'duplicate JSON field refused')
        # Real tiny workspace junction controls; no game/source mutation.
        real=out/'junction-target';real.mkdir();junction=out/'junction-control'
        result=subprocess.run(['cmd','/c','mklink','/J',str(junction),str(real)],capture_output=True,text=True);check(result.returncode==0,'real junction fixture created')
        check_source=out/'input-0002.jsonl'
        for label,path in (('raw-junction-output',junction/'out.jsonl'),('raw-dotdot-output',out/'unused/../dotdot.jsonl')):
            result=subprocess.run(b.worker_command(binary,'decode',check_source,path),capture_output=True,text=True);check(result.returncode!=0,'refused '+label)
        real.rename(out/'junction-target-preserved')
        try:b.absolute(junction/'missing')
        except RuntimeError:check(True,'Python raw dangling junction refused')
        else:raise AssertionError('Dangling junction accepted')
        result=subprocess.run(b.worker_command(binary,'decode',check_source,junction/'missing.jsonl'),capture_output=True,text=True);check(result.returncode!=0,'managed dangling junction refused')
        try:b.run(binary,'0'*64,'decode',check_source,out/'bad-binary-output.jsonl')
        except RuntimeError:check(True,'Python binary pin refused before worker')
        else:raise AssertionError('Wrong binary accepted')
        after=b.inventory(paths);toolchain_after=b.toolchain(source);check(before==after and toolchain_before==toolchain_after,'full source/compiler/runtime/Python/NumPy/Pillow/input/binary before-end closure')
        check(set(b.sources(source))==set(source_bytes),'source membership before-end closure')
        check(set(package_files(tree_roots))==set(p for p in paths if any(p.is_relative_to(r) for r in tree_roots)),'package tree membership before-end closure')
        check(b.sha(Path(__file__))==hashlib.sha256(_CAPTURED_SELF).hexdigest(),'captured own source before-end closure')
        b.write(out/'inputs-after.json',{'files':after,'toolchain':toolchain_after})
        report={'schema':'troop_dds_fast_bc7_independent_controls/1','passed':True,'checks':len(tests),'cohortRecords':cohort_records,'cohortPayloads':cohort_payloads,'manufacturedPacked':len(packed),'actualFitBlocks':len(actual_fit),'actualFitTiming':json.loads((out/'actual-fit-summary.json').read_text()),'sourceAndDependenciesStable':True,'executedCapturedPythonModules':finder.executed,'ownBootstrapSHA256':_RAW_BOOTSTRAP_SHA256,'executedOwnCapturedSHA256':hashlib.sha256(_CAPTURED_SELF).hexdigest(),'nativeLoadingBoundary':'Interpreter/stdlib/bootstrap trusted; all declared source/package/native/compiler/runtime/input files held Windows read-sharing-only locks while external code executes; native extension loading remains the Python/OS loader.','inputSnapshotSHA256':b.sha(out/'inputs-before.json'),'sourceBindings':b.inventory(b.sources(source)),'frozenPythonCodecSHA256':b.sha(repo/'runtime/troop-dds-20261012/conversion/block_codec.py'),'binarySHA256':binary_sha,'contracts':tests,'fullPageOrFrameProof':False,'pageDDSWritten':False,'gameExecuted':False}
        if directed_report is not None: report['directedAlpha']=directed_report
        b.write(out/'receipt.json',report);print(json.dumps({k:report[k] for k in ('passed','checks','cohortRecords','cohortPayloads','actualFitTiming')}))

    if __name__=='__main__':
        ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,required=True);ap.add_argument('--root',type=Path,required=True);ap.add_argument('--repo',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--binary',type=Path,required=True);ap.add_argument('--binary-sha256',required=True);ap.add_argument('--directed-alpha-controls',type=Path);ap.add_argument('--directed-alpha-controls-sha256');ap.add_argument('--directed-alpha-only',action='store_true');main(ap.parse_args())
