"""Create a polished park-risk explainer in the Fuxing XiaoZhi film style.

The film reuses the original brand system, typography, grid, motion language,
professional narration and caption timing. Scene plates and risk overlays are
illustrative; no real computer-vision inference is performed.
"""
from __future__ import annotations

import copy
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import types
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parents[2]
GENERATOR = ROOT / "文档/工具/生成复兴小智视频-20261029.py"
SOURCE_DIR = ROOT / "文档/展示材料/复兴小智视频-20261029"
SCENE_DIR = ROOT / "文档/展示材料/船台公园真实场景视频-20261029"
OUT = SCENE_DIR / "介绍片风格版"
PUBLIC = ROOT / "代码/frontend/public/videos/slipway-review"
CAMERA = SCENE_DIR / "生成视频/复兴岛船台公园_摄像头安全演练_Gemini.mp4"
PTZ = SCENE_DIR / "首帧/地面作业区-人员越界-强化首帧.png"
DRONE = SOURCE_DIR / "素材/无人机场景.png"
INTRO = SOURCE_DIR / "复兴小智-应急决策与教学仿真介绍.mp4"
CAMERA_FPS = 24
PANEL = (524, 295)

sys.path.insert(0, "/private/tmp/fuxing-video-deps")
sys.modules.setdefault("numpy", types.ModuleType("numpy"))
spec = importlib.util.spec_from_file_location("fuxing_intro_film_style", GENERATOR)
film = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(film)
film.LABELS = []


@lru_cache(maxsize=1)
def local_dark_base():
    image = Image.new("RGB", (film.W, film.H))
    draw = ImageDraw.Draw(image)
    for y in range(film.H):
        f = y / max(1, film.H - 1)
        color = (int(5 + 2 * f), int(15 + 10 * f), int(26 + 14 * f))
        draw.line((0, y, film.W, y), fill=color)
    for x in range(0, film.W, 80):
        draw.line((x, 0, x, film.H), fill="#122c3c", width=1)
    for y in range(0, film.H, 80):
        draw.line((0, y, film.W, y), fill="#122c3c", width=1)
    return image


film.dark_base = local_dark_base

COLORS = {
    "red": "#ff6969",
    "green": "#4dd68a",
    "amber": "#e7bb7c",
    "cyan": "#72d9e8",
    "blue": "#8fb4f8",
}


def sample_camera_frames():
    import imageio_ffmpeg

    reader = imageio_ffmpeg.read_frames(str(CAMERA), pix_fmt="rgb24")
    meta = next(reader)
    sw, sh = meta["size"]
    frames = []
    for n, raw in enumerate(reader):
        if n % 2 == 0:
            frame = Image.frombytes("RGB", (sw, sh), raw)
            frames.append(frame.resize(PANEL, Image.Resampling.LANCZOS))
    if not frames:
        raise RuntimeError("固定摄像头参考片解码失败")
    return frames


def panel_shell(im, box, title, channel, accent, footer):
    x1, y1, x2, y2 = box
    film.rounded(im, box, "#0d2838", accent, 16, 2)
    film.text(im, (x1 + 18, y1 + 14), title, 25, film.INK, max_width=x2 - x1 - 36)
    film.text(im, (x2 - 18, y1 + 18), channel, 14, accent, "ra", max_width=230)
    image_box = (x1 + 14, y1 + 53, x2 - 14, y2 - 57)
    film.rounded(im, image_box, "#061522", "#365563", 9, 1)
    film.line(im, [(x1 + 16, y2 - 46), (x2 - 16, y2 - 46)], "#284654", 1)
    film.text(im, (x1 + 18, y2 - 31), footer, 15, film.MUTED, max_width=x2 - x1 - 36)
    return image_box


def bracket(draw, box, color, width=3, size=22):
    x1, y1, x2, y2 = [int(v) for v in box]
    draw.line([(x1, y1 + size), (x1, y1), (x1 + size, y1)], fill=color, width=width)
    draw.line([(x2 - size, y1), (x2, y1), (x2, y1 + size)], fill=color, width=width)
    draw.line([(x1, y2 - size), (x1, y2), (x1 + size, y2)], fill=color, width=width)
    draw.line([(x2 - size, y2), (x2, y2), (x2, y2 - size)], fill=color, width=width)


