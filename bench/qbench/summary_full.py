import json, collections, os, sys, statistics as st
rows = [json.loads(l) for l in open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "results_full.jsonl"), encoding="utf-8")]
G = collections.defaultdict(list)
for r in rows: G[(r["model"], r["effort"])].append(r)
print(f"{'model':32} {'effort':6} {'n':>4} {'hardCode':>8} {'hardMath':>8} {'stdCode':>8} {'stdMath':>8} {'ALL':>6} {'minutes':>8} {'genTok/task':>11} {'cap':>4}")
for (m, e), v in sorted(G.items(), key=lambda kv: (kv[0][0], ["off", "low", "high", "xhigh"].index(kv[0][1]))):
    def avg(s, k):
        x = [r["score"] for r in v if r["set"] == s and r["kind"] == k]; return f"{100*sum(x)/len(x):7.1f}%" if x else "     -  "
    allx = [r["score"] for r in v]
    print(f"{m:32} {e:6} {len(v):4} {avg('tasks_hard','code'):>8} {avg('tasks_hard','math'):>8} {avg('tasks','code'):>8} {avg('tasks','math'):>8} {100*sum(allx)/len(allx):5.1f}% {sum(r['wall'] for r in v)/60:8.1f} {st.mean([r['gen'] or 0 for r in v]):11.0f} {sum(1 for r in v if r['finish']=='length'):4}")
# per-task differences between models at each effort
print("\nTasks where the two models differ by >=0.34 average score (same effort):")
T = collections.defaultdict(dict)
for (m, e), v in G.items():
    by = collections.defaultdict(list)
    for r in v: by[(r["set"], r["task"])].append(r["score"])
    for k, s in by.items(): T[(e, k)][m] = sum(s) / len(s)
for (e, k), d in sorted(T.items()):
    if len(d) == 2:
        a, b = d.get("qwen4-35b-a3b"), d.get("qwen4-base-bench")
        if a is not None and b is not None and abs(a - b) >= 0.34: print(f"  {e:6} {k[0]:10} {k[1]:14} swift {a:.2f}  base {b:.2f}")
