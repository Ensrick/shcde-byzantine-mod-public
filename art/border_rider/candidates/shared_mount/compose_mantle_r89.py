"""Native cloth review: actual rendered frames, without synthesized motion."""
import hashlib, json, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compose_shoot_shield_close_r61 as media
OUT = HERE.parents[1] / 'review/mantle_motion_r89'
sys.path.insert(0, str(OUT.parent / 'rear_smooth_r78/_tools'))
import imageio_ffmpeg

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    mode = sys.argv[1]
    source = OUT / (mode + '_receipt.json')
    receipt = json.loads(source.read_text(encoding='utf-8'))
    assert receipt['native_cache_baked']
    assert receipt['exact_native_samples'] or (receipt['loop_fitted_in_3d'] and receipt['native_physics_source_preserved'])
    assert receipt['fps'] == 30 and not receipt['installed']
    assert all(not x['failures'] for x in receipt['checks'])
    # N frames per view: 120 for the 4 s actions; longer cycles (R111 idle) carry cycle_samples.
    N = receipt.get('cycle_samples', 120)
    assert len(receipt['frames']) == 2*N
    for path, digest in receipt['frames'].items():
        assert sha(OUT / path) == digest, path
    def grid(i):
        im = Image.new('RGB', (1024, 568), media.BG)
        draw = ImageDraw.Draw(im)
        draw.text((12, 5), f'{mode.replace("_", " ")} / native gravity cloth / no wind or noise',
                  font=media.FONT, fill=(238, 233, 221))
        for col, view in enumerate(('back', 'quarter')):
            path = Path(receipt['render_root']) / view / f'{i+1:03d}.png'
            im.paste(media.panel(path, f'{view} / {i/30:.2f}s', 512), (col*512, 20))
        return im
    exe = Path(imageio_ffmpeg.get_ffmpeg_exe())
    video = OUT / (mode + '_cloth.mp4')
    command = [str(exe), '-hide_banner', '-loglevel', 'error', '-y', '-f', 'rawvideo',
        '-pixel_format', 'rgb24', '-video_size', '1024x568', '-framerate', '30', '-i', 'pipe:0',
        '-an', '-c:v', 'libx264', '-preset', 'fast', '-crf', '19', '-threads', '2',
        '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(video)]
    proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                            stderr=subprocess.PIPE, creationflags=0x08000000)
    for repeat in range(3):
        for i in range(N):
            proc.stdin.write(grid(i).tobytes())
    proc.stdin.close(); proc.stdin = None
    _, err = proc.communicate()
    assert proc.returncode == 0, err.decode(errors='replace')
    decode = subprocess.run([str(exe), '-hide_banner', '-i', str(video), '-f', 'null', '-'],
                            capture_output=True, text=True, creationflags=0x08000000)
    assert decode.returncode == 0 and '30 fps' in decode.stderr and '1024x568' in decode.stderr
    assert f'frame={3*N}' in decode.stderr.replace(' ', '')
    gif_path = OUT / (mode + '_cloth.gif')
    outputs = [video]
    if N == 120:
      previews = [grid(i).resize((768, 426), Image.Resampling.LANCZOS) for i in range(120)]
      swatches = Image.new('RGB', (512, 960), media.BG)
      for i, image in enumerate(previews):
          swatches.paste(image.resize((64, 64)), ((i%8)*64, (i//8)*64))
      palette = swatches.quantize(colors=128, method=Image.Quantize.MEDIANCUT)
      gifs = [image.quantize(palette=palette, dither=Image.Dither.NONE) for image in previews]
      durations = [round((i+1)*100/30)*10-round(i*100/30)*10 for i in range(120)]
      gifs[0].save(gif_path, save_all=True, append_images=gifs[1:], duration=durations,
                   loop=0, optimize=True, disposal=2)
      with Image.open(gif_path) as gif:
          total = 0
          for i in range(gif.n_frames):
              gif.seek(i); total += gif.info['duration']
          assert total == 4000
      outputs.append(gif_path)
    sheet = Image.new('RGB', (1024, 1704), media.BG)
    for row, i in enumerate((0, round(N*55/120), round(N*90/120))):
        sheet.paste(grid(i), (0, row*568))
    still = OUT / (mode + '_cloth_phases.jpg'); sheet.save(still, quality=95)
    (OUT / (mode + '_media_receipt.json')).write_text(json.dumps(dict(
        source_receipt_sha256=sha(source), composer_sha256=sha(Path(__file__)),
        media_sha256={p.name: sha(p) for p in (*outputs, still)}, native_fps=30,
        native_frames=N, repeat_count=3, decoded_frames=3*N, bitmap_interpolation=False,
        gif_duration_ms=4000 if N == 120 else None, decode_verified=True, author_review='pending', installed=False), indent=2), encoding='utf-8')
    print('Composed and decoded complete 4-second native cloth action:', mode)

if __name__ == '__main__':
    main()
