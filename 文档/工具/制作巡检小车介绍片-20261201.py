"""巡检小车介绍片：用复兴岛 2026-11-22 实地照片、小车实测场馆地图和姿态识别录屏，讲清小车在
应急管理、多元感知、智能巡航中的作用。

用法：python 制作巡检小车介绍片-20261201.py
依赖：edge-tts、numpy、pillow、imageio-ffmpeg（或 PATH 中的 ffmpeg，或环境变量 FUXING_FFMPEG）。
旁白为 edge-tts 合成（zh-CN-YunxiNeural，压低音高，接近“温和男生”），只发送下方旁白文字。
素材全部取自 `Fuxin-小车视频/11.22无人车实地/` 的原始照片、map.pgm 与远程桌面录屏，不使用合成或生成图。
"""
import asyncio
import json
import math
import os
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
import edge_tts

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / 'Fuxin-小车视频' / '11.22无人车实地'
ROUTE = ROOT / 'Fuxin-小车视频' / 'Performance' / 'data' / 'route.json'
OUT = ROOT / '文档' / '展示材料' / '巡检小车介绍片-20261201'
WEB = ROOT / '代码' / 'frontend' / 'public' / 'videos' / 'fuxing-car' / 'car-explainer.mp4'
WEB_POSTER = ROOT / '代码' / 'frontend' / 'public' / 'images' / 'fuxing-car' / 'car-explainer.jpg'
try:
    import imageio_ffmpeg
    _ff = imageio_ffmpeg.get_ffmpeg_exe()
except ImportError:
    _ff = None
FF = os.environ.get('FUXING_FFMPEG') or shutil.which('ffmpeg') or _ff
W, H, FPS, SR = 1920, 1080, 25, 44100
VOICE, RATE, PITCH = 'zh-CN-YunxiNeural', '-8%', '-12Hz'
LEAD, TAIL, XF = .45, .55, .5
TEAL, INK = (87, 224, 200), (8, 23, 32)

# 每一节：画面上方标签、旁白、镜头（照片编号与地点，或特殊镜头）
SCENES = [
    dict(chip='巡检小车', text='这是复兴小智的巡检小车。2026年11月，我们带着它在复兴岛实地走了一圈。',
         shots=[('photo', 'p32', '园区入口道路'), ('photo', 'p31', '园区入口 · 门架前')]),
    dict(chip='应急管理', text='复兴岛场地大、活动多，人流一来，就集中在入口和主路。固定摄像头有死角，岗位人员也不可能时时守在每个点位。小车，就是一双能移动的眼睛。',
         shots=[('photo', 'p41', '园区门架下 · 人流'), ('photo', 'p36', '园区路口 · 人流'), ('photo', 'p23', '船坞吊车'), ('photo', 'p42', '入口道路 · 小车待命')]),
    dict(chip='智能巡航', text='它先在场馆里扫描建图，墙、柱子和能走的区域都清清楚楚；再按设定的巡检点自主巡航，绕开障碍，一个点一个点地走到。',
         shots=[('map',), ('photo', 'p15', '场馆内部 · 舞台前')], weights=[2.2, 1]),
    dict(chip='智能巡航 · 到点查看', text='到了巡检点，它停下来近距离看：路面有没有碎片，护栏有没有倒，通道是不是被堆占。',
         shots=[('photo', 'p05', '滨江平台 · 应急巡检点'), ('photo', 'p07', '红砖平台 · 巡检点'), ('photo', 'p08', '砾石路 · 巡检点')]),
    dict(chip='多元感知', text='它的相机还能识别人体姿态，有人摔倒，就及时提示。小车的画面，和无人机、固定摄像头、岗位拍照汇在一起，成为多元感知的一路。',
         shots=[('fall',), ('photo', 'p46', '入口道路 · 小车视角')], weights=[1.5, 1]),
    dict(chip='人车协同', text='人多的时候，它靠边、降速，让人先走，不和游客抢路。',
         shots=[('photo', 'p47', '入口道路 · 穿过人群'), ('photo', 'p52', '入口道路 · 靠边让行')]),
    dict(chip='应急闭环', text='发现异常，小车把画面、点位和时间一起回传小智。小智给出建议，现场岗位核实、处置；处理完，小车回到同一个点位复拍，确认恢复。',
         shots=[('photo', 'p16', '场馆内部 · 舞台前'), ('photo', 'p57', '场馆内部 · 白墙内侧通道'), ('photo', 'p14', '场馆内部 · 回到点位')]),
    dict(chip='复兴小智', text='小车不替人做决定，它让人看得更早、更近、更全。复兴小智，和现场岗位一起，守护复兴岛。',
         shots=[('photo', 'p53', '园区道路'), ('end',)], weights=[1, 1.35]),
]


