"""REJECTED first pass: low-quality procedural PTZ and drone clip draft.

The user rejected this version because its simple still-image pan and graphic
overlays fell far below the Fuxing XiaoZhi introduction film. Preserve it for
history only; the replacement is
``重制船台公园多场景风险介绍片-20261030.py``.
"""
from __future__ import annotations

import math
import json
import shutil
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "文档/展示材料/船台公园真实场景视频-20261029/生成视频"
PUBLIC = ROOT / "代码/frontend/public/videos/slipway-review"
SCENES = ROOT / "文档/展示材料/船台公园真实场景视频-20261029/首帧"
PTZ_PLATE = SCENES / "地面作业区-人员越界-强化首帧.png"
DRONE_PLATE = SCENES / "船台区域-航拍聚集.png"
FIXED_CLIP = OUT / "复兴岛船台公园_固定摄像头_功能展示_模拟标注.mp4"
W, H, FPS, DURATION = 1280, 720, 24, 8
FONT_PATH = "/System/Library/Fonts/STHeiti Medium.ttc"

sys.path.insert(0, "/private/tmp/fuxing-video-deps")
try:
    import imageio_ffmpeg

    FFMPEG = shutil.which("ffmpeg") or imageio_ffmpeg.get_ffmpeg_exe()
except ImportError as exc:
    raise SystemExit("缺少 imageio-ffmpeg；请使用项目视频生成环境") from exc


@lru_cache(maxsize=30)
def font(size: int):
    return ImageFont.truetype(FONT_PATH, size, index=1)


def ease(value: float) -> float:
    value = max(0.0, min(1.0, value))
    return value * value * (3 - 2 * value)


def fit_motion(source: Image.Image, t: float, kind: str):
    progress = ease(t / DURATION)
    if kind == "ptz":
        zoom = 1.18 + 0.09 * progress
        cx = 850 + 145 * progress
        cy = 570 + 115 * progress
    else:
        zoom = 1.015 + 0.075 * progress
        cx = source.width * (0.49 + 0.015 * progress)
        cy = source.height * (0.54 + 0.025 * progress)

    crop_w, crop_h = source.width / zoom, source.height / zoom
    cx = max(crop_w / 2, min(source.width - crop_w / 2, cx))
    cy = max(crop_h / 2, min(source.height - crop_h / 2, cy))
    left, top = cx - crop_w / 2, cy - crop_h / 2
    image = source.crop((left, top, left + crop_w, top + crop_h)).resize(
        (W, H), Image.Resampling.LANCZOS
    )

    def project(point):
        x, y = point
        return ((x - left) * W / crop_w, (y - top) * H / crop_h)

    return image, project


