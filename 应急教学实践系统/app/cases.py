"""Teacher preparation, independent review and versioned package exchange."""
import base64
import hashlib
import json
from copy import deepcopy
from datetime import datetime, timezone
from fastapi import APIRouter, Body, Depends, File, UploadFile
from fastapi.responses import Response
from starlette.concurrency import run_in_threadpool
from .core import (audit, check_rev, current_user, fail, get_doc, list_docs, new_id,
                   nonempty, now, require_roles, save_doc, transaction)
from .analysis import (MAX_UPLOAD, convert_package, generate_analysis, parse_source,
                       source_snapshot, text_segments)
from .packages import validate_package, iter_source_refs

router = APIRouter()


def _viewable(case, user):
    require_roles(user, 'teacher', 'reviewer')
    if user['id'] != case['owner'] and user['id'] not in case.get('reviewers', []):
        fail(403, '只能查看自己编制或被分派审核的案例')
    return case


def _editable(case, user, body=None):
    require_roles(user, 'teacher')
    if case['owner'] != user['id']:
        fail(403, '只有编制者可以修改案例')
    if case.get('status') in ('approved', 'review'):
        fail(409, '审核中或已批准的版本不能编辑；审核退回后可修改，已批准请复制新版本')
    if body is not None: check_rev(case, body)
    return case


def _invalidate(case, reason, source_id=None):
    case['status'] = 'draft'
    case['analysis_confirmed'] = False
    case['analysis_needs_review'] = True
    case['package_needs_review'] = bool(case.get('package'))
    facts = case.get('analysis', {}).get('facts', [])
    facts = facts if isinstance(facts, list) else []
    for candidate in case.get('candidates', []):
        if not candidate.get('adopted_at'): candidate['stale'] = True
    tasks = case.get('package', {}).get('tasks', [])
    materials = {m['id']: m for m in case.get('package', {}).get('materials', []) if isinstance(m, dict) and isinstance(m.get('id'), str)}
    def depends(item):
        if not isinstance(item, dict): return False
        refs = item.get('source_refs', [])
        return not source_id or (isinstance(refs, list) and any(isinstance(r, dict) and r.get('source_id') == source_id for r in refs))
    analysis = case.get('analysis', {}) if isinstance(case.get('analysis'), dict) else {}
    items = [{'section': section, 'index': index, 'id': item.get('id'), 'text': str(item.get('text', ''))[:80]}
             for section, entries in analysis.items() if section != 'facts' and isinstance(entries, list)
             for index, item in enumerate(entries) if isinstance(item, dict) and depends(item)] if source_id else []
    impact = {'at': now(), 'source_id': source_id, 'reason': reason,
              'analysis_ids': [f.get('id') for f in facts if depends(f)], 'analysis_items': items,
              'task_ids': [t.get('id') for t in tasks if depends(t) or any(depends(materials.get(mid, {})) for mid in t.get('material_ids', []) if isinstance(mid, str))],
              'notice': '已有课堂使用冻结副本，不会被自动更新；教师需核对分析、材料与任务。'}
    case.setdefault('impacts', []).append(impact)
    case['review_round'] = None
    return impact


def _source(case, sid):
    for source in case.get('sources', []):
        if source['id'] == sid: return source
    fail(404, '来源不存在')


def _snapshot_versions(case):
    return [{'source_id': s['id'], 'version': s['version']} for s in case.get('sources', []) if s.get('confirmed')]


FACT_STATUSES = ('material_record', 'cross_checked', 'conflicting', 'unverified')


def _fact_status_errors(fact, analysis):
    """Fact-level check state is stored apart from source category and version state."""
    status = fact.get('status')
    if status is None: return []
    if status not in FACT_STATUSES: return [f'事实{fact.get("id")}核对状态无效']
    errors = []
    if status == 'cross_checked' and not str(fact.get('check_note') or '').strip():
        errors.append(f'事实{fact.get("id")}标记为已核对时须填写核对说明')
    if status == 'conflicting':
        known = {c.get('id') for c in analysis.get('conflicts', []) if isinstance(c, dict)} if isinstance(analysis.get('conflicts'), list) else set()
        ids = fact.get('conflict_ids')
        if not isinstance(ids, list) or not ids or not set(ids) <= known:
            errors.append(f'事实{fact.get("id")}标记为存在冲突时须关联已有的冲突条目')
    return errors


