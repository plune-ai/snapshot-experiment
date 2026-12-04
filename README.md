# snapshot-experiment

The data and scripts behind the article "Model-swap day: what your snapshot tests tell you when you switch to a cheaper model". It measures how snapshot checks (exact match, JSON verification, embedding similarity, an LLM judge) behave when an LLM feature changes.

## Experiment 1: model swap (the main one)
120 prompts, 40 each of: short facts, JSON extraction from a sentence, calculations. `gpt-4o-mini` at temperature 0 supplies the **snapshots**. Two cheaper models, `meta-llama/llama-3.1-8b-instruct` and `mistralai/mistral-nemo` (via OpenRouter, temperature 0), answer the same prompts. The right answer to every row is computed by construction (a key fact, known JSON fields, a computed number), so each new answer is a harmless change (snapshot right, new answer right) or a real regression (snapshot right, new answer wrong). Four snapshots were wrong from the start and are counted apart.
Checks compare the new answer with the snapshot: `exact-match`; a JSON comparison that reads the JSON out of the answer, like Plune's `json-verify` in its default mode; cosine similarity of local MiniLM embeddings (the model Plune's `semantic-similarity` uses); an LLM judge (Claude Haiku 5.5) with the approved answer in its criterion.
Files: `data/swap_answers.json`, `data/swap_candidates.json`, `scripts/items.py`, `scripts/items2.py`, `scripts/run_swap_experiment.py`, `scripts/analyze_swap.py`.

## Experiment 2: temperature and corrupted copies
40 short technical questions, the first temperature-0 answer as the snapshot, 5 reruns at temperature 0, 3 variants at temperature 1, and corrupted copies (a swapped fact, a negated sentence). Files: `data/answers.json`, `data/candidates.json`, `scripts/run_temperature_experiment.py`, `scripts/analyze_temperature.py`.

## MCP contract snapshot (illustration, not measured)
`mcp-demo/` holds a snapshot taken with `plune mcp snapshot` from the reference "everything" MCP server, a copy edited to look like an older contract, and the output of `plune mcp diff` (3 breaking changes).

## Reproduce the tables (no keys needed)
```bash
python3 scripts/analyze_swap.py
python3 scripts/analyze_temperature.py
```
To regenerate the data you need `OPENAI_API_KEY`, `ANTHROPIC_API_KEY` and `OPENROUTER_API_KEY` in the environment and `@huggingface/transformers` installed next to `scripts/embed.mjs`; the new run gives slightly different answers.

## Limits
120 and 40 short prompts, English only, two replacement models, a small number of real regressions (16 and 25), so miss rates have wide intervals. The right answers are computed by the authors; there are no human labels. The judge saw the approved answer. A different embedding model gives different similarity numbers. The JSON runs cannot say how many broken JSON answers `json-verify` would miss, because neither model made a real JSON mistake.

## Licence
Code MIT (`LICENSE`), data CC BY 4.0 (`LICENSE-DATA`).
