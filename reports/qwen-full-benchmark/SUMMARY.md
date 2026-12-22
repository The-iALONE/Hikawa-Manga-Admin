# Qwen engine benchmark — 2026-12-22/23

## Scope

Same Qwen3.6-35B-A3B UD-Q2_K_XL GGUF, Windows, i5-10400F, GTX 1650 4 GB, 16 GB RAM. Six configurations screened at 8192 context, one warmup and three measured requests (199 input tokens and 128 generated tokens each). P1/P2/L3 then each translated 30 synthetic dialogues. Total main run 54 min 28 s; no paid API. The raw report is `results.json`; `memory-recheck/results.json` is a separate short repeat. Reproduce with `benchmarks/qwen_engine_benchmark.py` in the PolyStrata Python environment. Input templates differ on the translation calls (128 vs 61 tokens on the first case); the performance cases report equal token counts. Cache is reported rather than assumed disabled on both servers.

## Speed screening

| Config | Settings | Median total seconds | Median decode tok/s | Median end-to-end tok/s |
|---|---|---:|---:|---:|
| P1 | PolyStrata tail-skip 6 + MTP | 11.08 | 30.1 | 11.55 |
| P2 | PolyStrata tail-skip 0 + MTP | 12.19 | 25.8 | 10.50 |
| P3 | PolyStrata tail-skip 0, no MTP block (lookup still enabled) | 12.00 | 25.5 | 10.67 |
| L1 | llama.cpp CPU + MTP | 20.55 | 7.92 | 6.23 |
| L2 | llama.cpp CPU, no MTP | 24.62 | 6.25 | 5.20 |
| L3 | llama.cpp 5 GPU layers + MTP | 16.92 | 9.89 | 7.56 |

## Context and translation

| Workload | P1 | L3 |
|---|---:|---:|
| 681 input / 128 output, median of 3 | 19.95 s | 23.45 s |
| 2352 input / 256 output, median of 3 | 107.30 s | 61.05 s |
| 4608 input / 512 output | timeout (first repeat) | 123.38 s (median of 3) |
| context capacity 4096, 2608 input/128 output | 111.19 s | 53.20 s |
| context capacity 16384, about 10K input/128 output | timeout | 171.16 s (9953 input) |
| context capacity 32768, about 20K input | timeout | timeout |

The per-request timeout is 180 s, not proof of OOM or maximum supported context. Context capacity is not the actual prompt length; 32K was not filled, 64K not attempted. The successful cases preserved the requested secret code. The P1 warm-cache cases were skipped after a timeout; L3 warm-cache repeat was 13.55 s versus 23.81 s. No direct cache comparison is possible. Thinking-enabled translation delivered no valid answer in all six requests at the 384-token cap; logs show thinking exhaustion. P1 streaming error parsing was subsequently fixed.

| Translation setting | Valid JSON | Median request | Mean request |
|---|---:|---:|---:|
| P1 | 30/30 | 4.88 s | 5.06 s |
| P2 | 30/30 | 4.98 s | 5.17 s |
| L3 | 30/30 | 5.36 s | 5.55 s |

Exact Persian string matches across the 30 cases: P1/P2 13, P1/L3 17, P2/L3 15. Exact match is not semantic quality. Nonblind assistant review finds mostly similar meanings, with shared literal idiom errors (`syn-021`), missing context for covering someone's mistakes (`syn-022`), and wrong imperative person (`syn-026`). P2 is notably more accurate on `syn-027` ("تو به او قول دادی، نه به من") than P1/L3 ("تو قولش رو دادی، نه من"). P1 is more natural on `syn-006`. P2 improves `syn-019` but P1/L3 are closer on some other lines. No robust semantic-quality winner is established; human rubric scoring and a representative real/permission-safe corpus remain pending. The 30 requests per config succeeded consecutively, but this is not a long-duration stability guarantee.

## Memory recheck

The original monitor recorded zeros because `nvidia-smi` returned decimal temperature strings, which the integer parser rejected. Fixed parser and repeated one short 8K-context request for each finalist. Values below are measured separately, not original run peaks. Device-wide GPU use includes desktop; process-tree RSS can count shared pages more than once.

| Config | Process RSS GiB | Used system RAM GiB | GPU MiB | Peak GPU temp C |
|---|---:|---:|---:|---:|
| P1 | 10.15 | 13.59 | 3463 | 41.7 |
| P2 | 10.18 | 13.64 | 3451 | 42.1 |
| L3 | 10.44 | 13.78 | 2379 | 40.8 |

## Recommendation

Use PolyStrata at 8K, tail-skip 0 + MTP (P2) as provisional translation default: avoids approximate expert omission, costs only about 2% median time versus P1 on the 30 translations, and still beats L3 on short workloads. P1 remains an optional speed preset. Use llama.cpp five GPU layers + MTP (L3) for long input/prefill-heavy work when the measured data supports it. Avoid treating the engine-only benchmark as a Persian model selection; both engines need downstream polishing/semantic verification. No weighted final score is claimed without blinded human quality ratings, comparative long-context memory and complete context runs. P0.1 has a practical provisional decision, with long-context and quality limitations retained for later work.