def _analysis_errors(case):
    analysis = case.get('analysis')
    if not isinstance(analysis, dict) or not analysis:
        return ['请先编辑或采用分析候选']
    sources = {(s['id'], s['version']): s for s in case.get('sources', []) if s.get('confirmed')}
    errors = []
    if not isinstance(analysis.get('facts', []), list):
        return ['分析facts必须是数组']
    for fact in analysis.get('facts', []):
        if not isinstance(fact, dict):
            errors.append('事实条目必须是对象'); continue
        if case.get('kind') == 'real' and fact.get('classification', 'material_record') == 'material_record' and not fact.get('source_refs'):
            errors.append('真实材料记载必须绑定来源定位')
        errors.extend(_fact_status_errors(fact, analysis))
    # Every section (risks, timeline, lessons, decisions, ...) may cite sources; check them all.
    for where, refs in iter_source_refs(analysis):
        if not isinstance(refs, list):
            errors.append(f'{where}的source_refs须为数组'); continue
        for ref in refs:
            if not isinstance(ref, dict) or not isinstance(ref.get('source_id'), str) or not isinstance(ref.get('version'), int):
                errors.append(f'{where}分析引用格式无效'); continue
            source = sources.get((ref['source_id'], ref['version']))
            if not source or ref.get('locator') not in [p['locator'] for p in source.get('segments', [])]:
                errors.append(f'{where}引用了未确认、已过期或不存在的来源位置')
    return errors


def _case_base(user, title, kind, purpose=''):
    return {'id': new_id('case'), 'owner': user['id'], 'title': title, 'kind': kind, 'purpose': purpose,
            'status': 'draft', 'sources': [], 'analysis': {}, 'candidates': [], 'package': {},
            'reviewers': [], 'reviews': [], 'impacts': [], 'analysis_confirmed': False,
            'analysis_needs_review': False, 'package_needs_review': False}


@router.get('/cases')
def cases(archived: bool = False, user=Depends(current_user)):
    require_roles(user, 'teacher', 'reviewer')
    with transaction() as c:
        return [d for d in list_docs(c, 'case') if (d['owner'] == user['id'] or user['id'] in d.get('reviewers', [])) and (archived or not d.get('archived'))]


@router.post('/cases')
def create_case(body: dict = Body(...), user=Depends(current_user)):
    require_roles(user, 'teacher')
    title = nonempty(body.get('title'), '案例标题', 200)
    if body.get('kind') not in ('real', 'synthetic'): fail(422, '请选择真实案例或合成情境')
    with transaction() as c:
        case = save_doc(c, 'case', _case_base(user, title, body['kind'], str(body.get('purpose') or '')[:5000]))
        audit(c, user, 'case.create', case['id'])
        return case


@router.post('/cases/{cid}/archive')
def archive_case(cid: str, body: dict = Body(default={}), user=Depends(current_user)):
    require_roles(user, 'teacher')
    flag = body.get('archived', True)
    if not isinstance(flag, bool): fail(422, 'archived必须是布尔值')
    with transaction() as c:
        case = get_doc(c, 'case', cid)
        if case['owner'] != user['id']: fail(403, '只有编制者可以归档案例')
        if case.get('status') == 'review': fail(409, '审核中的案例不能归档')
        # Archiving is a visibility flag: frozen classroom copies and review history stay untouched.
        case['archived'] = flag
        save_doc(c, 'case', case)
        audit(c, user, 'case.archive' if flag else 'case.unarchive', cid)
        return case


@router.get('/cases/{cid}')
def read_case(cid: str, user=Depends(current_user)):
    with transaction() as c:
        case = _viewable(get_doc(c, 'case', cid), user)
        if case['owner'] != user['id']: case.pop('annotations', None)  # teacher-private notes are not shown to reviewers
        return case