def font(size, bold=True):
    for path, idx in (('/System/Library/Fonts/PingFang.ttc', 2 if bold else 0), ('/System/Library/Fonts/STHeiti Medium.ttc', 0), ('/System/Library/Fonts/Hiragino Sans GB.ttc', 0)):
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size, index=idx)
            except OSError:
                continue
    raise RuntimeError('找不到中文字体')


def photo_path(pid):
    hits = sorted(SRC.glob(f'**/{pid}_*.jpg'))
    if len(hits) != 1:
        raise RuntimeError(f'{pid} 对应 {len(hits)} 个文件')
    return hits[0]


def open_photo(pid, size):
    im = Image.open(photo_path(pid))
    im.draft('RGB', size)
    return ImageOps.exif_transpose(im).convert('RGB')


def ffmpeg(*args):
    subprocess.run([FF, '-hide_banner', '-v', 'error', '-y', *map(str, args)], check=True)


# —— 旁白 ——
async def tts(text, mp3):
    com = edge_tts.Communicate(text, VOICE, rate=RATE, pitch=PITCH)
    await com.save(str(mp3))


def load_wav(path):
    with wave.open(str(path), 'rb') as f:
        return np.frombuffer(f.readframes(f.getnframes()), '<i2').astype(np.float32) / 32768


def captions_for(text, start, dur):
    # 按句号、分号切句，过长再按逗号切；时间按字数比例分配
    parts, buf = [], ''
    for ch in text:
        buf += ch
        if ch in '。；：':
            parts.append(buf)
            buf = ''
    if buf:
        parts.append(buf)
    lines = []
    for p in parts:
        if len(p) <= 26:
            lines.append(p)
            continue
        segs = [s for s in p.replace('，', '，|').split('|') if s]
        # 尽量平均切成不超过 26 字的几行，避免只剩几个字的短行
        n = math.ceil(len(p) / 26)
        target = len(p) / n
        cur = ''
        for seg in segs:
            if cur and len(cur) + len(seg) / 2 > target and len(lines) < 99:
                lines.append(cur)
                cur = ''
            cur += seg
        if cur:
            if lines and len(cur) < 7 and len(lines[-1]) + len(cur) <= 30:
                lines[-1] += cur
            else:
                lines.append(cur)
    weights = [len(l) for l in lines]
    t, cues = start, []
    for l, w in zip(lines, weights):
        d = dur * w / sum(weights)
        cues.append(dict(start=round(t, 3), end=round(t + d, 3), text=l.rstrip('，。；：')))
        t += d
    return cues


# —— 画面 ——
def cover(im, w, h):
    return ImageOps.fit(im, (w, h), Image.LANCZOS)


class Photo:
    def __init__(self, pid, idx):
        im = open_photo(pid, (int(W * 1.3), int(H * 1.3)))
        self.base = cover(im, int(W * 1.16), int(H * 1.16))
        self.zoom_in = idx % 2 == 0
        self.dx = (-1, 1, 0, 1, -1)[idx % 5]

    def frame(self, u):
        e = u * u * (3 - 2 * u)
        s = 1.0 + .1 * (e if self.zoom_in else 1 - e)
        bw, bh = self.base.size
        cw, ch = bw / s / 1.0, bh / s / 1.0
        cw, ch = min(cw, bw), min(ch, bh)
        cx = bw / 2 + self.dx * (bw - cw) / 2 * (e - .5)
        cy = bh / 2
        box = (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)
        return self.base.resize((W, H), Image.BILINEAR, box=box)


