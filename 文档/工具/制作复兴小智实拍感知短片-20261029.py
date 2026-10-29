"""Prepare continuous licensed footage; never synthesize rain or camera movement.

Pass the two original source files explicitly. Downloads and license selection
are separate from this offline edit. Synthetic originals are archived locally.
"""
import argparse
import hashlib
import importlib.util
import json
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

spec = importlib.util.spec_from_file_location('film', Path(__file__).with_name('生成复兴小智视频-20261029.py'))
film = importlib.util.module_from_spec(spec)
spec.loader.exec_module(film)
OUT, PUBLIC = film.OUT, film.PUBLIC
ASSETS = OUT / '素材/实拍'
ASSETS.mkdir(exist_ok=True)
REVISION = 'real-motion-v3'
SOURCES = [
    dict(kind='camera', title='固定视角 · 真实降雨', output='固定摄像头-实拍降雨演示.mp4', author='MYKHAILO MYHOVYCH', page='https://www.pexels.com/video/heavy-rain-in-town-13302732/', download='https://videos.pexels.com/video-files/13302732/13302732-hd_1920_1080_30fps.mp4', start_s=4., duration_s=20., description='固定视角；真实雨幕、树叶随风摆动、湿润道路与车辆通行。不是安防设备采集。'),
    dict(kind='drone', title='无人机 · 连续飞行', output='无人机巡查-实拍飞行演示.mp4', author='Boyan Minchev', page='https://www.pexels.com/video/drone-aerial-view-of-riverside-park-and-cityscape-28916542/', download='https://videos.pexels.com/video-files/28916542/12515589_3840_2160_60fps.mp4', start_s=5., duration_s=20., description='无人机从近景连续拉远、上升，呈现滨水公园、岸线与城镇；保留真实视差。'),
]


def ffmpeg(*args):
    result = subprocess.run([film.FFMPEG, '-hide_banner', '-y', *map(str, args)], capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr[-3000:])
    return result


def sha(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def banner(source):
    # Interface text only. All rain, water, wind and flight remain the source video.
    im = Image.new('RGBA', (1920, 1080), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)
    font = lambda n: ImageFont.truetype(film.FONT, n, index=1)
    draw.rectangle((0, 0, 1920, 82), fill=(5, 17, 25, 165))
    draw.rectangle((0, 1035, 1920, 1080), fill=(5, 17, 25, 165))
    draw.text((36, 22), source['title'], font=font(32), fill='#f5f8f8')
    draw.text((1884, 27), '外部实拍素材 · 非实时', font=font(26), fill='#f3ddaa', anchor='ra')
    draw.text((36, 1044), source['author'] + ' / Pexels', font=font(22), fill='#d6e4e6')
    draw.text((1884, 1044), '独立示例 · 非复兴岛实拍', font=font(22), fill='#d6e4e6', anchor='ra')
    target = ASSETS / (source['kind'] + '-说明层.png')
    im.save(target)
    return target


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--camera-source', type=Path, required=True)
    parser.add_argument('--drone-source', type=Path, required=True)
    args = parser.parse_args()
    archive=OUT/'原版感知'
    legacy=['固定摄像头-仿真演示.mp4','无人机巡查-仿真演示.mp4']
    if not archive.exists():
        archive.mkdir()
        for name in legacy:
            shutil.copy2(OUT/name,archive/name)
    entries = []
    for source, original in zip(SOURCES, [args.camera_source, args.drone_source]):
        clean = ASSETS / (source['kind'] + '-连续20秒.mp4')
        ffmpeg('-loglevel', 'error', '-ss', source['start_s'], '-i', original, '-t', 20, '-map', '0:v:0', '-an', '-vf', 'scale=1920:1080:flags=lanczos,fps=25,setsar=1', '-c:v', 'libx264', '-preset', 'fast', '-crf', 20, '-maxrate', '10M', '-bufsize', '20M', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', clean)
        target = OUT / source['output']
        ffmpeg('-loglevel', 'error', '-i', clean, '-loop', 1, '-framerate', 25, '-i', banner(source), '-filter_complex', '[0:v][1:v]overlay=0:0:format=auto,format=yuv420p[v]', '-map', '[v]', '-an', '-t', 20, '-c:v', 'libx264', '-preset', 'fast', '-crf', 22, '-maxrate', '6M', '-bufsize', '12M', '-r', 25, '-movflags', '+faststart', target)
        poster = OUT / (source['kind'] + '-poster.jpg')
        ffmpeg('-loglevel', 'error', '-ss', 8, '-i', target, '-frames:v', 1, '-pix_fmt', 'yuvj420p', '-update', 1, poster)
        shutil.copy2(target, PUBLIC / ('perception-' + source['kind'] + '-demo.mp4'))
        shutil.copy2(target, OUT/legacy[len(entries)])
        shutil.copy2(poster, PUBLIC / ('perception-' + source['kind'] + '-poster.jpg'))
        entry = dict(**source, source_sha256=sha(original), source_bytes=original.stat().st_size, clean_file=str(clean.relative_to(OUT)), output_sha256=sha(target), bytes=target.stat().st_size, frames=500, resolution=[1920, 1080], fps=25, playback_speed=1., artificial_motion=False, repeated_frames_to_extend_duration=False, license='Pexels License', license_url='https://www.pexels.com/license/', inspected_on='2026-10-29')
        entries.append(entry)
        print(f"完成 {target.name} · {target.stat().st_size} bytes", flush=True)
    metadata = dict(version=REVISION, videos=entries, same_place_or_time=False, local_live_camera_connection=False, ai_generated_footage=False)
    (ASSETS / '实拍素材来源.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2))
    manifest = json.loads((OUT / '视频清单.json').read_text())
    manifest['clips'] = [dict(file=s['output'], duration_s=20, frames=500, bytes=s['bytes'], source_page=s['page'], author=s['author'], footage='externally sourced live-action footage', artificial_motion=False) for s in entries]
    manifest['perception_version'] = REVISION
    manifest['perception_ai_generated'] = False
    manifest['perception_same_place_or_time'] = False
    manifest['media_type'] = 'Narrated animated introduction uses AI scene plates; standalone perception clips use licensed real footage. Neither is a local live device stream.'
    (OUT / '视频清单.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    film.package_outputs()


if __name__ == '__main__':
    main()
