# Qwen3.6 local engine comparison — 2026-12-22

## Scope and setup

Initial feasibility test, not a final model-quality evaluation. Windows, Intel i5-10400F, 16 GB RAM, NVIDIA GTX 1650 4 GB. Both engines used the same `Qwen3.6-35B-A3B-UD-Q2_K_XL.gguf`, 8,192-token context and three synthetic dialogues (`syn-001`–`syn-003`) from `benchmarks/data/dialogues.jsonl`. Requests used temperature 0, `max_tokens=128`, JSON-object mode and thinking disabled. The same English system/user messages were sent to both OpenAI-compatible local endpoints; no network API was used.

- **PolyStrata:** installed server `C:\AI\PolyStrata\terminal\serve\server.py`, `strata-poly.exe`, model config under `C:\AI\PolyStrata\terminal\strata-qwen36-qwen3.6-35b-a3b-ud-q2_k_xl.json`, expert profile from `C:\AI\PolyStrata-data\packs\qwen36-qwen3.6-35b-a3b-ud-q2_k_xl\expert-profile.txt`, `--max-context 8192 --tail-skip 6`. Server log reports 898/10,496 routed experts on GPU, eight CPU threads and MTP drafts. A temporary copy of the config changed the port and log path only. Upstream documentation describes tail-skip as leaving out some lower-ranked experts outside VRAM, so it can change answers.
- **llama.cpp:** `llama-server` build 13059 (`dd3417bdc`), CPU `-ngl 0 -c 8192 -fa on -np 1 --spec-type draft-mtp --spec-draft-n-max 2 --reasoning off --no-reasoning-preserve -n 128`. An earlier project benchmark found five GPU layers much slower, but other offload configurations were not evaluated here.
- Engines ran sequentially, not concurrently. Ready times and memory are approximate: process-tree RSS and device-wide GPU usage sampled every second; WDDM GPU figure includes desktop processes, and RSS is not total RAM commitment. Outputs and per-request timing/usage are in `qwen-engine-comparison-2026-12-22.json`.

## Measured result

| Metric | PolyStrata | llama.cpp CPU/MTP |
|---|---:|---:|
| End-to-end request times | 5.87, 5.60, 5.14 s | 6.34, 6.59, 4.06 s |
| Median end-to-end | 5.60 s | 6.34 s |
| Reported decode rate per request | 17.4, 25.0, 29.0 tok/s | 7.46, 6.34, 7.71 tok/s |
| Reported prompt throughput | 26.9, 29.9, 28.4 tok/s | 18.8, 23.5, 22.9 tok/s |
| Valid JSON with nonempty Persian | 3/3 | 3/3 |
| Sampled peak process-tree RSS | 8.61 GiB | 8.98 GiB |
| Sampled peak system memory used | 12.98 GiB | 13.20 GiB |
| Sampled peak GPU device usage | 3,603 MiB | 937 MiB |
| Time to API readiness | 4.15 s | 8.05 s |

The server chat templates are **not identical**: PolyStrata reports 125–129 input tokens while llama.cpp reports 58–62, with llama.cpp caching 30 prefix tokens on later requests and PolyStrata reporting none. Completion lengths also vary, and engine timing definitions need not be identical. Decode rates exclude prompt time and should not be read as end-to-end translation speed. There is only one short run per case, no controlled warmup or statistical confidence, and GPU hybrid/tail-skip versus CPU MTP is not an apples-to-apples backend comparison. The first attempted PolyStrata requests had thinking enabled and hit the 128-token cap (HTTP 502, no answer); the final comparison explicitly disabled thinking for both.

## Qualitative observations

All six outputs were valid JSON. The first translations were understandable; on the sarcastic second dialogue both used «پلنت», a word choice a Persian reviewer may prefer to replace with «نقشه‌ات». For the idiom in the third dialogue both returned variants of «قصد ندارم تو را راحت بگذارم», which could miss the intended sense of not letting someone escape responsibility. These are preliminary observations, not blind human scores or a quality ranking.

## Next steps

Run a repeatable comparison with equivalent templates/tokenization and cache policies, including PolyStrata with tail-skip 0 and 6, and relevant llama.cpp CPU/GPU configurations. Repeat at 4K/8K/16K/32K where memory permits, report failure/OOM, warmup and multiple repetitions, and score a larger fixed translation set blindly. Record runtime versions, sampling, prompts and reproducible commands. Do not select the production engine solely from this smoke test.
