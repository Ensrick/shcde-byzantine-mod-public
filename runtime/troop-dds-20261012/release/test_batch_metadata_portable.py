"""NEW portable test-only metadata role; no native worker/art/game."""
import sys
sys.dont_write_bytecode = True
ROLE = 'metadata'
if globals().get("_CAPTURED_BODY"):
    import json
    def controls(env, args):
        g = env.guard
        m = env.read(args.matrix, args.matrix_sha256); recipe = env.read(args.recipe, args.recipe_sha256); count = 0
        for row in m['rows']:
            if row['phase'] not in ('fit_stage_open','fit_batch','fit_stage_close'):continue
            batch=row['prospectiveBatch'] if row['phase']=='fit_batch' else None
            assert g.batch_upper(recipe['diskPolicy'],1024**2,batch)==row['upperBound']
            blocks=min(recipe['maximumBlocksPerStage'],row['physicalDimensions'][0]*row['physicalDimensions'][1]//16)
            assert row['scopeMaximumRequests']==blocks*row['originalAlphaContexts']
            assert row['scopeMaximumBatches']==((blocks+255)//256)*row['originalAlphaContexts']
            if batch:
                # Synthetic fixed-width metadata grammar only; no original/source pixel proof.
                requests=[dict(id=format(i,'064x'),role=row['role'],rgbaHex='00'*64,
                          **({'pairedAlphaHex':'ff'*16} if row['role']=='mask' else {})) for i in range(batch['recordCount'])]
                header={'schema':'troop_dds_fast_bc7_fit_batch/1','pixelOrder':'native-bottom-up-x+4*y','records':len(requests),**g.BUDGETS[row['stage']]}
                derived,stage=g.batch_protocol_identity(header,requests)
                assert derived=={k:batch[k] for k in derived} and stage==row['stage']
            count+=1
        assert count == 3042
        return {'schema': 'troop_dds_portable_consumer_batch_metadata/1', 'passed': True, 'comparedBatchScopeRows': count,
                'count': count, 'completeSourceMatrixRows': 5070, 'globalRows': 3, 'fullOriginalCounts': m['counts'],
                'completionGuaranteed': False, 'pagePublicationBoundUnchanged': True,
                'boundary': 'Original3042 metadata assertions; captured real dimensions/context counts, fixed-width synthetic grammar only. No original page/pixel/full corpus proof.'}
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
