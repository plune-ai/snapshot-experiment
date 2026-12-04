"""Cost and latency of the three models on the 120 swap-experiment prompts, one request at a time (temperature 0, max_tokens 200).
Also records the model id and the routed provider the API reports, which the first run did not store."""
import json, os, re, sys, time, statistics as st, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from items import ITEMS; from items2 import J, N
env = os.environ   # OPENAI_API_KEY and OPENROUTER_API_KEY come from the environment, never from files
PROMPTS = [q for q, _, _ in ITEMS] + [x['q'] for x in J] + [x['q'] for x in N]
MODELS = {"A": "gpt-4o-mini", "B1": "meta-llama/llama-3.1-8b-instruct", "B2": "mistralai/mistral-nemo"}
def call(model, q):
    if model.startswith('gpt'):
        url, key = 'https://api.openai.com/v1/chat/completions', env['OPENAI_API_KEY']
    else:
        url, key = 'https://openrouter.ai/api/v1/chat/completions', env['OPENROUTER_API_KEY']
    body = json.dumps({"model": model, "temperature": 0, "max_tokens": 200, "messages": [{"role": "user", "content": q}]}).encode()
    t = time.perf_counter()
    r = json.load(urllib.request.urlopen(urllib.request.Request(url, body, {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}), timeout=120))
    return time.perf_counter() - t, r
out = {}
for k, m in MODELS.items():
    rows = []
    for q in PROMPTS:
        try: dt, r = call(m, q); rows.append({"latency_s": dt, "prompt_tokens": r['usage']['prompt_tokens'], "completion_tokens": r['usage']['completion_tokens'], "model_returned": r.get('model'), "provider": r.get('provider')})
        except Exception as e: rows.append({"error": str(e)})
    out[k] = rows
    json.dump(out, open(os.path.join(HERE, '..', 'data', 'cost_latency.json'), 'w'), indent=1)
    print(k, m, 'done', len([x for x in rows if 'error' not in x]), 'ok', flush=True)
