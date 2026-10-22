"""Private one-bank layout admission. No DDS payload reads or deployment API."""
from dataclasses import dataclass
import csv
import hashlib
import io
import json
from pathlib import Path, PureWindowsPath
import re

BANK = 'BepInEx/plugins/ByzantinePreview/units/BorderRider/body_horse_archer_top/'
PREFIX = 'BepInEx/plugins/ByzantinePreview/'
BASE_SHA = 'a9faac75f7bcd9c5c90c58708043ad4ef9d25e016e3e6e84b14db661dd323a57'
TRIAL_SHA = 'd88af90700ff310e8b394634eb4e7f0d626f291b17a8671d58b8650c7c33005a'
RAW_EVIDENCE_SHA = dict(transport=TRIAL_SHA,
    sourceFreeze='fb0cfd80c6adf82ffd6e808dbb3d9341ac3b5e7837a23872330069e40fff7d7f',
    closedQualification='1776d3b17afa3c9a4f7cf2d38dbf7c4cafc31257765bebe828374d159275b349',
    finalReadback='9719bfaf363bd9d68a78d9d41c12f2399af29804925ff6d5673147b2621821b3')
# These are path-only publication projections, not the original receipt bytes.
# evidence/PUBLICATION.json records both identities and the one-time comparison.
EVIDENCE_SHA = dict(transport='552b433ca8b67a60f4e41bfac6627ba3cd8dcb83281c469d55e884edcc7c02bc',
    sourceFreeze='c870f05ce59d43bad9fc1a0591ec22691e719de3b311426b36e046670095901c',
    closedQualification='4afe51d092ca696891546e1dc63b0f7f270aaf3934765c63412a6ec60958d666',
    finalReadback='000d4661793802a64d371597435a121e04e272713cb2d1cd3ee8cc417127b657')
LITERALS = ('slot', 'alt', 'w', 'h', 'pivot_x', 'pivot_y', 'ppu')
COLUMNS = ('slot', 'alt', 'page', 'x', 'y', 'w', 'h', 'pivot_x', 'pivot_y', 'ppu')
COUNTS = dict(baseDdsFiles=983, baseMetadata=168, basePreserved=330,
              ddsFiles=989, previewRows=330, previewPairs=165, metadata=169,
              preserved=329, unchangedDdsRows=981, unchangedMetadataRows=167,
              unchangedPreservedRows=329)


