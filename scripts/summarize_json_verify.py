"""usage: python3 scripts/summarize_json_verify.py OUTDIR   (after `plune run` in OUTDIR)"""
import json, os, sys, collections
out = sys.argv[1]; names = json.load(open(os.path.join(out, 'names.json'))); d = json.load(open(os.path.join(out, '.plune', 'last-run.json')))
res = collections.defaultdict(lambda: collections.defaultdict(list))
for ev in d['evals']:
    mode = ev['id'].split('-')[1]
    for ni, row in enumerate(ev['rows']): res[names[ni]][mode].append(row['assertions'][0]['passed'])
print(f"{'mutation':32s} | extract auto | extract strict")
for n in names: print(f"{n:32s} | {sum(res[n]['auto']):2d}/{len(res[n]['auto'])} pass     | {sum(res[n]['strict']):2d}/{len(res[n]['strict'])} pass")
