"""Report contract: offset-aware ISO preferred; legacy local report text uses Shanghai time.

Database timestamps have their own UTC contract and must not use this naive fallback.
"""
import re
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

ISO_TIME = r'\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?'

def database_utc_iso(stamp):
    """SQLite drops tzinfo on UTC columns; restore it before giving evidence to a model."""
    if stamp is None:
        return None
    return (stamp if stamp.tzinfo else stamp.replace(tzinfo=timezone.utc)).astimezone(timezone.utc).isoformat()

def parse_report_time(value):
    if not isinstance(value, str) or not re.fullmatch(ISO_TIME, value.strip()):
        return None
    try:
        stamp = datetime.fromisoformat(value.strip().replace('Z', '+00:00'))
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=ZoneInfo('Asia/Shanghai'))
        return stamp.astimezone(timezone.utc)
    except ValueError:
        return None

def report_time_key(value):
    stamp = parse_report_time(value)
    return stamp.isoformat(timespec='seconds') if stamp else None

def report_timestamps_in(text):
    return {key for raw in re.findall(ISO_TIME, str(text or '')) if (key := report_time_key(raw))}
