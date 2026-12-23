# WinkAPI paid Persian translation pilot — 2026-12-23

## Method and cost

User-approved $1 budget. Provider https://api.winkapi.net/v1; prices verified at https://winkapi.net/pricing on test day. All three model IDs confirmed by authenticated model listing. 30 frozen synthetic dialogues per model, same natural Persian prompt as the local revised direct run; source-aware Luna checking of the 30 fresh original-P2 drafts from `reports/translation-benchmarks/persian-models/sequential-20261223-084808/results.json`. JSON mode, reasoning effort none, 256 output token cap, no explicit temperature (provider default). Local comparison used temperature 0 and a 128 token cap. No tools or web search in paid requests.

123 successful requests including three smoke tests; 120/120 benchmark outputs valid JSON. One additional DNS failure before connection on Terra syn-002; resumed without repeating successful requests. Usage-based cost including smokes: **$0.025931** (not independently reconciled against the billing dashboard; standard uncached rates). The earlier Luna smoke was accounted for separately from the benchmark file. No secret stored. Costs are for short individual dialogue prompts, not whole-page or chapter context.

| Method | Input tokens | Output tokens | Cost for 30 | Median request | 200 dialogues | 10 chapters | 100 chapters |
|---|---:|---:|---:|---:|---:|---:|---:|
| Luna direct | 4374 | 697 | $0.0007859 | 1.781s | $0.005239 | $0.05239 | $0.52393 |
| Terra direct | 4374 | 695 | $0.007849 | 2.1015s | $0.052327 | $0.52327 | $5.23267 |
| Sol direct | 4374 | 695 | $0.015698 | 2.2025s | $0.104653 | $1.04653 | $10.46533 |
| Qwen + Luna check | 3498 | 982 | $0.0008408 | 2.032s check only | $0.005605 | $0.05605 | $0.56053 |

Qwen original direct median 3.578s (fresh sequential run); revised direct median 7.797s (earlier run). Qwen + Luna uses local resources and two stages; approximate sum of medians 5.61s, not measured end-to-end. One Terra request took 23.266s. No controlled repeated timing runs. Page estimate is chapter cost divided by page count, or per-dialogue cost times number of bubbles (e.g. 10 bubbles: Luna $0.000262, Terra $0.002616, Sol $0.005233, Qwen+Luna $0.000280).

## Qualitative review (nonblind assistant review)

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

## Decision

- Local/offline: Qwen P2 alone remains the chosen local default.
- Connected economy/default: GPT-6 Luna direct, with human editing and optional independent alternatives. At measured cost it is cheaper than Qwen+Luna check and generally more natural than the checked version.
- Best quality candidate: GPT-6.2 Sol direct; stronger idioms/voice in selected difficult cases, but not a proven overall human-scored winner. Use as an explicit quality mode/alternative. Terra is a viable middle-cost option, especially for idiomatic localization, but no compelling evidence that it should be a mandatory stage.
- Qwen+Luna remains useful for existing offline drafts and optional checking; not the default connected pipeline. Do not automatically stack paid models or require a second pass.

Human blind review remains open: `BLIND_REVIEW.md` contains six independently shuffled variants per case (including both Qwen direct runs); `blind_key.json` contains the mapping. Raw outputs, usage and prompts are in `results.json`. Reproduce with `benchmarks/paid_translation_benchmark.py` (budgeted; requires explicit spending authorization for a new run). The next validation should use real manga chapter context and larger diverse samples before declaring a final production quality winner.
