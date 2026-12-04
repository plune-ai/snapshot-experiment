// reads a JSON array of strings from stdin, writes a JSON array of normalised mean-pooled MiniLM vectors (the model Plune's semantic-similarity uses)
import { pipeline } from '@huggingface/transformers';
let raw = ''; for await (const c of process.stdin) raw += c;
const texts = JSON.parse(raw);
const ex = await pipeline('feature-extraction', 'Xenova/all-MiniLM-L6-v2');
const out = [];
for (const t of texts) out.push(Array.from((await ex(t, { pooling: 'mean', normalize: true })).data));
process.stdout.write(JSON.stringify(out));
