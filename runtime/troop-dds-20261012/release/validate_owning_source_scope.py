"""Pure metadata admission for exact, agent-reviewed owning-source deltas.
No file system, binary loading, target execution, or ParityGate allowlist use.
document(binding) must first enforce inventoried relative source/SHA/bytes,
ordinary bounded read <=8MiB, raw hash/length, and duplicate-key rejection.
"""
import base64
import hashlib
import json
import re
import ntpath

HEX = re.compile(r"^[0-9a-f]{64}$")
COMMIT = re.compile(r"^[0-9a-f]{40}$")
PG_PROJECT = "tools/abi/ParityGate/ParityGate.csproj"
PRODUCER_BASIS_SHA256 = {'tools/abi/ParityGate/Program.cs': '2370f06f772265121d4b11617cbf086bc6e9128ac6747c3641ef30410be06f14', 'tools/abi/ParityGate/src/InventoryJson.cs': '6ea5e6b71e0e6b36a1c17c04fd238c50aa932b484f603742c91b63e8a9ec8834', 'tools/abi/ParityGate/ParityGate.csproj': 'fbc0d82cf389170a8d5a3a146c815ceaaeb672719608f44c5719cbc8e0a19f83', 'tools/abi/ParityGate/src/Allowlist.cs': '0ca0482ab48a09e4a69389ff636629296843340603a56bfe90e4f686d0c3cc00', 'tools/abi/ParityGate/src/Compare.cs': '0de414ac4a365bf49f7b72806f73383f36ad09b5909ed5b8a5a28560696321a9', 'tools/abi/ParityGate/src/Decompile.cs': 'cdb2d8a47e0e39acdbffffeb6af16fe133b9931b011f9de56dbeb1b12b04df13', 'tools/abi/ParityGate/src/Il.cs': '2d2f26d32171e6516b8ac82db40ae6041dc994c13d47c9f44c30264f722f3b17', 'tools/abi/ParityGate/src/Inventory.cs': '3bec3974910a9a0df902daf966ed28b189dd5701c348397e8d5925daf55b871f', 'tools/abi/ParityGate/src/Metadata.cs': '164d773defb81fd525295a93ce0482458d494e00ece73317ecd0ec6302436245', 'tools/abi/ParityGate/src/Naming.cs': 'ee1c2d2878b4d76e6f2524921ba5569a3a2916d6cb0f2aa3407688ed6d36c1a7', 'tools/abi/ParityGate/src/Render.cs': 'dd049fb0b317660855aefac71c5d26a48810ffc709d86a41e4f53d0bfb5acbed', 'tools/abi/ParityGate/src/StackShape.cs': '9cb12b563e2612b458a7c02c156b7ad8f72b3745fac4406bf9939bcccff93253', 'tools/abi/ParityGate/src/TextDiff.cs': 'd450e03ea783de885eaf8ee0c1df926d57226fa45a595381792b5f453650bcc4'}
LIMITATIONS = [
    'PG2 normalized inventory, not original IL tokens, MVID, timestamps or debug bytes',
    'Agent source review; not a human A3 ParityGate exception',
    'Static source/metadata scope only; no target execution, reachability or live initialization/hook proof',
]

def require(value, message):
    if not value:
        raise ValueError('owning source scope: ' + message)


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(',', ':'), allow_nan=False).encode('utf-8')).hexdigest()


def pin(value):
    return type(value) is str and HEX.fullmatch(value) is not None


def binding(value):
    require(type(value) is dict and set(value) == {'source','sha256','bytes'}, 'artifact binding shape')
    source = value['source']
    require(type(source) is str and source and '\\' not in source and not source.startswith('/')
            and ':' not in source and all(x not in ('', '.', '..') for x in source.split('/')),
            'canonical proof-relative artifact source')
    require(pin(value['sha256']) and type(value['bytes']) is int and 0 < value['bytes'] <= 8*1024*1024,
            'artifact raw hash/length cap')
    return value


def strings(value):
    require(type(value) is list and len(value) <= 100000 and all(type(x) is str for x in value),
            'finite string array')
    return value


def source_path(value):
    require(type(value) is str and value and '\\' not in value and not value.startswith('/') and ':' not in value
            and all(x not in ('', '.', '..') for x in value.split('/')), 'repository-relative source path')
    return value


def inventory(value):
    required = {'assemblyDesc','assemblyAttrs','moduleDesc','moduleAttrs','characteristics','references',
                'moduleReferences','resources','exportedTypes','typeRefKinds','typeOrder','literals',
                'methodCount','bodyCount','types'}
    require(type(value) is dict and set(value) == required, 'full Inventory.Build field set')
    for key in ('assemblyDesc','moduleDesc','characteristics'):
        require(type(value[key]) is str, 'inventory text')
    for key in ('assemblyAttrs','moduleAttrs','typeOrder'):
        strings(value[key])
    for key in ('references','moduleReferences','resources','exportedTypes','typeRefKinds'):
        require(type(value[key]) is dict and all(type(k) is str and type(v) is str for k,v in value[key].items()),
                'inventory keyed text')
    require(type(value['literals']) is dict, 'literal inventory')
    for text, users in value['literals'].items():
        require(type(text) is str, 'literal text'); strings(users)
    for key in ('methodCount','bodyCount'):
        require(type(value[key]) is int and 0 <= value[key] <= 100000, 'inventory count')
    require(type(value['types']) is dict and len(value['types']) <= 100000, 'complete type inventory')
    seen = set()
    for key, t in value['types'].items():
        require(type(key) is str and key.startswith('T:') and type(t) is dict and set(t)=={'desc','attrs','members'},
                'canonical type inventory')
        strings(t['desc']); strings(t['attrs'])
        require(type(t['members']) is dict, 'complete member inventory')
        for member, m in t['members'].items():
            require(member not in seen and type(member) is str, 'unique canonical member'); seen.add(member)
            require(type(m) is dict and set(m)=={'kind','desc','attrs','body'} and
                    m['kind'] in ('method','field','property','event'), 'member field set')
            strings(m['desc']); strings(m['attrs'])
            if m['kind']=='method': strings(m['body'])
            else: require(m['body'] is None, 'nonmethod body must be null')
    return value


def flatten(value, prefix=''):
    # Ordered lists remain atomic. Bodies retain every full normalized line.
    result = {}
    if isinstance(value, dict) and value:
        for k,v in value.items():
            result.update(flatten(v, prefix+'/'+k.replace('~','~0').replace('/','~1')))
    else:
        result[prefix] = value
    require(len(result) <= 100000, 'inventory selector bound')
    return result


def full_deltas(a, b):
    left,right=flatten(a),flatten(b)
    return [{'selector':k, 'baselineSHA256':digest(left[k]) if k in left else None,
             'candidateSHA256':digest(right[k]) if k in right else None}
            for k in sorted(set(left)|set(right)) if k not in left or k not in right or left[k]!=right[k]]


def projections(i):
    metadata = {k:i[k] for k in ('assemblyDesc','assemblyAttrs','moduleDesc','moduleAttrs','types')}
    # Include all methods, not a heuristic list of names that could miss a
    # bootstrap, native delegate, callback registration or module initializer.
    method_rows = {}
    for t,entry in i['types'].items():
        for m,row in entry['members'].items():
            if row['kind']=='method': method_rows[m]=row
    no_bodies = json.loads(json.dumps(metadata))
    for entry in no_bodies['types'].values():
        for m in entry['members'].values(): m.pop('body')
    return {
        'publicApiAndLayout': no_bodies,
        'referencesAndResources':{k:i[k] for k in ('references','moduleReferences','exportedTypes','typeRefKinds','resources')},
        'initializersAndNativeHooks':{'moduleDesc':i['moduleDesc'],'moduleAttrs':i['moduleAttrs'],
            'typeMetadata':{k:{'desc':v['desc'],'attrs':v['attrs']} for k,v in i['types'].items()}, 'allMethods':method_rows},
        'allInventoryFields':i,
    }



def absolute_path(value):
    require(type(value) is str and 0<len(value)<=4096 and '\x00' not in value and
            ntpath.isabs(value) and ntpath.normpath(value)==value, 'canonical absolute Windows metadata path')
    return value


def raw_report_shape(raw, a, b):
    required={'tool','generatedAtUtc','verdict','baseline','candidate','options','normalization','counts',
              'unexplainedMembers','differences','unusedAllowlistEntries','warnings','stats','generatedRenames',
              'needsReview','humanReviewed','host'}
    require(type(raw) is dict and required<=set(raw)<=required|{'error','allowlist'}, 'complete version-specific raw PG2 report')
    require(type(raw['generatedAtUtc']) is str and raw['generatedAtUtc'], 'raw report timestamp')
    for side in ('baseline','candidate'):
        item=raw[side]
        require(type(item) is dict and set(item)=={'path','sha256','size','assembly','compiler'} and
                pin(item['sha256']) and type(item['size']) is int and item['size']>0 and
                type(item['assembly']) is str and type(item['compiler']) is dict and
                all(type(k) is str and type(v) is str for k,v in item['compiler'].items()), 'raw file identity/compiler shape')
        absolute_path(item['path'])
    require(type(raw['options']) is dict and set(raw['options'])=={'refs','keepNops'} and
            type(raw['options']['keepNops']) is bool, 'raw options shape')
    strings(raw['options']['refs']);require(raw['options']['refs'], 'explicit nonempty raw reference directories')
    for path in raw['options']['refs']: absolute_path(path)
    strings(raw['normalization']);strings(raw['warnings']);strings(raw['unexplainedMembers'])
    require(raw['normalization'] and type(raw['host']) is dict and set(raw['host'])=={'runtime','dotnetSdk'} and
            all(type(x) is str for x in raw['host'].values()), 'raw host/normalization shape')
    require(type(raw['differences']) is list and len(raw['differences'])<=100000, 'raw difference shape')
    kinds={'assembly-identity','custom-attribute','module-metadata','type-reference-encoding','type-added','type-removed',
           'type-attributes','type-shape','method-body','string-literal-added','string-literal-removed'}
    kinds|={a+'-'+b for a in ('assembly-reference','module-reference','exported-type','resource') for b in ('added','removed','changed')}
    kinds|={a+'-'+b for a in ('method','field','property','event') for b in ('added','removed','metadata')}
    for row in raw['differences']:
        fields={'member','kind','detail','status','allowlist','humanReviewed'}
        require(type(row) is dict and fields<=set(row)<=fields|{'diffSha256','baseline','candidate','diff'} and
                row['kind'] in kinds and all(type(row[k]) is str for k in ('member','kind','detail','status','allowlist')) and
                row['humanReviewed'] is False, 'unfiltered raw difference fields')
        for key in ('baseline','candidate'):
            if key in row: strings(row[key])
        if 'diff' in row: require(type(row['diff']) is str, 'raw unified diff text')
        if row['kind']=='method-body': require(pin(row.get('diffSha256')), 'full normalized body diff hash')
        else: require('diffSha256' not in row, 'no unclassified full diff hash')
    # Match C# StringComparer.Ordinal, including supplementary Unicode text.
    unexplained=sorted({r['member'] for r in raw['differences']},key=lambda s:s.encode('utf-16-be','surrogatepass'))
    require(raw['unexplainedMembers']==unexplained, 'unfiltered raw unexplainedMembers exact semantic set/order')
    names={'baselineTypes','candidateTypes','baselineTypeDefs','candidateTypeDefs','baselineMethods','candidateMethods',
           'baselineBodies','candidateBodies','baselineLiterals','candidateLiterals','generatedPairedByContent',
           'generatedPairedByOrder','generatedOnlyBaseline','generatedOnlyCandidate','typeDefOrderIdentical'}
    require(type(raw['stats']) is dict and set(raw['stats'])==names, 'raw statistics field set')
    for key in names-{'typeDefOrderIdentical'}:
        require(type(raw['stats'][key]) is int and 0<=raw['stats'][key]<=100000, 'raw typed statistic')
    require(type(raw['stats']['typeDefOrderIdentical']) is bool, 'raw typed order statistic')
    for side,i in (('baseline',a),('candidate',b)):
        methods=[m for t in i['types'].values() for m in t['members'].values() if m['kind']=='method']
        require(i['methodCount']==len(methods) and i['bodyCount']==sum(m['body']!=['.nobody'] for m in methods),
                'available complete canonical method/body inventory counts (merged ambiguity refuses)')
        counts={'Types':len(i['types']),'TypeDefs':len(i['typeOrder']),'Methods':len(methods),
                'Bodies':i['bodyCount'],'Literals':len(i['literals'])}
        require(all(raw['stats'][side+k]==v for k,v in counts.items()), 'raw derived type/literal/method/body counts')
    common_a=[k for k in dict.fromkeys(a['typeOrder']) if k in b['types']]
    common_b=[k for k in dict.fromkeys(b['typeOrder']) if k in a['types']]
    require(raw['stats']['typeDefOrderIdentical']==(common_a==common_b), 'raw common canonical type order')
    require(type(raw['generatedRenames']) is list and len(raw['generatedRenames'])<=100000, 'raw generated rename shape')
    for row in raw['generatedRenames']:
        require(type(row) is dict and set(row)=={'kind','canonical','baseline','candidate','matchedBy'} and
                all(type(v) is str for v in row.values()), 'raw generated canonical rename fields')


