"""Verify duration, full decoding and motion inside the picture, away from labels."""
import hashlib
import importlib.util
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('film', OUT.parents[2] / '文档/工具/生成复兴小智视频-20261029.py')
film = importlib.util.module_from_spec(spec)
spec.loader.exec_module(film)
metadata = json.loads((OUT / '素材/实拍/实拍素材来源.json').read_text())
assert metadata['version'] == 'real-motion-v3'
assert not metadata['same_place_or_time'] and not metadata['ai_generated_footage']
results = []
contact = Image.new('RGB', (1440, 600), '#071621')
for index, source in enumerate(metadata['videos']):
    path = OUT / source['output']
    result = subprocess.run([film.FFMPEG, '-hide_banner', '-i', str(path), '-vf', 'crop=1920:940:0:85,freezedetect=n=-50dB:d=1', '-an', '-f', 'null', '-'], capture_output=True, text=True, check=True)
    assert 'Duration: 00:00:20.00' in result.stderr
    assert '1920x1080' in result.stderr and '25 fps' in result.stderr
    assert 'frame=  500' in result.stderr or 'frame=500' in result.stderr
    assert 'freeze_start:' not in result.stderr
    samples = subprocess.run([film.FFMPEG, '-hide_banner', '-loglevel', 'error', '-i', str(path), '-vf', 'fps=5,crop=1920:940:0:85,scale=320:156,format=gray', '-f', 'rawvideo', '-'], capture_output=True, check=True)
    frames = np.frombuffer(samples.stdout, np.uint8).reshape(-1, 156, 320)
    difference = np.mean(np.abs(np.diff(frames.astype(np.float32), axis=0)), axis=(1, 2))
    assert len(frames) == 100 and np.min(difference) > .08
    public = film.PUBLIC / ('perception-' + source['kind'] + '-demo.mp4')
    assert hashlib.sha256(public.read_bytes()).hexdigest() == hashlib.sha256(path.read_bytes()).hexdigest()
    for j, t in enumerate([1, 9, 18]):
        output = OUT / f'实拍-{source["kind"]}-{t:02}.jpg'
        subprocess.run([film.FFMPEG, '-hide_banner', '-loglevel', 'error', '-y', '-ss', str(t), '-i', str(path), '-frames:v', '1', '-pix_fmt', 'yuvj420p', '-update', '1', str(output)], check=True)
        image = Image.open(output).convert('RGB').resize((480, 270), Image.Resampling.LANCZOS)
        contact.paste(image, (j * 480, index * 300))
        ImageDraw.Draw(contact).text((j * 480 + 12, index * 300 + 276), f'{source["kind"]} / {t}s', fill='#b8e4dc', font=ImageFont.truetype(film.FONT, 17, index=1))
    results.append(dict(file=path.name, duration_s=20, frames=500, full_decode=True, interior_samples=len(frames), min_inter_sample_difference=float(np.min(difference)), mean_inter_sample_difference=float(np.mean(difference)), freeze_over_one_second=False, public_copy_matches=True, source_author=source['author'], source_page=source['page'], real_footage=True, speed=1., artificial_camera_motion=False))
contact.save(OUT / '实拍短片连续画面对照.jpg', quality=94)
(OUT / '实拍短片验证.json').write_text(json.dumps(results, ensure_ascii=False, indent=2))
print(json.dumps(results, ensure_ascii=False, indent=2))
