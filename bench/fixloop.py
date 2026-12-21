"""Take the race's Builder code + Reviewer tests, run pytest, and let the local model fix until green.
Logs every step with timings. usage: python fixloop.py race-basalt-warm.json"""
import json, os, re, subprocess, sys, time, urllib.request
D = os.path.dirname(os.path.abspath(__file__)); W = os.path.join(D, "gpuwatch"); os.makedirs(W, exist_ok=True)
VPY = os.path.join(D, "venv", "Scripts", "python.exe")
race = json.load(open(os.path.join(D, sys.argv[1])))["detail"]
log = []; T0 = time.time()

def blocks(s):
    return re.findall(r"```(?:python|py)?\s*\n(.*?)```", s, re.S)

def ask(prompt, maxtok=32000):
    body = {"model": "qwen4-35b-a3b", "max_tokens": maxtok, "reasoning_effort": "high",
            "messages": [{"role": "user", "content": prompt}]}
    t = time.time()
    r = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8096/v1/chat/completions",
        data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}), timeout=3600))
    return r["choices"][0]["message"]["content"], r["usage"]["completion_tokens"], time.time() - t

code = max(blocks(race["Builder"]["answer"]), key=len)
tests = max(blocks(race["Reviewer"]["answer"]), key=len)

def write(c, t):
    open(os.path.join(W, "gpuwatch.py"), "w", encoding="utf-8").write(c)
    open(os.path.join(W, "test_gpuwatch.py"), "w", encoding="utf-8").write(t)

def pytest():
    t = time.time()
    p = subprocess.run([VPY, "-m", "pytest", "-q", "--tb=short", "-p", "no:cacheprovider"], cwd=W, capture_output=True, text=True, timeout=300)
    out = (p.stdout + p.stderr)[-6000:]
    m = re.search(r"(\d+) passed", out); f = re.search(r"(\d+) failed", out); e = re.search(r"(\d+) error", out)
    return p.returncode, out, int(m.group(1)) if m else 0, int(f.group(1)) if f else 0, int(e.group(1)) if e else 0, time.time() - t

write(code, tests)
for it in range(8):
    rc, out, ok, bad, err, dt = pytest()
    log.append({"step": f"pytest#{it}", "t": round(time.time() - T0, 1), "passed": ok, "failed": bad, "errors": err, "secs": round(dt, 1)})
    print(log[-1], flush=True)
    if rc == 0: break
    prompt = ("You are the fixer agent. Here is gpuwatch.py and its pytest suite. The tests fail. Fix the code (and the tests only if a test is "
              "clearly wrong). Keep your reasoning brief. Return BOTH complete files, each preceded by a line that is exactly the file name: a line `gpuwatch.py` then its ```python block, then a line `test_gpuwatch.py` then its ```python block.\n\n"
              f"gpuwatch.py:\n```python\n{code}\n```\n\ntest_gpuwatch.py:\n```python\n{tests}\n```\n\npytest output:\n```\n{out}\n```")
    ans, toks, secs = ask(prompt)
    b = blocks(ans)
    log.append({"step": f"fix#{it}", "t": round(time.time() - T0, 1), "tokens": toks, "secs": round(secs, 1), "blocks": len(b)})
    print(log[-1], flush=True)
    mc = re.search(r"(?<!test_)gpuwatch\.py`?\s*\n+```(?:python|py)?\s*\n(.*?)```", ans, re.S); mt = re.search(r"test_gpuwatch\.py`?\s*\n+```(?:python|py)?\s*\n(.*?)```", ans, re.S)
    if mc: code = mc.group(1)
    if mt: tests = mt.group(1)
    if mc or mt: write(code, tests)
json.dump(log, open(os.path.join(D, "fixloop-log.json"), "w"), indent=1)
print("TOTAL", round(time.time() - T0, 1))