def dash(draw, xy, fill, width=2, seg=9, gap=7):
    x1, y1, x2, y2 = xy
    length = abs(x2 - x1) + abs(y2 - y1)
    if length <= 0:
        return
    dx, dy = (x2 - x1) / length, (y2 - y1) / length
    p = 0
    while p < length:
        end = min(length, p + seg)
        draw.line((x1 + dx * p, y1 + dy * p, x1 + dx * end, y1 + dy * end), fill=fill, width=width)
        p += seg + gap


def image_panel(im, source, image_box):
    x1, y1, x2, y2 = image_box
    pic = ImageOps.fit(source, (x2 - x1, y2 - y1), method=Image.Resampling.LANCZOS)
    im.paste(pic, (x1, y1))
    return pic


def active_badge(im, xy, label, color, pulse=0):
    x, y = xy
    alpha = 0.84 + 0.16 * (0.5 + 0.5 * __import__("math").sin(pulse * 2.1))
    film.rounded(im, (x, y, x + 190, y + 39), "#102f3e", color, 9, 2)
    film.text(im, (x + 95, y + 20), label, 16, color, "mm", 174)


def card_risk_scenes(t, duration, camera_frames, ptz_plate, drone_plate):
    im = film.dark_base().copy()
    film.brand(im, 2)
    scene = {
        "topic": "PERCEPTION · INFORMATION · EVIDENCE",
        "title": "多视角线索，汇入同一条核查链",
    }
    film.title(im, scene)

    boxes = [(88, 352, 652, 762), (678, 352, 1242, 762), (1268, 352, 1832, 762)]
    media = []
    headers = [
        ("固定摄像头 · 作业安全", "SIM-C01", film.TEAL, "P01绿框已佩戴 · P02红框未戴安全帽 · 琥珀区为占道示例"),
        ("PTZ巡查 · 区域边界", "SIM-C03", film.BLUE, "轨迹仅为情境示意，需与授权边界核对"),
        ("无人机巡查 · 聚集线索", "SIM-D02", film.CYAN if hasattr(film, "CYAN") else COLORS["cyan"], "先提供位置线索，再人工核查")
    ]
    camera_t = min(9.85, t * 9.85 / max(0.1, duration - 1.9))
    camera_index = min(len(camera_frames) - 1, int(camera_t * 12))
    for i, ((title, channel, accent, footer), box) in enumerate(zip(headers, boxes)):
        image_box = panel_shell(im, box, title, channel, accent, footer)
        source = camera_frames[camera_index] if i == 0 else ptz_plate if i == 1 else drone_plate
        image_panel(im, source, image_box)
        media.append(image_box)

    d = ImageDraw.Draw(im)
    # The input fixed-camera video is the only moving person footage here.
    cam_box = media[0]
    sx, sy = (cam_box[2] - cam_box[0]) / 1280, (cam_box[3] - cam_box[1]) / 720
    ox, oy = cam_box[0], cam_box[1]
    # The examples apply only to the two synthetic workers in the temporary work area.
    green_box = (ox + 376 * sx, oy + 409 * sy, ox + 510 * sx, oy + 718 * sy)
    red_box = (ox + 581 * sx, oy + 409 * sy, ox + 718 * sx, oy + 718 * sy)
    bracket(d, green_box, COLORS["green"], 3, 19)
    bracket(d, red_box, COLORS["red"], 3, 19)
    film.rounded(im, (green_box[0] - 2, green_box[1] - 24, green_box[0] + 47, green_box[1] - 3),
                 "#10342b", COLORS["green"], 4, 1)
    film.text(im, (green_box[0] + 22, green_box[1] - 14), "P01", 12, COLORS["green"], "mm")
    film.rounded(im, (red_box[0] - 2, red_box[1] - 24, red_box[0] + 47, red_box[1] - 3),
                 "#3c2227", COLORS["red"], 4, 1)
    film.text(im, (red_box[0] + 22, red_box[1] - 14), "P02", 12, COLORS["red"], "mm")
    poly = [(300, 573), (770, 573), (770, 702), (316, 705)]
    poly = [(int(ox + x * sx), int(oy + y * sy)) for x, y in poly]
    overlay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(overlay).polygon(poly, fill=(231, 187, 124, 35), outline=(231, 187, 124, 225), width=3)
    im.paste(overlay, (0, 0), overlay)
    d = ImageDraw.Draw(im)
    film.text(im, (cam_box[0] + 14, cam_box[3] - 27), "通道占用 · 琥珀色区域", 14, COLORS["amber"])

    # Keep the location photo clean. Explain the crossing as a separate inset
    # diagram so the graphic cannot falsely identify a person in the photograph.
    ptz_box = media[1]
    pw, ph = ptz_plate.size
    px, py = ptz_box[0], ptz_box[1]
    inset = (px + 16, py + 16, px + 210, py + 112)
    film.rounded(im, inset, "#0c2535", "#718b94", 8, 1)
    film.text(im, (inset[0] + 12, inset[1] + 12), "边界轨迹示意", 14, film.INK)
    boundary_x = inset[0] + 111
    dash(d, (boundary_x, inset[1] + 35, boundary_x, inset[1] + 83), COLORS["amber"], 2, 6, 4)
    d.line((inset[0] + 26, inset[1] + 60, boundary_x + 58, inset[1] + 60), fill="#68808a", width=2)
    progress = 0.5 + 0.5 * __import__("math").sin(t * 1.25)
    dot_x = inset[0] + 48 + progress * 112
    dot_y = inset[1] + 60
    d.ellipse((dot_x - 6, dot_y - 6, dot_x + 6, dot_y + 6), fill=COLORS["red"], outline="#fff5ef", width=1)
    film.text(im, (inset[0] + 47, inset[1] + 82), "公共区", 11, film.MUTED, "mm")
    film.text(im, (inset[0] + 152, inset[1] + 82), "限制区", 11, COLORS["amber"], "mm")

    # Aerial cluster is a qualitative attention region. Avoid synthetic counts.
    drone_box = media[2]
    dx, dy, dw, dh = drone_box[0], drone_box[1], drone_box[2] - drone_box[0], drone_box[3] - drone_box[1]
    gx1, gy1, gx2, gy2 = dx + dw * 0.48, dy + dh * 0.56, dx + dw * 0.69, dy + dh * 0.84
    pulse = 0.5 + 0.5 * __import__("math").sin(t * 1.9)
    bracket(d, (gx1, gy1, gx2, gy2), COLORS["cyan"], 3, 22)
    for j in range(7):
        px = gx1 + 18 + ((j * 43) % max(24, int(gx2 - gx1 - 35)))
        py = gy1 + 12 + ((j * 31) % max(22, int(gy2 - gy1 - 25)))
        radius = 2.5 + pulse * 1.1
        d.ellipse((px - radius, py - radius, px + radius, py + radius), fill=COLORS["cyan"])
    film.rounded(im, (gx1 - 5, gy1 - 35, gx1 + 154, gy1 - 8), "#103344", COLORS["cyan"], 5, 1)
    film.text(im, (gx1 + 73, gy1 - 21), "聚集线索 · 示例区", 12, "#bcf4f9", "mm", 144)

    active = min(2, int(t / duration * 3))
    for i, (label, desc, color) in enumerate([
        ("摄像头", "个体防护 · 通道", film.TEAL),
        ("PTZ", "区域边界 · 轨迹", film.BLUE),
        ("无人机", "空间分布 · 聚集", COLORS["cyan"]),
    ]):
        x = 118 + i * 580
        if i == active:
            film.rounded(im, (x, 848, x + 516, 906), "#123b47", color, 12, 2)
        else:
            film.rounded(im, (x, 848, x + 516, 906), "#102635", "#34515f", 12, 1)
        film.text(im, (x + 24, 877), label, 22, color, "mm")
        film.text(im, (x + 293, 877), desc, 20, film.INK, "mm", 240)
        if i < 2:
            film.arrow(im, (x + 522, 877), (x + 562, 877), film.TEAL, 2)

    film.text(im, (960, 936), "图像线索 → 现场补证 → 人工核查", 27, film.TEAL, "mm")
    voice = film.NARRATION["scenes"][2]["voice_text"]
    film.subtitle(im, film.current_caption(voice, t, duration))
    return im


