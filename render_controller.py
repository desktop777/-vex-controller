import os, time, threading
from fastapi import FastAPI
from lightning_sdk import Studio, Machine

STUDIO_NAME = os.getenv("STUDIO_NAME", "default-project")
LIGHTNING_ORG = os.getenv("LIGHTNING_ORG", "vnmx84-org")
CHECK_INTERVAL = int(os.getenv("CHECK_INTERVAL", "60"))

app = FastAPI()
studio = None
last_status = "unknown"

def get_studio():
    global studio
    if studio is None:
        try:
            studio = Studio(STUDIO_NAME, teamspace=LIGHTNING_ORG, create_ok=True)
        except Exception:
            studio = Studio(STUDIO_NAME, user=LIGHTNING_ORG, create_ok=True)
    return studio

def loop():
    global last_status
    while True:
        try:
            s = get_studio()
            last_status = s.status
            if last_status != "Running":
                print(f"[{time.strftime('%H:%M:%S')}] Studio {last_status} hai. Start kar raha hoon...", flush=True)
                s.start(Machine.CPU)
            else:
                print(f"[{time.strftime('%H:%M:%S')}] Studio Running hai. OK", flush=True)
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
        "org": LIGHTNING_ORG,
        "status": last_status,
        "check_interval": CHECK_INTERVAL,
    }
