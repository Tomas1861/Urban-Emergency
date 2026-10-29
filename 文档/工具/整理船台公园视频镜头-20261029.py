"""Package location references, synthetic first frames and deterministic HUD drafts.

This script creates a review page, never pretends to generate a moving video.
"""
import hashlib
import html
import json
import shutil
from pathlib import Path

from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'文档/展示材料/船台公园真实场景视频-20261029'
PUBLIC=ROOT/'代码/frontend/public/videos/slipway-review'
PUBLIC.mkdir(exist_ok=True)

COMMON='''Fuxing Island Slipway Park, Shanghai, the exact verified location in the supplied first frame. Preserve the actual crane geometry, ladder, slipways, paved paths, warehouses, shoreline and background relationships. Do not replace the location with a generic industrial park. Do not invent dry-dock basins where the reference only shows slipways. Daylight, clear visibility, neutral surveillance-camera realism, mild compression and lens distortion; no cinematic grade, science-fiction or cartoon look. All people must be synthetic or anonymous rear/distant views. All risks are fictional safety-training scenarios. Produce one physically continuous shot with actual changing body positions, leaves, smoke/flames or flight parallax as appropriate; never a still-image pan or digital zoom masquerading as motion. Do not generate text, boxes, tracking IDs, scores or HUD: add those later as a separate accurate layer. Do not change historic structures or show actual park damage.'''

SHOTS=[
 dict(id='C01',camera='Fixed CCTV',film='地面感知',trim_s=8,frame='地面作业区-安全帽与堆放.png',risk='安全帽 / Helmet',action='A locked fixed camera observes two high-visibility maintenance workers inside a clearly delimited temporary work area. One wears a yellow helmet; the other does not. They make small natural working movements. Visitors outside the work area are not required to wear helmets. Keep head positions clear and anatomically stable.'),
 dict(id='C02',camera='Fixed CCTV',film='地面感知',trim_s=6,frame='地面作业区-安全帽与堆放.png',risk='违规堆放 / Walkway obstruction',action='Keep the fixed viewpoint. A worker moves a small carton at the materials staging edge; pallets and cartons partly encroach onto the designated pedestrian clearance. Keep the remainder of the walkway and temporary barriers visible. Do not label ordinary public artwork or the historic cranes as stacked materials.'),
 dict(id='C03',camera='PTZ patrol',film='地面感知',trim_s=6,frame='地面作业区-人员越界.png',risk='人员闯入 / Restricted-zone intrusion',action='An anonymous adult walks through the right-side gap in a temporary maintenance barrier into the marked work zone. Use a slow, restrained PTZ turn to keep the person in frame. The trajectory must cross the actual visible zone boundary; no jumping, teleportation or arbitrary red boxes on normal visitors.'),
 dict(id='D01',camera='Drone establishing',film='空地巡查',trim_s=8,frame='船台区域-航拍聚集.png',risk='场地核对 / Site context',action='A short physically plausible lateral drone translation reveals the existing slipway and crane relationships against the Huangpu River. Foreground and background must exhibit different parallax. Existing cranes remain rigid and stationary; the camera does not pass through structures. Do not add a risk box simply to fill the shot.'),
 dict(id='D02',camera='Drone inspection',film='空地巡查',trim_s=6,frame='船台区域-航拍聚集.png',risk='人群聚集 / Crowd gathering',action='Maintain a stable low-motion oblique drone view. The small synthetic group in the open paved area shifts naturally, with distinct non-duplicated bodies and no identifiable faces. Make the cluster visually separable from background structures. A crowd label and count will be added only after the visible people are manually checked; do not infer a dangerous density from the count alone.'),
 dict(id='H01',camera='Handheld inspection',film='空地巡查',trim_s=6,frame='地面作业区-异常火源.png',risk='异常火源 / Abnormal fire source',action='A handheld inspector records the localized smouldering carton from a safe separation, with slight natural hand motion. A small orange flame changes shape and a thin irregular grey smoke plume rises and disperses. Keep the real crane and background layout intact. No explosion, injuries, widespread fire or damage to historic structures.'),
]