@router.put('/cases/{cid}')
def update_case(cid: str, body: dict = Body(...), user=Depends(current_user)):
    with transaction() as c:
        case = _editable(get_doc(c, 'case', cid), user, body)
        if 'title' in body: case['title'] = nonempty(body['title'], '案例标题', 200)
        if 'purpose' in body: case['purpose'] = str(body['purpose'])[:5000]
        if 'analysis' in body:
            if not isinstance(body['analysis'], dict): fail(422, '分析必须是JSON对象')
            case['analysis_history'] = case.get('analysis_history', []) + [{'analysis': deepcopy(case.get('analysis', {})), 'at': now(), 'reason': 'teacher_edit'}]
            case['analysis'] = deepcopy(body['analysis'])
            _invalidate(case, '教师编辑分析，需重新确认')
        if 'package' in body:
            errors = validate_package(body['package'])
            if errors: fail(422, '；'.join(errors))
            case['package'] = deepcopy(body['package'])
            case['package']['reviews'] = []
            case['package_needs_review'] = False
            case['impacts_ack_tasks'] = now()
            case['status'] = 'confirmed' if case.get('analysis_confirmed') else 'draft'
            case['review_round'] = None
        save_doc(c, 'case', case, body['expected_rev'])
        audit(c, user, 'case.edit', cid, {'fields': list(body.keys())})
        return case


@router.post('/cases/{cid}/sources')
def add_source(cid: str, body: dict = Body(...), user=Depends(current_user)):
    title = nonempty(body.get('title'), '来源标题', 300)
    text = nonempty(body.get('text'), '来源正文', 500000)
    with transaction() as c:
        case = _editable(get_doc(c, 'case', cid), user, body if 'expected_rev' in body else None)
        source = {'id': new_id('src'), 'version': 1, 'title': title, 'text': text,
                  'category': str(body.get('category') or 'other')[:100],
                  'verification': str(body.get('verification') or 'unverified')[:100],
                  'published_at': str(body.get('published_at') or '')[:100], 'event_at': str(body.get('event_at') or '')[:100],
                  'url': str(body.get('url') or '')[:2000], 'segments': text_segments(text),
                  'warnings': ['粘贴正文未自动核实出处，请对照原始材料确认。'], 'confirmed': False, 'history': [], 'created_at': now()}
        case.setdefault('sources', []).append(source)
        _invalidate(case, '新增来源，请核对解析后重新确认分析', source['id'])
        save_doc(c, 'case', case)
        audit(c, user, 'source.add', cid, {'source_id': source['id']})
        return case


@router.post('/cases/{cid}/upload')
async def upload_source(cid: str, file: UploadFile = File(...), user=Depends(current_user)):
    with transaction() as c: _editable(get_doc(c, 'case', cid), user)
    data = await file.read(MAX_UPLOAD + 1)
    filename = (file.filename or '未知文件').replace('\\', '/').rsplit('/', 1)[-1][:300]
    parsed = await run_in_threadpool(parse_source, filename, data)
    with transaction() as c:
        case = _editable(get_doc(c, 'case', cid), user)
        attachment_id = new_id('file')
        save_doc(c, 'source_file', {'id': attachment_id, 'owner': user['id'], 'filename': filename, 'content_type': file.content_type or 'application/octet-stream', 'content_base64': base64.b64encode(data).decode()})
        source = {'id': new_id('src'), 'version': 1, 'title': filename, 'category': 'uploaded_document',
                  'verification': 'unverified', 'published_at': '', 'event_at': '', 'url': '',
                  'confirmed': False, 'history': [], 'created_at': now(), 'original_file': {'id': attachment_id, 'filename': filename, 'size': len(data), 'source_version': 1}, **parsed}
        case.setdefault('sources', []).append(source)
        _invalidate(case, '上传新来源，请核对解析预览和未读取部分', source['id'])
        save_doc(c, 'case', case)
        audit(c, user, 'source.upload', cid, {'source_id': source['id'], 'filename': filename})
        return dict(source, case_rev=case['rev'])


