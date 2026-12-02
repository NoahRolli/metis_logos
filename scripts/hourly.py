"""Aggregate Whisper container logs into hourly command counts.

Runs on Thoth:
    docker logs -t wyoming-whisper 2>&1 | python3 hourly.py > whisper_hourly.csv

Only the Docker timestamp (first 19 characters) of each transcript line is
read. The transcript text itself is never parsed or written, so the output
contains counts only.
"""
import sys
from collections import Counter
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

tz = ZoneInfo("Europe/Zurich")
counts = Counter()
for line in sys.stdin:
    if "dispatch_handler" not in line:
        continue
    ts = line[:19]  # only the timestamp, transcript text is never read
    t = datetime.strptime(ts, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=ZoneInfo("UTC"))
    counts[t.astimezone(tz).replace(minute=0, second=0, tzinfo=None)] += 1

start, end = min(counts), max(counts)
print("timestamp,hour,weekday,is_weekend,commands")
t = start.replace(hour=0)
while t <= end.replace(hour=23):
    print(f"{t:%Y-%m-%d %H:00:00},{t.hour},{t.weekday()},{int(t.weekday() >= 5)},{counts.get(t, 0)}")
    t += timedelta(hours=1)
