import os, time, threading
from fastapi import FastAPI
from lightning_sdk import Studio, Machine

STUDIO_NAME = os.getenv("STUDIO_NAME", "vex-studio")
CHECK_INTERVAL = int(os.getenv("CHECK_INTERVAL", "60"))

app = FastAPI()
studio = None
last_status = "unknown"

def get_studio():
    global studio
    if studio is None:
        studio = Studio(STUDIO_NAME, create_ok=True)
    return studio

def loop():
    global last_status
    s = get_studio()
    while True:
        try:
            last_status = s.status
            if last_status != "Running":
                print(f"Studio {last_status} hai, start kar raha hoon...", flush=True)
                s.start(Machine.CPU)
            else:
                print("Studio Running hai. OK", flush=True)
        except Exception as e:
            print("Error:", e, flush=True)
        time.sleep(CHECK_INTERVAL)

@app.on_event("startup")
def startup():
    threading.Thread(target=loop, daemon=True).start()

@app.get("/health")
def health():
    return {"controller": "running", "studio": STUDIO_NAME, "status": last_status}
