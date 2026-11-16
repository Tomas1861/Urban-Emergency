"""Narrated real-screen case film. Real site/activity; explicitly simulated incident.

Uses existing app screens from a temporary-database replay. No generated camera
footage or live vision claims. Original films remain available for comparison.
"""
import argparse,asyncio,hashlib,html,importlib.util,json,math,re,shutil,subprocess,sys,wave
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageOps

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'文档/展示材料/复兴岛活动案例介绍-20261029'
ASSETS=OUT/'素材';SHOTS=OUT/'系统界面';VOICE_DIR=ASSETS/'播报配音'
PUBLIC=ROOT/'代码/frontend/public/videos/fuxing-case'
for p in (OUT,ASSETS,SHOTS,VOICE_DIR,PUBLIC):p.mkdir(parents=True,exist_ok=True)
FFMPEG='/private/tmp/fuxing-video-deps/imageio_ffmpeg/binaries/ffmpeg-macos-aarch64-v7.1'
W,H,FPS=1920,1080,25
INK='#eef6ff';MUTED='#a6b9cb';TEAL='#a2eed7';GOLD='#ffd18a';BLUE='#a5c7ff'
FONT='/System/Library/Fonts/STHeiti Medium.ttc'
SOURCES=[dict(id='S1',title='上海市规划和自然资源局：船台公园艺术季现场与主展区信息',date='2025-10-04',url='https://ghzyj.sh.gov.cn/tpxw/20251013/80218cdb29af4960926c98bf44b6edd6.html',facts=['主展区位于复兴岛船台公园，共青路130号','复兴广场、星空舞台及展览、音乐、光影活动为真实背景']),dict(id='S2',title='上海市政府：上海城市空间艺术季启幕、船台公园正式开放',date='2025-10-01',url='https://www.shanghai.gov.cn/nw4411/20251001/002d8efa449f4a3e943d02426e681d58.html?siteId=1',facts=['艺术季主题为“量子城市 复兴未来”','室内外展区、历史塔吊、船台与滨水场地为报道中的实际特征'])]
STORY=[
dict(title='一场复兴岛活动，怎样形成协同闭环？',step='真实场地与活动背景',shot=None,bullets=['地点：复兴岛船台公园','背景：城市空间艺术季展演','情境：入口收到积水线索'],takeaway='真实活动背景 + 明确标识的演练险情',voice='这一次，我们就从复兴岛船台公园讲起。真实的艺术季活动，把展览、音乐和夜间光影带到同一个滨水场地。接下来设定一场夜间展演：活动中收到入口可能积水的反馈，复兴小智怎样帮助各个岗位把事情办清楚？'),
dict(title='先建立这场活动的共同底稿',step='01 活动准备',shot='02-活动与真实场地',bullets=['同一活动：人员、场地、资料','预计200人：教学设定','点位名称：现场仍须核对'],takeaway='先确定“哪场活动、谁负责、依据是什么”',voice='负责人先建立这场活动，关联场地、岗位和资料。船台公园与艺术季是真实背景；预计两百人，是这次演练的教学设定。各岗位围绕同一活动查看信息，避免拿错场地资料，也避免把演练人数当作官方客流。'),
dict(title='一条积水线索，还不是安全结论',step='02 线索进入研判',shot='03-风险与待核实事项',bullets=['线索：入口可能积水','未知：范围、通行与占道','候选避雨点：条件未确认'],takeaway='把“已知、未知、建议”分别写清楚',voice='巡查反馈入口可能积水，临时材料也可能占用通道。系统把这些线索放入风险研判，但范围、通行条件和占道情况仍需补证。比如，知道园内有A馆，并不等于已经确认它可以接纳避雨人员。小智的建议，也必须接受同样的核对。'),
dict(title='审核真正要看的，是依据与缺口',step='03 独立审核与补证',shot='04-独立审核',bullets=['编制人提交当前版本','另一岗核对来源与未知','缺项转为具体补证任务'],takeaway='界面中的文本为演练预置成果，展示实际审核机制',voice='负责人提交风险报告和方案，另一位审核人员核对当前版本。审核要回答的是：哪些判断有材料支撑，哪些条件还没确认？本片用预置的演练文本展示这套机制；实际使用时，模型可以辅助起草，人仍要核对，不能把尚未审核的初稿当成定案。'),
dict(title='从一句“注意安全”，变成两张任务单',step='04 岗位分派',shot='05-分派具体岗位任务',bullets=['巡查岗：核对入口与通行','保障岗：清障后提交复查','每项都有步骤、交接、验收条件'],takeaway='任务明确到人、点位、步骤和完成依据',voice='调度不再只说一句注意安全，而是分派两张任务单。巡查岗核对入口积水和通行情况；保障岗负责临时材料清障与复查。每项任务写明执行人员、点位、操作步骤、交接和验收条件。现场人员登录后，就能看到自己应该办理的事项。'),
dict(title='现场用手机逐项回报',step='05 现场执行',shot='06-手机逐项执行',bullets=['开始任务，逐项完成步骤','回报结果与仍未确认事项','附件与说明一起提交'],takeaway='提交完成，只是进入“待验收”',voice='巡查人员在手机上开始任务，逐项勾选，上传演练回单，并说明结果和未确认事项。完成提交后，状态进入待验收。现场回报不只是有一张附件，还要让接手的人知道：检查了哪里，发现了什么，还有什么没有查清楚。'),
dict(title='“已处理”为什么会被退回？',step='06 退回补证',shot='07-退回补证与说明',bullets=['第一版：只有“已处理”','缺少通行条件与岗位交接','退回后补充，保留前后记录'],takeaway='展示真实走通的退回、补做、再提交过程',voice='这里故意提交一份不完整回报：只写已处理，附一张参考图。验收岗将它退回，因为这不能说明入口是否可以通行，也没有交接依据。执行人员补充点位复查、未确认项和交接记录后，再次提交。前后版本和退回理由都会留在系统里。'),
dict(title='验收一项任务，不等于宣布全场安全',step='07 独立验收与复盘',shot='08-独立验收与留痕',bullets=['另一位有权人员办理验收','未完成事项继续保留','是否恢复入场由负责人判断'],takeaway='执行、验收和恢复决定，各自承担责任',voice='补充回报后，由另一位有权人员独立验收。本片完成的是一项演练任务，其他未完成事项仍然保留。清障完成，不自动等于可以恢复入场；候选避雨点条件也不能被悄悄改成已确认。负责人要结合剩余问题和证据，作出后续决定，再把过程用于复盘。'),
dict(title='同一复兴岛情境，教师怎样用来上课？',step='08 教师组织实践',shot='09-教师目标与六岗安排',bullets=['目标：区分事实、设定与未知','分岗：编制、审核、执行与验收','变化：教师暂停、注入、继续'],takeaway='展示复兴小智现有的多人教学模块',voice='同一个复兴岛场景，也可以成为复兴小智中的多人实践课。教师设置学习目标，把学生分到调度、审核、执行、验收和经验等岗位。每个人用独立账号完成自己的判断与交接。课堂与业务活动分开保存，演练记录不作为实际活动的安全批准。'),
dict(title='学生先留下自己的判断',step='09 学生独立实践',shot='10-学生先独立判断',bullets=['先写自己掌握的依据与未知','独立初稿提交后锁定留存','后续成果与修改理由单独保存'],takeaway='先看学生自己能提出哪些补证问题',voice='学生先在自己的岗位中留下独立初稿，说明掌握了什么，还有什么没有依据。比如，入口能否通行，需要向谁补证？任务应由谁办理，又由谁验收？初稿提交后锁定留存，后续修订单独保存，教师可以比较每个人前后判断的具体变化。'),
dict(title='新增反馈后，学生要说明为什么改',step='10 情境变化与修订',shot='11-学生依据新材料修订',bullets=['新反馈：积水与占道线索','修订：入场、清障与公众告知','解释依据，保留未确认条件'],takeaway='修改方案，也要提交修改理由',voice='随后，教师暂停课堂，注入一条新的演练反馈：入口局部通行受影响，还有材料占道。继续实践后，学生修订入场、清障和告知安排，并说明哪一步改了、依据是什么。不能为了把答案写完整，就把A馆的接纳条件补成一个没有来源的确定结论。'),
dict(title='最后留下的，是可以逐项检查的成果',step='11 反馈与再次实践',shot='12-教师按成果与理由评价',bullets=['业务：任务、回单、审核与验收','教学：初稿、修订与修改理由','教师：看个人成果，再提出反馈'],takeaway='从一条现场线索，到一次有据可查的判断',voice='最后，业务侧留下任务、回报、审核和验收记录；教师则能逐人查看初稿、修订和修改理由，再依据具体成果给出反馈。可以追问：为什么第一次任务单不能验收，下一次应先核实什么？这就是用一个复兴岛活动，把系统怎样帮助判断、协同和教学，具体展示出来。'),
]

