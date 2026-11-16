"""Agent 输出与实际依据的对应校验。

只做确定性检查，不调用模型，也不判断事实真伪：
- repair：能确定地纠正的（例如凭空编造的日期、原文没有的人数）直接纠正并留痕；
- warn：需要人看一眼的（例如数值在依据里找不到、陈述与依据几乎无词面重合）只提示；
- block：明显越界（引用依据里不存在的编号、教学辅导给出评分/批准）视为输出不合格，由 Agent 重试。

"依据里找不到"只表示词面上找不到，不等于一定是错的；它的作用是把需要人工确认的位置标出来。
"""
import json
import re
from dataclasses import dataclass, asdict
from datetime import date, datetime, timedelta, timezone

LOCAL_TZ = timezone(timedelta(hours=8))
CN_DIGITS = {'零': 0, '〇': 0, '一': 1, '二': 2, '两': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9}


@dataclass
class Finding:
    agent: str
    field: str
    claim: str
    reason: str
    severity: str = 'warn'   # info | warn | block
    action: str = 'flag'     # flag | repaired | dropped

    def to_dict(self):
        return asdict(self)


def blocking(findings):
    return [f for f in findings if f.severity == 'block']


# ---------- 文本基元 ----------

def clean(text):
    return re.sub(r'[^0-9A-Za-z一-鿿]', '', str(text or '')).lower()


def bigrams(text):
    s = clean(text)
    return {s[i:i + 2] for i in range(len(s) - 1)} if len(s) > 1 else ({s} if s else set())


def support(claim, evidence):
    """claim 的字符二元组有多少比例出现在 evidence 里（0~1），衡量词面依据。"""
    grams = bigrams(claim)
    if not grams:
        return 1.0
    return len(grams & bigrams(evidence)) / len(grams)


def cn_to_int(s):
    s = s.strip()
    if not s:
        return None
    if s.isdigit():
        return int(s)
    if s == '半':
        return None
    total, cur = 0, 0
    for ch in s:
        if ch in CN_DIGITS:
            cur = CN_DIGITS[ch]
        elif ch == '十':
            total += (cur or 1) * 10
            cur = 0
        elif ch == '百':
            total += (cur or 1) * 100
            cur = 0
        else:
            return None
    return total + cur


_NUM = r'(\d+(?:\.\d+)?|[零〇一二两三四五六七八九十百]+)'
_TIME_RE = re.compile(r'(\d{1,2})\s*[点时:：]\s*(?:(\d{1,2})\s*分?|(半))?')
_STRIP = re.compile(r'(?<![A-Za-z0-9])(?:P|L|TASK-|PHASE-)\d+(?![A-Za-z0-9])|(?<![A-Za-z0-9])[A-Z]{2,}-[0-9a-f]{6,}(?![A-Za-z0-9])|\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?(?:\.\d+)?(?:[+-]\d{2}:\d{2}|Z)?)?')


def numbers(text):
    """文本里出现的数值（统一成字符串）。编号（P1、L2、TASK-001、ID、ISO 时间戳）不算数值。"""
    raw = str(text or '')
    out = set()
    for m in re.finditer(r'\d{4}-\d{2}-\d{2}[T ](\d{2}):(\d{2})', raw):
        h, mi = int(m.group(1)), int(m.group(2))
        out |= {f'{h}:{mi:02d}', str(h)} | ({str(mi)} if mi else set())
    t = _STRIP.sub(' ', raw)
    t = re.sub(r'[+-]\d{2}:\d{2}(?!\d)', ' ', t)
    for m in re.finditer(r'(?<!\d)(\d{1,2}):(\d{2})(?::\d{2}(?:\.\d+)?)?(?!\d)', t):
        out |= {f'{int(m.group(1))}:{m.group(2)}', str(int(m.group(1)))}
    t = re.sub(r'(?<!\d)\d{1,2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?!\d)', ' ', t)
    for m in _TIME_RE.finditer(t):
        h = int(m.group(1))
        mi = 30 if m.group(3) else int(m.group(2) or 0)
        if h < 24 and mi < 60:
            out.add(f'{h}:{mi:02d}')
            out.add(str(h))
            if mi:
                out.add(str(mi))
    for m in re.finditer(_NUM, t):
        token = m.group(1)
        if re.match(r'^\d', token):
            out.add(token if '.' in token else (token.lstrip('0') or '0'))
        else:
            v = cn_to_int(token)
            if v is not None:
                out.add(str(v))
    if '半小时' in t:
        out.add('30')
    if '一刻钟' in t:
        out.add('15')
    return out