def card_workflow(t, duration):
    im = film.dark_base().copy()
    film.brand(im, 4)
    scene = {
        "topic": "DURING THE EVENT · RESPOND",
        "title": "线索进入岗位流程，行动回到证据",
    }
    film.title(im, scene)

    nodes = [
        ("感知线索", ["安全帽 / 通道占用", "越界轨迹 / 聚集区域"], film.TEAL),
        ("岗位核查", ["确认位置与适用边界", "补充现场事实和变化"], film.BLUE),
        ("执行反馈", ["提交步骤、结果与照片", "记录异常和未解决事项"], film.TEAL),
        ("独立验收", ["检查任务范围是否覆盖", "证据不足时退回补充"], film.GOLD),
    ]
    start_x, gap, width, top, height = 104, 36, 393, 414, 265
    active = min(3, int(t / max(0.01, duration) * 4))
    for i, (heading, items, color) in enumerate(nodes):
        x = start_x + i * (width + gap)
        is_active = i <= active
        edge = color if is_active else "#34515f"
        fill = "#123747" if i == active else "#102635"
        film.rounded(im, (x, top, x + width, top + height), fill, edge, 18, 2 if i == active else 1)
        film.text(im, (x + 27, top + 26), f"{i + 1:02}", 19, color)
        film.text(im, (x + 27, top + 70), heading, 34, film.INK, max_width=width - 52)
        film.line(im, [(x + 27, top + 122), (x + width - 27, top + 122)], "#345564", 1)
        for j, line in enumerate(items):
            film.text(im, (x + 27, top + 161 + j * 46), line, 21, film.MUTED, max_width=width - 52)
        if i < len(nodes) - 1:
            film.arrow(im, (x + width + 5, top + 130), (x + width + gap - 5, top + 130),
                       color if i < active else "#496675", 2)

    for j, (heading, detail, color) in enumerate([
        ("建议 ≠ 批准", "由有权人员确认", film.BLUE),
        ("执行 ≠ 验收", "独立检查证据与结果", film.TEAL),
        ("经验审核后复用", "明确适用条件和边界", film.GOLD),
    ]):
        x = 104 + j * 574
        film.rounded(im, (x, 738, x + 535, 833), "#0f2b3b", "#345766", 13, 1)
        film.text(im, (x + 28, 770), heading, 25, color, max_width=480)
        film.text(im, (x + 28, 807), detail, 17, film.MUTED, max_width=480)
    film.text(im, (1815, 884), "演示流程，不构成实时调度或行政审批", 19, film.GOLD, "ra", 800)
    voice = film.NARRATION["scenes"][4]["voice_text"]
    film.subtitle(im, film.current_caption(voice, t, duration))
    return im