@lru_cache(maxsize=70)
def font(size):return ImageFont.truetype(FONT,int(size),index=1)

def wrap(value,size,width):
 d=ImageDraw.Draw(Image.new('RGB',(1,1)));lines=[]
 for para in value.split('\n'):
  line=''
  for ch in para:
   if line and d.textlength(line+ch,font=font(size))>width:lines.append(line);line=ch
   else:line+=ch
  lines.append(line)
 return lines

BOUNDS=[]
def txt(im,xy,value,size=30,fill=INK,width=None,gap=10):
 d=ImageDraw.Draw(im);lines=wrap(value,size,width) if width else value.split('\n')
 for i,line in enumerate(lines):
  pos=(xy[0],xy[1]+i*(size+gap));d.text(pos,line,font=font(size),fill=fill)
  box=d.textbbox(pos,line,font=font(size));BOUNDS.append({'text':line,'box':box})
 return len(lines)*(size+gap)

def card(im,box,fill='#112b3c',outline='#355363',r=18):ImageDraw.Draw(im).rounded_rectangle(box,r,fill=fill,outline=outline,width=1)

def init():
 photo=ROOT/'文档/展示材料/船台公园真实场景视频-20261029/参考/船台公园-官方照片02.jpg'
 shutil.copy2(photo,ASSETS/'船台公园官方场地参考.jpg')
 im=Image.new('RGB',(1100,780),'white');d=ImageDraw.Draw(im)
 txt(im,(60,50),'演练交接核对单',50,'#183e4b')
 txt(im,(60,130),'软件流程演练材料 · 不代表真实现场核验',28,'#a45325')
 for i,item in enumerate(['点位：复兴广场入口（演练点位）','核对：通行、积水与临时堆物','交接：巡查岗 → 独立验收岗','未确认：A馆开放与接纳条件','恢复：负责人另行决定，不自动恢复']):
  txt(im,(60,220+i*92),item,31,'#284450',970)
 im.save(OUT/'演练交接核对单.png')
 (OUT/'案例与讲解内容.json').write_text(json.dumps({'title':'复兴岛船台公园活动：从现场线索到协同与教学','real_background':True,'incident_is_simulated':True,'attendance_200_is_simulated':True,'source_facts':SOURCES,'scenes':STORY,'capabilities':{'actual_app_screens':True,'live_vision':False,'live_weather':False,'automatic_cross_system_sync':False,'llm_calls_in_capture':0,'preset_text_explicit':True}},ensure_ascii=False,indent=2)+'\n')

