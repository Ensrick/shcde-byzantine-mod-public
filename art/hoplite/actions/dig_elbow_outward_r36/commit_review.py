"""Commit only owned R36 artifacts and Hoplite rows with a private index.

Blender bytes remain binary-identical. Other sessions' staged/unstaged work is
preserved; shared documents are reconstructed from HEAD with owned rows only.
"""
import hashlib
import json
import os
import subprocess
import uuid
from pathlib import Path

H = Path(__file__).resolve().parent
ROOT = H.parents[3]
MOTION = H.parent / 'dig_complete_r36_motion'

def run(*args, env=None, data=None):
    r = subprocess.run(['git', *args], cwd=ROOT, env=env, input=data,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode:
        raise RuntimeError((r.stderr+r.stdout).decode(errors='replace')[-2000:])
    return r.stdout

def subjects(x):
    if isinstance(x, dict):
        yield x
        for value in x.values():
            yield from subjects(value)
    elif isinstance(x, list):
        for value in x:
            yield from subjects(value)

def verify_pin(value):
    if not isinstance(value, dict) or not value.get('path') or not value.get('sha256'):
        raise ValueError('Selected evidence requires a path and SHA256 receipt')
    path = (ROOT/value['path']).resolve()
    if not path.is_relative_to(ROOT) or not path.is_file():
        raise ValueError('Missing or escaping selected evidence: '+str(value['path']))
    if hashlib.sha256(path.read_bytes()).hexdigest() != value['sha256']:
        raise ValueError('Selected evidence bytes changed: '+str(value['path']))
    return path

def main():
    head = run('rev-parse', 'HEAD').decode().strip()
    index = Path(run('rev-parse', '--git-path', 'index').decode().strip())
    if not index.is_absolute():
        index = ROOT / index
    index_sha = hashlib.sha256(index.read_bytes()).hexdigest()
    before = run('ls-files', '--stage').decode().splitlines()
    private = H / 'out' / ('private_index_' + uuid.uuid4().hex)
    env = dict(os.environ, GIT_INDEX_FILE=str(private.resolve()))
    run('read-tree', head, env=env)
    paths = ['art/hoplite/actions/dig_elbow_outward_r36',
             'art/hoplite/actions/dig_complete_r36_motion',
             'art/hoplite/review/dig_elbow_outward_r36',
             'art/hoplite/review/dig_complete_r36_motion/.gitattributes',
             'art/hoplite/review/dig_complete_r36_motion/initial_both_bind',
             'art/hoplite/actions/DIG_CURRENT.json']
    normal = run('ls-files','--cached','--others','--exclude-standard','--',
                 *[p for p in paths if (ROOT/p).exists()]).decode().splitlines()
    normal = list(dict.fromkeys(p for p in normal if not p.startswith((
        'art/hoplite/actions/dig_elbow_outward_r36/out/',
        'art/hoplite/actions/dig_complete_r36_motion/out/'))))
    if normal:
        run('add', '--', *normal, env=env)
    # Keep a complete selected provenance chain, not every exploratory scene/log.
    audit_path = MOTION/'out/final_packaging_audit.json'
    audit = json.loads(audit_path.read_bytes())
    essential = audit['minimum_reconstruction_inputs'] + audit['essential_source_and_seed_proofs']
    force = [(ROOT/p).resolve() for p in essential]
    if any(not p.is_relative_to(ROOT) or not p.is_file() for p in force):
        raise ValueError('A mandatory reconstruction input is missing or escapes the repository')
    force.extend([audit_path, MOTION/'out/final_packaging_render_dependencies.json'])
    # Only the final motion native explicitly pinned by the authority is added.
    authority = json.loads((ROOT/'art/hoplite/actions/DIG_CURRENT.json').read_bytes())
    candidate = authority.get('current_dig_candidate')
    if not candidate or not isinstance(candidate, dict) or not candidate.get('complete_native_loop'):
        raise ValueError('The complete native review candidate must be pinned before committing')
    if candidate and isinstance(candidate, dict) and candidate.get('scene'):
        scene = verify_pin(candidate['scene'])
        if not scene.is_relative_to(MOTION) or scene.suffix != '.blend':
            raise ValueError('Final native escapes owned motion directory')
        force.append(scene)
        for name in ('recipe','mechanical_review','equipped_geometry_review','pixel_review'):
            force.append(verify_pin(candidate[name]))
        verify_pin(candidate['preview'])
        publication = verify_pin(candidate['media_manifest'])
        published = json.loads(publication.read_bytes())
        if published.get('manifest_kind') != 'publication_selection':
            raise ValueError('Use the explicit compact publication selection')
        public_root = ROOT/'art/hoplite/review/dig_complete_r36_motion'
        force.append(publication)
        for p, proof in published['outputs'].items():
            target = (ROOT/p).resolve()
            if not target.is_relative_to(public_root) or hashlib.sha256(target.read_bytes()).hexdigest() != proof['sha256']:
                raise ValueError('Publication output escapes or differs: '+p)
            force.append(target)
        render_manifest = ROOT/published['render_manifest']
        force.append(render_manifest)
        merge = render_manifest.parent/'merge_receipt.json'
        if merge.exists(): force.append(merge)
        for extra in candidate.get('reconstruction_inputs',[]):
            force.append(verify_pin(extra))
    for name in ('current_anatomical_source','current_native_guard',
                 'current_native_motion_solver','current_native_motion_selection',
                 'original_bind_calibration_proof'):
        force.append(verify_pin(authority[name]))
    for name in ('scene','recipe','verification','equipped_geometry_review'):
        force.append(verify_pin(authority['current_static_initial_pose'][name]))
    body = authority.get('unapproved_reusable_body_source')
    if body:
        body_path=verify_pin(body); force.append(body_path)
        body_receipt=json.loads(body_path.read_bytes())
        data=body_receipt.get('bank') or body_receipt.get('source_action') or body_receipt.get('data')
        force.append(verify_pin(data))
    force = list(dict.fromkeys(p.resolve() for p in force))
    if any(not p.is_relative_to(ROOT) or not p.is_file() for p in force):
        raise ValueError('Missing or escaping selected provenance')
    run('add', '-f', '--', *[p.relative_to(ROOT).as_posix() for p in force], env=env)
    shared = {}
    base = json.loads(run('show', head+':PROJECT_WORK_ITEMS.json'))
    now = json.loads((ROOT/'PROJECT_WORK_ITEMS.json').read_bytes())
    for identifier, fields in (('U-HOP', ('current_parts',)), ('U-HOP-02', ('evidence','status'))):
        src = next(r for r in subjects(now) if r.get('id') == identifier)
        dst = next(r for r in subjects(base) if r.get('id') == identifier)
        for field in fields:
            dst[field] = src[field]
    shared['PROJECT_WORK_ITEMS.json'] = (json.dumps(base,indent=2)+'\n').encode()
    for name in ('ISSUES.md','WORK_LOG.md','DESIGN.md'):
        old = run('show',head+':'+name).decode('utf-8',errors='surrogateescape')
        current = (ROOT/name).read_bytes().decode('utf-8',errors='surrogateescape')
        if name == 'ISSUES.md':
            for marker in ('| U-HOP |','| U-HOP-02 -'):
                old_line = next(line for line in old.splitlines() if line.startswith(marker))
                new_line = next(line for line in current.splitlines() if line.startswith(marker))
                old = old.replace(old_line,new_line,1)
        else:
            prefix = '2026-10-08 Sol Hoplite R36' if name == 'WORK_LOG.md' else '2026-10-08 Hoplite R36 confirmed:'
            for line in current.splitlines():
                if line.startswith(prefix) and line not in old:
                    old = old.rstrip()+'\n\n'+line+'\n'
        shared[name] = old.encode('utf-8',errors='surrogateescape')
    if run('diff','--cached','--name-only','--',*shared).strip():
        raise ValueError('Another session staged shared tracking; preserve it and retry deliberately')
    for name, data in shared.items():
        blob = run('hash-object','-w','--stdin',data=data).decode().strip()
        run('update-index','--add','--cacheinfo','100644,'+blob+','+name,env=env)
    changed = run('diff','--cached','--name-only',head,env=env).decode().splitlines()
    # Existing dependencies outside our branch must not absorb another task's
    # changes. Only new immutable dependency assets may be introduced there.
    tracked_before = {line.split('\t',1)[1] for line in before}
    owned_prefixes = ('art/hoplite/actions/dig_elbow_outward_r36/',
                      'art/hoplite/actions/dig_complete_r36_motion/',
                      'art/hoplite/review/dig_elbow_outward_r36/',
                      'art/hoplite/review/dig_complete_r36_motion/')
    own_single = {'art/hoplite/actions/DIG_CURRENT.json', *shared}
    for name in changed:
        if name in tracked_before and name not in own_single and not name.startswith(owned_prefixes):
            raise ValueError('Existing unrelated dependency would change: '+name)
    # Frozen copied source helpers can contain an original extra EOF line.
    # Preserve their published byte identities; enforce substantive whitespace.
    run('-c','core.whitespace=blank-at-eol,space-before-tab,cr-at-eol,-blank-at-eof',
        'diff','--cached','--check',head,env=env)
    tree = run('write-tree',env=env).decode().strip()
    message = b'art(hoplite): develop fixed-grip complete dig review\n\nR36 outward elbow and full-cycle development; original source joint caps and contacts protected. Author review pending, installed B4 unchanged.\n\nAgent: Sol (ChatGPT Codex)\n'
    commit = run('commit-tree',tree,'-p',head,data=message).decode().strip()
    if hashlib.sha256(index.read_bytes()).hexdigest() != index_sha or run('rev-parse','HEAD').decode().strip() != head:
        raise ValueError('Shared index/HEAD moved; private commit preserved '+commit)
    run('update-ref','HEAD',commit,head)
    entries = {line.split('\t',1)[1]:line for line in run('ls-files','--stage',env=env).decode().splitlines()}
    run('update-index','--index-info',data=''.join(entries[p]+'\n' for p in changed).encode())
    after = run('ls-files','--stage').decode().splitlines()
    foreign = lambda lines: {line for line in lines if line.split('\t',1)[1] not in changed}
    assert foreign(before) == foreign(after), 'Unrelated index entries changed'
    receipt = {'commit':commit,'parent':head,'owned_paths':changed,'unrelated_staging_preserved':True,
               'native_binary_bytes_preserved':True,'author_approved':False,'installed':False}
    (H/'out/scoped_commit_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    private.unlink()
    print(json.dumps({'commit':commit,'owned_path_count':len(changed),'unrelated_staging_preserved':True}))

if __name__ == '__main__':
    main()
