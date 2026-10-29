"""Generate synthetic perception clips and a narrated motion-graphics introduction.

Dependencies: Pillow, numpy, imageio-ffmpeg; prepared neural Mandarin narration.
Output is illustrative media, never a real camera or drone stream.
"""
import argparse
import html
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / '文档/展示材料/复兴小智视频-20261029'
ASSETS = OUT / '素材'
PUBLIC = ROOT / '代码/frontend/public/videos'
CACHE = Path(tempfile.gettempdir()) / 'fuxing-video-render-20261029'
CACHE.mkdir(exist_ok=True)
if Path('/private/tmp/fuxing-video-deps').exists():
    sys.path.insert(0, '/private/tmp/fuxing-video-deps')
try:
    import imageio_ffmpeg
    FFMPEG = os.environ.get('FUXING_FFMPEG') or shutil.which('ffmpeg') or imageio_ffmpeg.get_ffmpeg_exe()
except ImportError:
    FFMPEG = os.environ.get('FUXING_FFMPEG') or shutil.which('ffmpeg')
if not FFMPEG:
    raise SystemExit('需要 ffmpeg 或 imageio-ffmpeg')

W, H, FPS = 1920, 1080, 25
INK, MUTED, TEAL, BLUE, GOLD = '#eff9fa', '#9bb4c4', '#99eed8', '#8fb4f8', '#e7bb7c'
FONT = '/System/Library/Fonts/STHeiti Medium.ttc'
VOICE = 'zh-CN-YunyangNeural'
NARRATION = None
LABELS = []

SCENES = [
    dict(title='复兴小智', topic='复兴岛应急决策与教学仿真', kind='hero',
         voice='一场活动的安全，连接现场信息、专业判断，以及每一个岗位的行动。复兴小智，让这些环节形成有依据、可追溯的协同过程。'),
    dict(title='同一协同理念，两条应用主线', topic='ONE FOUNDATION · TWO APPLICATION PATHS', kind='branches',
         voice='围绕复兴岛活动管理，系统形成两条主线：面向实际活动的应急决策协同，以及教师与学生共同参与的教学仿真。'),
    dict(title='多元线索，汇入共同的判断依据', topic='PERCEPTION · INFORMATION · EVIDENCE', kind='perception',
         voice='活动资料、环境气象和岗位反馈，为研判提供线索。摄像头与无人机以仿真影像演示多视角观察，线索仍需人员补证与核查。'),
    dict(title='从资料到方案，让建议有据可查', topic='BEFORE THE EVENT · PREPARE', kind='prepare',
         voice='事前，小智结合关联资料，辅助形成风险报告与应急预案。负责人核对事实与未知，独立审核人员确认当前版本。'),
    dict(title='从方案到岗位，让责任落实到行动', topic='DURING THE EVENT · RESPOND', kind='action',
         voice='事中，方案落实为岗位任务。执行人员提交照片、结果与异常，由另一位有权人员验收。候选经验经审核后，才能供后续复用。'),
    dict(title='教师设计情境，组织一堂实践课', topic='TEACHER · DESIGN AND FACILITATE', kind='teacher',
         voice='在教学侧，教师选择情境，设置目标、分组与岗位，控制发布、暂停和信息变化，让学生在变化的条件中练习判断。'),
    dict(title='学生独立判断，承担岗位与交接', topic='STUDENT · JUDGMENT AND COLLABORATION', kind='students',
         voice='学生先留独立初稿，再核查小智建议，说明采纳、修改或否决的理由。编制、审核、执行与验收分别承担，个人成果与行动同时留痕。'),
    dict(title='以证据评价，在再次练习中改进', topic='FEEDBACK · REFLECTION · PRACTICE', kind='evaluation',
         voice='教师依据证据、判断、协作与反思提供评价。下一轮轮换岗位，比较行动与决策的变化，帮助学生解释自己的改进过程。'),
    dict(title='有依据的判断，有责任的协同', topic='FUXING ISLAND · HUMAN AND AI COLLABORATION', kind='closing',
         voice='从一份资料到一次判断，从一个岗位到一场协同。复兴小智，以人的责任连接智能辅助，让活动管理与实践教学拥有共同的证据基础。'),
]


@lru_cache(maxsize=100)
def font(size):
    return ImageFont.truetype(FONT, int(size), index=1)


def rgb(value):
    value = value.lstrip('#')
    return tuple(int(value[i:i+2], 16) for i in (0, 2, 4))


def text(im, xy, value, size=36, fill=INK, anchor=None, max_width=None):
    draw = ImageDraw.Draw(im)
    size = int(size)
    if max_width:
        while draw.textlength(value, font=font(size)) > max_width and size > 14:
            size -= 1
    draw.text(xy, value, font=font(size), fill=fill, anchor=anchor)
    if len(LABELS) < 1000:
        b = draw.textbbox(xy, value, font=font(size), anchor=anchor)
        LABELS.append(dict(text=value, bounds=b, size=size))


def rounded(im, box, fill='#102c3c', outline='#315365', radius=18, width=1):
    ImageDraw.Draw(im).rounded_rectangle(tuple(int(v) for v in box), radius=radius, fill=fill, outline=outline, width=width)


