from datetime import datetime, timezone

def to_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        # Treat naive datetime as UTC (or use local timezone if appropriate)
        return dt.replace(tzinfo=timezone.utc)
    else:
        # Convert to UTC if already timezone-aware
        return dt.astimezone(timezone.utc)