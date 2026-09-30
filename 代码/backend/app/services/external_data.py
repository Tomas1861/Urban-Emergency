from datetime import datetime,timezone,timedelta
import httpx
from app.models.external_data import WeatherSite,WeatherSnapshot,ExternalDocument
from app.core.exceptions import BusinessError
URL='https://api.open-meteo.com/v1/forecast'
NOTICE='Open-Meteo 数值天气资料，仅供辅助研判；不是中国气象部门正式预警，也不等于现场观测。'

def fetch_weather(latitude,longitude):
    with httpx.Client(timeout=20,follow_redirects=False) as client:
        response=client.get(URL,params=dict(latitude=latitude,longitude=longitude,timezone='Asia/Shanghai',forecast_days=7,wind_speed_unit='ms',current='temperature_2m,precipitation,weather_code,wind_speed_10m,wind_gusts_10m',hourly='temperature_2m,precipitation_probability,precipitation,wind_speed_10m,wind_gusts_10m,weather_code'))
        response.raise_for_status();data=response.json()
    if not isinstance(data.get('hourly',{}).get('time'),list) or not data['hourly']['time']:raise ValueError('Missing forecast')
    return data

def weather_out(row,site,error=None):
    if not site:return {'status':'unconfigured','notice':'请由调度人员确认活动坐标后获取天气；不自动猜测位置。'}
    result=dict(site={'latitude':site.latitude,'longitude':site.longitude,'label':site.label},source=URL,notice=NOTICE,error=error)
    if not row:return {**result,'status':'unavailable' if error else 'missing','snapshot':None}
    fresh=row.fetched_at.replace(tzinfo=timezone.utc)+timedelta(hours=1)>datetime.now(timezone.utc)
    return {**result,'status':'fresh' if fresh and not error else 'stale','snapshot':{'id':row.id,'fetched_at':row.fetched_at.replace(tzinfo=timezone.utc).isoformat(),'expires_at':(row.fetched_at.replace(tzinfo=timezone.utc)+timedelta(hours=1)).isoformat(),'data':row.payload}}

def weather(db,activity_id,refresh=False):
    site=db.get(WeatherSite,activity_id)
    if not site:return weather_out(None,None)
    row=db.query(WeatherSnapshot).filter_by(activity_id=activity_id,latitude=site.latitude,longitude=site.longitude).order_by(WeatherSnapshot.fetched_at.desc()).first()
    if refresh and (not row or row.fetched_at.replace(tzinfo=timezone.utc)+timedelta(minutes=15)<datetime.now(timezone.utc)):
        try:data=fetch_weather(site.latitude,site.longitude)
        except (httpx.HTTPError,ValueError,KeyError):return weather_out(row,site,'天气服务暂不可用；缓存不得当作最新天气。')
        row=WeatherSnapshot(activity_id=activity_id,latitude=site.latitude,longitude=site.longitude,payload=data);db.add(row);db.commit();db.refresh(row)
    return weather_out(row,site)

def doc_valid(row):
    try:
        value=datetime.fromisoformat(row.valid_until.replace('Z','+00:00'))
        return value.tzinfo is not None and value>datetime.now(timezone.utc)
    except (ValueError,TypeError,AttributeError):return False

def forecast_covers(activity,times,zone):
    if not activity or not times or activity.time_basis!='utc':return False
    try:
        from zoneinfo import ZoneInfo
        local=ZoneInfo(zone)
        def forecast(t):
            value=datetime.fromisoformat(t)
            return (value if value.tzinfo else value.replace(tzinfo=local)).astimezone(timezone.utc)
        start=activity.start_time;end=activity.end_time
        start=start if start.tzinfo else start.replace(tzinfo=timezone.utc)
        end=end if end.tzinfo else end.replace(tzinfo=timezone.utc)
        return forecast(times[0])<=start and forecast(times[-1])>=end
    except (ValueError,TypeError,KeyError):return False
def published(db,activity_id):return [d for d in db.query(ExternalDocument).filter_by(activity_id=activity_id,status='published').all() if doc_valid(d)]
def external_sources(db,activity_id):
    result=[]
    w=weather(db,activity_id)
    from app.models.activity import Activity
    activity=db.get(Activity,activity_id)
    times=((w.get('snapshot') or {}).get('data',{}).get('hourly') or {}).get('time',[])
    covers=forecast_covers(activity,times,(w.get('snapshot') or {}).get('data',{}).get('timezone','Asia/Shanghai'))
    if w['status']=='fresh' and covers:
        import json
        result.append({'id':w['snapshot']['id'],'kind':'weather','title':'气象参考（须核对时间覆盖）','content':json.dumps(w,ensure_ascii=False)[:20000]})
    for d in published(db,activity_id)[:10]:result.append({'id':d.id,'kind':'external-document','title':d.title,'content':f'版本{d.version}；来源{d.source}；有效至{d.valid_until}；审核发布仅代表内部审核。\n'+d.content[:8000]})
    from app.services.reference_library import search
    for hit in search(db,activity_id,'复兴岛 极端天气 布展安全 预案编制',6)['items']:
        if hit['kind']=='公开资料摘要':
            result.append({'id':hit['chunk_id'],'kind':'public-reference','title':hit['title'],'content':f"公开来源摘要，非活动事实或批准文件；来源{hit['source']}；段落{hit['metadata']['start']}—{hit['metadata']['end']}。\n{hit['content']}"})
    return result
