"""Builds a Plune config + stub file that feeds 12 kinds of mutated JSON answers to the REAL json-verify assertion (stubs answer the model call, so no model is paid).
usage:  python3 scripts/make_json_verify_mutations.py OUTDIR   then  cd OUTDIR && plune run   and   python3 scripts/summarize_json_verify.py OUTDIR
Needs @plune-ai/cli 0.40.0 or newer (json-verify). The JSON values are the ground-truth objects of the JSON extraction tasks in scripts/items2.py."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from items2 import J
out = sys.argv[1]; os.makedirs(os.path.join(out, 'stubs'), exist_ok=True)
bases = [x['truth'] for x in J[:10]]
dumps = json.dumps
def muts(o):
    keys = list(o.keys()); r = {}
    r['key-order changed'] = dumps({k: o[k] for k in reversed(keys)}, indent=2)
    r['compact whitespace'] = dumps(o, separators=(',', ':'))
    r['markdown fence'] = "```json\n" + dumps(o, indent=2) + "\n```"
    r['value changed'] = dumps({**o, 'amount_eur': round(o['amount_eur'] + 1, 2)}, indent=2)
    r['field missing'] = dumps({k: v for k, v in o.items() if k != 'city'}, indent=2)
    r['number as string'] = dumps({**o, 'order_id': str(o['order_id'])}, indent=2)
    r['null value'] = dumps({**o, 'carrier': None}, indent=2)
    r['broken JSON'] = dumps(o, indent=2)[:-2] + ",\n}"
    r['duplicate key (wrong first)'] = dumps(o, indent=2).replace('{\n  ', '{\n  "city": "ZZZ",\n  ', 1)
    r['extra field'] = dumps({**o, 'note': 'extra'}, indent=2)
    r['prose around JSON'] = "Here is the JSON you asked for:\n" + dumps(o, indent=2) + "\nLet me know if you need anything else."
    r['number format 371.640'] = dumps(o, indent=2).replace(str(o['amount_eur']), str(o['amount_eur']) + '0')
    return r
names = list(muts(bases[0]).keys()); stubs = []; evals = []
for bi, o in enumerate(bases):
    ms = muts(o)
    for mode in ('auto', 'strict'):
        rows = []
        for ni, nm in enumerate(names):
            pid = f"MUT-{bi:02d}-{mode}-{ni:02d}"; rows.append({"vars": {"p": pid}})
            stubs.append({"path": "/v1/chat/completions", "body": {"messages": [{"role": "user", "content": pid}]},
                          "response": {"json": {"id": "x", "object": "chat.completion", "model": "stub", "choices": [{"index": 0, "message": {"role": "assistant", "content": ms[nm]}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 5, "completion_tokens": 20, "total_tokens": 25}}}})
        evals.append({"id": f"base{bi:02d}-{mode}", "stubs": "stubs/all.stubs.json", "prompt": "{{p}}", "dataset": {"examples": rows},
                      "assertions": [{"type": "json-verify", "mode": "exact", "extract": mode, "expected": o}]})
json.dump({"version": 1, "stubs": stubs}, open(os.path.join(out, 'stubs', 'all.stubs.json'), 'w'))
json.dump({"version": 1, "provider": {"type": "openai", "model": "gpt-4o-mini", "temperature": 0, "max_tokens": 50}, "evals": evals}, open(os.path.join(out, 'plune.yaml'), 'w'), indent=1)
json.dump(names, open(os.path.join(out, 'names.json'), 'w'))
print(len(evals), 'evals,', len(stubs), 'stubbed answers')
