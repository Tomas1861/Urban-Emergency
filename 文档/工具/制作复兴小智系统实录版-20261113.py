"""把系统介绍片第3—8章的概念卡片换成真实系统界面实录，另存“系统实录版”。

保留原片旁白、音乐与第1、2、9章画面；不调用任何视频或图像生成服务。
界面来源：
- 本机运行系统的只读截图（复兴小智系统实录截图-20261113.cjs）；
- 2026-10-29 临时库演练回放截图（复兴岛活动案例介绍-20261029/系统界面）。
用法： python 制作复兴小智系统实录版-20261113.py <ffmpeg目录> <固定摄像头帧目录>
"""
from __future__ import annotations

import json
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / '文档/展示材料/复兴小智视频-20261029'
OUT = SRC / '系统实录版'
LIVE = OUT / '系统界面'
REPLAY = ROOT / '文档/展示材料/复兴岛活动案例介绍-20261029/系统界面'
REF = ROOT / '文档/展示材料/船台公园真实场景视频-20261029/参考'
ORIGINAL = SRC / '复兴小智-应急决策与教学仿真介绍.mp4'
FINAL = OUT / '复兴小智-应急决策与教学仿真介绍-系统实录版.mp4'
FF = Path(sys.argv[1])
CAMF = Path(sys.argv[2])

W, H, FPS = 1920, 1080, 25
T0, T1, END = 26.56, 110.44, 124.8
WIN = (100, 228, 1820, 952)
WW, WH = WIN[2] - WIN[0], WIN[3] - WIN[1]
FONT = '/System/Library/Fonts/STHeiti Medium.ttc'
TEAL, INK, PAGE = '#7fe0c8', '#f2f7f8', (243, 246, 248)


@lru_cache(maxsize=None)
def font(size):
    return ImageFont.truetype(FONT, int(size), index=1)


@lru_cache(maxsize=None)
def load(path):
    return Image.open(path).convert('RGB')


