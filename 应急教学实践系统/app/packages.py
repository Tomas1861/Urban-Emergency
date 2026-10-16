"""Versioned exchange-package validation. Imported approval is never trusted."""
from copy import deepcopy
import math


def _text(v):
    return isinstance(v, str) and bool(v.strip())


def _validate_package(p):
    errors = []
    if not isinstance(p, dict):
        return ['案例包必须是JSON对象']
    if p.get('schema_version') != 1:
        errors.append('仅支持 schema_version=1')
    for key in ('package_id', 'title', 'course'):
        if not _text(p.get(key)):
            errors.append(f'{key} 不能为空')
    if not isinstance(p.get('version'), int) or isinstance(p.get('version'), bool) or p.get('version', 0) < 1:
        errors.append('version 必须是正整数')
    if p.get('kind') not in ('real', 'synthetic'):
        errors.append('kind 必须为real或synthetic')
    if p.get('mode') not in ('discussion', 'focused', 'roles'):
        errors.append('mode 无效')
    if not isinstance(p.get('minutes'), int) or isinstance(p.get('minutes'), bool) or not 1 <= p.get('minutes', 0) <= 1440:
        errors.append('课时应为1至1440分钟')
    if not isinstance(p.get('objectives'), list) or not p.get('objectives') or not all(_text(x) for x in p['objectives']):
        errors.append('至少填写一个明确的课程目标')
    lists = {}
    for key in ('stages', 'materials', 'tasks', 'source_versions'):
        if not isinstance(p.get(key), list):
            errors.append(f'{key} 必须是数组')
            lists[key] = []
        else:
            lists[key] = p[key]
    ids = {}
    for key in ('stages', 'materials', 'tasks'):
        items = lists[key]
        if not items:
            errors.append(f'{key} 不能为空')
        ids[key] = set()
        for item in items:
            if not isinstance(item, dict) or not _text(item.get('id')):
                errors.append(f'{key}中的每项须有id'); continue
            if item['id'] in ids[key]:
                errors.append(f'{key}存在重复id: {item["id"]}')
            ids[key].add(item['id'])
            if not _text(item.get('title')):
                errors.append(f'{key}/{item["id"]} 缺少title')
    stage_index = {}
    for i, stage in enumerate(lists['stages']):
        if not isinstance(stage, dict): continue
        stage_index[stage.get('id')] = i
        if stage.get('order') != i + 1:
            errors.append('stages必须按order从1连续排列')
    source_index = {}
    for source in lists['source_versions']:
        if not isinstance(source, dict) or not _text(source.get('id')) or (not isinstance(source.get('version'), int) or isinstance(source.get('version'), bool) or source.get('version', 0) < 1):
            errors.append('来源版本必须包含id和整数version'); continue
        source_key = (source['id'], source['version'])
        if source_key in source_index:
            errors.append('source_versions有重复来源版本')
        source_index[source_key] = source
        if not _text(source.get('title')):
            errors.append('来源缺少title')
        if not isinstance(source.get('segments'), list):
            errors.append(f'来源{source["id"]}缺少定位segments')
        else:
            for segment in source['segments']:
                if not isinstance(segment, dict) or not _text(segment.get('locator')) or not _text(segment.get('text')):
                    errors.append('来源段落必须包含locator及text')
    def check_refs(refs, where):
        if not isinstance(refs, list):
            errors.append(f'{where} source_refs须为数组'); return
        for ref in refs:
            if not isinstance(ref, dict):
                errors.append(f'{where}引用格式错误'); continue
            src = source_index.get((ref.get('source_id'), ref.get('version')))
            if not src:
                errors.append(f'{where}引用不存在的来源版本'); continue
            locators = {s.get('locator') for s in src.get('segments', []) if isinstance(s, dict)}
            if ref.get('locator') not in locators:
                errors.append(f'{where}引用不能定位到原文')
    materials = {}
    for material in lists['materials']:
        if not isinstance(material, dict): continue
        mid = material.get('id', '?'); materials[mid] = material
        if material.get('stage_id') not in ids['stages']:
            errors.append(f'材料{mid}引用不存在的阶段')
        if material.get('visibility') not in ('student', 'teacher'):
            errors.append(f'材料{mid}可见范围无效')
        if not _text(material.get('text')):
            errors.append(f'材料{mid}正文不能为空')
        if not isinstance(material.get('synthetic'), bool):
            errors.append(f'材料{mid}必须明确synthetic教学设定标记')
        check_refs(material.get('source_refs', []), f'材料{mid}')
        if p.get('kind') == 'real' and material.get('synthetic') is False and not material.get('source_refs'):
            errors.append(f'真实材料{mid}必须引用来源')
    for task in lists['tasks']:
        if not isinstance(task, dict): continue
        tid = task.get('id', '?')
        if task.get('stage_id') not in ids['stages']:
            errors.append(f'任务{tid}引用不存在阶段')
        for key in ('prompt', 'goal', 'deliverable', 'teacher_guide'):
            if not _text(task.get(key)):
                errors.append(f'任务{tid}缺少{key}')
        if task.get('work_type') not in ('individual', 'group'):
            errors.append(f'任务{tid}work_type无效')
        for key in ('required', 'ai_allowed'):
            if not isinstance(task.get(key), bool):
                errors.append(f'任务{tid}须明确{key}')
        mins = task.get('minutes')
        if not isinstance(mins, int) or isinstance(mins, bool) or not 1 <= mins <= 1440:
            errors.append(f'任务{tid}时限无效')
        mids = task.get('material_ids')
        if not isinstance(mids, list) or not mids:
            errors.append(f'任务{tid}至少关联一份可见材料'); mids = []
        for mid in mids:
            if not isinstance(mid, str) or mid not in materials:
                errors.append(f'任务{tid}引用不存在的材料'); continue
            material = materials[mid]
            if material.get('visibility') != 'student':
                errors.append(f'任务{tid}不能要求学生查看教师材料')
            if stage_index.get(material.get('stage_id'), 999) > stage_index.get(task.get('stage_id'), -1):
                errors.append(f'任务{tid}引用尚未开放的未来材料')
        rubric = task.get('rubric')
        if not isinstance(rubric, list) or not rubric:
            errors.append(f'任务{tid}缺少评分量规')
        else:
            for row in rubric:
                if not isinstance(row, dict) or not _text(row.get('label')):
                    errors.append(f'任务{tid}评分量规缺少说明'); continue
                score = row.get('max_score')
                if not isinstance(score, (int, float)) or isinstance(score, bool) or not math.isfinite(score) or not 0 < score <= 100:
                    errors.append(f'任务{tid}评分上限应为1至100')
        check_refs(task.get('source_refs', []), f'任务{tid}')
    if not _text(p.get('teacher_guide')):
        errors.append('缺少教师指导说明')
    if not isinstance(p.get('analysis'), dict):
        errors.append('analysis必须为对象')
    else:
        for where, refs in iter_source_refs(p['analysis']):
            check_refs(refs, where)
    return errors


