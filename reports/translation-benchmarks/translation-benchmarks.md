# Translation Benchmarks — 2026-12-23

Deployment scope: Hikawa Manga Admin runs locally on the user's PC. Online translation is an optional outbound API call from the local admin, not a hosted admin deployment. Benchmark reports and raw evidence are versioned in Git.

## تصمیم ثابت فعلی پروژه (تأیید کاربر)

| حالت | مدل انتخاب‌شده | روش |
|---|---|---|
| آفلاین | Qwen3.6-35B-A3B UD-Q2_K_XL | ترجمه مستقیم به‌تنهایی؛ PolyStrata P2، context 8192، tail-skip 0، MTP روشن، Thinking خاموش |
| آنلاین پیش‌فرض / اقتصادی | GPT-6 Luna (`gpt-6-luna`) | ترجمه مستقیم از انگلیسی و Context شخصیت، با دستور ترجمه و خودبازبینی در همان درخواست |
| آنلاین متعادل | GPT-6.1 Terra (`gpt-6.1-terra`) | ترجمه مستقیم اختیاری |
| آنلاین کیفیت | GPT-6.2 Sol (`gpt-6.2-sol`) | ترجمه مستقیم اختیاری؛ نامزد کیفیت بالا |

**Luna برنده‌ی فعلی آنلاین است.** ورودی آن متن اصلی انگلیسی و Context است؛ ترجمه Qwen به آن داده نمی‌شود. هیچ مرحله‌ی دوم اجباری اصلاح یا polish وجود ندارد. Qwen+Luna فقط گزینه‌ی اختیاری برای draft موجود است. بهبود بیشتر prompt و تنظیمات Luna فعلاً لازم نیست و به آینده موکول می‌شود. ادمین می‌تواند از مدل دیگری پیشنهاد مستقل بگیرد، نسخه‌ها را دستی ترکیب و تأیید کند.

Provider آنلاین: WinkAPI، `https://api.winkapi.net/v1`، endpoint `/chat/completions`، کلید محیطی. Prompt انتخاب‌شده: `DIRECT_POLISHED_PROMPT` در [اسکریپت benchmark](../../benchmarks/paid_translation_benchmark.py)، شامل `NATURAL_PERSIAN_PROMPT` از [Qwen benchmark](../../benchmarks/qwen_engine_benchmark.py). متن دقیق درخواست‌ها در [داده خام تست نهایی](paid-winkapi-20261223-110408/results.json) ثبت شده است. تنظیمات تست: `reasoning_effort=none`، `max_completion_tokens=256`، `response_format=json_object`، temperature پیش‌فرض provider. خودبازبینی به‌صورت دستور در یک درخواست است؛ اجرای مرحله‌ی داخلی جداگانه قابل مشاهده نیست.

## شواهد و هزینه

| روش آنلاین با prompt انتخاب‌شده | هزینه 200 دیالوگ کوتاه | میانه درخواست |
|---|---:|---:|
| Luna | $0.007496 | 1.766s |
| Terra | $0.075027 | 2.0625s |
| Sol | $0.150920 | 2.0395s |

مجموع هزینه محاسبه‌شده دو آزمایش پولی: $0.0609472 بر اساس usage و تعرفه WinkAPI؛ تطبیق مستقل با صورتحساب انجام نشده است. تصمیم کاربر برای پیش‌فرض فعلی قطعی است؛ داوری انسانی و Context واقعی چپتر برای اعتبارسنجی کیفیت عمومی باقی است.

## فهرست گزارش‌ها و داده‌های خام

- [انتخاب موتور Qwen](qwen-full-benchmark/SUMMARY.md)
- [پرامپت طبیعی و روان‌سازی Qwen](qwen-natural-benchmark/SUMMARY.md)
- [Gemma Persian pilot](persian-models/gemma-persian/pilot/SUMMARY.md)
- [TranslateGemma pilot](persian-models/translategemma/pilot/SUMMARY.md)
- [Dorna 2 pilot](persian-models/dorna2/pilot/SUMMARY.md)
- [زنجیره کامل Qwen + سه روان‌ساز محلی](persian-models/sequential-20261223-084808/SUMMARY.md)
- [مقایسه مستقیم GPT و Qwen+Luna](paid-winkapi-20261223-105214/SUMMARY.md)
- [داوری کور اولیه](paid-winkapi-20261223-105214/BLIND_REVIEW.md)
- [ترجمه مستقیم و خودبازبینی GPT](paid-winkapi-20261223-110408/SUMMARY.md)

هر پوشه گزارش دارای `results.json` با خروجی‌ها، تنظیمات، زمان‌ها و داده‌های اندازه‌گیری‌شده است. داده‌های قبلی برای مقایسه حفظ شده‌اند. هیچ کلید API در گزارش‌ها ثبت نشده است.

## Complete benchmark evidence (standalone AI handoff)

This document includes 552 archived dialogue output/attempt entries across 30 synthetic dialogue IDs, including early smoke tests, direct translation, self-review and separate polishing. The first Luna smoke's exact Persian response was not preserved in the archive; its prompt and usage are documented. Detailed non-dialogue performance probes and their raw outputs are in the corresponding JSON files.

The following sections reproduce the prompts, measured summaries and dialogue outputs from the archived runs. Synthetic references are illustrative, not human-validated gold answers. The current user-approved decision above takes precedence over earlier experimental recommendations. Raw JSON files contain full request metadata, timing, hardware measurements and usage. Historical absolute paths inside raw JSON describe the original run locations.

### Exact translation prompts and request formats

#### Qwen baseline

```text
Translate English manga dialogue into natural Persian. Preserve meaning, context and character voice. Return only a JSON object with one key persian.
```

#### Natural Persian (Qwen and first GPT direct)

```text
Translate English manga dialogue into natural, idiomatic Persian that sounds like actual spoken dialogue. Use colloquial Persian when appropriate for the speaker, and formal Persian only when the character or situation calls for it. Preserve the exact meaning, who does what to whom, negation, emotional tone, sarcasm and relationships. Translate idioms by their intended meaning rather than literally. Avoid stiff wording, unnatural English sentence structure, unnecessary English loanwords and invented details. Keep it concise for a speech bubble without omitting information. Return only a JSON object with one key persian.
```

#### Source-aware local polish

```text
Polish the supplied Persian manga dialogue into natural spoken Persian, appropriate to the character. Compare against the English source: preserve every meaning-bearing detail, negation, pronoun, relationship, emphasis and tone. Correct mistranslations in the draft; do not invent facts or replace ambiguous pronouns with specific names unless essential. Avoid literal idioms and unnatural phrases. If the draft is already natural and accurate, keep it. Return only a JSON object with one key persian.
```

#### Luna semantic check of Qwen draft

```text
Check the Persian manga translation against the English source and character context. Identify omissions, additions, semantic errors, register and tone problems. Correct only where needed; produce natural conversational Persian appropriate to the speaker, preserving all meaning. Return only a JSON object with keys persian (corrected dialogue) and issues (array of brief descriptions).
```

#### Winning online direct translation + self-review

```text
Translate English manga dialogue into natural, idiomatic Persian that sounds like actual spoken dialogue. Use colloquial Persian when appropriate for the speaker, and formal Persian only when the character or situation calls for it. Preserve the exact meaning, who does what to whom, negation, emotional tone, sarcasm and relationships. Translate idioms by their intended meaning rather than literally. Avoid stiff wording, unnatural English sentence structure, unnecessary English loanwords and invented details. Keep it concise for a speech bubble without omitting information. Return only a JSON object with one key persian. Before returning the final translation, internally revise your own wording as a native Iranian Persian manga editor. Make the dialogue sound spoken aloud, not translated. Preserve character-specific formality, emotional subtext, deliberate ambiguity and sarcasm. Use a natural Persian equivalent for idioms, or a concise meaning-based expression if no equivalent fits. Check the final sentence against the English for every meaning-bearing detail, especially negation, tense, emphasis, pronouns and who does what to whom. Do not add dialogue or explanations. Return only the final polished Persian in the requested JSON.
```

#### Direct user message template

```text
Character/context: {character}
English: {source_english}
```

#### Source-aware polish/check user message template

```text
Character/context: {character}
English: {source_english}
Persian draft: {draft}
```

#### TranslateGemma native English to Persian (actual rendered sample)

```text
<start_of_turn>user
You are a professional English (en) to Persian (fa-IR) translator. Your goal is to accurately convey the meaning and nuances of the original English text while adhering to Persian grammar, vocabulary, and cultural sensitivities.
Produce only the Persian translation, without any additional explanations or commentary. Please translate the following English text into Persian:


Perfect. Your plan worked exactly as badly as I expected.<end_of_turn>
<start_of_turn>model

```

#### TranslateGemma experimental Persian to Persian (actual rendered sample)

```text
<start_of_turn>user
You are a professional Persian (fa-IR) to Persian (fa-IR) translator. Your goal is to accurately convey the meaning and nuances of the original Persian text while adhering to Persian grammar, vocabulary, and cultural sensitivities.
Produce only the Persian translation, without any additional explanations or commentary. Please translate the following Persian text into Persian:


باید قبل از اینکه باران بیشتر بشه بریم.<end_of_turn>
<start_of_turn>model

```

#### Early Qwen smoke / three-call request (reconstructed from benchmark code)

```json
[
  {
    "role": "system",
    "content": "You translate manga dialogue from English to Persian. Return valid JSON only. Do not invent plot facts. Create each requested candidate directly from the English source, not by rewriting another candidate. Return exactly the requested JSON structure. semantic_notes, cultural_notes, character_voice_notes, and uncertainties must always be arrays of strings, including when there are no notes (use an empty array, never a string)."
  },
  {
    "role": "user",
    "content": "{\"task\": \"Create exactly one Persian translation candidate.\", \"candidate_type\": \"faithful\", \"source_english\": \"We should leave before the rain gets worse.\", \"character_context\": \"ordinary speaker\", \"required_json\": {\"candidate_type\": \"faithful|natural|localized\", \"source_english\": \"string\", \"persian\": \"string\", \"semantic_notes\": [\"string\"], \"cultural_notes\": [\"string\"], \"character_voice_notes\": [\"string\"], \"uncertainties\": [\"string\"]}}"
  }
]
```

#### Early Qwen one-call request (reconstructed from benchmark code)

```json
[
  {
    "role": "system",
    "content": "You translate manga dialogue from English to Persian. Return valid JSON only. Do not invent plot facts. Create each requested candidate directly from the English source, not by rewriting another candidate. Return exactly the requested JSON structure. semantic_notes, cultural_notes, character_voice_notes, and uncertainties must always be arrays of strings, including when there are no notes (use an empty array, never a string)."
  },
  {
    "role": "user",
    "content": "{\"task\": \"Create all three candidate translations independently from the English source and context.\", \"source_english\": \"We should leave before the rain gets worse.\", \"character_context\": \"ordinary speaker\", \"candidate_types\": [\"faithful\", \"natural\", \"localized\"], \"required_json\": {\"candidates\": [{\"candidate_type\": \"faithful|natural|localized\", \"source_english\": \"string\", \"persian\": \"string\", \"semantic_notes\": [\"string\"], \"cultural_notes\": [\"string\"], \"character_voice_notes\": [\"string\"], \"uncertainties\": [\"string\"]}]}}"
  }
]
```

#### First Luna smoke (original user message)

```text
Return only JSON with key persian: Translate "You promised her, not me." into colloquial Persian.
```

## Full measured summaries and qualitative assessments

Historical summaries reproduced below; their recommendations reflect the date of each experiment.

### . / QWEN_ENGINE_COMPARISON_2026-12-22.md

### Qwen3.6 local engine comparison — 2026-12-22

### Scope and setup

Initial feasibility test, not a final model-quality evaluation. Windows, Intel i5-10400F, 16 GB RAM, NVIDIA GTX 1650 4 GB. Both engines used the same `Qwen3.6-35B-A3B-UD-Q2_K_XL.gguf`, 8,192-token context and three synthetic dialogues (`syn-001`–`syn-003`) from `benchmarks/data/dialogues.jsonl`. Requests used temperature 0, `max_tokens=128`, JSON-object mode and thinking disabled. The same English system/user messages were sent to both OpenAI-compatible local endpoints; no network API was used.

- **PolyStrata:** installed server `C:\AI\PolyStrata\terminal\serve\server.py`, `strata-poly.exe`, model config under `C:\AI\PolyStrata\terminal\strata-qwen36-qwen3.6-35b-a3b-ud-q2_k_xl.json`, expert profile from `C:\AI\PolyStrata-data\packs\qwen36-qwen3.6-35b-a3b-ud-q2_k_xl\expert-profile.txt`, `--max-context 8192 --tail-skip 6`. Server log reports 898/10,496 routed experts on GPU, eight CPU threads and MTP drafts. A temporary copy of the config changed the port and log path only. Upstream documentation describes tail-skip as leaving out some lower-ranked experts outside VRAM, so it can change answers.
- **llama.cpp:** `llama-server` build 13059 (`dd3417bdc`), CPU `-ngl 0 -c 8192 -fa on -np 1 --spec-type draft-mtp --spec-draft-n-max 2 --reasoning off --no-reasoning-preserve -n 128`. An earlier project benchmark found five GPU layers much slower, but other offload configurations were not evaluated here.
- Engines ran sequentially, not concurrently. Ready times and memory are approximate: process-tree RSS and device-wide GPU usage sampled every second; WDDM GPU figure includes desktop processes, and RSS is not total RAM commitment. Outputs and per-request timing/usage are in `qwen-engine-comparison-2026-12-22.json`.

### Measured result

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

### Qualitative observations

All six outputs were valid JSON. The first translations were understandable; on the sarcastic second dialogue both used «پلنت», a word choice a Persian reviewer may prefer to replace with «نقشه‌ات». For the idiom in the third dialogue both returned variants of «قصد ندارم تو را راحت بگذارم», which could miss the intended sense of not letting someone escape responsibility. These are preliminary observations, not blind human scores or a quality ranking.

### Next steps

Run a repeatable comparison with equivalent templates/tokenization and cache policies, including PolyStrata with tail-skip 0 and 6, and relevant llama.cpp CPU/GPU configurations. Repeat at 4K/8K/16K/32K where memory permits, report failure/OOM, warmup and multiple repetitions, and score a larger fixed translation set blindly. Record runtime versions, sampling, prompts and reproducible commands. Do not select the production engine solely from this smoke test.

### paid-winkapi-20261223-105214 / SUMMARY.md

### WinkAPI paid Persian translation pilot — 2026-12-23

### Method and cost

User-approved $1 budget. Provider https://api.winkapi.net/v1; prices verified at https://winkapi.net/pricing on test day. All three model IDs confirmed by authenticated model listing. 30 frozen synthetic dialogues per model, same natural Persian prompt as the local revised direct run; source-aware Luna checking of the 30 fresh original-P2 drafts from `reports/translation-benchmarks/persian-models/sequential-20261223-084808/results.json`. JSON mode, reasoning effort none, 256 output token cap, no explicit temperature (provider default). Local comparison used temperature 0 and a 128 token cap. No tools or web search in paid requests.