def line(im, points, fill=TEAL, width=2):
    ImageDraw.Draw(im).line([(int(x), int(y)) for x, y in points], fill=fill, width=width, joint='curve')


def arrow(im, start, end, fill=TEAL, width=2):
    line(im, [start, end], fill, width)
    a = math.atan2(end[1]-start[1], end[0]-start[0])
    pts = [end, (end[0]-13*math.cos(a-.45), end[1]-13*math.sin(a-.45)),
           (end[0]-13*math.cos(a+.45), end[1]-13*math.sin(a+.45))]
    ImageDraw.Draw(im).polygon(pts, fill=fill)


def flow(im, labels, y, t, descriptions=None, x=112, width=1696, h=126):
    n = len(labels); gap = 36; bw = (width-gap*(n-1))/n
    active = min(n-1, int(t*.58) % (n+1))
    for i, title in enumerate(labels):
        xx = x+i*(bw+gap)
        chosen = i <= active
        rounded(im, (xx, y, xx+bw, y+h), '#123c47' if chosen else '#102635', TEAL if chosen else '#34515f', 15)
        text(im, (xx+22, y+19), f'{i+1:02}', 21, TEAL if chosen else MUTED)
        text(im, (xx+bw/2, y+62), title, 32, INK, 'mm', bw-24)
        if descriptions:
            text(im, (xx+bw/2, y+102), descriptions[i], 22, MUTED, 'mm', bw-20)
        if i < n-1:
            arrow(im, (xx+bw+6,y+h/2), (xx+bw+gap-6,y+h/2), TEAL if i<active else '#456472')


def neural(im, cx, cy, radius, t, caption=True):
    draw = ImageDraw.Draw(im)
    for dr, color in [(38,'#18394e'), (27,'#21445a'), (12,'#366078')]:
        draw.ellipse((cx-radius-dr,cy-radius-dr,cx+radius+dr,cy+radius+dr), outline=color, width=1)
    for j in range(3):
        r=radius+20+j*18
        draw.arc((cx-r,cy-r,cx+r,cy+r), start=(t*14+j*90)%360, end=(t*14+j*90)%360+68, fill=TEAL if j!=1 else BLUE, width=3)
    nodes=[]
    for i in range(100):
        yy=1-2*(i+.5)/100; rr=math.sqrt(1-yy*yy); a=i*2.399963
        xx=math.cos(a)*rr; zz=math.sin(a)*rr
        xr=xx*math.cos(t*.12)+zz*math.sin(t*.12); zr=-xx*math.sin(t*.12)+zz*math.cos(t*.12)
        nodes.append((cx+xr*radius,cy+yy*radius,zr,xx,yy,zz))
    for i,a in enumerate(nodes):
        for b in nodes[i+1:]:
            if math.dist(a[3:],b[3:]) < .47:
                color='#417b8a' if a[2]+b[2]>0 else '#214959'
                draw.line((a[0],a[1],b[0],b[1]), fill=color, width=1)
    for x,y,z,*_ in sorted(nodes,key=lambda v:v[2]):
        r=2.7 if z>0 else 1.6
        draw.ellipse((x-r,y-r,x+r,y+r),fill=TEAL if z>0 else '#739eaf')
    if caption:
        rounded(im,(cx-118,cy-69,cx+118,cy+76),'#0b2635','#5c9a9f',22)
        text(im,(cx,cy-22),'复兴小智',43,INK,'mm',215)
        text(im,(cx,cy+38),'辅助判断 · 人工决策',20,TEAL,'mm',220)


@lru_cache(maxsize=1)
def dark_base():
    xx,yy=np.meshgrid(np.linspace(0,1,W,dtype=np.float32),np.linspace(0,1,H,dtype=np.float32))
    glow=np.exp(-(((xx-.7)/.48)**2+((yy-.5)/.7)**2)*2)
    arr=np.zeros((H,W,3),dtype=np.uint8)
    for k,(lo,hi) in enumerate([(5,12),(15,46),(27,61)]):arr[:,:,k]=lo+glow*(hi-lo)
    im=Image.fromarray(arr)
    d=ImageDraw.Draw(im)
    for x in range(0,W,80):d.line((x,0,x,H),fill='#122c3c',width=1)
    for y in range(0,H,80):d.line((0,y,W,y),fill='#122c3c',width=1)
    return im


@lru_cache(maxsize=5)
def plate(kind):
    name='摄像头场景.png' if kind=='camera' else '无人机场景.png'
    return ImageOps.fit(Image.open(ASSETS/name).convert('RGB'),(W,H),method=Image.Resampling.LANCZOS)


def cinematic_plate(kind,t,amount=.05):
    src=plate(kind)
    zoom=1.04+amount*(.5+.5*math.sin(t*.055))
    rw,rh=W/zoom,H/zoom
    cx=W/2+math.sin(t*.045)*W*.025;cy=H/2+math.cos(t*.05)*H*.014
    return src.crop((cx-rw/2,cy-rh/2,cx+rw/2,cy+rh/2)).resize((W,H),Image.Resampling.BICUBIC)


