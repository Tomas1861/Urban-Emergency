"""Decode the delivered films and verify narration, caption timing and public copies."""
import hashlib
import importlib.util
import json
import re
import subprocess
import wave
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
spec = importlib.util.spec_from_file_location('film_renderer', ROOT / '文档/工具/生成复兴小智视频-20261029.py')
film = importlib.util.module_from_spec(spec)
spec.loader.exec_module(film)
manifest = json.loads((OUT / '视频清单.json').read_text())
narration = json.loads((OUT / '素材/播报配音/配音清单.json').read_text())
assert manifest['introduction']['voice'] == 'zh-CN-YunyangNeural'
assert manifest['introduction']['voice_version'] == 'broadcast-v2'

decoded = []
for name in [manifest['clips'][0]['file'], manifest['introduction']['file'], manifest['clips'][1]['file']]:
    path = OUT / name
    result = subprocess.run([film.FFMPEG, '-hide_banner', '-i', str(path), '-f', 'null', '-'], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr[-1200:]
    assert '1920x1080' in result.stderr and 'h264' in result.stderr and 'yuv420p' in result.stderr
    decoded.append(dict(file=name, bytes=path.stat().st_size, decode_exit=result.returncode, duration=re.search(r'Duration: ([0-9:.]+)', result.stderr).group(1), h264=True, yuv420p=True, audio='Audio: aac' in result.stderr))
(OUT / '视频解码检查.json').write_text(json.dumps(decoded, ensure_ascii=False, indent=2))

with wave.open(str(OUT / '素材/系统介绍旁白与氛围音.wav'), 'rb') as wav:
    data = np.frombuffer(wav.readframes(wav.getnframes()), '<i2').astype(np.float64) / 32768
    audio = dict(sample_rate=wav.getframerate(), channels=wav.getnchannels(), duration_s=wav.getnframes() / wav.getframerate(), peak=float(np.max(np.abs(data))), rms=float(np.sqrt(np.mean(data ** 2))), silent=False)
assert abs(audio['duration_s'] - manifest['introduction']['duration_s']) < .01
assert .01 < audio['rms'] < .5 and audio['peak'] < .99
result = subprocess.run([film.FFMPEG, '-hide_banner', '-i', str(OUT / manifest['introduction']['file']), '-vn', '-af', 'loudnorm=I=-16:TP=-1.5:LRA=7:print_format=json', '-f', 'null', '-'], capture_output=True, text=True, check=True)
audio['encoded_audio_loudness'] = json.loads(re.search(r'\{\s*"input_i".*?\}', result.stderr, re.S).group())
assert -19 < float(audio['encoded_audio_loudness']['input_i']) < -14
assert float(audio['encoded_audio_loudness']['input_tp']) < -.5
(OUT / '音轨检查.json').write_text(json.dumps(audio, ensure_ascii=False, indent=2))

cues = manifest['captions']
for i, cue in enumerate(cues):
    assert 0 <= cue['start_s'] < cue['end_s'] <= audio['duration_s']
    if i:
        assert cues[i - 1]['end_s'] <= cue['start_s'] + .001
assert ''.join(narration['scenes'][i]['voice_text'] for i in range(9)) == ''.join(scene['voice'] for scene in manifest['scenes'])
assert len(cues) == sum(len(scene['captions']) for scene in narration['scenes'])
assert len(re.findall(r' --> ', (OUT / '系统介绍字幕.srt').read_text())) == len(cues)
assert len(re.findall(r' --> ', (OUT / '系统介绍字幕.vtt').read_text())) == len(cues)
assert (OUT / '系统介绍字幕.vtt').read_bytes() == (film.PUBLIC / 'fuxing-introduction.vtt').read_bytes()
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
assert sha(OUT / manifest['introduction']['file']) == sha(film.PUBLIC / 'fuxing-system-introduction.mp4')
for key, index in [('感知', 2), ('学生', 6)]:
    scene = narration['scenes'][index]
    position = scene['start_s'] + scene['captions'][1]['start_s'] + .15
    subprocess.run([film.FFMPEG, '-hide_banner', '-loglevel', 'error', '-y', '-ss', str(position), '-i', str(OUT / manifest['introduction']['file']), '-frames:v', '1', '-update', '1', str(OUT / f'成片抽帧-{key}.jpg')], check=True)
summary = dict(voice=manifest['introduction']['voice'], version='broadcast-v2', duration_s=audio['duration_s'], chapters=len(manifest['scenes']), word_boundaries=sum(len((OUT / f'素材/播报配音/{i:02}.jsonl').read_text().splitlines()) for i in range(1, 10)), subtitle_cues=len(cues), captions_within_audio=True, captions_monotonic=True, public_video_sha256=sha(film.PUBLIC / 'fuxing-system-introduction.mp4'), public_captions_match=True, audio=audio, decode=decoded)
(OUT / '播报版验证.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2))
print(json.dumps(summary, ensure_ascii=False, indent=2))
