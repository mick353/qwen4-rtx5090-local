"""Graded tasks for high vs xhigh. Coding: model writes a function, checked against a reference on random inputs.
Maths: answer computed here by brute force (never hand-typed)."""
import itertools, math, random

R = random.Random(2026)

def ref_lps(s):
    n = len(s)
    if n == 0: return 0
    dp = [[0]*n for _ in range(n)]
    for i in range(n-1, -1, -1):
        dp[i][i] = 1
        for j in range(i+1, n):
            dp[i][j] = dp[i+1][j-1] + 2 if s[i] == s[j] else max(dp[i+1][j], dp[i][j-1])
    return dp[0][n-1]

def ref_expr(s):
    return eval(s)

def gen_expr(depth=0):
    if depth > 3 or R.random() < 0.3:
        v = str(R.randint(0, 20))
        return ("-" + v) if R.random() < 0.15 else v
    a, b = gen_expr(depth+1), gen_expr(depth+1)
    e = f"{a} {R.choice(['+', '-', '*'])} {b}"
    if R.random() < 0.5: e = "(" + e + ")"
    if R.random() < 0.1: e = "-(" + e + ")"
    return e

def ref_word_break_ways(s, words):
    M = 10**9 + 7; ws = set(words); n = len(s); dp = [0]*(n+1); dp[0] = 1
    for i in range(1, n+1):
        for j in range(i):
            if dp[j] and s[j:i] in ws: dp[i] = (dp[i] + dp[j]) % M
    return dp[n]

def ref_histogram(h):
    best = 0
    for i in range(len(h)):
        m = h[i]
        for j in range(i, len(h)):
            m = min(m, h[j]); best = max(best, m*(j-i+1))
    return best

def ref_kth_pair(nums, k):
    return sorted(abs(a-b) for a, b in itertools.combinations(nums, 2))[k-1]

def ref_grid_breaks(grid, k):
    from collections import deque
    R_, C = len(grid), len(grid[0])
    if R_ == 1 and C == 1: return 0
    seen = {(0, 0, k)}; q = deque([(0, 0, k, 0)])
    while q:
        r, c, left, d = q.popleft()
        for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):
            nr, nc = r+dr, c+dc
            if 0 <= nr < R_ and 0 <= nc < C:
                nl = left - grid[nr][nc]
                if nl >= 0 and (nr, nc, nl) not in seen:
                    if nr == R_-1 and nc == C-1: return d+1
                    seen.add((nr, nc, nl)); q.append((nr, nc, nl, d+1))
    return -1

def ref_next_perm(a):
    a = list(a); i = len(a) - 2
    while i >= 0 and a[i] >= a[i+1]: i -= 1
    if i < 0: return sorted(a)
    j = len(a) - 1
    while a[j] <= a[i]: j -= 1
    a[i], a[j] = a[j], a[i]; a[i+1:] = reversed(a[i+1:]); return a

def ref_lru(cap, ops):
    from collections import OrderedDict
    d = OrderedDict(); out = []
    for op in ops:
        if op[0] == "get":
            if op[1] in d: d.move_to_end(op[1]); out.append(d[op[1]])
            else: out.append(-1)
        else:
            _, k, v = op
            if k in d: d.move_to_end(k)
            d[k] = v
            if len(d) > cap: d.popitem(last=False)
    return out

def ref_decode_ways(s):
    M = 10**9 + 7; n = len(s); dp = [0]*(n+1); dp[0] = 1
    for i in range(1, n+1):
        if s[i-1] != "0": dp[i] += dp[i-1]
        if i >= 2 and 10 <= int(s[i-2:i]) <= 26: dp[i] += dp[i-2]
        dp[i] %= M
    return dp[n]

def ref_trap(h):
    return sum(max(0, min(max(h[:i+1]), max(h[i:])) - h[i]) for i in range(len(h)))

