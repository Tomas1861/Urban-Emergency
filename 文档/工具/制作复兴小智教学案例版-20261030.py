"""在现有系统介绍片上本地重渲染教学段，替换抽象教学卡片为系统内雨情课堂案例。

不调用视频生成平台、不重新生成配音；复用原片音乐/旁白及已有镜头，另存新版本。
"""
from __future__ import annotations

import copy
import importlib.util
import json
import sys
import subprocess
import tempfile
import types
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE_OUT = ROOT / '文档/展示材料/复兴小智视频-20261029'
OUT = SOURCE_OUT / '教学案例版'
ASSETS = SOURCE_OUT / '素材'
GENERATOR = ROOT / '文档/工具/生成复兴小智视频-20261029.py'

# The source generator imports NumPy for its original audio helpers and gradient.
# This local re-render uses the already-mixed voice track and supplies a Pillow
# gradient, so keep import working without adding a package to the environment.
sys.modules.setdefault('numpy', types.ModuleType('numpy'))
spec = importlib.util.spec_from_file_location('fuxing_video_generator', GENERATOR)
film = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(film)

film.OUT = OUT
film.ASSETS = ASSETS
film.PUBLIC = OUT / 'public'
film.CACHE = Path(tempfile.gettempdir()) / 'fuxing-teaching-case-20261030'
film.CACHE.mkdir(parents=True, exist_ok=True)
film.SCENES = copy.deepcopy(film.SCENES)


@lru_cache(maxsize=1)
def local_dark_base():
    im = film.Image.new('RGB', (film.W, film.H))
    draw = film.ImageDraw.Draw(im)
    for y in range(film.H):
        f = y / max(1, film.H - 1)
        color = (int(5 + 2 * f), int(15 + 10 * f), int(26 + 14 * f))
        draw.line((0, y, film.W, y), fill=color)
    for x in range(0, film.W, 80):
        draw.line((x, 0, x, film.H), fill='#122c3c', width=1)
    for y in range(0, film.H, 80):
        draw.line((0, y, film.W, y), fill='#122c3c', width=1)
    return im


film.dark_base = local_dark_base

# Keep the narration text and its aligned professional voice track unchanged;
# replace only the three generic classroom visual treatments with an existing
# classroom scenario and explicit examples of student reasoning and evidence.
FILM_SCENES = [
    ('实例：强降雨提示下的东侧通道', '教学案例 · 强降雨与通道积水 · 课堂模拟'),
    ('学生先判断，小智再追问依据', '学生实践 · 独立初稿 → 查证问题 → 修订理由'),
    ('独立验收与教师复盘，结论回到证据', '课堂闭环 · 执行反馈 → 验收 → 评价与经验审核'),
]
for idx, (scene_title, topic) in zip((5, 6, 7), FILM_SCENES):
    film.SCENES[idx]['title'] = scene_title
    film.SCENES[idx]['topic'] = topic
    film.SCENES[idx]['kind'] = f'teaching_case_{idx}'

base_scene_frame = film.scene_frame


def card(im, box, heading, lines, accent, active=False):
    x1, y1, x2, y2 = box
    edge = accent if active else '#385666'
    film.rounded(im, box, '#102b3b', edge, 18, 2 if active else 1)
    film.text(im, (x1 + 24, y1 + 25), heading, 30, accent, max_width=x2 - x1 - 48)
    yy = y1 + 78
    for value in lines:
        film.text(im, (x1 + 24, yy), value, 23, '#d6e7eb', max_width=x2 - x1 - 48)
        yy += 43


