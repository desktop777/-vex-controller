import os
import time
import threading
from fastapi import FastAPI
from lightning_sdk import Studio, Machine, Status

# Environment variables se values uthao
STUDIO_NAME = os.getenv("STUDIO_NAME", "scratch-studio-devbox").strip()
TEAMSPACE = os.getenv("LIGHTNING_TEAMSPACE", "default-project")
ORG = os.getenv("LIGHTNING_ORG", "vnmx84-org")
CHECK_INTERVAL = int(os.getenv("CHECK_INTERVAL", "60"))

app = FastAPI()
studio = None
last_status = "unknown"

def get_studio():
    global studio
    if studio is None:
        # Sahi tarika: name, teamspace aur org alag-alag do
        studio = Studio(name=STUDIO_NAME, teamspace=TEAMSPACE, org=ORG)
    return studio

def loop():
    global last_status
    while True:
        try:
            s = get_studio()
            last_status = str(s.status)
            if s.status != Status.Running:
                print(f"Studio {last_status} hai. Start kar raha hoon...", flush=True)
                s.start(Machine.CPU)
                print("Start command bhej diya.", flush=True)
            else:
                print("Studio Running hai. OK", flush=True)
        except Exception as e:
            print(f"Error: {e}", flush=True)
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
        "org": ORG,
        "status": last_status,
    }