@router.get('/cases/{cid}/sources/{sid}/download')
def download_source(cid: str, sid: str, current: bool = False, user=Depends(current_user)):
    from urllib.parse import quote
    with transaction() as c:
        case = _viewable(get_doc(c, 'case', cid), user)
        source = _source(case, sid)
        metadata = source.get('original_file')
        if metadata and not (current and source['version'] > metadata.get('source_version', 1)):
            file = get_doc(c, 'source_file', metadata['id'])
            if file['owner'] != case['owner']:
                fail(403, '附件不属于本案例编制者')
            data = base64.b64decode(file['content_base64'])
            filename = file['filename']
        else:
            data = source.get('text', '').encode('utf-8')
            filename = source['title'] + (f'-v{source["version"]}' if metadata else '') + '.txt'
        # Always download: no active HTML/SVG content is served inline.
        return Response(data, media_type='application/octet-stream',
                        headers={'Content-Disposition': "attachment; filename*=UTF-8''" + quote(filename),
                                 'X-Content-Type-Options': 'nosniff',
                                 'X-Source-Version': str(metadata['source_version'] if metadata and not (current and source['version'] > metadata.get('source_version', 1)) else source['version'])})


@router.post('/cases/{cid}/sources/{sid}/confirm')
def confirm_source(cid: str, sid: str, body: dict = Body(default={}), user=Depends(current_user)):
    with transaction() as c:
        case = _editable(get_doc(c, 'case', cid), user, body if 'expected_rev' in body else None)
        source = _source(case, sid)
        if not source.get('segments'): fail(422, '未读到正文，不能确认；请粘贴或补录文字')
        source.update(confirmed=True, confirmed_by=user['id'], confirmed_at=now())
        source['confirmation_note'] = str(body.get('note') or '已核对解析预览；解析确认不等于事实已交叉核实')[:2000]
        save_doc(c, 'case', case)
        audit(c, user, 'source.confirm', cid, {'source_id': sid, 'version': source['version']})
        return case


@router.put('/cases/{cid}/sources/{sid}')
def revise_source(cid: str, sid: str, body: dict = Body(...), user=Depends(current_user)):
    text = nonempty(body.get('text'), '修订正文', 500000)
    with transaction() as c:
        case = _editable(get_doc(c, 'case', cid), user, body)
        source = _source(case, sid)
        source.setdefault('history', []).append(source_snapshot(source))
        source.update(text=text, segments=text_segments(text), version=source['version'] + 1, confirmed=False,
                      warnings=['此版本由教师修订，请重新核对正文与来源。'], updated_at=now())
        for key in ('category', 'verification', 'published_at', 'event_at', 'url'):
            if key in body: source[key] = str(body[key])[:2000]
        if source.get('original_file'):
            # The uploaded file still belongs to its own version; say so instead of implying it matches the revised text.
            source['original_file']['superseded_by_version'] = source['version']
        impact = _invalidate(case, '来源已更新，旧分析和题目可能受影响', sid)
        source['impact'] = impact
        save_doc(c, 'case', case, body['expected_rev'])
        audit(c, user, 'source.revise', cid, {'source_id': sid, 'version': source['version']})
        return case


