# post_500_bulk.py
import requests, json, time
URL = "http://127.0.0.1:8000/api/tasks/analyze/"

tasks = []
from datetime import date, timedelta
today = date.today()
for i in range(500):
    tid = f"bulk_{i}"
    tasks.append({
        "id": tid,
        "title": f"Bulk Task {i}",
        "due_date": (today + timedelta(days=(i % 30))).isoformat(),
        "estimated_hours": (i % 8) + 0.5,
        "importance": (i % 10) + 1,
        "dependencies": []  # keep simple for now
    })

payload = {"strategy": "smart_balance", "tasks": tasks}
t0 = time.time()
r = requests.post(URL, json=payload, timeout=120)  # 2 minute timeout
t1 = time.time()
print("status", r.status_code, "time_sec", round(t1-t0,2))
try:
    print(r.json().get("meta", {}))
except Exception:
    print("response not JSON:", r.text[:200])
