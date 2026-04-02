"""
VELVÉRA — Visitor Tracker (FastAPI)
=====================================
שרת קטן שמקבל כניסות לאתר ושולח לטלגרם.
מריצים אותו במקביל לסקריפר ב-Render (Web Service).

התקנה:
  pip install fastapi uvicorn requests

הרצה:
  uvicorn visitor_tracker:app --host 0.0.0.0 --port 8000
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import requests, json
from datetime import datetime

# ═══════════════════════════════════════════
#   הגדרות — שנה כאן
# ═══════════════════════════════════════════
TELEGRAM_TOKEN   = "6996025556:AAH1ia6-eYWzToTCkj310iLINRfzCRKSf1M"    # ← הכנס כאן
TELEGRAM_CHAT_ID = "568262522"      # ← הכנס כאן

# מדינות — IP geolocation (חינם, ללא key)
GEO_API = "http://ip-api.com/json/{ip}?fields=country,city,isp"

# ═══════════════════════════════════════════
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["POST"],
    allow_headers=["*"],
)

def tg(text: str):
    if TELEGRAM_TOKEN == "DISABLED":
        print(f"[TG] {text}")
        return
    try:
        requests.post(
            f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage",
            json={"chat_id": TELEGRAM_CHAT_ID, "text": text, "parse_mode": "HTML"},
            timeout=8
        )
    except Exception as e:
        print(f"[TG ERROR] {e}")

def get_location(ip: str) -> dict:
    try:
        r = requests.get(GEO_API.format(ip=ip), timeout=5)
        d = r.json()
        return {
            "country": d.get("country", "Unknown"),
            "city":    d.get("city", ""),
            "isp":     d.get("isp", ""),
        }
    except:
        return {"country": "Unknown", "city": "", "isp": ""}

@app.post("/api/visit")
async def track_visit(request: Request):
    try:
        body = await request.json()
    except:
        body = {}

    # IP
    ip = request.headers.get("X-Forwarded-For", request.client.host or "").split(",")[0].strip()
    
    # User Agent
    ua = request.headers.get("User-Agent", "Unknown")
    browser = "Unknown"
    if "Chrome" in ua and "Edg" not in ua:  browser = "Chrome"
    elif "Firefox" in ua:                    browser = "Firefox"
    elif "Safari" in ua and "Chrome" not in ua: browser = "Safari"
    elif "Edg" in ua:                        browser = "Edge"
    
    device = "Mobile" if any(x in ua for x in ["Mobile","Android","iPhone"]) else "Desktop"

    # Location
    loc = get_location(ip)
    
    # Time
    now = datetime.utcnow().strftime("%d/%m/%Y %H:%M UTC")

    product = body.get("product", "Homepage")
    
    msg = (
        f"👁 <b>New Visit — VELVÉRA Hair</b>\n"
        f"⏰ {now}\n"
        f"🌍 {loc['country']}"  + (f", {loc['city']}" if loc['city'] else "") + "\n"
        f"💻 {device} · {browser}\n"
        f"📦 Viewed: <i>{product}</i>\n"
        f"🔗 {body.get('page','')}"
    )
    
    tg(msg)
    return {"ok": True}

@app.get("/")
def health():
    return {"status": "VELVÉRA tracker running"}
