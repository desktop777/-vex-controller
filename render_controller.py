import os
import time
import threading
import urllib.request
from fastapi import FastAPI
from lightning_sdk import Studio, Machine, Status

STUDIO_NAME = os.getenv("STUDIO_NAME", "scratch-studio-devbox").strip().rstrip(".")
# Service account ke liye owner/teamspace format hi kaam karta hai
TEAMSPACE = os.getenv("LIGHTNING_TEAMSPACE", "vnmx84-org/default-project").strip()
CHECK_INTERVAL = int(os.getenv("CHECK_INTERVAL", "60"))  # Har 1 minute

PING_URL = os.getenv("PING_URL", "https://safehouse-used-unroll.ngrok-free.dev/health")
API_KEY = os.getenv("VEX_API_KEY", "vex-secret-123")

app = FastAPI()
studio = None
last_status = "unknown"
last_ping = "never"


def get_studio():
    global studio
    if studio is None:
        # ⚠️ create_ok, user, org sab hata diya
        studio = Studio(
            name=STUDIO_NAME,
            teamspace=TEAMSPACE,
        )
    return studio


def ping_model():
    """Har 1 min model server ko ping karo taaki 4 min idle me band na ho"""
    try:
        req = urllib.request.Request(
            PING_URL,
            headers={
                "Authorization": f"Bearer {API_KEY}",
                "ngrok-skip-browser-warning": "true",
            },
        )
        with urllib.request.urlopen(req, timeout=10) as r:
            return f"ok ({r.status})"
    except Exception as e:
        return f"fail ({e})"


def loop():
    global last_status, last_ping
    while True:
        try:
            s = get_studio()
            st = str(s.status)
            last_status = st

            if "running" not in st.lower():
                print(f"[{time.strftime('%H:%M:%S')}] Studio {st} hai -> START kar raha hoon...", flush=True)
                s.start(Machine.CPU)
                print(f"[{time.strftime('%H:%M:%S')}] start(Machine.CPU) bhej diya.", flush=True)
            else:
                print(f"[{time.strftime('%H:%M:%S')}] Studio Running hai. OK", flush=True)
                last_ping = ping_model()
                print(f"[{time.strftime('%H:%M:%S')}] Ping -> {last_ping}", flush=True)

        except Exception as e:
            print(f"[{time.strftime('%H:%M:%S')}] Error: {e}", flush=True)

        time.sleep(CHECK_INTERVAL)


@app.on_event("startup")
def startup():
    threading.Thread(target=loop, daemon=True).start()


@app.get("/health")
def health():
    return {
        "controller": "running",
        "studio": STUDIO_NAME,
        "teamspace": TEAMSPACE,
        "status": last_status,
        "check_interval_sec": CHECK_INTERVAL,
        "last_ping": last_ping,
    }
