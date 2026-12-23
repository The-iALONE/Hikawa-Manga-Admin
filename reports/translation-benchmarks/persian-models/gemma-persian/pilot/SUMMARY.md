# Gemma 3 Persian 4B Q4_K_M pilot

Ten selected difficult dialogues from the frozen 30-case benchmark, with the same direct and source-aware polishing prompts used for Qwen. Local llama.cpp, 2048 context, requested full GPU offload, temperature 0. Both stages produced 10/10 valid JSON.

| Stage | Median request | Peak device GPU usage | Peak process RSS |
|---|---:|---:|---:|
| Direct | 1.52 s | 3107 MiB | 3.26 GiB |
| Polish | 1.53 s | 3105 MiB | 2.82 GiB |

First direct request took 42.03 s; subsequent requests were approximately 1.3–1.6 s. GPU usage is device-wide.

Qualitative nonblind review: direct syn-002 is conversational and accurate, but syn-006 invents an unrelated action, syn-011 loses the meaning of being in trouble, syn-022 reverses the covering-for-you idiom, and syn-026 invents taking the letter and disliking it. Polishing also introduces meaning errors in syn-006 and syn-022, preserves the literal chickens idiom in syn-021, and changes the interlocutor's register in syn-026. It preserves syn-024 and syn-025 adequately but does not markedly improve fluency. The model is fast but does not qualify as a reliable polishing or direct translation candidate on this selected pilot; defer the full 30-case run. No human score claimed.

Raw outputs and configuration: `results.json` in this directory.