@router.post('/cases/{cid}/facts/{fid}/status')
def set_fact_status(cid: str, fid: str, body: dict = Body(...), user=Depends(current_user)):
    status = body.get('status')
    if status not in FACT_STATUSES: fail(422, '核对状态须为：材料记载、已核对、存在冲突、待核实')
    note = str(body.get('check_note') or '').strip()[:2000]
    with transaction() as c:
        case = _editable(get_doc(c, 'case', cid), user, body)
        analysis = case.get('analysis') or {}
        fact = next((f for f in analysis.get('facts', []) if isinstance(f, dict) and f.get('id') == fid), None)
        if not fact: fail(404, '事实条目不存在')
        if status == 'cross_checked' and not note: fail(422, '标记为已核对须填写核对说明')
        case['analysis_history'] = case.get('analysis_history', []) + [{'analysis': deepcopy(analysis), 'at': now(), 'reason': 'fact_status'}]
        conflicts = analysis.setdefault('conflicts', [])
        if not isinstance(conflicts, list): fail(422, '分析conflicts必须是数组')
        for old_id in fact.get('conflict_ids', []):  # leaving "conflicting" detaches this fact from its entries
            for conflict in conflicts:
                if isinstance(conflict, dict) and conflict.get('id') == old_id and fid in conflict.get('fact_ids', []):
                    conflict['fact_ids'] = [x for x in conflict['fact_ids'] if x != fid]
        fact['conflict_ids'] = []
        if status == 'conflicting':
            ids = body.get('conflict_ids') or []
            known = {x.get('id') for x in conflicts if isinstance(x, dict)}
            if not isinstance(ids, list) or not set(ids) <= known: fail(422, '关联的冲突条目不存在')
            if not ids:
                if not note: fail(422, '标记为存在冲突须说明冲突内容或关联已有冲突条目')
                entry = {'id': new_id('conflict'), 'text': note, 'fact_ids': [], 'classification': 'material_record', 'source_refs': deepcopy(fact.get('source_refs', []))}
                conflicts.append(entry); ids = [entry['id']]
            for conflict in conflicts:
                if isinstance(conflict, dict) and conflict.get('id') in ids and fid not in conflict.setdefault('fact_ids', []):
                    conflict['fact_ids'].append(fid)
            fact['conflict_ids'] = list(ids)
        fact.update(status=status, check_note=note, checked_by=user['id'], checked_at=now())
        _invalidate(case, f'事实{fid}核对状态更新为{status}，需重新确认')
        save_doc(c, 'case', case)
        audit(c, user, 'fact.status', cid, {'fact_id': fid, 'status': status})
        return case


@router.post('/cases/{cid}/impacts/acknowledge')
def acknowledge_impacts(cid: str, body: dict = Body(...), user=Depends(current_user)):
    """Teacher confirms they have re-checked the items listed by source-change impacts."""
    scope = body.get('scope')
    if scope not in ('analysis', 'tasks'): fail(422, 'scope须为analysis或tasks')
    with transaction() as c:
        case = _editable(get_doc(c, 'case', cid), user, body)
        case['impacts_ack_' + scope] = now()
        if scope == 'tasks': case['package_needs_review'] = False
        save_doc(c, 'case', case)
        audit(c, user, 'impact.ack', cid, {'scope': scope})
        return case


@router.post('/cases/{cid}/annotations')
def add_annotation(cid: str, body: dict = Body(...), user=Depends(current_user)):
    """Private teacher notes on an analysis section or item; they never enter exported packages or invalidate confirmation."""
    require_roles(user, 'teacher')
    target = nonempty(body.get('target'), '批注对象', 200)
    text = nonempty(body.get('text'), '批注内容', 5000)
    with transaction() as c:
        case = get_doc(c, 'case', cid)
        if case['owner'] != user['id']: fail(403, '只有编制者可以批注')
        item = {'id': new_id('note'), 'target': target, 'text': text, 'user_id': user['id'], 'at': now()}
        case.setdefault('annotations', []).append(item)
        save_doc(c, 'case', case)
        audit(c, user, 'annotation.add', cid, {'target': target})
        return case


@router.delete('/cases/{cid}/annotations/{aid}')
def delete_annotation(cid: str, aid: str, user=Depends(current_user)):
    require_roles(user, 'teacher')
    with transaction() as c:
        case = get_doc(c, 'case', cid)
        if case['owner'] != user['id']: fail(403, '只有编制者可以删除批注')
        before = len(case.get('annotations', []))
        case['annotations'] = [x for x in case.get('annotations', []) if x['id'] != aid]
        if len(case['annotations']) == before: fail(404, '批注不存在')
        save_doc(c, 'case', case)
        return case