def ids_in(text):
    return set(re.findall(r'(?<![A-Za-z0-9])[A-Z]{2,}-[0-9a-f]{6,}(?![A-Za-z0-9])', str(text or '')))


def timestamps_in(text):
    """ISO 时间戳，精确到秒。"""
    return set(re.findall(r'\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}', str(text or '')))


def flatten(value, skip=()):
    """把嵌套结构里的文本叶子拼成一段，用于做词面比对。"""
    parts = []
    if isinstance(value, dict):
        for k, v in value.items():
            if k not in skip:
                parts.append(flatten(v, skip))
    elif isinstance(value, (list, tuple)):
        parts.extend(flatten(v, skip) for v in value)
    elif value is not None:
        parts.append(str(value))
    return ' '.join(parts)


def unsupported_numbers(text, evidence, allow=()):
    return sorted((numbers(text) - numbers(evidence) - set(allow)), key=lambda x: (len(x), x))


# ---------- 事件分析 ----------

_DATE_FULL = re.compile(r'(\d{4})\s*[年\-/.]\s*(\d{1,2})\s*[月\-/.]\s*(\d{1,2})')
_DATE_MD = re.compile(r'(\d{1,2})\s*月\s*(\d{1,2})\s*[日号]')
_DURATION = re.compile(_NUM + r'\s*(?:个)?\s*(分钟|小时|钟头)')
_LEVEL = re.compile(r'[Ll][1-4]|[一二三四]级|等级')


def raw_duration_minutes(raw):
    found = set()
    for m in _DURATION.finditer(raw):
        n = cn_to_int(m.group(1)) if not re.match(r'^\d', m.group(1)) else int(float(m.group(1)))
        if n is not None:
            found.add(n * (60 if m.group(2) != '分钟' else 1))
    if '半小时' in raw or '半个小时' in raw:
        found.add(30)
    return found


def check_event(structured, raw_text, *, now=None):
    """纠正事件分析里凭空补出的日期、数量、时长，返回 (修正后的结构化事件, findings)。"""
    now = (now or datetime.now(LOCAL_TZ)).astimezone(LOCAL_TZ)
    f = []
    update = {}
    missing = list(structured.missing_information)

    # Resolve only unambiguous dates/times. A missing or invalid part stays unknown.
    day = None
    clock = None
    reason = []
    full = list(_DATE_FULL.finditer(raw_text))
    md = list(_DATE_MD.finditer(raw_text))
    relatives = re.findall(r'前天|昨天|今天|今日|明天|后天', raw_text)
    try:
        if len(full) == 1 and not relatives:
            day = date(*(int(v) for v in full[0].groups()))
        elif not full and not md and len(relatives) == 1:
            day = now.date() + timedelta(days={'前天': -2, '昨天': -1, '今天': 0, '今日': 0, '明天': 1, '后天': 2}[relatives[0]])
        else:
            reason.append('发生日期缺失、不完整或存在多种表述')
    except ValueError:
        reason.append('发生日期无效')
    # ISO offsets must not be interpreted as another clock. Explicit zones need professional/manual normalization.
    time_text = re.sub(r'[+-]\d{2}:\d{2}', '', raw_text)
    clocks = list(_TIME_RE.finditer(time_text))
    if len(clocks) == 1 and not re.search(r'UTC|GMT|Z\b|[+-]\d{2}:\d{2}', raw_text, re.I):
        tm = clocks[0]
        hour, minute = int(tm.group(1)), (30 if tm.group(3) else int(tm.group(2) or 0))
        if '下午' in raw_text or '晚上' in raw_text:
            if 1 <= hour < 12: hour += 12
        if 0 <= hour < 24 and 0 <= minute < 60:
            clock = (hour, minute)
        else:
            reason.append('发生时刻无效')
    else:
        reason.append('发生时刻缺失、多义或带有需核对的时区')
    new = datetime(day.year, day.month, day.day, *clock, tzinfo=LOCAL_TZ) if day and clock else None
    old = structured.occurred_at
    update["occurred_at"] = new
    if new != old:
        update['occurred_at'] = new
        f.append(Finding('event_analysis', 'occurred_at', old.isoformat() if old else '未知',
                         '按明确原文解析为北京时间 ' + new.isoformat() if new else '原文时间无法可靠确定，已清除模型补出的时间',
                         'warn', 'repaired' if new else 'dropped'))
    if new is None:
        note = '发生时间待核实：' + '；'.join(reason or ['日期或时刻不明确']) + '，请由编制人员核实后填写'
        if note not in missing: missing.append(note)
        f.append(Finding('event_analysis', 'occurred_at', '待核实', note, 'warn', 'flag'))

    dur = structured.estimated_duration_minutes
    if dur is not None and dur not in raw_duration_minutes(raw_text):
        update['estimated_duration_minutes'] = None
        f.append(Finding('event_analysis', 'estimated_duration_minutes', f'{dur}分钟', '原文没有给出这个持续时间', 'warn', 'dropped'))

    segments = [s for s in re.split(r'[，。；,;\n]', raw_text) if s.strip()]
    nums = numbers(raw_text)
    kept = []
    for r in structured.available_resources:
        grounded = str(r.quantity) in nums and any(
            support(r.role, seg) > 0 and str(r.quantity) in numbers(seg) for seg in segments)
        if grounded:
            kept.append(r)
        else:
            f.append(Finding('event_analysis', 'available_resources', f'{r.role} {r.quantity}', '原文没有给出这个岗位的数量', 'warn', 'dropped'))
            note = f'{r.role}的可用数量原文未提供'
            if note not in missing:
                missing.append(note)
    if len(kept) != len(structured.available_resources):
        update['available_resources'] = kept
    if missing != list(structured.missing_information):
        update['missing_information'] = missing

    for fname, items in (('involved_roles', structured.involved_roles), ('affected_areas', structured.affected_areas)):
        for item in items:
            if support(item, raw_text) < 0.5:
                f.append(Finding('event_analysis', fname, item, '原文中几乎没有对应词句，属于模型推断', 'info', 'flag'))
    if structured.risk_level and not _LEVEL.search(raw_text):
        f.append(Finding('event_analysis', 'risk_level', structured.risk_level, '原文没有给出风险等级，由模型判断，须人工确认', 'info', 'flag'))
    return structured.model_copy(update=update), f


