"""Exact native Shadow.packet interface with shared binary silhouette unions.

No source pose, topology, projection, quantization or filtering changes. One
new worker request produces the same six native case packets for a face.
"""
import os
from pathlib import Path
import struct
import subprocess

import numpy as np

HERE = Path(__file__).resolve().parent
PYTHON = 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
NATIVE_CASES = tuple(key for style in ('lamellar', 'scale') for key in (
    'shadow_'+style+'_almond_kite', 'core_'+style+'_steel', 'shadow_'+style+'_long_kite'))


def project_groups(capture, face, *, rotation=None):
    """Project each original object once; only triangle index offsets differ."""
    if type(face) is not int or not 0 <= face < 8:
        raise ValueError('Invalid native shadow facing')
    if rotation is None:
        from mathutils import Matrix
        rotation = np.array(Matrix.Rotation(np.deg2rad((3-face)*45), 4, 'Z'))[:3, :3]
    cfg = capture.native_cfg
    width, height = cfg['canvas']['width'], cfg['canvas']['height']
    memberships = {}
    for index, key in enumerate(NATIVE_CASES):
        for name in capture.cases[key]['objects']:
            if 'Cataphract_Lance' not in name and 'Blood' not in name:
                memberships[name] = memberships.get(name, 0) | (1 << index)
    grouped = {}
    repeated_vertices = repeated_triangles = 0
    for name in sorted(memberships):
        membership = memberships[name]
        q = capture.points[name] @ rotation.T
        z = np.maximum(q[:, 2]-cfg['ground_z'], 0)
        shear = cfg['shadow']['shear']
        projected = np.column_stack([q[:, 0]+shear[0]*z, q[:, 1]+shear[1]*z, np.full(len(q), cfg['ground_z'])])
        points = capture.cam.to_px(projected)/2
        if len(points) and not (points[:, 0].min() > 1 and points[:, 1].min() > 1 and points[:, 0].max() < width-1 and points[:, 1].max() < height-1):
            raise ValueError(('Shadow canvas', name, capture.phase, face))
        repeated_vertices += len(q)*membership.bit_count()
        repeated_triangles += len(capture.triangles[name])*membership.bit_count()
        if not len(capture.triangles[name]):
            # Original case concatenation permits empty and wire-only meshes.
            # Their bounds still count above; they supply no raster polygons.
            continue
        group = grouped.setdefault(membership, dict(points=[], triangles=[], offset=0))
        group['points'].append(np.rint(points*32).astype('<i4'))
        group['triangles'].append(capture.triangles[name]+group['offset'])
        group['offset'] += len(q)
    groups = [(mask, np.vstack(value['points']), np.vstack(value['triangles']).astype('<i4')) for mask, value in sorted(grouped.items())]
    stats = dict(objects=len(memberships), groups=len(groups), vertices=sum(len(points) for _, points, _ in groups),
                 triangles=sum(len(triangles) for _, _, triangles in groups),
                 originalRepeatedVertices=repeated_vertices, originalRepeatedTriangles=repeated_triangles)
    return width, height, groups, stats


class Shadow:
    def __init__(self, directory):
        self.error = (Path(directory)/'shadow_union_worker.err').open('ab')
        self._capture = self._points = None
        self._token = None
        self._packets = {}
        self._closed = False
        self.requests = 0
        self.last_geometry_stats = None
        environment = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1',
                           DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false', DOTNET_GENERATE_ASPNET_CERTIFICATE='false')
        try:
            self.child = subprocess.Popen([PYTHON, '-X', 'utf8', str(HERE/'shadow_union_worker.py')],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.error, env=environment,
                creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        except BaseException:
            self.error.close()
            raise

    def read(self, count):
        result = bytearray()
        while len(result) < count:
            value = self.child.stdout.read(count-len(result))
            if not value:
                raise RuntimeError('Owned shadow union child ended unexpectedly; log preserved')
            result.extend(value)
        return result

    def packet(self, capture, key, face):
        if self._closed:
            raise RuntimeError('Owned shadow union worker is closed')
        if key not in NATIVE_CASES or type(face) is not int or not 0 <= face < 8:
            raise ValueError('Unknown native shadow case/facing')
        token = (capture.phase, face)
        if self._capture is not capture or self._points is not capture.points or self._token != token:
            self._packets = {}
            width, height, groups, stats = project_groups(capture, face)
            pipe = self.child.stdin
            pipe.write(struct.pack('<4s3I', b'SHU1', width, height, len(groups)))
            for membership, points, triangles in groups:
                pipe.write(struct.pack('<3I', membership, len(points), len(triangles)))
                pipe.write(points.tobytes()); pipe.write(triangles.tobytes())
            pipe.flush()
            if self.read(4) != b'SHU1':
                raise RuntimeError('Shadow union response mismatch')
            packets = {}
            for native in NATIVE_CASES:
                length = struct.unpack('<I', self.read(4))[0]
                if not 8 <= length <= 8*1024*1024:
                    raise RuntimeError('Unbounded shadow union response')
                value = bytes(self.read(length))
                if value[:8] != struct.pack('<4s2H', b'CSH1', width, height):
                    raise RuntimeError('Native shadow packet dimensions changed')
                packets[native] = value
            self._capture, self._points, self._token, self._packets = capture, capture.points, token, packets
            self.requests += 1
            self.last_geometry_stats = stats
        return self._packets[key]

    def close(self):
        if self._closed:
            return
        self._closed = True
        self._capture = self._points = None
        self._packets = {}
        close_error = None
        try:
            try:
                self.child.stdin.close()
            except OSError as error:
                close_error = error
            try:
                code = self.child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.child.terminate(); code = self.child.wait(timeout=10)
        finally:
            self.child.stdout.close()
            self.error.close()
        if code != 0 or close_error:
            raise RuntimeError(('Owned shadow union worker failed', code, repr(close_error)))
