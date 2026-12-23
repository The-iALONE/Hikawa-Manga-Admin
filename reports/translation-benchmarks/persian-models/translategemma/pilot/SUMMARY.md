# TranslateGemma 4B Q4_K_M pilot

Same ten difficult dialogues as the Gemma Persian pilot. Local llama.cpp, context 2048, requested full GPU offload, temperature 0. Rendered the embedded native English (en) to Persian (fa-IR) translation template; no character context or JSON constraint, so this is a native-task comparison rather than an identical-prompt comparison.

- 10/10 completed, nonempty translations; no output-limit truncation.
- Median request: 0.922 s; peak device GPU usage: 3113 MiB; peak process RSS: 2.82 GiB.
- Nonblind review: generally formal register. syn-002 reverses the sarcasm and negative meaning (badly → well); syn-022 mistranslates covering for someone as replacing them; syn-025 weakens hate to not liking; syn-026 has malformed Persian imperative. syn-027 retains the pronoun and relationship, but is formal. syn-021 avoids a literal chicken idiom but produces awkward grammar. The model is fast but does not qualify as a reliable direct manga translation candidate on this pilot. Defer the full run. No human scores claimed.

Raw prompts, responses and timings: `results.json` in this directory.