def iter_source_refs(node, where='分析'):
    """Yield (location, refs) for every `source_refs` entry nested anywhere in an analysis."""
    if isinstance(node, dict):
        for key, value in node.items():
            if key == 'source_refs': yield where, value
            else: yield from iter_source_refs(value, f'{where}.{key}')
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from iter_source_refs(value, f'{where}[{index}]')


def validate_package(package):
    """Reject malformed nested input as validation errors rather than internal errors."""
    try:
        return _validate_package(package)
    except (TypeError, KeyError, ValueError, AttributeError, OverflowError):
        return ['案例包字段类型或引用结构无效，请按格式模板核对id、阶段、来源和任务数组']


def make_sample_package():
    return deepcopy({
        'schema_version': 1, 'package_id': 'pkg_demo_rain', 'version': 1,
        'title': '户外活动遇到天气变化', 'kind': 'synthetic', 'course': '应急管理案例分析',
        'objectives': ['区分事实、推断与未知', '比较方案并说明依据', '根据新证据修订判断'],
        'minutes': 90, 'mode': 'discussion',
        'stages': [{'id': 's1', 'title': '初始研判', 'order': 1}, {'id': 's2', 'title': '动态修订', 'order': 2}],
        'materials': [
            {'id': 'm1', 'title': '现场信息摘录（教学设定）', 'text': '某校园户外活动正在进行，天气预报提示可能出现强降雨。现场报告A称东侧通道有积水，报告B称通道仍可缓慢通行。人数、积水深度、通道容量尚无核实记录。现有安保2组、志愿者1组。以上全部为教学设定。', 'stage_id': 's1', 'visibility': 'student', 'source_refs': [], 'synthetic': True},
            {'id': 'm2', 'title': '第二轮反馈（教学设定）', 'text': '新增反馈：东侧通道积水增加，部分通信中断。一组报告“已清理”，但没有照片、积水深度、复核人员或通行条件记录。另一组报告仍有人滞留。以上全部为教学设定。', 'stage_id': 's2', 'visibility': 'student', 'source_refs': [], 'synthetic': True},
            {'id': 'm_teacher', 'title': '教师参考与追问', 'text': '无容量依据不能确定限流人数；“已清理”不等于满足恢复通行条件。允许合理地暂停、补证或退回。评价学生证据和理由，不按固定措辞给分。', 'stage_id': 's2', 'visibility': 'teacher', 'source_refs': [], 'synthetic': True}],
        'tasks': [
            {'id': 't1', 'title': '事实与未知表', 'prompt': '分别列出材料事实、相互矛盾的信息和仍需核实的信息，并说明应向谁核实。', 'goal': '区分事实、推断与未知', 'stage_id': 's1', 'material_ids': ['m1'], 'deliverable': '事实｜材料依据｜未知或冲突｜核实对象', 'rubric': [{'label': '依据与来源清楚', 'max_score': 50}, {'label': '冲突及补证方法合理', 'max_score': 50}], 'teacher_guide': '对信息不足保持谨慎，不能编造现场人数与容量。不同合理补证方案均可接受。', 'work_type': 'individual', 'required': True, 'ai_allowed': True, 'minutes': 15, 'source_refs': []},
            {'id': 't2', 'title': '风险排序与方案比较', 'prompt': '提出至少两种行动方案，比较适用条件、风险和所需资源，给出当前选择及理由。', 'goal': '比较方案并说明依据', 'stage_id': 's1', 'material_ids': ['m1'], 'deliverable': '方案｜证据｜适用条件｜风险｜选择理由', 'rubric': [{'label': '比较有依据', 'max_score': 50}, {'label': '边界和权衡充分', 'max_score': 50}], 'teacher_guide': '可接受暂停、调查后再判断、改变路线等有依据的方案；不把某一种表达当唯一答案。', 'work_type': 'individual', 'required': True, 'ai_allowed': True, 'minutes': 20, 'source_refs': []},
            {'id': 't3', 'title': '动态修订与任务交接', 'prompt': '根据新增反馈修订原有判断，列出改变了什么、依据是什么，以及任务负责人、交接和验收条件。', 'goal': '根据新证据修订判断', 'stage_id': 's2', 'material_ids': ['m1', 'm2'], 'deliverable': '原判断｜新证据｜修订理由｜责任人｜交接与验收条件', 'rubric': [{'label': '修订逻辑清楚', 'max_score': 50}, {'label': '交接和验收可检验', 'max_score': 50}], 'teacher_guide': '检查“已清理”的证据是否充分；合理退回补证可以获得良好评价。', 'work_type': 'individual', 'required': True, 'ai_allowed': True, 'minutes': 20, 'source_refs': []}],
        'teacher_guide': '全部为合成教学情境。先锁定个人初稿，再按需使用提示；评价依据、判断、协作、反思，不以接受AI建议作为得分条件。',
        'analysis': {'overview': '合成强降雨案例，用于本科课堂，不代表真实事件。', 'unknowns': ['人数、积水深度与通道容量未提供']},
        'source_versions': [], 'reviews': [],
    })