def teaching_case_scene(index, t, duration, caption=True):
    if index not in (5, 6, 7):
        return base_scene_frame(index, t, duration, caption)

    scene = film.SCENES[index]
    im = film.dark_base().copy()
    film.brand(im, index)
    film.title(im, scene)
    film.rounded(im, (1410, 319, 1820, 365), '#332f25', '#a98855', 8)
    film.text(im, (1615, 343), '合成教学情境 · 非真实事件', 19, '#f0d5a1', 'mm', 380)

    if index == 5:
        card(im, (100, 375, 690, 785), '课堂案例｜强降雨与通道积水', [
            '复兴岛户外活动筹备（课堂模拟）',
            '预计观众：200人（模拟数据）',
            '情境线索：强降雨提示',
            '东侧入口与西侧出口分设',
        ], film.TEAL, True)
        active = min(3, int(t / max(1, duration / 4)))
        card(im, (730, 375, 1260, 785), '已知材料', [
            '活动处于筹备阶段',
            '收到一条模拟雨情提示',
            '入口、出口位置已给出',
            '不含实时天气或实地结论',
        ], film.BLUE, active >= 1)
        card(im, (1300, 375, 1820, 785), '必须补证的未知', [
            '现场是否积水、范围多大？',
            '排水能力和通道容量？',
            '替代路线是否可用？',
            '谁核实，什么证据可验收？',
        ], '#e5bc7d', active >= 2)
        film.text(im, (960, 854), '课堂决策题：证据不足时，怎样安排核查与保障优先级？', 31, film.INK, 'mm', 1600)

    elif index == 6:
        card(im, (100, 365, 650, 700), '学生独立初稿｜示例文本', [
            '“强降雨可能影响东侧通道；',
            '活动是否调整，先看核查结果。”',
            '提交后保留原稿，作为学习证据。',
        ], film.BLUE, t < duration * .38)
        card(im, (685, 365, 1235, 700), '小智追问｜教学辅导示例', [
            '天气提示能证明现场已积水吗？',
            '排水能力、通道容量由谁核实？',
            '替代路线需要哪些现场反馈？',
        ], film.TEAL, duration * .25 <= t < duration * .72)
        card(im, (1270, 365, 1820, 700), '学生修订｜示例文本', [
            '“先把雨情列为线索；分岗核查',
            '通道、地面和排水资料；证据补齐',
            '后，由有权人员判断活动调整。”',
        ], '#e5bc7d', t >= duration * .62)
        film.text(im, (105, 745), '同一情境的六个课堂岗位 · 独立分工与交接', 24, film.MUTED)
        roles = [
            ('调度岗', '列缺口、分任务'), ('方案审核岗', '核对依据条件'),
            ('保安执行岗', '模拟巡查通道'), ('保洁执行岗', '模拟记录地面'),
            ('独立验收岗', '核对证据覆盖'), ('经验审核岗', '审查适用边界'),
        ]
        gap, w, h = 16, 276, 96
        start_x = 100
        for j, (role, action) in enumerate(roles):
            x, y = start_x + j * (w + gap), 778
            film.rounded(im, (x, y, x + w, y + h), '#102635', '#345363', 10)
            film.text(im, (x + 12, y + 31), role, 19, film.TEAL, 'mm', w - 20)
            film.text(im, (x + 12, y + 68), action, 16, film.INK, 'mm', w - 20)
        film.text(im, (1770, 894), '小智提供追问与建议，不替学生提交或评分', 17, film.MUTED, 'ra', 980)

    else:
        steps = [
            ('执行反馈', ['保安岗：通道与替代路线记录', '保洁岗：地面范围与未解问题', '均为课堂模拟记录'], film.BLUE),
            ('独立验收', ['检查记录是否覆盖任务范围', '资料不足 → 退回补证', '提交动作不等于任务完成'], film.TEAL),
            ('教师复盘', ['看独立初稿、修订理由与行动', '评价证据、判断、协作和反思', '不把分数变化归因于AI'], '#e5bc7d'),
        ]
        for j, (heading, lines, color) in enumerate(steps):
            x = 100 + j * 590
            card(im, (x, 390, x + 540, 662), heading, lines, color, int(t / max(1, duration / 3)) == j)
            if j < 2:
                film.arrow(im, (x + 548, 526), (x + 582, 526), color, 3)
        card(im, (100, 700, 1185, 858), '经验审核岗｜把结论限定在适用条件内', [
            '只复用“给定雨情、通道和资源条件下的核查方法”；审核通过后才发布。',
        ], film.TEAL, t > duration * .5)
        card(im, (1220, 700, 1820, 858), '结论边界', [
            '这是教学模拟，不是现场事件或行政审批。',
        ], '#e5bc7d', True)

    if caption:
        film.subtitle(im, film.current_caption(scene['voice'], t, duration))
    return im