class ContractError(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise ContractError(reason)


def keys(value, expected):
    require(type(value) is dict and set(value) == set(expected), 'Unexpected contract fields')


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def published_evidence(label, raw):
    """Admit exact portable bytes; embedded chain hashes still identify raw originals."""
    require(label in EVIDENCE_SHA and len(raw) <= 256 * 1024 and digest(raw) == EVIDENCE_SHA[label],
            'Wrong published evidence bytes')
    return json.loads(raw)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf8')


def relative(value):
    require(type(value) is str and '\\' not in value and ':' not in value and
            not value.startswith('/') and all(p not in ('', '.', '..') for p in value.split('/')),
            'Noncanonical relative path')
    return value


@dataclass(frozen=True)
class ArtifactPin:
    target: str
    size: int
    sha256: str

    @classmethod
    def admit(cls, value):
        keys(value, ('target', 'bytes', 'sha256'))
        require(type(value['bytes']) is int and value['bytes'] > 0 and
                type(value['sha256']) is str and re.fullmatch('[0-9a-f]{64}', value['sha256']),
                'Invalid artifact pin')
        return cls(relative(value['target']), value['bytes'], value['sha256'])


@dataclass(frozen=True)
class PinnedDocument:
    path: str
    size: int
    sha256: str

    @classmethod
    def admit(cls, value):
        keys(value, ('path', 'bytes', 'sha256'))
        pin = ArtifactPin.admit(dict(target=value['path'], bytes=value['bytes'], sha256=value['sha256']))
        return cls(pin.target, pin.size, pin.sha256)

    def read(self, root, cap):
        path = (root / self.path).resolve()
        require(path.is_relative_to(root.resolve()), 'Pinned document escapes repository')
        require(self.size <= cap, 'Pinned document exceeds cap')
        with path.open('rb') as stream:
            raw = stream.read(cap + 1)
        require(len(raw) == self.size and digest(raw) == self.sha256, 'Pinned document bytes differ')
        return raw


@dataclass(frozen=True)
class PageIdentity:
    pin: ArtifactPin
    role: str
    width: int
    height: int

    @classmethod
    def admit(cls, value):
        keys(value, ('target', 'bytes', 'sha256', 'role', 'width', 'height', 'format',
                     'headerBytes', 'payloadBytes', 'mipLevels', 'alphaMode'))
        pin = ArtifactPin.admit({k: value[k] for k in ('target', 'bytes', 'sha256')})
        name = pin.target.removeprefix(BANK)
        require(pin.target.startswith(BANK) and re.fullmatch(r'page[0-3](?:_m)?\.dds', name),
                'Successor page outside exact bank or page range')
        role = 'mask' if name.endswith('_m.dds') else 'colour'
        expected = dict(role=role, width=2048, height=2048, format='BC7_UNORM', headerBytes=148,
                        payloadBytes=4194304, mipLevels=1, alphaMode=3 if role == 'mask' else 1)
        require(all(type(value[k]) is type(v) and value[k] == v for k, v in expected.items()) and
                pin.size == 4194452, 'Successor page role/header/length differs')
        return cls(pin, role, 2048, 2048)

    def registration(self):
        return (self.pin.target.removeprefix(PREFIX), self.role, self.pin.sha256, self.width, self.height)


def proof_pins(values):
    result = {}
    for value in values:
        name = PureWindowsPath(value['path']).name
        require(name not in result, 'Duplicate proof artifact name')
        result[name] = ArtifactPin.admit(dict(target=BANK + name, bytes=value['bytes'], sha256=value['sha256']))
    return result


def frame_rows(raw):
    reader = csv.DictReader(io.StringIO(raw.decode('utf8')), delimiter='\t')
    require(tuple(reader.fieldnames or ()) == COLUMNS, 'Frame columns differ')
    result = list(reader)
    require(len(result) == 1296 and all(set(r) == set(COLUMNS) and None not in r.values() for r in result),
            'Frame row shape/count differs')
    return result


@dataclass(frozen=True)
class BankReplacement:
    removed: tuple
    added: tuple
    manifest_before: ArtifactPin
    manifest_after: ArtifactPin
    frames_before: ArtifactPin
    frames_after: ArtifactPin

    @classmethod
    def admit(cls, overlay, base, proof, metadata):
        require(overlay['bank'] == BANK, 'Wrong bank')
        require(proof.get('passed') is True and proof.get('state') == 'PRIVATE_SINGLE_BANK_TRANSPORT_ONLY_NEVER_INSTALL'
                and proof.get('installable') is False and proof.get('performanceMeasured') is False,
                'Closed private transport result required')
        for field in ('twoPixelClampCoordinateProof', 'completeSourceShaVerified', 'originalSourcesUnchanged',
                      'pointClampSingleMipRequired', 'linearFalseUnchanged'):
            require(proof.get(field) is True, 'Missing transport obligation: ' + field)
        require(proof.get('encodingOrDecoding') is False and proof.get('shaderUVOrGPUProof') is False and
                proof.get('frames') == 1296 and proof.get('normal') == 1168 and proof.get('alternate') == 128 and
                proof.get('pagePairs') == 4 and proof.get('sourceDimensions') == [4096, 3584] and
                proof.get('destinationSide') == 2048 and tuple(proof.get('unchangedLiteralFrameFields', ())) == LITERALS,
                'Transport scope or frame semantics differ')
        source, output = proof_pins(proof['sourcePins']), proof_pins(proof['files'])
        require(set(source) == {'page0.dds', 'page0_m.dds', 'manifest.json', 'frames.tsv'} and
                set(output) == {f'page{i}{m}.dds' for i in range(4) for m in ('', '_m')} | {'manifest.json', 'frames.tsv'},
                'Transport artifact membership differs')
        source_pins = tuple(ArtifactPin.admit(v) for v in overlay['sourcePins'])
        require(len(source_pins) == 4 and set(source_pins) == set(source.values()), 'Four exact source preimages required')
        removed = tuple(ArtifactPin.admit(v) for v in overlay['removePages'])
        require(removed == (source['page0.dds'], source['page0_m.dds']), 'Named removed pair differs')
        selected = [p for p in base['files'] if p['target'].startswith(BANK)]
        require(len(selected) == 2, 'Base bank page set differs')
        for page, pin in zip(sorted(selected, key=lambda p: p['target']), removed):
            require(page['target'] == pin.target and page['newSHA256'] == pin.sha256 and
                    page['role'] == ('mask' if pin.target.endswith('_m.dds') else 'colour') and
                    page['width'] == 4096 and page['height'] == 3584 and
                    pin.size == 148 + page['dds']['payloadBytes'], 'Base DDS preimage differs')
        added = tuple(PageIdentity.admit(p) for p in overlay['addPages'])
        require(len(added) == 8 and len({p.pin.target.casefold() for p in added}) == 8 and
                {p.pin for p in added} == {v for k, v in output.items() if k.endswith('.dds')},
                'Exact eight proof-bound successor DDSs required')
        replacements = []
        for kind, name in (('manifestReplacement', 'manifest.json'), ('framesReplacement', 'frames.tsv')):
            keys(overlay[kind], ('before', 'after') if kind == 'manifestReplacement' else
                 ('before', 'after', 'literalFields', 'relocationFields'))
            before, after = (ArtifactPin.admit(overlay[kind][v]) for v in ('before', 'after'))
            require(before == source[name] and after == output[name], 'Metadata preimage/output differs')
            replacements.extend((before, after))
        require(overlay['framesReplacement']['literalFields'] == list(LITERALS) and
                overlay['framesReplacement']['relocationFields'] == ['page', 'x', 'y'], 'Frame delta fields differ')
        result = cls(removed, added, *replacements)
        result.validate_metadata(base, metadata)
        return result

    def validate_metadata(self, base, metadata):
        before_manifest, before_frames, after_manifest, after_frames = metadata
        for raw, pin in zip(metadata, (self.manifest_before, self.frames_before, self.manifest_after, self.frames_after)):
            require(len(raw) == pin.size and digest(raw) == pin.sha256, 'Metadata bytes differ from proof')
        self.validate_manifest(before_manifest, after_manifest)
        self.validate_frames(before_frames, after_frames)
        selected = [p for p in base['metadata'] if p['target'].startswith(BANK)]
        require(len(selected) == 1 and selected[0]['target'] == self.manifest_before.target and
                selected[0]['newSHA256'] == self.manifest_before.sha256 and
                selected[0]['kind'] == 'atlas-manifest' and selected[0]['framesPreserved'] == 1296 and
                type(base['preserved']) is dict and
                base['preserved'].get(self.frames_before.target) == self.frames_before.sha256,
                'Base metadata obligations differ')

    def validate_manifest(self, before_manifest, after_manifest):
        before, after = json.loads(before_manifest), json.loads(after_manifest)
        require({k: v for k, v in before.items() if k not in ('pages', 'framesSha256')} ==
                {k: v for k, v in after.items() if k not in ('pages', 'framesSha256')}, 'Unrelated manifest change')
        require(before['framesSha256'].lower() == self.frames_before.sha256 and
                after['framesSha256'] == self.frames_after.sha256, 'Manifest frame pin differs')
        expected_pages = []
        pages = {p.pin.target: p for p in self.added}
        for i in range(4):
            colour, mask = pages[BANK + f'page{i}.dds'], pages[BANK + f'page{i}_m.dds']
            expected_pages.append(dict(name=f'page{i}.dds', mask=f'page{i}_m.dds', width=2048, height=2048,
                                       sha256=colour.pin.sha256, maskSha256=mask.pin.sha256))
        require(after['pages'] == expected_pages, 'Manifest pages differ from exact new pairs')

    def validate_frames(self, before_frames, after_frames):
        original, moved = frame_rows(before_frames), frame_rows(after_frames)
        identities = set()
        normal = 0
        for old, new in zip(original, moved):
            require(all(old[k] == new[k] for k in LITERALS), 'Literal frame fields/order differ')
            identity = (new['slot'], new['alt'])
            require(identity not in identities and new['alt'] in ('0', '1'), 'Duplicate/invalid frame identity')
            identities.add(identity)
            normal += new['alt'] == '0'
            require(int(old['page']) == 0 and 0 <= int(new['page']) < 4, 'Frame page outside paired layout')
            for frame, width, height in ((old, 4096, 3584), (new, 2048, 2048)):
                x, y, w, h = (int(frame[k]) for k in ('x', 'y', 'w', 'h'))
                require(x >= 0 and y >= 0 and w > 0 and h > 0 and x + w <= width and y + h <= height,
                        'Frame outside texture bounds')
            require((int(old['x']) - int(new['x'])) % 4 == 0 and
                    (int(old['y']) - int(new['y'])) % 4 == 0, 'Native compressed texel phase differs')
        require(normal == 1168, 'Normal/alternate census differs')


@dataclass(frozen=True)
class LayoutSuccessor:
    replacement: BankReplacement
    registrations: tuple
    unchanged_files: tuple
    unchanged_metadata: tuple
    unchanged_preserved: tuple

    @classmethod
    def admit(cls, overlay, base, proof, metadata, legacy_rows):
        keys(overlay, ('schema', 'state', 'deployable', 'bank', 'base', 'evidence', 'sourcePins', 'removePages',
                       'addPages', 'manifestReplacement', 'framesReplacement', 'metadataInputs', 'expectedDerivedCounts'))
        require(overlay['schema'] == 'troop_dds_single_bank_layout_overlay/1' and
                overlay['state'] == 'PRIVATE_NOT_DEPLOYABLE' and overlay['deployable'] is False,
                'Private exact successor schema required')
        require(overlay['expectedDerivedCounts'] == COUNTS, 'Expected successor accounting differs')
        require(base.get('schema') == 'troop_dds_conversion/1' and base.get('complete') is True and
                len(base['files']) == 983 and len(base['metadata']) == 168 and len(base['preserved']) == 330 and
                base.get('unchangedFrameTables') is True, 'Immutable complete base shape differs')
        replacement = BankReplacement.admit(overlay, base, proof, metadata)
        removed = {p.target for p in replacement.removed}
        files = tuple(p for p in base['files'] if p['target'] not in removed)
        meta = tuple(p for p in base['metadata'] if p['target'] != replacement.manifest_before.target)
        preserved = tuple((path, sha) for path, sha in base['preserved'].items()
                          if path != replacement.frames_before.target)
        old_selected = {p.target.removeprefix(PREFIX) for p in replacement.removed}
        require(len(legacy_rows) == 324 and len({r[0] for r in legacy_rows}) == 324 and
                {r[0] for r in legacy_rows if r[0] in old_selected} == old_selected, 'Legacy Preview base rows differ')
        rows = tuple(sorted([r for r in legacy_rows if r[0] not in old_selected] +
                            [p.registration() for p in replacement.added]))
        pairs = {}
        for row in rows:
            pairs.setdefault(row[0].replace('_m.dds', '.dds'), {})[row[1]] = row[3:]
        require(len(files) == 981 and len(meta) == 167 and len(preserved) == 329 and
                len(rows) == 330 and len({r[0].casefold() for r in rows}) == 330 and len(pairs) == 165 and
                all(set(p) == {'colour', 'mask'} and p['colour'] == p['mask'] for p in pairs.values()),
                'Derived successor membership/pairing differs')
        return cls(replacement, rows, files, meta, preserved)

    def summary(self):
        return dict(state='PRIVATE_NOT_DEPLOYABLE', deployable=False, counts=COUNTS,
                    unchangedDdsRowsSHA256=digest(canonical(self.unchanged_files)),
                    unchangedMetadataRowsSHA256=digest(canonical(self.unchanged_metadata)),
                    unchangedPreservedRowsSHA256=digest(canonical(self.unchanged_preserved)),
                    frameTables='Exactly named bank frames replaced; other329 preserved paths unchanged',
                    ddsPayloadRead=False, buildOrInstallPerformed=False)


@dataclass(frozen=True)
class LoadedOverlay:
    overlay: dict
    base: dict
    proof: dict
    metadata: tuple

    @classmethod
    def read(cls, root, pin):
        overlay = json.loads(pin.read(root, 128 * 1024))
        base_pin = PinnedDocument.admit(overlay['base'])
        require(base_pin.sha256 == BASE_SHA, 'Wrong immutable base SHA')
        base = json.loads(base_pin.read(root, 8 * 1024 * 1024))
        keys(overlay['evidence'], ('transport', 'sourceFreeze', 'closedQualification', 'finalReadback'))
        require({k: v['sha256'] for k, v in overlay['evidence'].items()} == EVIDENCE_SHA,
                'Wrong frozen evidence SHA set')
        docs = {k: published_evidence(k, PinnedDocument.admit(v).read(root, 256 * 1024))
                for k, v in overlay['evidence'].items()}
        require(docs['closedQualification'].get('passed') is True and docs['finalReadback'].get('passed') is True and
                docs['closedQualification']['freeze']['sha256'] == RAW_EVIDENCE_SHA['sourceFreeze'] and
                docs['finalReadback']['qualification']['sha256'] == RAW_EVIDENCE_SHA['closedQualification'] and
                any(r['label'] == 'actual-bank-trial' and r['result']['sha256'] == TRIAL_SHA
                    for r in docs['closedQualification']['results']), 'Closed evidence chain differs')
        keys(overlay['metadataInputs'], ('sourceManifest', 'sourceFrames', 'outputManifest', 'outputFrames'))
        metadata = tuple(PinnedDocument.admit(overlay['metadataInputs'][k]).read(root, 128 * 1024)
                         for k in ('sourceManifest', 'sourceFrames', 'outputManifest', 'outputFrames'))
        return cls(overlay, base, docs['transport'], metadata)

    def admit(self, legacy_rows):
        return LayoutSuccessor.admit(self.overlay, self.base, self.proof, self.metadata, legacy_rows)