class MapShot:
    def __init__(self):
        m = np.array(Image.open(SRC / 'map.pgm').convert('L'))
        rgb = np.zeros((*m.shape, 3), np.uint8)
        rgb[:] = (14, 34, 44)
        rgb[m > 230] = (24, 58, 70)
        rgb[m < 60] = (175, 236, 224)
        mh, mw = m.shape
        self.scale = min(1560 / mw, 820 / mh)
        sw, sh = int(mw * self.scale), int(mh * self.scale)
        self.ox, self.oy = (W - sw) // 2, 150 + (840 - sh) // 2
        bg = Image.new('RGB', (W, H), (9, 22, 30))
        d = ImageDraw.Draw(bg)
        for x in range(0, W, 60):
            d.line([(x, 0), (x, H)], fill=(13, 30, 40))
        for y in range(0, H, 60):
            d.line([(0, y), (W, y)], fill=(13, 30, 40))
        bg.paste(Image.fromarray(rgb).resize((sw, sh), Image.NEAREST), (self.ox, self.oy))
        d.text((self.ox, self.oy - 56), '场馆二维栅格地图 · 小车激光实测建图', font=font(34), fill=(230, 244, 241))
        d.text((self.ox + sw, self.oy - 46), '1375 × 800 格 · 0.05 米/格', font=font(24, False), fill=(140, 176, 182), anchor='la' if False else 'ra')
        d.text((self.ox + sw, self.oy + sh + 14), '巡航路线为示意', font=font(22, False), fill=(120, 150, 158), anchor='ra')
        self.bg = bg
        route = json.loads(ROUTE.read_text(encoding='utf-8'))
        pts = route['points'][::4] + [route['points'][-1]]
        self.pts = [(self.ox + x * self.scale, self.oy + y * self.scale) for x, y in pts]
        stops = [(900, 520), (520, 120), (230, 520), (520, 680)]
        self.stops = [(self.ox + x * self.scale, self.oy + y * self.scale) for x, y in stops]
        acc = [0.0]
        for a, b in zip(self.pts, self.pts[1:]):
            acc.append(acc[-1] + math.dist(a, b))
        self.acc = np.array(acc)

    def frame(self, u):
        im = self.bg.copy()
        d = ImageDraw.Draw(im)
        e = min(1, max(0, (u - .08) / .84))
        e = e * e * (3 - 2 * e)
        k = int(np.searchsorted(self.acc, e * self.acc[-1]))
        k = max(1, min(k, len(self.pts) - 1))
        for i, (x, y) in enumerate(self.stops):
            reached = any(math.dist((x, y), p) < 6 for p in self.pts[:k + 1])
            col = TEAL if reached else (255, 196, 107)
            d.ellipse((x - 17, y - 17, x + 17, y + 17), outline=col, width=4, fill=(9, 22, 30))
            d.text((x, y), str(i + 1), font=font(20), fill=col, anchor='mm')
            d.text((x + 24, y - 14), '巡检点', font=font(20, False), fill=col)
        d.line(self.pts[:k + 1], fill=(87, 224, 200), width=5, joint='curve')
        x, y = self.pts[k]
        px, py = self.pts[max(0, k - 3)]
        ang = math.atan2(y - py, x - px)
        d.ellipse((x - 30, y - 30, x + 30, y + 30), fill=(87, 224, 200, 60), outline=(87, 224, 200), width=2)
        tip = (x + 22 * math.cos(ang), y + 22 * math.sin(ang))
        l = (x + 14 * math.cos(ang + 2.4), y + 14 * math.sin(ang + 2.4))
        r = (x + 14 * math.cos(ang - 2.4), y + 14 * math.sin(ang - 2.4))
        d.polygon([tip, l, r], fill=(255, 255, 255))
        return im