def load_voice_utils():
 spec=importlib.util.spec_from_file_location('voice_utils',Path(__file__).with_name('制作复兴小智播报旁白-20261029.py'));v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
 v.DEST=VOICE_DIR;v.OUT=OUT;v.film.ASSETS=ASSETS;v.film.SCENES=STORY;v.film.FPS=FPS
 return v

async def voices():
 v=load_voice_utils();sema=asyncio.Semaphore(2)
 result=await asyncio.gather(*(v.make_voice(i,s,sema) for i,s in enumerate(STORY)))
 # Quantize the scene schedule to the 5 Hz visual update grid before mixing audio.
 for item,_ in result:item['duration_s']=round(math.ceil(item['duration_s']*5)/5,4)
 total=sum(x[0]['duration_s'] for x in result);dry=np.zeros(round(total*v.SR),dtype=np.float32);offset=0;scenes=[];cues=[]
 for (item,data),s in zip(result,STORY):
  start=round((offset+v.LEAD)*v.SR);dry[start:start+len(data)]=data
  scenes.append({**s,**item,'start_s':round(offset,4)})
  cues.extend({**c,'start_s':round(offset+c['start_s'],4),'end_s':round(offset+c['end_s'],4)} for c in item['captions']);offset+=item['duration_s']
 v.write_wav(VOICE_DIR/'原始连续旁白.wav',dry)
 subprocess.run([FFMPEG,'-y','-hide_banner','-loglevel','error','-i',str(VOICE_DIR/'原始连续旁白.wav'),'-af','loudnorm=I=-16:TP=-1.5:LRA=7','-ar','44100','-ac','1',str(ASSETS/'专业播报旁白.wav')],check=True)
 (OUT/'配音与字幕.json').write_text(json.dumps({'voice':'zh-CN-YunyangNeural','rate':'-8%','pitch':'-2Hz','synthetic_voice':True,'duration_s':total,'scenes':scenes,'captions':cues},ensure_ascii=False,indent=2))
 print('VOICE_READY',round(total,2),flush=True)

