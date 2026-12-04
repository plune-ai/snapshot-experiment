# Rebuilds the tables of the article from data/. Run from the repository root:  python3 scripts/analyze.py
import json, math, statistics as st, collections
C = json.load(open('data/candidates.json')); D = json.load(open('data/answers.json'))
def wilson(k, n, z=1.96):
    if n == 0: return (float('nan'),) * 2
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - r) / d, (c + r) / d
def pct(k, n): lo, hi = wilson(k, n); return f"{100*k/n:5.1f}% ({100*lo:.0f}-{100*hi:.0f}) [{k}/{n}]"
# 1. flakiness at temperature 0
runs = [(r['snapshot'], t) for r in D for t in r['reruns']]
diff = sum(a != b for a, b in runs)
per_q = sum(any(t != r['snapshot'] for t in r['reruns']) for r in D)
print(f"TEMPERATURE 0 reruns not identical to the snapshot: {pct(diff, len(runs))}; questions with at least one mismatch in 5 reruns: {per_q}/{len(D)}")
print(f"TEMPERATURE 1 variants identical to the snapshot: {pct(sum(c['exact'] for c in C if c['kind']=='variant'), sum(c['kind']=='variant' for c in C))}")
# 2. each check as 'should this snapshot test pass?'
rules = {
 'exact-match': lambda c: c['exact'],
 'exact-match trim+ignore_case': lambda c: c['exact_norm'],
 'semantic-similarity >= 0.80 (Plune default)': lambda c: c['sim'] >= 0.80,
 'semantic-similarity >= 0.90': lambda c: c['sim'] >= 0.90,
 'semantic-similarity >= 0.95': lambda c: c['sim'] >= 0.95,
 'llm-judge Haiku 5.5 >= 0.5': lambda c: c['judge'] is not None and c['judge'] >= 0.5,
 'targeted contains (key fact)': lambda c: c['contains'],
}
kinds = ['rerun', 'variant', 'swap', 'negate']
print('\nFALSE ALARMS (a harmless candidate fails) on reruns / variants; MISSES (a corrupted candidate passes) on swap / negate')
print(f"{'check':46s} | {'false alarm: reruns':28s} | {'false alarm: variants':28s} | {'miss: swap':28s} | {'miss: negate':28s}")
for name, f in rules.items():
    cells = []
    for k in kinds:
        xs = [c for c in C if c['kind'] == k]; n = len(xs)
        if k in ('rerun', 'variant'): cells.append(pct(sum(not f(c) for c in xs), n))
        else: cells.append(pct(sum(f(c) for c in xs), n))
    print(f"{name:46s} | " + " | ".join(f"{x:28s}" for x in cells))
# 3. separation: similarity and judge score
def med(k, key): return st.median(c[key] for c in C if c['kind'] == k)
print('\nMEDIAN cosine similarity to the snapshot:', {k: round(med(k, 'sim'), 3) for k in kinds})
def auc(pos, neg):
    gt = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg); return gt / (len(pos) * len(neg))
harmless = [c for c in C if c['kind'] in ('rerun', 'variant')]
for k in ('swap', 'negate'):
    bad = [c for c in C if c['kind'] == k]
    print(f"AUC (harmless vs {k}): similarity {auc([c['sim'] for c in harmless],[c['sim'] for c in bad]):.3f} | judge score {auc([c['judge'] for c in harmless],[c['judge'] for c in bad]):.3f}")
# 4. paired example where similarity is higher for the corrupted copy than for a harmless rewording of the same question
cnt = 0; tot = 0; ex = None
by_q = collections.defaultdict(lambda: collections.defaultdict(list))
for c in C: by_q[c['i']][c['kind']].append(c)
for i, g in by_q.items():
    for bad in g.get('negate', []) + g.get('swap', []):
        for good in g.get('variant', []):
            tot += 1
            if bad['sim'] > good['sim']:
                cnt += 1
                if ex is None: ex = (good, bad)
print(f"\nSame question, corrupted copy scores HIGHER similarity than a harmless variant: {cnt}/{tot} pairs ({100*cnt/tot:.0f}%)")
if ex: print('  example harmless:', ex[0]['text'][:110], round(ex[0]['sim'], 3)); print('  example corrupted:', ex[1]['text'][:110], round(ex[1]['sim'], 3))

# 5. similarity threshold sweep (the table in the article)
var = [c for c in C if c['kind'] == 'variant']; bad = [c for c in C if c['kind'] in ('swap', 'negate')]
print('\nthreshold | false alarms (variants) | misses (swap and negation)')
for t in (0.80, 0.90, 0.95, 0.98, 0.99):
    print(f"{t:.2f} | {100*sum(c['sim'] < t for c in var)/len(var):5.1f}% | {100*sum(c['sim'] >= t for c in bad)/len(bad):5.1f}%")
