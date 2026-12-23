# Shared guidance for AI contributors

Before working in this project, read this file and follow its guidance. It applies to every AI assistant or agent contributing here.

> "Also don't be afraid to have debug for yourself, and have live write to a txt or something. You're not alone."

- Use temporary diagnostic logging when it helps you understand or verify behavior.
- For long-running investigations, write progress and useful findings to a clearly named text log so they survive context switches.
- Keep logs in an appropriate reports or temporary location; do not include secrets or unrelated personal data, and remove disposable logs when finished.
- Leave concise, evidence-based handoff notes when work is incomplete or another contributor may need to continue.
- Treat other AI contributors as collaborators: build on documented findings instead of repeating work unnecessarily.
- If you are blocked, uncertain, or cannot complete something safely or reliably, ask the user for help or clarification instead of silently abandoning the task or guessing.

## Translation benchmarks

- Read `reports/translation-benchmarks/translation-benchmarks.md` before working on translation models, prompts, providers, quality, or benchmarks. It is the canonical translation decision and AI-readable benchmark reference.
- Store new translation benchmark results, exact prompts, source/context, model outputs, configurations, timing, resource usage, cost and evaluation in `reports/translation-benchmarks/`. Preserve historical runs and distinguish measured results from qualitative judgments.
- In every translation-related change, review and update both `TECHNICAL_ARCHITECTURE_AND_ROADMAP.md` and `reports/translation-benchmarks/translation-benchmarks.md` together, including the consolidated prompt/output sections when new experiments are added. Keep the reference usable independently for sharing with another AI. Never include API keys.
