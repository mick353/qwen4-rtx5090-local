"""Local model switch for Hermes (127.0.0.1:8096).
Swift (qwen4-35b-a3b, qwen4-35b-a3b-long) -> Basalt NVFP4 on :8097, started on demand, exits after 120 s idle.
Any other model (abliterated) -> llama.cpp router :8081. Only one of the two holds the GPU at a time.
"""
import http.client, http.server, json, os, subprocess, threading, time, urllib.request

# ---- settings (edit or set as environment variables) ----

PORT = 8096
BDIR = os.environ.get("BASALT_DIR", r"C:\basalt\basalt-v0.8.0-windows-x64")
PACK = os.environ.get("BASALT_PACK", r"C:\models\Swift-Qwen4-35B-A3B-NVFP4.basalt")
CTX = os.environ.get("BASALT_CTX", "262144")
ABL_CFG = os.environ.get("BASALT_ABL_CONFIG", r"C:\models\abl_config.json")  # optional second pack
# Hermes model name -> Basalt alias. Main Swift and abliterated Swift share port 8097; only one is loaded at a time.
BASALT_MODELS = {"qwen4-35b-a3b": "swift-basalt", "qwen4-35b-a3b-long": "swift-basalt", "qwen4-35b-a3b-abliterated": "swift-abl"}
LOGDIR = os.environ.get("SWITCH_LOG_DIR", os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(LOGDIR, "local-switch.log")
LOCK = threading.Lock()
NOWIN = 0x08000000


def log(m):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%dT%H:%M:%S ") + m + "\n")


def get(url, t=3):
    with urllib.request.urlopen(url, timeout=t) as r:
        return json.load(r)


def basalt_alias():
    try:
        return get("http://127.0.0.1:8097/v1/models")["data"][0]["id"]
    except Exception:
        return None


def basalt_up():
    return basalt_alias() is not None


def router_free():
    try:
        for m in get("http://127.0.0.1:8081/models")["data"]:
            st = (m.get("status") or {}).get("value", "")
            if st not in ("sleeping", "unloaded", "failed", ""):
                req = urllib.request.Request("http://127.0.0.1:8081/models/unload", data=json.dumps({"model": m["id"]}).encode(),
                                             headers={"Content-Type": "application/json"})
                try: urllib.request.urlopen(req, timeout=30).read()
                except Exception as e: log(f"unload {m['id']}: {e}")
                log(f"router unload {m['id']} ({st})")
    except Exception as e:
        log(f"router check: {e}")


def stop_ming():
    ps = "Get-CimInstance Win32_Process | ? { $_.CommandLine -match 'ming_server\\.py' } | % { Stop-Process -Id $_.ProcessId -Force }"
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], creationflags=NOWIN, timeout=60)


def ensure_basalt(alias):
    cur = basalt_alias()
    if cur == alias: return
    if cur: stop_basalt()
    router_free(); stop_ming(); time.sleep(2)
    out = open(os.path.join(LOGDIR, "basalt-serve.out"), "ab")
    if alias == "swift-abl":
        args = ["serve", "--config", ABL_CFG, "--idle-unload", "120"]
    else:
        args = ["serve", "--model", PACK, "--port", "8097", "--alias", "swift-basalt",
                "--vision", "dynamic", "--max-context", CTX, "--max-running", "4", "--idle-unload", "120"]
        # 21 Dec test: 4 slots = ~1.8x total throughput for parallel sub-agents (each ~55% speed), +0.3 GB VRAM. 6 slots only ~2.1x.
    subprocess.Popen([BDIR + r"\bin\basalt.exe"] + args, cwd=BDIR, stdout=out, stderr=out, creationflags=NOWIN)
    log(f"basalt start {alias}")
    for _ in range(300):
        if basalt_up(): log("basalt up"); return
        time.sleep(1)
    raise RuntimeError("basalt did not start")


def stop_basalt():
    if basalt_up():
        subprocess.run(["taskkill", "/F", "/IM", "basalt.exe"], creationflags=NOWIN, capture_output=True)
        subprocess.run(["taskkill", "/F", "/IM", "basalt-vision.exe"], creationflags=NOWIN, capture_output=True)
        log("basalt stopped"); time.sleep(3)


class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def log_message(self, *a): pass

    def fwd(self, port, body):
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=7200)
        hdr = {"Content-Type": self.headers.get("Content-Type", "application/json")}
        c.request(self.command, self.path, body=body, headers=hdr)
        r = c.getresponse()
        self.send_response(r.status)
        for k, v in r.getheaders():
            if k.lower() not in ("transfer-encoding", "connection", "content-length", "keep-alive"):
                self.send_header(k, v)
        self.end_headers()
        while True:
            chunk = r.read1(65536)
            if not chunk: break
            self.wfile.write(chunk); self.wfile.flush()
        c.close()

    def do_GET(self):
        if self.path.rstrip("/") in ("/v1/models", "/models"):
            ids = ["qwen4-35b-a3b", "qwen4-35b-a3b-long", "qwen4-35b-a3b-abliterated"]
            b = json.dumps({"object": "list", "data": [{"id": i, "object": "model", "owned_by": "local"} for i in ids]}).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(b); return
        try: self.fwd(8081, None)
        except Exception as e: self.send_error(502, str(e))

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        try:
            d = json.loads(body or b"{}")
        except Exception:
            d = {}
        model = d.get("model", "qwen4-35b-a3b")
        try:
            if model in BASALT_MODELS:
                alias = BASALT_MODELS[model]
                with LOCK: ensure_basalt(alias)
                d["model"] = alias; body = json.dumps(d).encode()
                self.fwd(8097, body)
            else:
                with LOCK: stop_basalt()
                self.fwd(8081, body)
        except Exception as e:
            log(f"error {model}: {e}")
            try: self.send_error(502, str(e))
            except Exception: pass


if __name__ == "__main__":
    log("switch listening on 8096")
    http.server.ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
