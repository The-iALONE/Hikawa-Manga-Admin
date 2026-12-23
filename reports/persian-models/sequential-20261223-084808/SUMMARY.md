# Sequential local Qwen → Persian polishing benchmark

Fresh P2 translation of the same frozen 30 dialogues, then three independent polishing passes over the identical saved drafts. Each server was terminated before the next started. Qwen: PolyStrata, tail-skip 0, MTP on, thinking off, context 8192, original direct prompt. Gemma Persian and Dorna 2: llama.cpp, context 2048, source-aware polishing prompt, respectively 99 requested GPU layers and 18 GPU layers. TranslateGemma: native fa-IR → fa-IR template, draft only, plain text; experimental identity-language translation, not instruction-following polishing. All at temperature 0, local loopback only, no paid API or new model downloads.

## Measured results

| Stage | Completed | Median request | Sum of requests | Server ready | Peak device VRAM | Peak process RSS | Peak system RAM |
|---|---:|---:|---:|---:|---:|---:|---:|
| Qwen draft | 30/30 JSON | 3.578 s | 111.188 s | 8.063 s | 3725 MiB | 8.07 GiB | 13.06 GiB |
| Gemma Persian polish | 30/30 JSON | 1.516 s | 46.297 s | 6.094 s | 3347 MiB | 2.82 GiB | 7.70 GiB |
| TranslateGemma polish | 30/30 text | 0.8595 s | 26.624 s | 4.547 s | 3353 MiB | 2.82 GiB | 7.70 GiB |
| Dorna 2 polish | 30/30 JSON | 6.1485 s | 197.516 s | 6.531 s | 3479 MiB | 5.00 GiB | 9.89 GiB |

All 120 outputs completed without request errors, empty responses or output-limit truncation. Total elapsed wall time 410 s, including all server startups, shutdowns and reporting. GPU memory is device-wide; RSS is process-tree RSS and may count shared pages twice.

| Pipeline | Median paired request sum | Total request sum for 30 | Exact unchanged drafts |
|---|---:|---:|---:|
| Qwen + Gemma Persian | 5.117 s | 157.485 s | 10/30 |
| Qwen + TranslateGemma | 4.4445 s | 137.812 s | 0/30 |
| Qwen + Dorna 2 | 9.844 s | 308.704 s | 4/30 |

Paired times exclude model swaps; these are batch processing results, not per-dialogue model reload latency. Separate runs of P2 in earlier benchmarks had different request times and some different translations; this run uses its own shared fresh drafts.

## Nonblind qualitative review of all 30 cases

| Case | Qwen draft | Gemma Persian | TranslateGemma | Dorna 2 |
|---|---|---|---|---|
| 001 | understandable, weak rain phrasing | improves intensity, still formal rain noun | more formal | punctuation only |
| 002 | accurate sarcasm, informal loanword | loses possessive | removes negative outcome | adds invented sarcastic sentence |
| 003 | weak accountability idiom | changes to releasing | still literal | malformed |
| 004 | adequate | unchanged | more formal | unchanged |
| 005 | mixed register | more formal | plural/formal imperative | stiff wording |
| 006 | adequate | removes bow/apology, adds showing respect | removes bow | adds responsibility/reparation |
| 007 | understandable | unchanged | formalizes | formalizes |
| 008 | somewhat stiff | small word-order change | formalizes | mixed register |
| 009 | adequate | slightly more natural causal phrase | formal pronouns | changes hypothetical to past |
| 010 | adequate | adds small child emphasis | loses obvious | adds invented insult |
| 011 | literal deep trouble | unchanged | more formal, weakens already | adds invented plan |
| 012 | mixed register | improves colloquial conditional | formalizes | awkward verb |
| 013 | changes imperative to statement | retains issue | invents morning | changes to having a meeting |
| 014 | adequate | unchanged | replaces smile with serious tone | unchanged |
| 015 | adequate but stiff | restores repeated verb | shifts past to future | adds repetitive sentence |
| 016 | colloquial, awkward spelling | formal spelling/register | formalizes | improves spelling |
| 017 | natural | unchanged | formalizes | unchanged |
| 018 | awkward interjection | natural interjection, makes sarcasm explicit | weakens sarcasm | changes to questions |
| 019 | sarcasm depends on context | little change | changes last time to previous occasions | punctuation only |
| 020 | misses timing sarcasm | changes to question | changes who should come | changes to question |
| 021 | literal idiom | still literal | still literal, formal | unchanged |
| 022 | wrong covering idiom | retains shelter error | broadens to support | changes to compensation |
| 023 | plausible but supplies enemy | unchanged | more formal | more formal |
| 024 | shifts loss to never returning | unchanged | formalizes | spelling only |
| 025 | accurate, stiff | minor spacing | more formal | more formal |
| 026 | wrong imperative | changes to plural imperative | unrelated forecast sentence | malformed imperative |
| 027 | accurate pronoun, formal | explicitly names mother from context | preserves pronoun, formalizes | explicitly names mother from context |
| 028 | natural | unchanged | formalizes | formalizes |
| 029 | weak side idiom | unchanged | formalizes | changes never said to said I am not |
| 030 | adequate | unchanged | drops this means what | drops confirmation tag |

No numerical human quality score is claimed; this is a qualitative assistant review. Gemma Persian is the most promising of the tested polishers for occasional optional suggestions (e.g. 001/012), but introduces serious semantic omissions (006), fails to correct shared errors (021/022), and leaves 10 drafts unchanged. TranslateGemma's same-language experiment consistently favors formal Persian and can drift substantially (002/013/026). Dorna frequently adds unsourced material (002/006/010/011/015) and changes meaning (009/029). None is suitable as a mandatory automatic replacement stage. Retain Qwen P2 as the provisional direct translator; offer optional separately labeled candidates to the admin, preserve drafts and require human approval. The specialized lightweight T5 formal-to-informal and EN-FA translator tests remain pending internet authorization.

Full raw results, prompts, draft mapping, timings and memory peaks: `results.json` in this directory. Reproduce with `benchmarks/persian_model_benchmark.py pipeline` in the PolyStrata Python environment; each execution creates a new timestamped report directory.