@router.post('/cases/{cid}/analyze')
async def analyze_case(cid: str, body: dict = Body(...), user=Depends(current_user)):
    with transaction() as c:
        case = _editable(get_doc(c, 'case', cid), user, body)
        if not any(s.get('confirmed') for s in case.get('sources', [])):
            fail(422, '请先添加正文并确认至少一份来源解析；也可直接手工编辑分析')
        if any(not s.get('confirmed') for s in case.get('sources', [])):
            fail(422, '仍有未确认的来源，请先核对解析预览')
        section = body.get('section')
        if section is not None and section not in ('overview', 'facts', 'timeline', 'issues', 'risks', 'decisions', 'lessons', 'teaching', 'unknowns', 'conflicts', 'assumptions'):
            fail(422, '不支持的分析部分')
        base_rev = case['rev']
        versions = _snapshot_versions(case)
        last = (case.get('candidates') or [None])[-1]
        # A double click or retry right after a candidate was saved returns it instead of creating a duplicate.
        if (last and body.get('force_new') is not True and not last.get('adopted_at') and last.get('section') == section
                and last.get('base_rev', -1) + 1 == case['rev'] and last.get('source_versions') == versions
                and (datetime.now(timezone.utc) - datetime.fromisoformat(last['created_at'])).total_seconds() < 120):
            return case
    result = await run_in_threadpool(generate_analysis, case, section)
    with transaction() as c:
        current = get_doc(c, 'case', cid)
        if current['owner'] != user['id']: fail(403, '没有保存此候选的权限')
        candidate = {'id': new_id('candidate'), 'analysis': {section: result.get(section)} if section else result,
                     'section': section, 'source_versions': versions, 'base_rev': base_rev,
                     'provider': result.get('provider'), 'provider_label': result.get('provider_label'),
                     'notice': result.get('generation_notice', ''), 'stale': current['rev'] != base_rev,
                     'created_at': now()}
        if current.get('status') in ('review', 'approved'):
            fail(409, '生成期间案例已提交或批准，未覆盖；请在新版本重新生成')
        current.setdefault('candidates', []).append(candidate)
        save_doc(c, 'case', current)
        audit(c, user, 'analysis.candidate', cid, {'candidate_id': candidate['id'], 'stale': candidate['stale']})
        return current


@router.post('/cases/{cid}/candidates/{candidate_id}/adopt')
def adopt_candidate(cid: str, candidate_id: str, body: dict = Body(...), user=Depends(current_user)):
    with transaction() as c:
        case = _editable(get_doc(c, 'case', cid), user, body)
        candidate = next((x for x in case.get('candidates', []) if x['id'] == candidate_id), None)
        if not candidate: fail(404, '候选不存在')
        if candidate.get('adopted_at'): fail(409, '该候选已经采用')
        if candidate.get('source_versions') != _snapshot_versions(case):
            fail(409, '候选的来源版本已过期，请重新生成或手工比较后编辑')
        if candidate.get('stale') and body.get('confirm_compare') is not True:
            fail(409, '候选生成期间正文已被编辑；请比较后明确选择采用（confirm_compare=true）')
        case.setdefault('analysis_history', []).append({'analysis': deepcopy(case.get('analysis', {})), 'at': now(), 'reason': 'candidate_adopt'})
        if candidate.get('section'):
            case.setdefault('analysis', {}).update(deepcopy(candidate['analysis']))
        else: case['analysis'] = deepcopy(candidate['analysis'])
        candidate['adopted_at'] = now()
        _invalidate(case, '已采用分析候选，需教师确认')
        case['analysis_needs_review'] = False
        save_doc(c, 'case', case)
        audit(c, user, 'analysis.adopt', cid, {'candidate_id': candidate_id})
        return case


@router.post('/cases/{cid}/confirm-analysis')
def confirm_analysis(cid: str, body: dict = Body(...), user=Depends(current_user)):
    with transaction() as c:
        case = _editable(get_doc(c, 'case', cid), user, body)
        if any(not s.get('confirmed') for s in case.get('sources', [])):
            fail(422, '请先确认全部来源的解析内容')
        if case['kind'] == 'real' and not case.get('sources'):
            fail(422, '真实案例至少需要一份可读取并确认的来源')
        errors = _analysis_errors(case)
        if errors: fail(422, '；'.join(errors))
        case.update(status='confirmed', analysis_confirmed=True, analysis_needs_review=False,
                    analysis_confirmed_at=now(), confirmed_source_versions=_snapshot_versions(case))
        save_doc(c, 'case', case)
        audit(c, user, 'analysis.confirm', cid)
        return case