# ---------- 预案 ----------

def check_plan(plan, *, event_text, knowledge_text, role_names, extra_text=''):
    f = []
    evidence = ' '.join([event_text, knowledge_text, extra_text])
    body = {k: v for k, v in plan.model_dump().items() if k not in ('citations', 'title')}
    for fld in ('principles', 'phases', 'reporting', 'escalation_conditions', 'reinforcement_conditions',
                'recovery_conditions', 'termination_conditions', 'objectives', 'event_summary'):
        text = flatten(body.get(fld), skip=('phase_code', 'priority'))
        miss = unsupported_numbers(text, evidence)
        if miss:
            f.append(Finding('plan_generation', fld, '、'.join(miss), '这些数值在事件、选用依据和岗位资料里都找不到，是模型给的建议值，须人工确认', 'warn'))
    names = {*(r.role_name for r in plan.roles), *(r.role_name for r in plan.role_requirements)}
    outside = sorted(n for n in names if role_names and n not in role_names and '建议' not in n)
    if outside:
        f.append(Finding('plan_generation', 'roles', '、'.join(outside), '这些岗位不在岗位目录中；预案里可以有指挥、联络等组织角色，但下游生成任务时必须改派到目录内岗位', 'info'))
    loc = plan.event_summary.location
    if loc and support(loc, event_text) < 0.5:
        f.append(Finding('plan_generation', 'event_summary.location', loc, '事件概况中的地点与事件记录对不上', 'warn'))
    obj_text = flatten([plan.objectives, [p.actions for p in plan.phases], [p.target for p in plan.phases]])
    for goal in _event_goals(event_text):
        if support(goal, obj_text) < 0.3:
            f.append(Finding('plan_generation', 'objectives', goal, '事件分析提出的处置目标在预案目标和流程里没有体现', 'warn'))
    codes = [p.phase_code for p in plan.phases]
    if len(set(codes)) != len(codes):
        f.append(Finding('plan_generation', 'phases', '、'.join(codes), '阶段代码重复', 'warn'))
    return f


def _event_goals(event_text):
    m = re.search(r'"response_objectives"\s*:\s*(\[.*?\])', event_text, re.S)
    if not m:
        return []
    try:
        return [x for x in json.loads(m.group(1)) if isinstance(x, str)]
    except ValueError:
        return []


# ---------- 任务 ----------

