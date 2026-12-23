# Dorna 2 Llama 3.1 8B Q4_K_M imatrix pilot

Same ten difficult dialogues and frozen direct/polish prompts as Gemma Persian. Local llama.cpp, 18 GPU layers, context 2048, temperature 0. Both stages produced 10/10 valid JSON.

| Stage | Median request | Peak device GPU usage | Peak process RSS |
|---|---:|---:|---:|
| Direct | 6.55 s | 3479 MiB | 5.47 GiB |
| Polish | 6.88 s | 3503 MiB | 4.97 GiB |

First direct request took 35.06 s. Device-wide GPU memory includes desktop usage.

Nonblind review: direct syn-027 preserves the pronoun, and syn-025 preserves the main meaning (formal register). However, direct syn-011 mixes English words into Persian and invents an escape plan; syn-022 adds a lecture; syn-024 adds an unrelated clause; syn-021 remains literal and malformed. Polishing adds unsourced sentences to syn-002, syn-006 and syn-011, reverses who is lost in syn-024, leaves syn-022 and syn-026 awkward and replaces the pronoun with mother in syn-027. The model executes locally but does not qualify as a reliable direct translator or source-aware polisher on this pilot. Defer the full run. No human scores claimed.

Raw prompts, configuration, responses and timings: `results.json` in this directory.