def ref_int_to_roman(n):
    vals = [(1000,"M"),(900,"CM"),(500,"D"),(400,"CD"),(100,"C"),(90,"XC"),(50,"L"),(40,"XL"),(10,"X"),(9,"IX"),(5,"V"),(4,"IV"),(1,"I")]
    out = ""
    for v, s in vals:
        while n >= v: out += s; n -= v
    return out

def ref_merge(iv):
    iv = sorted(iv); out = []
    for a, b in iv:
        if out and a <= out[-1][1]: out[-1][1] = max(out[-1][1], b)
        else: out.append([a, b])
    return out

CODING = [
 ("lps", "def longest_palindromic_subsequence(s: str) -> int", "Return the length of the longest palindromic subsequence of s (empty string -> 0).",
  "longest_palindromic_subsequence", ref_lps, lambda: ["".join(R.choice("abcab") for _ in range(R.randint(0, 40)))]),
 ("expr", "def evaluate(expr: str) -> int", "Evaluate an integer arithmetic expression with +, -, *, parentheses, spaces and unary minus (e.g. '-(3 - -2) * 4'). Normal precedence. Do not use eval/exec/compile/ast.",
  "evaluate", ref_expr, lambda: [gen_expr()]),
 ("wordbreak", "def word_break_ways(s: str, words: list[str]) -> int", "Return the number of ways to split s into a sequence of words from the list (words may repeat), modulo 1_000_000_007. Empty s has 1 way.",
  "word_break_ways", ref_word_break_ways, lambda: ["".join(R.choice("ab") for _ in range(R.randint(0, 30))), ["a", "b", "ab", "ba", "aab", "bb"][:R.randint(2, 6)]]),
 ("histogram", "def largest_rectangle(heights: list[int]) -> int", "Largest rectangle area in a histogram (bars of width 1). Empty list -> 0.",
  "largest_rectangle", ref_histogram, lambda: [[R.randint(0, 9) for _ in range(R.randint(0, 25))]]),
 ("kthpair", "def kth_smallest_distance(nums: list[int], k: int) -> int", "Return the k-th smallest absolute difference among all pairs (i<j). 1 <= k <= n*(n-1)/2.",
  "kth_smallest_distance", ref_kth_pair, lambda: (lambda n: [[R.randint(0, 50) for _ in range(n)], R.randint(1, n*(n-1)//2)])(R.randint(2, 18))),
 ("gridbreaks", "def shortest_path_with_breaks(grid: list[list[int]], k: int) -> int", "grid cells are 0 (open) or 1 (wall). Move up/down/left/right from top-left to bottom-right; you may pass through at most k walls. Return the minimum number of moves, or -1 if impossible. Start and end cells are 0.",
  "shortest_path_with_breaks", ref_grid_breaks, lambda: (lambda r, c: [[[0 if (i, j) in ((0, 0), (r-1, c-1)) else int(R.random() < 0.45) for j in range(c)] for i in range(r)], R.randint(0, 3)])(R.randint(1, 7), R.randint(1, 7))),
 ("nextperm", "def next_permutation(a: list[int]) -> list[int]", "Return the lexicographically next permutation of a (a may contain duplicates). If a is the last permutation, return it sorted ascending. Do not modify the input.",
  "next_permutation", ref_next_perm, lambda: [[R.randint(1, 4) for _ in range(R.randint(1, 7))]]),
 ("lru", "def run_lru(capacity: int, ops: list) -> list[int]", "Simulate an LRU cache. ops items are ['put', key, value] or ['get', key]. get returns the value (and marks it most recently used) or -1. put inserts/updates (marks most recent) and evicts the least recently used if over capacity. Return the list of get results in order.",
  "run_lru", ref_lru, lambda: [R.randint(1, 4), [(["get", R.randint(1, 6)] if R.random() < 0.5 else ["put", R.randint(1, 6), R.randint(1, 99)]) for _ in range(R.randint(1, 30))]]),
 ("decode", "def decode_ways(s: str) -> int", "s is digits. Letters map A=1..Z=26. Return the number of ways to decode s, modulo 1_000_000_007 (empty string -> 1; invalid -> 0).",
  "decode_ways", ref_decode_ways, lambda: ["".join(R.choice("0112263") for _ in range(R.randint(0, 25)))]),
 ("trap", "def trap(heights: list[int]) -> int", "Units of rain water trapped between bars of width 1.",
  "trap", ref_trap, lambda: [[R.randint(0, 6) for _ in range(R.randint(0, 25))]]),
 ("roman", "def int_to_roman(n: int) -> str", "Convert 1 <= n <= 3999 to standard Roman numerals.",
  "int_to_roman", ref_int_to_roman, lambda: [R.randint(1, 3999)]),
 ("merge", "def merge_intervals(intervals: list[list[int]]) -> list[list[int]]", "Merge overlapping or touching intervals [a,b] (a<=b); [1,3] and [3,5] merge. Return them sorted by start.",
  "merge_intervals", ref_merge, lambda: [[(lambda a: [a, a + R.randint(0, 6)])(R.randint(0, 30)) for _ in range(R.randint(0, 10))]]),
]

def _primes(n):
    s = bytearray([1])*(n+1); s[0:2] = b"\x00\x00"
    for i in range(2, int(n**0.5)+1):
        if s[i]: s[i*i::i] = bytearray(len(s[i*i::i]))
    return s

def _derange_1to2():
    return sum(1 for p in itertools.permutations(range(1, 9)) if p[0] == 2 and all(p[i] != i+1 for i in range(8)))

def _tile(n):
    a = [1, 1]
    for i in range(2, n+1): a.append(a[-1] + 2*a[-2])
    return a[n]

def _zeros(n):
    s = str(math.factorial(n)); return len(s) - len(s.rstrip("0"))

N = 2**5 * 3**4 * 5**3
MATH = [
 ("divpairs", "How many ordered pairs (a, b) of positive integers satisfy a*b = 2^5 * 3^4 * 5^3?", sum(1 for d in range(1, N+1) if N % d == 0)),
 ("n2p1", "What is the sum of all positive integers n <= 1000 such that n^2 + 1 is divisible by 5?", sum(n for n in range(1, 1001) if (n*n+1) % 5 == 0)),
 ("no101", "How many binary strings of length 12 do not contain 101 as a contiguous substring?", sum(1 for i in range(2**12) if "101" not in format(i, "012b"))),
 ("pow3", "What is the remainder when 3^1000 is divided by 1000?", pow(3, 1000, 1000)),
 ("tiling", "In how many ways can a 2 x 12 board be tiled using 1 x 2 dominoes (either orientation) and 2 x 2 squares?", _tile(12)),
 ("factzeros", "What is the smallest positive integer n such that n! ends in at least 100 zeros?", next(n for n in range(1, 1000) if _zeros(n) >= 100)),
 ("three1s", "How many integers from 1 to 2026 inclusive have exactly three 1s in their binary representation?", sum(1 for n in range(1, 2027) if bin(n).count("1") == 3)),
 ("derange", "How many permutations p of 1..8 have no fixed points (p(i) != i for all i) and satisfy p(1) = 2?", _derange_1to2()),
 ("digsum", "What is the sum of the decimal digits of 2^100?", sum(int(c) for c in str(2**100))),
 ("xyz", "How many ordered triples of integers (x, y, z) with 0 <= x, y, z <= 12 satisfy x + y + z = 30?", sum(1 for x in range(13) for y in range(13) if 0 <= 30-x-y <= 12)),
 ("twins", "How many pairs of twin primes (p, p+2) are there with p + 2 <= 10000?", (lambda s: sum(1 for p in range(2, 9999) if s[p] and s[p+2]))(_primes(10000))),
 ("lastnz", "What are the last two nonzero digits of 30! (give them as a two-digit number)?", int(str(math.factorial(30)).rstrip("0")[-2:])),
]
