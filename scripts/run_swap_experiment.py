"""Model-swap snapshot experiment. 120 prompts (40 short facts, 40 JSON extractions, 40 calculations). Snapshots from model A (gpt-4o-mini, temp 0).
Candidates: answers of a cheaper model B (llama-3.1-8b-instruct, and mistral-nemo, via OpenRouter, temp 0). Ground truth per row is computed
(key fact / known JSON fields / computed number). Checks compare B with A's snapshot: exact-match, json-verify (JSON rows), semantic-similarity, llm-judge."""
import json, os, re, sys, subprocess, urllib.request, concurrent.futures as cf
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, '..', 'data'); sys.path.insert(0, HERE)
from items import ITEMS; from items2 import J, N
OAI, ANT, ORK = os.environ['OPENAI_API_KEY'], os.environ['ANTHROPIC_API_KEY'], os.environ['OPENROUTER_API_KEY']   # from the environment, never from files
def post(url, body, headers):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, json.dumps(body).encode(), headers), timeout=120))
def ask(model, q):
    for _ in range(3):
        try:
            if model.startswith('gpt'):
                r = post('https://api.openai.com/v1/chat/completions', {"model": model, "temperature": 0, "max_tokens": 200, "messages": [{"role": "user", "content": q}]}, {"Authorization": f"Bearer {OAI}", "Content-Type": "application/json"})
            else:
                r = post('https://openrouter.ai/api/v1/chat/completions', {"model": model, "temperature": 0, "max_tokens": 200, "messages": [{"role": "user", "content": q}]}, {"Authorization": f"Bearer {ORK}", "Content-Type": "application/json"})
            return (r['choices'][0]['message']['content'] or '').strip()
        except Exception as e: err = str(e)
    return f"[error: {err}]"
TASKS = [{"type": "S", "q": q, "key": k} for q, k, _ in ITEMS] + [{"type": "J", "q": x['q'], "truth": x['truth']} for x in J] + [{"type": "N", "q": x['q'], "truth": x['truth']} for x in N]
MODELS = {"A": "gpt-4o-mini", "B1": "meta-llama/llama-3.1-8b-instruct", "B2": "mistralai/mistral-nemo"}
OUT = os.path.join(DATA, 'swap_answers.json')
if not os.path.exists(OUT):
    def work(t): return {**t, **{k: ask(m, t['q']) for k, m in MODELS.items()}}
    with cf.ThreadPoolExecutor(8) as ex: rows = list(ex.map(work, TASKS))
    json.dump(rows, open(OUT, 'w'), ensure_ascii=False, indent=1)
rows = json.load(open(OUT))
def extract_json(t):
    m = re.search(r"```(?:json)?\s*(.*?)```", t, re.S)
    for cand in ([m.group(1)] if m else []) + [t]:
        try: return json.loads(cand)
        except Exception: pass
    s = t; i = s.find('{')
    while i != -1:
        depth = 0
        for j in range(i, len(s)):
            depth += (s[j] == '{') - (s[j] == '}')
            if depth == 0:
                try: return json.loads(s[i:j + 1])
                except Exception: break
        i = s.find('{', i + 1)
    return None
def close(a, b): return isinstance(a, (int, float)) and isinstance(b, (int, float)) and abs(a - b) < 0.005
def correct(t, ans):
    if t['type'] == 'S': return bool(re.search(t['key'], ans, re.I))
    if t['type'] == 'J':
        o = extract_json(ans)
        if not isinstance(o, dict): return False
        for k, v in t['truth'].items():
            if k not in o: return False
            if isinstance(v, (int, float)): 
                try: ok = close(float(o[k]), float(v))
                except Exception: ok = False
            else: ok = str(o[k]).strip().lower() == str(v).lower()
            if not ok: return False
        return True
    nums = re.findall(r'-?\d[\d,]*\.?\d*', ans.replace(' ', ''))
    return bool(nums) and close(float(nums[0].replace(',', '')), float(t['truth'])) if nums else False
def deep_eq(a, b): return a == b
recs = []
for r in rows:
    a_ok = correct(r, r['A'])
    for b in ('B1', 'B2'):
        recs.append({"type": r['type'], "q": r['q'], "model": b, "snapshot": r['A'], "answer": r[b], "a_ok": a_ok, "b_ok": correct(r, r[b])})
for c in recs:
    c['exact'] = c['answer'] == c['snapshot']; c['exact_norm'] = c['answer'].strip().lower() == c['snapshot'].strip().lower()
    if c['type'] == 'J':
        ea, eb = extract_json(c['snapshot']), extract_json(c['answer']); c['json_verify'] = (ea is not None and eb is not None and deep_eq(ea, eb))
texts = [c['snapshot'] for c in recs] + [c['answer'] for c in recs]
vec = json.loads(subprocess.run(['node', os.path.join(HERE, 'embed.mjs')], input=json.dumps(texts), capture_output=True, text=True, cwd=HERE).stdout)
n = len(recs)
for k, c in enumerate(recs): c['sim'] = sum(x * y for x, y in zip(vec[k], vec[n + k]))
def judge(c):
    crit = f"The output makes the same factual claims and gives the same values as the approved answer: {c['snapshot']!r}. Rewording and formatting differences are fine. A changed, wrong or missing value is a fail."
    prompt = ('You are a strict evaluator. Score from 0 to 1 how well the OUTPUT meets the CRITERIA. The OUTPUT is the answer to the INPUT; the CRITERIA are about the OUTPUT given that INPUT. Respond ONLY with JSON: {"score": <0..1>, "reason": "<short explanation>"}.\n\n'
              f"CRITERIA: {crit}\n\nINPUT:\n{c['q']}\n\nOUTPUT:\n{c['answer']}")
    r = post('https://api.anthropic.com/v1/messages', {"model": "claude-haiku-5-5", "max_tokens": 600, "messages": [{"role": "user", "content": prompt}]}, {"x-api-key": ANT, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    t = ''.join(b.get('text', '') for b in r['content'] if b.get('type') == 'text'); m = re.search(r'"score"\s*:\s*([0-9.]+)', t)
    return float(m.group(1)) if m else None
with cf.ThreadPoolExecutor(8) as ex: sc = list(ex.map(judge, recs))
for c, s in zip(recs, sc): c['judge'] = s
json.dump(recs, open(os.path.join(DATA, 'swap_candidates.json'), 'w'), ensure_ascii=False, indent=1)
print('rows', len(rows), 'records', len(recs), 'judge parse failures', sum(s is None for s in sc))
