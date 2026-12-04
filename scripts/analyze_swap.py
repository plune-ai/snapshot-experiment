# Rebuilds the model-swap tables of the article from data/. Run from the repository root:  python3 scripts/analyze_swap.py
import json, math, collections
R = json.load(open('data/swap_candidates.json'))
def wilson(k, n, z=1.96):
    if n == 0: return (float('nan'),) * 2
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)); return (c - r) / d, (c + r) / d
def pct(k, n):
    if n == 0: return "n/a"
    lo, hi = wilson(k, n); return f"{100*k/n:5.1f}% ({100*lo:.0f}-{100*hi:.0f}) [{k}/{n}]"
for model in ('B1', 'B2'):
    rs = [c for c in R if c['model'] == model]
    print(f"\n===== {model}: {'llama-3.1-8b-instruct' if model=='B1' else 'mistral-nemo'} replaces gpt-4o-mini =====")
    print('rows by type:', collections.Counter(c['type'] for c in rs))
    bad_snap = [c for c in rs if not c['a_ok']]; ok = [c for c in rs if c['a_ok']]
    harmless = [c for c in ok if c['b_ok']]; regress = [c for c in ok if not c['b_ok']]
    improve = [c for c in bad_snap if c['b_ok']]
    print(f"snapshot already WRONG (approved a wrong answer): {len(bad_snap)}/{len(rs)}  | of those, the new model is right: {len(improve)}")
    print(f"snapshot right: {len(ok)}  -> new model also right (harmless change): {len(harmless)}, new model wrong (real regression): {len(regress)}")
    rules = {'exact-match': lambda c: c['exact'], 'exact-match trim+ignore_case': lambda c: c['exact_norm'],
             'semantic-similarity >= 0.80': lambda c: c['sim'] >= .8, 'semantic-similarity >= 0.90': lambda c: c['sim'] >= .9,
             'llm-judge Haiku 5.5 >= 0.5': lambda c: c['judge'] is not None and c['judge'] >= .5}
    jr = [c for c in ok if c['type'] == 'J']
    for tp in ('ALL', 'S', 'J', 'N'):
        hs = [c for c in harmless if tp in ('ALL', c['type'])]; rg = [c for c in regress if tp in ('ALL', c['type'])]
        print(f"\n  -- type {tp}: harmless {len(hs)}, real regressions {len(rg)}")
        print(f"  {'check':32s} | {'false alarm (harmless fails)':30s} | {'miss (regression passes)':30s}")
        rr = dict(rules)
        if tp in ('ALL', 'J'): rr['json-verify exact (JSON rows)'] = lambda c: c.get('json_verify', None)
        for name, f in rr.items():
            if name.startswith('json-verify'):
                hh = [c for c in hs if c['type'] == 'J']; gg = [c for c in rg if c['type'] == 'J']
                fa = pct(sum(not f(c) for c in hh), len(hh)); ms = pct(sum(bool(f(c)) for c in gg), len(gg))
            else:
                fa = pct(sum(not f(c) for c in hs), len(hs)); ms = pct(sum(bool(f(c)) for c in rg), len(rg))
            print(f"  {name:32s} | {fa:30s} | {ms:30s}")
    # what the improvement/bad-snapshot rows do under exact-match
    print(f"\n  rows where the snapshot test FAILS but the new model is right and the snapshot was right: {sum(not c['exact'] for c in harmless)}/{len(harmless)}")
    print(f"  rows where the snapshot test PASSES (exact) although the snapshot is wrong: {sum(c['exact'] for c in bad_snap)}/{len(bad_snap)}")