@lru_cache(maxsize=20)
def scene_base(index):
 s=STORY[index];im=Image.new('RGB',(W,H),'#071925');d=ImageDraw.Draw(im)
 d.rectangle((0,0,W,8),fill=TEAL)
 txt(im,(62,38),'复兴小智  /  复兴岛活动案例讲解',26,TEAL)
 txt(im,(1220,42),'真实背景 · 情境演练 · 实际系统界面',22,MUTED)
 txt(im,(62,100),s['title'],52,INK,1780)
 txt(im,(66,182),s['step'],25,GOLD)
 card(im,(58,246,1282,946),'#102738')
 if s['shot']:
  p=SHOTS/(s['shot']+'.png');src=Image.open(p).convert('RGB')
  if src.width<700:
   fit=ImageOps.contain(src,(390,666),Image.Resampling.LANCZOS);im.paste(fit,(136+(392-fit.width)//2,264+(666-fit.height)//2))
   txt(im,(580,290),'执行岗手机界面',34,TEAL)
   txt(im,(580,370),'开始任务\n逐项核对\n提交回单\n等待另一岗验收',35,INK,570,28)
   txt(im,(580,788),'所有回单与处置均为演练数据',24,GOLD,580)
  else:
   # All app pixels are captured from the running local app; preserve aspect ratio.
   fit=ImageOps.contain(src,(1204,650),Image.Resampling.LANCZOS);im.paste(fit,(68+(1204-fit.width)//2,260+(650-fit.height)//2))
   txt(im,(82,914),'系统实际截帧  ·  隔离演练数据',19,MUTED)
 else:
  src=Image.open(ASSETS/'船台公园官方场地参考.jpg').convert('RGB');fit=ImageOps.contain(src,(1178,620),Image.Resampling.LANCZOS);im.paste(fit,(81+(1178-fit.width)//2,266+(620-fit.height)//2))
  txt(im,(82,907),'场地参考：上海市规划和自然资源局，2025-10-04 [S1]',21,MUTED)
 for j,b in enumerate(s['bullets']):
  yy=272+j*170;txt(im,(1320,yy),f'{j+1:02}',24,TEAL)
  txt(im,(1320,yy+48),b,31,INK,520,13)
 card(im,(1306,811,1862,946),'#153745','#487369')
 txt(im,(1330,833),s['takeaway'],28,TEAL,504,12)
 txt(im,(65,961),f'{index+1:02} / {len(STORY):02}  ·  未接入实时摄像头、气象或视觉识别；不作为现场安全结论',18,MUTED)
 return im

def frame(index,local,duration,cue=''):
 im=scene_base(index).copy();d=ImageDraw.Draw(im)
 # Progress and current-idea indicators animate; screenshots remain truthful stills.
 step=min(2,int(local/max(duration/3,.1)))
 d.rounded_rectangle((1308,268+step*170,1313,395+step*170),2,fill=TEAL)
 d.rectangle((0,1073,int(W*min(1,local/duration)),1079),fill=TEAL)
 if cue:
  d.rectangle((0,991,W,1065),fill='#04121e')
  lines=wrap(cue,31,1780)
  if len(lines)>1:raise RuntimeError('字幕超过单行，应分句：'+cue)
  length=d.textlength(cue,font=font(31));txt(im,((W-length)/2,1009),cue,31)
 return im

def timestamp(value,sep=','):
 ms=round(value*1000);return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02}{sep}{ms%1000:03}'

def render():
 m=json.loads((OUT/'配音与字幕.json').read_text());preview=OUT/'分镜预览';preview.mkdir(exist_ok=True)
 for i,s in enumerate(m['scenes']):frame(i,3,s['duration_s']).save(preview/f'{i+1:02}.jpg',quality=93)
 board=Image.new('RGB',(1920,1440),'#071925')
 for i in range(len(STORY)):board.paste(scene_base(i).resize((640,360)),(i%3*640,i//3*360))
 board.save(OUT/'案例分镜总览.jpg',quality=92)
 bad=[b for b in BOUNDS if b['box'][0]<0 or b['box'][1]<0 or b['box'][2]>W or b['box'][3]>H]
 (OUT/'文字边界检查.json').write_text(json.dumps({'checked':len(BOUNDS),'out_of_canvas':bad},ensure_ascii=False,indent=2));assert not bad,bad
 clips=[]
 for i,s in enumerate(m['scenes']):
  dest=OUT/f'.chapter-{i:02}.mp4';clips.append(dest)
  # Render five unique frames per second; encode at 25 fps for broad compatibility.
  cmd=[FFMPEG,'-y','-hide_banner','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','5','-i','pipe:0','-an','-r',str(FPS),'-c:v','libx264','-preset','fast','-crf','20','-bf','0','-threads','4','-pix_fmt','yuv420p',str(dest)]
  proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
  for j in range(math.ceil(s['duration_s']*5)):
   t=j/5;cue=next((c['text'] for c in s['captions'] if c['start_s']<=t<c['end_s']),'');proc.stdin.write(frame(i,t,s['duration_s'],cue).tobytes())
  proc.stdin.close();assert proc.wait()==0
  print('RENDERED',i+1,len(STORY),s['title'],flush=True)
 concat=OUT/'.concat.txt';concat.write_text(''.join("file '"+p.name+"'\n" for p in clips))
 dest=OUT/'复兴小智-复兴岛活动案例讲解.mp4'
 # Each chapter has exactly its quantized duration and no B-frame reordering delay.
 subprocess.run([FFMPEG,'-y','-hide_banner','-loglevel','error','-f','concat','-safe','0','-i',str(concat),'-i',str(ASSETS/'专业播报旁白.wav'),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','192k','-t',str(m['duration_s']),'-movflags','+faststart',str(dest)],check=True)
 for p in clips:p.unlink()
 concat.unlink()
 cues=m['captions'];(OUT/'案例讲解字幕.srt').write_text('\n\n'.join(f"{i+1}\n{timestamp(c['start_s'])} --> {timestamp(c['end_s'])}\n{c['text']}" for i,c in enumerate(cues))+'\n')
 (OUT/'案例讲解字幕.vtt').write_text('WEBVTT\n\n'+'\n\n'.join(f"{timestamp(c['start_s'],'.')} --> {timestamp(c['end_s'],'.')}\n{c['text']}" for c in cues)+'\n')
 manifest={'file':dest.name,'duration_s':m['duration_s'],'resolution':[W,H],'fps':FPS,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'bytes':dest.stat().st_size,'voice':m['voice'],'synthetic_voice':True,'media_type':'narrated real-app screenshots and case walkthrough; not generated live-action surveillance footage','sources':SOURCES,'actual_model_calls':0,'actual_vision_calls':0,'historical_accident_reconstruction':False,'scenes':[{k:s[k] for k in ('title','step','shot','voice','start_s','duration_s')} for s in m['scenes']]}
 (OUT/'视频清单.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
 preview_page(manifest)
 print('VIDEO_READY',str(dest),m['duration_s'],flush=True)

def preview_page(m):
 scene_cards=''.join(f'<button data-seek="{s["start_s"]}"><small>{timestamp(s["start_s"],".")[:8]}</small>{html.escape(s["title"])}</button>' for s in m['scenes'])
 source_cards=''.join(f'<li><a href="{s["url"]}">{html.escape(s["title"])}</a> · {s["date"]}</li>' for s in SOURCES)
 script=''.join(f'<article><h3>{i+1:02} · {html.escape(s["title"])}</h3><p>{html.escape(s["voice"])}</p></article>' for i,s in enumerate(m['scenes']))
 page=f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>复兴小智 · 复兴岛活动案例讲解</title><style>*{{box-sizing:border-box}}body{{margin:0;background:#081a27;color:#eaf3fa;font:16px/1.8 -apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif}}main{{max-width:1320px;margin:auto;padding:36px 28px 70px}}a{{color:#a2eed7}}h1{{font-size:36px;line-height:1.4}}header p,.note{{color:#adc0d0}}video{{width:100%;aspect-ratio:16/9;background:#020b12;border:1px solid #36546a;border-radius:12px}}.chapters{{display:grid;grid-template-columns:repeat(3,1fr);gap:9px;margin:20px 0}}button{{background:#142e40;color:#eaf3fa;border:1px solid #36546a;padding:12px;text-align:left;border-radius:7px;cursor:pointer;font:inherit;font-size:14px}}small{{display:block;color:#9bdac8}}article{{border-top:1px solid #2b4557;padding:15px 0}}.status{{color:#ffd18a;min-height:26px}}.tags{{display:flex;gap:8px;flex-wrap:wrap}}.tags span{{border:1px solid #476657;border-radius:5px;padding:3px 9px;font-size:13px}}@media(max-width:700px){{main{{padding:22px 14px}}h1{{font-size:27px}}.chapters{{grid-template-columns:1fr 1fr}}}}</style><main><header><small>复兴小智 / 以一场复兴岛活动讲清系统</small><h1>船台公园活动中收到积水线索，<br>接下来每个人具体做什么？</h1><p>真实的船台公园与艺术季活动作为背景，叠加明确标识的桌面演练；用实际运行的系统界面讲解资料、审核、派单、回报、退回补证、独立验收与师生实践。</p><div class="tags"><span>真实场地与活动背景</span><span>险情与200人为演练设定</span><span>业务与课堂数据分别保存</span></div></header><p><a href="复兴小智-复兴岛活动案例讲解.mp4" download>下载 MP4</a> · <a href="案例讲解字幕.srt" download>下载字幕</a> · <a href="案例分镜总览.jpg">分镜总览</a></p><video id="film" controls preload="metadata" poster="分镜预览/01.jpg"><source src="复兴小智-复兴岛活动案例讲解.mp4" type="video/mp4"><track kind="subtitles" srclang="zh" label="中文" src="案例讲解字幕.vtt"></video><p class="note">{m['duration_s']:.2f} 秒 · 1920 × 1080 · 普通话播报男声（合成）。界面来自临时演练库，业务现场未操作；预置成果不是模型现场生成，未接入实时视觉识别或气象，未声称参与历史艺术季保障。</p><div class="status" id="status"></div><nav class="chapters">{scene_cards}</nav><details><summary>逐章讲解稿与事实来源</summary>{script}<h2>真实背景出处</h2><ul>{source_cards}</ul><p class="note">公开资料只支撑场地和活动背景。本片的强降雨、入口积水、占道、人数及处置过程为演练情境，不是上述来源记载的事故。</p></details></main><script>const v=document.querySelector('#film'),status=document.querySelector('#status');document.querySelectorAll('[data-seek]').forEach(b=>b.onclick=()=>{{v.currentTime=Number(b.dataset.seek);v.play().catch(()=>status.textContent='请点击播放器继续播放');}});v.addEventListener('error',()=>status.textContent='视频加载失败，请使用下载链接查看本地MP4');</script></html>'''
 (OUT/'index.html').write_text(page)
 for name in [m['file'],'index.html','案例讲解字幕.srt','案例讲解字幕.vtt','视频清单.json','案例与讲解内容.json','案例分镜总览.jpg']:
  shutil.copy2(OUT/name,PUBLIC/name)
 shutil.copytree(OUT/'分镜预览',PUBLIC/'分镜预览',dirs_exist_ok=True)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=['init','voice','render','preview']);args=p.parse_args()
 if args.mode=='init':init()
 elif args.mode=='voice':asyncio.run(voices())
 elif args.mode=='render':render()
 else:preview_page(json.loads((OUT/'视频清单.json').read_text()))
