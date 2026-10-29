"""Create Mandarin neural narration, word-aligned captions and a quiet final mix.

Install edge-tts separately. Only the public film script is sent to the speech
service; credentials, activity records and photographs are not accessed.
"""
import asyncio
import hashlib
import importlib.util
import json
import math
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

if Path('/private/tmp/fuxing-voice-deps').exists():
    sys.path.insert(0, '/private/tmp/fuxing-voice-deps')
import edge_tts

spec = importlib.util.spec_from_file_location('film_renderer', Path(__file__).with_name('生成复兴小智视频-20261029.py'))
film = importlib.util.module_from_spec(spec)
spec.loader.exec_module(film)
OUT = film.OUT
DEST = film.ASSETS / '播报配音'
DEST.mkdir(exist_ok=True)
VOICE, RATE, PITCH = 'zh-CN-YunyangNeural', '-8%', '-2Hz'
SR, LEAD = 44100, .65


def run(*args):
    return subprocess.run([film.FFMPEG, '-hide_banner', '-y', *map(str, args)], check=True, capture_output=True, text=True)


def read_wav(path):
    with wave.open(str(path), 'rb') as f:
        assert f.getframerate() == SR and f.getnchannels() == 1 and f.getsampwidth() == 2
        return np.frombuffer(f.readframes(f.getnframes()), '<i2').astype(np.float32) / 32768


def write_wav(path, samples):
    if np.max(np.abs(samples)) >= .99:
        raise RuntimeError('混音峰值过高，停止写入')
    with wave.open(str(path), 'wb') as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((samples * 32767).astype('<i2').tobytes())


def canon(value):
    return ''.join(c for c in value if c.isalnum())


def aligned_captions(text, events):
    # Match every spoken character before accepting the service's timing data.
    chars, spans = '', []
    for event in events:
        value = canon(event['text'])
        start, length = event['offset'] / 1e7, event['duration'] / 1e7
        for i, char in enumerate(value):
            chars += char
            spans.append((start + length * i / len(value), start + length * (i + 1) / len(value)))
    if chars != canon(text):
        raise RuntimeError('逐词边界与旁白原稿不一致，不能估算替代字幕时轴')
    cursor, cues = 0, []
    for part in re.split('[，。；]', text):
        part = part.strip()
        count = len(canon(part))
        if not count:
            continue
        start, end = spans[cursor][0], spans[cursor + count - 1][1]
        cues.append(dict(start_s=round(start + LEAD, 4), end_s=round(end + LEAD, 4), text=part))
        cursor += count
    return cues


async def make_voice(index, scene, semaphore):
    stem = DEST / f'{index + 1:02}'
    mp3, boundaries, config = stem.with_suffix('.mp3'), stem.with_suffix('.jsonl'), stem.with_suffix('.json')
    settings = dict(voice=VOICE, rate=RATE, pitch=PITCH, text=scene['voice'], boundary='WordBoundary')
    if not (mp3.exists() and boundaries.exists() and config.exists() and json.loads(config.read_text()) == settings):
        async with semaphore:
            # Write partial outputs separately, so an interrupted download is never reused.
            partial_audio, partial_meta = Path(str(mp3) + '.partial'), Path(str(boundaries) + '.partial')
            await edge_tts.Communicate(scene['voice'], VOICE, rate=RATE, pitch=PITCH, boundary='WordBoundary').save(str(partial_audio), str(partial_meta))
            partial_audio.replace(mp3)
            partial_meta.replace(boundaries)
            config.write_text(json.dumps(settings, ensure_ascii=False, indent=2))
    events = [json.loads(line) for line in boundaries.read_text().splitlines() if line.strip()]
    assert events and all(x['type'] == 'WordBoundary' for x in events)
    cues = aligned_captions(scene['voice'], events)
    wav = stem.with_suffix('.wav')
    run('-loglevel', 'error', '-i', mp3, '-af', 'highpass=f=75,equalizer=f=2800:t=q:w=0.7:g=1,loudnorm=I=-17:TP=-2:LRA=7', '-ar', SR, '-ac', 1, wav)
    data = read_wav(wav)
    tail = 1.4 if index == len(film.SCENES) - 1 else .9
    duration = math.ceil((len(data) / SR + LEAD + tail) * film.FPS) / film.FPS
    if cues[-1]['end_s'] > LEAD + len(data) / SR + .05:
        raise RuntimeError('字幕边界超出音轨')
    print(f'{index + 1:02} · {duration:.2f}s · {len(events)} 个逐词边界', flush=True)
    return dict(index=index + 1, file=str(wav.relative_to(film.ASSETS)), duration_s=duration, speech_duration_s=round(len(data) / SR, 4), captions=cues, voice_text=scene['voice'], mp3_sha256=hashlib.sha256(mp3.read_bytes()).hexdigest()), data


