# Experiment manifest

Everything needed to interpret (and to be careful about) the numbers. Dates are 2026-12-04.

## Models and settings
| Item | Value |
|---|---|
| Baseline (snapshots) | OpenAI Chat Completions, model alias `gpt-4o-mini` |
| Replacement 1 | OpenRouter, `meta-llama/llama-3.1-8b-instruct` |
| Replacement 2 | OpenRouter, `mistralai/mistral-nemo` |
| Generation | temperature 0, max_tokens 200, no top_p, no seed; one request per prompt; the script retries a failed request up to 3 times |
| Judge | Anthropic `claude-haiku-5-5` (alias), max_tokens 600, no temperature set, pass threshold 0.5; prompt shape of Plune's `llm-judge` (CRITERIA, INPUT, OUTPUT) with the approved answer written into the criterion (see `scripts/run_swap_experiment.py`) |
| Embeddings | `Xenova/all-MiniLM-L6-v2` via `@huggingface/transformers` 4.2.0, mean pooling, normalised; cosine similarity is the dot product (the model Plune's `semantic-similarity` uses) |
| Temperature experiment | temperature 0 for the snapshot and 5 reruns, temperature 1.0 for 3 variants, same baseline model |

**Not recorded in the first run:** the exact model version an alias resolved to, and which provider OpenRouter routed each request to. `data/cost_latency.json` records both for a second pass over the same 120 prompts (same aliases, later the same day): OpenAI returned `gpt-4o-mini-2024-07-18`; OpenRouter routed Llama 3.1 8B to Groq (118 of 120) and Amazon Bedrock and CoreWeave (1 each), and Mistral Nemo to NextBit, Io Net, Parasail and DeepInfra. That is the closest available evidence, not proof of what the first run hit.

## Data
- Prompts: `scripts/items.py` (40 short facts, hand-written, each with a key-fact regex and a wrong replacement), `scripts/items2.py` (40 JSON extraction tasks and 40 calculations generated with seed 20261204).
- Ground truth per row: facts, the key-fact regex matches the answer (case-insensitive); JSON, all five fields equal the known values (numbers within 0.005, strings case-insensitively; the JSON is read from a code fence or from the text); calculations, the first number in the answer equals the computed value within 0.005.
- A row is a **harmless change** if the snapshot is right and the new answer is right, a **real regression** if the snapshot is right and the new answer is wrong. Rows whose snapshot is wrong (4 of 120) are counted apart.
- **Evaluation contract used:** the content must be right. The format may differ (wording, a code fence around JSON). Under a stricter contract that fixes the format, some "harmless" rows would count differently.

## Checks
`exact-match`: raw string equality with the snapshot. Similarity: cosine of the embeddings of the new answer and the snapshot, pass at or above the threshold. JSON comparison: the JSON read from each text, compared as values (what Plune's `json-verify` does in `exact` mode). Judge: score at or above 0.5.

## Versions
Plune CLI 0.39.14 for the earlier judge pilots and the MCP snapshot demo; 0.45.0 for the `json-verify` mutation test and the `contains` trap (`json-verify` needs 0.40.0 or newer). The swap and temperature experiments call the provider APIs directly: no Plune completion cache was involved. The mutation tests use Plune stubs.

## Open items
No seed was available for the baseline; the first run did not store token usage (the cost and latency pass did); the replacement models' provider routing was not pinned.
