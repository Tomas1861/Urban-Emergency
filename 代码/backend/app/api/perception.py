"""多元感知识别：把一帧画面转发给内网识别服务（YOLO 检测 + 姿态），返回模型观察。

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


@router.post('/detect')
async def detect(request: Request, user=Depends(current_user)):
    url, token = _service()
    if not url or not token:
        raise BusinessError('PERCEPTION_NOT_CONFIGURED', '识别服务尚未配置，当前只能查看预设示例', status_code=503)
    if not (request.headers.get('content-type') or '').startswith('image/'):
        raise BusinessError('INVALID_IMAGE', '请上传 JPEG 或 PNG 画面')
    raw = await request.body()
    if not raw or len(raw) > MAX_BYTES:
        raise BusinessError('INVALID_IMAGE', '画面为空或超过 12MB')
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            r = await client.post(url + '/detect', content=raw, headers={'Authorization': 'Bearer ' + token})
    except httpx.HTTPError:
        raise BusinessError('PERCEPTION_UNAVAILABLE', '识别服务暂时连接不上，请稍后重试', status_code=503)
    if r.status_code == 400:
        raise BusinessError('INVALID_IMAGE', '画面无法解码，请换一张图片')
    if r.status_code != 200:
        raise BusinessError('PERCEPTION_UNAVAILABLE', '识别服务返回异常，请稍后重试', status_code=503)
    return ok(r.json())
