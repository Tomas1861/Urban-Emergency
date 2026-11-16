"""多元感知识别：/detect 把一帧画面转发给内网 YOLO 服务；/analyze 为小智看图研判，
可选 DeepSeek Flash（直接调用 API，约7秒）或 Spark 上的 Qwen（经识别服务，约30秒）。

识别服务地址和令牌只从环境配置读取；未配置时接口明确返回不可用，页面保留预设示例。
结果是模型观察，供人员核查参考，不写入业务数据，不代表审核或验收结论。
"""
import base64, json, time
import httpx
from fastapi import APIRouter, Depends, Request
from app.core.auth import current_user
from app.core.config import get_settings
from app.core.exceptions import BusinessError
from app.core.response import ok

router = APIRouter(prefix='/api/perception', tags=['perception'])
MAX_BYTES = 12 * 1024 * 1024


def _service():
    s = get_settings()
    return s.perception_url.rstrip('/'), s.perception_token


ROLES = ('保安', '保洁', '设施保障', '医疗保障')
PROMPT = ("你是大型活动现场的安全巡查助手，只根据这张画面作答，不要猜测画面外的情况。"
          "写法要像巡查记录：中文短句，每条不超过18个字，不写主语和修饰语。"
          "只输出 JSON 对象，字段：summary（最主要的安全线索，一句）；observations（看得见的事实，最多3条）；"
          "risks（可能的后果，最多2条）；verify（画面无法确定、须到现场核实的事项，最多2条）；"
          "roles（从 保安、保洁、设施保障、医疗保障 中选最该处理的岗位，最多2个）。没有明显隐患就如实写“未见明显隐患”。")


def _deepseek_ready():
    s = get_settings()
    return bool(s.deepseek_api_key)


@router.get('/status')
def status(user=Depends(current_user)):
    analyzers = (['deepseek'] if _deepseek_ready() else [])
    url, token = _service()
    if not url or not token:
        return ok(dict(available=False, reason='识别服务尚未配置', analyzers=analyzers))
    try:
        r = httpx.get(url + '/health', timeout=4)
        r.raise_for_status()
        return ok(dict(available=True, models=r.json().get('models', []), analyzers=analyzers + ['qwen']))
    except (httpx.HTTPError, ValueError):
        return ok(dict(available=False, reason='识别服务暂时连接不上', analyzers=analyzers))


async def _read_image(request: Request):
    if not (request.headers.get('content-type') or '').startswith('image/'):
        raise BusinessError('INVALID_IMAGE', '请上传 JPEG 或 PNG 画面')
    raw = await request.body()
    if not raw or len(raw) > MAX_BYTES:
        raise BusinessError('INVALID_IMAGE', '画面为空或超过 12MB')
    return raw


async def _forward(path, raw, timeout):
    url, token = _service()
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            return await client.post(url + path, content=raw, headers={'Authorization': 'Bearer ' + token})
    except httpx.HTTPError:
        return None


def _configured():
    url, token = _service()
    if not url or not token:
        raise BusinessError('PERCEPTION_NOT_CONFIGURED', '识别服务尚未配置，当前只能查看预设示例', status_code=503)


@router.post('/detect')
async def detect(request: Request, user=Depends(current_user)):
    _configured()
    raw = await _read_image(request)
    r = await _forward('/detect', raw, 20)
    if r is None:
        raise BusinessError('PERCEPTION_UNAVAILABLE', '识别服务暂时连接不上，请稍后重试', status_code=503)
    if r.status_code == 400:
        raise BusinessError('INVALID_IMAGE', '画面无法解码，请换一张图片')
    if r.status_code != 200:
        raise BusinessError('PERCEPTION_UNAVAILABLE', '识别服务返回异常，请稍后重试', status_code=503)
    return ok(r.json())