123 successful requests including three smoke tests; 120/120 benchmark outputs valid JSON. One additional DNS failure before connection on Terra syn-002; resumed without repeating successful requests. Usage-based cost including smokes: **$0.025931** (not independently reconciled against the billing dashboard; standard uncached rates). The earlier Luna smoke was accounted for separately from the benchmark file. No secret stored. Costs are for short individual dialogue prompts, not whole-page or chapter context.

| Method | Input tokens | Output tokens | Cost for 30 | Median request | 200 dialogues | 10 chapters | 100 chapters |
|---|---:|---:|---:|---:|---:|---:|---:|
| Luna direct | 4374 | 697 | $0.0007859 | 1.781s | $0.005239 | $0.05239 | $0.52393 |
| Terra direct | 4374 | 695 | $0.007849 | 2.1015s | $0.052327 | $0.52327 | $5.23267 |
| Sol direct | 4374 | 695 | $0.015698 | 2.2025s | $0.104653 | $1.04653 | $10.46533 |
| Qwen + Luna check | 3498 | 982 | $0.0008408 | 2.032s check only | $0.005605 | $0.05605 | $0.56053 |

Qwen original direct median 3.578s (fresh sequential run); revised direct median 7.797s (earlier run). Qwen + Luna uses local resources and two stages; approximate sum of medians 5.61s, not measured end-to-end. One Terra request took 23.266s. No controlled repeated timing runs. Page estimate is chapter cost divided by page count, or per-dialogue cost times number of bubbles (e.g. 10 bubbles: Luna $0.000262, Terra $0.002616, Sol $0.005233, Qwen+Luna $0.000280).

### Qualitative review (nonblind assistant review)

All 30 outputs per method reviewed. Paid direct models generally avoid the serious meaning errors of Qwen and local polishers, especially 022/024/026/029. Differences among paid models are smaller and often concern register or idiomatic wording. No human quality scores claimed. Examples:

| Case | Luna | Terra | Sol | Qwen + Luna |
|---|---|---|---|---|
| 003 letting you off the hook | هیچ قصدی ندارم از مجازاتت بگذرم. | قصد ندارم بذارم قسر در بری. | اصلاً قصد ندارم ازت بگذرم. | قصد ندارم ازت بگذرم. |
| 011 already in deep trouble | همین الانش هم حسابی تو دردسر افتادیم. | ما همین الانشم حسابی به دردسر افتادیم. | همین حالاشم بدجوری تو دردسر افتادیم. | ما همین حالا هم حسابی تو دردسر افتادیم. |
| 021 count chickens | جوجه‌هاتو قبل از اینکه از تخم دربیان نشمر. | جوجه رو آخر پاییز می‌شمرن. | تا چیزی قطعی نشده، روش حساب نکن. | تا جوجه‌ها از تخم درنیومدن، روشون حساب نکن. |
| 022 covering for you | دیگه نمی‌تونم اشتباهاتت رو از بقیه پنهون کنم. | دیگه نمی‌تونم اشتباهاتتو بپوشونم. | دیگه نمی‌تونم هی روی اشتباهاتت سرپوش بذارم. | نمی‌تونم بیشتر از این هواتو داشته باشم. |
| 025 can't bring myself to hate her | حتی حالا هم نمی‌تونم ازش متنفر بشم. | حتی الانم نمی‌تونم ازش متنفر باشم. | حتی حالا هم دلم نمیاد ازش متنفر باشم. | حتی الان هم نمی‌تونم ازش متنفر باشم. |
| 027 promised her | تو به اون قول دادی، نه به من. | تو به اون قول دادی، نه به من. | به اون قول دادی، نه به من. | تو به اون قول دادی، نه به من. |

Luna direct: strong value, but 003 adds punishment, 021 literal, 020 less clearly sarcastic. Terra: good localized idiom in 021 and 003; mixed register in 005, 008 slightly shifts recall to remembering at the time. Sol: strongest qualitative rendering of several difficult idioms (020/021/022/025), occasionally formal (007), 020 explicitly states interruption from context. Qwen+Luna: fixes 024/026/029 and improves fluency in several cases, but 012 becomes more formal; 013 retains draft's statement instead of imperative; 021 remains literal; 022 identifies the error but correction is less precise than all direct paid models. Issue lists are not reliable exhaustive verification: some substantively rewritten answers report no issues. Luna direct often matches or exceeds the checker while costing slightly less and avoiding local inference.

### Decision

- Local/offline: Qwen P2 alone remains the chosen local default.
- Connected economy/default: GPT-6 Luna direct, with human editing and optional independent alternatives. At measured cost it is cheaper than Qwen+Luna check and generally more natural than the checked version.
- Best quality candidate: GPT-6.2 Sol direct; stronger idioms/voice in selected difficult cases, but not a proven overall human-scored winner. Use as an explicit quality mode/alternative. Terra is a viable middle-cost option, especially for idiomatic localization, but no compelling evidence that it should be a mandatory stage.
- Qwen+Luna remains useful for existing offline drafts and optional checking; not the default connected pipeline. Do not automatically stack paid models or require a second pass.

Human blind review remains open: `BLIND_REVIEW.md` contains six independently shuffled variants per case (including both Qwen direct runs); `blind_key.json` contains the mapping. Raw outputs, usage and prompts are in `results.json`. Reproduce with `benchmarks/paid_translation_benchmark.py` (budgeted; requires explicit spending authorization for a new run). The next validation should use real manga chapter context and larger diverse samples before declaring a final production quality winner.

### paid-winkapi-20261223-110408 / SUMMARY.md

### Direct translation with self-edit instruction — WinkAPI follow-up

Same frozen 30 dialogues and character contexts as the first paid pilot, three GPT models, source-only input, one request per dialogue. No Qwen draft is supplied. The previous natural-Persian prompt is extended with explicit native-editor revision, emotional subtext, ambiguity, idiomatic equivalence and final semantic checking instructions. Reasoning effort none, 256 output token cap, provider-default temperature, JSON object. The instruction requests internal self-editing; only final outputs are observable, so an actual separate internal editing pass cannot be verified.

| Model | Valid JSON | Input tokens | Output tokens | Cost for 30 | Median request | 200 dialogues | Exact unchanged vs old direct |
|---|---:|---:|---:|---:|---:|---:|---:|
| Luna | 30/30 | 7764 | 696 | $0.0011244 | 1.766s | $0.007496 | 13/30 |
| Terra | 30/30 | 7764 | 698 | $0.011254 | 2.0625s | $0.075027 | 11/30 |
| Sol | 30/30 | 7764 | 711 | $0.022638 | 2.0395s | $0.150920 | 13/30 |

90/90 successful; usage-priced cost $0.0350164, both paid pilots together $0.0609472 including first pilot smoke tests. Standard WinkAPI pricing, not independently reconciled against dashboard. Extra input increased cost per dialogue by approximately 43–44%; output token counts nearly unchanged. Separate runs at provider-default temperature; differences cannot be attributed exclusively to prompt changes without replicates.

### Qualitative comparison of all 30 cases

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

### persian-models/dorna2/pilot / SUMMARY.md

### Dorna 2 Llama 3.1 8B Q4_K_M imatrix pilot

Same ten difficult dialogues and frozen direct/polish prompts as Gemma Persian. Local llama.cpp, 18 GPU layers, context 2048, temperature 0. Both stages produced 10/10 valid JSON.

| Stage | Median request | Peak device GPU usage | Peak process RSS |
|---|---:|---:|---:|
| Direct | 6.55 s | 3479 MiB | 5.47 GiB |
| Polish | 6.88 s | 3503 MiB | 4.97 GiB |

First direct request took 35.06 s. Device-wide GPU memory includes desktop usage.

Nonblind review: direct syn-027 preserves the pronoun, and syn-025 preserves the main meaning (formal register). However, direct syn-011 mixes English words into Persian and invents an escape plan; syn-022 adds a lecture; syn-024 adds an unrelated clause; syn-021 remains literal and malformed. Polishing adds unsourced sentences to syn-002, syn-006 and syn-011, reverses who is lost in syn-024, leaves syn-022 and syn-026 awkward and replaces the pronoun with mother in syn-027. The model executes locally but does not qualify as a reliable direct translator or source-aware polisher on this pilot. Defer the full run. No human scores claimed.

Raw prompts, configuration, responses and timings: `results.json` in this directory.

### persian-models/gemma-persian/pilot / SUMMARY.md

### Gemma 3 Persian 4B Q4_K_M pilot

Ten selected difficult dialogues from the frozen 30-case benchmark, with the same direct and source-aware polishing prompts used for Qwen. Local llama.cpp, 2048 context, requested full GPU offload, temperature 0. Both stages produced 10/10 valid JSON.

| Stage | Median request | Peak device GPU usage | Peak process RSS |
|---|---:|---:|---:|
| Direct | 1.52 s | 3107 MiB | 3.26 GiB |
| Polish | 1.53 s | 3105 MiB | 2.82 GiB |

First direct request took 42.03 s; subsequent requests were approximately 1.3–1.6 s. GPU usage is device-wide.

Qualitative nonblind review: direct syn-002 is conversational and accurate, but syn-006 invents an unrelated action, syn-011 loses the meaning of being in trouble, syn-022 reverses the covering-for-you idiom, and syn-026 invents taking the letter and disliking it. Polishing also introduces meaning errors in syn-006 and syn-022, preserves the literal chickens idiom in syn-021, and changes the interlocutor's register in syn-026. It preserves syn-024 and syn-025 adequately but does not markedly improve fluency. The model is fast but does not qualify as a reliable polishing or direct translation candidate on this selected pilot; defer the full 30-case run. No human score claimed.

Raw outputs and configuration: `results.json` in this directory.

### persian-models/sequential-20261223-084808 / SUMMARY.md

### Sequential local Qwen → Persian polishing benchmark

Fresh P2 translation of the same frozen 30 dialogues, then three independent polishing passes over the identical saved drafts. Each server was terminated before the next started. Qwen: PolyStrata, tail-skip 0, MTP on, thinking off, context 8192, original direct prompt. Gemma Persian and Dorna 2: llama.cpp, context 2048, source-aware polishing prompt, respectively 99 requested GPU layers and 18 GPU layers. TranslateGemma: native fa-IR → fa-IR template, draft only, plain text; experimental identity-language translation, not instruction-following polishing. All at temperature 0, local loopback only, no paid API or new model downloads.

### Measured results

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

### Nonblind qualitative review of all 30 cases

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

### persian-models/translategemma/pilot / SUMMARY.md

### TranslateGemma 4B Q4_K_M pilot

Same ten difficult dialogues as the Gemma Persian pilot. Local llama.cpp, context 2048, requested full GPU offload, temperature 0. Rendered the embedded native English (en) to Persian (fa-IR) translation template; no character context or JSON constraint, so this is a native-task comparison rather than an identical-prompt comparison.

- 10/10 completed, nonempty translations; no output-limit truncation.
- Median request: 0.922 s; peak device GPU usage: 3113 MiB; peak process RSS: 2.82 GiB.
- Nonblind review: generally formal register. syn-002 reverses the sarcasm and negative meaning (badly → well); syn-022 mistranslates covering for someone as replacing them; syn-025 weakens hate to not liking; syn-026 has malformed Persian imperative. syn-027 retains the pronoun and relationship, but is formal. syn-021 avoids a literal chicken idiom but produces awkward grammar. The model is fast but does not qualify as a reliable direct manga translation candidate on this pilot. Defer the full run. No human scores claimed.

Raw prompts, responses and timings: `results.json` in this directory.

### qwen-full-benchmark / SUMMARY.md

### Qwen engine benchmark — 2026-12-22/23

### Scope

Same Qwen3.6-35B-A3B UD-Q2_K_XL GGUF, Windows, i5-10400F, GTX 1650 4 GB, 16 GB RAM. Six configurations screened at 8192 context, one warmup and three measured requests (199 input tokens and 128 generated tokens each). P1/P2/L3 then each translated 30 synthetic dialogues. Total main run 54 min 28 s; no paid API. The raw report is `results.json`; `memory-recheck/results.json` is a separate short repeat. Reproduce with `benchmarks/qwen_engine_benchmark.py` in the PolyStrata Python environment. Input templates differ on the translation calls (128 vs 61 tokens on the first case); the performance cases report equal token counts. Cache is reported rather than assumed disabled on both servers.

### Speed screening

| Config | Settings | Median total seconds | Median decode tok/s | Median end-to-end tok/s |
|---|---|---:|---:|---:|
| P1 | PolyStrata tail-skip 6 + MTP | 11.08 | 30.1 | 11.55 |
| P2 | PolyStrata tail-skip 0 + MTP | 12.19 | 25.8 | 10.50 |
| P3 | PolyStrata tail-skip 0, no MTP block (lookup still enabled) | 12.00 | 25.5 | 10.67 |
| L1 | llama.cpp CPU + MTP | 20.55 | 7.92 | 6.23 |
| L2 | llama.cpp CPU, no MTP | 24.62 | 6.25 | 5.20 |
| L3 | llama.cpp 5 GPU layers + MTP | 16.92 | 9.89 | 7.56 |

### Context and translation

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

### Memory recheck

The original monitor recorded zeros because `nvidia-smi` returned decimal temperature strings, which the integer parser rejected. Fixed parser and repeated one short 8K-context request for each finalist. Values below are measured separately, not original run peaks. Device-wide GPU use includes desktop; process-tree RSS can count shared pages more than once.

| Config | Process RSS GiB | Used system RAM GiB | GPU MiB | Peak GPU temp C |
|---|---:|---:|---:|---:|
| P1 | 10.15 | 13.59 | 3463 | 41.7 |
| P2 | 10.18 | 13.64 | 3451 | 42.1 |
| L3 | 10.44 | 13.78 | 2379 | 40.8 |

### Recommendation

Use PolyStrata at 8K, tail-skip 0 + MTP (P2) as provisional translation default: avoids approximate expert omission, costs only about 2% median time versus P1 on the 30 translations, and still beats L3 on short workloads. P1 remains an optional speed preset. Use llama.cpp five GPU layers + MTP (L3) for long input/prefill-heavy work when the measured data supports it. Avoid treating the engine-only benchmark as a Persian model selection; both engines need downstream polishing/semantic verification. No weighted final score is claimed without blinded human quality ratings, comparative long-context memory and complete context runs. P0.1 has a practical provisional decision, with long-context and quality limitations retained for later work.

### qwen-natural-benchmark / SUMMARY.md

### Qwen Persian fluency follow-up

Same 30 synthetic dialogues from `benchmarks/qwen_engine_benchmark.py`, same PolyStrata P2 configuration (Qwen3.6 UD-Q2_K_XL, 8192 context, tail-skip 0, MTP on, thinking off, temperature 0, max 128 output tokens). Compared the previous P2 baseline with a revised direct translation prompt and a separate polishing prompt supplied with the English, character context and original P2 draft. Both new runs used loopback only. No paid API.

| Method | Valid JSON | Median request time | Median prompt tokens |
|---|---:|---:|---:|
| Original direct | 30/30 | 4.98 s | 129.5 |
| Revised direct | 30/30 | 7.80 s | 216.5 |
| Polish stage only | 30/30 | 7.54 s | 216 |
| Original + polish | 30/30 final | 12.65 s (median of paired sums) | — |

