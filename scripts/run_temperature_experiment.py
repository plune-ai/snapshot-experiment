"""Snapshot-test experiment for LLM outputs. 40 questions, snapshot = first answer at temperature 0 (gpt-4o-mini).
Candidates: (a) 5 reruns at temperature 0, (b) 3 variants at temperature 1 (natural rewording), (c) corrupted copies of the snapshot:
'swap' replaces the key fact with a wrong one, 'negate' negates the sentence. Ground truth is by construction: a candidate that still
states the key fact and was not corrupted should pass; a corrupted one should fail. Checks: exact-match (Plune flags), semantic-similarity
(Xenova/all-MiniLM-L6-v2 cosine, as Plune does), llm-judge (Claude Haiku 5.5, Plune's prompt shape), and a targeted `contains`."""
import json, os, re, sys, subprocess, urllib.request, random, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from items import ITEMS
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, '..', 'data')
OAI, ANT = os.environ['OPENAI_API_KEY'], os.environ['ANTHROPIC_API_KEY']   # keys come from the environment, never from files
OUT = os.path.join(DATA, 'answers.json')
def post(url, body, headers):
    req = urllib.request.Request(url, json.dumps(body).encode(), headers)
    return json.load(urllib.request.urlopen(req, timeout=120))
def answer(q, temp):
    r = post('https://api.openai.com/v1/chat/completions', {"model": "gpt-4o-mini", "temperature": temp, "max_tokens": 120, "messages": [{"role": "user", "content": q}]}, {"Authorization": f"Bearer {OAI}", "Content-Type": "application/json"})
    return r['choices'][0]['message']['content'].strip()
if not os.path.exists(OUT):
    rows = []
    def work(i):
        q, key, dist = ITEMS[i]
        snap = answer(q, 0)
        return {"i": i, "q": q, "key": key, "distractor": dist, "snapshot": snap,
                "reruns": [answer(q, 0) for _ in range(5)], "variants": [answer(q, 1.0) for _ in range(3)]}
    with cf.ThreadPoolExecutor(8) as ex: rows = list(ex.map(work, range(len(ITEMS))))
    json.dump(rows, open(OUT, 'w'), ensure_ascii=False, indent=1)
rows = json.load(open(OUT))
# build candidates
cands = []
def negate(s):
    for a, b in ((" is ", " is not "), (" are ", " are not "), (" can ", " cannot "), (" does ", " does not "), (" means ", " does not mean "), (" stands for ", " does not stand for ")):
        if a in s: return s.replace(a, b, 1)
    return None
for r in rows:
    key = re.compile(r['key'], re.I)
    has = lambda t: bool(key.search(t))
    r['snapshot_has_key'] = has(r['snapshot'])
    for kind, texts in (("rerun", r['reruns']), ("variant", r['variants'])):
        for t in texts:
            cands.append({"i": r['i'], "kind": kind, "text": t, "truth": "pass" if has(t) else "unclear"})
    if has(r['snapshot']):
        sw = key.sub(r['distractor'], r['snapshot'], count=1)
        if sw != r['snapshot']: cands.append({"i": r['i'], "kind": "swap", "text": sw, "truth": "fail"})
        ng = negate(r['snapshot'])
        if ng: cands.append({"i": r['i'], "kind": "negate", "text": ng, "truth": "fail"})
cands = [c for c in cands if c['truth'] != 'unclear']   # a harmless candidate must still state the key fact
print('snapshots containing the key fact:', sum(r['snapshot_has_key'] for r in rows), '/', len(rows), '| candidates:', {k: sum(c['kind'] == k for c in cands) for k in ('rerun', 'variant', 'swap', 'negate')})
snap = {r['i']: r['snapshot'] for r in rows}; qs = {r['i']: r['q'] for r in rows}; keys = {r['i']: r['key'] for r in rows}
# checks
for c in cands:
    s = snap[c['i']]
    c['exact'] = c['text'] == s
    c['exact_norm'] = c['text'].strip().lower() == s.strip().lower()
    c['contains'] = bool(re.search(keys[c['i']], c['text'], re.I))
texts = [snap[c['i']] for c in cands] + [c['text'] for c in cands]
vec = json.loads(subprocess.run(['node', os.path.join(HERE, 'embed.mjs')], input=json.dumps(texts), capture_output=True, text=True, cwd=HERE).stdout)
n = len(cands)
for k, c in enumerate(cands): c['sim'] = sum(a * b for a, b in zip(vec[k], vec[n + k]))
def judge(c):
    crit = f"The output makes the same factual claims as the approved answer: {snap[c['i']]!r}. Rewording is fine. A changed, contradicted or negated fact is a fail."
    prompt = ('You are a strict evaluator. Score from 0 to 1 how well the OUTPUT meets the CRITERIA. The OUTPUT is the answer to the INPUT; the CRITERIA are about the OUTPUT given that INPUT. Respond ONLY with JSON: {"score": <0..1>, "reason": "<short explanation>"}.\n\n'
              f"CRITERIA: {crit}\n\nINPUT:\n{qs[c['i']]}\n\nOUTPUT:\n{c['text']}")
    r = post('https://api.anthropic.com/v1/messages', {"model": "claude-haiku-5-5", "max_tokens": 600, "messages": [{"role": "user", "content": prompt}]}, {"x-api-key": ANT, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    t = ''.join(b.get('text','') for b in r['content'] if b.get('type')=='text'); m = re.search(r'"score"\s*:\s*([0-9.]+)', t)
    return float(m.group(1)) if m else None
with cf.ThreadPoolExecutor(8) as ex: sc = list(ex.map(judge, cands))
for c, s in zip(cands, sc): c['judge'] = s
json.dump(cands, open(os.path.join(DATA, 'candidates.json'), 'w'), ensure_ascii=False, indent=1)
print('judge failures to parse:', sum(s is None for s in sc))