def brand(im,index=None):
    rounded(im,(74,48,124,98),'#143d48','#59948d',14)
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((85,59,108,79),radius=6,outline=TEAL,width=2)
    d.rounded_rectangle((94,68,116,88),radius=6,outline=TEAL,width=2)
    text(im,(143,51),'复兴小智',31)
    text(im,(144,89),'FUXING ISLAND INTELLIGENCE',13,MUTED)
    text(im,(1840,66),'业务机制动画 · 仿真画面',22,MUTED,'ra')
    if index is not None:
        text(im,(1840,110),f'{index+1:02} / 09',18,TEAL,'ra')


def title(im,scene):
    text(im,(110,155),scene['topic'],21,TEAL,max_width=1650)
    text(im,(105,206),scene['title'],64,INK,max_width=1700)
    line(im,[(110,302),(250,302)],TEAL,3)


def subtitle(im,value):
    if not value:return
    lines=[];current=''
    for c in value:
        if ImageDraw.Draw(im).textlength(current+c,font=font(35))>1660 and current:
            lines.append(current);current=c
        else:current+=c
    if current:lines.append(current)
    overlay=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(overlay)
    top=H-70-len(lines)*44
    d.rectangle((0,top-20,W,H),fill=(3,13,23,205))
    im.paste(overlay,(0,0),overlay)
    for i,value in enumerate(lines):text(im,(W/2,top+i*44),value,35,INK,'ma')


def current_caption(voice,position,duration):
    if NARRATION:
        scene = next(s for s in NARRATION['scenes'] if s['voice_text'] == voice)
        for cue in scene['captions']:
            if cue['start_s'] <= position < cue['end_s']:
                return cue['text']
        return ''
    segments=[x.strip() for x in re.split('[，。；]',voice) if x.strip()]
    total=sum(len(x) for x in segments)
    n=max(0,min(1,(position-.4)/max(.1,duration-.9)))*total
    for s in segments:
        n-=len(s)
        if n<=0:return s
    return segments[-1]


