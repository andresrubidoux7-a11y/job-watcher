import requests, json, os
from datetime import datetime

KEYWORDS = ["warehouse", "fulfillment", "associate"]
NEAR_CITIES = {"shafter", "bakersfield", "wasco", "delano", "mcfarland", "arvin",
               "lamont", "tehachapi", "buttonwillow", "taft", "visalia", "tulare", "hanford"}
SEEN_FILE = "seen_jobs.json"
BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

def notify(text):
    r = requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
                      data={"chat_id": CHAT_ID, "text": text, "disable_web_page_preview": True},
                      timeout=15)
    r.raise_for_status()

def get_jobs(keyword):
    params = {"base_query": keyword, "country": "USA",
              "loc_query": "Shafter, California, USA",
              "latitude": 35.50051, "longitude": -119.27178, "radius": "80km",
              "sort": "recent", "result_limit": 50, "offset": 0}
    r = requests.get("https://www.amazon.jobs/en/search.json", params=params, timeout=15)
    r.raise_for_status()
    return r.json().get("jobs", [])

first_run = not os.path.exists(SEEN_FILE)
seen = set(json.load(open(SEEN_FILE))) if not first_run else set()
new_jobs = {}
for kw in KEYWORDS:
    for job in get_jobs(kw):
        if job.get("state") != "CA" or (job.get("city") or "").lower() not in NEAR_CITIES:
            continue
        jid = str(job.get("id_icims") or job.get("id") or job.get("job_path"))
        if jid not in seen:
            new_jobs[jid] = job

if first_run:
    notify(f"Job watcher is on. Tracking {len(new_jobs)} existing jobs; I'll message you about new ones.")
else:
    for jid, job in new_jobs.items():
        notify(f"🔥 New Amazon job\n{job.get('title')}\n{job.get('location')}\n"
               f"https://www.amazon.jobs{job.get('job_path', '')}")
seen |= set(new_jobs)
json.dump(sorted(seen), open(SEEN_FILE, "w"))
print(datetime.now(), len(new_jobs), "new")