Revised direct changed 27/30 Persian strings; polishing changed 10/30. JSON validity does not measure linguistic quality. Times are from separate runs, not controlled repeat timings.

### Qualitative review (nonblind assistant review)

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

### Early Qwen smoke and one-call versus three-call benchmark

- Smoke: 46.339 s; 159 input and 316 output tokens; schema valid.
- One-call: 111.414 s, 216 input / 742 output tokens, 1/1 valid request.
- Three-call: 78.189 s total, 598 input / 576 output tokens, 3/3 valid requests.
- Only one synthetic dialogue; not sufficient to generalize.

## All dialogue translations, grouped by source

Every recorded dialogue translation in the archived local and paid runs appears below, including failed/truncated translation attempts where recorded. Labels specify the exact run and stage. Performance-only synthetic token generation is retained in raw JSON, not reproduced as dialogue.

### syn-001 ? ordinary

- English: We should leave before the rain gets worse.
- Character/context: ordinary speaker
- Synthetic reference: باید قبل از شدیدتر شدن باران برویم.

- **paid-winkapi-20261223-105214 / gpt-6-luna / direct** (2.203 s): بهتره قبل از اینکه بارون شدیدتر بشه، بریم.
- **paid-winkapi-20261223-105214 / gpt-6.1-terra / direct** (2.109 s): بهتره قبل از اینکه بارون شدیدتر بشه، بریم.
- **paid-winkapi-20261223-105214 / gpt-6.2-sol / direct** (2.031 s): باید قبل از اینکه بارون شدیدتر بشه، بریم.
- **paid-winkapi-20261223-105214 / gpt-6-luna / check** (1.75 s): باید قبل از اینکه بارون شدیدتر بشه، بریم. ? issues: []
- **paid-winkapi-20261223-110408 / gpt-6-luna / direct-polished** (2.281 s): بهتره قبل از اینکه بارون شدیدتر بشه، راه بیفتیم.
- **paid-winkapi-20261223-110408 / gpt-6.1-terra / direct-polished** (2.047 s): باید قبل از اینکه بارون شدیدتر بشه، بریم.
- **paid-winkapi-20261223-110408 / gpt-6.2-sol / direct-polished** (2.047 s): بهتره قبل از اینکه بارون شدیدتر بشه، راه بیفتیم.
- **persian-models/sequential-20261223-084808 / P2 / draft** (5.672 s): باید قبل از اینکه باران بیشتر بشه بریم.
- **persian-models/sequential-20261223-084808 / gemma-persian / polish** (2.094 s): باید قبل از اینکه باران شدیدتر بشه بریم.
- **persian-models/sequential-20261223-084808 / translategemma / polish** (1.094 s): باید قبل از اینکه باران بیشتر شود، برویم.
- **persian-models/sequential-20261223-084808 / dorna2 / polish** (5.578 s): باید قبل از اینکه باران بیشتر بشه، بریم.
- **qwen-full-benchmark / P1 / quality** (6.719 s): باید قبل از اینکه باران بدتر بشه بریم.
- **qwen-full-benchmark / L3 / quality** (7.984 s): باید بریم قبل از اینکه باران بیشتر بشه.
- **qwen-full-benchmark / P2 / quality** (7.015 s): باید قبل از اینکه بارش شدیدتر بشه بریم.
- **qwen-natural-benchmark / P2 / natural-quality** (9.703 s): باید بریم قبل اینکه باران بیشتر بشه.
- **qwen-polish-benchmark / P2 / polish-quality** (9.016 s): باید بریم قبل از اینکه بارش بدتر بشه.
- **Initial engine comparison / polystrata** (5.87 s): باید قبل از اینکه باران بدتر بشه بریم.
- **Initial engine comparison / llama-cpu-mtp** (6.34 s): باید قبل از اینکه بارش شدیدتر بشه بریم.
- **Early Qwen smoke / faithful** (46.339 s): باید قبل از اینکه باران بدتر بشه بریم.
- **Early Qwen / one_call / faithful** (111.41380459999982 s): باید قبل از اینکه باران بدتر شود، برویم.
- **Early Qwen / one_call / natural** (111.41380459999982 s): باید بریم قبل از اینکه بارون بیشتر بشه.
- **Early Qwen / one_call / localized** (111.41380459999982 s): باید بریم قبل از اینکه بارون بند نیاد.
- **Early Qwen / three_calls / faithful** (25.902209500000026 s): باید قبل از اینکه باران بدتر بشه بریم.
- **Early Qwen / three_calls / natural** (23.398540299999695 s): باید بریم قبل اینکه باران بدتر بشه.
- **Early Qwen / three_calls / localized** (28.888048200000412 s): باید بریم قبل از اینکه باران بدتر بشه.

### syn-002 ? sarcasm

- English: Perfect. Your plan worked exactly as badly as I expected.
- Character/context: sarcastic friend
- Synthetic reference: عالی. نقشه‌ات دقیقاً به بدی‌ای که انتظار داشتم عمل کرد.

- **paid-winkapi-20261223-105214 / gpt-6-luna / direct** (2.031 s): عالیه. نقشه‌ت دقیقاً همون‌قدر بد پیش رفت که انتظار داشتم.
- **paid-winkapi-20261223-105214 / gpt-6.1-terra / direct** (0.344 s): [no output] ? error: URLError: <urlopen error [Errno 11001] getaddrinfo failed>
- **paid-winkapi-20261223-105214 / gpt-6.1-terra / direct** (2.218 s): عالی شد. نقشه‌ات دقیقاً همون‌قدر افتضاح از آب دراومد که انتظار داشتم.
- **paid-winkapi-20261223-105214 / gpt-6.2-sol / direct** (1.734 s): عالی شد! نقشه‌ات دقیقاً همون‌قدر بد پیش رفت که انتظار داشتم.
- **paid-winkapi-20261223-105214 / gpt-6-luna / check** (1.922 s): عالیه. نقشه‌ات دقیقاً همون‌قدر بد پیش رفت که انتظار داشتم. ? issues: []
- **paid-winkapi-20261223-110408 / gpt-6-luna / direct-polished** (1.782 s): عالیه. نقشه‌ت دقیقاً همون‌قدر بد پیش رفت که انتظار داشتم.
- **paid-winkapi-20261223-110408 / gpt-6.1-terra / direct-polished** (1.844 s): عالیه. نقشه‌ات دقیقاً همون‌قدر بد پیش رفت که انتظار داشتم.
- **paid-winkapi-20261223-110408 / gpt-6.2-sol / direct-polished** (2.266 s): عالی شد! نقشه‌ت دقیقاً همون‌قدر افتضاح از آب دراومد که انتظار داشتم.
- **persian-models/dorna2/pilot / dorna2 / direct** (35.063 s): خوب شد. برنامه‌ت به‌درستی مثل اینکه انتظارش رو داشتم، خراب شد.
- **persian-models/dorna2/pilot / dorna2 / polish** (9.391 s): عالیه! این برنامه دقیقاً به اون بدی که فکر می‌کردم پیش رفت. فکر کنم باید بگم که تو واقعاً در این زمینه مهارت داری!
- **persian-models/gemma-persian/pilot / gemma-persian / direct** (42.031 s): عالیه. برنامه‌ت دقیقاً همون‌قدر که انتظار داشتم بد شد.
- **persian-models/gemma-persian/pilot / gemma-persian / polish** (1.828 s): عالیه. برنامه دقیقا به اون بدی که فکر می‌کردم پیش رفت.
- **persian-models/sequential-20261223-084808 / P2 / draft** (4.062 s): عالیه. پلنت دقیقاً به اون بدی که فکر می‌کردم پیش رفت.
- **persian-models/sequential-20261223-084808 / gemma-persian / polish** (1.625 s): عالیه. برنامه دقیقا به اون بدی که فکر می‌کردم پیش رفت.
- **persian-models/sequential-20261223-084808 / translategemma / polish** (0.906 s): عالیه. پروژه دقیقاً همانطور پیش رفت که انتظار داشتم.
- **persian-models/sequential-20261223-084808 / dorna2 / polish** (9.218 s): عالیه! این برنامه دقیقاً به اون بدی که فکر می‌کردم پیش رفت. فکر کنم باید بگم که تو واقعاً در این زمینه مهارت داری!
- **persian-models/translategemma/pilot / translategemma / direct** (1.313 s): بسیار عالی. برنامه شما دقیقا همانطور که انتظار داشتم، به خوبی پیش رفت.
- **qwen-full-benchmark / P1 / quality** (5.312 s): عالیه. پلنت دقیقاً به همون بدی که فکر می‌کردم خراب شد.
- **qwen-full-benchmark / L3 / quality** (6.125 s): عالیه. پلنت دقیقاً به اون بدی که فکر می‌کردم پیش رفت.
- **qwen-full-benchmark / P2 / quality** (5.219 s): عالیه. پلنت دقیقاً به اون بدی که فکر می‌کردم پیش رفت.
- **qwen-full-benchmark / P1 / thinking** (18.047 s): [no output]
- **qwen-full-benchmark / L3 / thinking** (40.109 s): [no output]
- **qwen-natural-benchmark / P2 / natural-quality** (8.344 s): عالیه. طرحِت دقیقاً همون‌جوری که فکر می‌کردم خراب شد.
- **qwen-polish-benchmark / P2 / polish-quality** (7.875 s): عالیه. پلنت دقیقاً به اون بدی که فکر می‌کردم پیش رفت.
- **Initial engine comparison / polystrata** (5.6 s): عالیه. پلنت دقیقاً به اون شکلی که من حدس می‌زدم خراب شد.
- **Initial engine comparison / llama-cpu-mtp** (6.59 s): عالیه. پلنت دقیقاً به اون بدی که من حدس می‌زدم پیش رفت.

### syn-003 ? idiom

- English: I have no intention of letting you off the hook.
- Character/context: stern protagonist
- Synthetic reference: هیچ قصدی ندارم بی‌خیالت بشوم.

- **paid-winkapi-20261223-105214 / gpt-6-luna / direct** (2.204 s): هیچ قصدی ندارم از مجازاتت بگذرم.
- **paid-winkapi-20261223-105214 / gpt-6.1-terra / direct** (1.985 s): قصد ندارم بذارم قسر در بری.
- **paid-winkapi-20261223-105214 / gpt-6.2-sol / direct** (2.265 s): اصلاً قصد ندارم ازت بگذرم.
- **paid-winkapi-20261223-105214 / gpt-6-luna / check** (1.265 s): قصد ندارم ازت بگذرم. ? issues: []
- **paid-winkapi-20261223-110408 / gpt-6-luna / direct-polished** (2.141 s): هیچ قصدی ندارم بذارم قسر در بری.
- **paid-winkapi-20261223-110408 / gpt-6.1-terra / direct-polished** (2.109 s): هیچ قصدی ندارم بذارم قسر در بری.
- **paid-winkapi-20261223-110408 / gpt-6.2-sol / direct-polished** (1.797 s): هیچ قصدی ندارم ازت بگذرم.
- **persian-models/sequential-20261223-084808 / P2 / draft** (3.438 s): قصد ندارم تو رو راحت بذارم.
- **persian-models/sequential-20261223-084808 / gemma-persian / polish** (1.469 s): من قصد ندارم که تو رو آزاد بذارم.
- **persian-models/sequential-20261223-084808 / translategemma / polish** (0.844 s): من نمی‌خواهم شما را به راحتی رها کنم.
- **persian-models/sequential-20261223-084808 / dorna2 / polish** (5.688 s): من قصد ندارم تو راحت بروم.
- **qwen-full-benchmark / P1 / quality** (4.797 s): قصد ندارم تو را راحت بگذارم.
- **qwen-full-benchmark / L3 / quality** (4.734 s): قصد ندارم تو را راحت بگذارم.
- **qwen-full-benchmark / P2 / quality** (4.875 s): قصد ندارم تو رو راحت بذارم.
- **qwen-full-benchmark / P1 / thinking** (16.187 s): [no output]
- **qwen-full-benchmark / L3 / thinking** (39.906 s): [no output]
- **qwen-natural-benchmark / P2 / natural-quality** (7.656 s): قصد ندارم راحتت بذارم.
- **qwen-polish-benchmark / P2 / polish-quality** (7.39 s): قصد ندارم تو رو راحت بذارم.
- **Initial engine comparison / polystrata** (5.14 s): قصد ندارم تو رو راحت بذارم.
- **Initial engine comparison / llama-cpu-mtp** (4.06 s): قصد ندارم تو را راحت بگذارم.

### syn-004 ? emotion

- English: I was afraid you would never come back.
- Character/context: worried friend
- Synthetic reference: ترسیده بودم که دیگر هیچ‌وقت برنگردی.

- **paid-winkapi-20261223-105214 / gpt-6-luna / direct** (1.75 s): می‌ترسیدم دیگه هیچ‌وقت برنگردی.
- **paid-winkapi-20261223-105214 / gpt-6.1-terra / direct** (2.156 s): می‌ترسیدم دیگه هیچ‌وقت برنگردی.
- **paid-winkapi-20261223-105214 / gpt-6.2-sol / direct** (2.516 s): می‌ترسیدم دیگه هیچ‌وقت برنگردی.
- **paid-winkapi-20261223-105214 / gpt-6-luna / check** (1.438 s): می‌ترسیدم دیگه برنگردی. ? issues: []
- **paid-winkapi-20261223-110408 / gpt-6-luna / direct-polished** (2.906 s): ترسیده بودم که دیگه هیچ‌وقت برنگردی.
- **paid-winkapi-20261223-110408 / gpt-6.1-terra / direct-polished** (2.625 s): می‌ترسیدم دیگه هیچ‌وقت برنگردی.
- **paid-winkapi-20261223-110408 / gpt-6.2-sol / direct-polished** (2.297 s): می‌ترسیدم دیگه هیچ‌وقت برنگردی.
- **persian-models/sequential-20261223-084808 / P2 / draft** (3.453 s): می‌ترسیدم که دیگه برنگردی.
- **persian-models/sequential-20261223-084808 / gemma-persian / polish** (1.469 s): می‌ترسیدم که دیگه برنگردی.
- **persian-models/sequential-20261223-084808 / translategemma / polish** (0.781 s): نگران بودم که دیگر برنگردی.
- **persian-models/sequential-20261223-084808 / dorna2 / polish** (5.156 s): می‌ترسیدم که دیگه برنگردی.
- **qwen-full-benchmark / P1 / quality** (4.953 s): می‌ترسیدم که دیگه برنگردی.
- **qwen-full-benchmark / L3 / quality** (5.234 s): می‌ترسیدم نکنه دیگه برنگردی.
- **qwen-full-benchmark / P2 / quality** (4.984 s): می‌ترسیدم که دیگه برنگردی.
- **qwen-full-benchmark / P1 / thinking** (15.188 s): [no output]
- **qwen-full-benchmark / L3 / thinking** (40.094 s): [no output]
- **qwen-natural-benchmark / P2 / natural-quality** (7.828 s): می‌ترسیدم نکنه دیگه برنگردی.
- **qwen-polish-benchmark / P2 / polish-quality** (7.719 s): می‌ترسیدم دیگه برنگردی.

### syn-005 ? character_voice

- English: Listen carefully. I will say this only once.
- Character/context: formal commander
- Synthetic reference: با دقت گوش کن. فقط یک‌بار این را می‌گویم.

