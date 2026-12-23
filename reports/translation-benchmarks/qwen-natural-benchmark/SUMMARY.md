# Qwen Persian fluency follow-up

Same 30 synthetic dialogues from `benchmarks/qwen_engine_benchmark.py`, same PolyStrata P2 configuration (Qwen3.6 UD-Q2_K_XL, 8192 context, tail-skip 0, MTP on, thinking off, temperature 0, max 128 output tokens). Compared the previous P2 baseline with a revised direct translation prompt and a separate polishing prompt supplied with the English, character context and original P2 draft. Both new runs used loopback only. No paid API.

| Method | Valid JSON | Median request time | Median prompt tokens |
|---|---:|---:|---:|
| Original direct | 30/30 | 4.98 s | 129.5 |
| Revised direct | 30/30 | 7.80 s | 216.5 |
| Polish stage only | 30/30 | 7.54 s | 216 |
| Original + polish | 30/30 final | 12.65 s (median of paired sums) | — |

Revised direct changed 27/30 Persian strings; polishing changed 10/30. JSON validity does not measure linguistic quality. Times are from separate runs, not controlled repeat timings.

## Qualitative review (nonblind assistant review)

| Case | Original | Revised direct | Polish |
|---|---|---|---|
| syn-005 | خوب گوش کن. من این را فقط یک بار می‌گویم. | خوب گوش کن. این حرف رو فقط یک بار می‌زنم. | خوب گوش کن. من این حرف را فقط یک بار می‌زنم. |
| syn-006 | توسل به تعظیم و عذرخواهی کافی نیست. | فقط تعظیم کردن و عذرخواهی کردن کافی نیست. | فقط تعظیم کردن و عذرخواهی کردن کافی نیست. |
| syn-011 | ما همین الان هم در دردسر عمیقی گیر افتادیم. | ما تو دردسر عمیقی گیر افتادیم. | ما همین الان هم تو دردسر عمیقی گیر افتادیم. |
| syn-024 | فکر می‌کردم دیگه برای همیشه از دستت دادم. | فکر می‌کردم دیگه از دستت دادم. | فکر می‌کردم دیگه برای همیشه از دستت دادم. |
| syn-025 | حتی الان هم نمی‌تونم خودمو مجبور کنم که ازش متنفر بشم. | حتی الان هم نمی‌تونم دلم بیاره از دستش بدم. | حتی الان هم نمی‌تونم خودمو مجبور کنم که ازش متنفر بشم. |
| syn-026 | نذاره نامه رو ببینه. | نذار نامه رو ببینه. | نذاره نامه رو ببینه. |
| syn-027 | تو به او قول دادی، نه به من. | قولش رو به مادرمون دادی، نه به من. | تو به او قول دادی، نه به من. |
| syn-029 | من نگفتم که طرفدارتم. | من نگفتم که طرفتم. | من نگفتم که تو رو دارم. |

Revised direct improves several colloquial forms and fixes the imperative in syn-026 but omits “already” (011), “for good” (024), and substantially changes “hate her” (025). In 027 the mother is supplied in the character context, so it is not invented, but the explicit wording is less faithful to the source pronoun and may spoil intentional ambiguity. Polish retains most original output, preserves 024/025, yet fails to correct 026 and introduces a meaning error in 029. Both methods still struggle with idioms (021/022). The revised prompt is not a uniformly better replacement; the same Qwen model is not a reliable independent semantic checker. Retain the drafts as separate suggestions for admin comparison. No numerical human quality score or final winner is claimed.

Raw data: `reports/translation-benchmarks/qwen-full-benchmark/results.json`, `reports/translation-benchmarks/qwen-natural-benchmark/results.json`, `reports/translation-benchmarks/qwen-polish-benchmark/results.json`. Reproduce the follow-up with `--natural-only` and `--polish-only` using the PolyStrata Python environment. Next local/free-model research should prioritize Persian fluency and independent source verification; the paid API pilot remains pending. Use the same frozen prompt and dialogue set in later model comparisons.