def archive_low_quality_drafts():
    archive = SCENE_DIR / "生成视频/未采用/程序合成低清初稿"
    archive.mkdir(parents=True, exist_ok=True)
    names = [
        "PTZ-人员越界-程序合成动效.mp4",
        "PTZ人员越界-程序合成封面.jpg",
        "无人机聚集-程序合成动效.mp4",
        "无人机聚集-程序合成封面.jpg",
        "多场景风险演示-程序合成版.mp4",
        "多场景风险演示-封面.jpg",
        "多场景合辑.encode.log",
        "PTZ-人员越界-程序合成动效.encode.log",
        "无人机聚集-程序合成动效.encode.log",
    ]
    for name in names:
        old = SCENE_DIR / "生成视频" / name
        target = archive / name
        if old.exists() and not target.exists():
            shutil.move(str(old), str(target))
        public_copy = PUBLIC / name
        if public_copy.exists():
            public_copy.unlink()


def update_preview_page():
    path = PUBLIC / "index.html"
    html = path.read_text()
    html = re.sub(
        r'<div class="status">.*?</div>',
        '<div class="status"><b>已完成28.56秒多场景风险介绍片：安全帽、通道占用、PTZ越界情境、无人机聚集线索与岗位核查闭环。</b><br>采用复兴小智介绍片的统一视觉体系和专业旁白。风险框、轨迹与聚集区域为合成示例；非实时设备画面、非视觉模型输出。</div>',
        html, count=1, flags=re.S,
    )
    html = re.sub(
        r'<p>制作方式沿用复兴小智介绍片：.*?</p>',
        '<p>重制版采用1920×1080深蓝网格、品牌编号、统一字体与流程卡片，复用专业普通话旁白及同步字幕。场景图片和风险线索为演示素材；识别结果需现场人员核实。</p>',
        html, count=1, flags=re.S,
    )
    html = re.sub(
        r'<nav>.*?</nav>',
        '<nav><a href="#multi-scene-video">多场景介绍片</a><a href="#generated-video">固定摄像头片</a><a href="#helmet">安全帽</a><a href="#stack">通道占用</a><a href="#intrusion">人员越界</a><a href="#crowd">人群聚集</a><a href="#references">场地参考</a><a href="#shots">镜头清单</a></nav>',
        html, count=1, flags=re.S,
    )
    html = html.replace(
        "<h1>真实场景先固定，<br>风险镜头再生成</h1>",
        "<h1>以船台公园实景为参考，<br>演示多类风险线索</h1>",
    )
    html = re.sub(r'<article id="multi-scene-video">.*?</article>', '', html, flags=re.S)
    article = (
        '<article id="multi-scene-video"><h2>多场景风险介绍片 · 复兴小智视觉版 '
        '<small>28.56秒 · 1920×1080 · 专业普通话旁白</small></h2>'
        '<video class="video" controls playsinline preload="metadata" poster="多场景风险演示-复兴小智风格封面.jpg">'
        '<source src="多场景风险演示-复兴小智风格版.mp4" type="video/mp4">当前浏览器不支持MP4播放。</video>'
        '<p>以三张场景卡片分别展示固定摄像头（安全帽与通道占用）、PTZ（边界情境示意）、无人机（聚集关注区域），随后说明线索如何进入岗位核查、执行反馈和独立验收。旁白与字幕复用系统介绍片第03、05段。</p>'
        '<a href="多场景风险演示-复兴小智风格版.mp4" download>下载多场景风险介绍片</a></article>'
    )
    html = html.replace('<article id="generated-video">', article + '<article id="generated-video">', 1)

    html = re.sub(
        r'<h2>人员越界 <small>.*?</small></h2><video class="video".*?</video><p>.*?</p>',
        '<h2>人员越界 <small>Restricted-zone entry · 介绍片风格示例</small></h2>'
        '<p>上方多场景介绍片使用独立的边界轨迹示意图，不把普通游客标成越界目标；静态分镜仅用于说明机位参考。</p>',
        html, count=1, flags=re.S,
    )
    html = re.sub(
        r'<h2>人群聚集 <small>.*?</small></h2><video class="video".*?</video><p>.*?</p>',
        '<h2>人群聚集 <small>Crowd gathering · 介绍片风格示例</small></h2>'
        '<p>上方介绍片用青色关注区说明无人机线索；不提供未经核验的人数，不把聚集区域直接解释为危险。</p>',
        html, count=1, flags=re.S,
    )
    html = html.replace("两次生成均未表现清晰越界，未采用", "示意图见多场景介绍片；非现场判定")
    html = html.replace("程序合成运镜片已完成", "与多场景介绍片共用航拍示例")
    html = html.replace("空地巡查 · 8秒</td><td>视频待生成</td>", "与D02共用场景卡片</td><td>在介绍片中呈现场地上下文</td>")
    html = html.replace(
        "本样片验证了固定机位下的人员动作连续性和后期HUD可读性。它的活动人物与箱体由生成模型合成，背景细节也可能偏离现场，不能据此证明真实摄像机接入或真实算法识别。人员越界与无人机人群聚集仍需补做动态片段。",
        "制作方式沿用系统介绍片的版式、层级、卡片、字幕与播报节奏。风险框、边界图和聚集关注区均为合成示例；本片不证明真实摄像机接入、越界事件或视觉算法识别。",
    )
    html = html.replace(
        "2026.10.30 · 固定摄像头片段由Gemini网页“制作视频”生成；具体模型版本在页面中未显示。识别框与分数为本地后期模拟。当前仅更新本地项目文件，未更新公网服务器。",
        "2026.10.30 · 多场景介绍片由本地Pillow/FFmpeg按系统介绍片风格重制，复用专业普通话旁白与同步字幕。图片、标注与情境均属演示内容。本轮未更新公网服务器。",
    )
    path.write_text(html)


