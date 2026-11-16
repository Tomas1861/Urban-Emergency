"""多元感知识别：把一帧画面转发给内网识别服务。/detect 为 YOLO 检测 + 姿态；/analyze 为小智看图研判（Spark 上的 Qwen 读图）。

识别服务地址和令牌只从环境配置读取；未配置时接口明确返回不可用，页面保留预设示例。
结果是模型观察，供人员核查参考，不写入业务数据，不代表审核或验收结论。
"""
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


@router.get('/status')
def status(user=Depends(current_user)):
    url, token = _service()
    if not url or not token:
        return ok(dict(available=False, reason='识别服务尚未配置'))
    try:
        r = httpx.get(url + '/health', timeout=4)
        r.raise_for_status()
        return ok(dict(available=True, models=r.json().get('models', [])))
    except (httpx.HTTPError, ValueError):
        return ok(dict(available=False, reason='识别服务暂时连接不上'))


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


@router.post('/analyze')
async def analyze(request: Request, user=Depends(current_user)):
    """小智看图研判：模型读图后给出观察、可能风险、待核实事项和建议岗位，约半分钟。
    与危化品项目共用同一个 Qwen 服务，识别服务端一次只放行一路；学生账号不开放。"""
    if user.role == 'student':
        raise BusinessError('FORBIDDEN', '看图研判仅向教师和业务人员开放', status_code=403)
    _configured()
    raw = await _read_image(request)
    r = await _forward('/analyze', raw, 150)
    if r is None:
        raise BusinessError('ANALYSIS_UNAVAILABLE', '小智看图研判暂时连接不上，请稍后重试', status_code=503)
    if r.status_code == 400:
        raise BusinessError('INVALID_IMAGE', '画面无法解码，请换一张图片')
    if r.status_code == 429:
        raise BusinessError('ANALYSIS_BUSY', '小智正在研判另一张画面，请约半分钟后再试', status_code=429)
    if r.status_code != 200:
        raise BusinessError('ANALYSIS_UNAVAILABLE', '小智看图研判暂时不可用，请稍后重试', status_code=503)
    d = r.json()
    texts = lambda k: [str(x) for x in (d.get(k) or []) if str(x).strip()][:3]
    return ok(dict(model=d.get('model', ''), ms=d.get('ms'), summary=str(d.get('summary', '')),
                   observations=texts('observations'), risks=texts('risks'), verify=texts('verify'),
                   roles=[x for x in (d.get('roles') or []) if x in ('保安', '保洁', '设施保障', '医疗保障')]))