- **paid-winkapi-20261223-105214 / gpt-6-luna / direct** (1.781 s): خوب گوش کن. این را فقط یک بار می‌گویم.
- **paid-winkapi-20261223-105214 / gpt-6.1-terra / direct** (1.984 s): با دقت گوش کنید. این را فقط یک بار می‌گویم.
- **paid-winkapi-20261223-105214 / gpt-6.2-sol / direct** (2.765 s): با دقت گوش کنید. این حرف را فقط یک بار می‌زنم.
- **paid-winkapi-20261223-105214 / gpt-6-luna / check** (1.922 s): با دقت گوش کن. این را فقط یک بار می‌گویم. ? issues: []
- **paid-winkapi-20261223-110408 / gpt-6-luna / direct-polished** (1.672 s): خوب گوش کن. این را فقط یک بار می‌گویم.
- **paid-winkapi-20261223-110408 / gpt-6.1-terra / direct-polished** (2.172 s): با دقت گوش کنید. این را فقط یک بار می‌گویم.
- **paid-winkapi-20261223-110408 / gpt-6.2-sol / direct-polished** (2.0 s): با دقت گوش کنید. این را فقط یک بار می‌گویم.
- **persian-models/dorna2/pilot / dorna2 / direct** (6.64 s): به دقت گوش فراده. این را فقط یک بار می‌گویم.
- **persian-models/dorna2/pilot / dorna2 / polish** (6.593 s): به دقت گوش فراده. این را فقط یک بار می‌گویم.
- **persian-models/gemma-persian/pilot / gemma-persian / direct** (1.485 s): تو گوش کن. اینو فقط یه بار میگم.
- **persian-models/gemma-persian/pilot / gemma-persian / polish** (1.515 s): به دقت گوش کن. این را فقط یک بار می‌گویم.
- **persian-models/sequential-20261223-084808 / P2 / draft** (3.891 s): خوب گوش کن. من این را فقط یک بار می‌گویم.
- **persian-models/sequential-20261223-084808 / gemma-persian / polish** (1.562 s): به دقت گوش کن. این را فقط یک بار می‌گویم.
- **persian-models/sequential-20261223-084808 / translategemma / polish** (0.922 s): خب، خوب گوش کنید. من فقط یک بار این را می‌گویم.
- **persian-models/sequential-20261223-084808 / dorna2 / polish** (6.594 s): به دقت گوش فراده. این را فقط یک بار می‌گویم.
- **persian-models/translategemma/pilot / translategemma / direct** (0.922 s): به دقت گوش دهید. من این را فقط یک بار می‌گویم.
- **qwen-full-benchmark / P1 / quality** (5.015 s): خوب گوش کن. من این را فقط یک بار می‌گویم.
- **qwen-full-benchmark / L3 / quality** (5.282 s): خوب گوش کن. من این را فقط یک بار می‌گویم.
- **qwen-full-benchmark / P2 / quality** (5.187 s): خوب گوش کن. من این را فقط یک بار می‌گویم.
- **qwen-natural-benchmark / P2 / natural-quality** (7.922 s): خوب گوش کن. این حرف رو فقط یک بار می‌زنم.
- **qwen-polish-benchmark / P2 / polish-quality** (7.844 s): خوب گوش کن. من این حرف را فقط یک بار می‌زنم.

### syn-006 ? cultural_reference

- English: It is not enough to bow and apologize.
- Character/context: strict elder
- Synthetic reference: کم نیست که فقط کمرخم کنی و عذرخواهی کنی.

- **paid-winkapi-20261223-105214 / gpt-6-luna / direct** (1.766 s): فقط تعظیم کردن و عذر خواستن کافی نیست.
- **paid-winkapi-20261223-105214 / gpt-6.1-terra / direct** (23.266 s): فقط تعظیم کردن و عذرخواهی کردن کافی نیست.
- **paid-winkapi-20261223-105214 / gpt-6.2-sol / direct** (2.515 s): تعظیم کردن و عذر خواستن کافی نیست.
- **paid-winkapi-20261223-105214 / gpt-6-luna / check** (1.907 s): تعظیم کردن و عذرخواهی کردن کافی نیست. ? issues: []
- **paid-winkapi-20261223-110408 / gpt-6-luna / direct-polished** (1.688 s): فقط تعظیم کردن و عذر خواستن کافی نیست.
- **paid-winkapi-20261223-110408 / gpt-6.1-terra / direct-polished** (1.953 s): سرت را پایین انداختن و عذرخواهی کردن کافی نیست.
- **paid-winkapi-20261223-110408 / gpt-6.2-sol / direct-polished** (1.703 s): صرفاً سر خم کردن و عذرخواهی کردن کافی نیست.
- **persian-models/dorna2/pilot / dorna2 / direct** (7.516 s): این فقط کافی نیست که سرت را پایین بیاورده و عذرخواهی کنی.
- **persian-models/dorna2/pilot / dorna2 / polish** (8.188 s): توسل به تعظیم و عذرخواهی کافی نیست. باید مسئولیت کار خود را بپذیرید و جبران کنید.
- **persian-models/gemma-persian/pilot / gemma-persian / direct** (1.516 s): این کار کافی نیست، باید از سر سنگش بزنی.
- **persian-models/gemma-persian/pilot / gemma-persian / polish** (1.547 s): این کار کافی نیست، باید با احترام و فروتنی پیش رفت.
- **persian-models/sequential-20261223-084808 / P2 / draft** (3.515 s): تعظیم کردن و عذرخواهی کردن کافی نیست.
- **persian-models/sequential-20261223-084808 / gemma-persian / polish** (1.485 s): این کار کافی نیست. باید احترام بیشتری نشان دهید.
- **persian-models/sequential-20261223-084808 / translategemma / polish** (1.016 s): فقط گفتن "متاسفم" و "ببخشید" کافی نیست.
- **persian-models/sequential-20261223-084808 / dorna2 / polish** (8.75 s): تعظیم کردن و عذرخواهی کردن کافی نیست. باید مسئولیت کار خود را بپذیرید و جبران کنید.
- **persian-models/translategemma/pilot / translategemma / direct** (0.859 s): فقط خم شدن و عذرخواهی کافی نیست.
- **qwen-full-benchmark / P1 / quality** (4.844 s): تعظیم کردن و عذرخواهی کردن کافی نیست.
- **qwen-full-benchmark / L3 / quality** (5.187 s): توسل به تعظیم و عذرخواهی کافی نیست.
- **qwen-full-benchmark / P2 / quality** (4.953 s): توسل به تعظیم و عذرخواهی کافی نیست.
- **qwen-natural-benchmark / P2 / natural-quality** (7.719 s): فقط تعظیم کردن و عذرخواهی کردن کافی نیست.
- **qwen-polish-benchmark / P2 / polish-quality** (7.781 s): فقط تعظیم کردن و عذرخواهی کافی نیست.

### syn-007 ? ambiguity

- English: That is the kind of promise that can hurt both of us.
- Character/context: reserved mentor
- Synthetic reference: این نوع قولی است که می‌تواند به هر دوی ما آسیب بزند.

- **paid-winkapi-20261223-105214 / gpt-6-luna / direct** (2.75 s): این جور قولیه که می‌تونه به هر دومون آسیب بزنه.
- **paid-winkapi-20261223-105214 / gpt-6.1-terra / direct** (2.719 s): این‌جور قولی ممکنه به هردومون آسیب بزنه.
- **paid-winkapi-20261223-105214 / gpt-6.2-sol / direct** (2.5 s): این از آن قول‌هایی‌ست که ممکن است به هر دومان آسیب بزند.
- **paid-winkapi-20261223-105214 / gpt-6-luna / check** (2.156 s): این جور قول می‌تونه به هر دومون آسیب بزنه. ? issues: []
- **paid-winkapi-20261223-110408 / gpt-6-luna / direct-polished** (1.813 s): این از اون قول‌هاست که می‌تونه به هر دومون آسیب بزنه.
- **paid-winkapi-20261223-110408 / gpt-6.1-terra / direct-polished** (1.812 s): این جور قول‌ها ممکنه به هر دومون آسیب بزنه.
- **paid-winkapi-20261223-110408 / gpt-6.2-sol / direct-polished** (2.031 s): این‌جور قول‌ها ممکنه به هر دومون آسیب بزنه.
- **persian-models/sequential-20261223-084808 / P2 / draft** (3.578 s): این نوع قول می‌تونه به هر دو ما آسیب بزنه.
- **persian-models/sequential-20261223-084808 / gemma-persian / polish** (1.562 s): این نوع قول می‌تونه به هر دو ما آسیب بزنه.
- **persian-models/sequential-20261223-084808 / translategemma / polish** (0.859 s): این نوع وعده می‌تواند به هر دو ما آسیب برساند.
- **persian-models/sequential-20261223-084808 / dorna2 / polish** (6.36 s): این نوع قول می‌تواند به هر دو ما آسیب برساند.
- **qwen-full-benchmark / P1 / quality** (5.031 s): این نوع قولی است که می‌تواند به هر دو ما آسیب بزند.
- **qwen-full-benchmark / L3 / quality** (4.984 s): این نوع قول، می‌تونه به هر دو ما آسیب بزنه.
- **qwen-full-benchmark / P2 / quality** (5.032 s): این نوع قول می‌تونه به هر دو ما آسیب بزنه.
- **qwen-natural-benchmark / P2 / natural-quality** (8.062 s): اینجور قولی می‌تونه به هر دو مون آسیب بزنه.
- **qwen-polish-benchmark / P2 / polish-quality** (7.953 s): این نوع قول می‌تونه به هر دو ما آسیب بزنه.

### syn-008 ? ordinary

- English: Are you sure you remembered everything?
- Character/context: curious student
- Synthetic reference: مطمئنی همه چیز را به خاطر سپردی؟

- **paid-winkapi-20261223-105214 / gpt-6-luna / direct** (1.75 s): مطمئنی همه‌چی یادت مونده؟
- **paid-winkapi-20261223-105214 / gpt-6.1-terra / direct** (2.188 s): مطمئنی همه‌چیز یادت بود؟
- **paid-winkapi-20261223-105214 / gpt-6.2-sol / direct** (5.141 s): مطمئنی همه‌چی یادت بود؟
- **paid-winkapi-20261223-105214 / gpt-6-luna / check** (1.781 s): مطمئنی همه‌چیز رو یادت مونده؟ ? issues: []
- **paid-winkapi-20261223-110408 / gpt-6-luna / direct-polished** (1.703 s): مطمئنی همه‌چی رو یادت مونده؟
- **paid-winkapi-20261223-110408 / gpt-6.1-terra / direct-polished** (1.906 s): مطمئنی همه‌چیز یادت بود؟
- **paid-winkapi-20261223-110408 / gpt-6.2-sol / direct-polished** (2.859 s): مطمئنی چیزی یادت نرفته؟
- **persian-models/sequential-20261223-084808 / P2 / draft** (3.5 s): مطمئنی همه‌چیز رو به یاد آوردی؟
- **persian-models/sequential-20261223-084808 / gemma-persian / polish** (1.516 s): مطمئنی که همه چیز رو یاد آوردی؟
- **persian-models/sequential-20261223-084808 / translategemma / polish** (0.859 s): آیا مطمئنی همه چیز را به خاطر آوردی؟
- **persian-models/sequential-20261223-084808 / dorna2 / polish** (6.328 s): آیا مطمئنی همه چیز رو به یاد آوردی؟
- **qwen-full-benchmark / P1 / quality** (4.688 s): مطمئنی همه رو به یاد آوردی؟
- **qwen-full-benchmark / L3 / quality** (5.0 s): مطمئنی که همه‌چیز رو به یاد آوردی؟
- **qwen-full-benchmark / P2 / quality** (4.969 s): مطمئنی همه‌چیز رو به یاد آوردی؟
- **qwen-natural-benchmark / P2 / natural-quality** (7.672 s): مطمئنی همه‌چی رو یادت مونده؟
- **qwen-polish-benchmark / P2 / polish-quality** (7.469 s): مطمئنی همه‌چیز رو به یاد آوردی؟

### syn-009 ? emotion

- English: I wanted to protect you, even if you hated me for it.
- Character/context: protective sibling
- Synthetic reference: می‌خواستم از تو محافظت کنم، حتی اگر به خاطرش از من متنفر شوی.

- **paid-winkapi-20261223-105214 / gpt-6-luna / direct** (2.156 s): می‌خواستم ازت محافظت کنم، حتی اگه به‌خاطرش ازم متنفر می‌شدی.
- **paid-winkapi-20261223-105214 / gpt-6.1-terra / direct** (2.625 s): می‌خواستم ازت محافظت کنم، حتی اگه به خاطرش ازم متنفر می‌شدی.
- **paid-winkapi-20261223-105214 / gpt-6.2-sol / direct** (2.765 s): می‌خواستم ازت محافظت کنم، حتی اگه به خاطرش ازم متنفر می‌شدی.
- **paid-winkapi-20261223-105214 / gpt-6-luna / check** (1.906 s): می‌خواستم ازت محافظت کنم، حتی اگه به‌خاطرش ازم متنفر می‌شدی. ? issues: []
- **paid-winkapi-20261223-110408 / gpt-6-luna / direct-polished** (1.812 s): می‌خواستم ازت محافظت کنم، حتی اگه به‌خاطرش ازم متنفر می‌شدی.
- **paid-winkapi-20261223-110408 / gpt-6.1-terra / direct-polished** (2.86 s): می‌خواستم ازت محافظت کنم، حتی اگه به خاطرش ازم متنفر می‌شدی.
- **paid-winkapi-20261223-110408 / gpt-6.2-sol / direct-polished** (2.265 s): می‌خواستم ازت محافظت کنم، حتی اگه به خاطرش ازم متنفر می‌شدی.
- **persian-models/sequential-20261223-084808 / P2 / draft** (3.844 s): می‌خواستم ازت محافظت کنم، حتی اگه بابت این از من متنفر بشی.
- **persian-models/sequential-20261223-084808 / gemma-persian / polish** (1.734 s): می‌خواستم ازت محافظت کنم، حتی اگه به خاطر این از من متنفر بشی.
- **persian-models/sequential-20261223-084808 / translategemma / polish** (1.141 s): من می‌خواستم از شما محافظت کنم، حتی اگر این کار باعث شود شما از من متنفر شوید.
- **persian-models/sequential-20261223-084808 / dorna2 / polish** (7.375 s): می‌خواستم ازت محافظت کنم، حتی اگر بابت این از من متنفر شدی.
- **qwen-full-benchmark / P1 / quality** (5.187 s): می‌خواستم ازت محافظت کنم، حتی اگه بابت این از من متنفر بشی.
- **qwen-full-benchmark / L3 / quality** (6.281 s): می‌خواستم ازت محافظت کنم، حتی اگه بابت این از من متنفر بشی.
- **qwen-full-benchmark / P2 / quality** (5.39 s): می‌خواستم ازت محافظت کنم، حتی اگه بابت این از من متنفر بشی.
- **qwen-natural-benchmark / P2 / natural-quality** (8.094 s): دلم می‌خواست ازت محافظت کنم، حتی اگه بابت این از من متنفر بشی.
- **qwen-polish-benchmark / P2 / polish-quality** (8.047 s): می‌خواستم ازت محافظت کنم، حتی اگه بابت این از من متنفر بشی.