@router.post('/cases/{cid}/convert')
def convert_case(cid: str, body: dict = Body(...), user=Depends(current_user)):
    with transaction() as c:
        case = _editable(get_doc(c, 'case', cid), user, body)
        if not case.get('analysis_confirmed'): fail(409, '请先确认分析，转换是独立操作，不会自动发布课堂')
        package = convert_package(case, body)
        errors = validate_package(package)
        if errors: fail(422, '；'.join(errors))
        if case.get('package'):
            case.setdefault('package_history', []).append(deepcopy(case['package']))
            package['package_id'] = case['package']['package_id']
            package['version'] = case['package'].get('version', 0) + 1
        case.update(package=package, package_needs_review=False, impacts_ack_tasks=now(), status='confirmed', review_round=None)
        save_doc(c, 'case', case)
        audit(c, user, 'case.convert', cid)
        return case


@router.post('/cases/{cid}/submit-review')
def submit_review(cid: str, body: dict = Body(...), user=Depends(current_user)):
    with transaction() as c:
        case = _editable(get_doc(c, 'case', cid), user, body)
        if not case.get('analysis_confirmed') or case.get('package_needs_review'):
            fail(409, '请先确认分析并核对教学包的受影响内容')
        errors = validate_package(case.get('package')) + _analysis_errors(case)
        if errors: fail(422, '；'.join(errors))
        current_versions = {(s['id'], s['version']) for s in case.get('sources', []) if s.get('confirmed')}
        for source in case['package'].get('source_versions', []):
            if (source['id'], source['version']) not in current_versions:
                fail(409, '教学包含过期来源，请重新转换或调整教学包')
        reviewers = body.get('reviewer_ids')
        if not isinstance(reviewers, list) or not reviewers or not all(isinstance(x, str) for x in reviewers):
            fail(422, '请指定至少一位独立审核人')
        if user['id'] in reviewers: fail(403, '编制人不能审核自己的案例')
        for rid in set(reviewers):
            row = c.execute('SELECT role,active FROM users WHERE id=?', (rid,)).fetchone()
            if not row or not row['active'] or row['role'] not in ('reviewer', 'teacher'):
                fail(422, '审核人不存在或身份不支持审核')
        case.update(status='review', reviewers=list(dict.fromkeys(reviewers)), review_round=new_id('review'), submitted_at=now())
        save_doc(c, 'case', case)
        audit(c, user, 'case.submit_review', cid, {'reviewers': case['reviewers']})
        return case


@router.post('/cases/{cid}/review')
def review_case(cid: str, body: dict = Body(...), user=Depends(current_user)):
    require_roles(user, 'teacher', 'reviewer')
    with transaction() as c:
        case = _viewable(get_doc(c, 'case', cid), user)
        check_rev(case, body)
        if case['owner'] == user['id']: fail(403, '编制人不能审核自己的案例')
        if user['id'] not in case.get('reviewers', []): fail(403, '本案例未分派给你审核')
        if case.get('status') != 'review': fail(409, '案例当前不在审核中')
        if body.get('layer') not in ('facts', 'teaching') or body.get('decision') not in ('approve', 'reject'):
            fail(422, '审核层或结论无效')
        comment = nonempty(body.get('comment'), '审核依据', 5000)
        record = {'id': new_id('review'), 'review_round': case.get('review_round'), 'reviewer_id': user['id'],
                  'reviewer_name': user['name'], 'layer': body['layer'], 'decision': body['decision'],
                  'comment': comment, 'at': now(), 'package_version': case['package']['version']}
        case.setdefault('reviews', []).append(record)
        if body['decision'] == 'reject':
            case.update(status='draft', analysis_confirmed=False, package_needs_review=True)
        else:
            approvals = {r['layer'] for r in case['reviews'] if r.get('review_round') == case.get('review_round') and r['decision'] == 'approve'}
            if approvals == {'facts', 'teaching'}:
                case['status'] = 'approved'
                case['approved_at'] = now()
                case['package']['reviews'] = deepcopy([r for r in case['reviews'] if r.get('review_round') == case.get('review_round')])
        save_doc(c, 'case', case)
        audit(c, user, 'case.review', cid, record)
        return case