def _clean(d, model, ms):
    texts = lambda k: [str(x).strip() for x in (d.get(k) or []) if str(x).strip()][:3]
    return dict(model=model, ms=ms, summary=str(d.get('summary', '')).strip(), observations=texts('observations'),
                risks=texts('risks'), verify=texts('verify'), roles=[x for x in (d.get('roles') or []) if x in ROLES][:2])


async def _analyze_deepseek(raw, content_type):
    s = get_settings()
    if not s.deepseek_api_key:
        raise BusinessError('ANALYSIS_UNAVAILABLE', 'DeepSeek 尚未配置，请改用其他研判模型', status_code=503)
    body = {'model': s.deepseek_model, 'max_tokens': 3000, 'reasoning_effort': 'low', 'response_format': {'type': 'json_object'},
            'messages': [{'role': 'user', 'content': [
                {'type': 'image_url', 'image_url': {'url': f'data:{content_type};base64,' + base64.b64encode(raw).decode()}},
                {'type': 'text', 'text': PROMPT}]}]}
    t = time.perf_counter()
    try:
        async with httpx.AsyncClient(timeout=60) as client:
            r = await client.post(s.deepseek_api_base.rstrip('/') + '/chat/completions', json=body,
                                  headers={'Authorization': 'Bearer ' + s.deepseek_api_key})
    except httpx.HTTPError:
        raise BusinessError('ANALYSIS_UNAVAILABLE', 'DeepSeek 暂时连接不上，请稍后重试或切换到 Qwen', status_code=503)
    if r.status_code == 429:
        raise BusinessError('ANALYSIS_BUSY', 'DeepSeek 请求过多，请稍后再试', status_code=429)
    if r.status_code != 200:
        raise BusinessError('ANALYSIS_UNAVAILABLE', 'DeepSeek 返回异常，请稍后重试或切换到 Qwen', status_code=503)
    try:
        out = r.json()
        d = json.loads(out['choices'][0]['message']['content'])
    except (ValueError, KeyError, IndexError, TypeError):
        raise BusinessError('ANALYSIS_UNAVAILABLE', 'DeepSeek 返回内容无法解析，请重试', status_code=503)
    return _clean(d, out.get('model') or s.deepseek_model, round((time.perf_counter() - t) * 1000))


async def _analyze_qwen(raw):
    _configured()
    r = await _forward('/analyze', raw, 150)
    if r is None:
        raise BusinessError('ANALYSIS_UNAVAILABLE', 'Qwen 看图研判暂时连接不上，请稍后重试', status_code=503)
    if r.status_code == 400:
        raise BusinessError('INVALID_IMAGE', '画面无法解码，请换一张图片')
    if r.status_code == 429:
        raise BusinessError('ANALYSIS_BUSY', 'Qwen 正在研判另一张画面，请约半分钟后再试', status_code=429)
    if r.status_code != 200:
        raise BusinessError('ANALYSIS_UNAVAILABLE', 'Qwen 看图研判暂时不可用，请稍后重试', status_code=503)
    d = r.json()
    return _clean(d, d.get('model', ''), d.get('ms'))


@router.post('/analyze')
async def analyze(request: Request, model: str = 'deepseek', user=Depends(current_user)):
    """小智看图研判：模型读图后给出观察、可能风险、待核实事项和建议岗位，不写入业务数据。
    model=deepseek 直接调用 DeepSeek Flash；model=qwen 经识别服务调用 Spark 上的 Qwen（一次一路）。学生账号不开放。"""
    if user.role == 'student':
        raise BusinessError('FORBIDDEN', '看图研判仅向教师和业务人员开放', status_code=403)
    if model not in ('deepseek', 'qwen'):
        raise BusinessError('INVALID_INPUT', '研判模型只能是 deepseek 或 qwen')
    raw = await _read_image(request)
    if model == 'deepseek':
        return ok(dict(provider='deepseek', **await _analyze_deepseek(raw, request.headers.get('content-type').split(';')[0])))
    return ok(dict(provider='qwen', **await _analyze_qwen(raw)))