### syn-010 ? sarcasm

- English: Thanks for explaining the obvious as if I were a child.
- Character/context: impatient rival
- Synthetic reference: ممنون که بدیهیات را طوری توضیح می‌دهی که انگار کودک هستم.

- **paid-winkapi-20261223-105214 / gpt-6-luna / direct** (1.797 s): ممنون که چیزای بدیهی رو جوری توضیح دادی انگار بچه‌ام.
- **paid-winkapi-20261223-105214 / gpt-6.1-terra / direct** (2.375 s): ممنون که واضحات رو جوری برام توضیح دادی انگار بچه‌ام.
- **paid-winkapi-20261223-105214 / gpt-6.2-sol / direct** (2.297 s): ممنون که واضحات رو برام توضیح دادی، انگار بچه‌ام.
- **paid-winkapi-20261223-105214 / gpt-6-luna / check** (1.796 s): ممنون که چیز بدیهی رو جوری توضیح دادی انگار بچه‌ام. ? issues: []
- **paid-winkapi-20261223-110408 / gpt-6-luna / direct-polished** (1.844 s): ممنون که چیزای واضح رو جوری توضیح دادی انگار بچه‌ام.
- **paid-winkapi-20261223-110408 / gpt-6.1-terra / direct-polished** (2.156 s): ممنون که این چیزِ بدیهی رو طوری برام توضیح دادی انگار بچه‌ام.
- **paid-winkapi-20261223-110408 / gpt-6.2-sol / direct-polished** (2.188 s): ممنون که این چیزای بدیهی رو جوری برام توضیح دادی که انگار بچه‌م.
- **persian-models/sequential-20261223-084808 / P2 / draft** (4.281 s): ممنون که چیزهای بدیهی رو این‌جوری توضیح دادی، انگار من یه بچه‌ام.
- **persian-models/sequential-20261223-084808 / gemma-persian / polish** (1.844 s): ممنون که این چیزهای بدیهی رو این‌جوری توضیح دادی، انگار من یه بچه کوچیکم.
- **persian-models/sequential-20261223-084808 / translategemma / polish** (1.14 s): ممنون که این موضوعات را به این شکل توضیح دادید، انگار من یک کودک هستم.
- **persian-models/sequential-20261223-084808 / dorna2 / polish** (13.89 s): ممنون که چیزهای بدیهی رو این‌جوری توضیح دادی، انگار من یه بچه‌ام. می‌دونم که تو فکر می‌کنی باهوش‌تره، اما اینجوری توضیح دادن، واقعاً احمقانه!
- **qwen-full-benchmark / P1 / quality** (5.609 s): ممنون که چیزهای پیش‌پاافتاده رو اینجوری توضیح دادی، انگار من یه بچه‌ام.
- **qwen-full-benchmark / L3 / quality** (6.907 s): ممنون که چیزهای بدیهی رو این‌جوری توضیح دادی، انگار من یه بچه‌ام.
- **qwen-full-benchmark / P2 / quality** (5.672 s): ممنون که چیزهای بدیهی رو این‌جوری توضیح دادی، انگار من یه بچه‌ام.
- **qwen-natural-benchmark / P2 / natural-quality** (8.172 s): مرسی که این چیزای آشکار رو توضیح دادی، انگار من بچه‌ام.
- **qwen-polish-benchmark / P2 / polish-quality** (8.016 s): مرسی که چیزهای بدیهی رو این‌جوری توضیح دادی، انگار من یه بچه‌ام.

### syn-011 ? idiom

- English: We are already in deep trouble.
- Character/context: nervous ally
- Synthetic reference: ما همین‌حالا هم گرفتار دردسرهای جدی هستیم.

- **paid-winkapi-20261223-105214 / gpt-6-luna / direct** (1.578 s): همین الانش هم حسابی تو دردسر افتادیم.
- **paid-winkapi-20261223-105214 / gpt-6.1-terra / direct** (1.875 s): ما همین الانشم حسابی به دردسر افتادیم.
- **paid-winkapi-20261223-105214 / gpt-6.2-sol / direct** (2.625 s): همین حالاشم بدجوری تو دردسر افتادیم.
- **paid-winkapi-20261223-105214 / gpt-6-luna / check** (2.141 s): ما همین حالا هم حسابی تو دردسر افتادیم. ? issues: []
- **paid-winkapi-20261223-110408 / gpt-6-luna / direct-polished** (1.687 s): همین الانشم بدجوری تو دردسریم.
- **paid-winkapi-20261223-110408 / gpt-6.1-terra / direct-polished** (1.594 s): ما همین الانشم بدجوری تو دردسر افتادیم.
- **paid-winkapi-20261223-110408 / gpt-6.2-sol / direct-polished** (2.203 s): همین حالاشم بدجوری تو دردسر افتادیم.
- **persian-models/dorna2/pilot / dorna2 / direct** (6.797 s): ما already در trouble عمیق هستیم. باید سریع فکر کنیم و راهی برای فرار پیدا کنیم.
- **persian-models/dorna2/pilot / dorna2 / polish** (9.937 s): ما همین الان هم در دردسر عمیقی گیر افتادیم. این وضعیت واقعاً نگران‌کننده است و باید سریعاً راهی برای حل این مشکل پیدا کنیم.
- **persian-models/gemma-persian/pilot / gemma-persian / direct** (1.328 s): دیگه داریم خودمون رو به درد میاریم.
- **persian-models/gemma-persian/pilot / gemma-persian / polish** (1.531 s): ما همین الان هم در دردسر عمیقی گیر افتادیم.
- **persian-models/sequential-20261223-084808 / P2 / draft** (3.578 s): ما همین الان هم در دردسر عمیقی گیر افتادیم.
- **persian-models/sequential-20261223-084808 / gemma-persian / polish** (1.562 s): ما همین الان هم در دردسر عمیقی گیر افتادیم.
- **persian-models/sequential-20261223-084808 / translategemma / polish** (0.844 s): ما در حال حاضر در یک وضعیت بسیار دشوار قرار داریم.
- **persian-models/sequential-20261223-084808 / dorna2 / polish** (9.938 s): ما همین الان هم در دردسر عمیقی گیر افتادیم. این وضعیت واقعاً نگران‌کننده است و باید سریعاً راهی برای حل این مشکل پیدا کنیم.
- **persian-models/translategemma/pilot / translategemma / direct** (1.141 s): ما در موقعیت بسیار خطرناکی قرار گرفته‌ایم.
- **qwen-full-benchmark / P1 / quality** (4.907 s): ما همین الان هم تو دردسر عمیقی گیر افتادیم.
- **qwen-full-benchmark / L3 / quality** (4.906 s): ما همین الان هم تو دردسر عمیقی گیر افتادیم.
- **qwen-full-benchmark / P2 / quality** (4.953 s): ما همین الان هم در دردسر عمیقی گیر افتادیم.
- **qwen-natural-benchmark / P2 / natural-quality** (7.609 s): ما تو دردسر عمیقی گیر افتادیم.
- **qwen-polish-benchmark / P2 / polish-quality** (7.64 s): ما همین الان هم تو دردسر عمیقی گیر افتادیم.

### syn-012 ? character_voice

- English: If you take another step, I will stop you.
- Character/context: cold rival
- Synthetic reference: اگر قدم دیگری برداری، جلوت را می‌گیرم.

- **paid-winkapi-20261223-105214 / gpt-6-luna / direct** (1.64 s): یه قدم دیگه برداری، جلوت رو می‌گیرم.
- **paid-winkapi-20261223-105214 / gpt-6.1-terra / direct** (2.094 s): یه قدم دیگه برداری، جلوتو می‌گیرم.
- **paid-winkapi-20261223-105214 / gpt-6.2-sol / direct** (1.985 s): یه قدم دیگه برداری، جلوت رو می‌گیرم.
- **paid-winkapi-20261223-105214 / gpt-6-luna / check** (2.86 s): اگر یک قدم دیگر برداری، جلویت را می‌گیرم. ? issues: []
- **paid-winkapi-20261223-110408 / gpt-6-luna / direct-polished** (2.094 s): یه قدم دیگه برداری، جلوت رو می‌گیرم.
- **paid-winkapi-20261223-110408 / gpt-6.1-terra / direct-polished** (2.094 s): یه قدم دیگه برداری، جلوت رو می‌گیرم.
- **paid-winkapi-20261223-110408 / gpt-6.2-sol / direct-polished** (1.984 s): یه قدم دیگه برداری، جلوت رو می‌گیرم.
- **persian-models/sequential-20261223-084808 / P2 / draft** (3.594 s): اگر یک قدم دیگر برداری، جلوت رو می‌گیرم.
- **persian-models/sequential-20261223-084808 / gemma-persian / polish** (1.594 s): اگه یه قدم دیگه برداری، جلوی تو رو می‌گیرم.
- **persian-models/sequential-20261223-084808 / translategemma / polish** (0.938 s): اگر یک قدم جلوتر بروید، من جلوی شما را می‌گیرم.
- **persian-models/sequential-20261223-084808 / dorna2 / polish** (6.391 s): اگر یک قدم دیگر بردی، جلوت رو می‌گیرم.
- **qwen-full-benchmark / P1 / quality** (4.984 s): اگر یک قدم دیگر برداری، جلوت رو می‌گیرم.
- **qwen-full-benchmark / L3 / quality** (5.375 s): اگر یک قدم دیگر برداری، جلوت رو می‌گیرم.
- **qwen-full-benchmark / P2 / quality** (5.094 s): اگر یک قدم دیگر برداری، جلوت رو می‌گیرم.
- **qwen-natural-benchmark / P2 / natural-quality** (7.828 s): اگه یه قدم دیگه برداری، جلوتو می‌گیرم.
- **qwen-polish-benchmark / P2 / polish-quality** (7.563 s): اگر یک قدم دیگر برداری، جلوت رو می‌گیرم.

### syn-013 ? ordinary

- English: Meet me at the old station at 7.
- Character/context: ordinary friend
- Synthetic reference: ساعت ۷ در ایستگاه قدیمی منتظرم باش.

- **paid-winkapi-20261223-105214 / gpt-6-luna / direct** (1.906 s): ساعت ۷ ایستگاه قدیمی همدیگه رو ببینیم.
- **paid-winkapi-20261223-105214 / gpt-6.1-terra / direct** (2.156 s): ساعت ۷ توی ایستگاه قدیمی منتظرم باش.
- **paid-winkapi-20261223-105214 / gpt-6.2-sol / direct** (2.312 s): ساعت ۷ بیا ایستگاه قدیمی، همدیگه رو ببینیم.
- **paid-winkapi-20261223-105214 / gpt-6-luna / check** (2.032 s): ساعت هفت، ایستگاه قدیمی می‌بینمت. ? issues: []
- **paid-winkapi-20261223-110408 / gpt-6-luna / direct-polished** (1.562 s): ساعت ۷ ایستگاه قدیمی ببینمت.
- **paid-winkapi-20261223-110408 / gpt-6.1-terra / direct-polished** (2.078 s): ساعت ۷ توی ایستگاه قدیمی همدیگه رو ببینیم.
- **paid-winkapi-20261223-110408 / gpt-6.2-sol / direct-polished** (2.782 s): ساعت هفت بیا ایستگاه قدیمی، همدیگه رو ببینیم.
- **persian-models/sequential-20261223-084808 / P2 / draft** (3.578 s): ساعت هفت، ایستگاه قدیمی، می‌بینمت.
- **persian-models/sequential-20261223-084808 / gemma-persian / polish** (1.516 s): ساعت هفت، می‌بینمت توی ایستگاه قدیمی.
- **persian-models/sequential-20261223-084808 / translategemma / polish** (0.875 s): هفت صبح، ایستگاه قدیمی، منتظرت هستم.
- **persian-models/sequential-20261223-084808 / dorna2 / polish** (6.156 s): ساعت هفت، ایستگاه قدیمی، ملاقاتی داریم.
- **qwen-full-benchmark / P1 / quality** (4.828 s): ساعت هفت، ایستگاه قدیمی، می‌بینمت.
- **qwen-full-benchmark / L3 / quality** (6.188 s): ساعت هفت، ایستگاه قدیمی، می‌بینمت.
- **qwen-full-benchmark / P2 / quality** (4.875 s): ساعت هفت در ایستگاه قدیمی ببینمت.
- **qwen-natural-benchmark / P2 / natural-quality** (7.813 s): ساعت هفت، ایستگاه قدیمی، می‌بینمت.
- **qwen-polish-benchmark / P2 / polish-quality** (7.531 s): ساعت هفت در ایستگاه قدیمی می‌بینمت.

### syn-014 ? emotion

- English: Do not say that with a smile.
- Character/context: hurt protagonist
- Synthetic reference: این را با لبخند نگو.

- **paid-winkapi-20261223-105214 / gpt-6-luna / direct** (1.594 s): این رو با لبخند نگو.
- **paid-winkapi-20261223-105214 / gpt-6.1-terra / direct** (2.141 s): اینو با لبخند نگو.
- **paid-winkapi-20261223-105214 / gpt-6.2-sol / direct** (2.328 s): اینو با لبخند نگو.
- **paid-winkapi-20261223-105214 / gpt-6-luna / check** (1.781 s): این حرف رو با لبخند نزن. ? issues: []
- **paid-winkapi-20261223-110408 / gpt-6-luna / direct-polished** (1.563 s): این رو با لبخند نگو.
- **paid-winkapi-20261223-110408 / gpt-6.1-terra / direct-polished** (1.813 s): این‌و با لبخند نگو.
- **paid-winkapi-20261223-110408 / gpt-6.2-sol / direct-polished** (1.782 s): این حرفو با لبخند نزن.
- **persian-models/sequential-20261223-084808 / P2 / draft** (3.266 s): این حرف رو با لبخند نزن.
- **persian-models/sequential-20261223-084808 / gemma-persian / polish** (1.312 s): این حرف رو با لبخند نزن.
- **persian-models/sequential-20261223-084808 / translategemma / polish** (0.844 s): لطفاً این را با لحنی جدی بگویید.
- **persian-models/sequential-20261223-084808 / dorna2 / polish** (5.578 s): این حرف رو با لبخند نزن.
- **qwen-full-benchmark / P1 / quality** (4.766 s): این حرف رو با لبخند نزن.
- **qwen-full-benchmark / L3 / quality** (4.469 s): این حرف رو با لبخند نزن.
- **qwen-full-benchmark / P2 / quality** (4.734 s): این حرف رو با لبخند نزن.
- **qwen-natural-benchmark / P2 / natural-quality** (7.39 s): اینو با لبخند نگو.
- **qwen-polish-benchmark / P2 / polish-quality** (7.375 s): این حرف رو با لبخند نزن.

### syn-015 ? ambiguity

- English: Maybe I came back for you, and maybe I came back for myself.
- Character/context: ambiguous returner
- Synthetic reference: شاید برای تو برگشته‌ام و شاید برای خودم.

