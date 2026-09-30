from datetime import timezone
from zoneinfo import ZoneInfo

def local_time(activity,value):
    if activity.time_basis=='utc':
        value=(value if value.tzinfo else value.replace(tzinfo=timezone.utc)).astimezone(ZoneInfo('Asia/Shanghai'))
    return value.isoformat(timespec='minutes')
