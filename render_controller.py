import os
import time
import threading
import httpx
from fastapi import FastAPI
from lightning_sdk import Studio, Machine

STUDIO_NAME = os.getenv("STUDIO_NAME", "scratch-studio-devbox").strip().rstrip(".")
TEAMSPACE = os.getenv("LIGHTNING_TEAMSPACE", "vnmx84-org/default-project").strip()
CHECK_INTERVAL = int(os.getenv("CHECK_INTERVAL", "60"))
PING_URL = os.getenv("PING_URL", "https://safehouse-used-unroll.ngrok-free.dev/health")

app = FastAPI()
studio = None
last_status = "unknown"
last_ping = "never"
fail_count = 0

def get_studio():
    global studio
    if studio is None:
        studio = Studio(name=STUDIO_NAME, teamspace=TEAMSPACE)
    return studio

def ping_model() -> bool:
    try:
        r = httpx.get(
            PING_URL,
            headers={"ngrok-skip-browser-warning": "true"},
            timeout=10,
        )
        return r.status_code == 200
    except Exception:
        return False

def loop():
    global last_status, last_ping, fail_count
    while True:
        try:
            s = get_studio()
            st = str(s.status)
            last_status = st

            if "running" not in st.lower():
                print(f"[{time.strftime('%H:%M:%S')}] Studio {st} -> START kar raha hoon...", flush=True)
                s.start(Machine.CPU)
                fail_count = 0
            else:
                ok = ping_model()
                if ok:
                    fail_count = 0
                    last_ping = "ok (200)"
                    print(f"[{time.strftime('%H:%M:%S')}] Running OK | Ping=ok", flush=True)
                else:
                    fail_count += 1
                    last_ping = f"fail ({fail_count}/3)"
                    print(f"[{time.strftime('%H:%M:%S')}] Studio Running par AI server OFF ({fail_count}/3)", flush=True)

                    # 3 baar lagataar fail -> Studio ko restart karo taaki on_start/watchdog chale
                    if fail_count >= 3:
                        print(f"[{time.strftime('%H:%M:%S')}] Force restart Studio...", flush=True)
                        try:
                            s.stop()
                            time.sleep(8)
                            s.start(Machine.CPU)
                        except Exception as re:
                            print(f"Restart error: {re}", flush=True)
                        fail_count = 0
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
        "last_ping": last_ping,
        "fail_count": fail_count,
    }
