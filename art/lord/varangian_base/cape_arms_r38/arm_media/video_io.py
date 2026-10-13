"""Bounded MP4 transport helpers; frame decoding is streamed, not bank-sized."""
import json
import subprocess
import threading
from pathlib import Path
import numpy as np
from media_common import FF, PROBE, FRAME_COUNT, FPS, SECONDS, MAX_BYTES, require


def run(command, timeout=120):
    return subprocess.run(command, check=True, capture_output=True, timeout=timeout)


def encode_options():
    return ['-frames:v', str(FRAME_COUNT), '-an', '-c:v', 'libx264', '-threads', '2',
            '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-color_range', 'tv',
            '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart']


def probe(path, dimensions):
    require(Path(path).stat().st_size < MAX_BYTES, 'Video exceeds 5 MB review limit')
    record = json.loads(run([str(PROBE), '-v', 'error', '-select_streams', 'v:0', '-count_frames',
                            '-show_streams', '-show_format', '-of', 'json', str(path)], 60).stdout)
    require(len(record['streams']) == 1, 'Unexpected video streams')
    stream = record['streams'][0]
    require(stream['codec_name'] == 'h264' and stream['pix_fmt'] == 'yuv420p', 'Wrong video codec/pixel format')
    require((stream['width'], stream['height']) == dimensions, 'Wrong video dimensions')
    require(stream['r_frame_rate'] == stream['avg_frame_rate'] == f'{FPS}/1', 'Wrong video FPS')
    require(int(stream['nb_read_frames']) == FRAME_COUNT, 'Incomplete video frame count')
    require(abs(float(record['format']['duration']) - SECONDS) < .001, 'Wrong video duration')
    require(stream['color_range'] == 'tv' and stream['color_space'] == 'bt709', 'Wrong video color transport')
    return record


def decode(path, dimensions):
    command = [str(FF), '-hide_banner', '-loglevel', 'error', '-nostdin', '-threads', '2',
               '-i', str(path), '-filter_threads', '1',
               '-vf', 'scale=in_color_matrix=bt709:in_range=tv:out_range=full',
               '-f', 'rawvideo', '-pix_fmt', 'rgb24', 'pipe:1']
    width, height = dimensions
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    # Bound blocked pipe reads too; kill only this decoder process after60 seconds.
    watchdog = threading.Timer(60, process.kill)
    watchdog.daemon = True
    watchdog.start()
    try:
        for index in range(FRAME_COUNT):
            raw = process.stdout.read(width * height * 3)
            require(len(raw) == width * height * 3, 'Incomplete decoded frame ' + str(index))
            yield np.frombuffer(raw, np.uint8).reshape(height, width, 3)
        require(not process.stdout.read(1), 'Unexpected extra decoded frame')
        require(process.wait(timeout=60) == 0, 'FFmpeg decode failed: ' + process.stderr.read().decode(errors='replace'))
    finally:
        watchdog.cancel()
        if process.poll() is None:
            process.kill()
            process.wait(timeout=30)
        process.stdout.close()
        process.stderr.close()


def frame_error(decoded, reference):
    return float(np.abs(decoded.astype(np.int16) - reference.astype(np.int16)).mean())


def validate_errors(errors, view):
    require(len(errors) == FRAME_COUNT and max(errors) < 5 and float(np.mean(errors)) < 3,
            'Video transport deviation: ' + view)
    return {'mean_abs_rgb_error': float(np.mean(errors)), 'max_frame_mean_abs_rgb_error': max(errors),
            'frame_mean_abs_rgb_errors': errors, 'all_frames_decoded': True, 'decoded_frames': FRAME_COUNT}