- **paid-winkapi-20261223-105214 / gpt-6-luna / direct** (2.156 s): شاید برای تو برگشتم، شاید هم برای خودم.
- **paid-winkapi-20261223-105214 / gpt-6.1-terra / direct** (4.016 s): شاید به خاطر تو برگشتم، شاید هم به خاطر خودم.
- **paid-winkapi-20261223-105214 / gpt-6.2-sol / direct** (1.844 s): شاید به خاطر تو برگشتم، شایدم به خاطر خودم.
- **paid-winkapi-20261223-105214 / gpt-6-luna / check** (2.141 s): شاید برای تو برگشتم، شاید هم برای خودم. ? issues: []
- **paid-winkapi-20261223-110408 / gpt-6-luna / direct-polished** (1.906 s): شاید برای تو برگشتم، شاید هم برای خودم.
- **paid-winkapi-20261223-110408 / gpt-6.1-terra / direct-polished** (1.719 s): شاید به خاطر تو برگشتم، شایدم به خاطر خودم.
- **paid-winkapi-20261223-110408 / gpt-6.2-sol / direct-polished** (2.297 s): شاید به خاطر تو برگشتم، شایدم به خاطر خودم.
- **persian-models/sequential-20261223-084808 / P2 / draft** (4.031 s): شاید برگشتم برای تو، و شاید برای خودم.
- **persian-models/sequential-20261223-084808 / gemma-persian / polish** (1.594 s): شاید برگشتم برای تو، و شاید برگشتم برای خودم.
- **persian-models/sequential-20261223-084808 / translategemma / polish** (0.906 s): شاید دوباره به سمت شما برگردم، و شاید فقط برای خودم.
- **persian-models/sequential-20261223-084808 / dorna2 / polish** (8.297 s): شاید برگشتم برای تو، و شاید برای خودم. شاید این بار برای تو بودم، و شاید برای خودم.
- **qwen-full-benchmark / P1 / quality** (5.765 s): شاید برگشتم برای تو، و شاید برگشتم برای خودم.
- **qwen-full-benchmark / L3 / quality** (5.609 s): شاید برای تو برگشتم، و شاید برای خودم.
- **qwen-full-benchmark / P2 / quality** (5.844 s): شاید برگشتم برای تو، و شاید برای خودم.
- **qwen-natural-benchmark / P2 / natural-quality** (7.641 s): شاید برگشتم برای تو، شاید برای خودم.
- **qwen-polish-benchmark / P2 / polish-quality** (7.547 s): شاید برگشتم برای تو، و شاید برای خودم.

### syn-016 ? ordinary

- English: Are you coming with us tomorrow?
- Character/context: friendly classmate
- Synthetic reference: فردا با ما میای؟

- **paid-winkapi-20261223-105214 / gpt-6-luna / direct** (1.641 s): فردا با ما میای؟
- **paid-winkapi-20261223-105214 / gpt-6.1-terra / direct** (1.953 s): فردا با ما میای؟
- **paid-winkapi-20261223-105214 / gpt-6.2-sol / direct** (2.016 s): فردا باهامون میای؟
- **paid-winkapi-20261223-105214 / gpt-6-luna / check** (1.703 s): فردا با ما میای؟ ? issues: []
- **paid-winkapi-20261223-110408 / gpt-6-luna / direct-polished** (2.547 s): فردا با ما میای؟
- **paid-winkapi-20261223-110408 / gpt-6.1-terra / direct-polished** (1.937 s): فردا با ما میای؟
- **paid-winkapi-20261223-110408 / gpt-6.2-sol / direct-polished** (2.844 s): فردا با ما میای؟
- **persian-models/sequential-20261223-084808 / P2 / draft** (3.375 s): فردا با ما می‌یای؟
- **persian-models/sequential-20261223-084808 / gemma-persian / polish** (1.281 s): فردا با ما می‌آی؟
- **persian-models/sequential-20261223-084808 / translategemma / polish** (0.797 s): آیا فردا با ما می‌آیید؟
- **persian-models/sequential-20261223-084808 / dorna2 / polish** (4.641 s): فردا با ما میای؟
- **qwen-full-benchmark / P1 / quality** (4.579 s): فردا با ما میای؟
- **qwen-full-benchmark / L3 / quality** (4.672 s): فردا با ما میای؟
- **qwen-full-benchmark / P2 / quality** (4.735 s): فردا با ما می‌ای؟
- **qwen-natural-benchmark / P2 / natural-quality** (7.453 s): فردا با ما می‌ای؟
- **qwen-polish-benchmark / P2 / polish-quality** (7.312 s): فردا با ما می‌ای؟

### syn-017 ? ordinary

- English: Leave the key under the flowerpot.
- Character/context: neighbor
- Synthetic reference: کلید رو زیر گلدون بذار.

- **paid-winkapi-20261223-105214 / gpt-6-luna / direct** (1.562 s): کلید رو بذار زیر گلدون.
- **paid-winkapi-20261223-105214 / gpt-6.1-terra / direct** (1.813 s): کلید رو زیر گلدون بذار.
- **paid-winkapi-20261223-105214 / gpt-6.2-sol / direct** (2.546 s): کلید رو بذار زیر گلدون.
- **paid-winkapi-20261223-105214 / gpt-6-luna / check** (1.656 s): کلید رو زیر گلدون بذار. ? issues: []
- **paid-winkapi-20261223-110408 / gpt-6-luna / direct-polished** (1.704 s): کلید رو زیر گلدون بذار.
- **paid-winkapi-20261223-110408 / gpt-6.1-terra / direct-polished** (1.89 s): کلید رو بذار زیر گلدون.
- **paid-winkapi-20261223-110408 / gpt-6.2-sol / direct-polished** (1.954 s): کلید رو بذار زیر گلدون.
- **persian-models/sequential-20261223-084808 / P2 / draft** (3.453 s): کلید رو زیر گلدون بذار.
- **persian-models/sequential-20261223-084808 / gemma-persian / polish** (1.297 s): کلید رو زیر گلدون بذار.
- **persian-models/sequential-20261223-084808 / translategemma / polish** (0.797 s): کلید را زیر گلدان قرار بده.
- **persian-models/sequential-20261223-084808 / dorna2 / polish** (5.5 s): کلید رو زیر گلدون بذار.
- **qwen-full-benchmark / P1 / quality** (4.656 s): کلید رو زیر گلدون بذار.
- **qwen-full-benchmark / L3 / quality** (5.75 s): کلید رو زیر گلدون بذار.
- **qwen-full-benchmark / P2 / quality** (4.734 s): کلید رو زیر گلدون بذار.
- **qwen-natural-benchmark / P2 / natural-quality** (7.578 s): کلیدو بذار زیر گلدون.
- **qwen-polish-benchmark / P2 / polish-quality** (7.344 s): کلید رو زیر گلدون بذار.

### syn-018 ? sarcasm

- English: Oh, wonderful. Another brilliant idea.
- Character/context: annoyed teammate
- Synthetic reference: اوه، چه عالی. یه فکر درخشان دیگه.

- **paid-winkapi-20261223-105214 / gpt-6-luna / direct** (2.891 s): اوه، چه عالی. یه فکر محشر دیگه.
- **paid-winkapi-20261223-105214 / gpt-6.1-terra / direct** (1.875 s): آه، عالی شد. یه فکرِ درخشان دیگه.
- **paid-winkapi-20261223-105214 / gpt-6.2-sol / direct** (1.75 s): آه، عالی شد! باز یه فکر بکر دیگه!
- **paid-winkapi-20261223-105214 / gpt-6-luna / check** (3.609 s): اوه، چه عالی. یه ایده‌ی درخشان دیگه. ? issues: ["لحن طعنه‌آمیز گوینده در ترجمه‌ی «ای، عالی» به‌خوبی منتقل نشده بود."]
- **paid-winkapi-20261223-110408 / gpt-6-luna / direct-polished** (1.515 s): اوه، چه عالی. یه فکرِ درخشان دیگه.
- **paid-winkapi-20261223-110408 / gpt-6.1-terra / direct-polished** (1.891 s): آه، عالی شد. یه فکر بکر دیگه.
- **paid-winkapi-20261223-110408 / gpt-6.2-sol / direct-polished** (1.656 s): آه، عالی شد! یه فکر بکر دیگه!
- **persian-models/sequential-20261223-084808 / P2 / draft** (3.391 s): ای، عالی. یه ایده درخشان دیگه.
- **persian-models/sequential-20261223-084808 / gemma-persian / polish** (1.594 s): وای، چه عالی! یه ایده دیگه که به درد نمی‌خوره.
- **persian-models/sequential-20261223-084808 / translategemma / polish** (0.875 s): بله، عالی. یک ایده فوق‌العاده دیگر.
- **persian-models/sequential-20261223-084808 / dorna2 / polish** (5.36 s): ای، عالی؟ دوباره یه ایده‌ی درخشان؟
- **qwen-full-benchmark / P1 / quality** (4.813 s): ای، عالی. یه ایده درخشان دیگه.
- **qwen-full-benchmark / L3 / quality** (4.875 s): آه، عالی. یه ایده درخشان دیگه.
- **qwen-full-benchmark / P2 / quality** (4.859 s): وای، عالی. یه ایده درخشان دیگه.
- **qwen-natural-benchmark / P2 / natural-quality** (7.218 s): آفرین، یه ایده درخشان دیگه.
- **qwen-polish-benchmark / P2 / polish-quality** (7.625 s): وای، عالی. یه ایده درخشان دیگه.

### syn-019 ? sarcasm

- English: Sure, because that worked so well last time.
- Character/context: skeptical friend
- Synthetic reference: آره حتماً، چون دفعه پیش خیلی خوب جواب داد.

- **paid-winkapi-20261223-105214 / gpt-6-luna / direct** (1.703 s): آره، چون دفعهٔ قبل خیلی خوب جواب داد.
- **paid-winkapi-20261223-105214 / gpt-6.1-terra / direct** (1.734 s): آره، چون دفعهٔ پیش که خیلی خوب جواب داد!
- **paid-winkapi-20261223-105214 / gpt-6.2-sol / direct** (3.984 s): آره حتماً، چون دفعه‌ی قبل خیلی خوب جواب داد!
- **paid-winkapi-20261223-105214 / gpt-6-luna / check** (2.859 s): آره حتماً، چون دفعهٔ قبل حسابی جواب داد. ? issues: ["طعنهٔ جمله در ترجمهٔ تحت‌اللفظی کم‌رنگ بود؛ «آره حتماً» و «حسابی جواب داد» لحن کنایه‌آمیز و شکاکانه را طبیعی‌تر منتقل می‌کنند."]
- **paid-winkapi-20261223-110408 / gpt-6-luna / direct-polished** (3.125 s): آره، چون دفعهٔ قبل خیلی خوب جواب داد.
- **paid-winkapi-20261223-110408 / gpt-6.1-terra / direct-polished** (1.969 s): آره، چون دفعهٔ پیش خیلی خوب جواب داد!
- **paid-winkapi-20261223-110408 / gpt-6.2-sol / direct-polished** (3.578 s): آره حتماً، چون دفعه‌ی قبل خیلی خوب جواب داد!
- **persian-models/sequential-20261223-084808 / P2 / draft** (3.437 s): حتماً، چون دفعه قبل خیلی خوب جواب داده بود.
- **persian-models/sequential-20261223-084808 / gemma-persian / polish** (1.516 s): البته، چون دفعه قبل خیلی خوب جواب داده بود.
- **persian-models/sequential-20261223-084808 / translategemma / polish** (0.859 s): البته، چون در دفعات قبلی بسیار مؤثر بود.
- **persian-models/sequential-20261223-084808 / dorna2 / polish** (6.281 s): حتماً، چون دفعه‌ی قبل خیلی خوب جواب داده بود.
- **qwen-full-benchmark / P1 / quality** (4.968 s): البته، چون دفعه قبل هم همین کار رو کرد و عالی بود.
- **qwen-full-benchmark / L3 / quality** (5.656 s): البته، چون دفعه قبل هم همین کار رو کرد و عالی بود.
- **qwen-full-benchmark / P2 / quality** (4.875 s): حتماً، چون دفعه قبل خیلی خوب جواب داده بود.
- **qwen-natural-benchmark / P2 / natural-quality** (8.047 s): حتماً، چون دفعه قبل هم همین‌جوری درست درآمده بود.
- **qwen-polish-benchmark / P2 / polish-quality** (7.469 s): حتماً، چون دفعه قبل خیلی خوب جواب داده بود.

### syn-020 ? sarcasm

- English: You really know how to pick your moments.
- Character/context: friend interrupted during dinner
- Synthetic reference: واقعاً خوب بلدی چه موقعی دست به کار بشی.

- **paid-winkapi-20261223-105214 / gpt-6-luna / direct** (2.0 s): واقعاً خوب بلدی چه موقعی پیدات بشه.
- **paid-winkapi-20261223-105214 / gpt-6.1-terra / direct** (2.031 s): واقعاً خوب بلدی کی سر برسی!
- **paid-winkapi-20261223-105214 / gpt-6.2-sol / direct** (1.781 s): عجب موقعی رو واسه مزاحم شدن انتخاب کردی!
- **paid-winkapi-20261223-105214 / gpt-6-luna / check** (2.266 s): واقعاً خوب بلدی چه موقع مزاحم بشی. ? issues: ["Draft implies choosing when to arrive, while the English sarcastically criticizes the friend’s timing; «مزاحم بشی» makes the interruption clear."]
- **paid-winkapi-20261223-110408 / gpt-6-luna / direct-polished** (1.75 s): واقعاً خوب بلدی چه وقتایی پیدات بشه.
- **paid-winkapi-20261223-110408 / gpt-6.1-terra / direct-polished** (2.375 s): واقعاً خوب بلدی وقتش رو انتخاب کنی!
- **paid-winkapi-20261223-110408 / gpt-6.2-sol / direct-polished** (2.156 s): واقعاً خوب بلدی چه موقع مزاحم بشی!
- **persian-models/sequential-20261223-084808 / P2 / draft** (3.468 s): واقعاً می‌دونی کی باید بیای.
- **persian-models/sequential-20261223-084808 / gemma-persian / polish** (1.484 s): واقعاً می‌دونی کی باید بیای؟
- **persian-models/sequential-20261223-084808 / translategemma / polish** (0.797 s): واقعاً می‌دونی چه کسی باید بیاد؟
- **persian-models/sequential-20261223-084808 / dorna2 / polish** (5.234 s): واقعاً می‌دونی کی باید بیای؟
- **qwen-full-benchmark / P1 / quality** (4.797 s): واقعاً می‌دونی کی باید بیای.
- **qwen-full-benchmark / L3 / quality** (4.985 s): واقعاً می‌دونی کی باید بیای.
- **qwen-full-benchmark / P2 / quality** (4.922 s): واقعاً می‌دونی کی باید بیای.
- **qwen-natural-benchmark / P2 / natural-quality** (7.234 s): واقعاً می‌دونی کی بیای.
- **qwen-polish-benchmark / P2 / polish-quality** (7.375 s): واقعاً می‌دونی کی باید بیای.

### syn-021 ? idiom

- English: Don't count your chickens before they hatch.
- Character/context: practical mentor
- Synthetic reference: قبل از اینکه کاری به نتیجه برسه، روش حساب نکن.

