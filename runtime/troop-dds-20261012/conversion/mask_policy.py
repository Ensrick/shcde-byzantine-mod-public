"""Explicit direct-conversion contract for the current Unlit/TeamColour program."""
import hashlib
import json
from pathlib import Path

SHADER_PROOF_SHA256 = '96034e2b1995ef3e6e30e38db428faadf4750014c5513168b3eafa9d71fd9df9'
PROGRAM_SHA256 = '0f57fdd37ba17c4f729fc3342ba8719e625e544a3728cf487b33b20c1994e78a'
MASK_POLICY = {
    'schema': 'troop_dds_native_team_mask_rg/1',
    'shader': 'Unlit/TeamColour',
    'programSHA256': '0f57fdd37ba17c4f729fc3342ba8719e625e544a3728cf487b33b20c1994e78a',
    'shaderComparisonSHA256': '96034e2b1995ef3e6e30e38db428faadf4750014c5513168b3eafa9d71fd9df9',
    'requiredChannels': ['redTeamTint', 'greenChop'],
    'unreadChannels': ['blue', 'alpha'],
    'encoderRepresentation': {'blue': 0, 'alpha': 255, 'redGreenUnchanged': True},
    'acceptance': 'Original-colour-alpha-weighted R/G MAE<=3,p99<=24; colour alpha/matte unchanged',
    'cutaway': 'All seven cutoffs measured by CPU shader equation; no new numerical acceptance limit',
    'nativeRenderingAccepted': False,
}
CUTOFFS = (0., .25, .30, .35, .40, .45, .50)


def pixel_sha(pixels):
    import numpy as np
    return hashlib.sha256(np.ascontiguousarray(pixels).tobytes()).hexdigest()


def canonical_mask(pixels):
    import numpy as np
    if pixels.dtype != np.uint8 or pixels.ndim != 3 or pixels.shape[2] != 4:
        raise ValueError('Mask must be an original uint8 RGBA image')
    result = pixels.copy()
    result[:, :, 2] = 0
    result[:, :, 3] = 255
    if not np.array_equal(result[:, :, :2], pixels[:, :, :2]):
        raise ValueError('Canonical mask changed shader R/G')
    return result


def policy_source():
    raw = Path(__file__).read_bytes()
    return {'source': 'runtime/troop-dds-20261012/conversion/mask_policy.py',
            'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}


def shader_policy(proof_path):
    path = Path(proof_path)
    raw = path.read_bytes()
    if len(raw) != 4047 or hashlib.sha256(raw).hexdigest() != SHADER_PROOF_SHA256:
        raise ValueError('Exact current installed shader comparison is required')
    proof = json.loads(raw)
    if (proof.get('schema') != 'current_installed_teamcolour_preserved_program_comparison/1'
            or proof.get('passed') is not True or proof.get('selectedShaderName') != MASK_POLICY['shader']
            or proof.get('matchingShaderCount') != 1 or proof.get('shaderPathID') != 58
            or proof.get('completeTypetreeEqualsPreserved') is not True
            or proof.get('decompressedProgramEqualsPreserved') is not True
            or proof.get('decompressedProgramSHA256') != PROGRAM_SHA256
            or proof.get('assetBefore') != proof.get('assetEnd')):
        raise ValueError('Current shader/program identity is not proven')
    return {'policy': MASK_POLICY, 'policySource': policy_source(), 'shaderProof': {'path': str(path.resolve()),
            'sha256': SHADER_PROOF_SHA256, 'bytes': len(raw)}}


def require_policy(binding):
    proof = binding.get('shaderProof') if isinstance(binding, dict) else None
    if (not isinstance(binding, dict) or binding.get('policy') != MASK_POLICY
            or binding.get('policySource') != policy_source()
            or not isinstance(proof, dict) or proof.get('sha256') != SHADER_PROOF_SHA256
            or type(proof.get('bytes')) is not int or proof['bytes'] != 4047):
        raise ValueError('Explicit reviewed R/G mask policy is required')


def require_encoding(row, binding):
    require_policy(binding)
    proof = row.get('maskEncoding')
    if (row.get('role') != 'mask' or row.get('format') != 'BC7_UNORM' or not isinstance(proof, dict)
            or proof.get('schema') != 'troop_dds_canonical_mask_encoding/1'
            or proof.get('policy') != MASK_POLICY or proof.get('shaderProof') != binding['shaderProof']
            or proof.get('policySource') != binding['policySource']
            or proof.get('originalSourceSHA256') != row.get('oldSHA256')
            or proof.get('originalLogicalRGBA_SHA256') != row.get('logicalPixelSHA256')
            or proof.get('originalLogicalRG_SHA256') != proof.get('derivedLogicalRG_SHA256')
            or proof.get('originalPaddingPreservesLogicalRGBA') is not True
            or type(proof.get('derivedBlue')) is not int or proof['derivedBlue'] != 0
            or type(proof.get('derivedAlpha')) is not int or proof['derivedAlpha'] != 255
            or proof.get('encoderInputPreservesAllLogicalRGBA') is not False
            or proof.get('sourceArtChanged') is not False
            or proof.get('ddsHeaderPayloadUnmodified') is not True
            or row.get('paddingPreservesAllLogicalPixels') is not False):
        raise ValueError('Mask lost original-RGBA/derived-RG provenance')
    for name in ('originalLogicalRGBA_SHA256', 'originalPaddedRGBA_SHA256', 'originalLogicalRG_SHA256',
                 'derivedLogicalRGBA_SHA256', 'derivedLogicalRG_SHA256', 'derivedPhysicalRGBA_SHA256',
                 'derivedInputPNG_SHA256'):
        value = proof.get(name)
        if not isinstance(value, str) or len(value) != 64 or any(c not in '0123456789abcdef' for c in value):
            raise ValueError('Missing exact mask pixel/input identity: ' + name)
    return proof