def update_manifest():
    path = PUBLIC / "制作清单与镜头提示词.json"
    data = json.loads(path.read_text())
    data["status"] = "intro_style_risk_film_generated__first_procedural_cut_rejected"
    data["browser_attempt"] = (
        "Two Gemini PTZ attempts were rejected because they did not show a clear boundary crossing. "
        "A first local motion-graphics cut was also rejected by the user for low visual quality and archived. "
        "The accepted local redesign follows the Fuxing XiaoZhi introduction-film composition and reuses its narration."
    )
    data["procedural_render"] = {
        "method": "reused Fuxing XiaoZhi brand/grid/type/card system; layered multi-scene composition; Pillow frame rendering; FFmpeg H.264 encoding",
        "external_video_generation_used_this_round": False,
        "resolution": [1920, 1080],
        "fps": 25,
        "duration_s": 28.56,
        "professional_voiceover": "reused original narration sections 03 and 05 with synchronized captions",
        "clips": ["多场景风险演示-复兴小智风格版.mp4"],
        "note": "Camera clip contains generated subject motion; PTZ uses an inset boundary diagram; drone uses a qualitative attention area. No real inference or unverified headcount.",
    }
    for shot in data.get("shots", []):
        if shot.get("id") == "C03":
            shot["status"] = "included_as_intro_style_boundary_diagram_not_person_detection"
            shot["output"] = "多场景风险演示-复兴小智风格版.mp4"
        elif shot.get("id") == "D01":
            shot["status"] = "site_context_included_in_intro_style_film"
            shot["output"] = "多场景风险演示-复兴小智风格版.mp4"
        elif shot.get("id") == "D02":
            shot["status"] = "qualitative_crowd_attention_area_in_intro_style_film"
            shot["output"] = "多场景风险演示-复兴小智风格版.mp4"
    for case in data.get("cases", []):
        if case.get("id") == "intrusion":
            case["note"] = "以独立插图示意公共区跨越限制区的边界关系，不标记参考照片中的普通游客，不代表真实越界。"
        elif case.get("id") == "crowd":
            case["note"] = "以航拍场景中的关注区域作定性示例；不提供人数统计或算法判断。"
    data["comparison"] = {
        "A": "整段提示词生成：未执行",
        "B": "首轮简易静态图动效被用户拒绝；当前版本恢复介绍片视觉体系和专业旁白",
        "quality_winner": "当前版本已按介绍片的版式与节奏重制；真实性仍限于场景参考和模拟标注。",
    }
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def main():
    for path in [CAMERA, PTZ, DRONE, INTRO]:
        if not path.exists():
            raise SystemExit(f"缺少参考素材：{path}")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "分镜预览").mkdir(exist_ok=True)
    film.NARRATION = json.loads((SOURCE_DIR / "素材/播报配音/配音清单.json").read_text())
    info = json.loads((SOURCE_DIR / "视频清单.json").read_text())
    scenes = {s["index"]: s for s in info["scenes"]}
    first, second = scenes[3], scenes[5]
    durations = [first["duration_s"], second["duration_s"]]
    total = sum(durations)
    camera_frames = sample_camera_frames()
    ptz_plate = Image.open(PTZ).convert("RGB")
    drone_plate = Image.open(DRONE).convert("RGB")

    def render(t):
        if t < durations[0]:
            local = t
            im = card_risk_scenes(local, durations[0], camera_frames, ptz_plate, drone_plate)
            fade = min(1.0, local / 0.38, (durations[0] - local) / 0.42)
        else:
            local = t - durations[0]
            im = card_workflow(local, durations[1])
            fade = min(1.0, local / 0.42, (durations[1] - local) / 0.35)
        if fade < 1:
            im = Image.blend(film.dark_base(), im, max(0, fade))
        return im

    silent = OUT / "多场景介绍片-无声.mp4"
    film.encode(silent, total, render)
    output = OUT / "船台公园多场景风险演示-复兴小智风格版.mp4"
    voice_scene = SOURCE_DIR / info["introduction"]["file"]
    audio_filter = (
        f"[1:a]atrim=start={first['start_s']}:duration={durations[0]},asetpts=PTS-STARTPTS[a0];"
        f"[1:a]atrim=start={second['start_s']}:duration={durations[1]},asetpts=PTS-STARTPTS[a1];"
        "[a0][a1]concat=n=2:v=0:a=1[aout]"
    )
    subprocess.run([
        film.FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(silent), "-i", str(voice_scene),
        "-filter_complex", audio_filter, "-map", "0:v:0", "-map", "[aout]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart",
        "-metadata", "title=复兴小智｜船台公园多场景感知与协同演示",
        "-metadata", "comment=沿用复兴小智系统介绍片视觉系统与普通话旁白；场景风险与标注为合成示例。",
        str(output),
    ], check=True)

    card_risk_scenes(6.0, durations[0], camera_frames, ptz_plate, drone_plate).save(
        OUT / "分镜预览/01-多视角风险线索.jpg", quality=94
    )
    card_workflow(6.4, durations[1]).save(OUT / "分镜预览/02-岗位协同闭环.jpg", quality=94)
    shutil.copy2(output, PUBLIC / "多场景风险演示-复兴小智风格版.mp4")
    shutil.copy2(OUT / "分镜预览/01-多视角风险线索.jpg", PUBLIC / "多场景风险演示-复兴小智风格封面.jpg")
    archive_low_quality_drafts()
    update_preview_page()
    update_manifest()
    print(f"生成完成：{output} ({total:.2f}s, {film.W}x{film.H}, {film.FPS}fps)")


if __name__ == "__main__":
    main()