@router.get('/cases/{cid}/export')
def export_case(cid: str, user=Depends(current_user)):
    with transaction() as c:
        case = _viewable(get_doc(c, 'case', cid), user)
        if case.get('status') != 'approved': fail(409, '只有双层审核通过的教学包可导出')
        return deepcopy(case['package'])


@router.post('/cases/{cid}/fork')
def fork_case(cid: str, body: dict = Body(default={}), user=Depends(current_user)):
    require_roles(user, 'teacher')
    with transaction() as c:
        source = _viewable(get_doc(c, 'case', cid), user)
        if source['owner'] != user['id']: fail(403, '只有编制者可以建立后续版本')
        if source.get('status') != 'approved': fail(409, '仅已批准版本需要复制后继续修改')
        case = deepcopy(source)
        for key in ('created_at', 'updated_at', 'approved_at', 'rev', 'review_round', 'submitted_at'):
            case.pop(key, None)
        case.update(id=new_id('case'), parent_case_id=cid, status='draft', reviews=[], reviewers=[], candidates=[],
                    analysis_confirmed=False, analysis_needs_review=True, package_needs_review=True,
                    title=body.get('title') or source['title'])
        related_versions = [d.get('package', {}).get('version', 0) for d in list_docs(c, 'case') if d['owner'] == user['id'] and d.get('package', {}).get('package_id') == case['package']['package_id']]
        case['package']['version'] = max(related_versions or [case['package']['version']]) + 1
        case['package']['reviews'] = []
        save_doc(c, 'case', case)
        audit(c, user, 'case.fork', case['id'], {'parent': cid})
        return case


@router.post('/packages/preview')
def preview_package(body: dict = Body(...), user=Depends(current_user)):
    require_roles(user, 'teacher')
    package = body.get('package')
    errors = validate_package(package)
    return {'valid': not errors, 'errors': errors, 'summary': None if not isinstance(package, dict) else {
        'title': package.get('title'), 'version': package.get('version'), 'course': package.get('course'),
        'tasks': len(package.get('tasks', [])) if isinstance(package.get('tasks'), list) else 0,
        'stages': len(package.get('stages', [])) if isinstance(package.get('stages'), list) else 0,
        'notice': '外部审核记录仅供参考；导入后需本地独立事实层与教学层复核，不自动发布课堂。'}}


@router.post('/packages/import')
def import_package(body: dict = Body(...), user=Depends(current_user)):
    require_roles(user, 'teacher')
    package = body.get('package')
    errors = validate_package(package)
    if errors: fail(422, '；'.join(errors))
    if len(json.dumps(package, ensure_ascii=False).encode('utf-8')) > 2 * 1024 * 1024: fail(422, '教学包超过2MB，请精简文本')
    fingerprint = hashlib.sha256(json.dumps(package, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()
    with transaction() as c:
        for existing in list_docs(c, 'case'):
            imported = existing.get('imported_from', {})
            if existing['owner'] == user['id'] and imported.get('package_id') == package['package_id'] and imported.get('version') == package['version']:
                if imported.get('fingerprint') != fingerprint: fail(409, '同一包标识和版本已有不同内容，请递增版本后导入')
                return existing
        case = _case_base(user, package['title'], package['kind'], '导入教学包，需本地重新确认与独立复核')
        case['package'] = deepcopy(package)
        case['external_reviews'] = case['package'].pop('reviews', [])
        case['package']['reviews'] = []
        case['analysis'] = deepcopy(package.get('analysis', {}))
        case['sources'] = deepcopy(package.get('source_versions', []))
        for source in case['sources']:
            source.pop('original_file', None)
            source.update(confirmed=False, history=[])
            source.setdefault('text', '\n\n'.join(s['text'] for s in source.get('segments', [])))
            existing_warnings = source.get('warnings', [])
            source['warnings'] = [str(w)[:2000] for w in existing_warnings] if isinstance(existing_warnings, list) else []
            source['warnings'].append('导入来源尚未经本地教师核对')
        case['imported_from'] = {'package_id': package['package_id'], 'version': package['version'], 'fingerprint': fingerprint}
        save_doc(c, 'case', case)
        audit(c, user, 'package.import', case['id'], case['imported_from'])
        return case