class FallShot:
    """远程桌面录屏中小车相机窗口（摔倒监测）的实拍片段。"""
    T0, DUR, CROP = 9.5, 6.4, (512, 294, 512, 303)

    def __init__(self, tmp):
        src = SRC / '远程桌面录屏' / 'v32_桌面录屏_摔倒监测_1143.mp4'
        raw = tmp / 'fall.rgb'
        w, h, x, y = self.CROP
        self.fw, self.fh = 1152, 662
        ffmpeg('-ss', self.T0, '-t', self.DUR, '-i', src, '-vf', f'fps={FPS},crop={w}:{h}:{x}:{y},scale={self.fw}:{self.fh}:flags=lanczos',
               '-f', 'rawvideo', '-pix_fmt', 'rgb24', raw)
        data = np.fromfile(raw, np.uint8)
        self.frames = data.reshape(-1, self.fh, self.fw, 3)
        bgsrc = open_photo('p46', (W, H))
        bg = cover(bgsrc, W, H).filter(ImageFilter.GaussianBlur(28))
        bg = Image.blend(bg, Image.new('RGB', (W, H), INK), .55)
        d = ImageDraw.Draw(bg)
        self.px, self.py = (W - self.fw) // 2, 190
        d.rounded_rectangle((self.px - 10, self.py - 60, self.px + self.fw + 10, self.py + self.fh + 10), 14, fill=(10, 26, 34), outline=(60, 110, 118), width=2)
        d.text((self.px + 6, self.py - 46), '小车相机 · 人体姿态与摔倒监测（实地录屏）', font=font(26), fill=(220, 240, 236))
        self.bg = bg

    def frame(self, u, local):
        i = min(len(self.frames) - 1, int(local * FPS))
        im = self.bg.copy()
        im.paste(Image.fromarray(self.frames[i]), (self.px, self.py))
        if 3.6 <= local <= 6.0:
            d = ImageDraw.Draw(im)
            d.rounded_rectangle((self.px + self.fw - 250, self.py + 20, self.px + self.fw - 20, self.py + 76), 10, fill=(214, 64, 64))
            d.text((self.px + self.fw - 135, self.py + 48), '疑似摔倒 · 提示', font=font(26), fill='white', anchor='mm')
        return im