- **paid-winkapi-20261223-105214 / gpt-6-luna / direct** (1.844 s): جوجه‌هاتو قبل از اینکه از تخم دربیان نشمر.
- **paid-winkapi-20261223-105214 / gpt-6.1-terra / direct** (2.313 s): جوجه رو آخر پاییز می‌شمرن.
- **paid-winkapi-20261223-105214 / gpt-6.2-sol / direct** (1.922 s): تا چیزی قطعی نشده، روش حساب نکن.
- **paid-winkapi-20261223-105214 / gpt-6-luna / check** (2.032 s): تا جوجه‌ها از تخم درنیومدن، روشون حساب نکن. ? issues: []
- **paid-winkapi-20261223-110408 / gpt-6-luna / direct-polished** (1.672 s): تا جوجه‌ها از تخم درنیومدن، روشون حساب باز نکن.
- **paid-winkapi-20261223-110408 / gpt-6.1-terra / direct-polished** (1.828 s): جوجه رو آخر پاییز می‌شمرن.
- **paid-winkapi-20261223-110408 / gpt-6.2-sol / direct-polished** (2.047 s): تا چیزی قطعی نشده، روش حساب نکن.
- **persian-models/dorna2/pilot / dorna2 / direct** (6.469 s): قبل از اینکه تخم مرغ‌ها از تخم بیرون بیایند، آنها را حساب نکن.
- **persian-models/dorna2/pilot / dorna2 / polish** (7.157 s): قبل از اینکه تخم‌ها جوجه بشن، روی جوجه‌ها حساب نکن.
- **persian-models/gemma-persian/pilot / gemma-persian / direct** (1.516 s): اولش رو نگیر، هنوز جوجه‌ها نیومدن.
- **persian-models/gemma-persian/pilot / gemma-persian / polish** (1.656 s): قبل از اینکه جوجه‌ها از تخم بیرون بیاد، روی جوجه‌ها حساب نکن.
- **persian-models/sequential-20261223-084808 / P2 / draft** (3.829 s): قبل از اینکه تخم‌ها جوجه بشن، روی جوجه‌ها حساب نکن.
- **persian-models/sequential-20261223-084808 / gemma-persian / polish** (1.687 s): قبل از اینکه جوجه‌ها از تخم بیرون بیاد، روی جوجه‌ها حساب نکن.
- **persian-models/sequential-20261223-084808 / translategemma / polish** (1.031 s): قبل از اینکه جوجه‌ها متولد شوند، نباید بر اساس آن‌ها برنامه‌ریزی کرد.
- **persian-models/sequential-20261223-084808 / dorna2 / polish** (7.25 s): قبل از اینکه تخم‌ها جوجه بشن، روی جوجه‌ها حساب نکن.
- **persian-models/translategemma/pilot / translategemma / direct** (0.937 s): قبل از اینکه نتیجه را مطمئن شوید، نباید انتظار آن را داشته باشید.
- **qwen-full-benchmark / P1 / quality** (5.125 s): قبل از اینکه تخم‌مرغ‌ها جوجه بزنن، بهشون حساب نکن.
- **qwen-full-benchmark / L3 / quality** (6.922 s): قبل از اینکه تخم‌ها جوجه بشن، به جوجه‌ها حساب نکن.
- **qwen-full-benchmark / P2 / quality** (5.391 s): قبل از اینکه تخم‌ها جوجه بشن، روی جوجه‌ها حساب نکن.
- **qwen-natural-benchmark / P2 / natural-quality** (7.922 s): هنوز جوجه‌ها نیومدن، حساب سرشون نکن.
- **qwen-polish-benchmark / P2 / polish-quality** (8.187 s): هنوز جوجه‌ها که از تخم نیومدن، حساب جوجه‌ها رو نکن.

### syn-022 ? idiom

- English: I can't keep covering for you.
- Character/context: friend hiding another person's mistakes
- Synthetic reference: دیگه نمی‌تونم اشتباهاتت رو ماست‌مالی کنم.

- **paid-winkapi-20261223-105214 / gpt-6-luna / direct** (1.734 s): دیگه نمی‌تونم اشتباهاتت رو از بقیه پنهون کنم.
- **paid-winkapi-20261223-105214 / gpt-6.1-terra / direct** (2.0 s): دیگه نمی‌تونم اشتباهاتتو بپوشونم.
- **paid-winkapi-20261223-105214 / gpt-6.2-sol / direct** (2.14 s): دیگه نمی‌تونم هی روی اشتباهاتت سرپوش بذارم.
- **paid-winkapi-20261223-105214 / gpt-6-luna / check** (2.375 s): نمی‌تونم بیشتر از این هواتو داشته باشم. ? issues: ["«پناه دادن» معنیِ پناهگاه فراهم کردن می‌دهد؛ اینجا منظور لاپوشانی کردن یا پشت کسی را گرفتن است."]
- **paid-winkapi-20261223-110408 / gpt-6-luna / direct-polished** (1.812 s): دیگه نمی‌تونم اشتباهاتتو لاپوشونی کنم.
- **paid-winkapi-20261223-110408 / gpt-6.1-terra / direct-polished** (2.0 s): نمی‌تونم همین‌طور به خاطر اشتباهاتت سرپوش بذارم.
- **paid-winkapi-20261223-110408 / gpt-6.2-sol / direct-polished** (2.032 s): نمی‌تونم همین‌طور به ماست‌مالی کردن اشتباهاتت ادامه بدم.
- **persian-models/dorna2/pilot / dorna2 / direct** (6.953 s): من نمی‌تونم همیشه برایت جبران کنم. باید خودت مسئولیت کاراتو بردی.
- **persian-models/dorna2/pilot / dorna2 / polish** (6.593 s): من نمی‌تونم بیشتر از این برایت جلوتو بگیرم.
- **persian-models/gemma-persian/pilot / gemma-persian / direct** (1.5 s): نمی‌تونم دیگه پشتت رو خالی کنم.
- **persian-models/gemma-persian/pilot / gemma-persian / polish** (1.5 s): نمی‌تونم دیگه این کارو ادامه بدم.
- **persian-models/sequential-20261223-084808 / P2 / draft** (3.64 s): نمیتونم بیشتر از این بهت پناه بدم.
- **persian-models/sequential-20261223-084808 / gemma-persian / polish** (1.532 s): نمی‌تونم دیگه بهت پناه بدم.
- **persian-models/sequential-20261223-084808 / translategemma / polish** (0.812 s): من نمی‌توانم بیشتر از این از شما حمایت کنم.
- **persian-models/sequential-20261223-084808 / dorna2 / polish** (6.0 s): من نمی‌تونم همیشه برایت جبران کنم.
- **persian-models/translategemma/pilot / translategemma / direct** (0.781 s): من دیگر نمی‌توانم جای شما را بگیرم.
- **qwen-full-benchmark / P1 / quality** (4.813 s): نمیتونم بیشتر از این ازت دفاع کنم.
- **qwen-full-benchmark / L3 / quality** (5.531 s): نمیتونم باز هم به جای تو بپرم.
- **qwen-full-benchmark / P2 / quality** (5.141 s): نمیتونم بیشتر از این جلوتو بگیرم.
- **qwen-natural-benchmark / P2 / natural-quality** (8.062 s): نمیتونم بیشتر از این بابتت دروغ بگم.
- **qwen-polish-benchmark / P2 / polish-quality** (7.532 s): نمیتونم بیشتر از این ازت حمایت کنم.

### syn-023 ? idiom

- English: He sold us out to save his own skin.
- Character/context: betrayed ally
- Synthetic reference: برای نجات خودش ما رو فروخت.

- **paid-winkapi-20261223-105214 / gpt-6-luna / direct** (1.437 s): برای نجات خودش، ما رو فروخت.
- **paid-winkapi-20261223-105214 / gpt-6.1-terra / direct** (2.047 s): برای اینکه جون خودش رو نجات بده، ما رو فروخت.
- **paid-winkapi-20261223-105214 / gpt-6.2-sol / direct** (2.125 s): برای اینکه جون خودشو نجات بده، ما رو فروخت.
- **paid-winkapi-20261223-105214 / gpt-6-luna / check** (2.031 s): اون برای نجات جون خودش، ما رو فروخت. ? issues: []
- **paid-winkapi-20261223-110408 / gpt-6-luna / direct-polished** (1.578 s): برای نجات جون خودش، ما رو فروخت.
- **paid-winkapi-20261223-110408 / gpt-6.1-terra / direct-polished** (2.078 s): برای اینکه جون خودش رو نجات بده، ما رو فروخت.
- **paid-winkapi-20261223-110408 / gpt-6.2-sol / direct-polished** (1.813 s): برای اینکه جون خودشو نجات بده، ما رو فروخت.
- **persian-models/sequential-20261223-084808 / P2 / draft** (3.719 s): اون برای نجات خودش، ما رو به دست دشمن انداخت.
- **persian-models/sequential-20261223-084808 / gemma-persian / polish** (1.515 s): اون برای نجات خودش، ما رو به دست دشمن انداخت.
- **persian-models/sequential-20261223-084808 / translategemma / polish** (0.891 s): او برای نجات جان خود، ما را به دست دشمن سپرد.
- **persian-models/sequential-20261223-084808 / dorna2 / polish** (6.141 s): او برای نجات خودش، ما را به دست دشمن سپرد.
- **qwen-full-benchmark / P1 / quality** (4.859 s): اون برای نجات خودش ما رو به دست دشمن انداخت.
- **qwen-full-benchmark / L3 / quality** (5.687 s): اون برای نجات خودش، ما رو به دست دشمن انداخت.
- **qwen-full-benchmark / P2 / quality** (5.14 s): اون برای نجات خودش ما رو به دست دشمن انداخت.
- **qwen-natural-benchmark / P2 / natural-quality** (8.282 s): برای نجات جانش، ما رو به دست دشمن انداخت.
- **qwen-polish-benchmark / P2 / polish-quality** (7.5 s): اون برای نجات خودش ما رو به دست دشمن انداخت.

### syn-024 ? emotion

- English: I thought I had lost you for good.
- Character/context: relieved sibling
- Synthetic reference: فکر کردم برای همیشه از دستت دادم.

- **paid-winkapi-20261223-105214 / gpt-6-luna / direct** (2.516 s): فکر کردم برای همیشه از دستت دادم.
- **paid-winkapi-20261223-105214 / gpt-6.1-terra / direct** (1.984 s): فکر کردم دیگه برای همیشه از دستت دادم.
- **paid-winkapi-20261223-105214 / gpt-6.2-sol / direct** (2.437 s): فکر کردم برای همیشه از دستت دادم.
- **paid-winkapi-20261223-105214 / gpt-6-luna / check** (2.641 s): فکر می‌کردم برای همیشه از دستت داده‌ام. ? issues: ["«برنمی‌گردی» فقط به برنگشتن اشاره دارد و معنای «از دست دادنت» را منتقل نمی‌کند."]
- **paid-winkapi-20261223-110408 / gpt-6-luna / direct-polished** (1.406 s): فکر کردم برای همیشه از دستت دادم.
- **paid-winkapi-20261223-110408 / gpt-6.1-terra / direct-polished** (2.14 s): فکر کردم دیگه برای همیشه از دستت دادم.
- **paid-winkapi-20261223-110408 / gpt-6.2-sol / direct-polished** (2.218 s): فکر کردم واسه همیشه از دستت دادم.
- **persian-models/dorna2/pilot / dorna2 / direct** (6.156 s): خودم رو گم کردم، فکر کردم که برای همیشه از دستم بری.
- **persian-models/dorna2/pilot / dorna2 / polish** (6.297 s): فکر می‌کردم دیگه برای همیشه از دستت برم.
- **persian-models/gemma-persian/pilot / gemma-persian / direct** (1.406 s): فکر کردم دیگه برنگرشتی.
- **persian-models/gemma-persian/pilot / gemma-persian / polish** (1.532 s): فکر می‌کردم دیگه برای همیشه از دستت دادم.
- **persian-models/sequential-20261223-084808 / P2 / draft** (3.641 s): فکر می‌کردم دیگه هیچ‌وقت برنمی‌گردی.
- **persian-models/sequential-20261223-084808 / gemma-persian / polish** (1.594 s): فکر می‌کردم دیگه هیچ‌وقت برنمی‌گردی.
- **persian-models/sequential-20261223-084808 / translategemma / polish** (0.875 s): فکر می‌کردم دیگر هرگز برنمی‌گردی.
- **persian-models/sequential-20261223-084808 / dorna2 / polish** (6.484 s): فکر می‌کردم دیگه هیچوقت برنمی‌گردی.
- **persian-models/translategemma/pilot / translategemma / direct** (0.922 s): من فکر می‌کردم که دیگر نمی‌توانم شما را دوباره ببینم.
- **qwen-full-benchmark / P1 / quality** (4.953 s): فکر می‌کردم دیگه برای همیشه از دستت دادم.
- **qwen-full-benchmark / L3 / quality** (5.25 s): فکر می‌کردم دیگه برای همیشه از دستت دادم.
- **qwen-full-benchmark / P2 / quality** (5.125 s): فکر می‌کردم دیگه برای همیشه از دستت دادم.
- **qwen-natural-benchmark / P2 / natural-quality** (8.125 s): فکر می‌کردم دیگه از دستت دادم.
- **qwen-polish-benchmark / P2 / polish-quality** (7.593 s): فکر می‌کردم دیگه برای همیشه از دستت دادم.

### syn-025 ? emotion

- English: Even now, I can't bring myself to hate her.
- Character/context:  grieving friend
- Synthetic reference: حتی حالا هم نمی‌تونم ازش متنفر باشم.