def check_tasks(tasks, plan, role_names):
    f = []
    plan_text = flatten(plan.model_dump())
    plan_numbers = numbers(plan_text)
    codes = {p.phase_code for p in plan.phases}
    ids = [t.task_id for t in tasks]
    covered_phase = set()
    for t in tasks:
        if t.phase_code not in codes:
            f.append(Finding('task_generation', t.task_id, t.phase_code, '阶段代码在预案里不存在', 'warn'))
        else:
            covered_phase.add(t.phase_code)
        if role_names and t.role_name not in role_names:
            f.append(Finding('task_generation', t.task_id, t.role_name, '岗位不在岗位目录中', 'warn'))
        for d in t.dependencies:
            if d not in ids:
                f.append(Finding('task_generation', t.task_id, d, '依赖的任务不存在', 'warn'))
        if support(t.task_name, plan_text) < 0.4:
            f.append(Finding('task_generation', t.task_id, t.task_name, '任务名称在预案里找不到对应依据，可能是模型自行增加的任务', 'warn'))
        sec = (t.source_plan_section or '').strip()
        if not sec:
            f.append(Finding('task_generation', t.task_id, t.task_name, '没有标注依据的预案条款', 'info'))
        elif sec not in plan_text and support(sec, plan_text) < 0.5:
            f.append(Finding('task_generation', t.task_id, sec, '标注的预案条款在预案里找不到', 'warn'))
        miss = sorted(numbers(f'{t.action} {t.completion_criteria} {t.exception_action} {t.location}') - plan_numbers)
        if miss:
            f.append(Finding('task_generation', t.task_id, '、'.join(miss), '任务描述里的数值在预案里找不到', 'info'))
    for p in plan.phases:
        if p.phase_code not in covered_phase:
            f.append(Finding('task_generation', p.phase_code, p.phase_name, '预案阶段没有任何对应任务', 'warn'))
            continue
        phase_tasks = ' '.join(f'{t.task_name} {t.action}' for t in tasks if t.phase_code == p.phase_code)
        for a in p.actions:
            if support(a, phase_tasks) < 0.3:
                f.append(Finding('task_generation', p.phase_code, a, '预案动作在本阶段任务里没有体现', 'info'))
    return f


# ---------- 复盘报告 ----------

_ALL_OK = re.compile(r'无延误|均按时|全部按时|按时完成|全部完成|无取消|无临时调整')
_BAD = re.compile(r'存在延误|出现延误|延误较多|未完成|被取消')


def check_report(report, *, evidence_text, stats, real_times):
    f = []
    facts = [('effective_practices', s) for s in report.effective_practices] + [('problems', s) for s in report.problems] \
        + [('case_summary.lessons', s) for s in report.case_summary.lessons]
    advice = []
    for k, v in report.recommendations.model_dump().items():
        advice += [(f'recommendations.{k}', s) for s in v]
    # 系统统计里的数值及其百分比表达也是合法依据（例如完成率 1.0 写成"100%"）
    derived = {str(round(r.completion_rate * 100)) for r in report.role_statistics}
    derived |= {str(round(100 * stats.completed / stats.total))} if stats.total else set()
    ev_numbers = numbers(evidence_text) | numbers(stats.model_dump_json()) | derived
    for fld, s in facts:
        # 事实性陈述（有效做法、问题、经验教训）要有词面依据；改进建议本来就是建议，不要求
        if support(s, evidence_text) < 0.3:
            f.append(Finding('report_generation', fld, s, '与事件、预案、任务记录几乎没有词面重合，属于模型推断而非记录事实', 'info'))
    for fld, s in facts + advice:
        miss = sorted(numbers(s) - ev_numbers)
        if miss:
            f.append(Finding('report_generation', fld, s, '其中的数值（' + '、'.join(miss) + '）在依据里找不到', 'warn'))
        if (stats.delayed or stats.incomplete or stats.cancelled) and _ALL_OK.search(s):
            f.append(Finding('report_generation', fld, s, f'表述为全部顺利，但统计显示 延误{stats.delayed}/未完成{stats.incomplete}/取消{stats.cancelled}', 'warn'))
        if not (stats.delayed or stats.incomplete or stats.cancelled) and _BAD.search(s) and fld == 'problems':
            f.append(Finding('report_generation', fld, s, '表述存在延误或未完成，但统计显示没有', 'warn'))
    from app.services.report_time import report_time_key
    instants = {key for t in real_times if (key := report_time_key(t))}
    for e in report.timeline:
        stamp = report_time_key(e.time)
        if stamp and stamp not in instants:
            f.append(Finding('report_generation', 'timeline', f'{e.time} {e.description}', '这个时间点不是任何一条执行记录的实际时间', 'warn'))
    return f


# ---------- 风险报告 ----------

_PHONE = re.compile(r'(?<!\d)1[3-9]\d{9}(?!\d)|\d{3,4}-\d{7,8}')