def scene_frame(index,t,duration,caption=True):
    s=SCENES[index];kind=s['kind']
    if kind in ('hero','closing'):
        im=Image.blend(cinematic_plate('drone',t+index*12),dark_base(),.78)
    else:im=dark_base().copy()
    brand(im,index)
    if kind=='hero':
        text(im,(108,303),'FUXING ISLAND · EMERGENCY INTELLIGENCE',21,TEAL)
        text(im,(101,371),'复兴小智',132,INK,max_width=1000)
        text(im,(111,554),'复兴岛应急决策与教学仿真',50,TEAL,max_width=1100)
        text(im,(113,655),'连接资料、判断、岗位与经验',34,MUTED,max_width=1050)
        flow(im,['事前筹备','事中处置','事后复盘'],775,t,x=113,width=1030,h=94)
        neural(im,1508,534,190,t)
    elif kind=='branches':
        title(im,s);neural(im,960,568,144,t)
        for x,heading,items,color in [(110,'活动应急决策',['活动资料与风险研判','预案审核与岗位行动','独立验收与经验复用'],TEAL),(1290,'教师学生教学仿真',['情境目标与课堂组织','独立判断与六岗协作','过程评价与再次练习'],BLUE)]:
            rounded(im,(x,373,x+520,771),'#102b3c','#3c626e',22)
            text(im,(x+34,411),heading,39,color,max_width=452)
            for j,v in enumerate(items):
                text(im,(x+35,502+j*68),'0'+str(j+1),20,color)
                text(im,(x+90,492+j*68),v,30,INK,max_width=400)
        arrow(im,(630,570),(770,570));arrow(im,(1150,570),(1290,570),BLUE)
        text(im,(960,856),'依据 · 版本 · 权限 · 证据',35,MUTED,'mm')
    elif kind=='perception':
        title(im,s)
        for x,key,label in [(110,'camera','固定摄像头 · 通道观察'),(1000,'drone','无人机 · 园区关联')]:
            bg=ImageOps.fit(cinematic_plate(key,t),(810,450),method=Image.Resampling.BICUBIC)
            im.paste(bg,(x,375));line(im,[(x,375),(x+810,375)],TEAL,2)
            text(im,(x,329),label,29)
            scan=int(375+(t*36)%450);line(im,[(x,scan),(x+810,scan)],'#acedd4',1)
            rounded(im,(x+24,395,x+330,437),'#103343','#315f6b',7)
            text(im,(x+40,403),'合成演示 · 非实时影像',19,TEAL)
        text(im,(960,883),'发现线索 → 岗位补证 → 人工核查',34,TEAL,'mm')
    elif kind=='prepare':
        title(im,s)
        flow(im,['关联资料','小智草稿','人工核对','独立审核'],410,t,['保留来源','提出候选','事实与未知','确认当前版本'],h=150)
        arrow(im,(960,584),(960,637))
        for x,heading,desc in [(420,'活动风险评估报告','风险、依据、措施与待核实项'),(1010,'活动应急预案','条件、岗位、资源与交接')]:
            rounded(im,(x,665,x+490,840),'#e8f1f1','#7ab4ab',14)
            text(im,(x+32,696),heading,38,'#153a49',max_width=426)
            text(im,(x+32,763),desc,25,'#436a73',max_width=426)
        text(im,(960,905),'模型生成候选，人工承担确认责任',28,MUTED,'mm')
    elif kind=='action':
        title(im,s)
        flow(im,['已审方案','岗位任务','执行反馈','独立验收','候选经验','审核复用'],430,t,['版本快照','责任与步骤','照片与异常','结果与证据','自动提炼','适用边界'],h=160)
        for j,(a,b) in enumerate([('执行','不替代验收'),('建议','不替代批准'),('经验','审核后复用')]):
            x=260+j*560
            text(im,(x,719),a,55,TEAL,'mm');text(im,(x,800),b,30,MUTED,'mm')
    elif kind=='teacher':
        title(im,s)
        rounded(im,(110,388,650,817),'#113845','#4c8d89',23)
        text(im,(380,465),'授课教师',63,TEAL,'mm')
        text(im,(380,567),'组织目标、信息与节奏',32,INK,'mm',480)
        text(im,(380,635),'观察判断，追问依据',31,MUTED,'mm')
        text(im,(380,704),'提供反馈，带领复盘',31,MUTED,'mm')
        arrow(im,(680,593),(783,593))
        names=[('情境与目标','八类基础情境 · 可调整要求'),('分组与岗位','六岗责任交接 · 独立账号'),('课堂控制','发布 · 暂停 · 新信息注入'),('反馈与复盘','个人证据 · 评价 · 轮换练习')]
        for j,(heading,desc) in enumerate(names):
            x=830+(j%2)*500;y=379+(j//2)*243
            rounded(im,(x,y,x+455,y+198),'#102a3b',TEAL if int(t*.5)%4==j else '#395665',18)
            text(im,(x+29,y+29),f'{j+1:02}',22,TEAL)
            text(im,(x+29,y+75),heading,37,INK,max_width=400)
            text(im,(x+29,y+139),desc,23,MUTED,max_width=400)
    elif kind=='students':
        title(im,s)
        names=[('编制岗','方案与任务分工'),('方案审核岗','依据与条件核对'),('保安执行岗','现场观察与反馈'),('保洁执行岗','通道与环境检查'),('独立验收岗','步骤、证据与结果'),('经验审核岗','适用边界与复用')]
        for j,(heading,desc) in enumerate(names):
            x=110+(j%3)*590;y=363+(j//3)*194
            rounded(im,(x,y,x+530,y+158),'#102a3b',TEAL if int(t*.55)%6==j else '#345363',16)
            text(im,(x+28,y+25),heading,36,INK,max_width=470)
            text(im,(x+28,y+93),desc,26,MUTED,max_width=470)
        flow(im,['独立初稿','核查建议','修订与理由','岗位成果'],803,t,x=110,width=1710,h=92)
    elif kind=='evaluation':
        title(im,s)
        flow(im,['个人判断','协作行动','修订依据','反馈与反思'],386,t,['保留初稿','交接留痕','解释变化','明确改进'],h=150)
        for j,value in enumerate(['事实与证据','判断与履职','协作与交接','反思与改进']):
            x=110+j*445
            rounded(im,(x,637,x+385,739),'#113543','#345f6b',14)
            text(im,(x+192,688),value,32,TEAL,'mm',350)
        text(im,(960,829),'轮换岗位 → 再次练习 → 比较与解释',38,INK,'mm')
        text(im,(960,892),'分数变化不能直接归因为AI的效果',25,MUTED,'mm')
    else:
        text(im,(110,285),'复兴小智',108,INK,max_width=1050)
        text(im,(116,472),'有依据的判断',66,TEAL)
        text(im,(116,578),'有责任的协同',66,INK)
        text(im,(116,684),'可追溯的改进',66,INK)
        text(im,(118,842),'让活动管理与实践教学拥有共同的证据基础',32,MUTED,max_width=1200)
        neural(im,1510,561,184,t+55)
    if caption:subtitle(im,current_caption(s['voice'],t,duration))
    return im


def perception_frame(kind,t):
    im=plate(kind).copy() if kind=='camera' else cinematic_plate('drone',t,.1)
    d=ImageDraw.Draw(im)
    # Camera footage is deliberately fixed; animated rain/marks express a synthetic sequence.
    if kind=='camera':
        for i in range(100):
            x=(i*127.7+t*115)%W;y=(i*317.2+t*435)%H
            d.line((x,y,x-8,y+18),fill='#aebcc5',width=1)
        box=(628,642,1247,895)
    else:
        box=(812,539,1088,761)
        pts=[(400,890),(700,772),(936,685),(1120,548),(1270,407)]
        line(im,pts,'#b8e8dc',2)
        p=min(.999,(t%20)/20)*(len(pts)-1);i=int(p);f=p-i
        x=pts[i][0]*(1-f)+pts[i+1][0]*f;y=pts[i][1]*(1-f)+pts[i+1][1]*f
        d.ellipse((x-8,y-8,x+8,y+8),fill=TEAL)
    # Observation bracket is preset and never described as algorithmic recognition.
    if t>4:
        x1,y1,x2,y2=box;length=33
        for x,y,sx,sy in [(x1,y1,1,1),(x2,y1,-1,1),(x1,y2,1,-1),(x2,y2,-1,-1)]:
            line(im,[(x+sx*length,y),(x,y),(x,y+sy*length)],GOLD,3)
        rounded(im,(x1,y1-53,min(x1+510,W-50),y1-7),'#162d38','#cfa56d',5)
        text(im,(x1+15,y1-43),'预设观察区域 · 需现场核查',24,'#f5d7a7')
    overlay=Image.new('RGBA',(W,H),(0,0,0,0));od=ImageDraw.Draw(overlay)
    od.rectangle((0,0,W,134),fill=(4,16,27,208));od.rectangle((0,929,W,H),fill=(4,16,27,222))
    im.paste(overlay,(0,0),overlay)
    title_='固定摄像头 / 通道观察' if kind=='camera' else '无人机巡查 / 园区与岸线'
    text(im,(64,31),title_,39)
    text(im,(66,90),'CAM-DEMO-02' if kind=='camera' else 'UAV-DEMO-01',20,TEAL)
    text(im,(1854,32),'合成仿真 · 非实时',28,GOLD,'ra')
    text(im,(1854,87),f'SIM 00:00:{int(t):02}:{int(t%1*FPS):02}',22,INK,'ra')
    phase=0 if t<5 else 1 if t<12 else 2
    captions=['观察现场线索','保留画面与观察位置','交责任岗位补证并人工核查']
    text(im,(67,956),captions[phase],35,TEAL,max_width=1750)
    text(im,(67,1018),'虚构滨水工业公园 · 预设标注，不代表实时识别或现场安全结论',23,MUTED,max_width=1775)
    return im


def encode(path,duration,render):
    total=int(round(duration*FPS));path.parent.mkdir(parents=True,exist_ok=True)
    log=path.with_suffix('.encode.log')
    cmd=[FFMPEG,'-y','-hide_banner','-loglevel','error','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate',str(FPS),'-i','pipe:0','-an','-c:v','libx264','-preset','fast','-crf','22','-threads','4','-pix_fmt','yuv420p','-movflags','+faststart',str(path)]
    with log.open('wb') as err:
        p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=err)
        try:
            for frame in range(total):
                p.stdin.write(render(frame/FPS).tobytes())
                if frame%(FPS*5)==0:print(path.name,f'{frame/FPS:.0f}/{duration:.0f}s',flush=True)
        finally:p.stdin.close()
        code=p.wait()
    if code:raise RuntimeError(log.read_text())


def voice_tracks():
    global NARRATION
    path=ASSETS/'播报配音/配音清单.json'
    if not path.exists():
        raise RuntimeError('请先运行 制作复兴小智播报旁白-20261029.py 生成播报旁白')
    NARRATION=json.loads(path.read_text())
    assert [s['voice_text'] for s in NARRATION['scenes']]==[s['voice'] for s in SCENES], '配音原稿与分镜不一致'
    tracks=[]
    for scene in NARRATION['scenes']:
        with wave.open(str(ASSETS/scene['file']),'rb') as f:
            data=np.frombuffer(f.readframes(f.getnframes()),dtype='<i2').astype(np.float32)/32768
        tracks.append((data,scene['duration_s']))
    return tracks,NARRATION['duration_s'],ASSETS/NARRATION['audio_file']


def preview():
    previews=OUT/'分镜预览';previews.mkdir(exist_ok=True)
    for i,s in enumerate(SCENES):scene_frame(i,4,10).save(previews/f'{i+1:02}-{s["kind"]}.jpg',quality=92)
    manifest=json.loads((OUT/'视频清单.json').read_text()) if (OUT/'视频清单.json').exists() else {}
    if manifest.get('perception_version')=='real-motion-v3':
        for kind,label in [('camera','摄像头'),('drone','无人机')]:
            Image.open(OUT/(kind+'-poster.jpg')).convert('RGB').save(previews/(label+'预览.jpg'),quality=92)
    else:
        perception_frame('camera',10).save(previews/'摄像头预览.jpg',quality=92)
        perception_frame('drone',10).save(previews/'无人机预览.jpg',quality=92)
    contact=Image.new('RGB',(1440,810),'#061522')
    for i,s in enumerate(SCENES):
        img=scene_frame(i,4,10).resize((480,270),Image.Resampling.LANCZOS)
        contact.paste(img,((i%3)*480,(i//3)*270))
    contact.save(OUT/'系统介绍分镜总览.jpg',quality=93)
    bad=[x for x in LABELS if x['bounds'][0]<0 or x['bounds'][1]<0 or x['bounds'][2]>W or x['bounds'][3]>H]
    (OUT/'文字边界检查.json').write_text(json.dumps(dict(checked=len(LABELS),out_of_canvas=bad),ensure_ascii=False,indent=2))
    if bad:raise RuntimeError('文字超出画布')


def render_all(intro_only=False):
    preview()
    existing=json.loads((OUT/'视频清单.json').read_text()) if (OUT/'视频清单.json').exists() else {}
    real_clips=existing.get('perception_version')=='real-motion-v3'
    clips=[]
    names=[(kind,s['file']) for kind,s in zip(['camera','drone'],existing['clips'])] if real_clips else [('camera','固定摄像头-仿真演示.mp4'),('drone','无人机巡查-仿真演示.mp4')]
    for kind,name in names:
        target=OUT/name
        if not intro_only and not real_clips:
            encode(target,20,lambda t,k=kind:perception_frame(k,t))
            perception_frame(kind,10).save(OUT/(kind+'-poster.jpg'),quality=92)
        if not target.exists():raise RuntimeError('感知短片不存在，请先完整渲染')
        clips.append(target)
    tracks,total,audio=voice_tracks()
    starts=np.cumsum([0]+[d for _,d in tracks]).tolist()
    def frame(t):
        i=min(len(SCENES)-1,int(np.searchsorted(starts,t,side='right')-1))
        local=t-starts[i];im=scene_frame(i,local,tracks[i][1])
        # Short restrained dip transitions; content stays legible for the rest of the shot.
        fade=min(1,local/.32,(tracks[i][1]-local)/.28)
        if fade<1:im=Image.blend(dark_base(),im,max(0,fade))
        return im
    silent=CACHE/'introduction-silent.mp4';encode(silent,total,frame)
    intro=OUT/'复兴小智-应急决策与教学仿真介绍.mp4'
    subprocess.run([FFMPEG,'-y','-hide_banner','-loglevel','error','-i',str(silent),'-i',str(audio),'-c:v','copy','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart',str(intro)],check=True)
    PUBLIC.mkdir(exist_ok=True)
    mapping={clips[0].name:'perception-camera-demo.mp4',clips[1].name:'perception-drone-demo.mp4'}
    for src in clips:shutil.copy2(src,PUBLIC/mapping[src.name])
    for kind in ['camera','drone']:shutil.copy2(OUT/(kind+'-poster.jpg'),PUBLIC/('perception-'+kind+'-poster.jpg'))
    scene_frame(0,4,tracks[0][1],False).save(OUT/'系统介绍封面.jpg',quality=94)
    manifest=dict(date='2026-10-29',resolution=[W,H],fps=FPS,clips=[dict(file=x.name,duration_s=20,frames=FPS*20,bytes=x.stat().st_size) for x in clips],introduction=dict(file=intro.name,duration_s=total,bytes=intro.stat().st_size,voice=VOICE,voice_rate=NARRATION['rate'],voice_pitch=NARRATION['pitch'],voice_version=NARRATION['version'],synthetic_voice=True,voice_provider=NARRATION['provider']),scenes=[dict(index=i+1,start_s=round(starts[i],3),duration_s=d,title=SCENES[i]['title'],voice=SCENES[i]['voice']) for i,(_,d) in enumerate(tracks)],captions=NARRATION['captions'],media_type='AI-generated scene plates with locally rendered motion graphics; not real camera/drone footage',real_device_connection=False)
    if real_clips:
        for key in ['clips','perception_version','perception_ai_generated','perception_same_place_or_time','media_type']:
            manifest[key]=existing[key]
    if 'production_request' in existing:
        manifest['production_request']=existing['production_request']
    (OUT/'视频清单.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
    package_outputs()
    print(json.dumps(manifest,ensure_ascii=False,indent=2),flush=True)


def package_outputs():
    manifest=json.loads((OUT/'视频清单.json').read_text())
    def timestamp(t,decimal='.'):
        ms=int(round(t*1000));h=ms//3600000;m=(ms//60000)%60;s=(ms//1000)%60
        return f'{h:02}:{m:02}:{s:02}{decimal}{ms%1000:03}'
    cues=[(c['start_s'],c['end_s'],c['text']) for c in manifest.get('captions',[])]
    for scene in ([] if cues else manifest['scenes']):
        parts=[x.strip() for x in re.split('[，。；]',scene['voice']) if x.strip()]
        total=sum(len(x) for x in parts);seen=0
        for part in parts:
            start=scene['start_s']+.4+seen/total*(scene['duration_s']-.9)
            seen+=len(part)
            end=scene['start_s']+.4+seen/total*(scene['duration_s']-.9)
            cues.append((start,end,part))
    srt='\n\n'.join(f'{i+1}\n{timestamp(a,",")} --> {timestamp(b,",")}\n{value}' for i,(a,b,value) in enumerate(cues))+'\n'
    vtt='WEBVTT\n\n'+'\n\n'.join(f'{timestamp(a)} --> {timestamp(b)}\n{value}' for a,b,value in cues)+'\n'
    (OUT/'系统介绍字幕.srt').write_text(srt)
    (OUT/'系统介绍字幕.vtt').write_text(vtt)
    PUBLIC.mkdir(exist_ok=True)
    shutil.copy2(OUT/manifest['introduction']['file'],PUBLIC/'fuxing-system-introduction.mp4')
    shutil.copy2(OUT/'系统介绍封面.jpg',PUBLIC/'fuxing-introduction-poster.jpg')
    (PUBLIC/'fuxing-introduction.vtt').write_text(vtt)
    chapters=''.join(f'<button data-time="{s["start_s"]}"><small>{int(s["start_s"])//60:02}:{int(s["start_s"])%60:02}</small>{s["index"]:02} · {html.escape(s["title"])}</button>' for s in manifest['scenes'])
    transcript=''.join(f'<p><b>{s["index"]:02} · {html.escape(s["title"])}</b><br>{html.escape(s["voice"])}</p>' for s in manifest['scenes'])
    template='''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>复兴小智 应急决策与教学仿真介绍</title>
<style>*{box-sizing:border-box}body{margin:0;background:#071621;color:#e9f7fa;font:16px/1.8 -apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif}main{max-width:1280px;margin:auto;padding:44px 28px 60px}header{border-bottom:1px solid #29404e;padding:0 0 28px;margin-bottom:30px}.eyebrow{color:#9ee8d6;font-size:12px;letter-spacing:.15em}h1{font-size:42px;font-weight:550;line-height:1.4;margin:12px 0}header p{margin:0;color:#9bb3c1;max-width:900px}h2{font-size:25px;font-weight:550;margin:34px 0 12px}video{width:100%;display:block;background:#000;aspect-ratio:16/9;border:1px solid #294452;border-radius:12px}a{color:#a7efdb;text-underline-offset:4px}.video-head{display:flex;align-items:center;justify-content:space-between;gap:18px;margin-bottom:12px}.video-head h2{margin:0}.video-head span{font-size:13px;color:#9ab3c0}.note{font-size:13px;color:#91adbd;margin:12px 0}.chapters{display:grid;grid-template-columns:repeat(3,1fr);gap:9px;margin:20px 0 28px}.chapters button{padding:12px;text-align:left;border:1px solid #2b4a59;border-radius:7px;background:#102a3a;color:#dceef1;cursor:pointer;line-height:1.7;font:inherit;font-size:13px}.chapters button:hover{border-color:#8bdec6}.chapters small{display:block;color:#8ed1c2;font-size:11px}.clips{display:grid;grid-template-columns:1fr 1fr;gap:24px}.clips h3{font-size:19px;margin:12px 0}.clips p{font-size:13px;color:#9eb4c2}.status{font-size:12px;color:#deb67f;min-height:22px}details{border-top:1px solid #29404e;padding-top:18px;margin-top:32px}summary{cursor:pointer;color:#b8dfdc}details p{font-size:14px;color:#a4bdc9}details b{color:#d2e9eb;font-weight:550}footer{margin-top:38px;padding-top:22px;border-top:1px solid #29404e;color:#7c9aaa;font-size:12px}button:focus-visible,a:focus-visible{outline:3px solid #9be8cf;outline-offset:3px}@media(max-width:700px){main{padding:25px 16px}h1{font-size:29px}.chapters{grid-template-columns:1fr 1fr}.clips{grid-template-columns:1fr}.video-head{align-items:flex-start;flex-direction:column;gap:3px}h2{font-size:22px}}</style></head><body><main>
<header><div class="eyebrow">FUXING ISLAND · SYSTEM FILM</div><h1>复兴小智<br>应急决策与教学仿真</h1><p>一套协同理念，连接实际活动中的资料、研判与岗位行动，也连接教师组织、学生实践与证据评价。</p></header>
<section><div class="video-head"><h2>系统介绍片</h2><span>01:40 · 1920 × 1080 · 中文合成旁白与字幕</span></div><video id="intro" controls playsinline preload="metadata" poster="__INTRO_POSTER__"><source src="__INTRO__" type="video/mp4"><track kind="subtitles" src="__CAPTIONS__" srclang="zh" label="中文字幕">浏览器不支持视频，请下载MP4。</video><p class="note">AI合成场景、动态框架与流程动画。摄像头、无人机画面为仿真演示，非复兴岛实拍；真实设备与视觉识别尚未接入。</p><p class="status" id="status" aria-live="polite"></p><div class="chapters" aria-label="介绍片章节">__CHAPTERS__</div><a href="__INTRO__" download>下载系统介绍片 MP4</a></section>
<h2>感知页面演示素材</h2><div class="clips"><section><h3>固定摄像头 通道观察</h3><video controls playsinline muted loop preload="metadata" poster="__CAM_POSTER__"><source src="__CAM__" type="video/mp4"></video><p>20秒 · 固定机位、雨后通道、预设观察区域与人工核查提示。</p><a href="__CAM__" download>下载摄像头短片</a></section><section><h3>无人机 园区巡查</h3><video controls playsinline muted loop preload="metadata" poster="__DRONE_POSTER__"><source src="__DRONE__" type="video/mp4"></video><p>20秒 · 镜头推进、园区与岸线关联、预设巡查路径。</p><a href="__DRONE__" download>下载无人机短片</a></section></div>
<details><summary>阅读介绍片旁白</summary>__TRANSCRIPT__</details><footer>2026.10.29 · 本地动画版本 · 旁白为合成语音，配乐为程序生成氛围音。人工决策、独立审核和证据核查保留在业务与教学流程中。</footer>
</main><script>const intro=document.getElementById('intro'),status=document.getElementById('status');document.querySelectorAll('[data-time]').forEach(b=>b.addEventListener('click',()=>{status.textContent='';intro.currentTime=Number(b.dataset.time);intro.play().catch(()=>{status.textContent='请点击播放器播放按钮。'});}));intro.addEventListener('playing',()=>{status.textContent=''});intro.addEventListener('error',()=>{status.textContent='视频加载失败，请检查MP4文件是否与页面一同保存。'});</script></body></html>'''
    seconds=int(round(manifest['introduction']['duration_s']))
    duration_label=f'{seconds//60:02}:{seconds%60:02}'
    template=template.replace('01:40 · 1920 × 1080 · 中文合成旁白与字幕',duration_label+' · 1920 × 1080 · 普通话专业播报男声（合成）与字幕')
    template=template.replace('本地动画版本 · 旁白为合成语音','播报配音修订版 · 旁白为神经合成语音')
    real_clips=manifest.get('perception_version')=='real-motion-v3'
    if real_clips:
        template=template.replace('AI合成场景、动态框架与流程动画。摄像头、无人机画面为仿真演示，非复兴岛实拍；真实设备与视觉识别尚未接入。','介绍片使用AI场景与流程动画；下方两段短片已换成外部实拍动态素材。两段来源于不同地点和时间，均非复兴岛实时采集。')
        template=template.replace('<h2>感知页面演示素材</h2>','<h2 id="perception-clips">实拍动态演示素材</h2>').replace('固定摄像头 通道观察','固定视角 真实降雨').replace('无人机 园区巡查','无人机 连续飞行')
        template=template.replace('20秒 · 固定机位、雨后通道、预设观察区域与人工核查提示。','20秒连续实拍 · 真实雨幕、树叶摆动与湿路车辆通行，保留原速；固定视角拍摄，非安防设备录制。')
        template=template.replace('20秒 · 镜头推进、园区与岸线关联、预设巡查路径。','20秒连续实拍 · 无人机真实拉远、上升，展现公园与岸线视差，保留原速。')
        credits='<p class="note">实拍素材：<a href="https://www.pexels.com/video/heavy-rain-in-town-13302732/" target="_blank" rel="noopener noreferrer">MYKHAILO MYHOVYCH / Pexels（降雨）</a> · <a href="https://www.pexels.com/video/drone-aerial-view-of-riverside-park-and-cityscape-28916542/" target="_blank" rel="noopener noreferrer">Boyan Minchev / Pexels（航拍）</a> · <a href="https://www.pexels.com/license/" target="_blank" rel="noopener noreferrer">Pexels使用许可</a>。实拍素材仅用于独立演示，不代表同一场事件、当地风险或实时设备接入。</p>'
        template=template.replace('<details>',credits+'<details>')
    common={'__CHAPTERS__':chapters,'__TRANSCRIPT__':transcript}
    local={**common,'__INTRO__':manifest['introduction']['file'],'__INTRO_POSTER__':'系统介绍封面.jpg','__CAPTIONS__':'系统介绍字幕.vtt','__CAM__':manifest['clips'][0]['file'],'__CAM_POSTER__':'camera-poster.jpg','__DRONE__':manifest['clips'][1]['file'],'__DRONE_POSTER__':'drone-poster.jpg'}
    revision=manifest['introduction'].get('voice_version','v1')
    public={**common,'__INTRO__':'fuxing-system-introduction.mp4?v='+revision,'__INTRO_POSTER__':'fuxing-introduction-poster.jpg','__CAPTIONS__':'fuxing-introduction.vtt?v='+revision,'__CAM__':'perception-camera-demo.mp4','__CAM_POSTER__':'perception-camera-poster.jpg','__DRONE__':'perception-drone-demo.mp4','__DRONE_POSTER__':'perception-drone-poster.jpg'}
    if real_clips:
        for key in ['__CAM__','__CAM_POSTER__','__DRONE__','__DRONE_POSTER__']:
            public[key]+='?v='+manifest['perception_version']
    request=manifest.get('production_request',{})
    if request.get('legacy_clips_accepted') is False:
        public_notice='<p class="note" style="padding:16px;border:1px solid #ad9054;color:#f3d9a2">最新要求：必须为复兴岛船台公园真实场景。下方外地实拍属于历史试片，已不作为本轮成果。<a href="slipway-review/index.html">查看船台公园真实参考、演练首帧与待生成镜头 →</a></p>'
        local_notice=public_notice.replace('slipway-review/index.html','../船台公园真实场景视频-20261029/镜头与标注确认.html')
        template=template.replace('</header>','</header>__LATEST_NOTICE__').replace('实拍动态演示素材','历史外地试片 · 不符合当前场景要求')
        public['__LATEST_NOTICE__']=public_notice
        local['__LATEST_NOTICE__']=local_notice
    for target,mapping in [(OUT/'视频预览.html',local),(PUBLIC/'index.html',public)]:
        content=template
        for key,value in mapping.items():content=content.replace(key,value)
        target.write_text(content)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--preview',action='store_true');parser.add_argument('--package-only',action='store_true');parser.add_argument('--intro-only',action='store_true');args=parser.parse_args()
    if args.package_only:package_outputs()
    elif args.preview:preview()
    else:render_all(args.intro_only)