- **paid-winkapi-20261223-105214 / gpt-6-luna / direct** (1.89 s): حتی حالا هم نمی‌تونم ازش متنفر بشم.
- **paid-winkapi-20261223-105214 / gpt-6.1-terra / direct** (2.172 s): حتی الانم نمی‌تونم ازش متنفر باشم.
- **paid-winkapi-20261223-105214 / gpt-6.2-sol / direct** (1.75 s): حتی حالا هم دلم نمیاد ازش متنفر باشم.
- **paid-winkapi-20261223-105214 / gpt-6-luna / check** (2.625 s): حتی الان هم نمی‌تونم ازش متنفر باشم. ? issues: []
- **paid-winkapi-20261223-110408 / gpt-6-luna / direct-polished** (1.672 s): حتی حالا هم نمی‌تونم ازش متنفر باشم.
- **paid-winkapi-20261223-110408 / gpt-6.1-terra / direct-polished** (2.11 s): حتی حالا هم نمی‌تونم ازش متنفر باشم.
- **paid-winkapi-20261223-110408 / gpt-6.2-sol / direct-polished** (2.063 s): حتی حالا هم دلم نمیاد ازش متنفر باشم.
- **persian-models/dorna2/pilot / dorna2 / direct** (6.328 s): حتی اکنون، نمی‌توانم خود را به نفرت از او وادار کنم.
- **persian-models/dorna2/pilot / dorna2 / polish** (7.36 s): حتی اکنون هم نمی‌توانم خودم را مجبور کنم که از او متنفر باشم.
- **persian-models/gemma-persian/pilot / gemma-persian / direct** (1.562 s): هنوزم نمی‌تونم خودم رو به نفرت ازش برسونم.
- **persian-models/gemma-persian/pilot / gemma-persian / polish** (1.625 s): حتی الان هم نمی‌تونم خودم رو مجبور کنم که ازش متنفر بشم.
- **persian-models/sequential-20261223-084808 / P2 / draft** (3.781 s): حتی الان هم نمی‌تونم خودمو مجبور کنم که ازش متنفر بشم.
- **persian-models/sequential-20261223-084808 / gemma-persian / polish** (1.64 s): حتی الان هم نمی‌تونم خودم رو مجبور کنم که ازش متنفر بشم.
- **persian-models/sequential-20261223-084808 / translategemma / polish** (1.0 s): حتی الان هم نمی‌توانم خودم را وادار کنم که از او متنفر شوم.
- **persian-models/sequential-20261223-084808 / dorna2 / polish** (7.469 s): حتی اکنون هم نمی‌توانم خودم را مجبور کنم که از او متنفر باشم.
- **persian-models/translategemma/pilot / translategemma / direct** (1.063 s): حتی الان، هنوز نمی‌توانم خودم را متقاعد کنم که او را دوست نداشته باشم.
- **qwen-full-benchmark / P1 / quality** (5.328 s): حتی الان هم نمی‌تونم خودمو مجبور کنم که ازش متنفر باشم.
- **qwen-full-benchmark / L3 / quality** (6.329 s): حتی الان هم نمی‌تونم خودمو مجبور کنم که ازش متنفر بشم.
- **qwen-full-benchmark / P2 / quality** (5.406 s): حتی الان هم نمی‌تونم خودمو مجبور کنم که ازش متنفر بشم.
- **qwen-natural-benchmark / P2 / natural-quality** (8.438 s): حتی الان هم نمی‌تونم دلم بیاره از دستش بدم.
- **qwen-polish-benchmark / P2 / polish-quality** (7.766 s): حتی الان هم نمی‌تونم خودمو مجبور کنم که ازش متنفر بشم.

### syn-026 ? context

- English: Don't let him see the letter.
- Character/context: Mina speaking to her brother; the letter reveals their father's illness
- Synthetic reference: نذار نامه رو ببینه.

- **paid-winkapi-20261223-105214 / gpt-6-luna / direct** (1.781 s): نذار نامه رو ببینه.
- **paid-winkapi-20261223-105214 / gpt-6.1-terra / direct** (1.937 s): نذار نامه رو ببینه.
- **paid-winkapi-20261223-105214 / gpt-6.2-sol / direct** (1.75 s): نذار نامه رو ببینه.
- **paid-winkapi-20261223-105214 / gpt-6-luna / check** (2.375 s): نذار نامه رو ببینه. ? issues: ["«نذاره» سوم‌شخص است؛ خطاب مستقیم به برادر باید «نذار» باشد."]
- **paid-winkapi-20261223-110408 / gpt-6-luna / direct-polished** (3.718 s): نذار نامه رو ببینه.
- **paid-winkapi-20261223-110408 / gpt-6.1-terra / direct-polished** (1.875 s): نذار نامه رو ببینه.
- **paid-winkapi-20261223-110408 / gpt-6.2-sol / direct-polished** (1.594 s): نذار نامه رو ببینه.
- **persian-models/dorna2/pilot / dorna2 / direct** (5.515 s): او را از این نامه آگاه نکن.
- **persian-models/dorna2/pilot / dorna2 / polish** (5.672 s): از او این نامه رو نذار ببینه.
- **persian-models/gemma-persian/pilot / gemma-persian / direct** (1.579 s): این نامه رو ازش بگیر. اگه ببینه، بدش میاد.
- **persian-models/gemma-persian/pilot / gemma-persian / polish** (1.421 s): نذارین نامه رو ببینه.
- **persian-models/sequential-20261223-084808 / P2 / draft** (4.579 s): نذاره نامه رو ببینه.
- **persian-models/sequential-20261223-084808 / gemma-persian / polish** (1.438 s): نذارین نامه رو ببینه.
- **persian-models/sequential-20261223-084808 / translategemma / polish** (0.734 s): نامه پیش‌بینی را بررسی کنید.
- **persian-models/sequential-20261223-084808 / dorna2 / polish** (5.75 s): از او این نامه رو نذار ببینه.
- **persian-models/translategemma/pilot / translategemma / direct** (0.765 s): از او نگذارید نامه را ببیند.
- **qwen-full-benchmark / P1 / quality** (6.547 s): نذاره نامه رو ببینه.
- **qwen-full-benchmark / L3 / quality** (5.343 s): نذاره نامه رو ببینه.
- **qwen-full-benchmark / P2 / quality** (6.672 s): نذاره نامه رو ببینه.
- **qwen-natural-benchmark / P2 / natural-quality** (7.672 s): نذار نامه رو ببینه.
- **qwen-polish-benchmark / P2 / polish-quality** (7.39 s): نذاره نامه رو ببینه.

### syn-027 ? context

- English: You promised her, not me.
- Character/context: older sister reminding her brother about his promise to their mother
- Synthetic reference: تو به اون قول دادی، نه به من.

- **paid-winkapi-20261223-105214 / gpt-6.1-terra / smoke** (2.359 s): تو به اون قول دادی، نه به من.
- **paid-winkapi-20261223-105214 / gpt-6.2-sol / smoke** (2.39 s): به اون قول دادی، نه به من.
- **paid-winkapi-20261223-105214 / gpt-6-luna / direct** (1.656 s): تو به اون قول دادی، نه به من.
- **paid-winkapi-20261223-105214 / gpt-6.1-terra / direct** (1.906 s): تو به اون قول دادی، نه به من.
- **paid-winkapi-20261223-105214 / gpt-6.2-sol / direct** (2.125 s): به اون قول دادی، نه به من.
- **paid-winkapi-20261223-105214 / gpt-6-luna / check** (2.359 s): تو به اون قول دادی، نه به من. ? issues: []
- **paid-winkapi-20261223-110408 / gpt-6-luna / direct-polished** (1.438 s): تو به اون قول دادی، نه به من.
- **paid-winkapi-20261223-110408 / gpt-6.1-terra / direct-polished** (23.063 s): به اون قول دادی، نه به من.
- **paid-winkapi-20261223-110408 / gpt-6.2-sol / direct-polished** (1.75 s): به اون قول دادی، نه به من.
- **persian-models/dorna2/pilot / dorna2 / direct** (5.734 s): تو به او قول دادی، نه به من.
- **persian-models/dorna2/pilot / dorna2 / polish** (4.875 s): تو به مادر قول دادی، نه به من.
- **persian-models/gemma-persian/pilot / gemma-persian / direct** (1.515 s): تو به مامان‌ت قول دادی، نه به من.
- **persian-models/gemma-persian/pilot / gemma-persian / polish** (1.454 s): تو به مادر قول دادی، نه به من.
- **persian-models/sequential-20261223-084808 / P2 / draft** (3.406 s): تو به او قول دادی، نه به من.
- **persian-models/sequential-20261223-084808 / gemma-persian / polish** (1.484 s): تو به مادر قول دادی، نه به من.
- **persian-models/sequential-20261223-084808 / translategemma / polish** (0.844 s): شما به او قول داده‌اید، نه به من.
- **persian-models/sequential-20261223-084808 / dorna2 / polish** (4.89 s): تو به مادر قول دادی، نه به من.
- **persian-models/translategemma/pilot / translategemma / direct** (0.735 s): شما به او قول داده‌اید، نه به من.
- **qwen-full-benchmark / P1 / quality** (4.797 s): تو قولش رو دادی، نه من.
- **qwen-full-benchmark / L3 / quality** (5.406 s): تو قولش رو دادی، نه من.
- **qwen-full-benchmark / P2 / quality** (4.86 s): تو به او قول دادی، نه به من.
- **qwen-natural-benchmark / P2 / natural-quality** (7.781 s): قولش رو به مادرمون دادی، نه به من.
- **qwen-polish-benchmark / P2 / polish-quality** (7.391 s): تو به او قول دادی، نه به من.

### syn-028 ? context

- English: It's the same mark as before.
- Character/context: detective comparing a symbol to a clue found yesterday
- Synthetic reference: همون علامت دفعه پیشه.

- **paid-winkapi-20261223-105214 / gpt-6-luna / direct** (1.578 s): همون نشونه‌ایه که قبلاً دیدیم.
- **paid-winkapi-20261223-105214 / gpt-6.1-terra / direct** (4.859 s): این همون علامتیه که قبلاً دیدیم.
- **paid-winkapi-20261223-105214 / gpt-6.2-sol / direct** (1.719 s): همون علامت قبلیه.
- **paid-winkapi-20261223-105214 / gpt-6-luna / check** (1.687 s): همون علامت قبلیه. ? issues: []
- **paid-winkapi-20261223-110408 / gpt-6-luna / direct-polished** (2.094 s): این همون علامته که قبلاً دیدیم.
- **paid-winkapi-20261223-110408 / gpt-6.1-terra / direct-polished** (2.219 s): همون علامت قبلیه.
- **paid-winkapi-20261223-110408 / gpt-6.2-sol / direct-polished** (2.016 s): این همون علامت قبلیه.
- **persian-models/sequential-20261223-084808 / P2 / draft** (3.328 s): همون علامت قبلیه.
- **persian-models/sequential-20261223-084808 / gemma-persian / polish** (1.391 s): همون علامت قبلیه.
- **persian-models/sequential-20261223-084808 / translategemma / polish** (0.718 s): همان علامت قبلی است.
- **persian-models/sequential-20261223-084808 / dorna2 / polish** (5.094 s): این علامت قبلی است.
- **qwen-full-benchmark / P1 / quality** (4.672 s): همون علامت قبلیه.
- **qwen-full-benchmark / L3 / quality** (6.141 s): همون علامت قبلیه.
- **qwen-full-benchmark / P2 / quality** (4.703 s): همون علامت قبلیه.
- **qwen-natural-benchmark / P2 / natural-quality** (7.594 s): همون علامت قبلیه.
- **qwen-polish-benchmark / P2 / polish-quality** (7.484 s): همون علامت قبلیه.

### syn-029 ? ambiguity

- English: I never said I was on your side.
- Character/context: untrustworthy rival
- Synthetic reference: هیچ‌وقت نگفتم طرف توام.

- **paid-winkapi-20261223-105214 / gpt-6-luna / direct** (1.625 s): من هیچ‌وقت نگفتم طرف توام.
- **paid-winkapi-20261223-105214 / gpt-6.1-terra / direct** (2.687 s): من هیچ‌وقت نگفتم طرف توام.
- **paid-winkapi-20261223-105214 / gpt-6.2-sol / direct** (3.047 s): من که هیچ‌وقت نگفتم طرف توام.
- **paid-winkapi-20261223-105214 / gpt-6-luna / check** (2.156 s): من هیچ‌وقت نگفتم طرف توام. ? issues: ["«طرفدارتم» یعنی «طرفدار تو هستم» و با «on your side» به معنای «طرف تو بودن» فرق دارد."]
- **paid-winkapi-20261223-110408 / gpt-6-luna / direct-polished** (2.218 s): من هیچ‌وقت نگفتم طرفِ توام.
- **paid-winkapi-20261223-110408 / gpt-6.1-terra / direct-polished** (2.187 s): من هیچ‌وقت نگفتم طرف توام.
- **paid-winkapi-20261223-110408 / gpt-6.2-sol / direct-polished** (1.797 s): من هیچ‌وقت نگفتم طرف توام.
- **persian-models/sequential-20261223-084808 / P2 / draft** (3.469 s): من نگفتم که طرفدارتم.
- **persian-models/sequential-20261223-084808 / gemma-persian / polish** (1.422 s): من نگفتم که طرفدارتم.
- **persian-models/sequential-20261223-084808 / translategemma / polish** (0.86 s): من این را نگفتم که از شما طرفداری می‌کنم.
- **persian-models/sequential-20261223-084808 / dorna2 / polish** (5.547 s): من گفتم که طرفدار تو نیستم.
- **qwen-full-benchmark / P1 / quality** (4.75 s): من نگفتم که طرفدارتم.
- **qwen-full-benchmark / L3 / quality** (4.875 s): من نگفتم که طرفدارتم.
- **qwen-full-benchmark / P2 / quality** (4.891 s): من نگفتم که طرفدارتم.
- **qwen-natural-benchmark / P2 / natural-quality** (7.547 s): من نگفتم که طرفتم.
- **qwen-polish-benchmark / P2 / polish-quality** (7.453 s): من نگفتم که تو رو دارم.

### syn-030 ? ambiguity

- English: You know what this means, don't you?
- Character/context: quiet mentor after discovering a broken seal
- Synthetic reference: می‌دونی این یعنی چی، مگه نه؟

- **paid-winkapi-20261223-105214 / gpt-6-luna / direct** (1.938 s): می‌دونی این یعنی چی، مگه نه؟
- **paid-winkapi-20261223-105214 / gpt-6.1-terra / direct** (1.969 s): می‌دونی این یعنی چی، مگه نه؟
- **paid-winkapi-20261223-105214 / gpt-6.2-sol / direct** (1.907 s): می‌دونی این یعنی چی، مگه نه؟
- **paid-winkapi-20261223-105214 / gpt-6-luna / check** (2.156 s): می‌دونی این یعنی چی، نه؟ ? issues: []
- **paid-winkapi-20261223-110408 / gpt-6-luna / direct-polished** (1.516 s): می‌دونی این یعنی چی، مگه نه؟
- **paid-winkapi-20261223-110408 / gpt-6.1-terra / direct-polished** (2.078 s): می‌دونی این یعنی چی، مگه نه؟
- **paid-winkapi-20261223-110408 / gpt-6.2-sol / direct-polished** (1.718 s): می‌دونی این یعنی چی، مگه نه؟
- **persian-models/sequential-20261223-084808 / P2 / draft** (3.391 s): می‌دونی این یعنی چی، نه؟
- **persian-models/sequential-20261223-084808 / gemma-persian / polish** (1.484 s): می‌دونی این یعنی چی، نه؟
- **persian-models/sequential-20261223-084808 / translategemma / polish** (0.765 s): آیا متوجه هستید، نه؟
- **persian-models/sequential-20261223-084808 / dorna2 / polish** (4.578 s): می‌دونی این یعنی چی؟
- **qwen-full-benchmark / P1 / quality** (4.765 s): می‌دونی این یعنی چی، نه؟
- **qwen-full-benchmark / L3 / quality** (4.813 s): می‌دونی این یعنی چی، نه؟
- **qwen-full-benchmark / P2 / quality** (4.828 s): می‌دونی این یعنی چی، نه؟
- **qwen-natural-benchmark / P2 / natural-quality** (7.641 s): می‌دونی این یعنی چی، نه؟
- **qwen-polish-benchmark / P2 / polish-quality** (7.422 s): می‌دونی این یعنی چی، نه؟

## Review criteria and maintenance

Semantic fidelity 35%, fluency 25%, character voice 20%, context 15%, bubble fit 5%. Human blind review is still pending. The selected defaults are user-approved engineering decisions based on current evidence, not a human-scored quality ranking.

Update this document and the roadmap whenever translation-related work changes the evidence or decisions. Add new exact prompts, source/context, outputs and measured summaries here; keep raw results in this folder.
