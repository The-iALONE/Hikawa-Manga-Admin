# Direct translation with self-edit instruction — WinkAPI follow-up

Same frozen 30 dialogues and character contexts as the first paid pilot, three GPT models, source-only input, one request per dialogue. No Qwen draft is supplied. The previous natural-Persian prompt is extended with explicit native-editor revision, emotional subtext, ambiguity, idiomatic equivalence and final semantic checking instructions. Reasoning effort none, 256 output token cap, provider-default temperature, JSON object. The instruction requests internal self-editing; only final outputs are observable, so an actual separate internal editing pass cannot be verified.

| Model | Valid JSON | Input tokens | Output tokens | Cost for 30 | Median request | 200 dialogues | Exact unchanged vs old direct |
|---|---:|---:|---:|---:|---:|---:|---:|
| Luna | 30/30 | 7764 | 696 | $0.0011244 | 1.766s | $0.007496 | 13/30 |
| Terra | 30/30 | 7764 | 698 | $0.011254 | 2.0625s | $0.075027 | 11/30 |
| Sol | 30/30 | 7764 | 711 | $0.022638 | 2.0395s | $0.150920 | 13/30 |

90/90 successful; usage-priced cost $0.0350164, both paid pilots together $0.0609472 including first pilot smoke tests. Standard WinkAPI pricing, not independently reconciled against dashboard. Extra input increased cost per dialogue by approximately 43–44%; output token counts nearly unchanged. Separate runs at provider-default temperature; differences cannot be attributed exclusively to prompt changes without replicates.

## Qualitative comparison of all 30 cases

| Case | Luna change | Terra change | Sol change |
|---|---|---|---|
| 001 | natural departure wording | stronger obligation | natural departure wording |
| 002 | unchanged | less expressive | stronger sarcasm |
| 003 | fixes invented punishment, idiomatic | retains idiom | minor emphasis change |
| 004 | slightly less conversational tense | unchanged | unchanged |
| 005 | unchanged | unchanged | more literal |
| 006 | unchanged | bow becomes lowering head | bow becomes bending head, formal |
| 007 | more conversational | pluralizes type | more conversational |
| 008 | awkward extra object marker | unchanged | natural negative paraphrase |
| 009 | unchanged | unchanged | unchanged |
| 010 | clear vs obvious | singularizes obvious thing | natural conversational phrasing |
| 011 | more concise and natural | more natural intensity | unchanged |
| 012 | unchanged | orthography | unchanged |
| 013 | less clearly imperative | more neutral arrangement | spelling only |
| 014 | unchanged | awkward spelling | slight wording change |
| 015 | unchanged | colloquial contraction | unchanged |
| 016 | unchanged | unchanged | less contracted |
| 017 | word order | unchanged | unchanged |
| 018 | slightly stiffer | more idiomatic | drops explicit repeat marker but retains another |
| 019 | unchanged | slight emphasis change | unchanged |
| 020 | still less clearly sarcastic | less idiomatic than previous | explicit interruption, retains sarcasm |
| 021 | remains literal | retains Persian proverb | retains concise meaning-based translation |
| 022 | improves idiomatic fluency | awkward preposition | natural idiom, slightly verbose |
| 023 | makes saving life explicit | unchanged | unchanged |
| 024 | unchanged | unchanged | colloquial preposition |
| 025 | minor verb change | minor time phrase change | retains emotional nuance |
| 026 | unchanged, correct | unchanged, correct | unchanged, correct |
| 027 | unchanged, correct | drops explicit you, verb retains person | unchanged |
| 028 | slight wording change | concise | minor demonstrative addition |
| 029 | emphasis marker | unchanged | drops colloquial emphasis particle |
| 030 | unchanged | unchanged | unchanged |

Key examples: Luna 003 changes «هیچ قصدی ندارم از مجازاتت بگذرم» to «هیچ قصدی ندارم بذارم قسر در بری»; 022 becomes «دیگه نمی‌تونم اشتباهاتتو لاپوشونی کنم.» Sol 022 becomes «نمی‌تونم همین‌طور به ماست‌مالی کردن اشتباهاتت ادامه بدم.» Sol retains «حتی حالا هم دلم نمیاد ازش متنفر باشم» (025), Terra retains «جوجه رو آخر پاییز می‌شمرن» (021), Luna still literal on 021. Luna 008 «مطمئنی همه‌چی رو یادت مونده؟» is less natural than its earlier version; Terra 022 is awkward. No uniform improvement. The improved prompt is a useful candidate for Luna, particularly idiom 003/022 and colloquial 011, with small absolute additional cost; the original direct prompt remains a viable alternative. Sol remains the quality candidate, Terra an idiomatic middle option. No human score claimed. Do not require multi-model polishing. Raw `results.json` contains exact prompts, responses, costs and usage; prior paid pilot `reports/translation-benchmarks/paid-winkapi-20261223-105214/` remains unchanged.
