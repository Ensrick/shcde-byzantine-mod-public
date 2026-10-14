"""NEW portable test-only semantics role; no native worker/art/game."""
import sys
sys.dont_write_bytecode = True
ROLE = 'semantics'
if globals().get("_CAPTURED_BODY"):
    import copy, hashlib, json, pathlib, ast, types
    from unittest.mock import patch
    PINNED_FIXTURES = {}
    _FAILED_GUARD = None
    def mutations():
        def candidate(rows): return rows[2]['candidates'][-1]
        return (
            ('nonfirst-result-source-SHA', lambda rows: rows[2].update(sourceRGBA_SHA256='0' * 64)),
            ('footer-candidate-total', lambda rows: rows[-1].update(candidates=0)),
            ('footer-fitSeconds', lambda rows: rows[-1].update(fitSeconds=98765.0)),
            ('last-result-source-SHA', lambda rows: rows[-2].update(sourceRGBA_SHA256='0' * 64)),
            ('nonfirst-colour-paired-SHA', lambda rows: rows[2].update(pairedAlpha_SHA256='0' * 64)),
            ('nonfirst-missing-paired-field', lambda rows: rows[2].pop('pairedAlpha_SHA256')),
            ('nonfirst-result-ID', lambda rows: rows[2].update(id=rows[1]['id'])),
            ('nonfirst-extra-result-field', lambda rows: rows[2].update(unreviewed=True)),
            ('nonfirst-empty-candidate-set', lambda rows: rows[2].update(candidates=[])),
            ('nonfirst-duplicate-candidate-payload', lambda rows: rows[2]['candidates'].__setitem__(-1, copy.deepcopy(rows[2]['candidates'][0]))),
            ('nonfirst-malformed-payload', lambda rows: candidate(rows).update(payloadHex='z' * 32)),
            ('nonfirst-reserved-payload', lambda rows: candidate(rows).update(payloadHex='0' * 32)),
            ('nonfirst-config-payload-mismatch', lambda rows: candidate(rows).update(mode=4 if candidate(rows)['mode'] == 5 else 5)),
            ('nonfirst-config-outside-budget', lambda rows: candidate(rows).update(rotation=1)),
            ('nonfirst-config-typed-bool', lambda rows: candidate(rows).update(indexSelector=False)),
            ('nonfirst-decoded-payload-mismatch', lambda rows: candidate(rows).update(decodedNativeRGBAHex='0' * 128)),
            ('nonfirst-negative-objective', lambda rows: candidate(rows).update(objective=-1.)),
            ('nonfirst-objective-source-mismatch', lambda rows: candidate(rows).update(objective=candidate(rows)['objective'] + 1.)),
            ('nonfirst-negative-fitObjective', lambda rows: candidate(rows).update(fitObjective=-1.)),
            ('nonfirst-nonfinite-fitObjective', lambda rows: candidate(rows).update(fitObjective=float('inf'))),
            ('nonfirst-hard-alpha-mismatch', lambda rows: candidate(rows)['hardAlpha'].update(passed=not candidate(rows)['hardAlpha']['passed'])),
            ('nonfirst-extra-candidate-field', lambda rows: candidate(rows).update(unreviewed=True)),
            ('footer-negative-batchSeconds', lambda rows: rows[-1].update(batchSeconds=-1.)),
            ('footer-nonfinite-batchSeconds', lambda rows: rows[-1].update(batchSeconds=float('inf'))),
            ('footer-completed-bool', lambda rows: rows[-1].update(completed=True)),
            ('header-float-budget', lambda rows: rows[0].update(starts=float(rows[0]['starts']))),
        )


    def contract_controls(g, snapshot, capture, read, require, repo, source):
        checks, configs = [], set()
        def passed(name, action):
            action(); checks.append({'name': name, 'passed': True})
        def refused(name, action):
            try:
                action()
            except (ValueError, RuntimeError, KeyError, TypeError, IndexError):
                checks.append({'name': name, 'passed': True, 'expectedRefusal': True})
            else:
                raise AssertionError('Accepted semantic contract negative: ' + name)
        for (role, stage), raw in PINNED_FIXTURES.items():
            inputs, outputs = [list(g.byte_lines(raw[name])) for name in ('input.jsonl', 'output.jsonl')]
            receipt, log = [g.parse_bytes(raw[name]) for name in ('receipt.json', 'worker.log')]
            descriptors = [{'sha256': hashlib.sha256(raw[name]).hexdigest()} for name in ('input.jsonl', 'output.jsonl')]
            binding = receipt['binding']
            require(2 <= len(inputs) <= 3, 'Bounded one-or-two-original-block controlled fixture')
            g.batch_protocol_identity(inputs[0], inputs[1:])
            passed('retained-' + role + '-budget' + str(stage) + '-all-candidates-GREEN',
                   lambda: g.batch_result_contract(inputs, outputs, receipt, log, descriptors, binding))
            configs.update(tuple(c[k] for k in ('mode', 'rotation', 'indexSelector')) for row in outputs[1:-1] for c in row['candidates'])
            if role == 'mask':
                bad = copy.deepcopy(outputs); bad[1]['pairedAlpha_SHA256'] = '0' * 64
                refused('retained-mask-budget' + str(stage) + '-paired-source-SHA',
                        lambda: g.batch_result_contract(inputs, bad, receipt, log, descriptors, binding))
                bad = copy.deepcopy(outputs); bad[1]['sourceRGBA_SHA256'] = '0' * 64
                refused('retained-mask-budget' + str(stage) + '-RGBA-source-SHA',
                        lambda: g.batch_result_contract(inputs, bad, receipt, log, descriptors, binding))
        require(configs == {tuple(c) for c in g.CONFIGS}, 'All twelve worker8 configurations admitted from actual retained outputs')
        checks.append({'name': 'exact-worker8-all12-configurations-no-passthrough', 'passed': True,
                       'configurations': sorted(configs), 'actualNewWorkerExecuted': False})
        # Raw executed source pins remain exact. Git archive CRLF is the only
        # normalization in the historical source-body comparison.
        old = capture(_FAILED_GUARD).replace(b'\r\n', b'\n')
        new = capture(source / 'corpus_native_guard.py').replace(b'\r\n', b'\n')
        def functions(raw):
            rows = raw.splitlines(keepends=True)
            return {node.name: b''.join(rows[node.lineno - 1:node.end_lineno])
                    for node in ast.parse(raw).body if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
        prior, current = functions(old), functions(new)
        #Only these independently reviewed publication bodies may be inverted.
        #The two pinned failed-aec bodies are byte-identical to prior-a633.
        reviewed_publication = {
            'publication_selection_seal': '312e67331bf2962738fcfe087a0b4ff0b4b2aab0592fe2e1823e64917bbe11e1',
            'batch_phase_bounds': '433ee20708fa87ab68ca50feed149ab3d0bfbb0505bb73dacc99b9549c90b9da',
            'batch_resource_package_closure': '4d6e2402d3d64fd69874c70494d010f4fe60b1af1fbab1de7a1f9e93a9878c2e',
        }
        prior_publication = {
            'batch_phase_bounds': 'e87311fd6fa29b22c621f4ca0c0b170d06eaab33ae84dc12d8d876cc145b7151',
            'batch_resource_package_closure': '9ff5ed4b292673a5c39cc072a431499223bee1e2f03790183758a718bd208c23',
        }
        require(all(hashlib.sha256(current[name]).hexdigest() == pin
                    for name, pin in reviewed_publication.items())
                and all(hashlib.sha256(prior[name]).hexdigest() == pin
                        for name, pin in prior_publication.items()),
                'Only exact reviewed publication bodies and pinned prior-a633-equivalent bodies may be inverted')
        publication_inverse = new
        helper = current['publication_selection_seal'] + b'\n\n'
        require(publication_inverse.count(helper) == 1, 'Exact publication helper delimiter/membership differs')
        publication_inverse = publication_inverse.replace(helper, b'', 1)
        for name in prior_publication:
            require(publication_inverse.count(current[name]) == 1, 'Exact publication prior-body replacement membership differs')
            publication_inverse = publication_inverse.replace(current[name], prior[name], 1)
        current = functions(publication_inverse)
        require(set(current) - set(prior) == {'batch_candidate_decode', 'batch_result_contract'}
                and set(prior) <= set(current)
                and all(prior[name] == current[name] for name in prior if name != 'stored_trace'),
                'Only named new helpers plus /3 stored-trace dispatch; all old functions/classes byte exact')
        old_stored = prior['stored_trace']
        expected = old_stored.replace(b"    result = request_rows, result_rows, parse_bytes(captured['receipt.json']), manifest",
            b"    receipt = parse_bytes(captured['receipt.json'])\n    if resource.get('mode') == BATCH_RESOURCE_MODE:\n"
            b"        batch_result_contract(request_rows, result_rows, receipt, log, descriptors, binding)\n"
            b"    result = request_rows, result_rows, receipt, manifest")
        require(expected == current['stored_trace'], 'Exact dispatch diff preserves /1-/2 semantics')
        restored = publication_inverse[:publication_inverse.index(b'def batch_candidate_decode(')] + publication_inverse[publication_inverse.index(b'def batch_resource_ledger('):]
        restored = restored.replace(current['stored_trace'], old_stored)
        require(restored == old, 'Entire guard byte delta exactly new helpers plus /3 dispatch')
        checks.append({'name': 'all-protected-functions-byte-equal-and-exact3-only-dispatch', 'passed': True,
                       'protectedFunctionClassCount': len(prior) - 1,
                       'reviewedPublicationFunctionLF_SHA256': reviewed_publication,
                       'restoredPriorPublicationFunctionLF_SHA256': prior_publication})
        for length in (0, 15, 17):
            refused('scalar-retained-payload-length-' + str(length), lambda length=length: g.batch_candidate_decode(bytes(length)))
        evidence, prepared = snapshot['capsule']()
        original = g.batch_result_contract
        counts = []
        def counted(*args):
            counts.append(len(args[0]) - 1)
            return original(*args)
        with patch.object(g, 'batch_result_contract', counted):
            g.verify_all_batch_traces(evidence, dict(snapshot['recipe'], fitter=snapshot['binding']), snapshot['closed'])
            selected = bytes.fromhex(snapshot['candidate']['payloadHex'])
            g.check_batch(evidence, prepared, selected, snapshot['binding'])
        require(counts == [len(snapshot['input_rows']) - 1], 'All-record validation exactly once cached for common and selected trace')
        checks.append({'name': 'all-record-common-and-selected-replay-parsed-validated-once', 'passed': True,
                       'requests': counts[0], 'candidates': sum(len(r['candidates']) for r in snapshot['output_rows'][1:-1])})
        return checks

    def controls(env, args):
        global _FAILED_GUARD
        _FAILED_GUARD = args.failed_batch_guard
        g = env.guard; snapshot = {}
        for key, (_, raw) in env.fixtures.items():
            if key != 'actual': PINNED_FIXTURES[key] = raw
        old_capture = env.capture
        trace_module = env.module('portable_actual_trace_controls', env.source / 'test_batch_trace.py')
        control_path = str(env.source / 'test_batch_trace.py')
        def trace(frame, event, arg):
            if event == 'return' and frame.f_code.co_name == 'main' and frame.f_code.co_filename == control_path:
                snapshot.update(frame.f_locals)
            return trace
        sys.settrace(trace)
        try:
            trace_module.main(types.SimpleNamespace(out=str(env.out / 'trace44'), actual_batch=str(env.fixtures['actual'][0]),
                previous_guard=args.previous_guard, resource_source=args.producer_resource))
        finally: sys.settrace(None)
        env.require(snapshot and len(snapshot['checks']) == 44, 'Retained trace44 unchanged')
        failures = []
        for name, mutate in mutations():
            changed_raw = dict(snapshot['raw'])
            output_rows = [json.loads(line) for line in changed_raw['output.jsonl'].splitlines()]
            env.require(len(output_rows) > 3, 'Actual multi-record batch required')
            mutate(output_rows)
            changed_raw['output.jsonl'] = b''.join((json.dumps(row, separators=(',', ':')) + '\n').encode() for row in output_rows)
            receipt = copy.deepcopy(snapshot['original_receipt'])
            receipt['outputSHA256'] = hashlib.sha256(changed_raw['output.jsonl']).hexdigest()
            changed_raw['receipt.json'] = (json.dumps(receipt, separators=(',', ':')) + '\n').encode()
            log = json.loads(changed_raw['worker.log']); log['outputSHA256'] = receipt['outputSHA256']
            changed_raw['worker.log'] = (json.dumps(log, separators=(',', ':')) + '\n').encode()
            manifest = copy.deepcopy(snapshot['manifest'])
            for leaf, raw in changed_raw.items(): manifest['members'][leaf].update(sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw))
            evidence, prepared = snapshot['capsule'](changed_manifest=manifest, changed_raw=changed_raw)
            for kind, leaf in (('input','input.jsonl'),('output','output.jsonl'),('receipt','receipt.json')):
                prepared['fitInputTrace'][kind].update(manifest['members'][leaf])
            evidence.resource_cache = copy.deepcopy(snapshot['closed'])
            reference = prepared['fitInputTrace']['input']['storage']; identity = {k: reference[k] for k in ('sha256','bytes')}
            evidence.resource_cache['files'][reference['source']].update(identity)
            evidence.resource_cache['leases'][snapshot['lease_id']]['storedTraceSeals'][reference['source']] = {'archive': identity, 'members': manifest['members']}
            try: g.verify_all_batch_traces(evidence, dict(snapshot['recipe'], fitter=snapshot['binding']), evidence.resource_cache)
            except (ValueError,RuntimeError,KeyError,TypeError,IndexError) as error:
                failures.append({'name':name,'passed':True,'expectedRefusal':True,'error':str(error),'rawOutputSHA256':receipt['outputSHA256']})
            else: raise AssertionError('Accepted semantic negative: ' + name)
        focused = contract_controls(g, snapshot, env.capture, env.read, env.require, pathlib.Path('.'), env.source)
        env.require(len(failures)==26 and len(focused)==18, 'Exact semantic/focused counts required')
        return {'schema':'troop_dds_portable_batch_semantic_controls/1','passed':True,
            'semanticNegativeCount':len(failures),'focusedControlCount':len(focused),'traceControlCount':44,
            'semanticNegatives':failures,'focusedControls':focused,
            'actualRequestRecords':len(snapshot['input_rows'])-1,'actualCandidates':sum(len(r['candidates']) for r in snapshot['output_rows'][1:-1]),
            'boundary':'Original26 semantic refusals and18 contract assertions with retained63/189 real worker bytes plus6 existing tiny controlled fixtures; captured consumer/producer, manufactured volume/recipe/job envelope. No new native worker, original-page decode or corpus acceptance.'}
elif __name__ == '__main__':
    import hashlib, pathlib, types
    def pinned_arg(flag):
        if sys.argv.count(flag) != 1: raise SystemExit('Exactly one ' + flag + ' required')
        return sys.argv[sys.argv.index(flag) + 1]
    entry = pathlib.Path(__file__).absolute()
    own = entry.read_bytes(); expected = pinned_arg('--self-sha256')
    if hashlib.sha256(own).hexdigest() != expected: raise SystemExit('Executing test source SHA differs')
    support = entry.with_name('batch_control_support.py'); raw = support.read_bytes()
    if hashlib.sha256(raw).hexdigest() != pinned_arg('--support-sha256'): raise SystemExit('Executing support SHA differs')
    module = types.ModuleType('captured_batch_control_support'); module.__file__ = str(support)
    exec(compile(raw, str(support), 'exec', dont_inherit=True), module.__dict__)
    module.launch(entry, own, expected, ROLE)