film.scene_frame = teaching_case_scene


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    original = json.loads((SOURCE_OUT / '视频清单.json').read_text())
    film.NARRATION = json.loads((ASSETS / '播报配音/配音清单.json').read_text())
    tracks = [(None, scene['duration_s']) for scene in film.NARRATION['scenes']]
    total = sum(duration for _, duration in tracks)
    audio = ASSETS / film.NARRATION['audio_file']
    starts = [0.0]
    for _, dur in tracks:
        starts.append(starts[-1] + dur)

    def render(t):
        index = min(len(film.SCENES) - 1, max(0, next((i for i in range(len(tracks)) if starts[i] <= t < starts[i + 1]), len(tracks) - 1)))
        local = t - starts[index]
        im = film.scene_frame(index, local, tracks[index][1])
        fade = min(1, local / .32, (tracks[index][1] - local) / .28)
        if fade < 1:
            im = film.Image.blend(film.dark_base(), im, max(0, fade))
        return im

    silent = film.CACHE / 'teaching-case-version-silent.mp4'
    film.encode(silent, total, render)
    output = OUT / '复兴小智-应急决策与教学仿真介绍-教学案例版.mp4'
    subprocess.run([
        film.FFMPEG, '-y', '-hide_banner', '-loglevel', 'error',
        '-i', str(silent), '-i', str(audio),
        '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy',
        '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart',
        '-metadata', 'title=复兴小智：应急决策与教学仿真（强降雨课堂案例版）',
        '-metadata', 'comment=本地重渲染教学案例段；复用既有播报音轨，不调用视频生成平台。',
        str(output),
    ], check=True)

    for index in (5, 6, 7):
        film.scene_frame(index, min(4, tracks[index][1] / 2), tracks[index][1]).save(
            OUT / f'教学案例段-镜头{index - 4:02}.jpg', quality=93
        )
    shutil = __import__('shutil')
    shutil.copy2(SOURCE_OUT / '系统介绍字幕.srt', OUT / '系统介绍字幕.srt')
    shutil.copy2(SOURCE_OUT / '系统介绍字幕.vtt', OUT / '系统介绍字幕.vtt')
    manifest = copy.deepcopy(original)
    manifest['introduction'].update(
        file=output.name,
        bytes=output.stat().st_size,
        duration_s=round(total, 2),
        teaching_case_version='rain-scenario-walkthrough-v1',
    )
    for i, scene in enumerate(manifest['scenes']):
        scene['title'] = film.SCENES[i]['title']
    manifest['teaching_case'] = {
        'scenario_id': 'rain',
        'scenario_title': '强降雨与通道积水',
        'source': '代码/backend/app/services/teaching_scenarios.py',
        'classification': '合成教学材料；非真实天气、现场事件或学生记录',
        'changed_scenes': [6, 7, 8],
        'narration': '复用原125.8秒播报版全部旁白与字幕，未调用语音生成服务',
        'video_generation_service': None,
    }
    (OUT / '视频清单.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    (OUT / '制作说明.md').write_text(
        '# 教学案例版制作说明\n\n'
        '- 输出：`复兴小智-应急决策与教学仿真介绍-教学案例版.mp4`。\n'
        '- 只替换原片第6至第8段（教师、学生、评价）的概念卡片，改为系统已有“强降雨与通道积水”课堂情境的逐步演示；原片其他镜头、旁白、字幕和音乐保留。\n'
        '- 画面由 Pillow 与 FFmpeg 在本地绘制、编码；复用既有旁白音轨；未使用即梦、Sora或其他视频生成服务。\n'
        '- 案例事实来自系统内置情境目录，但所有现场信息、200人数量、学生作业与追问均明确作为合成教学示例；不代表真实天气、真实活动或系统实时处置记录。\n'
        '- 模型说明：本机开发环境当前读取到 `LLM_PROVIDER=deepseek`、模型名 `deepseek-flash`；部署环境可由各自环境变量覆盖。教学辅导调用共用 LLMService，模型负责生成受限建议；岗位权限、任务状态、审核/验收条件由业务代码控制。\n'
        '- 模型边界：当前本地配置不能证明公网部署的实时模型配置；视频原始场景图由此前内置 ImageGen 生成，具体模型 ID 未记录；原旁白使用 `zh-CN-YunyangNeural`，本版直接沿用既有合成旁白，不重新调用 TTS。\n',
        encoding='utf-8',
    )
    print(json.dumps({
        'video': str(output),
        'duration_s': round(total, 2),
        'size_bytes': output.stat().st_size,
        'scene_titles': [s['title'] for s in film.SCENES],
    }, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