class EndShot:
    def __init__(self):
        src = open_photo('p01', (W, H))
        bg = cover(src, W, H).filter(ImageFilter.GaussianBlur(6))
        bg = Image.blend(bg, Image.new('RGB', (W, H), INK), .62)
        d = ImageDraw.Draw(bg)
        d.text((W // 2, 300), '复兴小智 · 巡检小车', font=font(78), fill='white', anchor='mm')
        d.text((W // 2, 380), '复兴岛移动巡检伙伴', font=font(34, False), fill=(190, 225, 220), anchor='mm')
        items = [('应急管理', '更早发现，回传点位与时间'), ('多元感知', '小车视角并入一路感知'), ('智能巡航', '实测建图，按点自主巡航')]
        for i, (a, b) in enumerate(items):
            x = W // 2 + (i - 1) * 470
            d.rounded_rectangle((x - 210, 470, x + 210, 620), 16, fill=(12, 34, 44), outline=(87, 224, 200), width=2)
            d.text((x, 515), a, font=font(40), fill=TEAL, anchor='mm')
            d.text((x, 575), b, font=font(26, False), fill=(215, 232, 230), anchor='mm')
        self.bg = bg

    def frame(self, u):
        return self.bg


# —— 叠加层 ——
F_CAP, F_CHIP, F_BRAND, F_LOC = font(44), font(26), font(26), font(24, False)


def overlay(chip, loc, caption, t, total, title_alpha):
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    grad = Image.linear_gradient('L').resize((W, 120)).transpose(Image.FLIP_TOP_BOTTOM)
    ov.paste(Image.new('RGBA', (W, 120), (8, 23, 32, 170)), (0, 0), grad)
    d.text((48, 40), '复兴小智', font=F_BRAND, fill='white')
    d.text((170, 43), '巡检小车', font=font(22, False), fill=TEAL)
    cw = d.textlength(chip, font=F_CHIP) + 40
    d.rounded_rectangle((W - 48 - cw, 34, W - 48, 78), 8, outline=TEAL, width=2, fill=(8, 23, 32, 150))
    d.text((W - 48 - cw / 2, 56), chip, font=F_CHIP, fill=TEAL, anchor='mm')
    if loc:
        lw = d.textlength(loc, font=F_LOC) + 36
        d.rounded_rectangle((48, H - 196, 48 + lw, H - 156), 6, fill=(8, 23, 32, 170))
        d.text((66, H - 176), loc, font=F_LOC, fill=(220, 236, 233), anchor='lm')
    d.rectangle((0, H - 132, W, H), fill=(8, 23, 32, 205))
    if caption:
        d.text((W // 2, H - 70), caption, font=F_CAP, fill='white', anchor='mm')
    d.rectangle((0, H - 5, int(W * t / total), H), fill=TEAL)
    if title_alpha > 0:
        a = int(255 * title_alpha)
        box = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        bd = ImageDraw.Draw(box)
        bd.rectangle((0, 330, W, 640), fill=(8, 23, 32, int(170 * title_alpha)))
        bd.text((W // 2, 430), '巡检小车能做什么', font=font(92), fill=(255, 255, 255, a), anchor='mm')
        bd.text((W // 2, 540), '应急管理 · 多元感知 · 智能巡航　｜　复兴岛实地 2026 年 11 月', font=font(34, False), fill=(190, 230, 222, a), anchor='mm')
        ov = Image.alpha_composite(ov, box)
    return ov


def main():
    if not FF:
        sys.exit('找不到 ffmpeg')
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = OUT / '_tmp'
    tmp.mkdir(exist_ok=True)

    # 1. 旁白
    durs = []
    for i, sc in enumerate(SCENES):
        mp3, wav = tmp / f'vo{i}.mp3', tmp / f'vo{i}.wav'
        note = tmp / f'vo{i}.txt'
        if not mp3.exists() or not note.exists() or note.read_text(encoding='utf-8') != sc['text']:
            asyncio.run(tts(sc['text'], mp3))
            (tmp / f'vo{i}.txt').write_text(sc['text'], encoding='utf-8')
        ffmpeg('-i', mp3, '-ac', '1', '-ar', SR, wav)
        durs.append(len(load_wav(wav)) / SR)

    # 2. 时间线
    t, cues, shots, scene_spans = 1.2, [], [], []
    for i, (sc, sd) in enumerate(zip(SCENES, durs)):
        start, length = t, LEAD + sd + TAIL + (1.6 if i == len(SCENES) - 1 else 0)
        cues += captions_for(sc['text'], start + LEAD, sd)
        scene_spans.append((start, start + length, sc['chip']))
        ws = sc.get('weights') or [1] * len(sc['shots'])
        s0 = 0 if i == 0 else start
        span = start + length - s0
        acc = s0
        for shot, w in zip(sc['shots'], ws):
            d = span * w / sum(ws)
            shots.append(dict(kind=shot[0], arg=shot[1:], start=acc, end=acc + d, chip=sc['chip']))
            acc += d
        t = start + length
    total = t

    audio = np.zeros(int(total * SR) + SR, np.float32)
    for i, (start, _, _) in enumerate(scene_spans):
        a = load_wav(tmp / f'vo{i}.wav')
        k = int((start + LEAD) * SR)
        audio[k:k + len(a)] += a * .92
    fade = int(.8 * SR)
    audio[len(audio) - fade:] *= np.linspace(1, 0, fade)
    with wave.open(str(tmp / 'mix.wav'), 'wb') as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((np.clip(audio, -.99, .99) * 32767).astype('<i2').tobytes())

    # 3. 镜头对象
    pidx = 0
    for s in shots:
        if s['kind'] == 'photo':
            s['obj'] = Photo(s['arg'][0], pidx)
            s['loc'] = '复兴岛 · ' + s['arg'][1]
            pidx += 1
        elif s['kind'] == 'map':
            s['obj'], s['loc'] = MapShot(), ''
        elif s['kind'] == 'fall':
            s['obj'], s['loc'] = FallShot(tmp), '复兴岛 · 园区步道'
        else:
            s['obj'], s['loc'] = EndShot(), ''

    def render(s, tt):
        local = max(0.0, tt - s['start'])
        u = min(1.0, local / (s['end'] - s['start']))
        if s['kind'] == 'fall':
            return s['obj'].frame(u, local)
        return s['obj'].frame(u)

    out_mp4 = OUT / '复兴小智-巡检小车介绍片.mp4'
    enc = subprocess.Popen([FF, '-hide_banner', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-i', str(tmp / 'mix.wav'), '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p',
                            '-c:a', 'aac', '-b:a', '160k', '-ac', '2', '-shortest', '-movflags', '+faststart', str(out_mp4)], stdin=subprocess.PIPE)
    ov_cache = {}
    nframes = int(total * FPS)
    for n in range(nframes):
        tt = n / FPS
        i = next(k for k, s in enumerate(shots) if tt < shots[k]['end'] or k == len(shots) - 1)
        s = shots[i]
        im = render(s, tt)
        if i + 1 < len(shots) and tt > s['end'] - XF:
            nxt = shots[i + 1]
            a = (tt - (s['end'] - XF)) / XF
            im = Image.blend(im, render(nxt, nxt['start']), a * a * (3 - 2 * a))
        cap = next((c['text'] for c in cues if c['start'] <= tt < c['end']), '')
        chip = next(c for a0, b0, c in scene_spans if tt < b0) if tt < scene_spans[-1][1] else scene_spans[-1][2]
        title = 0.0
        if tt < 5.2:
            title = min(1, tt / .6) * min(1, (5.2 - tt) / .6)
        loc = s['loc'] if s['kind'] not in ('end',) else ''
        key = (chip, loc, cap, int(W * tt / total) // 6, round(title, 2))
        ov = ov_cache.get(key)
        if ov is None:
            ov = overlay(chip, loc, cap, tt, total, title)
            ov_cache.clear()
            ov_cache[key] = ov
        frame = Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')
        enc.stdin.write(frame.tobytes())
        if n % 250 == 0:
            print(f'{n}/{nframes}', flush=True)
    enc.stdin.close()
    enc.wait()

    # 4. 字幕、旁白稿、网页版
    def ts(x):
        return f'{int(x // 3600):02d}:{int(x % 3600 // 60):02d}:{int(x % 60):02d},{int(round(x % 1 * 1000)):03d}'
    (OUT / '字幕.srt').write_text(''.join(f'{i + 1}\n{ts(c["start"])} --> {ts(c["end"])}\n{c["text"]}\n\n' for i, c in enumerate(cues)), encoding='utf-8')
    (OUT / '旁白稿.md').write_text('# 复兴小智 · 巡检小车介绍片 旁白稿\n\n' + ''.join(f'**{sc["chip"]}**　{sc["text"]}\n\n镜头：' + '、'.join(('照片 ' + s[1] + '（' + s[2] + '）') if s[0] == 'photo' else {'map': '场馆二维栅格地图（map.pgm）与示意巡航路线', 'fall': '远程桌面录屏 v32 小车相机摔倒监测片段', 'end': '结尾卡（p01 底图）'}[s[0]] for s in sc['shots']) + '\n\n' for sc in SCENES)
                                   + f'配音：edge-tts {VOICE}，语速 {RATE}，音高 {PITCH}；总长 {total:.1f} 秒。\n', encoding='utf-8')
    WEB.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg('-i', out_mp4, '-vf', 'scale=1280:720', '-c:v', 'libx264', '-preset', 'slow', '-crf', '24', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', WEB)
    ffmpeg('-ss', 2.4, '-i', out_mp4, '-frames:v', 1, '-vf', 'scale=1280:720', '-q:v', 3, WEB_POSTER)
    print(f'完成：{out_mp4}（{total:.1f} 秒）')


if __name__ == '__main__':
    main()