def raw_sidecars(bundle):
    require(type(bundle) is dict and bundle.get('schema')=='troop_dds_compiler_sidecar_bytes/1' and
            type(bundle.get('artifacts')) is list and 1<=len(bundle['artifacts'])<=6, 'exact finite actual sidecar byte bundle')
    result={}
    for row in bundle['artifacts']:
        require(type(row) is dict and set(row)=={'binding','base64'}, 'sidecar actual byte row')
        declaration=binding(row['binding']);require(declaration['bytes']<=2*1024*1024, 'raw sidecar2MiB cap')
        data=base64.b64decode(row['base64'],validate=True)
        require(base64.b64encode(data).decode()==row['base64'] and len(data)==declaration['bytes'] and
                hashlib.sha256(data).hexdigest()==declaration['sha256'], 'actual sidecar raw bytes/hash/length')
        require(declaration['source'] not in result, 'duplicate sidecar binding')
        result[declaration['source']]=(declaration,data)
    return result


def sidecar_lines(declaration, sidecars):
    item=sidecars[declaration['source']];require(item[0]==binding(declaration), 'exact captured sidecar descriptor')
    lines=[]
    for line in item[1].decode('utf-8-sig').splitlines():
        raw=base64.b64decode(line,validate=True)
        require(base64.b64encode(raw).decode()==line, 'canonical Base64 compiler sidecar line')
        lines.append(raw.decode('utf-8'))
    require(0<len(lines)<=4096, 'nonempty actual compiler sidecar count')
    return item[1],lines


def actual_input_map(value):
    require(type(value) is dict and 1<=len(value)<=4096, 'finite actual compiler input snapshots')
    require(len({ntpath.normcase(k) for k in value})==len(value), 'actual input path alias')
    for path,row in value.items():
        absolute_path(path)
        require(type(row) is dict and set(row)=={'sha256','bytes'} and pin(row['sha256']) and
                type(row['bytes']) is int and row['bytes']>=0, 'actual compiler input raw hash/length')
    return value



def canonical_source_bytes(pack, expected, source_bindings):
    require(pack.get('schema')=='pg2_committed_source_bytes/1' and set(pack['files'])==set(expected),
            'exact committed/exported producer or mechanism source pack')
    result={}
    for path,item in pack['files'].items():
        source_path(path);bound=source_bindings[path]
        require(item['blobSHA256']==bound['blobSHA256'] and item['exportSHA256']==bound['exportSHA256']==expected[path],
                'separate genuine Git blob/export domains')
        raw=base64.b64decode(item['exportBase64'],validate=True);blob=base64.b64decode(item['blobBase64'],validate=True)
        require(base64.b64encode(raw).decode()==item['exportBase64'] and base64.b64encode(blob).decode()==item['blobBase64'] and
                len(raw)==item['exportBytes'] and len(blob)==item['blobBytes'] and
                hashlib.sha256(raw).hexdigest()==bound['exportSHA256'] and hashlib.sha256(blob).hexdigest()==bound['blobSHA256'],
                'actual raw exported and committed blob bytes, not repeated pin fields')
        result[path]=raw
    return result


def source_export_domain(policy, prefix, files, source_bindings, document):
    commit=policy[prefix+'SourceCommit'];manifest=document(binding(policy[prefix+'SourceExport']))
    require(type(commit) is str and COMMIT.fullmatch(commit) is not None and
            manifest.get('schema')=='troop_dds_committed_source_export/1' and manifest['sourceCommit']==commit,
            'separate exact full committed producer/capture source authority')
    exported=dict(manifest['sourceBindings'])
    for path,sha in manifest.get('extraSourceBindings',{}).items():
        require(path not in exported or exported[path]==sha, 'source export role conflict');exported[path]=sha
    for path,sha in files.items():
        require(exported.get(path)==sha==source_bindings[path]['exportSHA256'] and pin(source_bindings[path]['blobSHA256']),
                'exact actual source export manifest/binding raw bytes')
    return commit


def producer_source_domain(policy, source_bindings, document):
    files=policy['producerSourcePins']
    require(type(files) is dict and set(files)==set(PRODUCER_BASIS_SHA256) and len(files)==13,
            'exact canonical PG2 project and twelve required C# repository roles, no tests/private project')
    commit=source_export_domain(policy,'producer',files,source_bindings,document)
    review=document(binding(policy['producerSourceReview']))
    require(review.get('schema')=='pg2_committed_producer_source_review/1' and
            review['authority']['kind']=='agent-source-review' and review['authority']['human'] is False and
            type(review['authority']['reviewer']) is str and review['authority']['reviewer'].strip() and
            review['disposition']=='PRESERVE_POSITIVE_PRODUCER_IMPLEMENTATION' and review['findings']==[] and
            review['sourceCommit']==commit and
            review['sourceDomain']=={p:source_bindings[p] for p in files} and review['project']==PG_PROJECT,
            'exact agent-reviewed committed producer implementation/project inventory')
    require(review['positiveProducerReview']['sha256']=='bfb95d4f7832e8294e6ce38777dd3d5cbc194a67ad0b2e1fa923ed3dd2240fdb',
            'positive producer basis, not failed scope acceptance')
    document(binding(review['positiveProducerReview']))
    current=canonical_source_bytes(document(binding(review['sourcePack'])),files,source_bindings)
    qualification=policy.get('producerSourceQualification')
    compact={
        'schema':'pg2_compact_complete_source_qualification/1',
        'source':'tools/abi/ParityGate/src/InventoryJson.cs',
        'basisSHA256':'6ea5e6b71e0e6b36a1c17c04fd238c50aa932b484f603742c91b63e8a9ec8834',
        'candidateSHA256':'c865beb7387f980ca765dee8f94f8d71e33d58927c6a3319a3df6b3d86caf731',
        'literalBefore':'WriteIndented = true,', 'literalAfter':'WriteIndented = false,',
        'literalCount':1, 'maximumInventoryBytes':8*1024*1024}
    require(qualification is None or qualification==compact,
            'only exact reviewed compact complete inventory serialization qualification')
    if qualification is not None:
        require(files[compact['source']]==compact['candidateSHA256']
                and review.get('sourceQualification')==compact,
                'actual compact source pin and explicit independent source-review qualification')
    require(set(review['basisSourceBase64'])==set(files), 'complete known positive producer source basis')
    for path,encoded in review['basisSourceBase64'].items():
        old=base64.b64decode(encoded,validate=True)
        require(hashlib.sha256(old).hexdigest()==PRODUCER_BASIS_SHA256[path],
                'exact unchanged positive producer source basis')
        expected=old
        if qualification is not None and path==compact['source']:
            before=compact['literalBefore'].encode('ascii');after=compact['literalAfter'].encode('ascii')
            require(hashlib.sha256(old).hexdigest()==compact['basisSHA256']
                    and old.count(before)==1, 'unique compact serialization basis expression')
            expected=old.replace(before,after)
        require(expected.replace(b'\r\n',b'\n')==current[path].replace(b'\r\n',b'\n'),
                'all producer bytes preserved except the exact qualified indentation flag')
    return files


def portable_binding_policy(policy):
    profile = policy.get('bindingProfile')
    if profile is None:
        return False
    if profile == 'portable-candidate-c1-default-off/1':
        require(source_review_authority(policy) == 'candidate-c1-default-off',
                'exact C1 default-off portable binding profile')
        return True
    require(profile == 'portable-candidate-6d/1' and source_review_authority(policy) == 'candidate-6d',
            'explicit candidate6d portable binding profile')
    return True


def physical_runtime_identity(actual, expected, portable):
    require(type(actual) is dict and set(actual) == {'path','sha256','bytes'},
            'actual physical runtime descriptor')
    absolute_path(actual['path'])
    require(pin(actual['sha256']) and type(actual['bytes']) is int and actual['bytes'] > 0,
            'actual runtime fingerprint')
    return ({k: actual[k] for k in ('sha256','bytes')} == expected if portable else actual == expected)


def portable_comparison_refs(row, wanted, document):
    """Use the already authenticated fixed compiler response, never chosen roots."""
    closure = document(binding(row['compilerClosure']))
    capture = document(binding(closure['capture']))
    evidence = capture['rawClosedEvidence']
    canonical = document(binding(evidence['canonicalInputs']))
    actual = document(binding(evidence['captureResult']))
    argv = current_compiler_msbuild_arguments(row, wanted, closure, actual, canonical, document)
    game = [word[len('-p:GameDir='):] for word in argv if word.startswith('-p:GameDir=')]
    responses = [word[1:] for word in canonical['argv'] if word.startswith('@')]
    require(len(game) == 1 and len(responses) == 1, 'one validated compiler game/response role')
    game = absolute_path(game[0]);response = absolute_path(responses[0])
    root = ntpath.dirname(ntpath.dirname(ntpath.dirname(ntpath.dirname(response))))
    return [ntpath.join(game, 'Stronghold Crusader Definitive Edition_Data', 'Managed'),
            ntpath.join(game, 'BepInEx', 'core'), ntpath.join(game, 'BepInEx', 'plugins', '000shcdese'),
            ntpath.join(root, 'outputs', 'heraldry', 'obj', 'Release')]


