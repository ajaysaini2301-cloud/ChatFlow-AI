import os
import requests
from dotenv import load_dotenv

load_dotenv()
token = os.getenv("WHATSAPP_ACCESS_TOKEN")
ver = os.getenv("WHATSAPP_API_VERSION", "v26.0")
base = f"https://graph.facebook.com/{ver}"
H = {"Authorization": f"Bearer {token}"}

PHONE_ID = "1365943569941481"
WABA_ID = "1361841679209910"

def show(title, r):
    print(f"\n== {title} -> {r.status_code}")
    print(r.text[:600])

# 1. Phone number theek hai ya nahi
show("PHONE", requests.get(
    f"{base}/{PHONE_ID}",
    params={"fields": "display_phone_number,verified_name,status,platform_type"},
    headers=H))

# 2. WABA dikh raha hai ya nahi
show("WABA", requests.get(f"{base}/{WABA_ID}",
                          params={"fields": "id,name"}, headers=H))

# 3. App subscribed hai ya nahi
show("SUBSCRIBED (before)", requests.get(f"{base}/{WABA_ID}/subscribed_apps", headers=H))

# 4. Subscribe karo
show("SUBSCRIBE", requests.post(f"{base}/{WABA_ID}/subscribed_apps", headers=H))

# 5. Dobara check
show("SUBSCRIBED (after)", requests.get(f"{base}/{WABA_ID}/subscribed_apps", headers=H))