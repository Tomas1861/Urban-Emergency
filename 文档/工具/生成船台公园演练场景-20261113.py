#!/usr/bin/env python3
"""以船台公园实景照片为底图，调用 Gemini 生图接口生成多元感知页的演练场景。

密钥只从本机文件读取（默认 ~/.gemini_api_key，权限 600），不写入项目，不打印。

用法：
  python 生成船台公园演练场景-20261113.py --list            # 列出可用的生图模型
  python 生成船台公园演练场景-20261113.py <输出目录> [场景id…] [--model 名称]
"""
import base64, json, os, sys, time, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REF = os.path.join(ROOT, "文档/展示材料/船台公园真实场景视频-20261029/参考")  # 第三方参考图不放公开目录
AERIAL = os.path.join(REF, "船台公园-航拍实景裁切.jpg")
GROUND = os.path.join(REF, "船台公园-官方照片02.jpg")
API = "https://generativelanguage.googleapis.com/v1beta"

COMMON = (
    "参考图是上海复兴岛船台公园的真实照片。请生成一张写实的现场照片，"
    "必须保留参考图中的场地特征：船台、塔吊、红色钢结构、滨江岸线和地面铺装，"
    "不要换成别的公园。画面像真实设备拍摄，自然光，无任何文字、水印、标注框或界面元素。"
    "人物为普通游客或穿反光背心的工作人员，面部不清晰可辨。横幅 16:9。"
)

SCENES = [
    ("post-photo", GROUND, "巡查人员手机近距离拍摄：雨后地面排水口周围有浅积水和落叶，旁边步道湿滑反光，远处可见船台结构。"),
    ("uav-water", AERIAL, "无人机俯拍：阵雨刚停，公园主步道低洼处有两三片明显积水，倒映天空，少量游客绕行。"),
    ("cam-blocked", GROUND, "固定监控摄像头高位斜拍视角：一条疏散通道被几只堆放的纸箱和一辆手推车部分占用，行人侧身通过。"),
    ("cam-crowd", GROUND, "固定监控摄像头高位斜拍视角：公园入口处约三十名游客排队聚集，队伍延伸到步道上，两名穿反光背心的工作人员在引导。"),
    ("post-power", GROUND, "巡查人员手机近景：活动摊位旁一只临时配电箱和拖线盘放在潮湿地面上，电缆横过步道，没有盖板。"),
    ("post-facility", GROUND, "巡查人员手机近景：活动用的临时桁架和遮阳棚，立柱底部配重块，一名穿反光背心的人员正在检查连接处。"),
    ("post-drain", GROUND, "保洁人员手机近景：一个被落叶和泥沙部分堵住的线性排水沟盖板，旁边人行道有水渍，放着一块黄色防滑提示牌（牌面无字）。"),
]


def key():
    path = os.environ.get("GEMINI_KEY_FILE", os.path.expanduser("~/.gemini_api_key"))
    with open(path) as f:
        k = f.read().strip()
    if not k:
        sys.exit("密钥文件为空：" + path)
    return k


def call(url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
                                 headers={"x-goog-api-key": key(), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        msg = e.read().decode("utf-8", "replace")
        try:
            msg = json.loads(msg)["error"]["message"]
        except Exception:
            pass
        raise RuntimeError(f"HTTP {e.code}: {msg[:600]}")


def image_models():
    names = []
    for m in call(API + "/models?pageSize=200").get("models", []):
        n = m["name"].split("/")[-1]
        if "image" in n and "generateContent" in m.get("supportedGenerationMethods", []):
            names.append(n)
    return sorted(names)


def generate(model, ref, prompt):
    with open(ref, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    body = {"contents": [{"parts": [{"inline_data": {"mime_type": "image/jpeg", "data": b64}},
                                    {"text": COMMON + "\n场景：" + prompt}]}],
            "generationConfig": {"responseModalities": ["TEXT", "IMAGE"]}}
    out = call(f"{API}/models/{model}:generateContent", body)
    for c in out.get("candidates", []):
        for p in c.get("content", {}).get("parts", []):
            d = p.get("inlineData") or p.get("inline_data")
            if d:
                return base64.b64decode(d["data"]), d.get("mimeType") or d.get("mime_type") or "image/png"
    raise RuntimeError("未返回图片：" + json.dumps(out, ensure_ascii=False)[:400])


def main():
    args = sys.argv[1:]
    model = None
    if "--model" in args:
        i = args.index("--model"); model = args[i + 1]; del args[i:i + 2]
    if args and args[0] == "--list":
        print("\n".join(image_models())); return
    if not args:
        sys.exit(__doc__)
    outdir, wanted = args[0], set(args[1:])
    os.makedirs(outdir, exist_ok=True)
    if not model:
        ms = image_models()
        if not ms:
            sys.exit("该密钥下没有可用的生图模型")
        model = ms[-1]
    print("模型：", model)
    for sid, ref, prompt in SCENES:
        if wanted and sid not in wanted:
            continue
        try:
            data, mime = generate(model, ref, prompt)
        except RuntimeError as e:
            print(f"[失败] {sid}: {e}"); continue
        path = os.path.join(outdir, sid + (".jpg" if "jpeg" in mime else ".png"))
        with open(path, "wb") as f:
            f.write(data)
        print(f"[完成] {sid} -> {path} ({len(data)//1024} KB)")
        time.sleep(2)


if __name__ == "__main__":
    main()