CASES=[
 dict(id='helmet',title='安全帽',en='Helmet compliance',frame='地面作业区-安全帽与堆放.png',camera='SIM-C01',size=[1536,1024],color='#4dd68a',boxes=[[490,594,650,950,'安全帽 / Helmet · SIM-P01 · DEMO 0.97','#4dd68a'],[773,591,898,950,'未戴安全帽 / No helmet · SIM-P02 · DEMO 0.94','#ff6969']],note='只对临时检修作业区内的两名作业人员演示PPE判断，普通游客不标为违规。'),
 dict(id='stack',title='违规堆放',en='Walkway obstruction',frame='地面作业区-安全帽与堆放.png',camera='SIM-C02',size=[1536,1024],color='#f1bd59',polygon=[[316,750],[718,700],[1073,781],[1004,949],[331,946]],note='多边形仅为首帧标注草稿；成片需核定通道边界和材料实际占用，不能框住雕塑或吊机。'),
 dict(id='intrusion',title='人员闯入',en='Restricted-zone intrusion',frame='地面作业区-人员越界.png',camera='SIM-C03',size=[1536,1024],color='#ff6969',boxes=[[1067,624,1201,950,'人员闯入 / Intrusion · SIM-P03 · DEMO 0.93','#ff6969']],trail=[[1341,991],[1290,975],[1244,956],[1193,938],[1143,924]],note='轨迹是越界方向的设计草稿，不是实际追踪结果；视频生成后按真实身体位置与边界逐帧重标。'),
 dict(id='fire',title='异常火源',en='Abnormal fire source',frame='地面作业区-异常火源.png',camera='SIM-H01',size=[1536,1024],color='#ff6969',boxes=[[600,495,753,948,'烟雾 / Smoke · SIM-F01 · DEMO 0.91','#ff6969'],[645,825,737,908,'火焰 / Flame · DEMO 0.95','#ff6969']],alert='异常火源 / ABNORMAL FIRE SOURCE · 演练',note='纸箱火源及烟雾均为合成演练内容，不是园区实际事故；标注范围要随真实生成的烟火形态调整。'),
 dict(id='crowd',title='人群聚集',en='Crowd gathering',frame='船台区域-航拍聚集.png',camera='SIM-D02',size=[1672,941],color='#65d9ee',boxes=[[595,777,779,876,'聚集线索 / Gathering · SIM-G01 · Count 12*','#65d9ee']],note='*12为界面数量占位示例，并非检测统计。成片须逐帧核对人数；低分辨率航拍不做安全帽判断。'),
]

def render_overlay(c):
    w,h=c['size'];parts=[]
    for j,(x1,y1,x2,y2,label,color) in enumerate(c.get('boxes',[])):
        d=min(22,(x2-x1)/4)
        parts.append(f'<rect x="{x1}" y="{y1}" width="{x2-x1}" height="{y2-y1}" fill="{color}" fill-opacity=".04" stroke="{color}" stroke-width="1.5"/>')
        path=f'M{x1+d} {y1}H{x1}V{y1+d} M{x2-d} {y1}H{x2}V{y1+d} M{x1} {y2-d}V{y2}H{x1+d} M{x2} {y2-d}V{y2}H{x2-d}'
        parts.append(f'<path d="{path}" stroke="{color}" fill="none" stroke-width="3"/>')
        parts.append(f'<text x="{min(max(20,x1-30),w-670)}" y="{max(100,y1-14-j*32)}" fill="{color}" font-size="20">{html.escape(label)}</text>')
    if 'polygon' in c:
        pts=' '.join(f'{x},{y}' for x,y in c['polygon'])
        parts.append(f'<polygon points="{pts}" fill="#f1bd59" fill-opacity=".14" stroke="#f1bd59" stroke-width="2"/>')
        parts.append('<text x="305" y="680" fill="#f1bd59" font-size="22">违规堆放 / Obstruction · SIM-O01 · DEMO 0.92</text>')
    if 'trail' in c:
        pts=' '.join(f'{x},{y}' for x,y in c['trail']);parts.append(f'<polyline points="{pts}" fill="none" stroke="#ff6969" stroke-width="3" stroke-dasharray="10 6"/>')
    if c.get('alert'):
        parts.append(f'<rect x="30" y="105" width="690" height="45" fill="#761e28" fill-opacity=".9"/><text x="47" y="135" fill="#fff" font-size="23">{html.escape(c["alert"])}</text>')
    return f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{c["title"]}静态预设标注">'+''.join(parts)+'</svg>'

