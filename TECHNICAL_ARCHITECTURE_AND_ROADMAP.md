# نقشه‌راه معماری فنی و توسعه Hikawa Manga Admin

**نسخه:** 2.2 — Translation benchmark decisions<br>
**آخرین بازبینی:** 2026-12-23<br>
**تاریخ تهیه:** 2026-12-08<br>
**وضعیت:** Phase 0 prototype و benchmark در حال اجرا است؛ کد production هنوز شروع نشده است<br>

> این سند یک برنامه‌ی اجرای فنی است، نه وعده‌ای مبنی بر «بهترین مدل» یا هزینه‌ی قطعی. قیمت‌ها، شناسه‌ی مدل‌ها و امکانات سرویس‌ها در تاریخ ذکرشده از مستند رسمی بررسی شده‌اند؛ پیش از تعهد تولید باید با credentials و account واقعی یک smoke test و benchmark اجرا شود.

## فهرست

1. [Executive Summary](#1-executive-summary)
2. [داده‌های تأییدشده، فرض‌ها و تصمیم‌های باز](#2-دادههای-تاییدشده-فرضها-و-تصمیمهای-باز)
3. [تحلیل نیازمندی‌ها](#3-تحلیل-نیازمندیها)
4. [معماری هدف](#4-معماری-هدف)
5. [تصمیم‌های تکنولوژی](#5-تصمیمهای-تکنولوژی)
6. [مدل داده و داده‌سازی](#6-مدل-داده-و-دادهسازی)
7. [APIهای داخلی و انتشار](#7-apiهای-داخلی-و-انتشار)
8. [طراحی موتور ترجمه](#8-طراحی-موتور-ترجمه)
9. [Source Verification و Japanese alignment](#9-source-verification-و-japanese-alignment)
10. [Story Memory و RAG](#10-story-memory-و-rag)
11. [Image Processing و Cleaning](#11-image-processing-و-cleaning)
12. [Persian Typesetting و Editor](#12-persian-typesetting-و-editor)
13. [Job Queue و پردازش مرحله‌ای](#13-job-queue-و-پردازش-مرحلهای)
14. [ارزیابی مدل‌ها و Local AI](#14-ارزیابی-مدلها-و-local-ai)
15. [امنیت، Reliability و Deployment](#15-امنیت-reliability-و-deployment)
16. [QA و معیارهای پذیرش](#16-qa-و-معیارهای-پذیرش)
17. [ارزیابی پروژه‌های Open Source](#17-ارزیابی-پروژههای-open-source)
18. [Roadmap توسعه](#18-roadmap-توسعه)
19. [MVP و Acceptance Tests](#19-mvp-و-acceptance-tests)
20. [برآورد هزینه و ظرفیت](#20-برآورد-هزینه-و-ظرفیت)
21. [ریسک‌ها و عدم‌قطعیت‌ها](#21-ریسکها-و-عدمقطعیتها)
22. [ترتیب توسعه و وابستگی‌ها](#22-ترتیب-توسعه-و-وابستگیها)
23. [اولویت آزمایش‌های فنی](#23-اولویت-آزمایشهای-فنی)
24. [منابع رسمی](#24-منابع-رسمی)

---

## Significant Changes in Version 2.0

نسخه‌ی قبلی حفظ شده، اما تغییرات زیر با intent اصلاحی اعمال می‌شوند:

1. پردازش AI سنگین از main FastAPI process به **isolated GPU workers** منتقل می‌شود.
2. OCR به‌عنوان pipeline مستقل `text detection → segmentation → recognition → reading order` بازطراحی می‌شود و لاک‌شدن به Manga OCR حذف می‌شود.
3. مدل **Qwen3.6-35B-A3B-MTP-GGUF** به‌عنوان provider local رسمی و قابل تنظیم اضافه می‌شود.
4. سه candidate ترجمه با هر دو حالت **یک structured API call** و **سه request مستقل** هزینه‌سازی می‌شوند.
5. Story Memory، Character، Relationship، Glossary، Chapter Summary و Spoiler Visibility به MVP وارد می‌شوند؛ RAG پیشرفته عقب می‌افتد.
6. سه source mode صریح—Flattened، Textless و Layered—تعریف می‌شوند.
7. وضعیت‌های Japanese Verification به AI/Human verification جداگانه تبدیل می‌شوند.
8. تاریخ تأیید رسمی و measured hardware/benchmark scope از هم تفکیک می‌شوند.
9. Phase 0 اکنون English OCR، Japanese OCR، cleaning، Persian rendering، Qwen local و cloud benchmark را هم‌زمان و به‌روز اولویت می‌دهد.
10. job deduplication، retry/lease، revision immutability و isolated GPU execution قوی‌تر تعریف می‌شوند.
11. هر پروژه‌ی open-source بررسی license، dependencies، model license و coupling محدود می‌شود.

## Significant Changes in Version 2.1

- PolyStrata در کنار llama.cpp برای Qwen محلی benchmark شود.
- دسترسی به OpenAI API اکنون اعلام شده است؛ smoke test و benchmark مدل‌های اقتصادی و قوی در اولویت هستند. کلید در محیط اجرایی و دسترسی به مدل‌ها هنوز تأیید نشده است.
- مدل‌های رایگان و تخصصی فارسی و Pipeline ساده‌ی ترجمه دقیق → روان‌سازی → بررسی معنا → تأیید انسان آزمایش شوند.
- Smart App Control اکنون خاموش است (مقدار رجیستری `0` در 2026-12-22)؛ اجرای Native Pango دوباره آزمایش شود.
- پایان Phase 0 شامل پردازش آزمایشی یک صفحه کامل مانگا و اندازه‌گیری کیفیت، زمان و هزینه است.

## Significant Changes in Version 2.2

- تصمیم تأییدشده: آفلاین Qwen P2 تنها؛ آنلاین GPT-6 Luna مستقیم با دستور ترجمه و خودبازبینی، بدون دریافت یا اصلاح draft Qwen. Terra و Sol گزینه‌های مستقیم اختیاری هستند.
- benchmark محلی و دو pilot پولی WinkAPI همراه با خروجی خام، هزینه، زمان و ارزیابی کیفی ثبت شدند. بهینه‌سازی بیشتر Luna فعلاً به آینده موکول شد.
- مرجع ثابت انتخاب مدل، تنظیمات و گزارش‌ها: [Translation Decision](reports/translation-benchmarks/translation-benchmarks.md). این تصمیم جایگزین فرضیه‌ی زنجیره‌ی اجباری چندمدلی نسخه 2.1 است.
- تمام benchmarkهای ترجمه در `reports/translation-benchmarks/` متمرکز شده‌اند. فایل [translation-benchmarks.md](reports/translation-benchmarks/translation-benchmarks.md) نسخه‌ی یکپارچه برای ارائه به AI است و شامل promptها، متن مبدأ، Context، ترجمه‌ها و گزارش‌های ارزیابی است؛ در هر تغییر مرتبط با ترجمه، این فایل و Roadmap هم‌زمان به‌روزرسانی شوند.

---

# 1. Executive Summary

دو محصول کاملاً جدا، اما با قرارداد انتشار مشترک، ساخته خواهند شد:

1. **Local Admin Studio**: backend پردازش و داده‌ی پروژه روی Windows؛ UI React/TypeScript؛ اجرا مستقل؛ هر stage قابل rerun.
2. **Public Manga Website**: Next.js یا alternative server-rendered، PostgreSQL و Object Storage؛ هیچ وابستگی runtime به کامپیوتر Admin ندارد.

معماری یک monolith مدولار روی Local Admin است؛ نه microservices زودرس. سرویس‌های داخلی به ماژول‌های واضح تقسیم می‌شوند: Import, OCR, Translation, Source Verification, Story Memory, Cleaning, Typesetting, Review, Publishing.

## توصیه‌ی معماری اصلی

| لایه | انتخاب پیشنهادی | دلیل |
|---|---|---|
| Local UI | React + TypeScript + Vite | ecosystem قوی، توسعه‌ی قابل‌نگهداری و ساخت desktop-like SPA |
| Canvas Editor | Konva / React-Konva؛ منطق mask و layout خودساخته | کنترل دقیق روی image, mask, region و overlay |
| Local Backend | Python + FastAPI | سازگاری با PyTorch/OpenCV/OCR و job processing |
| ORM | SQLAlchemy 2 | migration و relational data control |
| Local DB | SQLite + WAL | از صفر نیاز به سرویس خارجی ندارد؛ backup و crash recovery قابل‌مدیریت است |
| Job Processing | SQLite-backed durable worker یا Huey/Dramatiq بعداً | MVP بدون Redis؛ dependency tracking و retries داخل Worker |
| Image Core | OpenCV + PyTorch | text detection, segmentation, compositing و inpainting |
| OCR | manga-specific detector + Manga OCR/local OCR؛ Japanese fallbackها باید benchmark شوند | هیچ OCR عمومی نباید بدون calibration پذیرفته شود |
| Inpainting | OpenCV برای مراحل ساده؛ LaMa برای masks بزرگ و reconstruction؛ بدون diffusion صفحه‌کامل | حفظ artwork اصلی و کنترل هزینه |
| Persian Rendering | Pango/Cairo primary؛ Pillow+libraqm fallback/validation | shaping، Bidi و wrapping قابل‌اعتماد |
| Vector/RAG | SQLite FTS + یک Qdrant/SQLite-vss only در فازهای بعدی | برای MVP vector قبل از evidence کافی premature است |
| Public | Next.js، PostgreSQL، S3-compatible Object Storage، CDN | publishing سایت بدون dependence به Admin |

## اصل‌های غیرقابل‌مذاکره

- Original image هرگز mutate نمی‌شود.
- هر cleaning output یک immutable version دارد.
- Output pixels خارج approved cleaning mask باید بیت‌به‌بيت برابر original باشند.
- هیچ draft دستی یا polishing proposal توسط AI جایگزین خودکار نمی‌شود.
- Japanese source تنها وقتی در status «verified» یا «requires manual review» وارد flow می‌شود.
- AI memory updates پیش از permanent شدن require review.
- Public server فقط محتوای `Approved + Published` را می‌گیرد.
- API keys در frontend، source یا public bundle قرار نمی‌گیرند.

---

# 2. داده‌های تأییدشده، فرض‌ها و تصمیم‌های باز

## Verified facts

بر اساس مستندهای رسمی بررسی‌شده در 2026-12-08:

- Pango یک layout engine رسمی برای bidi و shaping دارد و به HarfBuzz وابسته است.
- Manga OCR یک پروژه‌ی Apache-2.0 برای OCR ژاپنی Manga با focus اختصاصی است.
- LaMa در پروژه‌ی رسمی خود Apache-2.0 معرفی شده و برای large-mask inpainting مناسب است.
- DeepSeek مدل‌های فعلی `deepseek-flash` و `deepseek-v4-pro` را با JSON output، 1M context و قیمت‌های جداگانه‌ی cache-hit/cache-miss معرفی می‌کند.
- Claude Sonnet 5.5 با structured output/prompt caching در pricing official موجود است.
- OpenAI در صفحه‌ی official فعلی مدل‌های GPT-6.2 Sol و GPT-6.2 Astra را فهرست کرده است.
- Ollama مدل‌های ترجمه و embedding مختلفی از جمله TranslateGemma را ارائه می‌کند.
- Hugging Face repository `unsloth/Qwen3.6-35B-A3B-MTP-GGUF` این مدل را 35B total/3B active, MTP trained, vision encoder دارا و GGUF-compatible معرفی می‌کند.
- همین repository llama.cpp settings پیشنهادی شامل CUDA build، `--spec-type draft-mtp` و `--spec-draft-n-max 2` را ارائه می‌دهد؛ این settings guarantee 1.5–2x نیست.

## Engineering recommendations

- کیفیت Persian نباید فقط با مدل name judged شود؛ benchmark دوطرفه برای Persian fluency و semantic accuracy الزامی است.
- API پولی برای production quality و local 4B/7B/12B quantized برای fallback/test استفاده شود.
- Cleaning قبل از diffusion-style full-page generation انجام شود؛ diffusion برای regenerate page استفاده نشود.
- Japanese OCR باید یک input secondary در نظر گرفته شود تا confidence بالا به OCR attribution مستقل تبدیل نشود.

## Assumptions

- یکی تا چند chapter در یک ماژول local-first پردازش می‌شود.
- صفحه‌ها بین 1000 تا 3000 پیکسل عرض دارند.
- هر dialogue segment حدود 20 تا 40 English word و Persian output مشابه دارد.
- 3 candidate independent call یا 3 independent structured completions ساخته می‌شوند.
- Public publish به صورت signed upload + release manifest اجرا می‌شود.

## Open questions

1. آیا public deploy روی یک cloud account مشخص است؟
2. آیا object storage S3-compatible، Azure Blob یا R2 ترجیحی است؟
3. Font licenseها و Persian fonts انتخاب‌شده چه‌اند؟
4. آیا نسخه‌ی public باید SSR/SEO کامل داشته باشد یا فقط SPA؟
5. copyright و rights برای pages تستی چه‌اند؟

---

# 3. تحلیل نیازمندی‌ها

## Functional requirements

### Imports

- Import صفحات JPG، PNG، PDF، CBZ/CBR و PSD/layered.
- بررسی checksum، MIME، dimensions، page count و page order.
- حفظ original bytes و hash SHA-256.
- پشتیبانی recovery پس از crash و partial import.

### OCR و regions

- Text Detection، bubble detection، narration/SFX classification.
- stable `dialogue_id` مستقل از rerun.
- polygon-based region، bbox fallback و reading order.
- OCR result به صورت version، با confidence و reviewer override.

### Translation

- سه candidate مستقل و traceable.
- Manual draft immutable پس از save.
- Polishing attempt history کامل.
- Accept, keep original, edit proposal و new attempt.
- final approved translation با provenance.

### Source Verification

- Japanese OCR اختیاری.
- Page matching و segment alignment.
- mismatch classification.
- statusهای مشخص:
  - `AI_CHECK_PASSED`
  - `ISSUE_DETECTED`
  - `SOURCE_UNCERTAIN`
  - `JAPANESE_OCR_UNCERTAIN`
  - `SOURCE_ALIGNMENT_UNCERTAIN`
  - `HUMAN_VERIFIED`
  - `JAPANESE_UNAVAILABLE`

### Cleaning و Typesetting

- mask immutable و editable.
- output خارج mask byte/pixel preserved.
- overlap face/artwork flag.
- Pango/RaQM text shaping و bubble-fitting.
- no text overflow.

### Review و publish

- zoom/pan, undo/redo, save/restore, page nav.
- full candidate and source context view.
- explicit approve/reject.
- publish manifest and signed upload.

## Non-functional requirements

| requirement | target |
|---|---|
| Admin availability | بدون Internet Admin local UI باقی می‌ماند |
| Local API | فقط loopback یا firewall allowlist |
| Project recoverability | after crash, rerun با dependency graph |
| Data integrity | SHA-256 برای original/final assets |
| Database | SQLite WAL; backup incremental و atomic migration |
| Job retry | exponential backoff، max retry و dead-letter |
| Job cancellation | cooperative cancellation برای stages خسته‌کننده |
| Public independence | CDN/object storage فقط; no local tunnel dependency |
| API idempotency | publish/import/upload با idempotency key |
| Auditability | human, AI, provider, model, prompt, input hash و timestamp |
| Pixel guarantee | automated invariant test روی every cleaned output |

---

# 4. معماری هدف

## 4.1 High-level architecture

```mermaid
flowchart LR
    subgraph Local["Local Admin Studio - Windows"]
        UI[React + Konva Editor]
        API[FastAPI Application]
        Jobs[SQLite-backed Worker]
        DB[(SQLite)]
        FS[(Asset Storage)]
        OCR[OCR / Detection]
        CV[Cleaning / Inpainting]
        TR[Translation Engine]
        MEM[Story Memory / RAG]
        PUB[Publish Client]

        UI --> API
        API --> DB
        API --> FS
        API --> Jobs
        Jobs --> OCR
        Jobs --> CV
        Jobs --> TR
        Jobs --> MEM
        OCR --> DB
        CV --> FS
        TR --> DB
        MEM --> DB
        API --> PUB
    end

    subgraph Cloud["Optional Remote Services"]
        PROVIDERS[Paid / Enterprise AI APIs]
        REMOTE[Optional Remote Worker]
        OBJECT[(S3-compatible Object Storage)]
        PG[(PostgreSQL)]
    end

    subgraph Public["Public Website"]
        WEB[Next.js]
        CDN[CDN]
        PUBLICAPI[Read API]
    end

    TR --> PROVIDERS
    TR --> REMOTE
    PUB --> OBJECT
    PUB --> PUBLICAPI
    PUBLICAPI --> PG
    PUBLICAPI --> OBJECT
    WEB --> PUBLICAPI
    WEB --> CDN
    CDN --> OBJECT
```

## 4.2 Local Admin architecture

```mermaid
flowchart TB
    subgraph Presentation
        ProjectList[Project & Chapter Browser]
        ReviewEditor[Visual Review Editor]
        DialogPanel[Translation Dialog Panel]
        MaskEditor[Mask Brush / Eraser]
    end

    subgraph Application
        ImportUC[Import Service]
        JobUC[Job & Stage Service]
        ReviewUC[Review & Approval]
        PublishUC[Publish Service]
    end

    subgraph Domain
        Chapter[Chapter Aggregate]
        Page[Page Aggregate]
        Dialogue[Dialogue Aggregate]
        Memory[Story Memory Domain]
        Image[Image & Mask Domain]
    end

    subgraph Infra
        Repositories[SQLAlchemy Repositories]
        BlobStore[Content-Addressed File Store]
        ProviderGateway[AI Provider Gateway]
        WorkerRuntime[Durable Worker Runtime]
    end

    Presentation --> Application
    Application --> Domain
    Domain --> Repositories
    Domain --> BlobStore
    Application --> ProviderGateway
    Application --> WorkerRuntime
```

## 4.3 Public architecture

```mermaid
flowchart LR
    Admin[Local Publish Client] -->|approved manifest| PublishAPI[Authenticated Publish API]
    PublishAPI --> ManifestDB[(PostgreSQL Metadata)]
    PublishAPI --> Object[(Object Storage)]
    Admin -->|signed upload| Object
    Public[Next.js Website] --> ReadAPI[Public Read API]
    ReadAPI --> ManifestDB
    ReadAPI --> CDN[CDN]
    CDN --> Object
```

Public runtime نباید به IP، tunnel یا router local Admin متکی باشد.

## 4.4 AI provider architecture

```mermaid
flowchart TB
    Task[Translation Task] --> Router[Provider Router]
    Router --> Policy[Cost / Quality / Availability Policy]
    Policy --> Local[llama.cpp / llama-server]
    Policy --> Ollama[Ollama]
    Policy --> DeepSeek[DeepSeek API]
    Policy --> Anthropic[Anthropic API]
    Policy --> OpenAI[OpenAI API]
    Policy --> Google[Gemini API]

    Local --> Normalizer[Schema / Audit Normalizer]
    Ollama --> Normalizer
    DeepSeek --> Normalizer
    Anthropic --> Normalizer
    OpenAI --> Normalizer
    Google --> Normalizer

    Normalizer --> Validator[JSON Schema / Semantic Checks]
    Validator --> Evidence[Attempt + Provenance Storage]
```

## 4.5 Image pipeline

```mermaid
flowchart LR
    Import[Immutable Original + Source Mode] --> Integrity[Hash / Checksum]
    Integrity --> Textless{Textless?}
    Textless -->|yes| SkipClean[Skip Cleaning]
    SkipClean --> Layout[Persian Layout]
    Textless -->|no / layered| TextDetect[Text & Bubble Detection]
    TextDetect --> OCR[Language OCR]
    TextDetect --> SFX[SFX Classification]
    TextDetect --> Mask[Initial Mask]
    Mask --> Refine[Manual / Morphological Refinement]
    Refine --> Preview[Inpaint Preview]
    Preview --> Validate[Pixel & Visual QA]
    Validate --> Cleaned[Cleaned Image Version]
    Cleaned --> Layout[Persian Layout]
    Layout --> Final[Final Rendered Image]
```

## 4.6 Translation pipeline

```mermaid
flowchart LR
    English[English OCR / Source] --> Normalize[Source Normalization]
    Japanese[Optional Japanese OCR] --> Align[Page & Segment Alignment]
    Align --> Verification[Source Verification]
    Normalize --> Context[Context Selector]
    Context --> Memory[Glossary / Character / Story]
    Memory --> Candidates[3 Independent Candidate Calls]
    Verification --> Candidates
    Candidates --> Schema[JSON Schema Validation]
    Schema --> Review[Human Review]
    Review --> Manual[Manual / Polished / Selected]
    Manual --> Approved[Final Approved]
```

---

# 5. تصمیم‌های تکنولوژی

## 5.1 Admin frontend

- React 19-era compatible stack؛ exact version package lock.
- Vite برای fast local build.
- `@types` و strict TypeScript.
- React-Konva برای mask and region overlays.
- State: TanStack Query برای server state؛ Zustand/Jotai برای editor state؛ undo/redo در dedicated store.
- Project autosave با transaction-based patch، نه blanket full document save.

## 5.2 Backend

- FastAPI + Pydantic 2.
- SQLAlchemy 2.
- Alembic migrations.
- package layout به feature modules.
- API process مسئول HTTP/job submission است؛ AI و GPU-heavy processing در processes جدا اجرا می‌شوند.
- اولین implementation می‌تواند یک bounded process worker باشد؛ Redis/managed queue برای MVP الزامی نیست.
- workerهای GPU فقط یک GPU job فعال دارند تا VRAM leak و OOM را محدود کنند.

## 5.3 Storage

یک content-addressed asset store پیشنهاد می‌شود:

```text
assets/
  sha256/<first2>/<remaining>/<sha256>.png
projects/
  <project-id>/chapters/<chapter-id>/pages/<page-id>/versions/<version-id>/
backups/
```

Metadata در DB؛ blob در filesystem یا object storage. Images داخل SQLite ذخیره نمی‌شوند.

## 5.4 Public database

- PostgreSQL برای catalog, chapter metadata, publication manifest.
- Object Storage برای original/cleaned/final pages.
- CDN برای public image delivery.
- public API read-only.

## 5.5 Local AI

- Ollama برای installation سریع و provider-compatible API.
- llama.cpp/llama-server برای quantized GGUF، MTP، CUDA offload و کنترل دقیق‌تر.
- هر دو provider باید یک `OpenAIChatProvider` adapter مشترک برای `/v1/chat/completions` یا `/v1/responses` دریافت کنند.
- GPU: sequential model loading، dynamic `n_gpu_layers`، VRAM-aware estimation و isolation worker.
- RTX 3050 Laptop 6GB: optional acceleration؛ prerequisite نیست.
- API keys فقط در encrypted backend/OS credential store نگهداری می‌شوند.

## 5.6 Measured hardware facts vs recommendations

نتایج زیر **measured در environment فعلی کاربر** هستند و general guarantee نیستند:

| item | observed / known |
|---|---|
| primary CPU | Intel i5-10400F |
| primary GPU | GTX 1650 OC, 4GB VRAM |
| primary RAM | 16GB |
| optional GPU | RTX 3050 Laptop, 6GB VRAM |
| Qwen3.6 UD-Q2_K_XL | حدود 12 tokens/s، 32K context، حدود 13.5GB total، 10.8GB RAM و 2.33GB VRAM |

تغییرات context، offload، batch و quantization باید دوباره benchmark شوند. availability این مدل یک local provider معتبر است، اما production winner نیست.

---

# 6. مدل داده و داده‌سازی

## 6.1 ERD

```mermaid
erDiagram
    MANGA ||--o{ CHAPTER : contains
    CHAPTER ||--o{ PAGE : contains
    PAGE ||--o{ DIALOGUE_REGION : contains
    DIALOGUE_REGION ||--o{ OCR_RESULT : has
    DIALOGUE_REGION ||--o{ TRANSLATION_CANDIDATE : has
    DIALOGUE_REGION ||--o{ MANUAL_DRAFT : has
    DIALOGUE_REGION ||--o{ POLISH_PROPOSAL : has
    DIALOGUE_REGION ||--o{ VERIFICATION_REPORT : has
    DIALOGUE_REGION ||--o{ TEXT_LAYOUT : has

    PAGE ||--o{ SOURCE_EDITION_PAGE : maps
    SOURCE_EDITION ||--o{ SOURCE_EDITION_PAGE : contains
    SOURCE_EDITION_PAGE ||--o{ SOURCE_ALIGNMENT : has
    SOURCE_ALIGNMENT }o--|| DIALOGUE_REGION : maps

    MANGA ||--o{ CHARACTER : has
    CHARACTER ||--o{ CHARACTER_ALIAS : has
    CHARACTER ||--o{ CHARACTER_RELATIONSHIP : source
    CHAPTER ||--o{ STORY_MEMORY : has
    MANGA ||--o{ GLOSSARY_TERM : has

    PAGE ||--o{ IMAGE_VERSION : has
    PAGE ||--o{ CLEANING_MASK : has
    CLEANING_MASK ||--o{ IMAGE_VERSION : produces

    CHAPTER ||--o{ JOB_EXECUTION : processes
    JOB_EXECUTION ||--o{ JOB_DEPENDENCY : has
    CHAPTER ||--o{ REVIEW_EVENT : records
    CHAPTER ||--o{ APPROVAL : has
    APPROVAL ||--o{ PUBLICATION : creates
```

## 6.2 Core tables

| table | essential fields |
|---|---|
| `manga` | id, title, source_language, target_language, status, rights_metadata |
| `chapter` | id, manga_id, number, title, original_hash, status |
| `page` | id, chapter_id, page_index, source_edition_id, original_asset_id, sha256, dimensions |
| `source_edition` | id, manga_id, language, edition_type, source_origin |
| `source_edition_page` | id, edition_id, page_index, asset_id, match_status, match_confidence |
| `dialogue_region` | id, page_id, stable_key, polygon, region_type, reading_order, speaker_id |
| `ocr_result` | id, region_id, provider, model, text, confidence, uncertainty_flags, hash |
| `source_alignment` | id, english_region_id, japanese_region_id, method, confidence, status |
| `character` | id, manga_id, canonical_name, permanent_traits, temporary_state, status |
| `character_alias` | id, character_id, alias, language, is_primary |
| `character_relationship` | id, source_character_id, target_character_id, relation, evidence, status |
| `story_memory` | id, manga_id/chapter_id, memory_type, fact, confirmation_status, evidence, revealed_in_chapter, valid_from_chapter, valid_until_chapter |
| `glossary_term` | id, manga_id, term, approved_translation, constraints, status |
| `translation_candidate` | id, region_id, type, text, provider, model, prompt_hash, provenance |
| `manual_draft` | id, region_id, revision_number, text_snapshot, created_by, immutable_after_save |
| `polish_proposal` | id, region_id, draft_id, original_snapshot, proposal, structured_analysis, provider |
| `verification_report` | id, region_id, alignment_id, status, issues, suggested_correction |
| `cleaning_mask` | id, page_id, version, polygon/raster_asset_id, state, reviewer |
| `image_version` | id, page_id, type, asset_id, sha256, source_version_id, mask_version_id |
| `text_layout` | id, region_id, font, size, spacing, color, outline, geometry, wrapped_text |
| `job_execution` | id, chapter/page/region scope, stage, status, retry_count, lease, input_hash |
| `job_dependency` | job_id, depends_on_job_id |
| `review_event` | id, entity_type, entity_id, actor, action, from/to state, timestamp |
| `approval` | id, chapter_id, approved_by, approved_at, manifest_hash |
| `publication` | id, approval_id, status, destination, remote_release_id, published_at |

## 6.3 Versioning strategy

- Append-only برای OCR, candidates, proposals و verification reports.
- `current_*` pointer جدا برای selected version.
- Manual draft یک revision append-only است؛ save-edit یک revision جدید می‌سازد و نسخه‌ی قبلی never overwritten.
- Cleaning masks و image versions هم immutable.
- Soft delete برای UI؛ no hard delete of audit history.
- idempotency: stage execution keyed on `(scope_id, stage, input_hash, model_config_hash)`.

## 6.4 Important indexes

- `page(chapter_id, page_index)`
- `dialogue_region(page_id, reading_order)`
- `ocr_result(region_id, created_at)`
- `candidate(region_id, type, created_at)`
- `job_execution(stage, status, available_at)`
- `source_alignment(english_region_id, status)`
- `story_memory(manga_id, chapter_id, status)`
- `glossary_term(manga_id, term, status)`
- `publication(chapter_id, status)`

---

# 7. APIهای داخلی و انتشار

## 7.1 Local API surfaces

نمونه‌ی contractهای اصلی:

```text
POST /v1/projects
POST /v1/projects/{project_id}/chapters/import
GET  /v1/chapters/{chapter_id}/pages
POST /v1/jobs/{job_id}/cancel
POST /v1/jobs/{job_id}/rerun
GET  /v1/jobs/{job_id}
GET  /v1/dialogues/{dialogue_id}
PUT  /v1/dialogues/{dialogue_id}/manual-draft
POST /v1/dialogues/{dialogue_id}/polish
POST /v1/dialogues/{dialogue_id}/polish/{proposal_id}/accept
POST /v1/dialogues/{dialogue_id}/approve
POST /v1/pages/{page_id}/masks
POST /v1/pages/{page_id}/clean/rerun
POST /v1/chapters/{chapter_id}/approve
POST /v1/chapters/{chapter_id}/publish
```

## 7.2 Publish API contract

1. Admin calls `POST /publish/releases` و `approval manifest` را ارسال می‌کند.
2. API یک signed object upload یا یک presigned bundle receipt می‌دهد.
3. Admin assets را uploads می‌کند.
4. API checksum و manifest را verify می‌کند.
5. Release status `PENDING_VALIDATION` می‌شود.
6. اتمام validation به `READY_TO_PUBLISH` و سپس `PUBLISHED` می‌رسد.
7. هر 404/409 توسط idempotency key قابل retry است.

Release manifest:

```json
{
  "release_id": "uuid",
  "manga_id": "uuid",
  "chapter_id": "uuid",
  "approval_hash": "sha256",
  "created_at": "ISO8601",
  "pages": [
    {
      "page_index": 1,
      "final_image": "sha256:...",
      "width": 1400,
      "height": 2000,
      "checksum": "sha256"
    }
  ]
}
```

---

# 8. طراحی موتور ترجمه

## 8.1 Structured response schema

هر candidate باید شامل موارد زیر باشد:

```json
{
  "candidate_id": "uuid",
  "candidate_type": "faithful|natural|localized",
  "source_english": "text",
  "source_japanese_optional": "text|null",
  "persian": "text",
  "semantic_notes": ["..."],
  "cultural_notes": ["..."],
  "character_voice_notes": ["..."],
  "uncertainties": ["..."],
  "confidence": {
    "semantic": 0.0,
    "fluency": 0.0,
    "voice": 0.0
  }
}
```

Schema validation الزامی است؛ output بدون valid JSON ذخیره نمی‌شود.

## 8.2 سه candidate مستقل

سه candidate در requests مجزا یا one request با independent completions ساخته شوند. هر درخواست باید:

- همان source original را بگیرد.
- prompt مخصوص type را بگیرد.
- context و glossary را بگیرد.
- مدل دیگری یا retry seed متفاوت نداشته باشد مگر برای benchmark.

نباید candidate 2 را rewrite candidate 1 یا candidate 3 را rewrite candidate 2 خواند.

### مقایسه و ترکیب دستی توسط ادمین — نیازمندی MVP

در رابط Local Admin برای هر دیالوگ، متن اصلی و چند ترجمه پیشنهادی هم‌زمان یا در پنل مقایسه‌ی قابل مشاهده نمایش داده شوند؛ هر پیشنهاد برچسب مدل/موتور و مرحله‌ی تولید داشته باشد. یک کادر ویرایش فارسی مستقل برای ترجمه‌ی ادمین وجود داشته باشد تا مترجم بتواند بخش‌هایی از پیشنهادهای مختلف را کپی و دستی ترکیب یا از ابتدا متن خود را وارد کند. مثال: «تو به او قول دادی، نه به من» و «تو قولش رو دادی، نه من» ممکن است به پیش‌نویس دستی «تو به اون قول دادی، نه به من» منتهی شوند؛ انتخاب و ترکیب با انسان است.

ذخیره‌ی draft یک revision جدید می‌سازد، پیشنهادها و نسخه‌های قبلی بدون تغییر می‌مانند، و خروجی فقط با تأیید صریح ادمین نهایی می‌شود. در صورت وجود، ترجمه اولیه، نسخه روان‌شده و گزارش بررسی معنا نیز کنار پیشنهادها قابل مشاهده باشند؛ نسخه روان‌شده candidate مستقل محسوب نمی‌شود. این قابلیت **برنامه‌ریزی‌شده است و هنوز پیاده‌سازی نشده**.

## 8.3 Manual polishing

هر attempt یک object immutable دارد:

- original manual draft snapshot
- polished proposal
- what_changed
- strengths
- weaknesses
- semantic_accuracy
- naturalness
- character_voice
- intent_change_risk
- English comparison
- Japanese comparison اگر alignment verified است

دستور UI:

1. `Accept polished proposal`
2. `Keep original draft`
3. `Edit proposal`
4. `Ask for another attempt`

هیچ action به‌جز explicit Accept یا Edit+Approve نباید manual draft را mutate کند.

## 8.4 Context selection

برای هر dialogue:

1. source text و region.
2. previous/next dialogue در reading order.
3. speaker و 1–2 relationships relevant.
4. glossary terms.
5. approved story facts فقط، نه speculative memory.
6. Japanese aligned text فقط اگر verified.
7. visual evidence محدود؛ page image فقط در cases ambiguity.

حداکثر 8–12K context برای ordinary dialogue و فقط در tasks پیچیده بیشتر باشد.

## 8.4.1 انتخاب Pipeline ترجمه پس از benchmark

**تصمیم فعلی تأییدشده توسط کاربر:** برنده‌ی آفلاین Qwen به‌تنهایی و برنده‌ی آنلاین اقتصادی/پیش‌فرض GPT-6 Luna با دستور ترجمه و خودبازبینی مستقیم در یک درخواست است. هیچ draft از Qwen به Luna داده نشود و هیچ مرحله‌ی اجباری polish یا مدل دوم وجود ندارد. مرجع ثابت تصمیم و prompt: [TRANSLATION_DECISION.md](reports/translation-benchmarks/translation-benchmarks.md).

| مرحله | مدل | مسئولیت |
|---|---|---|
| ترجمه مستقیم | مدل انتخاب‌شده از جدول زیر | ترجمه دقیق، طبیعی و متناسب با شخصیت از متن اصلی |
| پیشنهاد جایگزین (اختیاری) | مدل انتخاب‌شده توسط ادمین | ترجمه مستقل یا بررسی draft موجود به درخواست ادمین |
| تأیید | مترجم انسانی | مشاهده تمام نسخه‌ها، انتخاب یا ویرایش و تأیید نهایی |

هر مرحله از Context مرتبط و تأییدشده‌ی Story Memory، واژه‌نامه و دیالوگ‌های اطراف استفاده می‌کند. متن ژاپنی فقط در صورت alignment معتبر وارد بررسی شود. نسخه‌های میانی، گزارش و provenance به‌صورت immutable ذخیره شوند و هیچ پیشنهاد AI خودکار جایگزین draft دستی نشود. بررسی صحت معنایی معادل تأیید انسانی نیست.

پیاده‌سازی MVP به Provider Adapter، configuration مدل‌ها، درخواست ترجمه مستقیم و validation خروجی نیاز دارد. پیشنهادهای اختیاری مستقل و قابل rerun هستند. Multi-Agent و routing خودکار پیچیده فعلاً لازم نیست. سه candidate مستقل بخش 8.2 همچنان قابل استفاده‌اند.

| حالت | ترجمه مستقیم | مرحله‌ی دوم اجباری |
|---|---|---|
| Offline | Qwen3.6-35B-A3B UD-Q2_K_XL / PolyStrata P2 | ندارد |
| Economy / Online Default | GPT-6 Luna (`gpt-6-luna`) + prompt ترجمه و خودبازبینی | ندارد |
| Balanced | GPT-6.1 Terra (`gpt-6.1-terra`) | ندارد |
| Quality | GPT-6.2 Sol (`gpt-6.2-sol`) | ندارد |
| Custom | انتخاب کاربر | اختیاری، به درخواست ادمین |

این انتخاب بر اساس benchmark فعلی و تأیید کاربر است. بهینه‌سازی بیشتر Luna فعلاً به تعویق افتاده است. داوری انسانی و آزمایش Context واقعی چپتر همچنان باز هستند؛ نتیجه pilot به‌معنی اثبات کیفیت نهایی در تمام مانگاها نیست.

---

## 8.5 OCR architecture

OCR engine یک pipeline واحد نیست و مدل‌های English/Japanese نباید با assumptions مشترک انتخاب شوند.

```mermaid
flowchart LR
    Page[Page Image] --> Detect[Text Detection]
    Detect --> Seg[Text Segmentation / Mask]
    Seg --> Classify[Bubble / Narration / SFX]
    Classify --> Crop[Region Crops]
    Crop --> OCREn[English OCR Providers]
    Crop --> OCRJa[Japanese OCR Providers]
    OCREn --> Compare[Recognition Comparison]
    OCRJa --> Compare
    Compare --> Reading[Reading-order Detection]
    Reading --> Speaker[Optional Speaker Evidence]
    Speaker --> Review[Human Correction]
```

### OCR provider roles

| project/provider | role | license/action |
|---|---|---|
| Manga OCR | Japanese cropped-text recognition | Apache-2.0; recognition only, not bubble detection |
| EasyOCR | generic English/Japanese fallback | Apache-2.0; benchmark, especially stylized manga text |
| PaddleOCR / PP-OCR | detection/recognition with strong document pipeline | Apache-2.0; optional Windows/engine dependency benchmark |
| docTR | alternative English/Japanese document OCR | Apache-2.0; useful as comparison baseline |
| Cloud/Vision OCR | optional OCR assistant | API terms and data handling must be approved; never primary without benchmark |

هر provider یک adapter دارد و خروجی هر recognition یک `OCR_RESULT` immutable با provider/model/config/hash/uncertainty است. انتخاب engine از product routing جدا است و انسان می‌تواند alternate OCR را compare کند.

Speaker identification یک stage مستقل است؛ OCR text یا OCR confidence برای speaker attribution proof نیست.

# 9. Source Verification و Japanese alignment

## 9.1 Responsibilities

- Japanese OCR با manga OCR یا alternative benchmarked.
- bubble/region alignment صفحه.
- dialogue segment mapping.
- semantic compare English↔Japanese↔Persian.
- detect omission, addition, tone shift و cultural meaning loss.
- suggested Persian correction.

## 9.2 Status rules

Human verification و AI verification از هم جدا نگهداری می‌شوند:

| status | meaning |
|---|---|
| `AI_CHECK_PASSED` | AI source comparison موفق است، نه human approval |
| `ISSUE_DETECTED` | mismatch, omission, addition یا tone issue با evidence |
| `SOURCE_UNCERTAIN` | Japanese source، OCR یا page/segment alignment uncertain است |
| `JAPANESE_OCR_UNCERTAIN` | OCR glyph extraction یا confidence زیر معیار است |
| `SOURCE_ALIGNMENT_UNCERTAIN` | page یا segment mapping ambiguous است |
| `HUMAN_VERIFIED` | reviewer انسانی source alignment و semantic result را تأیید کرده |
| `JAPANESE_UNAVAILABLE` | Japanese source edition یا matching page موجود نیست |

هیچ AI status نباید به‌طور خودکار در `HUMAN_VERIFIED` تبدیل شود.

## 9.3 Alignment

مرحله 1: page matching با page index، text fingerprint و visual features.

مرحله 2: region matching با reading order و semantic similarity.

مرحله 3: Japanese-English semantic verification.

مرحله 4: suggested Persian correction.

اگر Japanese OCR uncertain باشد، text نباید به عنوان source definitive استفاده شود.

---

# 10. Story Memory و RAG

## 10.1 مدل‌های memory

- `confirmed_fact`
- `approved_summary`
- `temporary_character_state`
- `permanent_character_trait`
- `assumption`
- `disputed_fact`

هر memory record دارای `revealed_in_chapter`, `evidence`, `confirmed_by_admin`, `valid_from_chapter` و `valid_until_chapter` است.

## 10.1.1 MVP Story Memory

MVP نباید فقط Character DB داشته باشد؛ حداقل موارد زیر initial product هستند:

- character records و aliases
- speaking styles و formality
- relationship records
- approved translation glossary
- chapter summary
- current story state
- temporary emotional states
- permanent facts
- unresolved mysteries
- spoiler visibility

Advanced RAG، graph database و embedding-first retrieval در MVP الزامی نیستند.

## 10.2 Character and relationship

Character traits permanent از emotional/temporary state جدا هستند. مثلاً «خشمگین در این صحنه» نباید به permanent personality تبدیل شود.

Relationships:

- relationship type
- listener
- formality level
- temporary state
- evidence
- confirmed/assumption status

## 10.3 RAG

برای MVP از structured retrieval استفاده می‌شود:

- SQLite Full Text Search برای exact terminology و alias lookup
- relational filtering بر اساس chapter visibility
- optional chapter summary retrieval
- embeddings فقط زمانی که exact/relational retrieval کافی نباشد
- `sqlite-vss` یا `Qdrant` فقط بعد از evidence و measurement در فازهای بعدی

هیچ entire manga history به هر request فرستاده نمی‌شود. Retrieval قبل از انتخاب context باید spoiler filter کند:

```text
memory.revealed_in_chapter <= target_chapter
AND memory.valid_from_chapter <= target_chapter
AND (memory.valid_until_chapter IS NULL OR memory.valid_until_chapter >= target_chapter)
AND memory.status IN ('CONFIRMED', 'APPROVED')
```

مثلاً facts reveal شده در chapter 10 نباید هنگام ترجمه‌ی chapter 3 استفاده شوند.

انتخاب context MVP:

1. 10–20 memory records نزدیک به dialogue.
2. exact glossary matches.
3. speaker relation records.
4. adjacent dialogue.
5. chapter summary.

AI memory updates با status `PENDING_REVIEW` ذخیره می‌شوند؛ فقط Admin approval آنها را `CONFIRMED` می‌کند.

---

# 11. Image Processing و Cleaning

## 11.1 Source modes

Import باید source mode را صریح انتخاب کند؛ نسخه‌ی detection نباید به‌صورت خودکار برای modes متفاوت assume شود.

| mode | definition | required pipeline |
|---|---|---|
| **Flattened Image** | text و artwork در pixelهای یک image | detection → OCR → initial mask → refine → inpainting → Persian overlay |
| **Textless Raw Image** | artwork text-free است | cleaning stage skipped unless correction requested; verification only for stray marks |
| **Layered Source** | text/artwork separate layers; PSD or other editable source | layer inventory, safe layer extraction, text-layer classification, raster compositing and export test |

PSD support در MVP کامل ادعا نمی‌شود. باید first with read-only inspection و non-destructive text removal; libraries/libraries, font substitution و flattened export accuracy باید روی real samples test شوند. اگر layer semantics قابل‌اعتماد نباشد، fallback به Flattened mode است.

هر mode یک immutable original asset و checksum مستقل دارد. Textless raw نباید as no cleaning falsely publish; masks optional remain.

## 11.2 Text detection

Primary research:

- segmentation masks می‌توانند توسط detector یا custom OpenCV refined شوند.
- vertical/horizontal writing با reading order جدا.
- SFX نباید همیشه detected text برای cleaning یا translation باشد.

## 11.3 Mask

Mask format:

- immutable raster PNG
- edit log با brush/eraser operations
- approved mask pointer در image_version
- optional soft feather داخل approved mask

## 11.4 Inpainting

مسیر تأییدشده در benchmark تاریخ ۲۰۲۶-۱۲-۱۲:

1. روش اصلی **LaMa** است: mask از کادرهای متن + ۳px، سپس composite فقط داخل mask.
2. OpenCV Telea و Navier-Stokes فقط برای mask کوچک یا fallback سریع؛ روی پنل تیره لکه‌ی تار جا می‌گذارند.
3. mask پیش از inpainting بر اساس زبان فیلتر می‌شود (`--input-language en`). SFX ژاپنی روی صورت شخصیت باید دست‌نخورده بماند. این فیلتر در Phase 0 اجرا و چشمی بررسی شد: صفحه ۲ که پیش‌تر با LaMa سیاه شده بود، حالا دو حباب خالی و تمیز دارد و طرح شخصیت سالم است.
4. خروجی LaMa روی حباب و پنل تیره تمیز است؛ خط حباب و نقاشی اطراف mask تغییر نمی‌کند.
5. manga-specific wrappers همچنان فقط adapter آزمایشی هستند و diffusion برای whole page مجاز نیست.
6. اجرای GPU (۲۰۲۶-۱۲-۲۲): LaMa با `torch 2.11.0+cu128` روی GTX 1650 روی صفحه‌ی ۲ (تست) ‏۳.۶۵s استنتاج داشت، در برابر ۳۴.۶۸s روی CPU. با بارگذاری مدل ۴.۷s می‌شود. خروجی GPU با CPU حداکثر ۱ سطح اختلاف دارد.
7. صفحه‌های واقعی ۳ و ۷ (۲۰۲۶-۱۲-۲۲): با mask کادر+۳px همه‌ی متن‌های انگلیسی پاک شد (حذف جوهر ۰.۸۴۶ و ۰.۹۱۹) و ۰ پیکسل بیرون mask تغییر کرد. SFX ژاپنی (ダッ، イラ، ハハハ، ぐ، カッ) دست‌نخورده ماند. مشکل: کادر داخل حباب را سفید صاف می‌کند، خط حباب و گرادیان را می‌پوشاند و در حباب فلش صفحه ۳ (`WE'RE VERY SORRY!!!`) خروجی خراب شد.

بقیه‌ی کار پیش از production:

- detector و فیلتر SFX: هنوز detector مناسبی انتخاب نشده. فیلتر زبان باید از روی OCR یا کادر دستی بیاید.
- mask بر اساس پیکسل حروف (glyph mask): تا خط‌های حباب فلش و نقاشی (مثل هایلایت گوش) پاک نشوند و screentone و گرادیان داخل حباب بماند.
- محدودکردن patch ارسالی به LaMa تا خط نازک مرز mask حذف شود.
- adapter GPU داخل برنامه (فعلاً فقط helper خط فرمان `benchmarks/lama_inpaint.py --device` تست شده است).
- ارزیابی روی صفحه‌های بیشتر با SFX روی نقاشی و با متن انگلیسی روی grayscale.

## 11.5 Pixel preservation invariant

برای هر output:

```text
Q[z] = if approved_mask[z] == 1: inpaint_result[z]
       else: original[z]
```

`np.array_equal(output[~mask], original[~mask])` در unit test و runtime قبل از publish.

### محدودیت اطلاعات

هر آنچه توسط text پوشیده شده، از pixel-level source قابل‌بازسازی قطعی نیست. فقط استنتاج محتمل یا clean-up مجاز است و نواحی overlap face/artwork باید flag شوند.

---

# 12. Persian Typesetting و Editor

## 12.1 Rendering

Primary:

- Pango برای itemization, bidi, wrapping و font metrics.
- HarfBuzz shaping.
- Cairo bitmap output و outline/stroke.
- Pillow + libraqm برای validation یا fallback batch render.

## 12.2 Editor features

- Original/Cleaned/Final/Mask tabs
- region box and text box
- font family, size, line height, align
- text color و outline
- rotate/position/resize
- bubble fitting
- mixed Persian/English/number measurement
- line overflow validation
- zoom/pan
- undo/redo
- save/restore/compare

## 12.3 UI layout

```text
+------------------------------------------------------------------------------+
| Project / Chapter / Page Navigation                     Save | Approve | Publish|
+----------------------+-----------------------------------+-----------------------+
| Page thumbnails      | Canvas: Original / Cleaned / Final| Dialogue details       |
| + mask controls      |                                    | English source         |
|                      |   bubble regions                   | Japanese optional       |
|                      |   text overlays                    | [3 candidates tabs]     |
|                      |                                    | Manual / Polishing      |
|                      |                                    | Character / Glossary    |
|                      |                                    | Verification report     |
+----------------------+-----------------------------------+-----------------------+
| Job progress | issues | page status                                          |
+------------------------------------------------------------------------------+
```

## 12.4 Overflow rules

- text must fit 95% bubble area
- if overflow, line-break algorithm یا font-size reduction
- minimum font size configurable
- Persian/Arabic glyph shaping final hash
- mixed Latin text LTR segment داخل RTL line.

---

# 13. Job Queue و پردازش مرحله‌ای

## Stage graph

```mermaid
flowchart LR
    IMPORT --> INTEGRITY
    INTEGRITY --> DETECT
    DETECT --> OCR
    DETECT --> CLEAN_PREVIEW
    OCR --> SOURCE_ALIGN
    OCR --> CONTEXT
    SOURCE_ALIGN --> VERIFY
    CONTEXT --> TRANSLATE
    VERIFY --> TRANSLATE
    TRANSLATE --> QC
    CLEAN_PREVIEW --> CLEAN
    CLEAN --> TYPESET
    TYPESET --> QC
    QC --> REVIEW
    REVIEW --> APPROVAL
    APPROVAL --> PUBLISH
```

## Job semantics

هر job:

- stage
- scope
- attempt
- status
- input_hash
- model_config_hash
- lease_owner/lease_until
- retry_count
- error_code
- result asset/provenance

MVP worker:

- SQLite table با lease/heartbeat
- bounded worker concurrency
- FastAPI HTTP thread pool برای AI calls یا GPU calls استفاده نمی‌کند
- GPU stages در isolated process اجرا می‌شوند و worker یک GPU job هم‌زمان دارد
- multiple processes از SQLite row leasing با lease_owner/lease_until و heartbeat هماهنگ می‌شوند
- CPU OCR/Cleaning configurable concurrency
- cancellation flag
- `SELECT ... WHERE status...` lease pattern
- crash recovery با lease expiry

به دلیل SQLite concurrency، هر job lease در transaction کوتاه گرفته می‌شود، WAL فعال است و worker به‌جای long-lived connection از row lock کوتاه استفاده می‌کند. هر stage یک dedupe key و idempotent result write دارد.

Retries برای transient provider/network/job errors؛ no retry برای schema invalid بدون changed input؛ invalid job به `requires_manual_review`.

---

# 14. ارزیابی مدل‌ها و Local AI

## 14.1 Local Qwen3.6-35B-A3B Deployment and Benchmark Strategy

### Architecture

مدل موثقی برای local provider است و باید هم‌معنی‌دار پشت interface مشترک `LOCAL_LLM` قرار گیرد:

```text
Task Service
  -> provider route (local-qwen | local-small | economy-cloud | premium-cloud)
  -> llama-server / PolyStrata OpenAI-compatible API
  -> JSON schema validator
  -> provenance/audit store
```

پیشنهاد deployment فعلی:

- llama.cpp build با CUDA برای primary Windows.
- `llama-server`
- `-c` با 8192 یا 32768 برای benchmark، نه preselected 32K in production.
- `-ngl` با GPU layers آزمایش شود؛ مدل 35B quantized weightها stream از RAM می‌گیرد.
- MTP flags: repository instructions فعلی `--spec-type draft-mtp --spec-draft-n-max 2` و `-np 1` را پیشنهاد می‌کنند.
- `-np > 1` و `--mmproj` در MTP mode ترکیب فعلی توسط upstream documentation تأیید نشده است؛ release/build local باید smoke-test شود.

**PolyStrata:** [مخزن بالادستی](https://github.com/simplexai-labs/PolyStrata). نصب و benchmark اولیه روی سیستم تأیید شده‌اند؛ نتایج و محدودیت‌ها در P0.1 ثبت شده است. مقایسه‌ی تکمیلی روی GGUF/quantization، prompt و context یکسان (4K/8K/16K/32K) شامل prefill و generation tok/s، تأخیر، peak RAM/VRAM، پایداری، JSON و کیفیت ترجمه ادامه یابد. سازگاری endpoint با adapter محصول و fallback نیز هنگام پیاده‌سازی بررسی شود.

**تصمیم ثبت‌شده پس از benchmark و تأیید کاربر (2026-12-23):**

| کاربرد | موتور و تنظیمات انتخاب‌شده |
|---|---|
| پیش‌فرض ترجمه | PolyStrata؛ `Qwen3.6-35B-A3B-UD-Q2_K_XL`؛ context `8192`؛ `tail-skip 0`؛ MTP روشن؛ Thinking خاموش |
| پردازش Context طولانی | llama.cpp؛ همان مدل؛ `GPU layers = 5`؛ MTP روشن |

این تصمیم تنظیمات هدف برای پیاده‌سازی آینده است؛ تغییر config نصب‌شده و routing خودکار هنوز انجام نشده‌اند. مزیت Context طولانی در benchmark محدود اندازه‌گیری شده است؛ timeoutهای 16K/32K، ارزیابی انسانی و سایر تنظیمات باز هستند. اندازه Context طولانی و آستانه جابه‌جایی موتور باید پس از اندازه‌گیری و با انتخاب کاربر تعیین شوند، نه بر اساس فرض ثابت.

### Measured baseline

نتیجه‌ی موجود کاربر—12 tokens/s در context 32K، 13.5GB reported memory، 10.8GB system RAM، 2.33GB GPU VRAM و UD-Q2_K_XL—measured است. این baseline برای 4GB VRAM و 16GB RAM معتبر نیست مگر با benchmark مشابه و release همان llama.cpp.

### Parameter and memory concepts

| term | meaning |
|---|---|
| total parameters | تعداد کل weights در architecture؛ در این مدل official card حدود 35B |
| active parameters | MoE active per-token؛ official card حدود 3B |
| quantized weight size | size واقعی GGUF بر اساس 2-bit یا 4-bit |
| system RAM | weights، mmap، KV cache و runtime portions که GPU پوشش نمی‌دهد |
| GPU VRAM | weights/layers offloaded، context و runtime buffers |
| offloading | انتقال subset layers به GPU؛ بقیه روی CPU/system RAM اجرا می‌شوند |
| KV cache | حافظه‌ی context؛ رشد می‌کند و با context length/precision/batch افزایش می‌یابد |
| MTP | trained multi-token prediction head / speculative draft method |
| speculative decode | acceptance/rejection of multiple draft tokens؛ سرعت بستگی به acceptance و hardware دارد |

MTP itself automatically 1.5–2x را تضمین نمی‌کند. باید MTP off/on، draft N 1/2/4، context 4K/16K/32K، batch 1/4 و GPU layers را در fixed benchmark مقایسه کرد.

### Multimodal caveat

official model card این model را vision encoder دارا و repository آن را image-text-to-text معرفی می‌کند؛ اما loading یک text-only GGUF یا llama.cpp text server به‌طور خودکار vision capability را فعال نمی‌کند. برای page crop یا image understanding باید `mmproj`/multimodal GGUF pair و `llama-mtmd-cli`/equivalent server path verify شوند. تا verification موفق نشود، text-only provider است.

### Task routing hypothesis

| task | initial route | fallback/escalation |
|---|---|---|
| character and relationship analysis | Qwen local | premium cloud برای ambiguous evidence |
| chapter summary | Qwen local | smaller local if latency unacceptable |
| Story Memory update | Qwen local as candidate only | human approval mandatory |
| glossary suggestions | smaller local/Qwen local | human approved glossary |
| translation candidates | benchmark-driven local vs economical cloud | premium cloud for difficult chapters |
| manual polishing | benchmark-driven Persian local or cloud | stronger cloud when quality requires it |
| quality analysis | GPT-6 Luna as initial semantic checker | Terra/Sol when needed; human review always |
| English-Japanese comparison | premium cloud | local benchmark only with aligned sources |
| structured JSON | Qwen local after schema benchmark | economical cloud/premium on validator failure |
| OCR correction/dialogue interpretation | local text model; OCR engine remains separate | human correction |

Routing انتخاب قطعی نیست؛ با fixed benchmark result باید adapter policy تغییر کند.

## 14.2 Provider comparison

| Provider/model | Official status on 2026-12-08 | Strengths | Risks/unknown |
|---|---|---|---|
| Qwen3.6-35B-A3B-MTP-GGUF UD-Q2_K_XL | Hugging Face official repository; 35B total/3B active official; local MTP instructions from repository | available local, no API cost, 12 tok/s measured baseline, hybrid CPU/GPU | license/commercial terms must be checked for selected repository; local Persian benchmark missing |
| DeepSeek Flash / V4.1 | Official DeepSeek docs: exact names and JSON/1M context | economical; vision و JSON capabilities according docs | Persian manga quality measured, not assumed |
| DeepSeek V4 Pro | 1M context; no vision; high throughput | candidate for difficult translation, Japanese verification | more expensive than flash |
| Claude Sonnet 5.5 | Official Anthropic page, $2/$10, cache/batch | strong structured output/prompt caching; likely benchmark candidate | Persian quality and Japanese verification must be benchmarked |
| GPT-6.2 Sol | Official OpenAI current pricing; $2/$10 standard | strong candidate for quality and structured output | exact availability/account dependent |
| Gemini 4 models | Official Google pricing | alternate provider, context caching and batch | Persian quality and service availability benchmark |
| TranslateGemma / local 4B–12B | Ollama library | local fallback and testing | 4GB GPU can be constrained; quality not production-grade by assumption |

مدل‌های user شامل `GPT-6.2 Sol` و `Claude Sonnet 5.5` در official docs یافت شدند. DeepSeek exact alias فعلی `deepseek-flash` است.

## 14.3 Routing recommendation

- **OpenAI (اولویت فعلی):** GPT-6 Luna برای ترجمه اقتصادی و بررسی معنا؛ GPT-6.1 Terra برای حد میانی؛ GPT-6.2 Sol برای مقایسه کیفیت. GPT-6.3 Astra فقط در صورت نیاز و بودجه.
- **Local:** Qwen3.6-35B-A3B UD-Q2_K_XL با PolyStrata/llama.cpp به عنوان نامزد ترجمه اولیه، Story Memory و خلاصه‌سازی؛ با همان معیارها و داده‌های مدل‌های پولی ارزیابی شود.
- **رایگان و تخصصی فارسی:** تحقیق نسخه‌های جدید Hugging Face و مدل‌های TranslateGemma، Gemma، Aya Expanse، NLLB-200، MADLAD-400، PersianMind و Dorna؛ همچنین مدل‌های رایگان OpenRouter و Hugging Face. پشتیبانی فارسی، مجوز وزن‌ها، قابلیت اجرا، محدودیت سهمیه/API و کیفیت واقعی پیش از انتخاب بررسی شوند.
- **Alternatives:** DeepSeek، Claude و Gemini در صورت دسترسی بعدی؛ فعلاً وابستگی به خرید API دیگر لازم نیست.

این recommendation production final نیست؛ final winner فقط از benchmark manual dataset انتخاب می‌شود.

## 14.4 Local model sizing

| hardware | recommendation |
|---|---|
| GTX 1650 4GB / 16GB RAM | Qwen3.6 UD-Q2_K_XL is available and measured at 12 tok/s with 32K context; benchmark must determine MTP/offload settings; Manga OCR and inpainting sequential; cloud fallback |
| RTX 3050 6GB | 7B–12B Q4/Q5 with GPU; benchmark memory pressure |
| API | production quality always available from provider abstraction |

## 14.5 VRAM-aware policy

- unload OCR before LLM
- unload LLM before LaMa
- process one GPU job at a time
- default batch size 1
- CPU fallback for OCR/LLM
- if VRAM estimate exceeds budget, route provider or remote worker

## 14.6 Fixed benchmark strategy

یک fixed set از manga dialogue برای همه‌ی providerها استفاده می‌شود؛ هیچ model با prompt/version متفاوت یا subset متفاوت ارزیابی نمی‌شود.

مجموعه‌ی ثابت 50–100 دیالوگ (ترجیحاً 100، با داده‌ی واقعی مجاز و ترجمه مرجع انسانی) تهیه شود. هر مدل در ترجمه مستقیم، ترجمه همراه Context و روان‌سازی مستقل بررسی شود. Pipeline چندمرحله‌ای با همان نمونه‌ها و Context مقایسه شود؛ نام مدل هنگام امتیازدهی پنهان باشد و در صورت امکان دو مترجم فارسی داوری کنند. وزن کیفیت: دقت مفهوم 35٪، روانی فارسی 25٪، لحن شخصیت 20٪، درک Context 15٪ و تناسب با حباب 5٪. علاوه بر امتیاز، هزینه‌ی واقعی (شامل reasoning/retry)، latency، JSON validity، RAM/VRAM و زمان اصلاح انسانی ثبت شوند.

**روانی گفت‌وگو:** صحت معنایی به‌تنهایی کافی نیست. Prompt جدید باید فارسی طبیعی و در صورت تناسب با شخصیت محاوره‌ای بخواهد، بدون تغییر معنی، لحن یا روابط؛ رسمی‌بودن برای شخصیت رسمی همچنان مجاز است. مثلاً «تو به اون قول دادی، نه به من» می‌تواند از «تو به او قول دادی، نه به من» در گفت‌وگوی محاوره‌ای طبیعی‌تر باشد؛ «نه من» بسته به بافت ممکن است مبهم شود. امتیاز روانی و دقت جداگانه ثبت شوند و در روان‌سازی، حذف، اضافه یا تغییر معنا مشخصاً ارزیابی شود.

پرسنل/دسته‌ها:

- ordinary, idioms, sarcasm, emotion, ambiguity
- character-specific voice and honorific/formality
- cultural references
- mixed English/Persian/numbers
- Japanese-English mismatches
- OCR-corrected and OCR-uncertain source samples

Scoring:

| metric | method |
|---|---|
| semantic fidelity | 0–3 human rubric |
| natural Persian | 0–3 human rubric |
| character voice | 0–3 human rubric |
| context understanding | 0–3 human rubric |
| Japanese discrepancy detection | issue recall/precision |
| JSON validity | machine + rerun |
| latency | p50/p95 |
| throughput | local tok/s and cloud end-to-end |
| cost | actual provider usage |
| human correction rate | edit distance/time |

---

# 15. امنیت، Reliability و Deployment

## 15.1 Local security

- تصمیم کاربر: خود Hikawa Manga Admin فقط روی رایانه محلی اجرا می‌شود و قرار نیست روی هاست یا سرور عمومی deploy شود. انتشار محتوای تأییدشده در وب‌سایت عمومی مستقل از اجرای Admin است. گزارش‌ها و خروجی‌های benchmark پروژه برای مستندسازی و مقایسه در Git نگهداری شوند؛ کلیدها و داده‌های محرمانه وارد Git نشوند.
- FastAPI only loopback.
- admin auth local-first.
- API keys in Windows Credential Manager یا encrypted store با DPAPI.
- key در frontend or `.env` repo نیست.
- CORS محدود به local origin.
- CSRF protection where state-changing cookie auth exists.

## 15.2 Publishing security

- publish endpoint requires admin approval + second MFA optional.
- short-lived signed upload URLs.
- public API read-only.
- server validates hash/manifest.
- release promotion by explicit action.
- object storage private; CDN signed/whitelisted if needed.

## 15.3 Backup

- SQLite online backup + WAL checkpoint.
- asset store incremental backup.
- `backup_manifest.json` شامل project metadata و SHA-256.
- restore test monthly.
- migration با Alembic and reversible migration script.

## 15.4 Crash recovery

- all stage artifacts written atomically.
- job leases expire.
- result checksum verify.
- original page never overwritten.
- partial upload resumable.

---

# 16. QA و معیارهای پذیرش

## 16.1 Benchmark dataset

ابتدا 100–300 dialogue segments ساختگی/permission-safe، سپس real licensed samples اضافه شوند:

- ordinary conversation
- sarcasm
- idioms
- emotional scenes
- character-specific voice
- cultural references
- ambiguous dialogue
- English/Japanese discrepancies
- short and long lines
- vertical/horizontal Japanese OCR

هر sample دارای gold Persian manual translation، English source، optional Japanese, character, relationship و issue category باشد.

## 16.2 Metrics

| component | acceptance target |
|---|---|
| OCR Japanese char accuracy | 98% on clean regions; 95% on difficult set |
| OCR Japanese CER | ≤2% clean; ≤5% difficult |
| dialogue region detection | ≥95% recall; ≤10% false merge |
| reading order | ≥95% exact on test chapters |
| source page alignment | 100% manual on difficult set or `uncertain` |
| source segment alignment | ≥95% exact or uncertain |
| translation semantic | ≥90% judged acceptable by 2 reviewers |
| Persian fluency | ≥90% acceptable |
| character voice | ≥85% acceptable |
| line overflow | 0 in final approved pages |
| pixel preservation | 100% outside approved mask |
| duplicate rerun | no duplicate final artifact |
| publish integrity | 100% checksum match |

از مدل confidence به‌عنوان proof of correctness استفاده نشود.

## 16.3 Human QA rubric

هر candidate 0–3 امتیاز می‌گیرد:

- semantics
- fluency
- character voice
- cultural preservation
- clarity
- Japanese discrepancy handling

هر segment حداقل یک reviewer با Japanese available؛ risky cases دو reviewer.

---

# 17. ارزیابی پروژه‌های Open Source

## 17.1 BallonsTranslator

Repository: https://github.com/dmMaze/BallonsTranslator

- active 2026
- Python deep-learning assisted manga translation tool
- features include detection, OCR, cleaning, editing
- license را before reuse verify
- use: reference/modules for detection typesetting patterns
- not use: monolithic UI and orchestration to replace core product

## 17.2 Manga OCR

Repository: https://github.com/kha-white/manga-ocr

- Japanese OCR، Apache-2.0
- مناسب crop/region OCR، نه bubble detection alone
- use as model adapter + benchmark baseline
- require region classification and uncertain OCR state

## 17.3 Manga Image Translator

Repository: https://github.com/zyddnys/manga-image-translator

- end-to-end translation but licensing/completeness should be checked per file
- use as reference for pipelines and options
- not as wholesale implementation

## 17.4 LaMa

Repository: https://github.com/advimman/lama

- Apache-2.0
- strong large-mask inpainting
- use via GPU-serial worker adapter
- benchmark manga texture quality
- mandatory pixel compositing outside mask in our code

## 17.5 KŌMA Studio

Repository/project availability باید دقیق‌تر verify شود. بدون verified URL نباید dependency فرض شود. Use only after license/repository activity confirmed.

## 17.6 OCR and licensing review

| project | license | integration action |
|---|---|---|
| EasyOCR | Apache-2.0 | adapter-based benchmark; no wholesale UI coupling |
| PaddleOCR / PP-OCR | Apache-2.0 | evaluate Windows dependencies and model weights separately |
| docTR | Apache-2.0 | alternative document OCR provider; benchmark manga crops |
| Manga OCR | Apache-2.0 | recognition-only adapter |
| LaMa | Apache-2.0 | model weights/license and training dependencies require separate review |

هر OSS recommendation باید:

1. repository license at exact pinned commit
2. model weight license
3. dependencies license tree
4. commercial usage conditions
5. repository activity and maintained release
6. adapter boundary and no GPL propagation assumptions

---

# 18. Roadmap توسعه

هر فاز شامل goal، features، tech، dependencies، tasks، deliverables، testing، acceptance، risks و not-yet-implemented است.

## Build-vs-reuse summary

| phase | complexity | custom-built | reuse/adapt |
|---|---|---|---|
| P0 Research | medium/high | fixed benchmark harness and rubric | OCR, Pango, LaMa, provider SDKs |
| P1 Import/Foundation | medium | project/domain model, asset store | FastAPI, SQLite, SQLAlchemy |
| P2 OCR/Detection | high | OCR result schema, region/rerun workflow | detector/OCR providers |
| P3 Translation | high | provider gateway, schema, audit | SDK/OpenAI-compatible APIs |
| P4 Polishing | medium/high | revision and approval workflow | cloud/local text models |
| P5 Story Memory | medium/high | facts, spoiler visibility, review | SQLite FTS |
| P6 Cleaning | high | mask/version/pixel invariant | OpenCV/LaMa |
| P7 Typesetting | high | bubble fit and layout validation | Pango/HarfBuzz/Cairo |
| P8 Review Editor | high | canvas/domain UX and undo/redo | React-Konva |
| P9 QC | medium | invariant and acceptance rules | provider-independent checks |
| P10 Japanese Verification | high | alignment/status/evidence model | Japanese OCR |
| P11 Publishing | medium/high | signed release/manifest workflow | object storage/CDN |
| P12 Public Website | medium | reader/SEO integration | Next.js/PostgreSQL |
| P13 Advanced | high | remote scheduling/Korean providers | queue/vectorDB integrations |

## Phase 0: Research, data and proof-of-concept

**Goal:** انکار ریسک‌های core قبل از coding production.

**Progress snapshot (2026-12-22، شامل نتایج قبلی):**

| آزمایش | نتیجه‌ی فعلی | محدودیت |
|---|---|---|
| Local Qwen3.6 UD-Q2_K_XL | smoke با JSON معتبر؛ CPU/MTP حدود 8.2 completion tokens/s | فقط 1 synthetic dialogue در مقایسه‌ی strategyها؛ امتیاز انسانی انجام نشده |
| One call vs three calls | هر دو strategy برای 1 رکورد schema-valid؛ 111.4s در برابر 78.2s | نتیجه برای انتخاب provider کافی نیست؛ خروجی‌ها حجم متفاوت دارند |
| English/Japanese OCR | docTR انگلیسی: 170/200 exact، CER برابر 0.0587 و WER برابر 0.0939؛ EasyOCR انگلیسی: 58/200 exact، CER برابر 0.0505 و WER برابر 0.2214؛ EasyOCR ژاپنی: 40/75 exact و CER برابر 0.0838؛ Manga OCR ژاپنی: 8/75 exact و CER برابر 0.4169 | CPU؛ 40 متن پایه‌ی انگلیسی و 15 متن ژاپنی با 5 variant؛ تک‌خطی/افقی و synthetic، نتیجه برای انتخاب production کافی نیست. docTR روی ژاپنی ارزیابی نشد؛ PaddleOCR به‌علت Windows Application Control هنگام import اجرا نشد |
| Page regions / reading order | 55 region روی 10 صفحه‌ی synthetic؛ grouping مکانی EasyOCR: precision 0.9643، recall 0.9818، F1 0.9730؛ English 40/40 و Japanese 14/15؛ reading order دقیق 2/10 (pairwise 0.78). Grouping متکی به bubble components: F1 برابر 0.9818 و order دقیق 9/10 (pairwise 1.0) | هر دو نتیجه synthetic هستند؛ روش دوم از bubbleهای high-contrast کمک می‌گیرد و upper-bound مقایسه است، نه detector مستقل. reading mode از annotation می‌آید؛ صفحه‌ی واقعی، SFX، panel segmentation و تشخیص خودکار جهت هنوز ارزیابی نشده‌اند |
| Cleaning (English-only mask + LaMa) | اجرای ۲۰۲۶-۱۲-۱۲ و ۲۰۲۶-۱۲-۲۲ با `--input-language en` روی صفحه‌ی ۲ و صفحه‌های واقعی ۳ و ۷ از `Manga-test-dep`. ناحیه‌های انگلیسی پاک شدند و SFX ژاپنی دست‌نخورده ماند. همه‌ی اجراها **۰ پیکسل خارج mask** را تغییر دادند (خام و بعد از ترکیب). LaMa روی GPU (GTX 1650، `torch 2.11.0+cu128`): روی صفحه‌ی ۲ (تست) ‏۳.۶۵s استنتاج در برابر ۳۴.۶۸s روی CPU؛ خروجی GPU با CPU حداکثر ۱ سطح اختلاف دارد. صفحه‌های ۳ و ۷ با mask کادر+۳px: حذف جوهر ۰.۸۴۶ و ۰.۹۱۹. خروجی‌ها در `reports/cleaning-real-pages*` | mask کادر+۳px داخل حباب سفید صاف می‌سازد، خط حباب و گرادیان را می‌پوشاند و در حباب فلش صفحه ۳ (`WE'RE VERY SORRY!!!`) خروجی خراب شد. صفحه‌ی ۲ فقط چشمی بررسی شد. ارزیابی فقط با معیار حذف جوهر است؛ امتیاز انسانی برای صفحه‌های ۳ و ۷ انجام نشده |
| Persian shaping | wheel رسمی Pillow 13 با اضافه‌کردن `fribidi.dll` نسخه 1.0.18 (از پکیج MSYS2) به PATH فعال شد؛ RAQM در `image-poc` متن فارسی را چسبیده و با ترتیب RTL درست رندر کرد (9015 پیکسل با basic تفاوت داشت). `bubble-fit` روی ۱۵ متن دیتاست × ۱۰ حباب annotate شده: هر ۱۵۰ جفت جا شدند، کمترین اندازه ۲۱px و میانه ۴۵.۵px؛ ۴۶ مورد به سقف ۶۴px رسیدند و هیچ موردی زیر ۱۸px نبود | جفت‌شدن مصنوعی است (هر جمله در هر حباب) و شکل گرد حباب نادیده گرفته می‌شود؛ Pango و `pango-view` با Smart App Control ویندوز مسدود می‌شوند (`WinError 4551` روی `libpango-1.0-0.dll`) و استثنای تک‌فایل ندارند؛ مقایسه در WSL Ubuntu 26.04 اجرا شد (pango-view 1.57.0، Pillow 13.0.0 با RAQM، Vazirmatn، اندازه ۳۴px): جعبه‌ی مرکب Pango ‏۶۵۹×۳۶ و RAQM ‏۶۵۵×۳۶، ارتفاع برابر، اختلاف پهنا ۴px (۰.۶٪) و `aligned_diff_ratio` ‏۰.۱۹۸۵ (تفاوت‌های ضدلبه و hinting هم در آن حساب می‌شوند)؛ mixed text اندازه‌گیری نشده |

OCR packages در optional extra نصب شده‌اند: EasyOCR 1.7.2 و Manga OCR 0.1.16 با PyTorch CPU؛ مدل ژاپنی حدود 424 MiB در cache دارد. دیتاست فعلی 15 گفت‌وگوی ترجمه و 55 متن پایه‌ی OCR (40 انگلیسی، 15 ژاپنی) دارد که با پنج حالت تصویری به 275 crop تبدیل شده‌اند. اجرای baseline شامل 350 inference و مقایسه‌ی EasyOCR/docTR/Manga OCR شامل 550 inference بوده است. مجموعه‌ی گسترش‌یافته شامل نشانه‌گذاری و قالب‌های متنی متنوع‌تری است، اما همچنان synthetic است؛ نتایج OCR تک‌خطی/افقی و نتایج ناحیه‌ی صفحه‌ی فعلی برای انتخاب production یا go/no-go کافی نیستند. دو صفحه‌ی `Manga-test-dep` جداگانه فقط برای مشاهده‌ی کیفی بررسی شده‌اند و ground truth ندارند؛ در dataset یا امتیاز رسمی وارد نشده‌اند. گزارش OCR در `benchmarks/OCR_BENCHMARK_RESULTS.md` و گزارش region/order در `reports/region-benchmark.json`.

**Features:**
- synthetic dataset
- OCR benchmark
- Pango rendering benchmark
- cleaning pixel invariant
- language-filtered cleaning mask (English regions only, Japanese SFX kept)
- provider smoke tests

**وضعیت جدید Pango:** خطای Application Control در جدول مربوط به اجرای قبلی است. Smart App Control در بازبینی 2026-12-22 خاموش بود؛ اجرای مجدد Native هنوز انجام نشده است. RAQM مسیر قابل استفاده‌ی تأییدشده باقی می‌ماند.

**Technologies:** Python, OpenCV, Pango, Manga OCR, FastAPI

**Dependencies:** hardware inventory, fonts, sample pages

**Tasks:**
- dataset 100–300 synthetic/permission-safe regions with fixed gold translations
- English OCR benchmark: EasyOCR, PaddleOCR/PP-OCR, docTR and generic vision fallback
- Japanese OCR benchmark: Manga OCR vs PaddleOCR/EasyOCR/docTR alternatives
- text detection benchmark: synthetic EasyOCR line-detection and reading-order harness completed; a real-page text detector and a reliable sound-effect filter are still pending
- Pango vs Pillow/libraqm output
- LaMa vs OpenCV mask benchmark and pixel-preservation test
- LaMa GPU run: done on the GTX 1650 — 3.65s inference on the test page against 34.68s on CPU, same output (max difference 1 level)
- glyph-level mask (text pixels, not the full box) and limited inpaint patch — not built yet; the mask must skip bubble strokes and artwork and keep bubble gradients
- calculate one-call vs three-call cost for 100/1000/10000 segments
- determine latency, tokens/s, JSON validity and human correction rate
- human rating of Persian candidates on fixed dialogues — before a production model is picked

**Milestones (شناسه‌ها ثابت‌اند، ترتیب اجرا بر اساس وابستگی و اولویت زیر است):**

**قدم بعدی — ارزیابی کیفیت و روانی ترجمه:** نخست prompt روشن برای فارسی طبیعی و محاوره‌ای متناسب با شخصیت تهیه شود و همان 30 دیالوگ با Qwen روی PolyStrata مجدداً ترجمه شوند؛ تست سرعت و انتخاب موتور P0.1 نیازی به تکرار ندارد. سپس P0.4 و یک مقایسه آزمایشی محدود از P0.6 انجام شود: دسترسی مدل‌های OpenAI و سقف هزینه مورد تأیید کاربر بررسی شود؛ Luna، Terra و Sol در صورت دسترسی با همان دیالوگ‌ها، prompt/Context و تنظیمات تا حد امکان معادل Qwen جدید مقایسه شوند و هر تفاوت فنی ثبت شود. روان‌سازی به‌صورت آزمایش جداگانه با ترجمه مستقیم مقایسه و تغییر معنا گزارش شود. خروجی، JSON validity، latency و هزینه واقعی هر مدل ثبت و ترجمه‌ها بدون نام مدل برای داوری انسانی ارائه شوند؛ مرجع‌های مصنوعی فعلی قطعی نیستند. هیچ پرداخت یا درخواست API پیش از تعیین بودجه و تأیید کاربر انجام نشود و کلید در کد یا گزارش نیاید. این مقایسه صرفاً pilot است، نه انتخاب نهایی.

سپس P0.5 برای 50–100 دیالوگ متنوع و مرجع انسانی، P0.3 برای تحقیق مدل‌های رایگان و فارسی و اجرای کامل P0.6 روی مجموعه‌ی ثابت مشترک انجام شوند؛ P0.7 فقط پس از baseline کیفیت و هزینه آغاز شود. P0.2 و آزمایش‌های تصویر مستقل‌اند و بعد از pilot یا به‌موازات آن قابل انجام‌اند؛ شماره milestone نشان‌دهنده ترتیب الزامی اجرا نیست.

**پیشرفت ارزیابی روانی محلی:** همان 30 دیالوگ با PolyStrata P2 و prompt جدید و همچنین روان‌سازی جداگانه draft اولیه اجرا شدند؛ هر دو 30/30 JSON معتبر. میانه زمان مستقیم جدید 7.80s، روان‌سازی 7.54s و مجموع دو مرحله 12.65s در برابر baseline 4.98s. prompt جدید برخی دیالوگ‌ها را طبیعی‌تر کرد ولی حذف و تغییر معنی هم داشت؛ روان‌سازی همان Qwen در 20/30 مورد متن را تغییر نداد و یک خطای جدید معنی (syn-029) ایجاد کرد. بنابراین نسخه‌ها مستقل به ادمین ارائه شوند؛ هیچ روش برنده قطعی نیست و داوری انسانی باقی است. گزارش `reports/translation-benchmarks/qwen-natural-benchmark/SUMMARY.md` و داده خام در `reports/translation-benchmarks/qwen-natural-benchmark/` و `reports/translation-benchmarks/qwen-polish-benchmark/`. به درخواست کاربر فعلاً API پولی اجرا نشود؛ P0.3 (مدل‌های رایگان و تخصصی فارسی) می‌تواند قبل از pilot پولی انجام شود.

**پیشرفت P0.3:** Gemma Persian 4B و TranslateGemma 4B (هر دو Q4_K_M) روی 10 دیالوگ دشوار با llama.cpp و context 2048 آزمایش شدند. مدل اول در ترجمه مستقیم و روان‌سازی به‌ترتیب میانه 1.52s و 1.53s داشت؛ مدل دوم با قالب بومی en→fa-IR میانه 0.922s. مصرف VRAM کل کارت حدود 3.1GB بود. هر دو مدل خطاهای جدی حفظ معنی داشتند و فعلاً اجرای کامل 30 نمونه برای آن‌ها به تعویق افتاد. گزارش‌های `reports/translation-benchmarks/persian-models/` و اسکریپت `benchmarks/persian_model_benchmark.py`. ادامه دانلودها (ابتدا Dorna 2 8B، حجم 4.92GB) پس از تأیید تمدید بسته اینترنت کاربر؛ گزینه‌های کوچک‌تر T5 و Llama EN-FA نیز باقی‌اند. API پولی استفاده نشده است.

**نتیجه Dorna 2:** نسخه 8B Q4_K_M imatrix که کاربر با IDM دانلود کرد، با 18 لایه GPU و context 2048 روی همان 10 نمونه آزمایش شد؛ ترجمه و روان‌سازی هر دو 10/10 JSON معتبر، میانه 6.55s و 6.88s، بیشینه VRAM کل کارت 3503MiB. افزودن جمله‌های بی‌منبع، تغییر معنی و فارسی نامأنوس در هر دو روش مشاهده شد؛ اجرای کامل 30 نمونه فعلاً به تعویق افتاد. گزارش `reports/translation-benchmarks/persian-models/dorna2/pilot/SUMMARY.md`. گزینه‌های بعدی Persian T5 Formal2Informal (~0.99GB) و Llama EN-FA Translator (~1.32GB) پس از تأیید بسته اینترنت هستند.

**آزمایش کامل زنجیره محلی:** Qwen P2 ابتدا 30 draft تازه تولید کرد و بسته شد؛ سپس Gemma Persian، TranslateGemma (آزمایش بومی فارسی→فارسی بدون متن انگلیسی) و Dorna 2 هرکدام مستقل همان draftها را پردازش کردند و بسته شدند. 120/120 خروجی کامل، زمان کل 410s؛ میانه زمان پردازش هر دیالوگ در زنجیره‌ها به‌ترتیب 5.117s، 4.4445s و 9.844s (بدون بارگذاری مدل)، Qwen مستقیم 3.578s. هر سه روان‌ساز خطاهای معنایی جدید ایجاد کردند؛ Gemma Persian برای پیشنهاد اختیاری گاهی مفید بود اما جایگزینی خودکار قابل اعتماد نیست. Qwen مستقیم فعلاً baseline محلی باقی می‌ماند، نسخه‌های اختیاری مستقل و تأیید انسانی حفظ شوند. بررسی کیفی هر 30 مورد، زمان و حافظه در `reports/translation-benchmarks/persian-models/sequential-20261223-084808/SUMMARY.md` و خروجی خام `results.json` ثبت شده‌اند. هیچ API پولی یا دانلود جدیدی انجام نشد.

**تصمیم کاربر پس از benchmark محلی:** Qwen3.6-35B-A3B UD-Q2_K_XL با PolyStrata P2، به‌تنهایی، برنده‌ی فعلی گزینه‌های محلی آزمایش‌شده و پیش‌فرض ترجمه است. روان‌سازی خودکار با مدل دوم غیرفعال باشد. آزمایش مدل‌های محلی باقی‌مانده برای تصمیم فعلی ضروری نیست و به آینده موکول می‌شود. قدم بعدی pilot پولی P0.4/P0.6 با GPT-6 Luna، GPT-6.1 Terra و GPT-6.2 Sol است: ابتدا بررسی دسترسی و یک درخواست smoke برای هر مدل، سپس همان 30 دیالوگ با prompt طبیعی مشترک و سقف خروجی مشخص؛ مقایسه جداگانه با Qwen مستقیم و بررسی اختیاری صحت معنایی توسط Luna. هزینه از usage واقعی (شامل reasoning و retry) محاسبه و با سقف بودجه تأییدشده کنترل شود. این تصمیم انتخاب پیش‌فرض محلی است؛ نتیجه مقایسه پولی و داوری انسانی هنوز باز است.

**وضعیت pilot پولی (2026-12-23):** کاربر سقف یک دلار و مقایسه سه مدل مستقیم (90 ترجمه)، بررسی/اصلاح 30 ترجمه Qwen با Luna و سه smoke test را تأیید کرد. بررسی اولیه غیرمولد `GET https://api.openai.com/v1/models` با کلید محیطی کاربر به خطای `invalid_api_key` رسید؛ هیچ درخواست تولید متن پولی ارسال نشد. برای ادامه باید کلید معتبر OpenAI یا نام provider و Base URL درست مشخص شود. کلید یا بخشی از آن در گزارش ذخیره نشده است. انتخاب ترکیب نهایی بر اساس کیفیت و هزینه پس از اجرای واقعی آزمایش انجام می‌شود.

**نتیجه pilot پولی:** provider صحیح WinkAPI (`https://api.winkapi.net/v1`) مشخص و دسترسی هر سه مدل تأیید شد. 123 درخواست موفق (120 خروجی benchmark معتبر + 3 smoke)، یک خطای DNS پیش از اتصال با ادامه از checkpoint؛ هزینه محاسبه‌شده از usage با تعرفه روز WinkAPI برابر $0.025931. هزینه برآوردی 200 دیالوگ کوتاه: Luna مستقیم $0.005239، Terra $0.052327، Sol $0.104653، Qwen+Luna $0.005605. میانه زمان مستقیم به‌ترتیب 1.781s، 2.1015s، 2.2025s؛ مرحله بررسی Luna 2.032s. هر سه GPT در موارد دشوار عموماً دقیق‌تر از Qwen بودند؛ Luna مستقیم ارزش اقتصادی بالاتری از زنجیره Qwen+Luna داشت، Sol در چند اصطلاح و لحن دشوار بهتر بود و Terra گزینه میانی است. **پیش‌فرض متصل پیشنهادی: Luna مستقیم؛ حالت آفلاین: Qwen P2 تنها؛ حالت کیفیت: Sol مستقیم با امکان انتخاب Terra و مقایسه دستی.** Qwen+Luna برای draftهای موجود اختیاری باشد. داوری انسانی و ارزیابی با Context واقعی چپتر هنوز باز است. گزارش و داوری کور: `reports/translation-benchmarks/paid-winkapi-20261223-105214/`؛ اسکریپت `benchmarks/paid_translation_benchmark.py`.

**تست تکمیلی ترجمه مستقیم + بازبینی در خود مدل:** همان 30 دیالوگ بدون draft Qwen به هر سه GPT با prompt صریح‌تر برای ویرایش فارسی، احساسات، اصطلاحات و حفظ معنی داده شد؛ 90/90 JSON معتبر، هزینه اضافه $0.0350164 و مجموع دو pilot حدود $0.0609472. هزینه 200 دیالوگ با prompt جدید Luna $0.007496، Terra $0.075027، Sol $0.150920؛ میانه زمان 1.766s، 2.0625s، 2.0395s. Luna در syn-003/022/011 بهتر شد؛ syn-021 همچنان تحت‌اللفظی و syn-008 نامأنوس‌تر شد. Sol لحن عاطفی syn-025 و مفهوم اصطلاح syn-021 را حفظ کرد؛ Terra معادل ضرب‌المثل فارسی را حفظ کرد. بهبود سراسری قطعی نیست؛ prompt جدید نامزد مناسب Luna با هزینه مطلق کوچک است و prompt قبلی نیز حفظ شود. تنظیمات provider-default و اجرای تک‌باره اجازه نسبت دادن قطعی تفاوت‌ها به prompt را نمی‌دهد. گزارش `reports/translation-benchmarks/paid-winkapi-20261223-110408/SUMMARY.md` و داده خام همان پوشه. تصمیم معماری قبلی برقرار است.

- [x] P0.1 — benchmark اولیه PolyStrata و llama.cpp و ثبت تنظیمات انتخاب‌شده برای ترجمه و Context طولانی.

  **پیشرفت 2026-12-22:** نصب در `C:\AI\PolyStrata` و مدل در `F:\MyFiles\AiModels` شناسایی شد. تست اولیه 8K روی سه دیالوگ، با PolyStrata (`tail-skip 6`) و llama.cpp CPU/MTP انجام شد: نرخ decode گزارش‌شده به‌ترتیب 17.4–29.0 و 6.34–7.71 token/s؛ زمان انتهابه‌انتها میانه 5.60 و 6.34 ثانیه و JSON معتبر 3/3 برای هر دو. Template/cache متفاوت و tail-skip تقریبی هستند، پس مقایسه هم‌ارز یا انتخاب نهایی نیست؛ امتیاز انسانی و context/تنظیمات دیگر باقی‌اند. جزئیات و محدودیت‌ها: `reports/QWEN_ENGINE_COMPARISON_2026-12-22.md` و JSON همراه آن.

  **به‌روزرسانی 2026-12-23:** benchmark شش تنظیم و 90 ترجمه (30 دیالوگ × سه تنظیم) در حدود 54 دقیقه اجرا شد. PolyStrata با tail-skip 6/0 و MTP میانه ترجمه 4.88/4.98s، llama.cpp با 5 لایه GPU و MTP برابر 5.36s؛ هر سه 30/30 JSON معتبر. در prompt 2352-token و خروجی 256-token، PolyStrata با tail-skip 6 حدود 107s و llama.cpp حدود 61s؛ promptهای بلندتر PolyStrata به سقف زمانی 180s رسیدند، نه OOM تأییدشده. **پیش‌فرض موقت ترجمه کوتاه: PolyStrata، 8K، tail-skip 0، MTP؛ برای Context طولانی llama.cpp پنج لایه GPU + MTP.** انتخاب قطعی نیازمند داوری انسانی و تست‌های بلند تکمیلی است؛ Thinking با سقف 384 در هر دو خروجی معتبر نداد. گزارش: `reports/translation-benchmarks/qwen-full-benchmark/SUMMARY.md`، داده خام `results.json` و اسکریپت `benchmarks/qwen_engine_benchmark.py`.

  **کارهای تکمیلی باز:** داوری انسانی، تست Contextهای بلند و timeoutها، batch و سایر تنظیمات؛ این موارد جزو ارزیابی‌های P0.6/P0.7 هستند و تیک بالا فقط تکمیل benchmark اولیه و ثبت تصمیم را نشان می‌دهد.
- [ ] P0.2 — اجرای Native Pango و مقایسه RAQM روی حباب واقعی، فارسی/انگلیسی/اعداد و overflow.
- [ ] P0.3 — تحقیق مدل‌های رایگان محلی/API و تخصصی فارسی؛ shortlist براساس قابلیت اجرا و مجوز.
- [x] P0.4 — smoke test مدل‌های OpenAI از طریق WinkAPI با کلید محیطی، دسترسی Luna، Terra و Sol و خروجی JSON معتبر؛ strict JSON schema جداگانه تست نشده است.
- [ ] P0.5 — تکمیل مجموعه ثابت 50–100 دیالوگ و rubric انسانی بخش 14.6.
- [ ] P0.6 — مقایسه کیفیت Qwen، مدل‌های رایگان و پولی با داده و معیار یکسان.
- [ ] P0.7 — مقایسه ترجمه مستقیم، صحنه‌ای، چندمرحله‌ای محلی و محلی/API؛ اندازه‌گیری کیفیت و هزینه.
- [ ] P0.8 — نمونه اولیه قابل تنظیم Pipeline بخش 8.4.1، با ذخیره نسخه‌ها و تأیید انسانی.
- [ ] P0.9 — بهینه‌سازی Context، Cache، Batch و هزینه‌ی واقعی؛ سقف بودجه چپتر و ثبت هزینه هر مرحله.
- [ ] P0.10 — detector/SFX روی صفحه واقعی، glyph mask و patch محدود LaMa؛ حفظ نقاشی و پیکسل‌های خارج mask.
- [ ] P0.11 — پردازش آزمایشی یک صفحه واقعی مجاز: Import → OCR → Translation → Cleaning → Typesetting → Human Review → Export.
- [ ] P0.12 — ثبت نتایج، انتخاب مدل‌ها/موتورهای برنده و تصمیم ورود به Phase 1.

**Deliverables:** benchmark report, model matrix, go/no-go recommendations

**Testing:** gold human scores

**Acceptance:** baseline/primary alternatives reproducible؛ مقایسه انسانی و هزینه واقعی ثبت شده؛ یک صفحه کامل با خروجی قابل قبول انسانی، بدون overflow یا تغییر پیکسل خارج mask در مرحله Cleaning، و با زمان/هزینه مشخص تولید شود. این نمونه CLI/POC است؛ نیاز به UI یا backend production ندارد.

**Risks:** benchmark bias، licensing، no real manga

**Not yet:** public website، large Story Memory، full UI

---

## Phase 1: Local foundation and import

**Goal:** project/chapter/page persistence.

**Features:** import PNG/JPG/PDF/CBZ/CBR/PSD metadata, hash, page ordering, original immutable.

**Stack:** FastAPI, SQLite, SQLAlchemy, Alembic, React/Vite.

**Dependencies:** P0 data model.

**Implementation tasks:**
- Project/chapter/page repository
- asset content store
- checksum and MIME validation
- backup and restore
- import progress API

**Deliverables:** import and resume workflow.

**Acceptance:** 20 chapter import/restore tests; no original corruption.

**Not yet:** OCR, translation, publish.

---

## Phase 2: Detection, OCR and stable dialogue regions

**Goal:** region-level source text extraction.

**Features:** text detector, bubble region, OCR, reading order, SFX classification.

**Tasks:**
- model adapter interface
- `dialogue_id` stable IDs
- region editor
- OCR rerun only on region/page
- uncertain OCR review

**Testing:** region and OCR benchmark.

**Acceptance:** target metrics in QA section.

**Not yet:** Japanese verification.

---

## Phase 3: Provider abstraction and translation engine

**Goal:** three independent candidates traceable.

**Tasks:**
- provider interface
- model routing
- JSON schema validation
- prompt/config hash
- attempt audit log
- candidate storage
- در صورت تأیید benchmark، Pipeline ترتیبی بخش 8.4.1 با مدل قابل تنظیم هر مرحله، تاریخچه، rerun و بودجه؛ بدون routing پیچیده در MVP.

**Acceptance:** no candidate overwrite; valid JSON 99% or fallback to invalid status.

**Not yet:** polishing UI؛ basic Story Memory adapter begins in Phase 5.

---

## Phase 4: Manual translation and polishing

**Goal:** manual draft and proposal history.

**Tasks:**
- immutable manual draft
- structured polishing response
- accept/keep/edit/new attempt actions
- final approval pointer

**Acceptance:** original never silently altered across 100 attempts.

---

## Phase 5: Character and Story Memory

**Goal:** context-aware consistency.

**Tasks:**
- character/relationship/glossary tables
- permanent vs temporary states
- story facts and evidence
- chapter visibility and spoiler protection
- exact/relational retrieval in MVP; vector search optional
- memory review workflow

**Acceptance:** only approved facts visible in target chapter used in production context.

**Not yet:** graph database, embedding-first RAG and full automatic memory promotion.

---

## Phase 6: Cleaning and inpainting

**Goal:** safe pixel cleaning.

**Tasks:**
- detector/adapters
- language-scoped mask filter before inpainting (SFX و متن زبان دیگر پاک نشود) — در Phase 0 اجرا و تأیید شد
- brush/eraser mask
- OpenCV fallback برای mask کوچک
- LaMa GPU adapter — روی GTX 1650 تست شد: حدود ۳.۶۵s استنتاج هر صفحه در برابر ۳۴.۶۸s CPU؛ adapter داخل برنامه هنوز ساخته نشده
- glyph-level mask و patch محدود؛ باید خط‌های حباب و نقاشی را دست نزند و حروف جاافتاده را کامل پوشش دهد
- preview and approved version
- invariant compositing

**Acceptance:** 100% pixel invariant outside mask.

**Not yet:** diffusion page generation.

---

## Phase 7: Persian typesetting

**Goal:** reliable Persian rendering.

**Tasks:**
- Pango/Cairo layout service
- mixed Persian/English/number support
- bubble fit and overflow
- font/outline/position controls
- final rasterization

**Acceptance:** 0 overflow on sample pages.

---

## Phase 8: Visual review editor

**Goal:** end-to-end human review with a good admin experience.

**Tasks:** page canvas, region editing, mask editor, نمایش مقایسه‌ای چند candidate با مدل/موتور، کادر ترجمه دستی ادمین و ترکیب دستی پیشنهادها مطابق بخش 8.2، polishing, verification, history, undo/redo.

**Admin UI requirements:**

- Admin has a dedicated UI. Daily work must not need a command line.
- One page, one screen: original, cleaned and final view, candidates, verification and history are visible together.
- The UI reacts fast. A page change or preview shows quickly, and long jobs show progress and can be cancelled.
- Repetitive work takes few clicks: keyboard shortcuts, next/previous dialogue, accept selected candidate, rerun one stage.
- Every action that removes work is reversible or asks before it runs. Autosave shows its state.
- Page and dialogue status is clear: done, needs review, failed, and why.
- Loading, empty and error states are designed. An error names the failed stage and the fix.
- UI text is Persian and reads right to left, with a readable font.
- Usability is measured on a real chapter: review time per page and number of mistakes.

**Acceptance:** a reviewer can finish a 20-page test chapter from the UI alone, and the measured review time per page and error count are recorded.

---

## Phase 9: Automatic QC

**Goal:** stage-level quality checks.

**Tasks:** overflow, missing pages, OCR uncertain, mask integrity, text/line breaks, publication state.

**Acceptance:** all blockers produce explicit status, never silent publish.

---

## Phase 10: Japanese source verification

**Goal:** optional source verification.

**Tasks:** Japanese page/region match, OCR, semantic report, issue flags.

**Acceptance:** uncertain cases never produce `HUMAN_VERIFIED`; they remain `SOURCE_UNCERTAIN` or `JAPANESE_OCR_UNCERTAIN`.

**Not yet:** Korean/manhwa in MVP.

---

## Phase 11: Approval and publishing API

**Goal:** safe separation Admin/public.

**Tasks:** approval manifest, signed uploads, checksum validation, idempotency, publishing audit.

**Acceptance:** public not dependent on Admin.

---

## Phase 12: Public Manga Website

**Goal:** published chapter reader.

**Tasks:** Next.js, PostgreSQL catalog, object/CDN delivery, SEO and reader.

**Acceptance:** public chapter remains available while Admin offline.

---

## Phase 13: Advanced automation

**Goal:** scalability and Korean expansion.

**Features:** remote workers, Korean OCR/translation, model benchmarking automation, vector DB, GPU scheduling.

**Not yet in MVP:** full auto-speaker identity, live collaboration, mobile Admin.

---

# 19. MVP و Acceptance Tests

## MVP scope

MVP یک end-to-end یک فصل کوچک است:

- import chapter
- stable dialogue detection/OCR
- 3 Persian candidates
- manual draft
- polishing without overwrite
- Japanese optional verification
- Character records, speaking styles and relationships
- approved glossary, chapter summaries and current story state
- permanent facts separated from temporary emotional states
- chapter spoiler protection
- usable cleaning
- Persian typesetting
- visual review in an admin UI that is fast and clear to use
- project save/restore
- explicit chapter approval
- optional publish API contract

Public website به‌عنوان پیش‌نیاز MVP الزامی نیست، اما Publish API و manifest باید قبل از UI build قابل test باشند.

## Acceptance tests

1. import یک chapter ترکیبی 10–20 صفحه؛ original hash ثابت بماند.
2. all OCR rerun independent; editing یک dialogue rest-of-chapter را invalid نباشد.
3. هر dialogue سه candidate ای با types متفاوت دارد.
4. Manual draft نمی‌تواند overwrite شود.
5. پنج polishing attempt هویت و نسخه‌ی خود را حفظ کند.
6. یک Japanese chapter بدون matching source incorrectly `HUMAN_VERIFIED` نشود.
7. cleaning output خارج mask برابر original باشد.
8. Persian text no overflow; Pango/libraqm rendering reproducible.
9. Undo/redo، save/restore و page navigation کار کند.
10. approval یک chapter explicit باشد.
11. publish package checksum و manifest validate کند.
12. SQLite crash recovery بعد از worker interruption ادامه دهد.
13. facts revealed in later chapters never appear in context for earlier chapter.
14. temporary emotional state cannot become permanent fact without explicit admin approval.

---

# 20. برآورد هزینه و ظرفیت

## 20.0 OpenAI و هزینه Pipeline (2026-12-22)

قیمت رسمی Standard short-context به دلار بر یک میلیون توکن، طبق [OpenAI pricing](https://developers.openai.com/api/docs/pricing):

| model | input | output | مثال هزینه چپتر (400K input + 60K output) |
|---|---:|---:|---:|
| GPT-6 Luna (`gpt-6-luna`) | $0.10 | $0.50 | $0.07 |
| GPT-6.1 Terra (`gpt-6.1-terra`) | $1.00 | $5.00 | $0.70 |
| GPT-6.2 Sol (`gpt-6.2-sol`) | $2.00 | $10.00 | $1.40 |
| GPT-6.3 Astra (`gpt-6.3-astra`) | $8.00 | $40.00 | $5.60 |

مثال فرضی برای 200 دیالوگ است، نه مصرف اندازه‌گیری‌شده. Luna از structured outputs و reasoning قابل تنظیم پشتیبانی می‌کند؛ برای بررسی معنا `none`/`low` نیز benchmark شوند. Batch برای مدل‌های جدول 50٪ ارزان‌تر از Standard است؛ availability و شرایط حساب بررسی شوند. هزینه واقعی Pipeline برابر مجموع usage تمام مراحل پولی، reasoning و retry است؛ هزینه زمان و منابع مدل محلی نیز در مقایسه ثبت شود. سقف بودجه چپتر پیش از اجرای مراحل پولی کنترل و هزینه هر دیالوگ/صفحه/چپتر ثبت شود. قیمت‌های سایر providerها در ادامه snapshot قبلی هستند.

## 20.1 Assumptions

- هر segment source: حدود 250 source/content token.
- هر segment one-call context: 400 token character/glossary/story overhead؛ prompt/schema overhead 250؛ total 650 input.
- سه request مستقل: هر request 350 source/context token + 100 prompt/schema overhead = 450 input per candidate؛ total 1350 input.
- سه candidate total 900 output token برای one-call یا 900 token aggregate برای three independent calls.
- Polish: 600 input و 1500 output.
- Japanese verification: 2000 input و 800 output.
- قیمت‌ها official 2026-12-08 و بدون negotiated discounts.
- هیچ قیمت تأییدی بدون provider account نیست.

## 20.2 Three-candidate cost

### DeepSeek Flash off-peak cache-miss

| approach | formula per segment | 100 | 1,000 | 10,000 |
|---|---|---:|---:|---:|
| one structured call | (650×$0.15 + 900×$0.60)/1M = $0.000638 | $0.064 | $0.638 | $6.38 |
| three separate calls | (1350×$0.15 + 900×$0.60)/1M = $0.000743 | $0.074 | $0.743 | $7.43 |

Peak hour یا cache-miss/provider billing دقیق می‌تواند تفاوت ایجاد کند؛ قیمت‌ها estimates هستند.

### DeepSeek V4 Pro off-peak cache-miss

| approach | formula per segment | 100 | 1,000 | 10,000 |
|---|---|---:|---:|---:|
| one structured call | (650×$0.66 + 900×$1.98)/1M = $0.002211 | $0.221 | $2.211 | $22.11 |
| three separate calls | (1350×$0.66 + 900×$1.98)/1M = $0.002673 | $0.267 | $2.673 | $26.73 |

### Claude Sonnet 5.5 standard

| approach | formula per segment | 100 | 1,000 | 10,000 |
|---|---|---:|---:|---:|
| one structured call | (650×$2 + 900×$10)/1M = $0.010300 | $1.030 | $10.300 | $103.00 |
| three separate calls | (1350×$2 + 900×$10)/1M = $0.011700 | $1.170 | $11.700 | $117.00 |

Batch, cache hit و negotiated discounts می‌توانند هزینه‌ی واقعی را تغییر دهند.

### GPT-6.2 Sol standard

با published standard $2 input/$10 output:

| approach | 100 | 1,000 | 10,000 |
|---|---:|---:|---:|
| one structured call | $1.030 | $10.300 | $103.00 |
| three separate calls | $1.170 | $11.700 | $117.00 |

این جدول prices/eligibility است و کیفیت Persian را verify نمی‌کند.

## 20.3 Polish cost

پیش فرض: 600 input و 1500 output.

| model | formula per polish | 100 | 1,000 | 10,000 |
|---|---|---:|---:|---:|
| DeepSeek Flash off-peak cache-miss | (600×$0.15 + 1500×$0.60)/1M = $0.000990 | $0.099 | $0.990 | $9.90 |
| DeepSeek V4 Pro off-peak cache-miss | (600×$0.66 + 1500×$1.98)/1M = $0.003366 | $0.337 | $3.366 | $33.66 |
| Claude Sonnet 5.5 | (600×$2 + 1500×$10)/1M = $0.016200 | $1.620 | $16.200 | $162.00 |
| GPT-6.2 Sol | (600×$2 + 1500×$10)/1M = $0.016200 | $1.620 | $16.200 | $162.00 |

Repeated polishing attempts در estimate ضرب می‌شوند.

## 20.4 Japanese verification cost

پیش فرض: 2000 input و 800 output.

| model | formula per dialogue | 100 | 1,000 | 10,000 |
|---|---|---:|---:|---:|
| DeepSeek Flash off-peak | (2000×$0.15 + 800×$0.60)/1M = $0.000780 | $0.078 | $0.780 | $7.80 |
| DeepSeek V4 Pro off-peak | (2000×$0.66 + 800×$1.98)/1M = $0.002904 | $0.290 | $2.904 | $29.04 |
| Claude Sonnet 5.5 | (2000×$2 + 800×$10)/1M = $0.012000 | $1.200 | $12.000 | $120.00 |
| GPT-6.2 Sol | (2000×$2 + 800×$10)/1M = $0.012000 | $1.200 | $12.000 | $120.00 |

## 20.5 Storage

فرض هر page:

| artifact | size |
|---|---:|
| original | 10–50 MB |
| detection/OCR metadata | 1–5 MB |
| mask | 1–5 MB |
| cleaned | 10–50 MB |
| final PNG | 10–50 MB |

برای 1000 page، dataset raw + versions احتمالاً 100GB تا 500GB. Object storage public فقط 5–50GB در ابتدا.

## 20.6 Cost reduction

- exact glossary cache
- prompt prefix caching
- Batch API for non-interactive chapters
- route easy dialogues cheap, difficult to premium
- reuse approved candidates
- rerun by stage input hash
- send only crop for visual ambiguity
- never send full page unnecessarily
- local OCR and cleaning reduce API usage

---

# 21. ریسک‌ها و عدم‌قطعیت‌ها

| risk | impact | mitigation |
|---|---|---|
| OCR/Japanese typography | high | benchmark and manual uncertain state |
| cleaning over face/artwork | high | overlap flag and approval |
| pixel mutation outside mask | critical | compositing invariant and automated test |
| Persian shaping | high | Pango/Cairo; bubble overflow validation |
| model Persian quality | high | benchmark, multi-model routing |
| AI memory hallucination | high | confirmed vs assumed; human approval |
| copyright | high | rights metadata and permission dataset |
| 4GB VRAM | medium/high | sequential, quantized, cloud provider |
| Qwen MTP/multimodal mismatch | medium | benchmark MTP, require explicit mmproj for vision, text-only fallback |
| public data leak | critical | private storage, signed uploads, approval gate |
| SQLite scalability | medium | bounded chapters; migrate metadata only if needed |

---

# 22. ترتیب توسعه و وابستگی‌ها

## Critical path

```text
P0 benchmark
→ P1 import/persistence
→ P2 OCR/regions
→ P3 translation providers
→ P5 Story Memory + spoiler visibility
→ P7 Persian rendering
→ P8 review editor
→ P6 cleaning
→ P9 QC
→ P11 publish
→ P12 public website
→ P10 Japanese verification
```

این ترتیب OCR, layout, translation و Story Memory MVP را زودتر قابل اثبات می‌کند؛ cleaning می‌تواند parallel prototype باشد اما قبل از MVP قبول شود. Japanese verification optional می‌ماند، اما Story Memory و spoiler protection باید قبل از MVP acceptance کامل شوند.

## Parallelization

- UI shell می‌تواند parallel با backend foundation توسعه شود.
- Inpainting POC parallel با provider benchmark است.
- Public API contract parallel با Local publish service نوشته شود.
- Japanese verification بعد از stable region alignment و benchmark OCR شروع شود.

---

# 23. اولویت آزمایش‌های فنی

این لیست دقیقاً همان چیزی است که قبل از commit architectural باید اجرا شود:

1. **Persian Pango end-to-end**
   - 20 bubble واقعی/سنتیک
   - RTL, English, numbers, mixed text
   - overflow و font measurement

2. **Pixel invariant cleaning**
   - mask outside original با pixel equality
   - OpenCV vs LaMa on 30 difficult regions

3. **English OCR**
   - EasyOCR vs PaddleOCR/PP-OCR vs docTR
   - clean/difficult/handwriting-like/SFX

4. **Japanese OCR**
   - Manga OCR vs two alternatives
   - clean/difficult/vertical/SFX

5. **Japanese-English page and segment alignment**
   - synthetic aligned and misaligned chapters
   - manual rating

6. **Translation benchmark**
   - 100 dialogs across ordinary, idiom, sarcasm, emotion
   - Qwen3.6-35B-A3B، مدل‌های رایگان و تخصصی فارسی، GPT-6 Luna، Terra و Sol؛ سایر providerها در صورت دسترسی
   - direct vs scene vs staged pipeline (section 8.4.1), measured quality and cost
   - 2 Persian reviewers

7. **Three-candidate independence**
   - semantic diversity and drift test
   - verify source traceability

8. **Polishing history**
   - original snapshot, proposal history, accept/edit/keep

9. **Qwen/VRAM limit on GTX 1650**
   - PolyStrata vs llama.cpp، UD-Q2_K_XL، MTP on/off، context 4K/8K/16K/32K، batch 1/4 در صورت پشتیبانی
   - LaMa and OCR sequential unload
   - CPU fallback timing

10. **SQLite job crash recovery**
   - process kill, lease expiry, rerun and dedupe

11. **Source modes**
   - Flattened, textless and layered sample import
   - PSD layer export test; no claim of complete support

12. **Publish package integrity**
    - approval manifest and checksum end-to-end

---

# 24. منابع رسمی

- Pango: https://docs.gtk.org/Pango/
- HarfBuzz: https://harfbuzz.github.io/
- Pillow: https://python-pillow.org/
- OpenCV: https://docs.opencv.org/
- FastAPI: https://fastapi.tiangolo.com/
- SQLAlchemy: https://www.sqlalchemy.org/
- Alembic: https://alembic.sqlalchemy.org/
- React: https://react.dev/
- Vite: https://vite.dev/
- Konva: https://konvajs.org/
- Ollama: https://ollama.com/library
- llama.cpp: https://github.com/ggml-org/llama.cpp
- Qwen3.6-35B-A3B-MTP-GGUF: https://huggingface.co/unsloth/Qwen3.6-35B-A3B-MTP-GGUF
- llama.cpp speculative decoding docs: https://github.com/ggml-org/llama.cpp/tree/master/examples/speculative
- EasyOCR: https://github.com/JaidedAI/EasyOCR
- PaddleOCR: https://github.com/PaddlePaddle/PaddleOCR
- docTR: https://github.com/mindee/doctr
- DeepSeek official pricing: https://api-docs.deepseek.com/quick_start/pricing
- Anthropic Claude pricing: https://platform.claude.com/docs/en/about-claude/pricing
- OpenAI pricing: https://developers.openai.com/api/docs/pricing
- Gemini pricing: https://ai.google.dev/gemini-api/docs/pricing
- Manga OCR: https://github.com/kha-white/manga-ocr
- BallonsTranslator: https://github.com/dmMaze/BallonsTranslator
- Manga Image Translator: https://github.com/zyddnys/manga-image-translator
- LaMa: https://github.com/advimman/lama

---

## نتیجه‌ی اجرایی

نسخه‌ی بازبینی‌شده همچنان یک **monolith مدولار local-first** را حفظ می‌کند؛ نه fork یک end-to-end project و نه microservices. P0 ابتدا English/Japanese OCR، text detection، cleaning/pixel preservation، Persian rendering، Qwen local inference و cloud/Cost benchmark را اثبات می‌کند. Story Memory و spoiler protection سپس در critical path MVP قرار می‌گیرند؛ Japanese verification optional باقی می‌ماند. فقط پس از benchmark measurable باید provider routing و production winner تعهد نهایی داشته باشد.