def capture_mechanism(spec, policy, source_bindings, document):
    mechanism=document(binding(spec['captureMechanism']))
    names={'nativeKernel','envelope','captureTargets','capturePlan','python','captureCaller','captureOuter'}
    require(mechanism.get('schema')=='pg2_reviewed_capture_mechanism/1' and set(mechanism['roles'])==names,
            'seven named actual source/runtime mechanism roles')
    roles=mechanism['roles'];source_roles=names-{'python'}
    files={roles[name]['source']:roles[name]['exportSHA256'] for name in source_roles}
    require(len(files)==6, 'capture source role alias')
    analyzer=mechanism['analyzerTarget'];require(analyzer['source'] not in files, 'analyzer helper source role alias')
    files[analyzer['source']]=analyzer['sha256']
    # The frozen capture kernel may share a repository path with a newer
    # release validator. Its immutable committed authority is a separate domain;
    # never overwrite or relabel the caller's current release source_bindings.
    domain_ref=binding(policy['captureSourceDomain'])
    domain=document(domain_ref)
    require(type(domain) is dict and set(domain)=={'schema','sourceCommit','sourceExport','sourcePack','sourceBindings'} and
            domain['schema']=='pg2_committed_capture_source_domain/1' and
            domain['sourceCommit']==policy['captureSourceCommit'] and
            domain['sourceExport']==policy['captureSourceExport'] and
            domain['sourcePack']==mechanism['sourcePack'], 'exact independent immutable capture-source authority')
    capture_bindings=domain['sourceBindings']
    require(type(capture_bindings) is dict and set(capture_bindings)==set(files) and len(capture_bindings)==7,
            'exact seven committed capture source bindings; no global release map override')
    for source,row in capture_bindings.items():
        source_path(source)
        require(type(row) is dict and set(row)=={'blobSHA256','exportSHA256'} and
                pin(row['blobSHA256']) and pin(row['exportSHA256']) and row['exportSHA256']==files[source],
                'finite actual capture blob/export source binding')
    commit=source_export_domain(policy,'capture',files,capture_bindings,document)
    sources=canonical_source_bytes(document(binding(mechanism['sourcePack'])),files,capture_bindings)
    paths={}
    for name in source_roles:
        row=roles[name];absolute_path(row['path'])
        require(row['blobSHA256']==capture_bindings[row['source']]['blobSHA256'] and
                row['exportSHA256']==capture_bindings[row['source']]['exportSHA256'] and
                row['bytes']==len(sources[row['source']]), 'named committed capture source role')
        require(row['path'] not in paths, 'capture physical role alias');paths[row['path']]=row['exportSHA256']
    python=roles['python'];absolute_path(python['path'])
    require(set(python)=={'path','sha256','bytes'} and
            physical_runtime_identity(python, policy['capturePython'], portable_binding_policy(policy)) and
            pin(python['sha256']) and type(python['bytes']) is int and python['bytes']>0,
            'separate exact native Python runtime role, never a fictional source binding')
    require(python['path'] not in paths, 'Python/source alias');paths[python['path']]=python['sha256']
    ns=mechanism['namespace']
    require(ns==spec['namespace'] and set(ns)=={'innerRoot','outerRoot','innerResult','outerApproval','innerApproval','sidecarPrefix'},
            'explicit fixed fresh PG2 namespace/approval/sidecar contract')
    for path in ns.values():absolute_path(path)
    require(ns['innerRoot']!=ns['outerRoot'] and ns['innerResult']==ntpath.join(ns['innerRoot'],'RESULT.json') and
            ns['sidecarPrefix']==ntpath.join(ns['innerRoot'],'ParityGate') and
            all('root-owning-compiler-input-capture-1' not in p and 'root-owning-compiler-input-capture-outer1' not in p
                for p in (ns['innerRoot'],ns['outerRoot'])), 'fresh PG namespace cannot borrow used Units Root1')
    adaptation=document(binding(mechanism['adaptation']))
    review=document(binding(mechanism['sourceReview']))
    require(adaptation.get('schema')=='pg2_capture_source_adaptation/1' and set(adaptation['roles'])==source_roles and
            adaptation['sourceCommit']==commit and adaptation['namespace']==ns and adaptation['project']==PG_PROJECT,
            'concrete six-source literal adaptation, not arbitrary hash map')
    basis={'nativeKernel':'24cffe412c60d809f962571bf6c5274811abb3944715abc61741e61ad2b3431c',
           'envelope':'de71e9476ed529487618bd758db7a856c168047829bba247faa1c30c7519f69a',
           'captureTargets':'817d39100d35ee1f100b643e2b223306ec7cd8e2b9583679848fc1d19205ee70',
           'capturePlan':'fcb92207bfa223f0b8f29db0fb10a878ace1a9451bfb5162503ea35add8af1d8',
           'captureCaller':'88ab4b339cf0c1226a3d685d26e78b6a92e2a08f8bd0304fae0a70ed9d77319f',
           'captureOuter':'6c453c379000def9491a0e7d7ebfe78c47de72d2fcc4c9d39e9767705da1f768'}
    facts=[]
    for name in sorted(source_roles):
        row=adaptation['roles'][name];old=base64.b64decode(row['basisBase64'],validate=True)
        require(hashlib.sha256(old).hexdigest()==basis[name], 'named positive baseline source raw bytes')
        value=old;changes=row['changes']
        require(type(changes) is list and len(changes)<=128 and (name not in ('nativeKernel','envelope') or changes==[]),
                'finite reviewed adaptation; kernel/envelope body not rewritten')
        for change in changes:
            require(change['kind'] in ('namespace-literals','project-input-bindings','capture-source-bindings',
                                      'known-compiler-options','explicit-analyzer-opt-in'), 'bounded allowed adaptation category')
            before=base64.b64decode(change['beforeBase64'],validate=True);after=base64.b64decode(change['afterBase64'],validate=True)
            require(before and value.count(before)==1 and type(change['reason']) is str and change['reason'].strip(),
                    'exact unique adaptation span and concrete source-review reason')
            value=value.replace(before,after)
        candidate=sources[roles[name]['source']]
        require(value.replace(b'\r\n',b'\n')==candidate.replace(b'\r\n',b'\n'), 'all candidate capture source bytes accounted for')
        for change in reversed(changes):
            before=base64.b64decode(change['beforeBase64']);after=base64.b64decode(change['afterBase64'])
            require(after and value.count(after)==1, 'unique inverse adaptation span');value=value.replace(after,before)
        require(value==old, 'whole raw inverse back to positive capture source')
        facts.append({'role':name,'basisSHA256':basis[name],'source':roles[name]['source'],
                      'blobSHA256':roles[name]['blobSHA256'],'exportSHA256':roles[name]['exportSHA256'],
                      'changesSHA256':digest(changes)})
    require(review.get('schema')=='pg2_capture_adaptation_source_review/1' and
            review['authority']['kind']=='agent-source-review' and review['authority']['human'] is False and
            type(review['authority']['reviewer']) is str and review['authority']['reviewer'].strip() and
            type(adaptation['author']) is str and adaptation['author'].strip() and
            review['authority']['reviewer']!=adaptation['author'] and
            review['disposition']=='ALLOW_EXACT_SOURCE_ADAPTATION' and review['findings']==[] and
            review['adaptation']==mechanism['adaptation'] and
            review['sourceCommit']==commit and review['roleFacts']==facts and review['namespace']==ns and
            review['project']==PG_PROJECT and review['producerSourcePins']==policy['producerSourcePins'] and
            review['captureSourceDomain']==domain_ref and review['sourceExport']==policy['captureSourceExport'] and
            review['sourcePack']==mechanism['sourcePack'] and review['sourceDomain']==capture_bindings,
            'explicit independently pinned six-role source adaptation review and separate capture domain facts')
    analyzer_basis=base64.b64decode(review['analyzerBasisBase64'],validate=True)
    require(hashlib.sha256(analyzer_basis).hexdigest()=='dccf897fb1eec03a8cecded1f7218b2e7c65a4ce48b078423fa7a33dfb8a98ea' and
            analyzer_basis.replace(b'\r\n',b'\n')==sources[analyzer['source']].replace(b'\r\n',b'\n') and
            analyzer['sha256']==capture_bindings[analyzer['source']]['exportSHA256'] and review['analyzerTarget']==analyzer,
            'committed reviewed analyzer helper, actual export domain with explicit newline-only basis')
    return mechanism,paths