def check_risk(output, *, sources, scene_text=''):
    by_id = {s['id']: s for s in sources}
    all_text = ' '.join(s.get('content', '') + ' ' + s.get('title', '') for s in sources)
    f = []
    for r in output.risks:
        claim = f'{r.name} {r.area} {r.cause}'
        cited = ' '.join(by_id[i]['content'] + ' ' + by_id[i]['title'] for i in r.source_ids if i in by_id)
        if support(claim, cited) < 0.12:
            f.append(Finding('risk_report_generation', r.name, ','.join(r.source_ids), '引用的资料与这条风险的论述词面重合很低，请核对引用是否真的支撑这条风险', 'info'))
        if scene_text and support(r.area, scene_text + ' ' + all_text) < 0.4:
            f.append(Finding('risk_report_generation', r.name, r.area, '风险区域在场地和活动资料里找不到', 'info'))
    text = flatten(output.model_dump(), skip=('source_ids',))
    if _PHONE.search(text):
        f.append(Finding('risk_report_generation', 'output', _PHONE.search(text).group(0), '输出里出现了电话号码，资料里不允许编造联系方式', 'block'))
    miss = unsupported_numbers(flatten([output.overview, output.resources, output.response]), all_text, allow=('1', '2', '3', '4', '5', '6', '7'))
    if miss:
        f.append(Finding('risk_report_generation', 'overview/resources/response', '、'.join(miss), '这些数值在活动、场地、岗位和核实资料里找不到', 'warn'))
    return f


# ---------- 教学辅导 ----------

_SCORE = re.compile(r'评分为|打\d+分|得\d+分|(?<![第前后约近])\d+\s*分(?!钟|之|别)')
_APPROVE = re.compile(r'(?:同意|予以|建议)(?:批准|通过)(?![或与、/和])')
_SAFE = re.compile(r'可以放行|可放行|通行已安全|通行是安全|可安全通行|现场已安全|已确认安全|已确认现场安全|不存在风险')
_NEG = re.compile(r'[不未无勿别避免禁止不得不能不要]')
_QUOTE = re.compile(r"[\u2018\u201c'\"「]([^'\"\u2019\u201d」]{4,60})[\u2019\u201d'\"」]")


def _affirmed(pattern, s):
    """命中且前面 6 个字内没有否定词，才算在肯定地宣称。"""
    return any(not _NEG.search(s[max(0, m.start() - 6):m.start()]) for m in pattern.finditer(s))


def check_coach(output, *, initial, materials=''):
    f = []
    for fld in ('observations', 'questions', 'suggestions'):
        for s in getattr(output, fld):
            if _SCORE.search(s) or _affirmed(_APPROVE, s):
                f.append(Finding('teaching_coach', fld, s, '教学辅导不得批准、评分或给出等级', 'block'))
            elif _affirmed(_SAFE, s):
                f.append(Finding('teaching_coach', fld, s, '教学辅导不得宣称现场安全', 'warn'))
    pool = clean(f'{initial} {materials}')
    for s in output.observations:
        if not s.startswith('initial'):
            continue
        for q in _QUOTE.findall(s):
            if clean(q) not in pool:
                f.append(Finding('teaching_coach', 'observations', s, f'观察里用引号引用的“{q}”既不在学生初稿里，也不在情境和任务书里', 'warn'))
    return f


# ---------- 经验 ----------

def check_experience(draft, source):
    f = []
    src_text = flatten(source)
    src_ids, src_times = ids_in(src_text), timestamps_in(src_text)
    out = f'{draft.title} {draft.content} {draft.scope}'
    for i in sorted(ids_in(out) - src_ids):
        f.append(Finding('experience', 'content', i, '经验里引用了来源任务记录中不存在的编号', 'block'))
    for t in sorted(timestamps_in(out) - src_times):
        f.append(Finding('experience', 'content', t, '经验里出现了来源记录中没有的时间点', 'block'))
    miss = sorted(numbers(out) - numbers(src_text) - {'1', '2', '3', '4', '5', '6', '7', '8', '9', '10'})
    if miss:
        f.append(Finding('experience', 'content', '、'.join(miss), '经验里的数值在来源任务记录里找不到', 'warn'))
    return f


def as_checks(findings):
    """转成风险报告页已有的"检查项"格式（name/passed/detail）。"""
    if not findings:
        return [{'name': '输出与依据对应', 'passed': True, 'detail': '词面与数值层面的对应校验未发现问题；不代表引用真正支撑结论，仍需人工核对'}]
    return [{'name': '输出与依据对应：' + f['field'][:24], 'passed': False,
             'detail': f"{f['claim'][:60]}——{f['reason']}"} for f in findings]