def main():
    for s in SHOTS:s.update(native_request_s=8,status='first_frame_ready_video_not_generated',prompt=COMMON+'\n\nShot: '+s['action'])
    sources=[dict(title='上海市规划资源局：在复兴岛船台公园赴一场塔吊下的聚会',date='2025-10-04',url='https://ghzyj.sh.gov.cn/tpxw/20251013/80218cdb29af4960926c98bf44b6edd6.html',local='参考/船台公园-官方照片02.jpg',role='地面位置和吊机几何参考，原图人物不是成片人物'),dict(title='上海市政府视频：2025上海城市空间艺术季下月开幕，复兴岛船台公园将正式亮相',date='2025-08-28',url='https://service.shanghai.gov.cn/SHVideoJyh/newvideoshow.aspx?id=866ECC477E182EE8',local='参考/船台公园-航拍参考18秒.jpg',role='18秒真实航拍参考；报道内另有方案效果图，不得当实拍使用')]
    for source in sources:source['sha256']=hashlib.sha256((OUT/source['local']).read_bytes()).hexdigest()
    manifest=dict(date='2026-10-29',location='复兴岛船台公园 / Fuxing Island Slipway Park, Shanghai',status='first_frames_and_HUD_drafts_ready__videos_not_generated',video_generation_calls=0,sora_api=dict(status='retired',shutdown_date='2026-09-24',source='https://developers.openai.com/api/docs/deprecations'),browser_attempt='Sora navigation timed out; existing video-page access timed out; native Chrome actions interrupted by concurrent user activity',synthetic_first_frames=4,not_actual_incidents=True,algorithm_running=False,confidence_scores='illustrative preset values, not measured',location_coordinates='not invented; place-name positioning only until verified camera coordinates exist',sources=sources,shots=SHOTS,cases=CASES,comparison=dict(A='用户整段提示词直接生成：尚未执行',B='真实参考帧约束、分镜生成、后期标注：首帧已完成，动态生成待执行',quality_winner='尚不能判断；未取得两组动态成片'))
    (OUT/'制作清单与镜头提示词.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
    cards=[]
    for c in CASES:
        cards.append(f'<article id="{c["id"]}"><h2>{c["title"]} <small>{c["en"]}</small></h2><div class="frame" style="aspect-ratio:{c["size"][0]}/{c["size"][1]}"><img src="首帧/{c["frame"]}" alt="{c["title"]}合成首帧"/>{render_overlay(c)}<div class="top">SIM 2026-10-29 10:00:00 CST · {c["camera"]}<span>复兴岛船台公园 · 演练机位</span></div><div class="bottom">静态首帧 · 风险为合成演练 · 框线 / 置信度为预设示例</div></div><p>{c["note"]}</p></article>')
    rows=''.join(f'<tr><td>{s["id"]}</td><td>{s["camera"]}</td><td>{s["risk"]}</td><td>{s["film"]} · {s["trim_s"]}秒</td><td>视频待生成</td></tr>' for s in SHOTS)
    refs=''.join(f'<figure><img src="{s["local"]}" alt="官方场景参考"/><figcaption><a href="{s["url"]}" target="_blank" rel="noopener noreferrer">{s["title"]}</a> · {s["date"]}<p>{s["role"]}</p></figcaption></figure>' for s in sources)
    body='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>船台公园 · 真实场景与风险镜头确认</title><style>*{box-sizing:border-box}body{margin:0;background:#0b151c;color:#e3edef;font:15px/1.75 -apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif}main{max-width:1280px;margin:auto;padding:36px 24px}h1{font-size:34px;line-height:1.4}h2{font-size:23px;margin:28px 0 12px}small{font-size:13px;color:#91afb9;font-weight:400}a{color:#92dacb;text-underline-offset:4px}nav{display:flex;gap:16px;flex-wrap:wrap;margin:20px 0}.status{padding:16px 20px;border-left:3px solid #ddb96d;background:#26302f;color:#f1dcab}.frame{position:relative;overflow:hidden;background:#000;border:1px solid #40545d}.frame img,.frame svg{position:absolute;inset:0;width:100%;height:100%}.frame svg{font-family:-apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif;pointer-events:none}.top,.bottom{position:absolute;left:0;right:0;color:white;background:#07121bd4;padding:6px 14px;font-size:11px}.top{top:0}.top span{float:right}.bottom{bottom:0}article{margin:22px 0 38px}p{color:#a9bdc5}.refs{display:grid;grid-template-columns:1fr 1fr;gap:22px}figure{margin:0}figure img{width:100%;display:block}figcaption{padding:12px 0;font-size:12px}table{border-collapse:collapse;width:100%;font-size:13px}td,th{border:1px solid #334852;padding:10px;text-align:left}th{background:#17313a}.table-scroll{overflow:auto}.controls{margin:14px 0}button{background:#173b46;border:1px solid #427884;color:#e3f1ee;padding:8px 16px;cursor:pointer;border-radius:4px}body.hide-overlays .frame svg{display:none}footer{border-top:1px solid #334852;margin-top:36px;padding:20px 0;color:#829ea9;font-size:12px}@media(max-width:650px){main{padding:24px 14px}h1{font-size:27px}.refs{grid-template-columns:1fr}.top,.bottom{font-size:8px;padding:3px 6px}.top span{float:none;display:block}h2 small{display:block}}</style><main><small>FUXING ISLAND SLIPWAY PARK · PRODUCTION REVIEW</small><h1>真实场景先固定，<br>风险镜头再生成</h1><div class="status"><b>当前：4张合成首帧 + 5类标注草稿。动态视频尚未生成。</b><br>Sora 2 API已关闭；网页重试未完成生成提交。此页不是Sora成片、实际事故记录或真实算法检测结果。</div><p>仅使用复兴岛船台公园的真实位置参考；此前英国雨景及其他滨水公园航拍不再作为本次任务成果。首帧中的人物、材料与风险情节为合成演练。默认日间清晰视野，按最新要求不添加降雨。</p><nav>__NAV__<a href="#references">核对真实参考</a><a href="#shots">查看镜头表</a></nav><div class="controls"><button id="toggle" type="button" aria-pressed="true">隐藏预设标注</button></div>__CARDS__<h2 id="references">真实场地参考</h2><p>公开图像及新闻仅作场地核对，保留来源与历史日期；未将新闻报道中的设计效果图当成实拍。它们不证明2026年的设施布置、临时施工或事故状态。合成首帧仍需逐项复核吊机、船台和岸线几何，不能保证生成模型完全不改动背景。</p><div class="refs">__REFS__</div><h2 id="shots">两条20秒影片的六个镜头</h2><p>计划每个独立镜头请求8秒连续动态，按8+6+6秒剪成“地面感知”和“空地巡查”两条短片。实际平台时长限制及输出尚未验证。</p><div class="table-scroll"><table><thead><tr><th>镜头</th><th>机位</th><th>内容</th><th>交付计划</th><th>状态</th></tr></thead><tbody>__ROWS__</tbody></table></div><p><a href="制作清单与镜头提示词.json" download>下载逐镜英文提示词与制作清单</a> · <a href="首帧生成提示词.json" download>下载首帧实际生成提示词</a></p><h2>效果比较仍待动态样片</h2><p>A：整段提示词直接生成，尚未执行。B：真实参考帧约束、逐镜生成、后期标注，首帧已完成。尚不能判定哪种视频效果更好。比较时先核对地点和几何，再看真实视差、人物/烟火连续运动、框线跟随、双语文字、人数与隐私；静态图平移、背景建筑漂移、假置信度冒充实测均不通过。</p><footer>2026.10.29 · 本页仅供制作确认。没有执行视觉识别服务，没有生成Sora动态视频，也没有更新公网服务器。</footer></main><script>const b=document.getElementById('toggle');b.addEventListener('click',()=>{const hidden=document.body.classList.toggle('hide-overlays');b.textContent=hidden?'显示预设标注':'隐藏预设标注';b.setAttribute('aria-pressed',String(!hidden));});</script></html>'''
    body=body.replace('__NAV__',''.join(f'<a href="#{c["id"]}">{c["title"]}</a>' for c in CASES)).replace('__CARDS__',''.join(cards)).replace('__REFS__',refs).replace('__ROWS__',rows)
    (OUT/'镜头与标注确认.html').write_text(body)
    for directory in ['首帧','参考']:
        (PUBLIC/directory).mkdir(exist_ok=True)
    for path in (OUT/'首帧').glob('*.png'):shutil.copy2(path,PUBLIC/'首帧'/path.name)
    for source in sources:shutil.copy2(OUT/source['local'],PUBLIC/source['local'])
    for name in ['镜头与标注确认.html','制作清单与镜头提示词.json','首帧生成提示词.json']:shutil.copy2(OUT/name,PUBLIC/('index.html' if name.endswith('.html') else name))
    print(json.dumps(dict(first_frames=4,cases=5,shots=6,videos_generated=0,review=str(OUT/'镜头与标注确认.html')),ensure_ascii=False))

if __name__=='__main__':main()