@lru_cache(maxsize=1)
def base():
    im = Image.new('RGB', (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H):
        f = y / (H - 1)
        d.line((0, y, W, y), fill=(int(5 + 2 * f), int(15 + 10 * f), int(26 + 14 * f)))
    for x in range(0, W, 80):
        d.line((x, 0, x, H), fill='#122c3c')
    for y in range(0, H, 80):
        d.line((0, y, W, y), fill='#122c3c')
    logo = load(OUT / '素材/原片样帧.png').crop((60, 35, 345, 115))
    im.paste(logo, (60, 35))
    return im


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def view(path, a, b, p):
    """Crop (x, y, w) interpolated a→b from a screenshot, padded with page colour."""
    im = load(path)
    e = ease(p)
    x, y, w = (a[i] + (b[i] - a[i]) * e for i in range(3))
    h = w * WH / WW
    canvas = Image.new('RGB', (int(w), int(h)), PAGE)
    box = (int(x), int(y), int(x + w), int(y + h))
    clip = (max(0, box[0]), max(0, box[1]), min(im.width, box[2]), min(im.height, box[3]))
    canvas.paste(im.crop(clip), (clip[0] - box[0], clip[1] - box[1]))
    return canvas.resize((WW, WH), Image.LANCZOS)


def fit(path, scale_to=0.92):
    """Whole small screenshot centred on a page-coloured window."""
    im = load(path)
    k = min(WW * scale_to / im.width, WH * scale_to / im.height)
    r = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
    canvas = Image.new('RGB', (WW, WH), PAGE)
    canvas.paste(r, ((WW - r.width) // 2, (WH - r.height) // 2))
    return canvas


@lru_cache(maxsize=4)
def fitted(path):
    return fit(path)


def zoomed(img, p, amount=0.05):
    k = 1 + amount * ease(p)
    w, h = int(WW / k), int(WH / k)
    x, y = (WW - w) // 2, (WH - h) // 2
    return img.crop((x, y, x + w, y + h)).resize((WW, WH), Image.LANCZOS)


@lru_cache(maxsize=1)
def exec_panel():
    canvas = Image.new('RGB', (WW, WH), PAGE)
    phone = load(REPLAY / '06-手机逐项执行.png').crop((0, 0, 430, 640))
    phone = phone.resize((470, 700), Image.LANCZOS)
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((146, 6, 634, 718), 26, fill='#17323f')
    canvas.paste(phone, (155, 12))
    drawer = load(REPLAY / '07-退回补证与说明.png')
    drawer = drawer.crop((800, 0, 1440, min(drawer.height, 600)))
    k = 700 / drawer.height
    drawer = drawer.resize((int(drawer.width * k), 700), Image.LANCZOS)
    canvas.paste(drawer, (760, 12))
    return canvas


def perception_panel(t):
    canvas = Image.new('RGB', (WW, WH), (9, 28, 40))
    d = ImageDraw.Draw(canvas)
    frames = sorted(CAMF.glob('*.jpg'))
    cam = load(frames[min(len(frames) - 1, int(t * FPS))]).resize((1060, 596), Image.LANCZOS)
    canvas.paste(cam, (24, 96))
    aerial = load(REF / '船台公园-航拍参考18秒.jpg')
    aerial = aerial.crop((300, 0, 852, 560)).resize((588, 596), Image.LANCZOS)
    canvas.paste(aerial, (1108, 96))
    d.text((24, 40), '固定摄像头 · 船台公园合成演练画面（模拟标注）', font=font(28), fill=INK)
    d.text((1108, 40), '航拍 · 船台公园实景参考照片', font=font(28), fill=INK)
    return canvas


def shot_overview(t, d):
    return view(LIVE / 'overview-full.png', (290, 320, 1640), (300, 600, 1310), t / d)


def shot_cam(t, d):
    return perception_panel(t)


def shot_gallery(t, d):
    return view(LIVE / 'perception-full.png', (310, 1620, 1580), (310, 1800, 1580), t / d)


def shot_prep_top(t, d):
    return view(LIVE / 'decision-prep-full.png', (230, 60, 1700), (240, 330, 1520), t / d)


def shot_prep_materials(t, d):
    return view(LIVE / 'decision-prep-full.png', (290, 900, 1580), (290, 1330, 1580), t / d)


def shot_risk(t, d):
    return zoomed(fitted(REPLAY / '03-风险与待核实事项.png'), t / d)


def shot_review(t, d):
    return view(REPLAY / '04-独立审核.png', (250, 40, 1190), (250, 380, 1190), t / d)


def shot_dispatch(t, d):
    return zoomed(fitted(REPLAY / '05-分派具体岗位任务.png'), t / d)


def shot_exec(t, d):
    return zoomed(exec_panel(), t / d, 0.03)


def shot_accept(t, d):
    return view(REPLAY / '08-独立验收与留痕.png', (290, 0, 1150), (290, 460, 1150), t / d)


def shot_experience(t, d):
    return view(LIVE / 'overview-full.png', (300, 330, 1620), (820, 345, 900), t / d)


def shot_teach_top(t, d):
    return view(LIVE / 'teaching-full.png', (250, 90, 1420), (250, 520, 1420), t / d)


def shot_teach_setup(t, d):
    return view(LIVE / 'teaching-full.png', (250, 900, 1420), (250, 1700, 1420), t / d)


def shot_roles(t, d):
    return view(REPLAY / '09-教师目标与六岗安排.png', (150, 60, 1140), (150, 400, 1140), t / d)


def shot_student_draft(t, d):
    return view(REPLAY / '10-学生先独立判断.png', (150, 120, 1140), (150, 330, 1140), t / d)


def shot_student_revise(t, d):
    return view(REPLAY / '11-学生依据新材料修订.png', (150, 0, 1140), (150, 300, 1140), t / d)


def shot_student_roles(t, d):
    return view(REPLAY / '10-学生先独立判断.png', (150, 400, 1140), (150, 476, 1140), t / d)


def shot_student_trace(t, d):
    return view(REPLAY / '11-学生依据新材料修订.png', (150, 300, 1140), (150, 476, 1140), t / d)


def shot_grade(t, d):
    return view(REPLAY / '12-教师按成果与理由评价.png', (140, 40, 1140), (140, 260, 1140), t / d)


def shot_compare(t, d):
    return view(LIVE / 'workflow-full.png', (290, 1480, 1620), (1060, 1500, 860), t / d)


def shot_reflect(t, d):
    return view(REPLAY / '12-教师按成果与理由评价.png', (140, 260, 1140), (140, 476, 1140), t / d)


LIVE_TAG = '系统实录 · 本机运行界面'
DRILL_TAG = '系统实录 · 临时库演练数据'
CHAPTERS = [
    (3, 26.56, '多元线索，汇入共同的判断依据'),
    (4, 40.72, '从资料到方案，让建议有据可查'),
    (5, 54.00, '从方案到岗位，让责任落实到行动'),
    (6, 68.40, '教师设计情境，组织一堂实践课'),
    (7, 81.48, '学生独立判断，承担岗位与交接'),
    (8, 96.96, '以证据评价，在再次练习中改进'),
]
SHOTS = [
    (26.56, shot_overview, '运行总览 · 活动场景态势', LIVE_TAG),
    (32.40, shot_cam, '多视角观察 · 演示画面', '合成演练画面与实景参考 · 非实时影像'),
    (36.50, shot_gallery, '多元感知 · 现场示例图库（模拟）', LIVE_TAG),
    (40.72, shot_prep_top, '应急决策中心 · 事前筹备', LIVE_TAG),
    (44.00, shot_prep_materials, '事前筹备 · 关联活动资料', LIVE_TAG),
    (47.50, shot_risk, '风险评估报告 · 已知与待补证', DRILL_TAG),
    (50.00, shot_review, '审核台 · 独立审核当前版本', DRILL_TAG),
    (54.00, shot_dispatch, '协同调度 · 分派岗位任务', DRILL_TAG),
    (57.80, shot_exec, '岗位执行 · 手机逐项核对与回报', DRILL_TAG),
    (61.00, shot_accept, '独立验收 · 操作留痕', DRILL_TAG),
    (63.50, shot_experience, '运行总览 · 已发布经验与待审候选', LIVE_TAG),
    (68.40, shot_teach_top, '教学活动控制台', LIVE_TAG),
    (72.00, shot_teach_setup, '选择模拟情境 · 设置课程与分组', LIVE_TAG),
    (77.00, shot_roles, '课堂 · 六个岗位与学生账号', DRILL_TAG),
    (81.48, shot_student_draft, '学生端 · 先提交独立初稿', DRILL_TAG),
    (85.70, shot_student_revise, '学生端 · 小智建议与修订理由', DRILL_TAG),
    (89.20, shot_student_roles, '学生端 · 分岗承担', DRILL_TAG),
    (93.00, shot_student_trace, '学生端 · 成果与行动留痕', DRILL_TAG),
    (96.96, shot_grade, '教师端 · 初稿、建议与修订成果', DRILL_TAG),
    (102.30, shot_compare, '小智协同实验室 · 辅助效果对照', LIVE_TAG),
    (106.30, shot_reflect, '教师端 · 修改理由与课堂复盘', DRILL_TAG),
    (T1, None, '', ''),
]
CAPTIONS = [
    (27.31, 32.06, '活动资料、环境气象和岗位反馈，为研判提供线索'),
    (32.69, 36.41, '摄像头与无人机以仿真影像演示多视角观察'),
    (36.63, 39.17, '线索仍需人员补证与核查'),
    (41.47, 43.81, '事前，小智结合关联资料'),
    (43.97, 47.03, '辅助形成风险报告与应急预案'),
    (47.66, 49.67, '负责人核对事实与未知'),
    (49.97, 52.46, '独立审核人员确认当前版本'),
    (54.75, 57.39, '事中，方案落实为岗位任务'),
    (58.01, 60.93, '执行人员提交照片、结果与异常'),
    (61.08, 62.98, '由另一位有权人员验收'),
    (63.60, 66.84, '候选经验经审核后，才能供后续复用'),
    (69.15, 71.60, '在教学侧，教师选择情境'),
    (71.78, 73.95, '设置目标、分组与岗位'),
    (74.15, 76.75, '控制发布、暂停和信息变化'),
    (76.94, 79.94, '让学生在变化的条件中练习判断'),
    (82.23, 84.00, '学生先留独立初稿'),
    (84.15, 85.63, '再核查小智建议'),
    (85.85, 88.72, '说明采纳、修改或否决的理由'),
    (89.34, 92.80, '编制、审核、执行与验收分别承担'),
    (93.09, 95.43, '个人成果与行动同时留痕'),
    (97.71, 101.97, '教师依据证据、判断、协作与反思提供评价'),
    (102.60, 104.00, '下一轮轮换岗位'),
    (104.15, 106.18, '比较行动与决策的变化'),
    (106.35, 108.89, '帮助学生解释自己的改进过程'),
]
KEPT = [
    (0.75, 2.07, '一场活动的安全'), (2.24, 4.65, '连接现场信息、专业判断'), (4.80, 6.66, '以及每一个岗位的行动'),
    (7.28, 8.16, '复兴小智'), (8.34, 12.66, '让这些环节形成有依据、可追溯的协同过程'),
    (14.95, 16.79, '围绕复兴岛活动管理'), (16.95, 21.48, '系统形成两条主线：面向实际活动的应急决策协同'),
    (21.77, 25.00, '以及教师与学生共同参与的教学仿真'),
    (111.19, 113.07, '从一份资料到一次判断'), (113.25, 115.26, '从一个岗位到一场协同'), (115.89, 116.73, '复兴小智'),
    (116.92, 119.26, '以人的责任连接智能辅助'), (119.46, 123.77, '让活动管理与实践教学拥有共同的证据基础'),
]


def window(shot_index, t):
    start, fn, _, _ = SHOTS[shot_index]
    return fn(t - start, SHOTS[shot_index + 1][0] - start)


def frame(t):
    im = base().copy()
    d = ImageDraw.Draw(im)
    chapter = [c for c in CHAPTERS if c[1] <= t][-1]
    d.text((1840, 66), '系统界面实录', font=font(24), fill='#9fb6c0', anchor='ra')
    d.text((1840, 106), f'{chapter[0]:02d} / 09', font=font(20), fill='#9fb6c0', anchor='ra')
    d.text((100, 134), chapter[2], font=font(52), fill=INK)
    d.line((100, 206, 240, 206), fill=TEAL, width=3)

    k = max(i for i, s in enumerate(SHOTS[:-1]) if s[0] <= t)
    win = window(k, t)
    fade = 0.4
    if k > 0 and t - SHOTS[k][0] < fade and SHOTS[k][0] > T0:
        prev = window(k - 1, SHOTS[k][0] - 1 / FPS)
        win = Image.blend(prev, win, ease((t - SHOTS[k][0]) / fade))
    mask = Image.new('L', (WW, WH), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, WW - 1, WH - 1), 18, fill=255)
    d.rounded_rectangle((WIN[0] - 3, WIN[1] - 3, WIN[2] + 2, WIN[3] + 2), 20, outline='#2f6f77', width=3)
    im.paste(win, WIN[:2], mask)

    _, _, label, tag = SHOTS[k]
    lw = d.textlength(label, font=font(26)) + 44
    d.rounded_rectangle((WIN[0] + 18, WIN[3] - 66, WIN[0] + 18 + lw, WIN[3] - 18), 10, fill='#0c2836', outline=TEAL)
    d.text((WIN[0] + 40, WIN[3] - 42), label, font=font(26), fill=INK, anchor='lm')
    tw = d.textlength(tag, font=font(22)) + 36
    d.rounded_rectangle((WIN[2] - 18 - tw, WIN[3] - 62, WIN[2] - 18, WIN[3] - 18), 10, fill='#332f25', outline='#a98855')
    d.text((WIN[2] - 18 - tw / 2, WIN[3] - 40), tag, font=font(22), fill='#f0d5a1', anchor='mm')

    for a, b, value in CAPTIONS:
        if a - 0.05 <= t <= b + 0.15:
            d.text((W / 2, 1012), value, font=font(36), fill='#ffffff', anchor='mm')
    edge = min((t - T0) / 0.4, (T1 - t) / 0.4, 1)
    if edge < 1:
        im = Image.blend(base(), im, ease(edge))
    return im


def logo_plate():
    """学院官方横版标识，原样放在白色圆角底板上（不改色）。"""
    src = load(OUT / '素材/上海理工大学智慧应急管理学院-标识.jpg')
    box = src.point(lambda v: 255 if v < 240 else 0).convert('L').getbbox()
    mark = src.crop(box)
    mark = mark.resize((372, round(mark.height * 372 / mark.width)), Image.LANCZOS)
    plate = Image.new('RGBA', (mark.width + 48, mark.height + 36), (0, 0, 0, 0))
    ImageDraw.Draw(plate).rounded_rectangle((0, 0, plate.width - 1, plate.height - 1), 16, fill=(255, 255, 255, 255))
    plate.paste(mark, (24, 18))
    path = OUT / '素材/学院标识底板.png'
    plate.save(path)
    return path, plate.size


def stamp(s, sep):
    ms = round(s * 1000)
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d}{sep}{ms % 1000:03d}'


def main():
    if len(sys.argv) > 3:  # preview stills: seconds...
        for value in sys.argv[3:]:
            frame(float(value)).save(OUT / f'预览-{float(value):06.2f}.jpg', quality=90)
        return
    middle = OUT / '素材/第3至8章-系统实录.mp4'
    enc = subprocess.Popen([str(FF / 'ffmpeg'), '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                            '-r', str(FPS), '-i', '-', '-c:v', 'h264_videotoolbox', '-b:v', '24M',
                            '-pix_fmt', 'yuv420p', str(middle)], stdin=subprocess.PIPE)
    n0, n1 = round(T0 * FPS), round(T1 * FPS)
    for n in range(n0, n1):
        enc.stdin.write(frame(n / FPS).tobytes())
    enc.stdin.close()
    assert enc.wait() == 0
    plate, (pw, ph) = logo_plate()
    pos = f'{1820 - pw}:{948 - ph}'
    graph = (f'[2:v]format=rgba,fade=t=in:st=0.6:d=0.6:alpha=1,fade=t=out:st=13.4:d=0.6:alpha=1[l1];'
             f'[3:v]format=rgba,fade=t=in:st=0.6:d=0.6:alpha=1[l2];'
             f'[0:v]trim=0:{T0},setpts=PTS-STARTPTS[a0];[a0][l1]overlay={pos}[a];'
             f'[1:v]setpts=PTS-STARTPTS[b];'
             f'[0:v]trim={T1}:{END},setpts=PTS-STARTPTS[c0];[c0][l2]overlay={pos},'
             f'fade=t=out:st={END - T1 - 0.6}:d=0.6[c];'
             f'[a][b][c]concat=n=3:v=1:a=0[v];[0:a]atrim=0:{END},afade=t=out:st={END - 0.6}:d=0.6[au]')
    subprocess.run([str(FF / 'ffmpeg'), '-v', 'error', '-y', '-i', str(ORIGINAL), '-i', str(middle),
                    '-loop', '1', '-framerate', str(FPS), '-t', '14.2', '-i', str(plate),
                    '-loop', '1', '-framerate', str(FPS), '-t', str(END - T1), '-i', str(plate), '-filter_complex', graph,
                    '-map', '[v]', '-map', '[au]', '-c:v', 'h264_videotoolbox', '-b:v', '3M', '-pix_fmt', 'yuv420p',
                    '-r', str(FPS), '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', str(FINAL)], check=True)
    cues = sorted(KEPT + CAPTIONS)
    (OUT / '系统介绍字幕.vtt').write_text('WEBVTT\n\n' + '\n'.join(
        f'{stamp(a, ".")} --> {stamp(b, ".")}\n{v}\n' for a, b, v in cues), encoding='utf-8')
    (OUT / '系统介绍字幕.srt').write_text('\n'.join(
        f'{i}\n{stamp(a, ",")} --> {stamp(b, ",")}\n{v}\n' for i, (a, b, v) in enumerate(cues, 1)), encoding='utf-8')
    (OUT / '视频清单.json').write_text(json.dumps({
        'date': '2026-11-13', 'file': FINAL.name, 'duration_s': END, 'resolution': [W, H], 'fps': FPS,
        'kept_from_original': '旁白与音乐；第1、2、9章画面', 'replaced_s': [T0, T1],
        'shots': [{'start_s': s, 'label': l, 'source': g} for s, _, l, g in SHOTS[:-1]],
        'external_generation_calls': 0,
    }, ensure_ascii=False, indent=2), encoding='utf-8')
    print('done', FINAL)


if __name__ == '__main__':
    main()
