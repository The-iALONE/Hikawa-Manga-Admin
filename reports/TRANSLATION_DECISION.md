# Translation decision — 2026-12-23

## تصمیم ثابت فعلی پروژه (تأیید کاربر)

| حالت | مدل انتخاب‌شده | روش |
|---|---|---|
| آفلاین | Qwen3.6-35B-A3B UD-Q2_K_XL | ترجمه مستقیم به‌تنهایی؛ PolyStrata P2، context 8192، tail-skip 0، MTP روشن، Thinking خاموش |
| آنلاین پیش‌فرض / اقتصادی | GPT-6 Luna (`gpt-6-luna`) | ترجمه مستقیم از انگلیسی و Context شخصیت، با دستور ترجمه و خودبازبینی در همان درخواست |
| آنلاین متعادل | GPT-6.1 Terra (`gpt-6.1-terra`) | ترجمه مستقیم اختیاری |
| آنلاین کیفیت | GPT-6.2 Sol (`gpt-6.2-sol`) | ترجمه مستقیم اختیاری؛ نامزد کیفیت بالا |

**Luna برنده‌ی فعلی آنلاین است.** ورودی آن متن اصلی انگلیسی و Context است؛ ترجمه Qwen به آن داده نمی‌شود. هیچ مرحله‌ی دوم اجباری اصلاح یا polish وجود ندارد. Qwen+Luna فقط گزینه‌ی اختیاری برای draft موجود است. بهبود بیشتر prompt و تنظیمات Luna فعلاً لازم نیست و به آینده موکول می‌شود. ادمین می‌تواند از مدل دیگری پیشنهاد مستقل بگیرد، نسخه‌ها را دستی ترکیب و تأیید کند.

Provider آنلاین: WinkAPI، `https://api.winkapi.net/v1`، endpoint `/chat/completions`، کلید محیطی. Prompt انتخاب‌شده: `DIRECT_POLISHED_PROMPT` در [اسکریپت benchmark](../benchmarks/paid_translation_benchmark.py)، شامل `NATURAL_PERSIAN_PROMPT` از [Qwen benchmark](../benchmarks/qwen_engine_benchmark.py). متن دقیق درخواست‌ها در [داده خام تست نهایی](paid-winkapi-20261223-110408/results.json) ثبت شده است. تنظیمات تست: `reasoning_effort=none`، `max_completion_tokens=256`، `response_format=json_object`، temperature پیش‌فرض provider. خودبازبینی به‌صورت دستور در یک درخواست است؛ اجرای مرحله‌ی داخلی جداگانه قابل مشاهده نیست.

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