def rounded(draw, box, fill, outline=None, radius=8, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def add_bands(image: Image.Image, cam_id: str, title: str, t: float, caption: str):
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    d.rectangle((0, 0, W, 82), fill=(4, 16, 27, 218))
    d.rectangle((0, H - 70, W, H), fill=(4, 16, 27, 224))
    image = Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")
    d = ImageDraw.Draw(image)
    d.text((28, 17), title, font=font(28), fill="#f1f7f8")
    d.text((30, 52), cam_id, font=font(15), fill="#9debd8")
    d.text((W - 28, 22), "合成场景 · 模拟标注", font=font(19), fill="#f1c783", anchor="ra")
    d.text((W - 28, 53), f"SIM 00:00:{int(t):02}:{int((t % 1) * FPS):02}",
           font=font(15), fill="#d8e7ea", anchor="ra")
    d.text((30, H - 55), caption, font=font(22), fill="#a4eddb")
    d.text((W - 28, H - 53), "非实时画面 · 非算法结果", font=font(14), fill="#9db1bb", anchor="ra")
    return image


def draw_brackets(draw, box, color, width=3):
    x1, y1, x2, y2 = [int(v) for v in box]
    length = max(13, min(25, int(min(x2 - x1, y2 - y1) * 0.18)))
    draw.line([(x1, y1 + length), (x1, y1), (x1 + length, y1)], fill=color, width=width)
    draw.line([(x2 - length, y1), (x2, y1), (x2, y1 + length)], fill=color, width=width)
    draw.line([(x1, y2 - length), (x1, y2), (x1 + length, y2)], fill=color, width=width)
    draw.line([(x2 - length, y2), (x2, y2), (x2, y2 - length)], fill=color, width=width)


def dashed_line(draw, points, fill, width=2, dash=11, gap=8):
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        distance = math.dist((x1, y1), (x2, y2))
        if distance == 0:
            continue
        ux, uy = (x2 - x1) / distance, (y2 - y1) / distance
        pos = 0.0
        while pos < distance:
            end = min(distance, pos + dash)
            draw.line((x1 + ux * pos, y1 + uy * pos,
                       x1 + ux * end, y1 + uy * end), fill=fill, width=width)
            pos += dash + gap


def partial_path(points, fraction):
    lengths = [math.dist(a, b) for a, b in zip(points, points[1:])]
    total = sum(lengths)
    remaining = total * max(0.0, min(1.0, fraction))
    out = [points[0]]
    for (a, b), length in zip(zip(points, points[1:]), lengths):
        if remaining >= length:
            out.append(b)
            remaining -= length
            continue
        if length:
            f = remaining / length
            out.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
        break
    return out


def ptz_frame(source: Image.Image, t: float):
    image, project = fit_motion(source, t, "ptz")
    draw = ImageDraw.Draw(image)

    # Boundary and trajectory are deliberate motion-graphics layers over a
    # generated scene plate, not detections from footage.
    boundary = [project((850, 775)), project((1450, 775))]
    dashed_line(draw, boundary, "#e8be70", 2, 13, 8)
    bx1, by1 = project((1208, 690))
    bx2, by2 = project((1330, 936))
    box = (bx1, by1, bx2, by2)
    path_world = [(1035, 620), (1112, 675), (1170, 730), (1234, 790), (1270, 824)]
    path = [project(p) for p in partial_path(path_world, ease((t - 1.0) / 4.2))]
    if len(path) > 1:
        draw.line(path, fill="#ff7373", width=3, joint="curve")
        px, py = path[-1]
        draw.ellipse((px - 6, py - 6, px + 6, py + 6), fill="#ff7676", outline="#fff1ec", width=1)

    if t >= 1.2:
        draw_brackets(draw, box, "#ff6969", 3)
        rounded(draw, (max(92, bx1 - 80), max(91, by1 - 35), min(W - 20, bx1 + 228), max(124, by1 - 4)),
                "#3d2026", "#e76666", 6, 1)
        draw.text((max(101, bx1 - 71), max(94, by1 - 31)),
                  "人员越界轨迹 · SIM-P03", font=font(16), fill="#ff9b9b")
    if t > 3.4:
        rounded(draw, (W - 319, 99, W - 24, 143), "#492b2b", "#d86565", 8, 1)
        draw.text((W - 171, 121), "越界示例 · 转交值守核查", font=font(17),
                  fill="#ffd5d1", anchor="mm")
    draw.text((max(32, boundary[0][0]), min(H - 88, boundary[0][1] - 10)),
              "限制区域边界 · 示例", font=font(14), fill="#f3d08f")

    if t < 2.2:
        caption = "PTZ镜头转向作业区，查看人员与限制区域关系"
    elif t < 4.8:
        caption = "红色轨迹演示越界路径；位置、权限边界仍需现场核实"
    else:
        caption = "告警线索转交值守岗位，由人员核对画面和处置要求"
    return add_bands(image, "SIM-C03 · PTZ巡检示例机位", "人员越界 · PTZ巡查", t, caption)


def drone_frame(source: Image.Image, t: float):
    image, project = fit_motion(source, t, "drone")
    draw = ImageDraw.Draw(image)
    rect_world = (595, 777, 779, 876)
    x1, y1 = project((rect_world[0], rect_world[1]))
    x2, y2 = project((rect_world[2], rect_world[3]))
    box = (x1, y1, x2, y2)

    # Twelve abstract points converge into the example cluster to illustrate
    # a changing overlay. They are not people detections or a real headcount.
    progress = ease((t - 0.8) / 5.2)
    starts = []
    ends = []
    for i in range(12):
        angle = i * 2.399963
        radius_x = (x2 - x1) * (0.85 + (i % 3) * 0.17)
        radius_y = (y2 - y1) * (0.72 + (i % 4) * 0.13)
        starts.append(((x1 + x2) / 2 + math.cos(angle) * radius_x,
                       (y1 + y2) / 2 + math.sin(angle) * radius_y))
        u = 0.12 + ((i * 37) % 73) / 100
        v = 0.18 + ((i * 29) % 59) / 100
        ends.append((x1 + (x2 - x1) * u, y1 + (y2 - y1) * v))
    for i, (start, end) in enumerate(zip(starts, ends)):
        f = max(0.0, min(1.0, progress * 1.22 - i * 0.013))
        now = (start[0] + (end[0] - start[0]) * f,
               start[1] + (end[1] - start[1]) * f)
        if f > 0.06:
            draw.line((start[0], start[1], now[0], now[1]), fill="#3cb8cb", width=1)
        r = 3.4 if f > 0.2 else 2.3
        draw.ellipse((now[0] - r, now[1] - r, now[0] + r, now[1] + r),
                     fill="#9bebf5", outline="#1b6574", width=1)

    draw_brackets(draw, box, "#63d9ed", 3)
    rounded(draw, (max(20, x1 - 8), max(92, y1 - 39), min(W - 20, x1 + 265), max(127, y1 - 6)),
            "#123b47", "#5fc8d7", 6, 1)
    draw.text((max(29, x1 + 1), max(96, y1 - 35)), "聚集线索 · 示例人数 12*",
              font=font(16), fill="#a9f4fb")

    uav_path = [(82, 465), (364, 360), (661, 312), (969, 271), (1190, 236)]
    visible_path = uav_path[:]
    dashed_line(draw, visible_path, "#9bdde4", 2, 10, 8)
    dot_progress = ease(t / DURATION) * (len(uav_path) - 1)
    i = min(len(uav_path) - 2, int(dot_progress))
    f = dot_progress - i
    px = uav_path[i][0] * (1 - f) + uav_path[i + 1][0] * f
    py = uav_path[i][1] * (1 - f) + uav_path[i + 1][1] * f
    draw.ellipse((px - 7, py - 7, px + 7, py + 7), fill="#b7f5ed", outline="#174b57", width=2)

    rounded(draw, (W - 279, 99, W - 24, 159), "#103541", "#387985", 8, 1)
    draw.text((W - 151, 117), "巡查覆盖", font=font(14), fill="#a7c9d0", anchor="mm")
    draw.text((W - 151, 142), "园区 / 船台 / 岸线", font=font(17), fill="#e4f1f2", anchor="mm")
    if t < 2.2:
        caption = "航拍镜头沿预设航线观察园区和岸线空间"
    elif t < 5.2:
        caption = "青色点位汇入聚集框，仅示范信息呈现方式"
    else:
        caption = "实际人数与风险阈值须由真实画面和规则复核"
    result = add_bands(image, "SIM-D02 · 航拍示例机位", "人群聚集 · 无人机巡查", t, caption)
    ImageDraw.Draw(result).text((W - 28, H - 28), "*12为动效占位，不是检测统计",
                                font=font(12), fill="#9db1bb", anchor="ra")
    return result


def encode(path: Path, render):
    path.parent.mkdir(parents=True, exist_ok=True)
    log = path.with_suffix(".encode.log")
    command = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
               "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", f"{W}x{H}",
               "-framerate", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
               "-preset", "fast", "-crf", "21", "-threads", "4", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", str(path)]
    with log.open("wb") as error_file:
        process = subprocess.Popen(command, stdin=subprocess.PIPE, stderr=error_file)
        try:
            for frame in range(DURATION * FPS):
                process.stdin.write(render(frame / FPS).tobytes())
                if frame % (FPS * 2) == 0:
                    print(f"{path.name}: {frame / FPS:.0f}/{DURATION}s", flush=True)
        finally:
            process.stdin.close()
        code = process.wait()
    if code:
        raise RuntimeError(log.read_text(errors="replace"))


def update_preview_page():
    path = PUBLIC / "index.html"
    content = path.read_text()

    def replace(old, new):
        nonlocal content
        if new in content:
            return
        if old in content:
            content = content.replace(old, new, 1)
        else:
            raise RuntimeError(f"预览页结构与预期不符，未找到片段：{old[:90]}")

    replace(
        "<div class=\"status\"><b>当前：已生成1条10秒固定摄像头功能展示片，包含安全帽与通道占用。</b><br>PTZ越界与无人机聚集镜头仍为静态方案；本样片由Gemini生成，人物动作与检测HUD均为模拟内容，不是现场录像或真实算法输出。</div>",
        "<div class=\"status\"><b>当前：已整理3类动态演示——固定摄像头安全帽/占道、PTZ人员越界、无人机聚集。</b><br>后两条按系统介绍片的本地逐帧合成方式制作：真实场地仅作构图参考，底图、轨迹与HUD为合成示例，不是实拍或真实识别结果。</div>"
    )
    replace(
        "场景构图参考复兴岛船台公园公开实景。首帧、人物、搬运动作及风险情节为合成情景；识别框由本地后期添加并注明为模拟。当前动态片覆盖安全帽佩戴差异与临时堆放占道；PTZ越界与无人机聚集仍待动态片。",
        "制作方式沿用复兴小智介绍片：场景底图、逐帧运镜、轨迹与信息层合成，再以FFmpeg编码。固定摄像头片由视频生成模型制作；PTZ与无人机片由本地程序合成镜头动效。所有风险与标注均为合成演示，非实时识别。"
    )
    replace(
        "<a href=\"#generated-video\">摄像头动态样片</a>",
        "<a href=\"#multi-scene-video\">多场景合辑</a><a href=\"#intrusion\">PTZ越界动态</a><a href=\"#crowd\">无人机聚集动态</a><a href=\"#generated-video\">摄像头动态样片</a>"
    )
    replace(
        "真实场景先固定，<br>风险镜头再生成",
        "以船台公园实景为参考，<br>演示多类风险线索"
    )
    replace(
        "<article id=\"generated-video\">",
        "<article id=\"multi-scene-video\"><h2>多场景风险示例合辑 <small>约26秒 · 固定摄像头 + PTZ + 无人机</small></h2><video class=\"video\" controls playsinline preload=\"metadata\" poster=\"多场景风险演示-封面.jpg\"><source src=\"多场景风险演示-程序合成版.mp4\" type=\"video/mp4\">当前浏览器不支持MP4播放。</video><p>依次展示安全帽与通道占用、人员越界轨迹示例、无人机聚集点位示例。后两段为静态场景底图上的程序运镜和运动图形，不模拟真实人体动作；数量与轨迹是教学演示占位。</p><a href=\"多场景风险演示-程序合成版.mp4\" download>下载多场景合辑</a></article><article id=\"generated-video\">"
    )
    replace(
        "<h2>人员越界 <small>Restricted-zone entry · 静态分镜</small></h2>",
        "<h2>人员越界 <small>Restricted-zone entry · 程序合成动效</small></h2><video class=\"video\" controls playsinline preload=\"metadata\" poster=\"PTZ人员越界-程序合成封面.jpg\"><source src=\"PTZ-人员越界-程序合成动效.mp4\" type=\"video/mp4\">当前浏览器不支持MP4播放。</video><p>按介绍片的逐帧动画方式，在场地参考首帧上加入PTZ运镜、限制线、轨迹进度与模拟目标框；没有真实行人越界录像或视觉模型输出。</p>"
    )
    replace(
        "<h2>人群聚集 <small>Crowd gathering</small></h2>",
        "<h2>人群聚集 <small>Crowd gathering · 程序合成动效</small></h2><video class=\"video\" controls playsinline preload=\"metadata\" poster=\"无人机聚集-程序合成封面.jpg\"><source src=\"无人机聚集-程序合成动效.mp4\" type=\"video/mp4\">当前浏览器不支持MP4播放。</video><p>按介绍片的逐帧动画方式，对航拍场景参考图做缓慢推镜，并合成聚集点位、示例人数和航线图层；不是无人机实拍，也没有实际人数统计。</p>"
    )
    replace(
        "当前仅为静态分镜。两次动态生成都没有清楚表现跨越围栏，均未采用；因此这里不展示动态追踪轨迹或实际识别结论。",
        "新增片段以程序动画展示越界轨迹和目标框。场地参考图中的人物为合成示例，轨迹不代表真实跨栏动作或实际识别结论。"
    )
    replace(
        "<td>两次生成均未表现清晰越界，未采用</td>",
        "<td>本地程序合成轨迹动效；非实拍/非识别结果</td>"
    )
    replace(
        "<tr><td>D02</td><td>Drone inspection</td><td>人群聚集 / Crowd gathering</td><td>空地巡查 · 6秒</td><td>视频待生成</td></tr>",
        "<tr><td>D02</td><td>Drone inspection</td><td>人群聚集 / Crowd gathering</td><td>空地巡查 · 8秒</td><td>程序合成运镜片已完成</td></tr>"
    )
    replace(
        "<tr><td>D01</td><td>Drone establishing</td><td>场地核对 / Site context</td><td>空地巡查 · 8秒</td><td>视频待生成</td></tr>",
        "<tr><td>D01</td><td>Drone establishing</td><td>场地核对 / Site context</td><td>与D02共用8秒航拍动效</td><td>由D02镜头开场呈现场地上下文</td></tr>"
    )
    replace(
        "后续动态镜头仍待生成",
        "制作方式与能力边界"
    )
    replace(
        "本样片验证了固定机位下的人员动作连续性和后期HUD可读性。它的活动人物与箱体由生成模型合成，背景细节也可能偏离现场，不能据此证明真实摄像机接入或真实算法识别。人员越界与无人机人群聚集仍需补做动态片段。",
        "介绍片中的框架、流程、字幕和运镜由Pillow逐帧合成并经FFmpeg编码；本次复用该管线制作PTZ与航拍说明镜头。场地底图为合成参考图，程序只生成相机运动和图形动效，没有识别模型、实时设备、真实越界动作或真实人群计数。固定摄像头片仍是独立的视频生成素材，不能与本地程序动效混称为现场实拍。"
    )
    replace(
        "2026.10.30 · 固定摄像头片段由Gemini网页“制作视频”生成；具体模型版本在页面中未显示。识别框与分数为本地后期模拟。当前仅更新本地项目文件，未更新公网服务器。",
        "2026.10.30 · PTZ/航拍动效由本地Pillow逐帧绘制、FFmpeg编码；场地图片、人物、轨迹、人数与检测框均为合成示例。固定摄像头片为视频生成模型素材。本轮仅更新本地文件，未更新公网服务器。"
    )
    path.write_text(content)


def update_shot_manifest():
    path = PUBLIC / "制作清单与镜头提示词.json"
    data = json.loads(path.read_text())
    data["status"] = "one_video_generation_clip_plus_two_local_procedural_motion_graphics_clips"
    data["browser_attempt"] = (
        "Gemini produced two PTZ attempts; both were rejected because no clear boundary crossing appeared. "
        "No drone prompt was submitted. This update reuses the Fuxing XiaoZhi intro-film local Pillow/FFmpeg "
        "workflow for two explicitly synthetic motion-graphics clips; it does not make them real camera footage."
    )
    data["procedural_render"] = {
        "method": "Pillow scene plates + per-frame crop/pan/zoom + trajectory/HUD animation + FFmpeg H.264 encoding",
        "external_video_generation_used_this_round": False,
        "real_camera_or_drone_footage": False,
        "vision_model_running": False,
        "resolution": [W, H],
        "fps": FPS,
        "clip_duration_s": DURATION,
        "clips": [
            "PTZ-人员越界-程序合成动效.mp4",
            "无人机聚集-程序合成动效.mp4",
            "多场景风险演示-程序合成版.mp4",
        ],
        "note": "场地参考图、人物、轨迹与点位均为合成示例；12仅为动效占位，不是识别统计。",
    }
    for shot in data.get("shots", []):
        if shot.get("id") == "C03":
            shot["status"] = "procedural_motion_graphics_generated__not_real_person_motion_or_detection"
            shot["output"] = "PTZ-人员越界-程序合成动效.mp4"
            shot["trim_s"] = DURATION
        elif shot.get("id") == "D02":
            shot["status"] = "procedural_motion_graphics_generated__not_drone_footage_or_detection"
            shot["output"] = "无人机聚集-程序合成动效.mp4"
            shot["trim_s"] = DURATION
        elif shot.get("id") == "D01":
            shot["status"] = "context_established_at_start_of_D02_procedural_clip"
            shot["output"] = "无人机聚集-程序合成动效.mp4"
    for case in data.get("cases", []):
        if case.get("id") == "intrusion":
            case["note"] = "程序合成轨迹动效叠加于静态场地参考图，不代表真实跨栏动作或系统识别结果。"
        elif case.get("id") == "crowd":
            case["note"] = "场景为航拍参考合成图；12为逐帧点位动画占位，不代表实际人数或模型计数。"
    data["comparison"] = {
        "A": "整段提示词生成：未执行",
        "B": "固定摄像头为视频生成模型素材；PTZ与无人机为本地逐帧动效，不是同类运动素材",
        "quality_winner": "不作真实性优劣比较；需要真实运动时，须使用已授权的船台公园现场动态素材。",
    }
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def main():
    for path in [PTZ_PLATE, DRONE_PLATE, FIXED_CLIP]:
        if not path.exists():
            raise SystemExit(f"素材不存在：{path}")
    OUT.mkdir(parents=True, exist_ok=True)
    PUBLIC.mkdir(parents=True, exist_ok=True)
    ptz_source = Image.open(PTZ_PLATE).convert("RGB")
    drone_source = Image.open(DRONE_PLATE).convert("RGB")

    outputs = [
        ("PTZ-人员越界-程序合成动效.mp4", lambda t: ptz_frame(ptz_source, t),
         "PTZ人员越界-程序合成封面.jpg", lambda t: ptz_frame(ptz_source, t)),
        ("无人机聚集-程序合成动效.mp4", lambda t: drone_frame(drone_source, t),
         "无人机聚集-程序合成封面.jpg", lambda t: drone_frame(drone_source, t)),
    ]
    for name, render, poster_name, poster_render in outputs:
        out = OUT / name
        encode(out, render)
        poster_render(5.0).save(OUT / poster_name, quality=92)
        shutil.copy2(out, PUBLIC / name)
        shutil.copy2(OUT / poster_name, PUBLIC / poster_name)

    montage = Image.new("RGB", (1280, 720), "#071621")
    tiles = [
        Image.open(OUT / "成片预览帧-4秒.jpg").convert("RGB"),
        ptz_frame(ptz_source, 5.0),
        drone_frame(drone_source, 5.0),
    ]
    montage.paste(ImageOps.fit(tiles[0], (640, 360), method=Image.Resampling.LANCZOS), (0, 0))
    montage.paste(ImageOps.fit(tiles[1], (640, 360), method=Image.Resampling.LANCZOS), (640, 0))
    montage.paste(ImageOps.fit(tiles[2], (640, 360), method=Image.Resampling.LANCZOS), (0, 360))
    poster_draw = ImageDraw.Draw(montage)
    poster_draw.rectangle((640, 360, 1279, 719), fill="#0d2937", outline="#365665", width=2)
    poster_draw.text((685, 426), "复兴小智 · 多场景感知演示", font=font(30), fill="#e9f5f6")
    poster_draw.text((685, 491), "固定摄像头   PTZ巡查   无人机巡查", font=font(20), fill="#a4eddb")
    poster_draw.text((685, 545), "安全帽 / 通道占用 / 人员越界 / 人群聚集", font=font(17), fill="#d1e0e4")
    poster_draw.text((685, 610), "程序动画 · 合成场景 · 模拟标注", font=font(18), fill="#f1c783")
    poster_draw.text((685, 655), "非实时设备画面，非算法识别结果", font=font(15), fill="#9db1bb")
    cover = OUT / "多场景风险演示-封面.jpg"
    montage.save(cover, quality=93)
    shutil.copy2(cover, PUBLIC / cover.name)

    montage_video = OUT / "多场景风险演示-程序合成版.mp4"
    concat_log = OUT / "多场景合辑.encode.log"
    cmd = [
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(FIXED_CLIP), "-i", str(OUT / outputs[0][0]), "-i", str(OUT / outputs[1][0]),
        "-filter_complex",
        "[0:v]fps=24,scale=1280:720:flags=lanczos,setsar=1[v0];"
        "[1:v]fps=24,scale=1280:720:flags=lanczos,setsar=1[v1];"
        "[2:v]fps=24,scale=1280:720:flags=lanczos,setsar=1[v2];"
        "[v0][v1][v2]concat=n=3:v=1:a=0[v]",
        "-map", "[v]", "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "21",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(montage_video),
    ]
    with concat_log.open("wb") as error_file:
        subprocess.run(cmd, check=True, stderr=error_file)
    shutil.copy2(montage_video, PUBLIC / montage_video.name)

    update_preview_page()
    update_shot_manifest()
    print("完成：PTZ人员越界、无人机聚集程序合成动效各8秒；多场景合辑约26秒。")
    print(f"输出目录：{OUT}")
    print(f"预览页：{PUBLIC / 'index.html'}")


if __name__ == "__main__":
    raise SystemExit("该简易动效初稿已被拒收；请使用重制船台公园多场景风险介绍片-20261030.py。")