async def main():
    archive = OUT / '原版配音'
    if not archive.exists():
        archive.mkdir()
        for name in ['复兴小智-应急决策与教学仿真介绍.mp4', '视频清单.json', '系统介绍字幕.srt', '系统介绍字幕.vtt']:
            shutil.copy2(OUT / name, archive / name)
        shutil.copy2(film.ASSETS / '系统介绍旁白与氛围音.wav', archive / '系统介绍旁白与氛围音.wav')
    semaphore = asyncio.Semaphore(2)
    results = await asyncio.gather(*(make_voice(i, scene, semaphore) for i, scene in enumerate(film.SCENES)))
    total = round(sum(item['duration_s'] for item, _ in results), 4)
    dry = np.zeros(int(round(total * SR)), dtype=np.float32)
    offset, captions, scenes = 0., [], []
    for item, data in results:
        start = int(round((offset + LEAD) * SR))
        dry[start:start + len(data)] = data
        scenes.append({**item, 'start_s': round(offset, 4)})
        captions.extend(dict(start_s=round(offset + cue['start_s'], 4), end_s=round(offset + cue['end_s'], 4), text=cue['text']) for cue in item['captions'])
        offset += item['duration_s']
    # Quiet original pad, ducked under speech; the narrator stays in front.
    clock = np.arange(len(dry), dtype=np.float32) / SR
    pad = np.zeros_like(dry)
    for j, hz in enumerate([110, 164.8138, 220, 261.6256]):
        pad += np.sin(2 * np.pi * hz * clock + j * .5) * .0013
    envelope = np.minimum(1, clock / 2.5) * np.minimum(1, (total - clock) / 3)
    level = np.convolve(np.abs(dry)[::441], np.ones(30) / 30, mode='same')
    duck = np.interp(np.arange(len(dry)), np.arange(len(level)) * 441, 1 / (1 + level * 22))
    mix = dry + pad * envelope * duck
    write_wav(DEST / '纯播报旁白.wav', dry)
    unmastered = DEST / '混音工作稿.wav'
    write_wav(unmastered, mix)
    first = run('-i', unmastered, '-af', 'loudnorm=I=-16:TP=-1.5:LRA=7:print_format=json', '-f', 'null', '-')
    measurements = json.loads(re.search(r'\{\s*"input_i".*?\}', first.stderr, re.S).group())
    norm = f"loudnorm=I=-16:TP=-1.5:LRA=7:measured_I={measurements['input_i']}:measured_TP={measurements['input_tp']}:measured_LRA={measurements['input_lra']}:measured_thresh={measurements['input_thresh']}:offset={measurements['target_offset']}:linear=true:print_format=json"
    master = film.ASSETS / '系统介绍旁白与氛围音.wav'
    second = run('-loglevel', 'info', '-i', unmastered, '-af', norm, '-ar', SR, '-ac', 1, master)
    mastering = json.loads(re.search(r'\{\s*"input_i".*?\}', second.stderr, re.S).group())
    run('-loglevel', 'error', '-i', master, '-b:a', '192k', OUT / '专业播报版-旁白试听.mp3')
    run('-loglevel', 'error', '-i', master, '-t', scenes[0]['duration_s'], '-b:a', '192k', OUT / '专业播报版-开场试听.mp3')
    manifest = dict(version='broadcast-v2', provider='Microsoft Edge online neural speech via edge-tts', client_version=edge_tts.__version__, voice=VOICE, rate=RATE, pitch=PITCH, synthetic_voice=True, style='沉稳普通话男声；自然标点、放缓语速；未调用Azure专有播报风格参数', lead_s=LEAD, duration_s=total, scenes=scenes, captions=captions, mastering=mastering, audio_file=str(master.relative_to(film.ASSETS)), source_script='生成复兴小智视频-20261029.py 中的 SCENES；公开介绍稿', sources=['https://github.com/rany2/edge-tts', 'https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-support?tabs=tts'])
    (DEST / '配音清单.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    print(json.dumps(dict(duration_s=total, voice=VOICE, captions=len(captions), mastering=mastering), ensure_ascii=False, indent=2), flush=True)


if __name__ == '__main__':
    asyncio.run(main())
