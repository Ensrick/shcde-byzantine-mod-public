"""Produce one fresh source-bound bank candidate; no encoder, install or native calls."""
import argparse
import csv
from dataclasses import dataclass
import io
import json
from pathlib import Path, PureWindowsPath
import sys
import traceback
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from block_repacker import ValidatedDds, Frame, PackingPlan, COLUMNS, admit_metadata, require, sha
import transport_checks as checks
from source_binding import SourceCommitBinding, AREA
from layout_overlay import TRIAL_SHA, digest, PinnedDocument


@dataclass(frozen=True)
class ProductionInputs:
    bank: Path
    manifest_sha: str = '0d70ca39292f58739b220d7b48b52841dffbdc36fae697b9ddc91fcbd8ec1d0a'
    frames_sha: str = 'ff11e797eb9f71bbca2c065ecc6b65fc7ac422b071ac3f2cc315e681470e4cfd'
    colour_sha: str = '973f007056700688d4d4b59f89ec0b5e4bc090b598e85aa448a72266dc77f4bc'
    mask_sha: str = '8ea806fd5523487ef96383e148b82152e42861fadbf9e7539df95a0a110b97cf'


class BankCandidateProducer:
    def __init__(self, inputs: ProductionInputs, output: Path, repo: Path, binding: SourceCommitBinding, proof: dict):
        self.inputs, self.output, self.repo = inputs, output, repo
        self.binding, self.proof = binding, proof

    @staticmethod
    def write_new(path: Path, data: bytes) -> dict:
        with path.open('xb') as stream:
            require(stream.write(data) == len(data), 'complete new output write')
        require(path.read_bytes() == data, 'saved output byte readback')
        return dict(path=str(path), bytes=len(data), sha256=sha(data))

    def run(self) -> dict:
        require(self.output.parent.is_dir() and not self.output.exists() and
                self.output.resolve().is_relative_to((self.repo/'_work').resolve()), 'fresh output under owned repository _work only')
        require(not self.inputs.bank.resolve().is_relative_to(self.output.resolve()) and
                not self.output.resolve().is_relative_to(self.inputs.bank.resolve()), 'source/output separation')
        table_path, manifest_path = self.inputs.bank/'frames.tsv', self.inputs.bank/'manifest.json'
        table, manifest_bytes = table_path.read_bytes(), manifest_path.read_bytes()
        require(sha(table) == self.inputs.frames_sha and sha(manifest_bytes) == self.inputs.manifest_sha, 'exact metadata preimage')
        frames, manifest = admit_metadata(table, manifest_bytes)
        require(len(frames) == 1296 and manifest['normal'] == 1168 and manifest['alternate'] == 128, 'exact current bank cohort')
        originals = {}
        for role, name, digest in (('colour','page0.dds',self.inputs.colour_sha),('mask','page0_m.dds',self.inputs.mask_sha)):
            path = self.inputs.bank/name
            require(path.stat().st_size == 14680212, 'exact current source size before allocation')
            originals[role] = ValidatedDds.admit(path.read_bytes(), digest, role)
        require((originals['colour'].width, originals['colour'].height) == (4096,3584)
                == (originals['mask'].width, originals['mask'].height), 'paired original dimensions')
        require(manifest['pages'][0]['width'] == 4096 and manifest['pages'][0]['height'] == 3584
                and manifest['pages'][0]['sha256'].lower() == self.inputs.colour_sha
                and manifest['pages'][0]['maskSha256'].lower() == self.inputs.mask_sha, 'manifest source identity')
        plan = PackingPlan.create(frames,(4096,3584),2048)
        require(2*plan.pages*(148+2048**2) <= 64*1024**2+4096, 'bounded one-bank output')
        moved_table, moved = plan.moved_table(frames)
        checks.frames(frames,moved,plan)
        self.output.mkdir(exist_ok=False)
        files, pages, proofs = [], [], []
        for page in range(plan.pages):
            entry = dict(name=f'page{page}.dds',mask=f'page{page}_m.dds',width=2048,height=2048)
            for role in ('colour','mask'):
                original = originals[role]
                data = original.page(plan,page)
                name = entry['name' if role=='colour' else 'mask']
                files.append(self.write_new(self.output/name,data))
                readback = ValidatedDds.admit((self.output/name).read_bytes(),sha(data),role)
                copied, filled = checks.blocks(original,readback,plan,page)
                proofs.append(dict(page=page,role=role,copiedBlocks=copied,existingSourceFillBlocks=filled))
                entry['sha256' if role=='colour' else 'maskSha256'] = sha(data)
            pages.append(entry)
        files.append(self.write_new(self.output/'frames.tsv',moved_table))
        result_manifest = dict(manifest,pages=pages,framesSha256=sha(moved_table))
        files.append(self.write_new(self.output/'manifest.json',(json.dumps(result_manifest,indent=2)+'\n').encode()))
        reader = csv.reader(io.StringIO((self.output/'frames.tsv').read_text(encoding='utf-8')),delimiter='\t')
        require(tuple(next(reader)) == COLUMNS, 'saved frame header')
        readback_frames = tuple(Frame(tuple(r)) for r in reader)
        checks.frames(frames,readback_frames,plan)
        require({k:v for k,v in result_manifest.items() if k not in ('pages','framesSha256')}
                == {k:v for k,v in manifest.items() if k not in ('pages','framesSha256')}, 'manifest semantic identity')
        # The bytes actually used are immutable. Also prove disk sources stayed unchanged.
        source_pins=[]
        for name, expected in (('frames.tsv',self.inputs.frames_sha),('manifest.json',self.inputs.manifest_sha),
                               ('page0.dds',self.inputs.colour_sha),('page0_m.dds',self.inputs.mask_sha)):
            path=self.inputs.bank/name;data=path.read_bytes()
            require(sha(data)==expected,'original source changed during trial')
            source_pins.append(dict(path=str(path),bytes=len(data),sha256=expected))
        for item in files:
            data=Path(item['path']).read_bytes()
            require(len(data)==item['bytes'] and sha(data)==item['sha256'],'terminal output bookend')
        expected = {PureWindowsPath(p['path']).name: (p['bytes'], p['sha256']) for p in self.proof['files']}
        actual = {Path(p['path']).name: (p['bytes'], p['sha256']) for p in files}
        require(len(expected) == len(actual) == 10 and actual == expected, 'all ten new candidate assets must match frozen transport proof')
        self.binding.bookend(self.repo)
        chosen={str(slot):[dict(page=r.number('page'),x=r.number('x'),y=r.number('y'))
                          for r in moved if r.number('slot')==slot and r.number('alt')==0] for slot in range(1200,1208)}
        return dict(passed=True,state='SOURCE_BOUND_ASSET_CANDIDATE_PENDING_BUILD_AND_NATIVE',sourcePins=source_pins,
            sourceBinding=self.binding.report(), historicalPrivateTrialSHA256=TRIAL_SHA,
            freshProductionCandidate=True, frozenPrivateOutputsReused=False, allTenAssetHashesMatchFrozenProof=True,
            files=files,sourceDimensions=[4096,3584],destinationSide=2048,pagePairs=plan.pages,
            originalPairedDdsBytes=2*14680212,outputPairedDdsBytes=sum(x['bytes'] for x in files if x['path'].endswith('.dds')),
            frames=1296,normal=1168,alternate=128,unchangedLiteralFrameFields=['slot','alt','w','h','pivot_x','pivot_y','ppu'],
            firstIdleFacingMappings=chosen,transportProof=proofs,twoPixelClampCoordinateProof=True,
            completeSourceShaVerified=True,originalSourcesUnchanged=True,encodingOrDecoding=False,
            pointClampSingleMipRequired=True,linearFalseUnchanged=True,shaderUVOrGPUProof=False,
            installable=False,performanceMeasured=False,limitations=[
                'Complete paired compressed blocks and native texel phase are preserved; no encoder/decoder or source texture mutation.',
                'Boundary frames remain at corresponding texture edges. Two-pixel clamped coordinate neighborhoods are preserved analytically; synthetic exhaustive symbolic checks are separate.',
                'Changed texture dimensions and UV normalization still require reviewed shader assumptions/native qualification. No generic bilinear/GPU float-rounding or rendered-pixel claim.',
                'Fresh committed-source candidate only. Build/index/ABI/guarded install/native and author acceptance are separate gates; this action installs nothing.'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, required=True)
    parser.add_argument('--source-commit', required=True)
    parser.add_argument('--input-bank', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    repo, source_root = args.repo.resolve(), HERE.parents[2]
    output = args.out.resolve()
    overlay_path = output.parent/'layout.overlay.json'
    result_path = output.parent/'ASSET_RESULT.json'
    require(not overlay_path.exists() and not result_path.exists(), 'fresh candidate receipt/overlay only')
    binding = SourceCommitBinding.verify(repo, source_root, args.source_commit)
    proof_raw = (HERE/'evidence/TRIAL_RESULT.json').read_bytes()
    require(len(proof_raw) <= 128*1024 and digest(proof_raw) == TRIAL_SHA, 'exact historical private transport proof')
    proof = json.loads(proof_raw)
    try:
        result = BankCandidateProducer(ProductionInputs(args.input_bank.resolve()), output, repo, binding, proof).run()
        overlay = json.loads((HERE/'contracts/br-body-top-2048.overlay-template.json').read_bytes())
        def document(path):
            raw = path.read_bytes()
            return dict(path=path.relative_to(repo).as_posix(), bytes=len(raw), sha256=digest(raw))
        for field, name in [('transport','TRIAL_RESULT.json'),('sourceFreeze','SOURCE_FREEZE.json'),
                            ('closedQualification','CLOSED_QUALIFICATION.json'),('finalReadback','FINAL_READBACK.json')]:
            overlay['evidence'][field] = document(HERE/'evidence'/name)
        for field, path in [('sourceManifest',HERE/'contracts/source-manifest.json'),
                            ('sourceFrames',HERE/'contracts/source-frames.tsv'),
                            ('outputManifest',output/'manifest.json'),('outputFrames',output/'frames.tsv')]:
            overlay['metadataInputs'][field] = document(path)
        with overlay_path.open('x',encoding='utf8',newline='\n') as stream:
            json.dump(overlay,stream,indent=2);stream.write('\n')
        # Validate the materialized overlay with exactly the same bounded typed path as index generation.
        from generate_layout_index import legacy_module
        from layout_overlay import LoadedOverlay
        pin = PinnedDocument(overlay_path.relative_to(repo).as_posix(),overlay_path.stat().st_size,digest(overlay_path.read_bytes()))
        loaded = LoadedOverlay.read(repo,pin)
        admitted = loaded.admit(legacy_module(source_root).trusted_preview_registrations(loaded.base))
        result['layoutOverlay'] = document(overlay_path)
        result['successor'] = admitted.summary()
        binding.bookend(repo)
        with result_path.open('x',encoding='utf8',newline='\n') as stream:
            json.dump(result,stream,indent=2);stream.write('\n')
        print(json.dumps(dict(passed=True,assets=len(result['files']),sourceCommit=args.source_commit,
                             overlay=result['layoutOverlay'],receipt=str(result_path))))
    except BaseException as error:
        failure = output.parent/'PRODUCTION_FIRST_FAILURE.json'
        with failure.open('x',encoding='utf8',newline='\n') as stream:
            json.dump(dict(passed=False,error=repr(error),traceback=traceback.format_exc()),stream,indent=2);stream.write('\n')
        raise


if __name__=='__main__':
    main()