def compiler_words(text):
    # Same finite Windows quote/backslash grammar as the reviewed capture caller.
    require(type(text) is str and '\x00' not in text, 'Csc argument text/NUL')
    result,token,quoted,i,active=[],[],False,0,False
    while i<len(text):
        c=text[i]
        if c in ' \t\r\n' and not quoted:
            if active: result.append(''.join(token));token,active=[],False
            i+=1
        elif c=='\\':
            n=0
            while i<len(text) and text[i]=='\\': n+=1;i+=1
            if i<len(text) and text[i]=='"':
                token.extend('\\'*(n//2))
                if n%2: token.append('"')
                else: quoted=not quoted
                i+=1
            else: token.extend('\\'*n)
            active=True
        elif c=='"':
            require(not (quoted and i+1<len(text) and text[i+1]=='"'), 'unreviewed doubled-quote Csc syntax')
            quoted=not quoted;active=True;i+=1
        else: token.append(c);active=True;i+=1
    require(not quoted, 'unterminated Csc quote')
    if active: result.append(''.join(token))
    require(len(result)<=4096, 'Csc token count')
    return result


def compiler_path(value,cwd):
    require(type(value) is str and value and not any(c in value for c in '\x00\r\n"'), 'Csc path operand')
    # A drive-relative C:foo or root-relative \foo is not relative to the fixed
    # measured project cwd and must never inherit ambient drive state.
    drive,tail=ntpath.splitdrive(value)
    require(not (drive and not ntpath.isabs(value)) and not (not drive and value.startswith(('/', '\\'))), 'ambiguous Windows rooted operand')
    require('..' not in value.replace('/','\\').split('\\'), 'Csc operand traversal')
    result=value if ntpath.isabs(value) else ntpath.join(cwd,value)
    return absolute_path(ntpath.normpath(result))


def verify_pg_msbuild_opt_ins(spec, policy, mechanism, before, document):
    # Preserve the existing literal-inline route. The new route recognizes only
    # the one actual canonical PG globals.rsp, never generic MSBuild expansion.
    flags=('-p:DdsParityGateCaptureNoAnalyzers=true','-p:EnableNETAnalyzers=false')
    if all(all(flag in argv for flag in flags) for argv in spec['argv'].values()):
        return
    response=document(binding(spec['msbuildGlobalsResponse']))
    require(type(response) is dict and set(response)=={'schema','path','sha256','bytes','base64','properties'} and
            response['schema']=='pg2_fixed_msbuild_globals_response/1', 'fixed actual PG MSBuild globals evidence')
    ns=mechanism['namespace'];path=ntpath.join(ns['innerRoot'],'globals.rsp')
    require(response['path']==path and type(response['bytes']) is int and 0<response['bytes']<=2*1024*1024 and
            pin(response['sha256']) and before.get(path)=={'sha256':response['sha256'],'bytes':response['bytes']},
            'exact held PG globals response input')
    raw=base64.b64decode(response['base64'],validate=True)
    require(base64.b64encode(raw).decode()==response['base64'] and len(raw)==response['bytes'] and
            hashlib.sha256(raw).hexdigest()==response['sha256'], 'actual PG globals raw bytes/hash/length')
    obj=absolute_path(spec['ownedIntermediateRoot']);binroot=absolute_path(spec['ownedOutputRoot'])
    require(binroot==ntpath.join(ntpath.dirname(obj),'bin'), 'canonical PG owned output root')
    properties=['-p:Configuration=Release','-p:BaseIntermediateOutputPath='+obj+'/',
        '-p:MSBuildProjectExtensionsPath='+obj+'/',
        '-p:IntermediateOutputPath='+ntpath.join(obj,'Release','net9.0')+'/',
        '-p:BaseOutputPath='+binroot+'/',
        '-p:OutputPath='+ntpath.join(binroot,'Release','net9.0')+'/',
        '-p:Deterministic=true','-p:ContinuousIntegrationBuild=true','-p:DebugType=portable',
        '-p:DebugSymbols=true','-p:UseSharedCompilation=false','-p:EnableNETAnalyzers=false',
        '-p:DdsParityGateCaptureNoAnalyzers=true','-p:SourceRevisionId='+policy['producerSourceCommit']]
    words=[compiler_words(line) for line in raw.decode('utf-8-sig').splitlines()]
    require(len(words)==14 and all(len(row)==1 for row in words) and
            [row[0] for row in words]==properties and response['properties']==properties and
            spec['globalProperties']==properties, 'exact canonical14 PG globals, no duplicate/override/extra response seam')
    require(set(spec['argv'])=={'capture','build1','build2'}, 'fixed three PG phase commands')
    for tag,argv in spec['argv'].items():
        expected=[spec['host']['path'],spec['msbuild']['path'],spec['sourcePaths'][spec['project']],
            '-nologo','-m:1','-nr:false','-v:quiet','@'+path,
            '-p:CustomAfterMicrosoftCSharpTargets='+ntpath.join(ns['innerRoot'],'OwnedCapture.targets'),
            '-p:ProvideCommandLineArgs=true','-p:UseSharedCompilation=false',
            '-p:DdsCaptureRoot='+ns['innerRoot'],'-t:PrepareResources,Compile',
            '-p:SkipCompilerExecution='+('true' if tag=='capture' else 'false'),
            '-p:DdsCaptureTag='+tag,'-getItem:Analyzer,EmbeddedResource']
        require(argv==expected, 'exact raw PG MSBuild argv, one held globals response and no overrides')


def validate_tool_build(producer, policy, source_bindings, document):
    build=document(binding(producer['build']))
    require(build.get('schema')=='troop_dds_pg2_tool_source_build/1' and
            build['recipe']==policy['producerBuildRecipe'], 'actual generated-tool source build/recipe binding')
    spec=document(binding(build['recipe'])); closure=document(binding(build['compilerClosure']))
    require(spec.get('schema')=='troop_dds_pg2_tool_build_recipe/1' and
            spec['sourceFiles']==policy['producerSourcePins'] and spec['sourcePaths']==producer['sourcePaths'] and
            set(spec['sourcePaths'])==set(spec['sourceFiles']) and
            spec['project']==PG_PROJECT, 'canonical actual13-input committed tool project/source recipe')
    mechanism,mechanism_pins=capture_mechanism(spec,policy,source_bindings,document)
    require(spec['captureTargetSHA256']==mechanism['roles']['captureTargets']['exportSHA256'],
            'actual adapted committed capture target, not a used Units target')
    require(physical_runtime_identity(spec['host'], policy['compareCommand']['host'], portable_binding_policy(policy)) and
            spec['compiler']['sha256']=='9dc221f7b2443b91237465346feb70807a02936a600bdf0b777e28232e2d607a' and
            set(spec['argv'])=={'capture','build1','build2'}, 'same approved host and exact SDK compiler/three phase commands')
    require(closure.get('schema')=='troop_dds_evaluated_compiler_closure/1' and
            closure['project']==spec['project'] and closure['sourceFiles']==spec['sourceFiles'] and
            closure['captureTargetSHA256']==spec['captureTargetSHA256'] and closure['inputsBefore']==closure['inputsAfter'],
            'same actual evaluated compiler closure contract')
    before=actual_input_map(closure['inputsBefore'])
    require(closure['committedInputPaths']==spec['sourcePaths'], 'actual compiled thirteen source role/path domain')
    for source,path in spec['sourcePaths'].items():
        require(before[path]['sha256']==spec['sourceFiles'][source], 'compiled source bytes differ from producer source pin')
    for role in ('host','compiler','msbuild'):
        pinrow=spec[role];absolute_path(pinrow['path'])
        require(before[pinrow['path']]=={'sha256':pinrow['sha256'],'bytes':pinrow['bytes']}, 'actual compiler/runtime command input pin')
    phase_cwd=absolute_path(spec['phaseCwd'])
    require(ntpath.normcase(phase_cwd)==ntpath.normcase(ntpath.dirname(spec['sourcePaths'][spec['project']])),
            'fixed canonical PG project directory is the measured phase cwd')
    sidecars=raw_sidecars(document(binding(build['sidecars'])))
    executions=[document(binding(x)) for x in build['builds']]
    require(len(executions)==2 and [x['tag'] for x in executions]==['build1','build2'], 'two actual tool compiler executions')
    raw_args=[];raw_files=[];decoded_args=[];decoded_files=[]
    for run in executions:
        require(run.get('schema')=='troop_dds_source_owner_build_execution/1' and type(run['exitCode']) is int and
                run['exitCode']==0 and run['stopCause'] is None and run['compilerInvoked'] is True and
                run['skipCompilerExecution'] is False and run['project']==spec['project'] and
                run['recipeSHA256']==build['recipe']['sha256'] and run['compilerClosureSHA256']==build['compilerClosure']['sha256'] and
                run['outputDLLSHA256']==producer['toolSHA256'] and pin(run['outputPDBSHA256']), 'actual successful source-to-tool output join')
        phase=document(binding(run['execution']))
        require(phase['argv']==spec['argv'][run['tag']] and
                phase['argv'][:3]==[spec['host']['path'],spec['msbuild']['path'],spec['sourcePaths'][spec['project']]] and
                phase['cwd']==phase_cwd and '-t:PrepareResources,Compile' in phase['argv'] and '-p:SkipCompilerExecution=false' in phase['argv'] and
                '-p:DdsCaptureTag='+run['tag'] in phase['argv'] and
                type(phase['exitCode']) is int and phase['exitCode']==0 and phase['stopCause'] is None and
                type(phase['elapsedSeconds']) in (int,float) and 0<=phase['elapsedSeconds']<90,
                'closed actual tool build command/90s phase')
        a,al=sidecar_lines(run['arguments'],sidecars);f,fl=sidecar_lines(run['files'],sidecars)
        raw_args.append(a);raw_files.append(f);decoded_args.append(al);decoded_files.append(fl)
    require(raw_args[0]==raw_args[1] and raw_files[0]==raw_files[1] and
            executions[0]['outputPDBSHA256']==executions[1]['outputPDBSHA256'], 'deterministic actual arguments/files/DLL/PDB')
    argument_paths=closure['argumentInputPaths'];imports=closure['importPaths']
    require(type(argument_paths) is list and type(imports) is list and len(argument_paths)<=4096 and len(imports)<=4096 and
            all(type(x) is str for x in argument_paths+imports) and
            set(decoded_files[0])|set(argument_paths)|set(imports)==set(before), 'actual source/ref/response/import/configured input union')
    capture=document(binding(closure['capture']));captured_phase=document(binding(capture['execution']))
    require(capture.get('schema')=='troop_dds_compiler_capture_execution/1' and capture['tag']=='capture' and
            type(capture['exitCode']) is int and capture['exitCode']==0 and capture['skipCompilerExecution'] is True and
            capture['compilerInvoked'] is False and capture['project']==spec['project'] and
            sidecar_lines(capture['arguments'],sidecars)[0]==raw_args[0] and
            sidecar_lines(capture['files'],sidecars)[0]==raw_files[0] and
            captured_phase['argv']==spec['argv']['capture'] and
            captured_phase['argv'][:3]==[spec['host']['path'],spec['msbuild']['path'],spec['sourcePaths'][spec['project']]] and
            captured_phase['cwd']==phase_cwd and '-t:PrepareResources,Compile' in captured_phase['argv'] and '-p:SkipCompilerExecution=true' in captured_phase['argv'] and
            '-p:DdsCaptureTag=capture' in captured_phase['argv'] and type(captured_phase['exitCode']) is int and captured_phase['exitCode']==0 and
            captured_phase['stopCause'] is None and type(captured_phase['elapsedSeconds']) in (int,float) and
            0<=captured_phase['elapsedSeconds']<90, 'capture-first actual command/raw sidecars')
    admission=document(binding(closure['admission']))
    require(admission.get('schema')=='troop_dds_compiler_capture_admission/1' and
            admission['captureTargetSHA256']==spec['captureTargetSHA256'] and
            admission['argumentsSHA256']==executions[0]['arguments']['sha256'] and
            admission['filesSHA256']==executions[0]['files']['sha256'] and
            admission['inputsSHA256']==digest(before) and admission['sourceFiles']==spec['sourceFiles'],
            'factual compiler capture reconciliation, no generic passed substitute')
    outer=document(binding(build['outerExecution']));inner=document(binding(build['innerResult']))
    limits={'workSeconds':120,'tailSeconds':5,'totalSeconds':125,'processCommitBytes':1073741824,
            'jobCommitBytes':1073741824,'logBytes':262144,'resultBytes':16777216}
    require(outer.get('schema')=='compiler_capture_outer_actual/1' and outer['passed'] is True and outer['limits']==limits and
            outer['failure'] is None and outer['secondaryCleanup']==[] and outer['secondaryRecordingFailed'] is False and
            outer['closeRecordingFailed'] is False and outer['ownedJobAssignedBeforeGateRelease'] is True and
            outer['ownedJobActiveZero'] is True and type(outer['childExitCode']) is int and outer['childExitCode']==0 and
            outer['closedLogWithinCap'] is True and type(outer['workCompletedSeconds']) in (int,float) and
            0<=outer['workCompletedSeconds']<=120 and type(outer['elapsedSeconds']) in (int,float) and
            0<=outer['elapsedSeconds']<=125 and outer['pinsBefore']==outer['pinsAfter'] and len(outer['pinsBefore'])==10,
            'closed source-capture owned Job/work/tail/input facts')
    for path,sha in mechanism_pins.items():
        require(outer['pinsBefore'][path]['sha256']==sha, 'actual held NAMED capture mechanism source/runtime role')
    require(outer['outerGO']['path']==mechanism['namespace']['outerApproval'] and
            outer['innerApproval']['path']==mechanism['namespace']['innerApproval'] and
            build['innerResultOriginalPath']==mechanism['namespace']['innerResult'], 'actual specific PG namespace/control/result paths')
    actual_argv=outer['argv'];require(actual_argv[:5]==[mechanism['roles']['python']['path'],'-I','-S','-B','-c'] and
            actual_argv[6:8]==[mechanism['roles']['captureCaller']['path'],mechanism['roles']['captureCaller']['exportSHA256']],
            'actual gated PG caller/Python role positions')
    peaks=outer['ownedJobPeaks'];require(set(peaks)=={'peakOwnedProcessCommitBytes','peakOwnedJobCommitBytes'} and
            all(type(v) is int and 0<v<=1073741824 for v in peaks.values()), 'actual tool compiler process/Job commit peaks')
    closes=outer['closeRawResults'];require(len(closes)==12 and
            sorted(x['scope'] for x in closes)==['bootstrap-source']*10+['job','process'] and
            all(type(x['raw']) is int and x['raw']==1 for x in closes), 'all12 exact actual bootstrap/Job/process raw closes')
    require(outer['innerResult']=={'path':build['innerResultOriginalPath'],'sha256':build['innerResult']['sha256'],
                                 'bytes':build['innerResult']['bytes']}, 'outer actual result raw binding')
    require('error' not in inner and inner['componentPassed'] is True and inner['declaredCompilerInputClosurePassed'] is True and
            inner['closure']['passed'] is True and inner['closure']['errors']==[] and inner['closure']['diagnosticRecordsLost'] is False and
            len(inner['closure']['rawCloseResults'])==len(before) and
            all(type(x) is int and x==1 for x in inner['closure']['rawCloseResults']), 'actual tool compiler input close facts')
    for inputs in (inner['inputsBefore'],inner['closure']['finalInputs']):
        require({k:{'sha256':v['sha256'],'bytes':v['bytes']} for k,v in inputs.items()}==before,
                'canonical compiler closure joins actual before/end held result')
    require(inner['actualCompilerArguments']==decoded_args[0] and inner['imports']==imports and
            set(decoded_files[0])<=set(inner['fileUnion'])<=set(decoded_files[0])|set(argument_paths),
            'actual captured Csc source/file/import evidence; configured input superset stays explicit')
    compile_sources=[path for role,path in spec['sourcePaths'].items() if role!=spec['project']]
    effective=[word for argument in decoded_args[0] for word in compiler_words(argument)]
    require(len(effective)<=4096 and not any(word.startswith('@') for word in effective),
            'fixed PG recipe refuses all response operands; no silent skipped effective arguments')
    require(inner['phaseCwd']==phase_cwd and len(compile_sources)==12, 'actual recorded fixed PG Csc operand cwd')
    generated=spec['generatedSourcePaths'];obj=absolute_path(spec['ownedIntermediateRoot'])
    outputs=spec['compilerOutputs'];require(set(outputs)=={'dllPath','pdbPath'}, 'explicit actual tool output pair')
    for path in outputs.values():
        absolute_path(path);require(ntpath.commonpath([obj,path])==obj, 'actual compiler output escapes approved owned obj')
    out_args=[compiler_path(x.split(':',1)[1],phase_cwd) for x in effective if x.lower().startswith(('/out:','-out:'))]
    pdb_args=[compiler_path(x.split(':',1)[1],phase_cwd) for x in effective if x.lower().startswith(('/pdb:','-pdb:'))]
    require(out_args==[outputs['dllPath']] and (pdb_args==[outputs['pdbPath']] or
            (pdb_args==[] and ntpath.splitext(outputs['dllPath'])[0]+'.pdb'==outputs['pdbPath'])) and
            all(x['dll']['path']==outputs['dllPath'] and x['pdb']['path']==outputs['pdbPath'] for x in inner['builds']),
            'actual Csc and inner output paths join exact approved DLL/PDB and hashes')
    require(type(generated) is list and len(generated)<=3 and len(set(generated))==len(generated), 'finite explicit SDK-generated source inventory')
    allowed_generated={'ParityGate.AssemblyInfo.cs','ParityGate.GlobalUsings.g.cs','.NETCoreApp,Version=v9.0.AssemblyAttributes.cs'}
    for path in generated:
        absolute_path(path);require(ntpath.commonpath([obj,path])==obj and ntpath.basename(path) in allowed_generated and path in before,
                                    'SDK generated source must be explicit captured owned obj input')
    actual_sources=set()
    for value in effective:
        if value and not value.startswith(('/','-')):
            path=compiler_path(value,phase_cwd)
            require(path.lower().endswith('.cs') and path not in actual_sources, 'unexpected/duplicate bare Csc source operand')
            actual_sources.add(path)
    require(actual_sources==set(compile_sources)|set(generated), 'all12 owning C# sources plus only explicit SDK generated files; no tests/extra manual source')
    analyzer=document(binding(build['analyzerInventory']))
    stdout=ntpath.join(mechanism['namespace']['innerRoot'],'capture.stdout')
    require(analyzer.get('Items',{}).get('Analyzer')==[] and
            before[stdout]=={'sha256':build['analyzerInventory']['sha256'],'bytes':build['analyzerInventory']['bytes']} and
            inner['analyzers']==[] and not any(x.lower().startswith(('/analyzer:','-analyzer:','/a:','-a:')) for x in decoded_args[0]),
            'actual raw evaluated Analyzer items and Csc analyzer file operands are both empty')
    helper=mechanism['analyzerTarget'];require(before[helper['path']]['sha256']==helper['sha256'], 'actual held analyzer opt-in import')
    verify_pg_msbuild_opt_ins(spec, policy, mechanism, before, document)
    require([x['tag'] for x in inner['builds']]==['build1','build2'] and
            all(x['dll']['sha256']==producer['toolSHA256'] and x['pdb']['sha256']==executions[0]['outputPDBSHA256']
                for x in inner['builds']), 'actual inner deterministic output DLL is the compared generated tool')
    return {'buildSHA256':producer['build']['sha256'],'compilerClosureSHA256':build['compilerClosure']['sha256'],
            'toolSHA256':producer['toolSHA256'],'sourceCount':13}



# Closed source-review origins. Later tooling/documentation commits never become
# the actual compiler or the reviewed provider-source origin.
SIX_D_SOURCE_COMMIT = '6d5a8112d3073f52403c314c9606891836e7ff8c'
SIX_D_SOURCE_EVIDENCE = {
    ('33e1e070e4548ee44b6d7818e68c3b3e28240d7d72150fb4ee3dae6d4e742dbc', 3924),
    ('bb47bf50181961564231d269273c9a7d7b09eb4d5ef03ead2b8c3407bb19fdae', 51206),
    ('28ab48b6aa43d75b21b6bea72ffb385ce4d36474e15c72b1c9f400f94f615d94', 220410),
}
# The three prior records retain their 6d basis. Only this exact committed C1
# correction opts into the new source profile; it still needs fresh compiler,
# PG inventory and current typed source review, never an invented future bridge.
C1_SOURCE_COMMIT = 'f98b53eb0fa862dcfaeca90ea9ebfec1b37283ba'
C1_SOURCE_CORRECTION = {
    'schema': 'troop_dds_c1_selection_bar_default_off/1',
    'sourceFiles': {
        'runtime/units/ByzantineUnits.csproj': '538acda3305b39805657edc485420dc19b0964e367bffbad1987ae55c9a17d4b',
        'runtime/units/src/UnitsPlugin.cs': 'a6ea85cfb7f17c982ee07a10e85815b448bfac66a5741b48edfc994933a8ac52',
    },
}
C1_SOURCE_EVIDENCE = SIX_D_SOURCE_EVIDENCE | {
    ('32d6bca7ebeb055f20287d82edc3c8e8d24cd4fd4c1bbe26665efbee698f1ada', 836),
}
C1_SELECTION_SOURCE_PATHS = {
    'runtime/units/src/SelectionBar.cs', 'runtime/units/src/SelectionBarPolicy.cs',
}
C1_SELECTION_TYPES = {
    'T:ByzantineUnits.BarEntry',
    'T:ByzantineUnits.CarrierButton',
    'T:ByzantineUnits.SelectionBar',
    'T:ByzantineUnits.SelectionBar/<EnsureButton>c__DisplayClass#+0',
    'T:ByzantineUnits.SelectionBar/ClickDelegate',
    'T:ByzantineUnits.SelectionBar/ReadIdentity',
    'T:ByzantineUnits.SelectionBar/Selected',
    'T:ByzantineUnits.SelectionBar/SetupDelegate',
    'T:ByzantineUnits.SelectionBarPolicy',
    'T:ByzantineUnits.SelectionBarPolicy/<CarrierClick>c__DisplayClass#+0',
    'T:ByzantineUnits.SelectionBarPolicy/<KindClick>c__DisplayClass#+0',
    'T:ByzantineUnits.SelectionKind',
}
SIX_D_BASELINE_ROLES = {'ByzantineBorderRiderActions': {'historical': 'ccc69aa48d0866cce8f118533930a637fed0c35ce2a86ebb8e6bd3bab3a85559', 'current': '93b6dee9407cc620455a356cdd63db87b013f71722a46ac10046fbcb8ef88669', 'qualificationSHA256': '82df94ba9ee7d70662d3ed2cd33da7c7b68d71ba8bf8be97b45610cd518b4ccd', 'qualificationBytes': 45599}, 'ByzantineIconBearerController': {'historical': 'e3b90f33a454da2423bc1ad935c8319efdf3889c7ef6bfcd7ae684556b71a0c2', 'current': '070219208beac577e934f2a715a609f135b5130a6482553f660bc0823d854d05', 'qualificationSHA256': '82df94ba9ee7d70662d3ed2cd33da7c7b68d71ba8bf8be97b45610cd518b4ccd', 'qualificationBytes': 45599}, 'ByzantinePreview': {'historical': '4f4908f844a624e2e6ded617fe1f21232029faf11f0d0008c5ef25f293f5af73', 'current': '390233616e91c6125531ee60fbb16667805875e5e0790624b2665a52bf8c3928', 'qualificationSHA256': '7dc4bf9106f5ddac6f0b137be03a0a3cb16e61139e05c84e0ab9a763db098c6d', 'qualificationBytes': 3606}, 'ByzantineTeamHeraldry': {'historical': 'cbf9e74f547e1213d0f1b79ad2d4af88364ea7c5aae867fc4c974597dd857b2f', 'current': 'd33c2e0d5fd26e11bb4d20be758aa6f4824b342fef714fd212a6180eba2d11aa', 'qualificationSHA256': '82df94ba9ee7d70662d3ed2cd33da7c7b68d71ba8bf8be97b45610cd518b4ccd', 'qualificationBytes': 45599}, 'ByzantineUnits': {'historical': '178aedb3bfcd4a1db5be05b9d41338410c76bcb199068be4a69d00c672efb3ec', 'current': 'ee793d47f01f9df9ae3bbc2a388e86181fb126e4d34f01aa01b0561697375bc7', 'qualificationSHA256': '7dc4bf9106f5ddac6f0b137be03a0a3cb16e61139e05c84e0ab9a763db098c6d', 'qualificationBytes': 3606}}


def source_review_authority(policy):
    profile = policy.get('sourceAuthorityProfile')
    if profile is None:
        require(policy.get('sourceCommit') == 'f9a0bdc771322e0becaef72d96f11781757ece08',
                'exact committed final5 source authority')
        return 'legacy-f9'
    if profile == 'candidate-c1-default-off/1':
        require(policy.get('sourceCommit') == C1_SOURCE_COMMIT
                and policy.get('bindingProfile') == 'portable-candidate-c1-default-off/1'
                and policy.get('sourceCorrection') == C1_SOURCE_CORRECTION,
                'exact committed C1 source correction')
        refs = policy.get('sourceEvidence')
        require(type(refs) is list and len(refs) == len(C1_SOURCE_EVIDENCE),
                'exact C1 correction and prior-basis evidence')
        actual = [binding(ref) for ref in refs]
        require(len({ref['source'].casefold() for ref in actual}) == len(actual)
                and {(ref['sha256'], ref['bytes']) for ref in actual} == C1_SOURCE_EVIDENCE,
                'exact C1 correction and prior-basis evidence')
        return 'candidate-c1-default-off'
    require(profile == 'candidate-6d/1' and policy.get('sourceCommit') == SIX_D_SOURCE_COMMIT,
            'exact explicit6d source authority')
    refs = policy.get('sourceEvidence')
    require(type(refs) is list and len(refs) == len(SIX_D_SOURCE_EVIDENCE),
            'exact finite6d source evidence')
    actual = [binding(ref) for ref in refs]
    require(len({ref['source'].casefold() for ref in actual}) == len(actual)
            and {(ref['sha256'], ref['bytes']) for ref in actual} == SIX_D_SOURCE_EVIDENCE,
            'exact finite6d source evidence')
    return 'candidate-6d'


def compiler_source_origin(commit, policy, profile):
    if profile == 'candidate-c1-default-off':
        require(commit == C1_SOURCE_COMMIT == policy.get('sourceCommit'),
                'actual exact committed C1 compiler source origin')
        return commit
    require(type(commit) is str and COMMIT.fullmatch(commit) is not None
            and ((commit == SIX_D_SOURCE_COMMIT == policy['sourceCommit'])
                 if profile == 'candidate-6d' else (profile == 'legacy-f9' and commit != policy['sourceCommit'])),
            'actual compiler versus reviewed source origin')
    return commit


def historical_qualification(scope, row, wanted, recipe, profile):
    provider_policy = wanted['scopeAdmission']
    if profile == 'legacy-f9':
        require(scope['baselineQualification'] == provider_policy['baselineQualification']
                and row['beforeSHA256'] == provider_policy['baselineSHA256'],
                'qualified installed baseline role')
        return binding(scope['baselineQualification'])
    require(profile in ('candidate-6d', 'candidate-c1-default-off') and row['provider'] in SIX_D_BASELINE_ROLES,
            'exact C1 historical qualification provider' if profile == 'candidate-c1-default-off'
            else 'exact6d historical qualification provider')
    roles = SIX_D_BASELINE_ROLES[row['provider']]
    value = scope.get('historicalQualification')
    require(type(value) is dict and set(value) == {'role', 'baselineSHA256', 'evidence'}
            and value['role'] == 'historical-png'
            and value['baselineSHA256'] == roles['historical']
            and provider_policy['baselineSHA256'] == roles['historical']
            and scope['beforeSHA256'] == row['beforeSHA256'] == roles['current']
            and pin(recipe.get('candidateStackContextSHA256')),
            'distinct historical qualification/currentDDS transaction roles')
    ref = binding(value['evidence'])
    require(ref == provider_policy['baselineQualification']
            and ref['sha256'] == roles['qualificationSHA256']
            and ref['bytes'] == roles['qualificationBytes'],
            'exact historical PNG qualification evidence')
    return ref


def current_compiler_msbuild_arguments(row, wanted, closure, actual, canonical, document):
    """Read effective flags while preserving the literal original command.

    Only the fixed reviewed 6d/C1 owner response layouts are accepted. This is not a generic
    MSBuild response expander; compiler_words supplies the existing quote grammar.
    """
    argv = canonical['argv']
    require(type(argv) is list and len(argv) <= 64 and all(type(x) is str for x in argv),
            'finite literal current MSBuild argv')
    responses = [word for word in argv if word.startswith('@')]
    if not responses:
        require(canonical.get('sourceCommit') != C1_SOURCE_COMMIT,
                'C1 requires its fixed actual MSBuild response; inline arguments are not admitted')
        return argv  # Existing literal-inline records and their checks remain unchanged.
    owners = {'ByzantineTeamHeraldry': 'heraldry', 'ByzantinePreview': 'preview',
              'ByzantineUnits': 'units', 'ByzantineIconBearerController': 'icon',
              'ByzantineBorderRiderActions': 'border'}
    require(row['provider'] in owners and canonical.get('sourceCommit') in (SIX_D_SOURCE_COMMIT, C1_SOURCE_COMMIT)
            and actual.get('canonicalOwner') == owners[row['provider']] and len(responses) == 1 and len(argv) == 17,
            'one fixed actual C1 owner MSBuild response' if canonical.get('sourceCommit') == C1_SOURCE_COMMIT
            else 'one fixed actual6d owner MSBuild response')
    owner = owners[row['provider']]
    source_root = absolute_path(canonical['sourceRoot'])
    response_path = absolute_path(responses[0][1:])
    capture_root = ntpath.dirname(response_path)
    root = ntpath.dirname(ntpath.dirname(ntpath.dirname(capture_root)))
    require(response_path == ntpath.join(root, 'outputs', owner, 'capture', 'globals.rsp'),
            'exact original owner response operand')
    require('msbuildGlobalsResponse' in closure, 'actual owner response descriptor required')
    proof = document(binding(closure['msbuildGlobalsResponse']))
    require(type(proof) is dict and set(proof) == {'schema', 'path', 'sha256', 'bytes', 'base64'}
            and proof['schema'] == 'troop_dds_current_fixed_msbuild_globals_response/1'
            and proof['path'] == response_path and pin(proof['sha256'])
            and type(proof['bytes']) is int and 0 < proof['bytes'] <= 64 * 1024,
            'bounded fixed owner response descriptor')
    raw = base64.b64decode(proof['base64'], validate=True)
    require(base64.b64encode(raw).decode() == proof['base64'] and len(raw) == proof['bytes']
            and hashlib.sha256(raw).hexdigest() == proof['sha256'], 'owner response raw bytes/hash/length')
    held = {'sha256': proof['sha256'], 'bytes': proof['bytes']}
    for snapshot in (closure['inputsBefore'], closure['inputsAfter'],
                     actual['inputsBefore'], actual['closure']['finalInputs']):
        require(response_path in snapshot and
                {key: snapshot[response_path][key] for key in ('sha256', 'bytes')} == held,
                'owner response actual input bookends')
    require(response_path in closure['argumentInputPaths']
            and response_path in actual['configuredDependencyFiles'], 'owner response compiler-domain role')
    words = [compiler_words(line) for line in raw.decode('utf-8-sig').splitlines()]
    require(all(len(line) == 1 for line in words) and 22 <= len(words) <= 24,
            'fixed owner response one property per line')
    properties = [line[0] for line in words]
    require(properties[1].startswith('-p:GameDir='), 'fixed owner game root property')
    game = absolute_path(properties[1].split('=', 1)[1])
    obj = ntpath.join(root, 'outputs', owner, 'obj') + '\\'
    expected = ['-p:Configuration=Release', '-p:GameDir=' + game,
        '-p:ManagedDir=' + ntpath.join(game, 'Stronghold Crusader Definitive Edition_Data', 'Managed'),
        '-p:ExtenderDir=' + ntpath.join(game, 'BepInEx', 'plugins', '000shcdese'),
        '-p:BaseIntermediateOutputPath=' + obj, '-p:MSBuildProjectExtensionsPath=' + obj,
        '-p:OutputPath=' + ntpath.join(root, 'outputs', owner, 'bin') + '\\',
        '-p:AppendTargetFrameworkToOutputPath=false', '-p:AppendRuntimeIdentifierToOutputPath=false',
        '-p:SourceRevisionId=' + canonical['sourceCommit'], '-p:EnableSourceControlManagerQueries=false',
        '-p:Deterministic=true', '-p:RestoreConfigFile=' + ntpath.join(root, 'infrastructure', 'offline.NuGet.Config'),
        '-p:RestoreIgnoreFailedSources=false', '-p:RestoreNoCache=true', '-p:NuGetAudit=false',
        '-p:UseSharedCompilation=false', '-p:BuildInParallel=false', '-p:TreatWarningsAsErrors=true',
        '-p:IncludeSourceRevisionInInformationalVersion=false', '-p:ImportDirectoryBuildProps=false',
        '-p:ImportDirectoryBuildTargets=false']
    if owner in ('preview', 'units', 'icon'):
        expected.append('-p:HeraldryReferencePath=' + ntpath.join(root, 'outputs', 'heraldry', 'obj', 'Release', 'ByzantineTeamHeraldry.dll'))
    if owner == 'preview':
        expected.append('-p:DdsPreviewPageIndexDataSource=' + ntpath.join(ntpath.dirname(source_root), 'generated', 'TrustedPageIndexData.g.cs'))
    require(properties == expected, 'exact fixed owner properties; no aliases, nesting or overrides')
    project = ntpath.join(canonical['sourceRoot'], wanted['project'].replace('/', '\\'))
    target = ntpath.join(root, 'infrastructure', owner + '.CaptureCompilerInputs.targets')
    phases = [document(binding(closure['capture']))] + [document(binding(ref)) for ref in row['builds']]
    require([phase['tag'] for phase in phases] == ['capture', 'build1', 'build2'], 'fixed owner three phases')
    for phase in phases:
        tag = phase['tag']
        original = document(binding(phase['rawPhase']))
        expected_argv = [argv[0], argv[1], project, '-nologo', '-m:1', '-nr:false', '-v:quiet', '@' + response_path,
            '-p:CustomAfterMicrosoftCSharpTargets=' + target, '-p:ProvideCommandLineArgs=true',
            '-p:UseSharedCompilation=false', '-p:DdsCaptureRoot=' + capture_root, '-t:PrepareResources,Compile',
            '-p:SkipCompilerExecution=' + ('true' if tag == 'capture' else 'false'), '-p:DdsCaptureTag=' + tag,
            '-getItem:Compile,ReferencePathWithRefAssemblies,Analyzer,EmbeddedResource',
            '-getProperty:NETCoreSdkVersion,CustomAfterMicrosoftCSharpTargets,MSBuildBinPath,RoslynTasksAssembly']
        if canonical['sourceCommit'] == C1_SOURCE_COMMIT and owner == 'units':
            expected_argv[-1] += ',EnableExperimentalSelectionBar'
        require(original['owner'] == owner and original['phase'] == tag and original['argv'] == expected_argv
                and original['exitCode'] == 0 and original.get('error') is None
                and original['closurePassed'] is True and original['ownedActiveAfter'] == 0,
                'fixed response remains bound to original closed phase argv')
        if tag == 'capture':
            require(argv == original['argv'], 'canonical argv remains literal original capture argv')
    return argv[:7] + properties + argv[8:]


def current_compiler_informational_version(row, wanted, closure, actual, document):
    """Keep the explicit property route; derive only the absent-property route.

    The caller retains its exact SourceRevisionId/IncludeSourceRevision guards
    and all existing current compiler/source/output closure checks. document is
    the existing bounded inventoried JSON reader, not a new authority callback.
    """
    capture = document(binding(closure['capture']))
    canonical = document(binding(capture['rawClosedEvidence']['canonicalInputs']))
    argv = current_compiler_msbuild_arguments(row, wanted, closure, actual, canonical, document)
    require(type(argv) is list and all(type(x) is str for x in argv), 'actual informational-version property argv')
    version = wanted['informationalVersion']
    require(type(version) is str and 0 < len(version) <= 256
            and not any(c in version for c in '\x00\r\n'), 'finite wanted informational version')
    explicit = [x for x in argv if x.startswith('-p:InformationalVersion=')]
    # Alternative case, switch spelling, or combined-property syntax must not
    # masquerade as an absent property. The actual canonical spelling is kept.
    mentions = []
    for word in argv:
        option = re.match(r'(?i)^[-/](?:p|property):(.*)$', word)
        if option and re.search(r'(?i)(?:^|[;,])InformationalVersion\s*(?:=|$)', option.group(1)):
            mentions.append(word)
    require(mentions == explicit and len(explicit) <= 1,
            'single canonical informational-version property, no aliases or combined overrides')
    if explicit:
        require(explicit == ['-p:InformationalVersion=' + version], 'explicit stable informational version')
        return

    proof = document(binding(closure['informationalVersionEvidence']))
    require(type(proof) is dict and set(proof) == {'schema', 'provider', 'project', 'candidateDLLSHA256',
                                                'generatedSource', 'sidecars'}
            and proof['schema'] == 'troop_dds_current_generated_informational_version/1'
            and proof['provider'] == row['provider'] == wanted['provider']
            and proof['project'] == row['project'] == wanted['project'] == closure['project']
            and proof['candidateDLLSHA256'] == row['afterSHA256'] and pin(row['afterSHA256']),
            'generated informational-version exact owner/project/output binding')
    project = wanted['project']
    source_path(project)
    project_path = ntpath.join(absolute_path(canonical['sourceRoot']), project.replace('/', '\\'))
    require(canonical['project']['path'] == project_path
            and canonical['project']['sha256'] == wanted['sourceFiles'][project]
            and closure['committedInputPaths'][project] == project_path,
            'generated informational-version committed project identity')
    generated = proof['generatedSource']
    require(type(generated) is dict and set(generated) == {'path', 'sha256', 'bytes', 'base64'}
            and pin(generated['sha256']) and type(generated['bytes']) is int
            and 0 < generated['bytes'] <= 64 * 1024 and type(generated['base64']) is str,
            'bounded raw generated AssemblyInfo bytes')
    path = absolute_path(generated['path'])
    require(ntpath.basename(path) == ntpath.splitext(ntpath.basename(project))[0] + '.AssemblyInfo.cs',
            'project-owned generated AssemblyInfo filename')
    roots = [x[len('-p:BaseIntermediateOutputPath='):] for x in argv
             if x.startswith('-p:BaseIntermediateOutputPath=')]
    require(len(roots) == 1, 'one actual generated-source intermediate root')
    obj = absolute_path(ntpath.normpath(roots[0]))
    require(ntpath.commonpath([obj, path]) == obj and path != obj,
            'generated AssemblyInfo is inside the actual owned intermediate root')
    raw = base64.b64decode(generated['base64'], validate=True)
    require(base64.b64encode(raw).decode() == generated['base64'] and len(raw) == generated['bytes']
            and hashlib.sha256(raw).hexdigest() == generated['sha256'], 'generated AssemblyInfo raw hash/length')
    held = {'sha256': generated['sha256'], 'bytes': generated['bytes']}
    for snapshot in (closure['inputsBefore'], closure['inputsAfter'], actual['inputsBefore'], actual['closure']['finalInputs']):
        require(type(snapshot) is dict and path in snapshot
                and {key: snapshot[path][key] for key in ('sha256', 'bytes')} == held,
                'generated AssemblyInfo actual held input bookends')
    require(type(actual['fileUnion']) is list and actual['fileUnion'].count(path) == 1,
            'generated AssemblyInfo belongs to actual captured file union')
    project_held = actual['inputsBefore'][project_path]
    require(project_held['sha256'] == wanted['sourceFiles'][project], 'generated AssemblyInfo project held source pin')
    text = raw.decode('utf-8-sig')
    expected_line = '[assembly: System.Reflection.AssemblyInformationalVersionAttribute(' + json.dumps(version, ensure_ascii=False) + ')]'
    require(text.count('AssemblyInformationalVersionAttribute') == 1
            and [line.strip() for line in text.splitlines()].count(expected_line) == 1
            and not any(marker in text for marker in ('/*', '*/', '@"', '"""'))
            and not any(line.lstrip().startswith('#') for line in text.splitlines()),
            'single literal active SDK generated informational-version attribute')

    sidecars = raw_sidecars(document(binding(proof['sidecars'])))
    builds = [document(binding(value)) for value in row['builds']]
    phases = [capture] + builds
    require([value['tag'] for value in phases] == ['capture', 'build1', 'build2'],
            'actual generated-version capture and two build phases')
    expected_sidecars, argument_bytes, file_bytes = set(), [], []
    for phase in phases:
        args_raw, args = sidecar_lines(phase['arguments'], sidecars)
        files_raw, files = sidecar_lines(phase['files'], sidecars)
        require(args.count(path) == 1 and path in files,
                'generated AssemblyInfo is an actual Csc source and captured file in every phase')
        expected_sidecars.update((phase['arguments']['source'], phase['files']['source']))
        argument_bytes.append(args_raw)
        file_bytes.append(files_raw)
    require(len(expected_sidecars) == 6 and set(sidecars) == expected_sidecars
            and argument_bytes[0] == argument_bytes[1] == argument_bytes[2]
            and file_bytes[0] == file_bytes[1] == file_bytes[2],
            'six original phase sidecars and exact captured/build argument/file bytes')
    require(type(actual['builds']) is list and len(actual['builds']) == 2
            and [value['tag'] for value in actual['builds']] == ['build1', 'build2']
            and all(value['dll']['sha256'] == row['afterSHA256'] for value in actual['builds'])
            and all(value['outputDLLSHA256'] == row['afterSHA256'] for value in builds),
            'generated informational version belongs to both actual candidate DLL outputs')
    scope = document(binding(row['sourceScope']))
    require(scope['provider'] == row['provider'] and scope['afterSHA256'] == row['afterSHA256'],
            'existing source scope owns generated-version candidate metadata')
    full = document(binding(scope['fullInventory']))
    require(full['schema'] == 'paritygate-full-inventory/1' and full['tool'] == 'ParityGate/2'
            and full['candidate']['sha256'] == row['afterSHA256'],
            'existing DLL-bound complete metadata inventory')
    attrs = strings(full['candidateInventory']['assemblyAttrs'])
    expected_attr = ('[instance [mscorlib]System.Void [mscorlib]System.Reflection.AssemblyInformationalVersionAttribute'
                     '::.ctor([mscorlib]System.String)([mscorlib]System.String '
                     + json.dumps(version, ensure_ascii=False) + ')]')
    require([value for value in attrs if 'AssemblyInformationalVersionAttribute' in value] == [expected_attr],
            'single exact typed emitted informational-version attribute')


def current_compiler_input_closure(row, wanted, policy, source_bindings, document):
    """Join new actual builds to the reviewed unchanged source basis.

    The semantic source review keeps its genuine basis commit. The new compiler
    commit is independently read from original capture evidence, never relabelled.
    """
    mode = policy.get('currentCompilerInputClosure')
    if mode is None:
        require(policy.get('sourceAuthorityProfile') is None,
                'explicit C1 requires actual current compiler input closure'
                if policy.get('sourceAuthorityProfile') == 'candidate-c1-default-off/1'
                else 'explicit6d requires actual current compiler input closure')
        return None
    require(mode == {'schema': 'troop_dds_current_compiler_input_closure/1',
                    'sourceEquality': 'exact-reviewed-basis-and-current-export-bytes',
                    'stableInformationalVersion': True, 'freshActualCaptureRequired': True},
            'exact current compiler input policy')
    profile = source_review_authority(policy)
    closure = document(binding(row['compilerClosure']))
    capture = document(binding(closure['capture']))
    evidence = capture['rawClosedEvidence']
    canonical = document(binding(evidence['canonicalInputs']))
    actual = document(binding(evidence['captureResult']))
    independent = document(binding(evidence['independentClosedCapturePeer']))
    commit = compiler_source_origin(canonical['sourceCommit'], policy, profile)
    require(type(commit) is str and COMMIT.fullmatch(commit) is not None
            and (commit == policy['sourceCommit'] if profile in ('candidate-6d', 'candidate-c1-default-off') else commit != policy['sourceCommit'])
            and actual['canonicalSourceCommit'] == commit
            and actual['canonicalOwner'] == canonical['owner']
            and actual['componentPassed'] is True and actual['declaredCompilerInputClosurePassed'] is True
            and independent.get('schema') == 'troop_dds_current_five_capture_peer/1'
            and independent.get('passed') is True and independent.get('sourceCommit') == commit
            and independent.get('actualCaptureAccepted') is True
            and independent.get('actualDeterministicTwoBuildsAccepted') is True
            and independent['producerResult']['sha256'] == evidence['captureResult']['sha256']
            and independent['producerResult']['bytes'] == evidence['captureResult']['bytes']
            and independent['canonicalInputs']['sha256'] == evidence['canonicalInputs']['sha256'],
            'new actual committed compiler capture and exact independent raw-evidence review required')
    argv = current_compiler_msbuild_arguments(row, wanted, closure, actual, canonical, document)
    require(type(argv) is list and all(type(x) is str for x in argv)
            and argv.count('-p:SourceRevisionId=' + commit) == 1
            and argv.count('-p:IncludeSourceRevisionInInformationalVersion=false') == 1
            and sum(x.startswith('-p:SourceRevisionId=') for x in argv) == 1
            and sum(x.startswith('-p:IncludeSourceRevisionInInformationalVersion=') for x in argv) == 1,
            'actual committed source revision and stable informational-version flags')
    current_compiler_informational_version(row, wanted, closure, actual, document)
    require(actual['closure']['passed'] is True
            and actual['inputsBefore'] == actual['closure']['finalInputs'], 'actual compiler input closure changed')
    owners = {'ByzantineTeamHeraldry': 'heraldry', 'ByzantineBorderRiderActions': 'border',
              'ByzantinePreview': 'preview', 'ByzantineUnits': 'units',
              'ByzantineIconBearerController': 'icon'}
    require(row['provider'] in owners and canonical['owner'] == owners[row['provider']]
            and independent['owner'] == canonical['owner'] and closure['project'] == row['project']
            and row['project'] == wanted['project'], 'actual compiler owner/project role differs')
    root = absolute_path(canonical['sourceRoot'])
    project_path = ntpath.join(root, wanted['project'].replace('/', '\\'))
    require(canonical['project']['path'] == project_path
            and canonical['project']['sha256'] == wanted['sourceFiles'][wanted['project']],
            'actual committed compiler project identity differs')
    require(closure['importPaths'] == actual['imports']
            and closure['inputsBefore'] == closure['inputsAfter']
            and type(actual['fileUnion']) is list and type(actual['configuredDependencyFiles']) is list
            and set(actual['fileUnion']) <= set(closure['inputsBefore'])
            and set(actual['configuredDependencyFiles']) <= set(closure['inputsBefore'])
            and set(closure['committedInputPaths']) == set(wanted['sourceFiles']),
            'actual normalized compiler imports/closure domain differs')
    for physical, item in closure['inputsBefore'].items():
        require(item == {key: actual['inputsBefore'][physical][key] for key in ('sha256', 'bytes')},
                'normalized compiler input differs from actual held input')
    for relative, expected in wanted['sourceFiles'].items():
        physical = ntpath.join(root, relative.replace('/', '\\'))
        require(closure['committedInputPaths'][relative] == physical
                and actual['inputsBefore'][physical]['sha256'] == expected
                and source_bindings[relative]['blobSHA256'] == expected
                and source_bindings[relative]['exportSHA256'] == expected,
                'current literal compiler input differs from reviewed/committed source')
    builds = [document(binding(value)) for value in row['builds']]
    admission = document(binding(closure['admission']))
    require([value['tag'] for value in actual['builds']] == ['build1', 'build2']
            and [value['tag'] for value in builds] == ['build1', 'build2']
            and [value['tag'] for value in independent['phases']] == ['capture', 'build1', 'build2']
            and admission['rawClosedEvidence'] == evidence,
            'actual capture/build phase identities differ')
    for execution, phase in zip([capture] + builds, independent['phases']):
        require(execution['tag'] == phase['tag'] and execution['rawClosedEvidence'] == evidence,
                'normalized phase is not derived from the same actual capture')
        document(binding(execution['rawPhase']))
        for normalized, original in ((execution['rawPhase'], phase['phase']),
                                     (execution['arguments'], phase['argsSidecar']),
                                     (execution['files'], phase['filesSidecar'])):
            require(all(normalized[key] == original[key] for key in ('sha256', 'bytes')),
                    'actual original phase/sidecar raw identity differs')
    for execution, produced in zip(builds, actual['builds']):
        require(produced['dll']['sha256'] == row['afterSHA256'] == execution['outputDLLSHA256']
                and produced['pdb']['sha256'] == execution['outputPDBSHA256'],
                'actual deterministic output differs from normalized candidate/build metadata')
    if profile == 'candidate-c1-default-off':
        c1_default_off_compiler(row, wanted, closure, actual, source_bindings, document)
    return commit


def c1_default_off_compiler(row, wanted, closure, actual, source_bindings, document):
    """C1 only: use the existing actual capture and original three Csc sidecars.

    Configured/held files may retain the experimental sources. Only actual
    Compile items, compiler arguments and the recipe's compiled domain omit them.
    """
    for path, sha in C1_SOURCE_CORRECTION['sourceFiles'].items():
        require(source_bindings[path]['blobSHA256'] == sha
                and source_bindings[path]['exportSHA256'] == sha,
                'exact committed C1 project/plugin source bindings')
    if row['provider'] != 'ByzantineUnits':
        return
    require(row['project'] == 'runtime/units/ByzantineUnits.csproj'
            and all(wanted['sourceFiles'].get(path) == sha
                    for path, sha in C1_SOURCE_CORRECTION['sourceFiles'].items())
            and not C1_SELECTION_SOURCE_PATHS.intersection(wanted['sourceFiles']),
            'C1 Units compiled recipe source domain')
    require(actual['evaluatedProperties'].get('EnableExperimentalSelectionBar') == 'false',
            'actual evaluated C1 selection property is false')
    compile_items = actual['capturedEvaluatedItems']['Compile']
    require(type(compile_items) is list and compile_items,
            'actual evaluated C1 Compile items')
    forbidden = {ntpath.basename(path).casefold() for path in C1_SELECTION_SOURCE_PATHS}
    for item in compile_items:
        require(type(item) is dict and type(item.get('FullPath')) is str,
                'actual evaluated C1 Compile path')
        require(ntpath.basename(item['FullPath']).casefold() not in forbidden,
                'experimental selection source is an evaluated Compile item')
    proof = document(binding(closure['informationalVersionEvidence']))
    sidecars = raw_sidecars(document(binding(proof['sidecars'])))
    phases = [document(binding(closure['capture']))] + [document(binding(ref)) for ref in row['builds']]
    require([phase['tag'] for phase in phases] == ['capture', 'build1', 'build2'],
            'C1 exact actual three compiler phases')
    used = set()
    for phase in phases:
        _, args = sidecar_lines(phase['arguments'], sidecars)
        sidecar_lines(phase['files'], sidecars)
        used.update((phase['arguments']['source'], phase['files']['source']))
        require(args == actual['actualCompilerArguments'],
                'C1 actual capture and both original compiler argument lists agree')
        sources = []
        for argument in args:
            require('byzantine_experimental_selection_bar' not in argument.casefold(),
                    'experimental selection symbol appears in actual Csc arguments')
            words = compiler_words(argument)
            require(len(words) == 1, 'one captured Csc argument token')
            word = words[0]
            # /embed and other option operands must not smuggle either source
            # into the actual compiler argv; the held input corpus stays separate.
            require(not any(name in word.replace('/', '\\').casefold() for name in forbidden),
                    'experimental selection source appears in actual Csc arguments')
            if not word.startswith(('/', '-')) and word.casefold().endswith('.cs'):
                sources.append(word)
        require(sources, 'nonempty actual C1 Csc source list in each phase')
    require(len(used) == 6 and used == set(sidecars), 'C1 exact six original compiler sidecars')


def c1_default_off_inventory(candidate):
    """Require emitted absence after the existing DLL-bound PG inventory checks."""
    types = candidate['types']
    require(not C1_SELECTION_TYPES.intersection(types), 'C1 exact twelve selection-family types emitted')
    require(not any(name.startswith(('T:ByzantineUnits.SelectionBar/',
                                     'T:ByzantineUnits.SelectionBarPolicy/')) for name in types),
            'C1 extra selection-family nested type emitted')
    plugin = types['T:ByzantineUnits.UnitsPlugin']['members']
    require(not any(name.endswith('::selectionBar') for name in plugin),
            'C1 UnitsPlugin selectionBar field emitted')
    start = plugin['M:System.Void ByzantineUnits.UnitsPlugin::Start(BepInEx.Logging.ManualLogSource,System.IntPtr,System.ReadOnlySpan`1<System.Byte>)']
    require(start['kind'] == 'method' and type(start['body']) is list and start['body'],
            'C1 existing Units startup body retained')
    names = ('ByzantineUnits.SelectionBar', 'ByzantineUnits.SelectionBarPolicy',
             'ByzantineUnits.SelectionKind', 'ByzantineUnits.BarEntry', 'ByzantineUnits.CarrierButton')
    require(not any('::selectionBar' in line or any(name in line for name in names) for line in start['body']),
            'C1 Units startup still references selection family')


def compare_command_binding(row, wanted, policy, producer, raw, actual, document):
    portable = portable_binding_policy(policy)
    command=policy['compareCommand']
    if portable:
        require(type(command) is dict and set(command)=={'host','referenceRoles','keepNops'} and
                type(command['host']) is dict and set(command['host'])=={'sha256','bytes'} and
                command['referenceRoles']==['compiler-managed','compiler-bepinex-core','compiler-se','candidate-heraldry'],
                'exact portable compare command roles')
        host_path=absolute_path(producer['argv'][0]);tool_path=absolute_path(producer['toolPath'])
        references=portable_comparison_refs(row, wanted, document)
    else:
        require(type(command) is dict and set(command)=={'host','toolPath','refs','keepNops'} and
                type(command['host']) is dict and set(command['host'])=={'path','sha256','bytes'},
                'root-approved exact compare command grammar')
        host_path=absolute_path(command['host']['path']);tool_path=absolute_path(command['toolPath'])
        references=command['refs']
    require(pin(command['host']['sha256']) and type(command['host']['bytes']) is int and command['host']['bytes']>0 and
            type(command['keepNops']) is bool and command['keepNops']==raw['options']['keepNops'], 'root-approved exact compare command grammar')
    strings(references);require(references and references==raw['options']['refs'], 'exact actual raw comparison references')
    for path in references: absolute_path(path)
    require(tool_path==producer['toolPath'] and
            actual['pinsBefore'][host_path]=={'sha256':command['host']['sha256'],'bytes':command['host']['bytes']},
            'actual command host/tool pins and positions')
    return host_path, tool_path, references


def validate_owning_source_scope(scope, row, wanted, recipe, source_bindings, document):
    """Return derived admission facts, or raise. No generic pass/claims input."""
    require(type(scope) is dict and scope.get('schema')=='troop_dds_owning_source_scope/2', 'scope schema')
    policy=recipe['scopeAdmission']; provider_policy=wanted['scopeAdmission']
    profile = source_review_authority(policy)
    portable = portable_binding_policy(policy)
    require((recipe.get('schema') == 'troop_dds_source_build_recipe/2') == portable,
            'portable recipe/profile agreement')
    scope_keys = {'schema','provider','beforeSHA256','afterSHA256','recipeSHA256','compilerClosureSHA256',
                  'sourceCommit','rawParity','fullInventory','sourcePack','review','producer'}
    scope_keys.add('historicalQualification' if profile in ('candidate-6d', 'candidate-c1-default-off') else 'baselineQualification')
    require(set(scope) == scope_keys, 'exact scope keys')
    current_compiler_commit = current_compiler_input_closure(row, wanted, policy, source_bindings, document)
    require(scope['sourceCommit']==policy['sourceCommit'], 'scope source commit')
    for key in ('provider','beforeSHA256','afterSHA256','recipeSHA256'):
        require(scope[key]==row[key], 'transaction '+key)
    require(scope['provider']==wanted['provider'] and row['project']==wanted['project'] and row['target']==wanted['target'],
            'provider/project/target identity')
    require(pin(row['beforeSHA256']) and pin(row['afterSHA256']) and scope['recipeSHA256']==row['recipe']['sha256'],
            'raw DLL/recipe identities')
    require(scope['compilerClosureSHA256']==binding(row['compilerClosure'])['sha256'], 'compiler closure identity')
    require(document(binding(row['recipe']))==wanted, 'exact provider recipe artifact')
    qualification = historical_qualification(scope, row, wanted, recipe, profile)
    document(qualification)  # historical evidence is separate from the actual compared currentDDS image
    expected=wanted['sourceFiles']
    require(type(expected) is dict and expected and all(source_path(k) and pin(v) for k,v in expected.items()),
            'finite owning-source recipe domain')
    for k,v in expected.items():
        require(recipe['sourceFiles'].get(k)==v and source_bindings[k]['exportSHA256']==v and
                pin(source_bindings[k]['blobSHA256']), 'committed blob/export source domain')
    pack=document(binding(scope['sourcePack']))
    require(set(pack)=={'schema','files'} and pack['schema']=='owning_source_raw_pack/1' and set(pack['files'])==set(expected),
            'exact provider raw source pack')
    raw_sources={}
    for path,entry in pack['files'].items():
        require(set(entry)=={'base64','sha256','bytes'} and entry['sha256']==expected[path], 'source pack raw export pin')
        raw=base64.b64decode(entry['base64'],validate=True)
        require(base64.b64encode(raw).decode()==entry['base64'] and type(entry['bytes']) is int and len(raw)==entry['bytes']
                and hashlib.sha256(raw).hexdigest()==expected[path], 'actual source bytes; no repeated-hash surrogate')
        raw_sources[path]=raw
    raw=document(binding(scope['rawParity'])); projection=document(binding(scope['fullInventory']))
    review=document(binding(scope['review'])); producer=document(binding(scope['producer']))
    require(raw.get('tool')=='ParityGate/2' and raw.get('verdict') in ('PASS','FAIL') and not raw.get('error'), 'completed raw PG2')
    require(raw.get('allowlist') is None and raw['humanReviewed']==[] and raw['needsReview']==[] and
            raw['unusedAllowlistEntries']==[], 'unfiltered raw report; no A3/human/allowlist credit')
    require(raw['baseline']['sha256']==row['beforeSHA256'] and raw['candidate']['sha256']==row['afterSHA256'],
            'raw installed/final DLL report identities')
    require(set(projection)=={'schema','tool','baseline','candidate','normalization','keepNops','baselineInventory','candidateInventory'}, 'inventory projection field set')
    require(projection['schema']=='paritygate-full-inventory/1' and projection['tool']==raw['tool'] and
            projection['normalization']==raw['normalization'] and projection['keepNops']==raw['options']['keepNops'],
            'same PG2 normalized inventory domain')
    for side,sha in (('baseline',row['beforeSHA256']),('candidate',row['afterSHA256'])):
        require(projection[side]=={k:raw[side][k] for k in ('sha256','size','assembly')}, 'inventory raw binary identity')
        require(projection[side]['sha256']==sha, 'inventory side identity')
    a=inventory(projection['baselineInventory']); b=inventory(projection['candidateInventory'])
    if profile == 'candidate-c1-default-off' and row['provider'] == 'ByzantineUnits':
        c1_default_off_inventory(b)
    raw_report_shape(raw,a,b)
    for side,i in (('baseline',a),('candidate',b)):
        for report_suffix,field in (('Types','types'),('Methods','methodCount'),('Bodies','bodyCount')):
            actual=len(i[field]) if field=='types' else i[field]
            require(raw['stats'][side+report_suffix]==actual, 'full inventory/report statistics')
    require(review.get('schema')=='owning_source_agent_scope_review/1' and review['authority']['kind']=='agent-source-review' and review['authority']['human'] is False and
            type(review['authority']['reviewer']) is str and bool(review['authority']['reviewer'].strip()),
            'explicit agent-only review authority')
    require(review['limitations']==LIMITATIONS and review['provider']==row['provider'] and
            review['recipeSHA256']==scope['recipeSHA256'] and review['compilerClosureSHA256']==scope['compilerClosureSHA256'],
            'review scope identity/limitations')
    for key in ('rawParity','fullInventory','sourcePack'):
        require(review[key]==scope[key], 'review exact '+key)
    require(review['sourceCommit']==scope['sourceCommit'] and
            review['sourceDomain']=={k:source_bindings[k] for k in expected}, 'review committed source domain')
    evidence_hashes = ({x[0] for x in C1_SOURCE_EVIDENCE} if profile == 'candidate-c1-default-off' else
                      {x[0] for x in SIX_D_SOURCE_EVIDENCE} if profile == 'candidate-6d' else {
        'ce3d227ea43403a8ce33bc7c2125e32cfaed30551d849b96425616acf6802172',
        '56235e574a22d304ecb7e2b923d9e8ec8797ad36e389e3853b27f0e00deed994'})
    require(review['sourceEvidence'] == policy['sourceEvidence']
            and {x['sha256'] for x in review['sourceEvidence']} == evidence_hashes,
            'frozen fold/review authority')
    for evidence in review['sourceEvidence']: document(binding(evidence))
    behavior=review['expectedBehaviorScope']
    require(type(behavior) is dict and set(behavior)=={'allowedChanges','protectedBehavior','forbiddenChanges'}, 'sanitized behavior scope fields')
    for key in behavior:
        strings(behavior[key]); require(behavior[key] and all(x.strip() and len(x)<=2048 for x in behavior[key]), 'specific behavior scope')
    require(digest(behavior)==provider_policy['expectedBehaviorScopeSHA256'], 'sanitized expected behavior scope')
    require(type(review['sourceSpans']) is list and 0<len(review['sourceSpans'])<=4096, 'finite actual source spans')
    for span in review['sourceSpans']:
        require(set(span)=={'source','startByte','endByte','sha256','purpose'}, 'source span shape')
        data=raw_sources[span['source']]; lo,hi=span['startByte'],span['endByte']
        require(type(lo) is int and type(hi) is int and 0<=lo<hi<=len(data) and pin(span['sha256']) and
                hashlib.sha256(data[lo:hi]).hexdigest()==span['sha256'] and type(span['purpose']) is str and span['purpose'].strip(),
                'exact raw-export source span bytes')
    def reviewed(record):
        require(type(record['sourceSpans']) is list and record['sourceSpans'] and
                all(type(x) is int and 0<=x<len(review['sourceSpans']) for x in record['sourceSpans']) and
                type(record['reason']) is str and 0<len(record['reason'].strip())<=2048, 'specific review fact/spans')
    expected_delta=full_deltas(a,b); facts=review['inventoryDeltas']
    require([{k:r[k] for k in ('selector','baselineSHA256','candidateSHA256')} for r in facts]==expected_delta,
            'ALL full inventory leaf deltas reviewed exactly; additions include full bodies')
    for fact in facts: reviewed(fact)
    rows=raw['differences'];require(type(rows) is list and len(rows)<=100000, 'raw difference inventory')
    require(len({(r['member'],r['kind']) for r in rows})==len(rows), 'unique raw differences')
    require(all(r['status']=='UNEXPLAINED' and r['allowlist']=='UNEXPLAINED' and r['humanReviewed'] is False for r in rows),
            'raw difference classification untouched')
    bykind={}
    for r in rows: bykind[r['kind']]=bykind.get(r['kind'],0)+1
    require(raw['counts']=={'differences':len(rows),'byStatus':{'UNEXPLAINED':len(rows)} if rows else {},
                           'byClass':{'UNEXPLAINED':len(rows)} if rows else {},'byKind':bykind}, 'raw report counts')
    require(raw['verdict']==('FAIL' if rows else 'PASS'), 'raw verdict remains genuine')
    require(raw['warnings']==review['rawWarnings'] and not any('duplicate' in x.lower() or 'not read' in x.lower() for x in raw['warnings']),
            'no incomplete/ambiguous inventory warning')
    require(raw['stats']==review['rawStats'] and raw['generatedRenames']==review['generatedRenames'], 'exact canonical naming/statistics')
    parity_facts=review['parityDeltas']
    require([{k:r[k] for k in ('member','kind','rowSHA256')} for r in parity_facts]==
            [{'member':r['member'],'kind':r['kind'],'rowSHA256':digest(r)} for r in rows], 'all unfiltered report rows reviewed')
    am={k:m for t in a['types'].values() for k,m in t['members'].items()}; bm={k:m for t in b['types'].values() for k,m in t['members'].items()}
    for r,fact in zip(rows,parity_facts):
        reviewed(fact)
        if r['kind']=='method-body':
            text='baseline:\n'+'\n'.join(am[r['member']]['body'])+'\ncandidate:\n'+'\n'.join(bm[r['member']]['body'])
            require(hashlib.sha256(text.encode()).hexdigest()==r['diffSha256']==fact['fullBodyDiffSHA256'],
                    'PG2 full normalized body hash, not display snippet')
        else: require(fact.get('fullBodyDiffSHA256') is None, 'nonbody full hash role')
    pa,pb=projections(a),projections(b)
    require(set(review['invariants'])==set(pa), 'complete API/layout/reference/all-method/inventory scope assessments')
    for name in pa:
        check=review['invariants'][name]; left,right=digest(pa[name]),digest(pb[name])
        require(check['baselineSHA256']==left and check['candidateSHA256']==right and
                check['mode']==('equal' if left==right else 'exact-reviewed-delta'), 'invariant projection hashes/disposition')
        reviewed(check)
    af,bf=flatten(a),flatten(b); selectors=provider_policy['protectedEqualSelectors']
    require(type(selectors) is list and selectors and len(set(selectors))==len(selectors) and
            review['protectedEqualSelectors']==selectors, 'explicit finite protected selector policy')
    for selector in selectors:
        require(type(selector) is str and '*' not in selector and selector in af and selector in bf and af[selector]==bf[selector],
                'protected API/layout/init/native selector changed or absent')
    require(producer.get('schema')=='paritygate_inventory_actual_metadata/1', 'actual bounded producer metadata')
    producer_source_domain(policy,source_bindings,document)
    require(producer['toolSHA256']==policy['producerToolSHA256'] and pin(producer['toolSHA256']) and
            producer['sourcePinsBefore']==producer['sourcePinsAfter']==policy['producerSourcePins'], 'genuine pinned source/tool production')
    require(producer['baselineSHA256']==row['beforeSHA256'] and producer['candidateSHA256']==row['afterSHA256'] and
            producer['rawParity']==scope['rawParity'] and producer['fullInventory']==scope['fullInventory'], 'producer output/input joins')
    require(producer['exitCode']==(2 if rows else 0) and producer['timedOut'] is False, 'genuine raw PG2 exit, no rerelabelled PASS')
    actual=document(binding(producer['execution']))
    require(actual['argv']==producer['argv'] and actual['exitCode']==producer['exitCode'] and
            actual['stopCause'] is None and type(actual['exitCode']) is int and
            type(actual['elapsedSeconds']) in (int,float) and type(actual['externalTimeoutSeconds']) in (int,float) and
            0<=actual['elapsedSeconds']<actual['externalTimeoutSeconds']<=30, 'closed bounded actual producer execution')
    require(actual['pinsBefore']==actual['pinsAfter'] and actual['pinsBefore'], 'actual ordinary before/end pin map')
    require(actual['artifacts']=={'rawParity':scope['rawParity'],'fullInventory':scope['fullInventory']}, 'actual output raw bindings')
    for key,sha in policy['producerSourcePins'].items():
        path=producer['sourcePaths'][key]
        require(actual['pinsBefore'][path]['sha256']==sha, 'actual tool source pin')
    for side,sha in (('baseline',row['beforeSHA256']),('candidate',row['afterSHA256'])):
        require(actual['pinsBefore'][raw[side]['path']]['sha256']==sha, 'actual compared raw binary pin')
    require(actual['pinsBefore'][producer['toolPath']]['sha256']==producer['toolSHA256'] and
            producer['toolPath'] in producer['argv'], 'actual generated tool identity')
    host_path,tool_path,references=compare_command_binding(row, wanted, policy, producer, raw, actual, document)
    wanted_argv=[host_path,tool_path,'--baseline',raw['baseline']['path'],
        '--baseline-sha256',row['beforeSHA256'],'--candidate',raw['candidate']['path'],
        '--candidate-sha256',row['afterSHA256'],'--refs',*references,'--out',producer['rawParityPath'],
        '--inventory-json',producer['fullInventoryPath']]+(['--keep-nops'] if policy['compareCommand']['keepNops'] else [])
    require(producer['argv']==wanted_argv, 'exact supported argv only: host/tool/reference/side positions')
    tool_build=validate_tool_build(producer,policy,source_bindings,document)
    facts = {'scope':'exact-reviewed-owning-source-delta','provider':row['provider'],'sourceCommit':scope['sourceCommit'],
            'recipeSHA256':scope['recipeSHA256'],'rawParitySHA256':scope['rawParity']['sha256'],
            'fullInventorySHA256':scope['fullInventory']['sha256'],'reviewSHA256':scope['review']['sha256'],
            'rawParityVerdict':raw['verdict'],'rawDeltaCount':len(rows),'fullInventoryDeltaCount':len(expected_delta),
            'protectedEqualSelectorCount':len(selectors),'producerBuild':tool_build,'limitations':LIMITATIONS}
    if current_compiler_commit is not None:
        facts['actualCompilerSourceCommit'] = current_compiler_commit
    if profile == 'candidate-c1-default-off':
        facts['sourceAuthorityProfile'] = 'candidate-c1-default-off/1'
        facts['priorSourceBasisCommit'] = SIX_D_SOURCE_COMMIT
        facts['sourceCorrection'] = {'schema': C1_SOURCE_CORRECTION['schema'],
                                    'sourceFiles': dict(C1_SOURCE_CORRECTION['sourceFiles'])}
        if row['provider'] == 'ByzantineUnits':
            facts['selectionBarTypesAbsent'] = sorted(C1_SELECTION_TYPES)
    return facts
